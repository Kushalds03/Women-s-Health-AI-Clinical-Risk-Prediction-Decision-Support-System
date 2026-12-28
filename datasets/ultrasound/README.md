# Ultrasound datasets

## YOLO detection

```
images/train/*.jpg
labels/train/*.txt    # class cx cy w h (normalized)
images/val/*.jpg
labels/val/*.txt
data.yaml
```

Classes: `fibroid`, `ovarian_cyst`, `ovary`, `abnormal_region`

## ViT classification

```
classification/normal/
classification/fibroid/
classification/pcos/
classification/ovarian_cyst/
classification/endometriosis/
```

Train:

```bash
python training/train_ultrasound_yolo.py
python training/train_vit_classifier.py
```
