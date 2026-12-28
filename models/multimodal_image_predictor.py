"""
Multi-disease ultrasound pipeline: YOLOv11 detection → ROI → ViT classification → explainability.

Falls back to legacy EfficientNet fibroid CNN when YOLO/ViT artifacts are absent.
"""
from __future__ import annotations

import json
import os
from io import BytesIO
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw

from models.image_predictor import analyze_image as legacy_analyze_image
from utils.image_explainability import (
    build_explanation_bundle,
    saliency_fallback,
    vit_attention_overlay,
)

ROOT = Path(__file__).resolve().parents[1]
YOLO_DEFAULT = ROOT / "models" / "artifacts" / "ultrasound_yolo11" / "weights" / "best.pt"
VIT_CKPT = ROOT / "models" / "artifacts" / "vit_ultrasound" / "classifier.pt"
VIT_CONFIG = ROOT / "models" / "artifacts" / "vit_ultrasound" / "config.json"

DISEASE_PROB_KEYS = [
    "fibroid_probability",
    "pcos_probability",
    "ovarian_cyst_probability",
    "endometriosis_probability",
    "normal_probability",
]

_YOLO = None
_VIT = None
_VIT_META: Dict[str, Any] = {}


def _yolo_weights() -> Path:
    env = os.environ.get("WH_US_YOLO_WEIGHTS", "").strip()
    if env:
        return Path(env)
    return YOLO_DEFAULT


def _load_yolo() -> Any:
    global _YOLO
    if _YOLO is not None:
        return _YOLO
    path = _yolo_weights()
    if not path.exists():
        return None
    try:
        from ultralytics import YOLO
        _YOLO = YOLO(str(path))
        return _YOLO
    except Exception:
        return None


def _load_vit() -> Tuple[Any, Dict[str, Any]]:
    global _VIT, _VIT_META
    if _VIT is not None:
        return _VIT, _VIT_META
    if not VIT_CKPT.exists():
        return None, {}
    try:
        import torch
        from transformers import ViTForImageClassification
    except ImportError:
        return None, {}

    ckpt = torch.load(VIT_CKPT, map_location="cpu")
    _VIT_META = {
        "class_names": ckpt.get("class_names", []),
        "model_name": ckpt.get("model_name", "google/vit-base-patch16-224"),
    }
    num_labels = int(ckpt.get("num_labels", len(_VIT_META["class_names"])))
    model = ViTForImageClassification.from_pretrained(
        _VIT_META["model_name"],
        num_labels=num_labels,
        ignore_mismatched_sizes=True,
    )
    model.load_state_dict(ckpt["model_state"])
    model.eval()
    _VIT = model
    return _VIT, _VIT_META


def _preprocess_vit(image: Image.Image) -> Any:
    import torch
    from torchvision import transforms
    tf = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.5, 0.5, 0.5], std=[0.5, 0.5, 0.5]),
    ])
    return tf(image).unsqueeze(0)


def run_yolo_detection(image_bytes: bytes, conf: float = 0.25) -> List[Dict[str, Any]]:
    model = _load_yolo()
    if model is None:
        return []
    img = Image.open(BytesIO(image_bytes)).convert("RGB")
    results = model.predict(np.asarray(img), conf=conf, verbose=False)
    detections: List[Dict[str, Any]] = []
    for r in results:
        names = r.names or {}
        if r.boxes is None:
            continue
        for box in r.boxes:
            cls_id = int(box.cls[0])
            detections.append({
                "class": str(names.get(cls_id, cls_id)).lower().replace(" ", "_"),
                "confidence": round(float(box.conf[0]), 4),
                "bbox": [round(float(x), 2) for x in box.xyxy[0].tolist()],
            })
    return detections


def _draw_detections(image: Image.Image, detections: List[Dict[str, Any]]) -> Image.Image:
    out = image.copy()
    draw = ImageDraw.Draw(out)
    for det in detections:
        bbox = det.get("bbox") or []
        if len(bbox) != 4:
            continue
        x1, y1, x2, y2 = bbox
        draw.rectangle([x1, y1, x2, y2], outline="#ff6b6b", width=3)
        draw.text((x1, max(0, y1 - 12)), f"{det.get('class')} {float(det.get('confidence', 0)):.2f}", fill="#ff6b6b")
    return out


def _crop_roi(image: Image.Image, detections: List[Dict[str, Any]]) -> Image.Image:
    if not detections:
        return image
    best = max(detections, key=lambda d: float(d.get("confidence", 0)))
    x1, y1, x2, y2 = [int(v) for v in best["bbox"]]
    x1, y1 = max(0, x1), max(0, y1)
    return image.crop((x1, y1, x2, y2)).resize((224, 224))


def _class_to_probabilities(class_names: List[str], probs: np.ndarray) -> Dict[str, float]:
    mapping = {
        "normal": "normal_probability",
        "fibroid": "fibroid_probability",
        "pcos": "pcos_probability",
        "ovarian_cyst": "ovarian_cyst_probability",
        "cyst": "ovarian_cyst_probability",
        "endometriosis": "endometriosis_probability",
        "endo": "endometriosis_probability",
    }
    out = {k: 0.0 for k in DISEASE_PROB_KEYS}
    for name, p in zip(class_names, probs):
        key = mapping.get(str(name).lower().replace(" ", "_"))
        if key:
            out[key] = float(p)
    return out


