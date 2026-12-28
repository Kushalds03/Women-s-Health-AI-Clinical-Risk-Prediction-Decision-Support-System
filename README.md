# Data-Science — Women’s Health AI

Streamlit app (from project root):

```bash
python -m streamlit run app/main.py
```

## Multi-disease ultrasound (YOLOv11 + ViT)

Primary module: `models/multimodal_image_predictor.py`

1. Annotate YOLO boxes under `datasets/ultrasound/` (see `datasets/ultrasound/README.md`)
2. `python training/train_ultrasound_yolo.py`
3. Add ViT class folders under `datasets/ultrasound/classification/`
4. `python training/train_vit_classifier.py`
5. Restart Streamlit — **Image Analysis** page shows detections, ViT probs, attention map, fusion

Architecture: `docs/ULTRASOUND_MULTIDISEASE_ARCHITECTURE.md`

## Ultrasound fibroid CNN (legacy fallback)

If **`models/fibroid_cnn.keras`** is missing, the app does not run a real scan — it shows a safe placeholder. After training, the app must use the **same input size and preprocessing** as training (the repo does this automatically for the bundled `training/image_training.py` architecture).

### Train (current script)

1. Put class folders under **`data/images/`** (e.g. `data/images/abnormal/`, `data/images/normal/`). Each subfolder name is one class label. The trainer also checks `project_data/images/uterus_reference_images/` if you use that layout instead.

   If your images live somewhere else, set **`WH_FIBROID_IMAGE_DIR`** to the **parent** folder that contains those class subfolders (e.g. `D:\my_dataset` with `D:\my_dataset\abnormal\*.jpg`).

2. Install TensorFlow: `pip install tensorflow`

3. From the **project root**:

   ```bash
   python training/image_training.py
   ```

4. This writes:

   - `models/fibroid_cnn.keras`
   - `models/fibroid_class_names.json` — class order for argmax
   - `models/fibroid_image_config.json` — `image_size` + `preprocess` (`raw255` for the default CNN)

5. **Restart Streamlit** after training so weights reload.

### If inference fails (shape / Dense errors)

That usually means the image tensor sent to the model did not match training (e.g. 224×224 + ImageNet normalization vs a 128×128 model with `Rescaling` inside the graph). Keep `fibroid_image_config.json` next to the weights, or retrain with the current `training/image_training.py` so the app’s preprocessor stays aligned.

Optional: edit `fibroid_image_config.json` and set `"preprocess": "mobilenet_v2"` only if your saved model expects external MobileNet preprocessing (unusual for this repo).
