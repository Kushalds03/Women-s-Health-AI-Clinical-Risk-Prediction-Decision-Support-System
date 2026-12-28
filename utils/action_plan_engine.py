from __future__ import annotations

from typing import Any, Dict, List, Tuple

from utils.nutrition_db import nutrition_db
from utils.nutrition_api import get_nutrition


def _extract_numeric(patient_data: Dict[str, Any] | None, key: str, default: float) -> float:
    if not isinstance(patient_data, dict):
        return float(default)
    if key in patient_data:
        try:
            return float(patient_data[key])  # type: ignore[arg-type]
        except (TypeError, ValueError):
            return float(default)
    clinical_inputs = patient_data.get("clinical_inputs")
    if isinstance(clinical_inputs, dict) and key in clinical_inputs:
        try:
            return float(clinical_inputs[key])  # type: ignore[arg-type]
        except (TypeError, ValueError):
            return float(default)
    return float(default)


def _extract_pms_severity(patient_data: Dict[str, Any] | None, predictions: Dict[str, Any] | None) -> float:
    pms = _extract_numeric(patient_data, "pms_severity", default=float("nan"))
    if pms == pms:  # not NaN
        return float(pms)

    # Estimate using utils/risk_engine.py equation:
    # pms_score = pms_severity*2.3 + stress*1.7 + max(0, 8-sleep)*1.6
    stress_score = _extract_numeric(patient_data, "stress_score", default=5.0)
    sleep_hours = _extract_numeric(patient_data, "sleep_hours", default=7.0)
    pms_risk_score = 0.0

    if isinstance(predictions, dict):
        pms_bundle = predictions.get("PMS") or {}
        if isinstance(pms_bundle, dict):
            pms_risk_score = float(pms_bundle.get("risk_score", 0.0) or 0.0)

    est = (pms_risk_score - stress_score * 1.7 - max(0.0, 8.0 - sleep_hours) * 1.6) / 2.3
    return float(max(0.0, min(10.0, round(est, 1))))


def _extract_fatigue(patient_data: Dict[str, Any] | None, predictions: Dict[str, Any] | None) -> float:
    fatigue = _extract_numeric(patient_data, "fatigue", default=float("nan"))
    if fatigue == fatigue:  # not NaN
        return float(fatigue)

    # Best-effort estimate using utils/risk_engine.py:
    # thyroid_score = tsh*2 + fatigue*2 + thyroid_symptom*1.5
    # We don't have thyroid_symptom_score persisted; assume 0.
    tsh = _extract_numeric(patient_data, "tsh", default=2.5)
    thyroid_score = 0.0

    if isinstance(predictions, dict):
        thyroid_bundle = predictions.get("Thyroid") or {}
        if isinstance(thyroid_bundle, dict):
            thyroid_score = float(thyroid_bundle.get("risk_score", 0.0) or 0.0)

    est = (thyroid_score - tsh * 2.0) / 2.0
    return float(max(0.0, min(10.0, round(est, 1))))


def _bmi_category(bmi: float) -> str:
    if bmi < 25.0:
        return "normal"
    if bmi <= 30.0:
        return "overweight"
    return "obese"


def _stress_category(stress_score: float) -> str:
    if 1.0 <= stress_score <= 4.0:
        return "low"
    if 5.0 <= stress_score <= 7.0:
        return "moderate"
    return "high"


def _sleep_category(sleep_hours: float) -> str:
    if sleep_hours > 7.0:
        return "good"
    if 5.0 <= sleep_hours <= 7.0:
        return "moderate"
    return "critical"


def _priority_focus(bmi: float, stress_score: float, sleep_hours: float, pms_severity: float) -> List[Dict[str, Any]]:
    priority_score = {
        "weight": bmi * 0.3,
        "stress": stress_score * 0.25,
        "sleep": (10.0 - sleep_hours) * 0.2,
        "pms": pms_severity * 0.15,
    }
    sorted_items = sorted(priority_score.items(), key=lambda kv: kv[1], reverse=True)[:3]
    pretty = {
        "weight": "Weight / BMI optimization",
        "stress": "Stress reduction & recovery",
        "sleep": "Sleep support & recovery",
        "pms": "PMS symptom management",
    }
    return [{"priority": k, "title": pretty.get(k, k), "score": round(float(v), 3)} for k, v in sorted_items]


