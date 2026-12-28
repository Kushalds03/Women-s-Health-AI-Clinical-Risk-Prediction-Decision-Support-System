from __future__ import annotations

import json
from io import BytesIO
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
from PIL import Image

try:
    import tensorflow as tf
except Exception:  # pragma: no cover
    tf = None


MODEL_PATHS = [
    Path("models/fibroid_cnn.keras"),
    Path("models/fibroid_cnn.h5"),
]
CLASS_NAMES_PATH = Path("models/fibroid_class_names.json")

_MODEL = None


def _default_class_names() -> List[str]:
    """Match tf.keras.utils.image_dataset_from_directory: subfolder names sorted alphabetically."""
    return sorted(["abnormal", "normal"])


def load_class_names_file() -> Optional[List[str]]:
    if not CLASS_NAMES_PATH.exists():
        return None
    try:
        raw = json.loads(CLASS_NAMES_PATH.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None
    if isinstance(raw, list) and len(raw) >= 1:
        return [str(x).lower() for x in raw]
    return None


def resolve_class_names(model: Any) -> List[str]:
    stored = load_class_names_file()
    if stored is not None:
        return stored
    names = getattr(model, "class_names", None) if model is not None else None
    if isinstance(names, (list, tuple)) and len(names) >= 2:
        return [str(x).lower() for x in names]
    return _default_class_names()


def _is_abnormal_name(name: str) -> bool:
    return name.lower() in {"abnormal", "fibroid", "positive", "yes", "pathology", "disease"}


def _abnormal_probability(vec: np.ndarray, class_names: List[str]) -> float:
    if vec.size == 1:
        return float(vec[0])
    idxs = [i for i, n in enumerate(class_names) if _is_abnormal_name(n)]
    if idxs:
        return float(max(vec[i] for i in idxs if i < len(vec)))
    if len(class_names) == 2:
        normal_idx = next((i for i, n in enumerate(class_names) if n.lower() == "normal"), None)
        if normal_idx is not None:
            other = 1 - normal_idx
            if other < len(vec):
                return float(vec[other])
    return float(np.max(vec))


def get_image_model() -> Any:
    global _MODEL
    if _MODEL is not None:
        return _MODEL

    if tf is None:
        return None

    for path in MODEL_PATHS:
        if path.exists():
            _MODEL = tf.keras.models.load_model(path)
            return _MODEL
    return None


def _load_fibroid_image_config() -> Dict[str, Any]:
    """Optional models/fibroid_image_config.json written by training."""
    p = Path("models/fibroid_image_config.json")
    if not p.exists():
        return {}
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}
    except (json.JSONDecodeError, OSError):
        return {}


def _infer_input_hw(model: Any) -> tuple[int, int]:
    cfg = _load_fibroid_image_config()
    im = cfg.get("image_size")
    if isinstance(im, (list, tuple)) and len(im) == 2:
        return int(im[0]), int(im[1])
    inp = getattr(model, "input_shape", None)
    if inp and len(inp) >= 4 and inp[1] is not None and inp[2] is not None:
        return int(inp[1]), int(inp[2])
    return 224, 224


def _layer_is_rescaling(layer: Any) -> bool:
    cls = layer.__class__.__name__
    return cls == "Rescaling" or "rescaling" in (getattr(layer, "name", "") or "").lower()


def _model_has_rescaling_early(model: Any) -> bool:
    layers = getattr(model, "layers", None) or []
    for layer in layers[:4]:
        if _layer_is_rescaling(layer):
            return True
    return False


def _model_has_mobilenet(model: Any) -> bool:
    for layer in getattr(model, "layers", None) or []:
        if "mobilenet" in (getattr(layer, "name", "") or "").lower():
            return True
    return False


def _choose_preprocess_mode(model: Any) -> str:
    cfg = _load_fibroid_image_config()
    override = cfg.get("preprocess")
    if override in ("raw255", "mobilenet_v2"):
        return str(override)
    # Training/image_training.py Sequential: Rescaling(1/255) first → expect 0–255 float RGB.
    if _model_has_rescaling_early(model):
        return "raw255"
    # Functional models with MobileNet usually include preprocess_input in the graph.
    if _model_has_mobilenet(model):
        return "raw255"
    h, w = _infer_input_hw(model)
    if h == 224 and w == 224:
        return "mobilenet_v2"
    return "raw255"


def _preprocess(image_bytes: bytes, model: Any) -> np.ndarray:
    h, w = _infer_input_hw(model)
    mode = _choose_preprocess_mode(model)
    img = Image.open(BytesIO(image_bytes)).convert("RGB").resize((w, h))
    arr = np.asarray(img).astype(np.float32)
    batch = np.expand_dims(arr, axis=0)
    if mode == "mobilenet_v2" and tf is not None:
        batch = tf.keras.applications.mobilenet_v2.preprocess_input(batch)
        batch = batch.numpy() if hasattr(batch, "numpy") else np.asarray(batch)
    return batch


