from __future__ import annotations

from typing import Any, Dict, List


def draw_boxes(image: Any, detections: List[Dict[str, Any]], box_color: tuple[int, int, int] = (0, 255, 0)) -> Any:
    """
    Draw bounding boxes + labels on an OpenCV image.

    `image` must be a numpy array compatible with cv2.
    """

    try:
        import cv2  # lazy import
    except Exception:
        return image

    img = image.copy()

    for d in detections:
        bbox = d.get("bbox") or []
        if len(bbox) != 4:
            continue
        x1, y1, x2, y2 = [int(v) for v in bbox]
        label = str(d.get("label", "food"))
        conf = d.get("confidence")
        conf_txt = f"{float(conf) * 100:.1f}%" if conf is not None else ""
        text = f"{label} {conf_txt}".strip()

        cv2.rectangle(img, (x1, y1), (x2, y2), box_color, 2)
        cv2.putText(
            img,
            text,
            (x1, max(0, y1 - 10)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            box_color,
            2,
        )

    return img

