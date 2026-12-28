# Multi-Disease Women's Ultrasound Analysis System

## Phase 1 — Architecture

```
Ultrasound Image (bytes)
        │
        ▼
┌───────────────────┐
│ Preprocess        │  RGB resize, denoise optional, intensity norm
└─────────┬─────────┘
          ▼
┌───────────────────┐
│ YOLOv11 Detect    │  Localize fibroid / cyst / ovary / abnormal ROI
└─────────┬─────────┘
          ▼
┌───────────────────┐
│ ROI Crop + Pad    │  Max-confidence boxes → 224×224 tiles (+ full frame)
└─────────┬─────────┘
          ▼
┌───────────────────┐
│ ViT Classifier    │  Multi-class: Normal, Fibroid, PCOS, Cyst, Endo
└─────────┬─────────┘
          ▼
┌───────────────────┐
│ Explainability    │  Grad-CAM + ViT attention rollout
└─────────┬─────────┘
          ▼
┌───────────────────┐
│ Multimodal Fusion │  Tabular (supervised) + imaging probabilities
└─────────┬─────────┘
          ▼
   Clinical prediction object (Streamlit / API)
```

### Why YOLOv11?

| Factor | Benefit |
|--------|---------|
| Single-stage detector | Fast inference for ROI proposal in Streamlit |
| Strong small-object performance | Cysts / focal lesions on ultrasound |
| Ultralytics ecosystem | Unified train/val, mAP50/mAP50-95, export |
| v11 vs v8 | Better backbone/neck; improved mAP on medical ROI tasks (report in your ablation) |

### Why ViT?

| Factor | Benefit |
|--------|---------|
| Global attention | Captures long-range uterine/ovarian context |
| Transfer learning | `google/vit-base-patch16-224` pretrained on ImageNet → fine-tune US |
| Multi-class head | One model for Normal / Fibroid / PCOS pattern / Cyst / Endo |
| Attention maps | Native explainability vs pure CNN pooling |

### EfficientNetB0 (current) vs proposed stack

| | EfficientNetB0 only | YOLOv11 + ViT |
|--|---------------------|---------------|
| Localization | Whole-image assumption | Explicit ROI |
| Multi-disease | Binary abnormal/normal | 5-class + detections |
| Explainability | Limited | Grad-CAM + attention |
| Clinical narrative | Single label | Per-region + per-disease probs |
| Expected gain | Baseline | +5–15% ROI-level AUC* when labels are clean (*dataset dependent) |

**Recommendation:** Keep `fibroid_cnn.keras` as fallback; primary path = `multimodal_image_predictor.py`.

---

## Phase 2 — Dataset strategy

| Disease | Suggested sources | Labels | Scale (approx.) | License / notes |
|---------|-------------------|--------|---------------|-----------------|
| **Fibroid** | Uterine US public sets; Kaggle “uterine fibroid”; hospital collab | bbox or class folder | 500–5k | Check per-dataset; often research-only |
| **Ovarian cyst** | Ovarian US classification Kaggle; PCO-US subsets | class / bbox | 1k–10k | Non-commercial common |
| **PCOS pattern** | PCO-US, follicle-count US datasets | polycystic ovary pattern | 500–3k | Research use |
| **Endometriosis** | Limited public US; MRI more common | deep endometriosis US rare | <500 | Often unavailable — Phase 3+ |

### Safe combination rules

1. **Harmonize classes** to: `fibroid`, `ovarian_cyst`, `ovary`, `abnormal`, `normal`.
2. **Split by patient** not by image (prevent leakage).
3. **Document provenance** in `datasets/ultrasound/manifest.csv`.
4. **Do not mix** incompatible modalities (TVS vs abdominal) without domain adaptation.
5. **Stratified val/test** per class.

---

## Phase 3–4 — Training (see scripts)

- `training/train_ultrasound_yolo.py`
- `training/train_vit_classifier.py`
- Template: `datasets/ultrasound/data.yaml`

---

## Phase 8 — Fusion strategy

| Method | When to use |
|--------|-------------|
| **Weighted average** | Default; interpretable; per-disease weights (e.g. PCOS image 0.55, tabular 0.45) |
| **Logistic meta-model** | After collecting paired tabular+image labels (≥200 cases) |
| **Stacking** | Research / publication; needs cross-validated meta-features |

**Best default:** disease-specific weights + discordance flag if \|tabular − image\| > 20%.

Example PCOS: tabular 76%, image 84% → `0.45×76 + 0.55×84 = 80.4%`.

---

## Phase 9 — Folder structure

```
datasets/ultrasound/
  images/train, images/val
  labels/train, labels/val
  classification/{normal,fibroid,pcos,ovarian_cyst,endometriosis}/
  data.yaml
  manifest.csv
training/
  train_ultrasound_yolo.py
  train_vit_classifier.py
  image_training.py          # legacy EfficientNet
models/
  multimodal_image_predictor.py
  multimodal_fusion.py
  image_predictor.py           # legacy
  artifacts/
    ultrasound_yolo/weights/best.pt
    vit_ultrasound/
      classifier.pt
      config.json
utils/
  image_explainability.py
app/views/
  image_analysis.py
docs/
  ULTRASOUND_MULTIDISEASE_ARCHITECTURE.md
```

---

## Phase 10 — Research & roadmap

| Version | Scope |
|---------|--------|
| **V1** | Fibroid + PCOS (detection + ViT + fusion) |
| **V2** | Ovarian cyst class + YOLO cyst box |
| **V3** | Endometriosis (when labels exist) |
| **V4** | Full multimodal CDS + longitudinal tracking |

**Resume line:** Built YOLOv11→ViT ultrasound pipeline with Grad-CAM explainability and supervised tabular fusion for women's health CDS.

**Publication angle:** Multimodal ultrasound+tabular framework with explicit ROI detection and provenance-aware label hierarchy.

---

## Deployment

```powershell
pip install ultralytics transformers torch torchvision opencv-python
python training/train_ultrasound_yolo.py
python training/train_vit_classifier.py
python -m streamlit run app/main.py
```

Set `WH_US_YOLO_WEIGHTS` and `WH_VIT_CLASSIFIER` if artifacts live outside default paths.
