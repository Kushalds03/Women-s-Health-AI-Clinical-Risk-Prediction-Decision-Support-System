from __future__ import annotations

from typing import Any, Dict, List, Tuple

from utils.nutrition_api import get_nutrition
from utils.nutrition_db import nutrition_db


def _extract_numeric(patient_data: Dict[str, Any] | None, key: str, default: float = 0.0) -> float:
    if not isinstance(patient_data, dict):
        return float(default)
    if key in patient_data:
        try:
            return float(patient_data[key])
        except (TypeError, ValueError):
            return float(default)
    clinical = patient_data.get("clinical_inputs")
    if isinstance(clinical, dict) and key in clinical:
        try:
            return float(clinical[key])
        except (TypeError, ValueError):
            return float(default)
    return float(default)


def _estimate_fatigue(patient_data: Dict[str, Any] | None, disease_risks: Dict[str, Any] | None) -> float:
    # action_plan_engine estimates fatigue from Thyroid risk proxy:
    # thyroid_score = tsh*2 + fatigue*2 + thyroid_symptom*1.5 (assume thyroid_symptom=0)
    # fatigue_est = (thyroid_score - tsh*2)/2
    tsh = _extract_numeric(patient_data, "tsh", default=2.5)
    thyroid_bundle = (disease_risks or {}).get("Thyroid") or {}
    thyroid_score = 0.0
    if isinstance(thyroid_bundle, dict):
        try:
            thyroid_score = float(thyroid_bundle.get("risk_score", 0.0) or 0.0)
        except (TypeError, ValueError):
            thyroid_score = 0.0
    est = (thyroid_score - tsh * 2.0) / 2.0
    return float(max(0.0, min(10.0, round(est, 1))))


def _estimate_pms_severity(patient_data: Dict[str, Any] | None, disease_risks: Dict[str, Any] | None) -> float:
    # risk_engine: pms_score = pms_sev*2.3 + stress*1.7 + max(0,8-sleep)*1.6
    # pms_sev_est = (pms_score - stress*1.7 - max(0,8-sleep)*1.6)/2.3
    stress_score = _extract_numeric(patient_data, "stress_score", default=5.0)
    sleep_hours = _extract_numeric(patient_data, "sleep_hours", default=7.0)
    pms_bundle = (disease_risks or {}).get("PMS") or {}
    pms_score = 0.0
    if isinstance(pms_bundle, dict):
        try:
            pms_score = float(pms_bundle.get("risk_score", 0.0) or 0.0)
        except (TypeError, ValueError):
            pms_score = 0.0
    est = (pms_score - stress_score * 1.7 - max(0.0, 8.0 - sleep_hours) * 1.6) / 2.3
    return float(max(0.0, min(10.0, round(est, 1))))


def _bmi_category(bmi: float) -> str:
    if bmi < 25.0:
        return "normal"
    if bmi <= 30.0:
        return "overweight"
    return "obese"


def _status_from_score(score: float) -> str:
    if score >= 0.5:
        return "Good"
    if score >= 0.2:
        return "Moderate"
    return "Avoid"


