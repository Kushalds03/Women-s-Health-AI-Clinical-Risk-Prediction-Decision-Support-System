from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List

from utils.food_mapper import map_food


model_cache: Dict[str, Any] = {}


def _repo_root() -> Path:
    # utils/food_detector.py -> repo root is two parents up (utils -> repo)
    return Path(__file__).resolve().parents[1]


def _default_weights_path() -> Path:
    return _repo_root() / "runs" / "detect" / "food_detector" / "weights" / "best.pt"


def load_model(weights_path: str | Path) -> Any:
    normalized_path = str(Path(weights_path))
    if normalized_path in model_cache:
        return model_cache[normalized_path]

    if not os.path.exists(normalized_path):
        return None

    try:
        from ultralytics import YOLO  # lazy import
    except Exception:
        return None

    model_cache[normalized_path] = YOLO(normalized_path)
    return model_cache[normalized_path]


def detect_food(
    image: Any,
    weights_path: str | Path | None = None,
    conf_threshold: float = 0.25,
) -> List[Dict[str, Any]]:
    """
    Detect food items in a single image using a custom YOLO model.

    Returns list of:
      {label, confidence, bbox:[x1,y1,x2,y2]}
    """

    active_weights = weights_path or _default_weights_path()
    model = load_model(active_weights)
    if model is None:
        # Graceful: no weights or ultralytics missing.
        return []

    # YOLO can handle numpy arrays.
    results = model(image, conf=float(conf_threshold))
    if not results:
        return []

    res0 = results[0]
    boxes = getattr(res0, "boxes", None)
    if boxes is None:
        return []

    detections: List[Dict[str, Any]] = []
    model_names = getattr(model, "names", {}) or {}

    h, w = image.shape[:2] if hasattr(image, "shape") else (0, 0)
    image_area = float(max(1, h * w))

    for box in boxes:
        try:
            cls_id = int(box.cls[0])
            raw_label = str(model_names.get(cls_id, cls_id))
            label = map_food(raw_label)
            conf = float(box.conf[0])
            xyxy = box.xyxy[0].tolist()  # [x1,y1,x2,y2]
            x1, y1, x2, y2 = [float(v) for v in xyxy]
            box_area = max(0.0, (x2 - x1)) * max(0.0, (y2 - y1))
            area_ratio = box_area / image_area
            if area_ratio >= 0.22:
                portion = "large"
            elif area_ratio >= 0.1:
                portion = "medium"
            else:
                portion = "small"
            detections.append(
                {
                    "label": label,
                    "raw_label": raw_label,
                    "confidence": conf,
                    "bbox": xyxy,
                    "portion_size": portion,
                    "portion_multiplier": {"small": 1.0, "medium": 1.5, "large": 2.0}[portion],
                }
            )
        except Exception:
            continue

    detections.sort(key=lambda d: d["confidence"], reverse=True)
    return detections


def group_detections(detections: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    grouped: Dict[str, Dict[str, Any]] = {}
    for d in detections:
        label = str(d.get("label", "")).strip().lower()
        if not label:
            continue
        slot = grouped.setdefault(
            label,
            {
                "food": label,
                "count": 0,
                "avg_confidence": 0.0,
                "portion_multiplier_total": 0.0,
                "portion_sizes": [],
                "raw_labels": [],
                "detections": [],
            },
        )
        slot["count"] += 1
        slot["avg_confidence"] += float(d.get("confidence", 0.0) or 0.0)
        slot["portion_multiplier_total"] += float(d.get("portion_multiplier", 1.0) or 1.0)
        slot["portion_sizes"].append(str(d.get("portion_size", "small")))
        if d.get("raw_label"):
            slot["raw_labels"].append(str(d["raw_label"]))
        slot["detections"].append(d)

    grouped_items = []
    for item in grouped.values():
        if item["count"] > 0:
            item["avg_confidence"] = item["avg_confidence"] / float(item["count"])
        grouped_items.append(item)
    grouped_items.sort(key=lambda g: (g["count"], g["avg_confidence"]), reverse=True)
    return grouped_items

