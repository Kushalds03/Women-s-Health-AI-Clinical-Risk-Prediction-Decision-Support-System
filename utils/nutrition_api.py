from __future__ import annotations

from functools import lru_cache
import os
from typing import Any, Dict


def _as_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return float(default)


def _normalize_food_key(food_name: str) -> str:
    return str(food_name).strip().lower()


def _estimated_nutrition(food_key: str) -> Dict[str, float]:
    """
    Last-resort estimate to prevent zero-macro outputs.
    """
    key = str(food_key).lower()
    defaults = {"protein": 8.0, "carbs": 22.0, "fat": 7.0, "calories": 180.0}
    if any(x in key for x in ["chips", "fries", "snack"]):
        return {"protein": 3.0, "carbs": 30.0, "fat": 12.0, "calories": 250.0}
    if any(x in key for x in ["drink", "cola", "soda", "juice"]):
        return {"protein": 0.1, "carbs": 10.0, "fat": 0.0, "calories": 42.0}
    if any(x in key for x in ["burger", "pizza"]):
        return {"protein": 12.0, "carbs": 28.0, "fat": 14.0, "calories": 290.0}
    if any(x in key for x in ["salad", "vegetable", "spinach"]):
        return {"protein": 2.5, "carbs": 6.0, "fat": 1.0, "calories": 45.0}
    if any(x in key for x in ["egg", "chicken", "fish", "paneer", "tofu"]):
        return {"protein": 16.0, "carbs": 2.0, "fat": 8.0, "calories": 150.0}
    return defaults


def _has_nonzero_nutrition(values: Dict[str, float]) -> bool:
    keys = ["protein", "carbs", "fat", "calories"]
    return any(float(values.get(k, 0.0) or 0.0) > 0.0 for k in keys)


def _safe_requests_get(url: str, params: Dict[str, Any], timeout_s: float = 6.0) -> Dict[str, Any] | None:
    try:
        import requests  # local import to avoid hard dependency at app import time
    except Exception:
        return None

    try:
        res = requests.get(url, params=params, timeout=timeout_s)
        if res.status_code != 200:
            return None
        payload = res.json()
        if isinstance(payload, dict):
            return payload
    except Exception:
        return None
    return None


def fetch_usda_nutrition(food_name: str, timeout_s: float = 6.0, api_key: str | None = None) -> Dict[str, float] | None:
    api_key = api_key or os.environ.get("USDA_API_KEY") or ""
    if not api_key:
        return None

    url = "https://api.nal.usda.gov/fdc/v1/foods/search"
    params = {
        "api_key": api_key,
        "query": food_name,
        "pageSize": 1,
    }
    res = _safe_requests_get(url, params=params, timeout_s=timeout_s)
    if not res:
        return None

    foods = res.get("foods") or []
    if not foods:
        return None

    nutrients = foods[0].get("foodNutrients") or []
    if not isinstance(nutrients, list):
        return None

    result = {"protein": 0.0, "carbs": 0.0, "fat": 0.0, "calories": 0.0}

    for n in nutrients:
        if not isinstance(n, dict):
            continue
        name = str(n.get("nutrientName", "")).lower()
        val = n.get("value", 0)
        if val is None:
            continue
        v = _as_float(val, 0.0)

        if "protein" in name:
            result["protein"] = v
        elif "carbohydrate" in name:
            result["carbs"] = v
        elif "fat" in name or "lipid" in name:
            # "Total lipid (fat)" is the typical label.
            result["fat"] = v
        elif "energy" in name or "calories" in name:
            result["calories"] = v

    # If we failed to map any key nutrients, treat as a miss.
    if all(result[k] == 0.0 for k in ["protein", "carbs", "fat", "calories"]):
        return None
    return result


def fetch_openfoodfacts(food_name: str, timeout_s: float = 6.0) -> Dict[str, float] | None:
    url = "https://world.openfoodfacts.org/cgi/search.pl"
    params = {
        "search_terms": food_name,
        "json": 1,
        "page_size": 1,
    }
    res = _safe_requests_get(url, params=params, timeout_s=timeout_s)
    if not res:
        return None

    products = res.get("products") or []
    if not products:
        return None

    p0 = products[0]
    if not isinstance(p0, dict):
        return None

    nutriments = p0.get("nutriments") or {}
    if not isinstance(nutriments, dict):
        return None

    return {
        "protein": _as_float(nutriments.get("proteins_100g", 0), 0.0),
        "carbs": _as_float(nutriments.get("carbohydrates_100g", 0), 0.0),
        "fat": _as_float(nutriments.get("fat_100g", 0), 0.0),
        "calories": _as_float(nutriments.get("energy-kcal_100g", 0), 0.0),
    }


@lru_cache(maxsize=256)
def _fetch_live_nutrition_cached(food_key: str) -> Dict[str, float] | None:
    """
    Cached live nutrition fetch (USDA / OpenFoodFacts).

    `food_key` must already be normalized to lowercase.
    """

    # Prefer USDA (only if key exists in env).
    usda = fetch_usda_nutrition(food_name=food_key)
    if usda:
        return usda

    return fetch_openfoodfacts(food_name=food_key)


def get_nutrition(food: str, db: Dict[str, Any]) -> Dict[str, float]:
    """
    Fetch nutrition macros for `food` with fallback to local DB.
    """

    key = _normalize_food_key(food)
    local = db.get(key) or {}

    local_result = {
        "protein": _as_float(local.get("protein", 0.0), 0.0),
        "carbs": _as_float(local.get("carbs", 0.0), 0.0),
        "fat": _as_float(local.get("fat", 0.0), 0.0),
        "calories": _as_float(local.get("calories", 0.0), 0.0),
    }

    live = _fetch_live_nutrition_cached(key)
    if live and _has_nonzero_nutrition(live):
        return live
    if _has_nonzero_nutrition(local_result):
        return local_result
    return _estimated_nutrition(key)

