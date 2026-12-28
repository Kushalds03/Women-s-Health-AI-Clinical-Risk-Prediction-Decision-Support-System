from __future__ import annotations

from typing import Dict, List

from utils.display_names import display_disease_name


def root_cause_analysis(disease_risks: Dict[str, Dict[str, object]]) -> List[Dict[str, object]]:
    contributors: List[Dict[str, object]] = []
    for disease, result in disease_risks.items():
        score = float(result.get("risk_score", 0))
        severity_boost = 15 if result.get("risk_label") == "HIGH" else 8
        for factor in result.get("factors", [])[:2]:
            contributors.append(
                {
                    "factor": f"{factor} ({display_disease_name(disease)})",
                    "impact": min(95, round((score / 30.0) * 70 + severity_boost, 1)),
                }
            )
    contributors.sort(key=lambda x: x["impact"], reverse=True)
    return contributors[:6]


def early_warning_signal(disease_risks: Dict[str, Dict[str, object]]) -> str:
    high_count = sum(1 for v in disease_risks.values() if v.get("risk_label") == "HIGH")
    moderate_count = sum(1 for v in disease_risks.values() if v.get("risk_label") == "MODERATE")
    if high_count >= 2:
        return "High early-warning signal: multi-disease risk escalation detected."
    if high_count == 1 or moderate_count >= 3:
        return "Moderate early-warning signal: monitor trends and repeat testing."
    return "Low early-warning signal: maintain preventive care and periodic checks."


def ai_doctor_insight(disease_risks: Dict[str, Dict[str, object]]) -> str:
    high = [display_disease_name(k) for k, v in disease_risks.items() if v.get("risk_label") == "HIGH"]
    moderate = [display_disease_name(k) for k, v in disease_risks.items() if v.get("risk_label") == "MODERATE"]
    if high:
        return (
            f"Primary concern areas are {', '.join(high)}. Clinical follow-up is recommended, "
            "with focus on stress modulation, cycle tracking, and endocrine profile monitoring."
        )
    if moderate:
        return (
            f"Moderate pattern observed in {', '.join(moderate)}. Preventive lifestyle and "
            "repeat lab markers in 6-12 weeks are advised."
        )
    return "Current profile appears stable with low risk trend; continue routine monitoring."


def _patient_metric(patient_data: Dict[str, object], key: str, default: float = 0.0) -> float:
    if not isinstance(patient_data, dict):
        return default
    if key in patient_data:
        try:
            return float(patient_data[key])
        except (TypeError, ValueError):
            return default
    clinical = patient_data.get("clinical_inputs", {})
    if isinstance(clinical, dict) and key in clinical:
        try:
            return float(clinical[key])
        except (TypeError, ValueError):
            return default
    return default


def generate_doctor_response(meal_data: Dict[str, object], patient_data: Dict[str, object]) -> str:
    """
    Build a clinically grounded meal-response note.
    """
    meal = meal_data if isinstance(meal_data, dict) else {}
    nutrition = meal.get("nutrition_breakdown", {}) or {}
    risk_level = str(meal.get("risk_level", "Moderate"))
    foods = meal.get("foods", []) or []

    bmi = _patient_metric(patient_data, "bmi", 22.0)
    stress = _patient_metric(patient_data, "stress_score", 5.0)
    sleep = _patient_metric(patient_data, "sleep_hours", 7.0)
    glucose = _patient_metric(patient_data, "glucose", 95.0)

    calories = float(nutrition.get("calories", 0.0) or 0.0)
    carbs = float(nutrition.get("carbs", 0.0) or 0.0)
    fat = float(nutrition.get("fat", 0.0) or 0.0)
    protein = float(nutrition.get("protein", 0.0) or 0.0)
    valid_foods = [str(f).strip() for f in foods if str(f).strip()]
    if calories <= 0.0 or not valid_foods:
        return "Unable to generate clinical assessment due to insufficient data"

    concern_links: List[str] = []
    if bmi >= 27 and fat >= 25:
        concern_links.append("High-fat intake may worsen insulin resistance in individuals with elevated BMI.")
    if glucose >= 105 and carbs >= 45:
        concern_links.append("The carbohydrate load may contribute to post-prandial glucose excursions.")
    if stress >= 7 and carbs >= 40:
        concern_links.append("High refined carbohydrate exposure can amplify stress-related energy instability.")
    if sleep < 6 and calories >= 450:
        concern_links.append("Large late-day calorie exposure may aggravate poor sleep and endocrine recovery.")
    if not concern_links:
        concern_links.append("Current meal composition is broadly compatible with your metabolic profile.")

    reductions: List[str] = []
    additions: List[str] = []
    if fat >= 25:
        reductions.append("reduce fried/high-fat components")
        additions.append("increase fiber-rich vegetables to reduce glycemic and lipid load")
    if carbs >= 45:
        reductions.append("reduce refined starches and sugary beverages")
        additions.append("add lean protein to improve satiety and glucose control")
    if protein < 18:
        additions.append("add a high-biologic-value protein source")
    if not additions:
        additions.append("maintain balanced plate composition with protein, fiber, and hydration")

    food_text = ", ".join(valid_foods[:5])
    interpretation = " ".join(concern_links)
    risk_sentence = {
        "mild": "This meal presents a mild metabolic concern based on its macronutrient composition and your current physiological profile.",
        "moderate": "This meal presents a moderate metabolic concern based on its macronutrient composition and your current physiological profile.",
        "high": "This meal presents a high metabolic concern based on its macronutrient composition and your current physiological profile.",
    }.get(risk_level.strip().lower(), "This meal presents a moderate metabolic concern based on its macronutrient composition and your current physiological profile.")

    return (
        "Based on your current metabolic and hormonal profile, this meal requires targeted optimization rather than full exclusion.\n\n"
        f"Clinical Interpretation: For {food_text}, {interpretation}\n\n"
        f"Risk Assessment: {risk_sentence} Meal density (Calories {calories:.0f} kcal, "
        f"Protein {protein:.1f} g, Carbs {carbs:.1f} g, Fat {fat:.1f} g) and your profile (BMI {bmi:.1f}, "
        f"stress {stress:.1f}, sleep {sleep:.1f} h).\n\n"
        f"Personalized Advice: Reduce {', '.join(reductions) if reductions else 'excess processed foods'}; "
        f"add {', '.join(additions)}. This supports improved insulin sensitivity, inflammatory balance, and hormonal stability.\n\n"
        "Preventive Guidance: Maintain a consistent meal-timing pattern, monitor waist-weight trend and fasting glucose, "
        "and reassess clinical markers every 8-12 weeks for early prevention."
    )
