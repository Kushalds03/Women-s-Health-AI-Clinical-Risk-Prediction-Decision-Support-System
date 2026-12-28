"""Grad-CAM and attention overlays for ultrasound explainability."""
from __future__ import annotations

from io import BytesIO
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageEnhance


def _to_rgb_array(image_bytes: bytes, size: Tuple[int, int] = (224, 224)) -> np.ndarray:
    img = Image.open(BytesIO(image_bytes)).convert("RGB").resize(size)
    return np.asarray(img)


def overlay_heatmap(base: np.ndarray, heatmap: np.ndarray, alpha: float = 0.45) -> Image.Image:
    hm = heatmap.astype(np.float32)
    if hm.max() > hm.min():
        hm = (hm - hm.min()) / (hm.max() - hm.min())
    hm_u8 = (hm * 255).astype(np.uint8)
    hm_rgb = np.stack([hm_u8, np.zeros_like(hm_u8), 255 - hm_u8], axis=-1)
    blend = (alpha * hm_rgb + (1 - alpha) * base).astype(np.uint8)
    return Image.fromarray(blend)


def grad_cam_pytorch(
    model: Any,
    input_tensor: Any,
    target_class: int,
) -> Optional[np.ndarray]:
    """Simple Grad-CAM for models with convolutional feature maps."""
    try:
        import torch
    except ImportError:
        return None

    model.eval()
    features: Dict[str, Any] = {}
    gradients: Dict[str, Any] = {}

    def fwd_hook(_m, _i, o):
        features["v"] = o

    def bwd_hook(_m, _i, o):
        gradients["v"] = o[0] if isinstance(o, tuple) else o

    # Hook last conv if exists
    target_layer = None
    for m in reversed(list(model.modules())):
        if m.__class__.__name__ == "Conv2d":
            target_layer = m
            break
    if target_layer is None:
        return None

    h1 = target_layer.register_forward_hook(fwd_hook)
    h2 = target_layer.register_full_backward_hook(bwd_hook)
    try:
        out = model(input_tensor)
        if hasattr(out, "logits"):
            logits = out.logits
        else:
            logits = out
        model.zero_grad()
        score = logits[0, target_class]
        score.backward()
        grads = gradients.get("v")
        acts = features.get("v")
        if grads is None or acts is None:
            return None
        import torch
        weights = grads.mean(dim=(2, 3), keepdim=True)
        cam = torch.relu((weights * acts).sum(dim=1)).detach().cpu().numpy()[0]
        return cam
    except Exception:
        return None
    finally:
        h1.remove()
        h2.remove()


def saliency_fallback(image_bytes: bytes) -> np.ndarray:
    """OpenCV-free intensity saliency when deep explainers unavailable."""
    arr = _to_rgb_array(image_bytes)
    gray = arr.mean(axis=2)
    gx = np.abs(np.diff(gray, axis=1, prepend=gray[:, :1]))
    gy = np.abs(np.diff(gray, axis=0, prepend=gray[:1, :]))
    return gx + gy


def vit_attention_overlay(image_bytes: bytes, attention_matrix: Optional[np.ndarray] = None) -> Image.Image:
    """Visualize ViT attention as coarse heatmap on ultrasound."""
    base = _to_rgb_array(image_bytes)
    if attention_matrix is not None and attention_matrix.size > 0:
        hm = attention_matrix
        if hm.ndim > 2:
            hm = hm.mean(axis=0)
        side = int(np.sqrt(hm.size))
        if side * side == hm.size:
            hm = hm.reshape(side, side)
        from PIL import Image as PILImage
        hm_img = PILImage.fromarray((hm / (hm.max() + 1e-8) * 255).astype(np.uint8)).resize(base.shape[:2][::-1])
        hm_arr = np.asarray(hm_img).astype(np.float32) / 255.0
    else:
        hm_arr = saliency_fallback(image_bytes).astype(np.float32)
        if hm_arr.max() > 0:
            hm_arr /= hm_arr.max()
    return overlay_heatmap(base, hm_arr)


def build_explanation_bundle(
    image_bytes: bytes,
    disease_probs: Dict[str, float],
    detections: List[Dict[str, Any]],
    grad_cam_image: Optional[Image.Image] = None,
    attention_image: Optional[Image.Image] = None,
) -> Dict[str, Any]:
    evidence: List[str] = []
    for det in detections[:3]:
        evidence.append(
            f"{det.get('class', 'region')} detected (confidence {float(det.get('confidence', 0)) * 100:.0f}%)"
        )
    if disease_probs.get("fibroid_probability", 0) >= 0.6:
        evidence.append("Large uterine mass or irregular echogenic pattern suggestive of fibroid.")
    if disease_probs.get("ovarian_cyst_probability", 0) >= 0.6:
        evidence.append("Anechoic/cystic ovarian region consistent with cyst morphology.")
    if disease_probs.get("pcos_probability", 0) >= 0.6:
        evidence.append("Multifollicular / streak ovarian pattern may align with PMOS imaging signs.")
    if disease_probs.get("endometriosis_probability", 0) >= 0.6:
        evidence.append("Posterior compartment or adherent echogenic foci — correlate for endometriosis.")
    if not evidence:
        evidence.append("No high-confidence disease-specific imaging pattern; clinical correlation advised.")

    return {
        "evidence": evidence,
        "grad_cam_image": grad_cam_image,
        "attention_image": attention_image,
        "heatmap_available": grad_cam_image is not None or attention_image is not None,
    }
