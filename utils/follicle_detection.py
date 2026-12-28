from __future__ import annotations

from io import BytesIO
from typing import Any, Dict, List

import numpy as np
from PIL import Image


def _safe_float(v: Any, default: float = 0.0) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return float(default)


def detect_follicles_experimental(image_bytes: bytes) -> Dict[str, Any]:
    """
    Separate follicle detection pipeline (non-clinical):
    - full-frame preprocessing
    - candidate segmentation for dark, round structures
    - connected component extraction and filtering
    """
    try:
        import cv2
    except Exception:
        return {
            "available": False,
            "count": None,
            "thickness_mm": None,
            "components": [],
            "confidence": 0.0,
            "note": "OpenCV unavailable; follicle pipeline disabled.",
        }

    try:
        rgb = np.asarray(Image.open(BytesIO(image_bytes)).convert("RGB"))
        gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)

        # Speckle suppression and contrast lift (ultrasound-friendly preprocessing).
        den = cv2.bilateralFilter(gray, 7, 35, 35)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        enh = clahe.apply(den)

        # Detect anechoic-like candidates across full frame (not fixed ROI).
        thr_val = int(np.percentile(enh, 32))
        _, binary_inv = cv2.threshold(enh, thr_val, 255, cv2.THRESH_BINARY_INV)
        kernel = np.ones((3, 3), np.uint8)
        binary_inv = cv2.morphologyEx(binary_inv, cv2.MORPH_OPEN, kernel, iterations=1)
        binary_inv = cv2.morphologyEx(binary_inv, cv2.MORPH_CLOSE, kernel, iterations=1)

        num_labels, labels, stats, _centroids = cv2.connectedComponentsWithStats(binary_inv, connectivity=8)
        h, w = gray.shape[:2]
        img_area = float(max(1, h * w))

        components: List[Dict[str, Any]] = []
        for i in range(1, num_labels):
            x, y, cw, ch, area = stats[i]
            area = int(area)
            if area < 20 or area > int(0.012 * img_area):
                continue
            if cw <= 1 or ch <= 1:
                continue
            ar = max(cw / float(ch), ch / float(cw))
            if ar > 2.5:
                continue

            mask = (labels == i).astype(np.uint8) * 255
            contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            if not contours:
                continue
            c = max(contours, key=cv2.contourArea)
            per = float(cv2.arcLength(c, True))
            if per <= 0:
                continue
            circ = 4.0 * np.pi * float(area) / (per * per)
            if circ < 0.28:
                continue

            # Relative size proxy converted to pseudo-mm range (for display only).
            equiv_diam_px = float(np.sqrt(4.0 * area / np.pi))
            pseudo_mm = equiv_diam_px * 0.22
            if pseudo_mm < 1.5 or pseudo_mm > 14.0:
                continue

            components.append(
                {
                    "bbox": [int(x), int(y), int(x + cw), int(y + ch)],
                    "area_px": area,
                    "circularity": round(circ, 3),
                    "size_mm_est": round(pseudo_mm, 1),
                }
            )

        # AFC-style count proxy: keep structures in expected antral-like range.
        afc_candidates = [c for c in components if 2.0 <= _safe_float(c.get("size_mm_est")) <= 10.0]
        count = len(afc_candidates)

        # Endometrial thickness proxy from horizontal intensity transition near center.
        sobel_y = cv2.Sobel(enh, cv2.CV_64F, 0, 1, ksize=3)
        center_band = sobel_y[h // 3 : (2 * h) // 3, :]
        band_energy = np.mean(np.abs(center_band), axis=1)
        max_row = int(np.argmax(band_energy))
        local = np.abs(center_band[max(0, max_row - 8) : min(center_band.shape[0], max_row + 8), :])
        spread_px = float(np.sum(local > np.percentile(local, 72)) / max(1, local.shape[1]))
        thickness_mm = round(max(3.0, min(18.0, 4.0 + spread_px * 0.5)), 1)

        conf = 0.25 + min(0.35, 0.01 * count) + (0.1 if len(components) >= 3 else 0.0)
        return {
            "available": True,
            "count": int(count),
            "thickness_mm": float(thickness_mm),
            "components": afc_candidates,
            "confidence": round(min(0.75, conf) * 100.0, 1),
            "note": (
                "Separate experimental follicle pipeline (non-clinical). "
                "Requires validated segmentation/detection model + scale calibration for clinical AFC."
            ),
        }
    except Exception:
        return {
            "available": False,
            "count": None,
            "thickness_mm": None,
            "components": [],
            "confidence": 0.0,
            "note": "Follicle pipeline could not derive stable components from this image.",
        }
