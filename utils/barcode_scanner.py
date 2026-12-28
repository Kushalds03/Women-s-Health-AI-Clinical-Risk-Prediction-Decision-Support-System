from __future__ import annotations

from typing import Any, Dict


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return float(default)


def _safe_get_json(url: str, timeout_s: float = 8.0) -> Dict[str, Any] | None:
    try:
        import requests
    except Exception:
        return None

    try:
        res = requests.get(url, timeout=timeout_s)
        if res.status_code != 200:
            return None
        payload = res.json()
        return payload if isinstance(payload, dict) else None
    except Exception:
        return None


def _extract_packaged_food_payload(product: Dict[str, Any]) -> Dict[str, Any]:
    nutriments = product.get("nutriments") or {}
    if not isinstance(nutriments, dict):
        nutriments = {}
    return {
        "product_name": str(product.get("product_name") or product.get("generic_name") or "Unknown product"),
        "ingredients": str(product.get("ingredients_text") or "Ingredients not available"),
        "nutrition": {
            "protein": _safe_float(nutriments.get("proteins_100g", 0.0), 0.0),
            "carbs": _safe_float(nutriments.get("carbohydrates_100g", 0.0), 0.0),
            "fat": _safe_float(nutriments.get("fat_100g", 0.0), 0.0),
            "calories": _safe_float(nutriments.get("energy-kcal_100g", 0.0), 0.0),
            "sugar": _safe_float(nutriments.get("sugars_100g", 0.0), 0.0),
            "sodium": _safe_float(nutriments.get("sodium_100g", 0.0), 0.0),
        },
        "processing_tags": product.get("ingredients_analysis_tags") or [],
    }


def scan_barcode(image: Any) -> Dict[str, Any] | None:
    """
    Detect a barcode/QR-like code and fetch product nutrition from OpenFoodFacts.
    """
    try:
        import cv2
    except Exception:
        return None
    try:
        from pyzbar.pyzbar import decode
    except Exception:
        return None

    if image is None:
        return None

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(getattr(image, "shape", ())) == 3 else image
    decoded = decode(gray)
    if not decoded:
        return None

    barcode_value = str(decoded[0].data.decode("utf-8")).strip()
    if not barcode_value:
        return None

    url = f"https://world.openfoodfacts.org/api/v0/product/{barcode_value}.json"
    payload = _safe_get_json(url)
    if not payload:
        return {"barcode": barcode_value, "source": "barcode_only"}

    status = int(payload.get("status", 0) or 0)
    if status != 1:
        return {"barcode": barcode_value, "source": "barcode_only"}

    product = payload.get("product") or {}
    if not isinstance(product, dict):
        return {"barcode": barcode_value, "source": "barcode_only"}

    extracted = _extract_packaged_food_payload(product)
    extracted["barcode"] = barcode_value
    extracted["source"] = "openfoodfacts"
    return extracted