def annotate_ultrasound_box(image_bytes: bytes) -> Image.Image:
    image = Image.open(BytesIO(image_bytes)).convert("RGB")
    width, height = image.size
    x1, y1 = int(width * 0.32), int(height * 0.30)
    x2, y2 = int(width * 0.70), int(height * 0.72)
    overlay = image.copy()
    arr = np.array(overlay)
    arr[y1:y1 + 3, x1:x2] = [255, 72, 72]
    arr[y2 - 3:y2, x1:x2] = [255, 72, 72]
    arr[y1:y2, x1:x1 + 3] = [255, 72, 72]
    arr[y1:y2, x2 - 3:x2] = [255, 72, 72]
    return Image.fromarray(arr)


def predict_fibroid_image(image_bytes: bytes, threshold: float = 0.65) -> Dict[str, Any]:
    model = get_image_model()
    class_names = resolve_class_names(model)
    names: List[str] = list(class_names)

    if model is not None:
        x = _preprocess(image_bytes, model)
        try:
            pred = np.asarray(model.predict(x, verbose=0), dtype=np.float32)
        except Exception as exc:  # pragma: no cover - runtime TF errors
            return {
                "label": "normal",
                "human_label": "Could not classify scan",
                "confidence": 0.0,
                "abnormal_probability": 0.0,
                "source": "predict_failed",
                "inference_ran": False,
                "predicted_class": "unknown",
                "class_names": names,
                "raw_prediction": [],
                "explanation": (
                    "The saved CNN could not run on this image (shape or architecture mismatch). "
                    "Retrain with training/image_training.py from the project root, save to models/fibroid_cnn.keras, "
                    "and ensure inference input size matches training (see models/fibroid_image_config.json if used)."
                ),
                "threshold": threshold,
                "error_detail": str(exc),
            }
        pred = np.clip(pred, 0.0, 1.0)
        if pred.ndim == 1:
            pred = pred.reshape(1, -1)
        vec = pred[0]
        if vec.size == 1:
            p_ab = float(vec[0])
            abnormal_prob = p_ab
            confidence = float(max(p_ab, 1.0 - p_ab))
            label = "abnormal" if p_ab > threshold else "normal"
            predicted_token = "abnormal" if p_ab > threshold else "normal"
            while len(names) < 2:
                names.append(f"class_{len(names)}")
        else:
            pred_class = int(np.argmax(vec))
            confidence = float(np.max(vec))

            while len(names) < len(vec):
                names.append(f"class_{len(names)}")
            predicted_token = names[pred_class] if pred_class < len(names) else "unknown"

            winning_abnormal = _is_abnormal_name(predicted_token)
            label = "abnormal" if winning_abnormal and confidence > threshold else "normal"
            abnormal_prob = _abnormal_probability(vec, names[: len(vec)])

        confidence_pct = round(confidence * 100.0, 2)

        source = "cnn_model"
        raw_row = vec
    else:
        source = "no_model_artifact"
        abnormal_prob = 0.0
        predicted_token = "normal"
        label = "normal"
        # Must match resolve_class_names() default order: ["abnormal", "normal"] (alphabetical).
        # Placeholder = "normal wins" so argmax, raw vector, and token stay consistent (was [1,0] → argmax abnormal).
        vec = np.array([0.0, 1.0], dtype=np.float32)
        raw_row = vec
        confidence_pct = 0.0  # not model output — avoid fake "100% sure"

    human = "Fibroid Present" if label == "abnormal" else "No Fibroid"
    if source == "no_model_artifact":
        explanation = (
            "No CNN weights at models/fibroid_cnn.keras or .h5 — the image was not classified by a neural network. "
            "The UI shows a safe placeholder (No Fibroid) only. Train with training/image_training.py, "
            "then restart the app so fibroid vs normal images are scored for real."
        )
    elif label == "abnormal":
        explanation = (
            f"{human} — predicted class '{predicted_token}' with {confidence_pct:.1f}% "
            f"winning-class confidence (decision threshold {threshold * 100:.0f}%). "
            f"Estimated abnormal-class probability {round(abnormal_prob * 100.0, 2):.2f}%."
        )
    else:
        explanation = (
            f"{human} — predicted class '{predicted_token}' with {confidence_pct:.1f}% "
            f"confidence; abnormal-class probability {round(abnormal_prob * 100.0, 2):.2f}% "
            f"(threshold {threshold * 100:.0f}% on the winning class when that class is abnormal)."
        )

    return {
        "label": label,
        "human_label": human,
        "confidence": confidence_pct,
        "abnormal_probability": round(abnormal_prob * 100.0, 2),
        "source": source,
        "inference_ran": source == "cnn_model",
        "predicted_class": predicted_token,
        "class_names": names,
        "raw_prediction": [round(float(v), 4) for v in raw_row],
        "explanation": explanation,
        "threshold": threshold,
    }


def analyze_image(image_bytes: bytes) -> Dict[str, Any]:
    result = predict_fibroid_image(image_bytes)
    result["annotated_image"] = annotate_ultrasound_box(image_bytes)
    return result