def _disease_priority(predictions: Dict[str, Any] | None) -> List[Tuple[str, float, str]]:
    """
    Return disease priorities sorted by risk_percent descending:
    [(disease, risk_percent, risk_label), ...]
    """
    if not isinstance(predictions, dict):
        return []
    rows: List[Tuple[str, float, str]] = []
    for disease, bundle in predictions.items():
        if not isinstance(bundle, dict):
            continue
        risk_pct = float(bundle.get("risk_percent", 0.0) or 0.0)
        risk_label = str(bundle.get("risk_label", "") or "")
        rows.append((str(disease), risk_pct, risk_label))
    rows.sort(key=lambda x: x[1], reverse=True)
    return rows


def _disease_specific_guidance(predictions: Dict[str, Any] | None) -> Tuple[List[str], List[str]]:
    """
    Build disease-conditioned diet and lifestyle lines from top risks.
    """
    disease_rank = _disease_priority(predictions)[:3]
    diet_lines: List[str] = []
    lifestyle_lines: List[str] = []

    for disease, risk_pct, risk_label in disease_rank:
        high = (risk_label.upper() == "HIGH") or (risk_pct >= 70.0)
        prefix = "High-priority" if high else "Supportive"

        if disease in ("PCOS", "PMOS"):
            diet_lines.append(f"{prefix} PMOS focus: low-GI, high-fiber meals with protein in each meal")
            lifestyle_lines.append("PMOS support: post-meal walk + avoid long fasting windows")
        elif disease == "Diabetes":
            diet_lines.append(f"{prefix} glycemic focus: reduce refined carbs and sugary beverages")
            lifestyle_lines.append("Glucose support: carbohydrate distribution across meals")
        elif disease == "Thyroid":
            diet_lines.append(f"{prefix} thyroid focus: selenium- and iodine-supportive balanced whole foods")
            lifestyle_lines.append("Thyroid support: consistent sleep-wake schedule and stress modulation")
        elif disease == "Cholesterol":
            diet_lines.append(f"{prefix} lipid focus: reduce fried/trans-fat foods and increase soluble fiber")
            lifestyle_lines.append("Lipid support: 30 minutes brisk activity most days")
        elif disease == "Fibroid":
            diet_lines.append(f"{prefix} fibroid focus: anti-inflammatory pattern with leafy vegetables")
            lifestyle_lines.append("Fibroid support: maintain healthy weight trajectory and avoid ultra-processed foods")
        elif disease == "PMS":
            diet_lines.append(f"{prefix} PMS focus: magnesium- and B6-rich foods with hydration")
            lifestyle_lines.append("PMS support: caffeine moderation in luteal phase")
        elif disease == "Endometriosis":
            diet_lines.append(f"{prefix} endometriosis focus: anti-inflammatory omega-rich meal pattern")
            lifestyle_lines.append("Endometriosis support: regular low-impact activity and sleep hygiene")
        elif disease == "Prolactin Disorder":
            diet_lines.append(f"{prefix} prolactin support: stable meal timing and low refined-sugar intake")
            lifestyle_lines.append("Prolactin support: stress reduction and endocrine follow-up adherence")

    # Remove duplicates while preserving order.
    uniq_diet = list(dict.fromkeys(diet_lines))
    uniq_lifestyle = list(dict.fromkeys(lifestyle_lines))
    return uniq_diet, uniq_lifestyle


