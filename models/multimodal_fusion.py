"""Fuse tabular supervised predictions with ultrasound disease probabilities."""
from __future__ import annotations

from typing import Dict, List, Optional


# Default imaging weight when both modalities present (tune per disease in research)
DEFAULT_IMAGE_WEIGHT = {
    "PCOS": 0.55,
    "Fibroid": 0.50,
    "Thyroid": 0.25,
    "Prolactin Disorder": 0.30,
    "Ovarian Cyst": 0.60,
    "Endometriosis": 0.45,
}

IMAGE_KEY_MAP = {
    "PCOS": "pcos_probability",
    "Fibroid": "fibroid_probability",
    "Endometriosis": "endometriosis_probability",
    "Ovarian Cyst": "ovarian_cyst_probability",
}


def fuse_disease(
    disease: str,
    tabular_pct: Optional[float],
    image_prob: Optional[float],
    image_weight: Optional[float] = None,
) -> Dict[str, object]:
    t = float(tabular_pct) if tabular_pct is not None else None
    i = float(image_prob) * 100.0 if image_prob is not None else None
    w = image_weight if image_weight is not None else DEFAULT_IMAGE_WEIGHT.get(disease, 0.4)

    if t is None and i is None:
        return {"fused_percent": None, "method": "none", "discordant": False}
    if t is None:
        return {"fused_percent": round(i, 1), "method": "image_only", "tabular_percent": None, "image_percent": i, "discordant": False}
    if i is None:
        return {"fused_percent": round(t, 1), "method": "tabular_only", "tabular_percent": t, "image_percent": None, "discordant": False}

    fused = (1 - w) * t + w * i
    diff = abs(t - i)
    return {
        "fused_percent": round(fused, 1),
        "tabular_percent": round(t, 1),
        "image_percent": round(i, 1),
        "image_weight": w,
        "difference": round(diff, 1),
        "method": "weighted_average",
        "discordant": diff > 20.0,
        "status": "Clinical Review Recommended" if diff > 20.0 else "Aligned",
    }


def fuse_all(
    tabular_risks: Dict[str, Dict[str, object]],
    image_result: Dict[str, object],
) -> Dict[str, Dict[str, object]]:
    probs = image_result.get("disease_probabilities") or image_result
    out: Dict[str, Dict[str, object]] = {}
    for disease, tab in tabular_risks.items():
        if not isinstance(tab, dict):
            continue
        img_key = IMAGE_KEY_MAP.get(disease)
        img_p = float(probs.get(img_key, 0)) if img_key and probs.get(img_key) is not None else None
        tab_pct = tab.get("risk_percent")
        if tab_pct is None and tab.get("probability") is not None:
            tab_pct = float(tab["probability"]) * 100.0
        out[disease] = fuse_disease(disease, float(tab_pct) if tab_pct is not None else None, img_p)
    return out
