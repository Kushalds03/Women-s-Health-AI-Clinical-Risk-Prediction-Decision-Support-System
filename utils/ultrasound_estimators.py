from __future__ import annotations

from io import BytesIO
from typing import Any, Dict

import numpy as np
from PIL import Image


def _safe_float(v: Any, default: float = 0.0) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return float(default)


def estimate_ultrasound_measurements(image_bytes: bytes) -> Dict[str, Any]:
    """
    Experimental non-diagnostic estimators for follicle count and endometrial thickness.
    This is additive and failure-safe: returns placeholders if estimation fails.
    """
    try:
        import cv2
    except Exception:
        return {
            "available": False,
            "follicle_count_estimate": None,
            "endometrial_thickness_mm_estimate": None,
            "confidence": 0.0,
            "note": "OpenCV unavailable; measurement estimator disabled.",
        }

    try:
        image = Image.open(BytesIO(image_bytes)).convert("RGB")
        arr = np.asarray(image)
        h, w = arr.shape[:2]
        x1, y1 = int(w * 0.32), int(h * 0.30)
        x2, y2 = int(w * 0.70), int(h * 0.72)
        roi = arr[y1:y2, x1:x2]
        if roi.size == 0:
            raise ValueError("Empty ROI")

        gray = cv2.cvtColor(roi, cv2.COLOR_RGB2GRAY)
        blur = cv2.GaussianBlur(gray, (5, 5), 0)

        # Follicle proxy: dark circular-ish contours in ROI.
        _, th = cv2.threshold(blur, int(np.percentile(blur, 40)), 255, cv2.THRESH_BINARY_INV)
        th = cv2.morphologyEx(th, cv2.MORPH_OPEN, np.ones((3, 3), dtype=np.uint8))
        contours, _ = cv2.findContours(th, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        follicle_like = 0
        for c in contours:
            area = float(cv2.contourArea(c))
            if area < 18 or area > 1200:
                continue
            perimeter = float(cv2.arcLength(c, True))
            if perimeter <= 0:
                continue
            circularity = 4.0 * np.pi * area / (perimeter * perimeter)
            if 0.35 <= circularity <= 1.35:
                follicle_like += 1
        follicle_like = int(max(0, min(45, follicle_like)))

        # Endometrial thickness proxy: strongest horizontal bright band near central ROI.
        sobel_y = cv2.Sobel(blur, cv2.CV_64F, 0, 1, ksize=3)
        energy = np.mean(np.abs(sobel_y), axis=1)
        band_row = int(np.argmax(energy))
        band_strength = _safe_float(np.max(energy), 0.0)
        # Convert pixel band spread into pseudo-mm with conservative scale.
        local = np.abs(sobel_y[max(0, band_row - 10): min(sobel_y.shape[0], band_row + 10), :])
        spread_px = _safe_float(np.sum(local > np.percentile(local, 70)) / max(1, local.shape[1]), 0.0)
        endo_mm = round(max(3.0, min(18.0, spread_px * 0.45 + 4.5)), 1)

        # Confidence is intentionally conservative.
        conf = float(max(0.15, min(0.65, 0.22 + 0.01 * min(25, follicle_like) + 0.08 * (band_strength > 20))))

        return {
            "available": True,
            "follicle_count_estimate": follicle_like,
            "endometrial_thickness_mm_estimate": endo_mm,
            "confidence": round(conf * 100.0, 1),
            "note": (
                "Experimental CV heuristic only (non-diagnostic). "
                "Use dedicated segmentation and calibrated scale for clinical measurements."
            ),
        }
    except Exception:
        return {
            "available": False,
            "follicle_count_estimate": None,
            "endometrial_thickness_mm_estimate": None,
            "confidence": 0.0,
            "note": "Estimator could not extract stable landmarks from this scan.",
        }
