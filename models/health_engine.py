from __future__ import annotations

from typing import Dict, List, Tuple, cast

import pandas as pd

from models.multimodal_fusion import fuse_all
from models.multimodal_image_predictor import analyze_image
from models.tabular_predictor import predict_all, predict_risk
from utils.reporting import generate_report


def run_patient_pipeline(upload_df: pd.DataFrame) -> Tuple[pd.DataFrame, List[Dict[str, object]], List[str]]:
    return predict_risk(upload_df)


def predict_all_pipeline(upload_df: pd.DataFrame) -> Tuple[pd.DataFrame, List[Dict[str, object]], List[str]]:
    return predict_all(upload_df)


def run_image_pipeline(image_bytes: bytes) -> Dict[str, object]:
    return analyze_image(image_bytes)


def run_report_pipeline(patient_payload: Dict[str, object]) -> Dict[str, object]:
    return generate_report(patient_payload)


def fuse_tabular_and_image(patient: Dict[str, object], image_result: Dict[str, object]) -> Dict[str, object]:
    """Multimodal fusion: supervised tabular + multi-disease ultrasound probabilities."""
    tabular = cast(Dict[str, Dict[str, object]], patient.get("disease_risks", {}) or {})
    fused = fuse_all(tabular, image_result)

    lines: List[str] = []
    review_any = False
    for disease, fx in fused.items():
        if not isinstance(fx, dict) or fx.get("fused_percent") is None:
            continue
        if fx.get("discordant"):
            review_any = True
            lines.append(
                f"{disease}: tabular {fx.get('tabular_percent')}% vs imaging {fx.get('image_percent')}% "
                f"(fused {fx.get('fused_percent')}%) — review recommended."
            )
        else:
            lines.append(
                f"{disease}: fused {fx.get('fused_percent')}% (tabular {fx.get('tabular_percent')}%, "
                f"imaging {fx.get('image_percent')}%)."
            )

    img_probs = image_result.get("disease_probabilities") or {}
    fib_img = float(img_probs.get("fibroid_probability", 0)) * 100
    fib_tab = float((tabular.get("Fibroid") or {}).get("risk_percent", 0))

    status = "Multimodal fusion complete."
    if not image_result.get("inference_ran"):
        status = "Imaging models not fully loaded — tabular scores used where imaging absent."
    if review_any:
        status += " ⚠ Clinical review recommended for discordant modalities."

    return {
        "fusion_status": status,
        "fusion_details": lines,
        "per_disease_fusion": fused,
        "multimodal_fibroid_index": fused.get("Fibroid", {}).get("fused_percent", fib_tab),
        "fusion_formula": "weighted_average (disease-specific image weights)",
        "fusion_summary": "; ".join(lines[:4]) if lines else status,
        "imaging_primary_finding": image_result.get("primary_finding"),
        "imaging_primary_probability": image_result.get("primary_probability"),
        "fibroid_image_percent": round(fib_img, 1),
        "fibroid_tabular_percent": round(fib_tab, 1),
    }