def _select_food_recommendations(
    bmi: float,
    stress_score: float,
    fatigue: float,
    sleep_hours: float,
    protein_needed: float,
) -> Tuple[List[Dict[str, str]], float, float]:
    food_keys = list(nutrition_db.keys())
    if not food_keys or protein_needed <= 0:
        return [], 0.0, 0.0

    want_low_gi_high_protein = bmi > 30.0
    want_magnesium = stress_score > 7.0
    want_iron = fatigue > 0.0
    want_sleep_support = sleep_hours < 5.0

    proteins = [float(nutrition_db[k]["protein"]) for k in food_keys]
    carbs = [float(nutrition_db[k]["carbs"]) for k in food_keys]
    median_protein = sorted(proteins)[len(proteins) // 2]
    median_carbs = sorted(carbs)[len(carbs) // 2]

    # Score foods dynamically from nutrients available in the DB.
    scored: List[Tuple[str, float, float, float]] = []
    for k in food_keys:
        meta = nutrition_db[k]
        protein = float(meta["protein"])
        carb = float(meta["carbs"])
        calories = float(meta["calories"])
        nutrients = meta.get("nutrients") or []

        score = 0.0
        if want_low_gi_high_protein:
            score += 2.0 if protein >= median_protein else 0.8
            score += 2.0 if carb <= median_carbs else 0.5
            if "Fiber" in nutrients:
                score += 0.7
        if want_magnesium and "Magnesium" in nutrients:
            score += 5.0
        if want_iron and "Iron" in nutrients:
            score += 5.0
        if want_sleep_support and any(x in nutrients for x in ["D", "B12", "Choline"]):
            score += 5.0

        # Prefer higher protein/calorie density slightly.
        score += 0.001 * protein * (1.0 + 0.01 * calories)
        scored.append((k, score, protein, calories))

    scored.sort(key=lambda t: t[1], reverse=True)
    selected = scored[:3]

    # Nutrition calculation (macros fetched live; fallback to local `nutrition_db`):
    # - Estimate weight ~ bmi * 2.2
    # - Protein need = 0.8 * weight (already supplied as `protein_needed`)
    # - Servings allocated proportionally to protein per unit.
    n_selected = max(1, len(selected))
    protein_share = protein_needed / n_selected

    food_recommendations: List[Dict[str, str]] = []
    total_protein = 0.0
    total_calories = 0.0

    # Fetch nutrition macros for each selected food once (avoids per-serving requests).
    fetched_units: List[Tuple[str, float, float, float]] = []
    for food_key, _, protein_unit, calories_unit in selected:
        try:
            nutr = get_nutrition(food_key, nutrition_db)
        except Exception:
            nutr = {"protein": protein_unit, "carbs": float(nutrition_db[food_key].get("carbs", 0.0)), "fat": 0.0, "calories": calories_unit}

        # Fallback to local units if the API yields empty/zero.
        protein_val = float(nutr.get("protein", 0.0) or 0.0)
        calories_val = float(nutr.get("calories", 0.0) or 0.0)
        carbs_val = float(nutr.get("carbs", 0.0) or float(nutrition_db[food_key].get("carbs", 0.0)) or 0.0)
        if protein_val <= 0.0 or calories_val <= 0.0:
            protein_val = float(nutrition_db[food_key].get("protein", protein_unit) or protein_unit)
            calories_val = float(nutrition_db[food_key].get("calories", calories_unit) or calories_unit)
            carbs_val = float(nutrition_db[food_key].get("carbs", carbs_val) or carbs_val)

        fetched_units.append((food_key, protein_val, carbs_val, calories_val))

    for food_key, protein_unit_val, carbs_unit_val, calories_unit_val in fetched_units:
        servings = int(round(protein_share / protein_unit_val)) if protein_unit_val > 0 else 1
        servings = max(1, servings)

        protein_from = servings * protein_unit_val
        calories_from = servings * calories_unit_val
        carbs_from = servings * carbs_unit_val

        total_protein += protein_from
        total_calories += calories_from

        serving_unit = food_key if food_key.endswith("s") else (food_key + ("s" if servings > 1 else ""))
        food_recommendations.append(
            {
                "food": food_key.capitalize(),
                "serving": f"{servings} {serving_unit}",
                "protein": f"{round(protein_from, 1)}g",
                "carbs": f"{round(carbs_from, 1)}g",
                "calories": f"{round(calories_from, 0)} kcal",
            }
        )

    return food_recommendations, float(total_protein), float(total_calories)


def generate_weekly_plan(patient: Dict[str, Any]) -> List[Dict[str, Any]]:
    bmi = _extract_numeric(patient, "bmi", default=25.0)
    stress = _extract_numeric(patient, "stress_score", default=5.0)
    sleep = _extract_numeric(patient, "sleep_hours", default=7.0)

    themes = [
        "Metabolism boost",
        "Hormone balance",
        "Stress recovery",
        "Gut health",
        "Energy recovery",
        "Active lifestyle",
        "Recovery reset",
    ]

    plan: List[Dict[str, Any]] = []
    calorie_target = 2200.0
    if bmi >= 30.0:
        calorie_target = 1700.0
    elif bmi >= 25.0:
        calorie_target = 1850.0
    elif bmi < 20.0:
        calorie_target = 2100.0

    protein_target = max(55.0, round(0.8 * bmi * 2.2, 1))

    meal_templates = [
        {
            "breakfast": "Greek yogurt + berries + flax seeds",
            "lunch": "Grilled chicken salad with olive oil dressing",
            "dinner": "Lentil soup + sauteed vegetables",
        },
        {
            "breakfast": "Oats with chia, almonds, and banana slices",
            "lunch": "Quinoa bowl with tofu and mixed greens",
            "dinner": "Baked fish + steamed broccoli + brown rice",
        },
        {
            "breakfast": "Egg-white omelet + spinach + tomato",
            "lunch": "Chickpea wrap with cucumber and yogurt dip",
            "dinner": "Paneer stir-fry with bell peppers",
        },
        {
            "breakfast": "Protein smoothie (milk, nuts, seeds)",
            "lunch": "Turkey and vegetable soup + side salad",
            "dinner": "Moong dal khichdi + sauteed greens",
        },
    ]

    for i in range(7):
        actions: List[str] = []

        if bmi > 30.0:
            actions.append("30 min brisk walk")
            actions.append("Low-GI meals")

        if stress > 7.0:
            actions.append("10 min breathing exercises")
            actions.append("Magnesium-rich foods")

        if sleep < 5.0:
            actions.append("Sleep before 11 PM")
            actions.append("No screens before bed")

        if i % 2 == 0:
            actions.append("Hydration focus")
        else:
            actions.append("Light stretching")

        meal = dict(meal_templates[i % len(meal_templates)])
        if stress > 7.0:
            meal["breakfast"] = "Magnesium-rich smoothie (banana, spinach, seeds)"
        if sleep < 5.0:
            meal["dinner"] = "Early light dinner + warm turmeric milk"
        if bmi > 30.0:
            meal["lunch"] = "High-protein low-GI bowl with leafy greens"

        day_calorie_target = int(calorie_target + (-80 if i in (0, 3, 6) else 60))
        day_protein_target = round(protein_target + (-4.0 if i % 3 == 0 else 3.0), 1)

        plan.append(
            {
                "day": f"Day {i + 1}",
                "actions": actions,
                "focus": themes[i],
                "meals": meal,
                "targets": {
                    "calories": f"{day_calorie_target} kcal",
                    "protein": f"{day_protein_target} g",
                },
            }
        )

    return plan


def _risk_simulation(bmi: float, sleep_hours: float) -> List[str]:
    lines: List[str] = []
    if bmi > 30.0:
        target_bmi = 27.5
    elif bmi >= 25.0:
        target_bmi = 24.9
    else:
        target_bmi = bmi

    if target_bmi < bmi:
        lines.append(f"If BMI reduces from {round(bmi, 1)} → {round(target_bmi, 1)}, PMOS risk may reduce")
    else:
        lines.append(f"At BMI {round(bmi, 1)} (normal range), maintaining weight supports lower PMOS/metabolic strain")

    if sleep_hours < 7.0:
        lines.append(f"If sleep improves from {round(sleep_hours, 1)}h → 7h, recovery improves")
    else:
        lines.append("If sleep stays at or above 7h, recovery and stress buffering may improve")

    return lines[:2]


def _generate_summary(
    bmi: float,
    stress_score: float,
    sleep_hours: float,
    fatigue: float,
    pms_severity: float,
    priority_focus: List[Dict[str, Any]],
    nutrition_summary: Dict[str, str],
) -> str:
    bmi_cat = _bmi_category(bmi)
    stress_cat = _stress_category(stress_score)
    sleep_cat = _sleep_category(sleep_hours)
    top = priority_focus[:2]
    top_text = ", ".join([x.get("title", x.get("priority", "")) for x in top if isinstance(x, dict) and x.get("title")]) or "weight, stress"
    return (
        f"Based on your inputs (BMI {round(bmi, 1)} = {bmi_cat}, stress {round(stress_score, 1)} = {stress_cat}, "
        f"sleep {round(sleep_hours, 1)}h = {sleep_cat}, fatigue {round(fatigue, 1)}, PMS severity {round(pms_severity, 1)}), "
        f"your top focus areas are {top_text}. "
        f"Estimated nutrition targets: {nutrition_summary.get('total_protein','?')} protein and {nutrition_summary.get('total_calories','?')} calories."
    )


def generate_action_plan(patient_data: Dict[str, Any], predictions: Dict[str, Any] | None) -> Dict[str, Any]:
    """
    Create a complete Personalized Diet & Action Plan output.

    This is heuristic guidance computed from model inputs (not medical advice).
    """

    bmi = _extract_numeric(patient_data, "bmi", default=22.0)
    stress_score = _extract_numeric(patient_data, "stress_score", default=5.0)
    sleep_hours = _extract_numeric(patient_data, "sleep_hours", default=7.0)

    fatigue = _extract_fatigue(patient_data, predictions)
    pms_severity = _extract_pms_severity(patient_data, predictions)

    priority_focus = _priority_focus(bmi, stress_score, sleep_hours, pms_severity)

    # Nutrition targets:
    # weight ≈ bmi * 2.2
    weight = bmi * 2.2
    protein_needed = 0.8 * weight

    food_recommendations, total_protein, total_calories = _select_food_recommendations(
        bmi=bmi,
        stress_score=stress_score,
        fatigue=fatigue,
        sleep_hours=sleep_hours,
        protein_needed=protein_needed,
    )

    disease_diet, disease_lifestyle = _disease_specific_guidance(predictions)
    diet_plan: List[str] = []
    if bmi > 30.0:
        diet_plan.append("Low-GI + high-protein meal structure")
    else:
        diet_plan.append("Balanced plate with portion control and protein anchoring")
    diet_plan.extend(disease_diet)

    if stress_score > 7.0:
        diet_plan.append("Magnesium-support focus (steady timing + magnesium-tag foods)")
    if fatigue > 0.0:
        diet_plan.append("Iron-support focus (iron-tag foods + pairing guidance)")
    if sleep_hours < 5.0:
        diet_plan.append("Sleep-support focus (evening D/B12/Choline-tag foods)")

    lifestyle_plan: List[str] = [
        "Keep regular meal times to reduce appetite swings and hormonal volatility",
        "Hydration + a short walk after meals",
        "Daily relaxation routine to lower perceived stress",
    ]
    lifestyle_plan.extend(disease_lifestyle)
    if sleep_hours < 5.0:
        lifestyle_plan.append("Sleep protection: consistent bedtime + reduce late caffeine/screens")

    # De-duplicate final plans.
    diet_plan = list(dict.fromkeys(diet_plan))
    lifestyle_plan = list(dict.fromkeys(lifestyle_plan))

    weekly_plan = generate_weekly_plan(patient_data)
    risk_simulation = _risk_simulation(bmi=bmi, sleep_hours=sleep_hours)

    nutrition_summary = {
        "total_protein": f"{round(total_protein, 1)}g",
        "total_calories": f"{round(total_calories, 0)} kcal",
    }

    summary = _generate_summary(
        bmi=bmi,
        stress_score=stress_score,
        sleep_hours=sleep_hours,
        fatigue=fatigue,
        pms_severity=pms_severity,
        priority_focus=priority_focus,
        nutrition_summary=nutrition_summary,
    )

    return {
        "priority_focus": priority_focus,
        "diet_plan": diet_plan,
        "food_recommendations": food_recommendations,
        "nutrition_summary": nutrition_summary,
        "lifestyle_plan": lifestyle_plan,
        "weekly_plan": weekly_plan,
        "risk_simulation": risk_simulation,
        "summary": summary,
    }


def build_action_plan(patient: Dict[str, object], disease_risks: Dict[str, Dict[str, object]]) -> Dict[str, object]:
    """
    Backward-compatible wrapper for the existing report pipeline.

    `utils.reporting.generate_report()` expects:
    - recommendations: List[str]
    - top_priorities: List[str]
    - weekly_plan: List[str]
    - risk_simulation: List[str]
    - personalized_summary: str
    """

    action = generate_action_plan(patient_data=patient, predictions=disease_risks)

    priority_focus = action.get("priority_focus") or []
    top_priorities: List[str] = []
    if isinstance(priority_focus, list):
        for item in priority_focus:
            if isinstance(item, dict) and item.get("title"):
                top_priorities.append(str(item["title"]))

    diet_plan = action.get("diet_plan") or []
    lifestyle_plan = action.get("lifestyle_plan") or []
    food_recommendations = action.get("food_recommendations") or []

    recommendations: List[str] = []
    if isinstance(diet_plan, list):
        recommendations.extend([str(x) for x in diet_plan])
    if isinstance(lifestyle_plan, list):
        recommendations.extend([str(x) for x in lifestyle_plan])
    if isinstance(food_recommendations, list) and food_recommendations:
        # Add a compact "what to eat" line per food (keeps the report concise).
        for f in food_recommendations[:4]:
            if not isinstance(f, dict):
                continue
            food_name = f.get("food", "Food")
            serving = f.get("serving", "—")
            protein = f.get("protein", "")
            calories = f.get("calories", "")
            extra = []
            if protein:
                extra.append(f"{protein}")
            if calories:
                extra.append(f"{calories}")
            meta = f" ({', '.join(extra)})" if extra else ""
            recommendations.append(f"{food_name}: {serving}{meta}")

    weekly_plan_raw = action.get("weekly_plan") or []
    weekly_plan: List[str] = []
    if isinstance(weekly_plan_raw, list):
        for day in weekly_plan_raw:
            if isinstance(day, dict):
                day_name = day.get("day", "Day")
                focus = day.get("focus", "")
                weekly_plan.append(f"{day_name} - {focus}")
            else:
                weekly_plan.append(str(day))

    return {
        "recommendations": recommendations,
        "top_priorities": top_priorities,
        "weekly_plan": weekly_plan,
        "risk_simulation": action.get("risk_simulation") or [],
        "personalized_summary": action.get("summary") or "",
    }


