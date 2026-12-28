from __future__ import annotations

from typing import Any, Dict, List

from utils.food_evaluator import evaluate_food
from utils.food_mapper import map_food
from utils.nutrition_api import fetch_openfoodfacts
from utils.nutrition_api import get_nutrition
from utils.nutrition_db import nutrition_db


def _metric(patient: Dict[str, Any] | None, key: str, default: float) -> float:
    if not isinstance(patient, dict):
        return float(default)
    if key in patient:
        try:
            return float(patient.get(key, default))
        except (TypeError, ValueError):
            return float(default)
    clinical = patient.get("clinical_inputs", {})
    if isinstance(clinical, dict):
        try:
            return float(clinical.get(key, default))
        except (TypeError, ValueError):
            return float(default)
    return float(default)


def hero_alert_from_patient(patient: Dict[str, Any] | None) -> Dict[str, str] | None:
    disease_risks = (patient or {}).get("disease_risks") or {}
    pcos = disease_risks.get("PCOS") or {}
    pcos_risk = float(pcos.get("risk_percent", 0.0) or 0.0)
    stress = _metric(patient, "stress_score", 5.0)
    sleep = _metric(patient, "sleep_hours", 7.0)
    if pcos_risk > 80:
        return {
            "title": "⚠️ HIGH PMOS RISK",
            "subtitle": "Immediate lifestyle and diet intervention required",
        }
    if stress > 8:
        return {
            "title": "⚠️ HIGH STRESS LEVEL",
            "subtitle": "Stress regulation required",
        }
    if sleep < 5:
        return {
            "title": "⚠️ CRITICAL SLEEP DEFICIT",
            "subtitle": "Sleep recovery needed urgently",
        }
    return None


def analyze_food_list(foods: List[str], patient: Dict[str, Any] | None) -> Dict[str, Any]:
    items: List[Dict[str, Any]] = []
    totals = {"protein": 0.0, "carbs": 0.0, "fat": 0.0, "calories": 0.0}
    for f in foods:
        mapped = map_food(str(f))
        status, reason, nutrition = evaluate_food(mapped, patient)
        for k in totals:
            totals[k] += float(nutrition.get(k, 0.0) or 0.0)
        items.append(
            {
                "food": mapped,
                "status": status,
                "reason": reason,
                "nutrition": nutrition,
            }
        )

    avoid_count = sum(1 for i in items if str(i["status"]).lower() == "avoid")
    good_count = sum(1 for i in items if str(i["status"]).lower() == "good")
    risk_level = "MODERATE"
    if avoid_count > 0 or totals["fat"] >= 35 or totals["calories"] >= 850:
        risk_level = "HIGH"
    elif items and good_count == len(items):
        risk_level = "LOW"

    advice = "Add fiber and lean protein to stabilize glucose response."
    if risk_level == "HIGH":
        advice = "Reduce refined carbs and high sodium snacks; shift to high-fiber whole foods."
    alternatives = [
        "Replace soft drinks with lemon water",
        "Replace fried snacks with roasted options",
        "Prefer whole-grain versions of refined foods",
    ]
    insight = (
        "This meal may increase insulin spikes due to refined carbs."
        if risk_level != "LOW"
        else "This meal supports metabolic stability with a balanced macro profile."
    )
    return {
        "items": items,
        "totals": totals,
        "risk_level": risk_level,
        "insight": insight,
        "advice": advice,
        "alternatives": alternatives,
    }


def calculate_health_score(patient: Dict[str, Any] | None, diet_quality_score: float) -> int:
    sleep = _metric(patient, "sleep_hours", 7.0)
    stress = _metric(patient, "stress_score", 5.0)
    sleep_component = min(100.0, max(0.0, (sleep / 8.0) * 100.0))
    stress_component = min(100.0, max(0.0, ((10.0 - stress) / 10.0) * 100.0))
    score = 0.45 * diet_quality_score + 0.30 * sleep_component + 0.25 * stress_component
    return int(max(0, min(100, round(score))))


def calculate_health_score_simple(patient: Dict[str, Any] | None) -> int:
    bmi = _metric(patient, "bmi", 24.0)
    stress_score = _metric(patient, "stress_score", 5.0)
    sleep_hours = _metric(patient, "sleep_hours", 7.0)
    score = int((100 - bmi * 2.0) * 0.3 + (10.0 - stress_score) * 5.0 + sleep_hours * 5.0)
    return max(0, min(score, 100))


def weekly_health_trend(today_score: int, stress: float, sleep: float) -> List[Dict[str, float]]:
    trend = []
    for idx, day in enumerate(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]):
        drift = (sleep - 6.5) * 1.4 - (stress - 6.0) * 1.1
        score = max(30.0, min(98.0, today_score - 6 + idx * 1.4 + drift))
        trend.append({"day": day, "score": round(score, 1)})
    return trend


def packaged_food_from_text(name: str) -> Dict[str, Any]:
    mapped = map_food(name)
    live = fetch_openfoodfacts(mapped) or {}
    sugar = 0.0
    sodium = 0.0
    additives = "unknown"
    if mapped in {"chips", "soft_drink"}:
        sugar = 18.0 if mapped == "soft_drink" else 3.0
        sodium = 0.7 if mapped == "chips" else 0.05
        additives = "high"
    risk = "MODERATE"
    if sugar >= 15 or sodium >= 0.6 or additives == "high":
        risk = "AVOID"
    payload = {
        "name": mapped,
        "nutrition": {
            "calories": float(live.get("calories", 0.0) or 0.0),
            "protein": float(live.get("protein", 0.0) or 0.0),
            "carbs": float(live.get("carbs", 0.0) or 0.0),
            "fat": float(live.get("fat", 0.0) or 0.0),
            "sugar": sugar,
            "sodium": sodium,
        },
        "additives": additives,
        "risk": risk,
    }
    return payload