def evaluate_food(food: str, patient: Dict[str, Any] | None) -> Tuple[str, str, Dict[str, float]]:
    """
    Evaluate a detected/mapped food against patient context.

    Returns: (status, reason, nutrition)
    """

    bmi = _extract_numeric(patient, "bmi", default=22.0)  # fallback if top-level exists
    if patient and isinstance(patient.get("clinical_inputs"), dict) and "bmi" in patient["clinical_inputs"]:
        bmi = _extract_numeric(patient, "bmi", default=22.0)

    stress_score = _extract_numeric(patient, "stress_score", default=5.0)
    sleep_hours = _extract_numeric(patient, "sleep_hours", default=7.0)

    disease_risks = (patient or {}).get("disease_risks") or {}
    fatigue = _estimate_fatigue(patient, disease_risks)
    pms_severity = _estimate_pms_severity(patient, disease_risks)

    nutrition = get_nutrition(food, nutrition_db)
    protein = float(nutrition.get("protein", 0.0) or 0.0)
    carbs = float(nutrition.get("carbs", 0.0) or 0.0)
    fat = float(nutrition.get("fat", 0.0) or 0.0)
    calories = float(nutrition.get("calories", 0.0) or 0.0)

    # Dynamic comparisons vs our local DB medians (so thresholds adapt).
    local_proteins = [float(v.get("protein", 0.0) or 0.0) for v in nutrition_db.values()]
    local_carbs = [float(v.get("carbs", 0.0) or 0.0) for v in nutrition_db.values()]
    if local_proteins:
        protein_median = sorted(local_proteins)[len(local_proteins) // 2]
    else:
        protein_median = 8.0
    carbs_median = sorted(local_carbs)[len(local_carbs) // 2] if local_carbs else 10.0

    # Heuristic scoring (higher is better).
    score = 0.0
    bmi_cat = _bmi_category(bmi)

    if bmi_cat == "obese":
        # Prefer higher protein and lower carbs when BMI is high.
        score += 0.35 * (1.0 if protein >= protein_median else 0.5)
        score += 0.25 * (1.0 if carbs <= carbs_median else 0.0)
    else:
        score += 0.2 * (1.0 if protein >= protein_median else 0.6)

    if stress_score > 7.0:
        # High stress: penalize high carbs/sugary profiles (proxy).
        score += 0.2 * (1.0 if carbs <= carbs_median else 0.0)

    if sleep_hours < 5.0:
        # Critical sleep: prefer lower-calorie meals (proxy).
        score += 0.15 * (1.0 if calories <= 250.0 else 0.0)

    if fatigue > 0.0:
        # Fatigue: prefer higher protein.
        score += 0.15 * (1.0 if protein >= protein_median else 0.4)

    # pms_severity isn't directly tied to a nutrient in this evaluator; include as minor context.
    if pms_severity >= 7.0:
        score += 0.05 * (1.0 if protein >= protein_median else 0.6)

    status = _status_from_score(score)

    reason = (
        f"BMI={bmi:.1f} ({bmi_cat}), stress={stress_score:.1f}, sleep={sleep_hours:.1f}h, "
        f"fatigue≈{fatigue:.1f}, PMS≈{pms_severity:.1f}. "
        f"Food macros: protein={protein:.1f}g, carbs={carbs:.1f}g, fat={fat:.1f}g, calories={calories:.0f}kcal. "
        f"Assessment is based on macro fit to your profile."
    )

    return status, reason, nutrition


def evaluate_meal(detections: List[Dict[str, Any]], patient_data: Dict[str, Any] | None) -> str:
    """
    Return a high-level meal verdict from detections + patient profile.

    Verdicts: Healthy | Moderate | Unhealthy
    """
    if not detections:
        return "Moderate"

    bmi = _extract_numeric(patient_data, "bmi", default=22.0)
    total_protein = 0.0
    total_carbs = 0.0
    total_fat = 0.0
    total_calories = 0.0

    for item in detections:
        nutrition = item.get("nutrition") or {}
        total_protein += float(nutrition.get("protein", 0.0) or 0.0)
        total_carbs += float(nutrition.get("carbs", 0.0) or 0.0)
        total_fat += float(nutrition.get("fat", 0.0) or 0.0)
        total_calories += float(nutrition.get("calories", 0.0) or 0.0)

    # Core rule: high BMI + high-fat meal.
    if bmi >= 30.0 and total_fat >= 30.0:
        return "Unhealthy"
    if total_calories >= 850.0 and total_fat >= 35.0:
        return "Unhealthy"

    # Balanced macro signal.
    macro_total = total_protein + total_carbs + total_fat
    if macro_total <= 0:
        return "Moderate"

    protein_ratio = total_protein / macro_total
    carbs_ratio = total_carbs / macro_total
    fat_ratio = total_fat / macro_total
    balanced_macros = (
        0.20 <= protein_ratio <= 0.40
        and 0.30 <= carbs_ratio <= 0.55
        and 0.20 <= fat_ratio <= 0.35
    )
    if balanced_macros and total_calories <= 750.0:
        return "Healthy"

    return "Moderate"

