from __future__ import annotations

from typing import Any, Dict, List

from utils.barcode_scanner import scan_barcode
from utils.food_detector import detect_food, group_detections
from utils.food_evaluator import evaluate_food
from utils.intelligence import generate_doctor_response


def _scaled_nutrition(nutrition: Dict[str, Any], factor: float) -> Dict[str, float]:
    return {
        "protein": float(nutrition.get("protein", 0.0) or 0.0) * factor,
        "carbs": float(nutrition.get("carbs", 0.0) or 0.0) * factor,
        "fat": float(nutrition.get("fat", 0.0) or 0.0) * factor,
        "calories": float(nutrition.get("calories", 0.0) or 0.0) * factor,
    }


def _sum_nutrition(items: List[Dict[str, Any]]) -> Dict[str, float]:
    out = {"protein": 0.0, "carbs": 0.0, "fat": 0.0, "calories": 0.0}
    for it in items:
        n = it.get("nutrition") or {}
        out["protein"] += float(n.get("protein", 0.0) or 0.0)
        out["carbs"] += float(n.get("carbs", 0.0) or 0.0)
        out["fat"] += float(n.get("fat", 0.0) or 0.0)
        out["calories"] += float(n.get("calories", 0.0) or 0.0)
    return out


def _is_valid_analysis(foods: List[str], nutrition: Dict[str, float]) -> bool:
    valid_foods = [str(f).strip() for f in foods if str(f).strip()]
    total_calories = float(nutrition.get("calories", 0.0) or 0.0)
    return bool(valid_foods) and total_calories > 0.0


def evaluate_packaged_food(barcode_payload: Dict[str, Any]) -> Dict[str, Any]:
    nutrition = barcode_payload.get("nutrition") or {}
    sugar = float(nutrition.get("sugar", 0.0) or 0.0)
    sodium = float(nutrition.get("sodium", 0.0) or 0.0)
    tags = [str(x).lower() for x in barcode_payload.get("processing_tags", [])]
    ultra_processed = any("en:palm-oil" in t or "en:emulsifier" in t or "en:e-numbers" in t for t in tags)

    reasons: List[str] = []
    if sugar >= 15:
        reasons.append("high sugar")
    if sodium >= 0.6:
        reasons.append("high sodium")
    if ultra_processed:
        reasons.append("ultra-processed additives")

    if reasons:
        return {
            "status": "Avoid",
            "risk_level": "High",
            "message": f"⚠️ This packaged product is not recommended due to {', '.join(reasons)}.",
            "reasons": reasons,
        }
    return {
        "status": "Moderate",
        "risk_level": "Mild",
        "message": "Packaged product does not trigger high-risk additive/sodium/sugar thresholds.",
        "reasons": [],
    }


def run_food_analysis_pipeline(
    image: Any,
    patient_data: Dict[str, Any] | None = None,
    weights_path: str | None = None,
    conf_threshold: float = 0.25,
) -> Dict[str, Any]:
    """
    Unified flow:
    1) barcode scan path for packaged products
    2) YOLO fallback for plated foods
    """
    patient = patient_data or {}
    barcode_payload = scan_barcode(image)
    if barcode_payload and barcode_payload.get("source") in {"openfoodfacts", "barcode_only"}:
        packaged_eval = evaluate_packaged_food(barcode_payload)
        nutrition = barcode_payload.get("nutrition") or {"protein": 0.0, "carbs": 0.0, "fat": 0.0, "calories": 0.0}
        foods = [str(barcode_payload.get("product_name", "packaged_food"))]
        meal_data = {
            "foods": foods,
            "nutrition_breakdown": nutrition,
            "risk_level": packaged_eval.get("risk_level", "Moderate"),
        }
        is_valid = _is_valid_analysis(foods, nutrition)
        if not is_valid:
            return {
                "mode": "barcode",
                "barcode": barcode_payload,
                "packaged_evaluation": packaged_eval,
                "detections": [],
                "grouped_foods": [],
                "meal_items": [],
                "nutrition_breakdown": nutrition,
                "doctor_response": "Unable to generate clinical assessment due to insufficient data",
                "risk_level": "Unavailable",
                "recommendation": "Unavailable",
                "valid_for_clinical_output": False,
                "error_message": "Nutrition validation failed: total calories are zero or no valid food item was identified.",
            }
        return {
            "mode": "barcode",
            "barcode": barcode_payload,
            "packaged_evaluation": packaged_eval,
            "detections": [],
            "grouped_foods": [],
            "meal_items": [],
            "nutrition_breakdown": nutrition,
            "doctor_response": generate_doctor_response(meal_data, patient),
            "risk_level": packaged_eval.get("risk_level", "Moderate"),
            "recommendation": packaged_eval.get("status", "Moderate"),
            "valid_for_clinical_output": True,
            "error_message": "",
        }

    detections = detect_food(image, weights_path=weights_path, conf_threshold=conf_threshold)
    grouped = group_detections(detections)
    meal_items: List[Dict[str, Any]] = []
    for g in grouped:
        food = str(g.get("food", "food"))
        status, reason, nutrition = evaluate_food(food, patient)
        scaled = _scaled_nutrition(nutrition, float(g.get("portion_multiplier_total", 1.0) or 1.0))
        meal_items.append(
            {
                "food": food,
                "count": g.get("count", 1),
                "status": status,
                "reason": reason,
                "nutrition": scaled,
                "portion_sizes": g.get("portion_sizes", []),
            }
        )

    nutrition_breakdown = _sum_nutrition(meal_items)
    recommendation = "Moderate"
    risk_level = "Moderate"
    if any(str(i.get("status")) == "Avoid" for i in meal_items):
        recommendation = "Avoid"
        risk_level = "High"
    elif meal_items and all(str(i.get("status")) == "Good" for i in meal_items):
        recommendation = "Good"
        risk_level = "Mild"
    meal_data = {
        "foods": [str(i.get("food")) for i in meal_items],
        "nutrition_breakdown": nutrition_breakdown,
        "risk_level": risk_level,
    }
    is_valid = _is_valid_analysis(meal_data["foods"], nutrition_breakdown)
    if not is_valid:
        return {
            "mode": "yolo",
            "barcode": None,
            "packaged_evaluation": None,
            "detections": detections,
            "grouped_foods": grouped,
            "meal_items": meal_items,
            "nutrition_breakdown": nutrition_breakdown,
            "doctor_response": "Unable to generate clinical assessment due to insufficient data",
            "risk_level": "Unavailable",
            "recommendation": "Unavailable",
            "valid_for_clinical_output": False,
            "error_message": "Nutrition validation failed: total calories are zero or no valid food item was identified.",
        }
    return {
        "mode": "yolo",
        "barcode": None,
        "packaged_evaluation": None,
        "detections": detections,
        "grouped_foods": grouped,
        "meal_items": meal_items,
        "nutrition_breakdown": nutrition_breakdown,
        "doctor_response": generate_doctor_response(meal_data, patient),
        "risk_level": risk_level,
        "recommendation": recommendation,
        "valid_for_clinical_output": True,
        "error_message": "",
    }