def get_food_nutrition(name: str) -> Dict[str, float]:
    mapped = map_food(name)
    return get_nutrition(mapped, nutrition_db)


def evaluate_food_nutrition(nutrition: Dict[str, Any], _profile: Dict[str, Any] | None) -> tuple[str, str]:
    calories = float(nutrition.get("calories", 0.0) or 0.0)
    protein = float(nutrition.get("protein", 0.0) or 0.0)
    if calories > 500:
        return "🔴 AVOID", "High calorie load may worsen metabolic risk"
    if protein < 5:
        return "🟡 MODERATE", "Low protein - may not support satiety"
    return "🟢 SAFE", "Balanced for your condition"


def verdict_from_status(status: str) -> str:
    s = str(status).strip().lower()
    if s == "good":
        return "🟢 SAFE"
    if s == "avoid":
        return "🔴 AVOID"
    return "🟡 MODERATE"


def balancing_advice(food_name: str, nutrition: Dict[str, Any], profile: Dict[str, Any] | None) -> str:
    food = map_food(food_name)
    carbs = float(nutrition.get("carbs", 0.0) or 0.0)
    fat = float(nutrition.get("fat", 0.0) or 0.0)
    stress = _metric(profile, "stress_score", 5.0)
    if food == "pizza":
        return "If eaten, add fiber and reduce dinner carbs; choose thin whole-wheat base."
    if food == "soft_drink":
        return "Replace with lemon water or unsweetened beverage to reduce glucose spikes."
    if fat >= 20:
        return "Pair with salad and lean protein, and keep next meal lower-fat."
    if carbs >= 35 and stress >= 7:
        return "Add protein and vegetables to blunt stress-related glycemic variability."
    return "Maintain balanced portions and pair with high-fiber vegetables."


def ai_chat_reply(query: str, patient: Dict[str, Any] | None) -> str:
    q = str(query).strip().lower()
    known_foods = [
        "pizza",
        "burger",
        "coke",
        "soft_drink",
        "chips",
        "salad",
        "rice",
        "egg",
        "oats",
    ]
    matched = [f for f in known_foods if f in q]
    if not matched:
        stress = _metric(patient, "stress_score", 5.0)
        sleep = _metric(patient, "sleep_hours", 7.0)
        return (
            f"Verdict: MODERATE. Reason: With stress {stress:.1f}/10 and sleep {sleep:.1f}h, keep meals low in refined carbs. "
            "Better alternative: plate half vegetables, add lean protein, and avoid sugary drinks."
        )
    food = map_food(matched[0])
    status, reason, _nutrition = evaluate_food(food, patient)
    verdict = "SAFE" if status == "Good" else ("MODERATE" if status == "Moderate" else "AVOID")
    alt = (
        "whole-grain + protein topping"
        if food in {"pizza", "burger"}
        else ("lemon water or unsweetened buttermilk" if food == "soft_drink" else "roasted high-fiber snack")
    )
    return f"{food.capitalize()} is {verdict} for your profile. Reason: {reason} Better alternative: {alt}."


def generate_ai_response(user_input: str, user_profile: Dict[str, Any] | None) -> str:
    return ai_chat_reply(user_input, user_profile)


def format_ai_doctor_response(user_input: str, user_profile: Dict[str, Any] | None) -> Dict[str, Any]:
    query = str(user_input or "").strip().lower()
    known_foods = ["pizza", "burger", "coke", "soft_drink", "chips", "salad", "rice", "egg", "oats"]
    matched = next((f for f in known_foods if f in query), "meal")
    mapped_food = map_food(matched)

    if mapped_food != "meal":
        status, reason, nutrition = evaluate_food(mapped_food, user_profile)
        verdict = verdict_from_status(status)
    else:
        nutrition = {"calories": 220.0, "protein": 10.0, "carbs": 24.0, "fat": 8.0}
        verdict = "🟡 MODERATE"
        reason = "Meal context suggests moderate glycemic and lipid impact without specific food classification."

    stress = _metric(user_profile, "stress_score", 5.0)
    bmi = _metric(user_profile, "bmi", 24.0)
    risk_points = [
        "May increase insulin response slightly" if float(nutrition.get("carbs", 0.0) or 0.0) >= 25 else "Carbohydrate load is relatively controlled",
        "Acceptable for current BMI profile; monitor portion size" if bmi < 30 else "With elevated BMI, portion control and fiber pairing are strongly advised",
    ]
    advice = [
        "Pair with fiber (salad or vegetables)",
        "Add lean protein source to improve satiety",
        "Avoid sugary drinks with this meal",
    ]
    alternatives = [
        "Whole wheat version",
        "Paneer or chicken topping",
    ]
    quick_summary = (
        "You can take this occasionally, but improve protein balance."
        if verdict != "🔴 AVOID"
        else "This is not ideal for your profile today; choose a lower-calorie, higher-fiber option."
    )

    raw_text = generate_ai_response(user_input, user_profile)
    return {
        "verdict": verdict,
        "nutrition": {
            "calories": float(nutrition.get("calories", 0.0) or 0.0),
            "protein": float(nutrition.get("protein", 0.0) or 0.0),
            "carbs": float(nutrition.get("carbs", 0.0) or 0.0),
            "fat": float(nutrition.get("fat", 0.0) or 0.0),
        },
        "risk_interpretation": [reason] + risk_points,
        "advice": advice,
        "alternatives": alternatives,
        "quick_summary": quick_summary,
        "raw_text": raw_text,
        "confidence_note": f"Based on your metabolic profile (stress {stress:.1f}/10, BMI {bmi:.1f}).",
    }