def run_vit_classifier(image_bytes: bytes, detections: List[Dict[str, Any]]) -> Dict[str, Any]:
    model, meta = _load_vit()
    if model is None:
        return {"available": False, "probabilities": {}, "predicted_class": None}

    import torch
    base = Image.open(BytesIO(image_bytes)).convert("RGB")
    roi = _crop_roi(base, detections)
    tensor = _preprocess_vit(roi)
    with torch.no_grad():
        logits = model(pixel_values=tensor).logits
        prob = torch.softmax(logits, dim=1).cpu().numpy()[0]

    class_names = list(meta.get("class_names", []))
    pred_idx = int(np.argmax(prob))
    predicted = class_names[pred_idx] if pred_idx < len(class_names) else str(pred_idx)
    disease_probs = _class_to_probabilities(class_names, prob)

    return {
        "available": True,
        "probabilities": disease_probs,
        "predicted_class": predicted,
        "confidence": round(float(prob[pred_idx]), 4),
        "class_names": class_names,
        "raw_probs": [round(float(x), 4) for x in prob],
    }


def _merge_legacy_fibroid(result: Dict[str, Any], disease_probs: Dict[str, float]) -> Dict[str, float]:
    out = dict(disease_probs)
    if result.get("source") == "cnn_model":
        abn = float(result.get("abnormal_probability", 0)) / 100.0
        if abn > out.get("fibroid_probability", 0):
            out["fibroid_probability"] = abn
    return out


def analyze_ultrasound(image_bytes: bytes) -> Dict[str, Any]:
    """
    Full multi-disease imaging analysis object for Streamlit and fusion layer.
    """
    base_img = Image.open(BytesIO(image_bytes)).convert("RGB")
    pipeline = ["preprocess"]

    detections = run_yolo_detection(image_bytes)
    if detections:
        pipeline.append("yolo11_detection")
    else:
        pipeline.append("yolo11_skipped")

    vit_out = run_vit_classifier(image_bytes, detections)
    disease_probs = dict(vit_out.get("probabilities") or {})
    if vit_out.get("available"):
        pipeline.append("vit_classification")
    else:
        pipeline.append("vit_skipped")

    legacy = legacy_analyze_image(image_bytes)
    disease_probs = _merge_legacy_fibroid(legacy, disease_probs)
    if legacy.get("source") == "cnn_model":
        pipeline.append("legacy_efficientnet_fallback")

    if not disease_probs:
        disease_probs = {
            "fibroid_probability": float(legacy.get("abnormal_probability", 0)) / 100.0,
            "normal_probability": 1.0 - float(legacy.get("abnormal_probability", 0)) / 100.0,
            "pcos_probability": 0.0,
            "ovarian_cyst_probability": 0.0,
            "endometriosis_probability": 0.0,
        }

    annotated = _draw_detections(base_img, detections) if detections else legacy.get("annotated_image", base_img)
    if isinstance(annotated, np.ndarray):
        annotated = Image.fromarray(annotated)

    attention_img = vit_attention_overlay(image_bytes)
    explain = build_explanation_bundle(
        image_bytes,
        disease_probs,
        detections,
        attention_image=attention_img,
    )

    primary = max(
        [(k, v) for k, v in disease_probs.items() if k != "normal_probability"],
        key=lambda t: t[1],
        default=("normal_probability", disease_probs.get("normal_probability", 0)),
    )

    return {
        "pipeline": pipeline,
        "source": "multimodal_ultrasound" if vit_out.get("available") or detections else legacy.get("source", "placeholder"),
        "inference_ran": vit_out.get("available") or legacy.get("inference_ran", False) or bool(detections),
        "detections": detections,
        "detected_regions": detections,
        "vit": vit_out,
        "legacy_fibroid": legacy,
        "disease_probabilities": disease_probs,
        "fibroid_probability": disease_probs.get("fibroid_probability", 0.0),
        "pcos_probability": disease_probs.get("pcos_probability", 0.0),
        "ovarian_cyst_probability": disease_probs.get("ovarian_cyst_probability", 0.0),
        "endometriosis_probability": disease_probs.get("endometriosis_probability", 0.0),
        "normal_probability": disease_probs.get("normal_probability", 0.0),
        "primary_finding": primary[0].replace("_probability", "").replace("_", " ").title(),
        "primary_probability": round(float(primary[1]) * 100, 1),
        "annotated_image": annotated,
        "attention_image": explain.get("attention_image"),
        "explanation": explain,
        "explanation_text": "; ".join(explain.get("evidence", [])),
        # backward compat keys
        "label": "abnormal" if disease_probs.get("fibroid_probability", 0) >= 0.5 else "normal",
        "human_label": _human_label(disease_probs),
        "confidence": max(
            disease_probs.get("fibroid_probability", 0),
            disease_probs.get("pcos_probability", 0),
            disease_probs.get("ovarian_cyst_probability", 0),
        ) * 100,
    }


def _human_label(probs: Dict[str, float]) -> str:
    items = [
        ("Fibroid", probs.get("fibroid_probability", 0)),
        ("PMOS pattern", probs.get("pcos_probability", 0)),
        ("Ovarian cyst", probs.get("ovarian_cyst_probability", 0)),
        ("Endometriosis indicator", probs.get("endometriosis_probability", 0)),
    ]
    best = max(items, key=lambda x: x[1])
    if best[1] < 0.4:
        return "No dominant pathology pattern"
    return f"Suspicious for {best[0]}"


def analyze_image(image_bytes: bytes) -> Dict[str, Any]:
    """Drop-in replacement for models.image_predictor.analyze_image."""
    return analyze_ultrasound(image_bytes)
