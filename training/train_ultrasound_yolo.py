"""
Train YOLOv11 detector for ultrasound ROIs: fibroid, ovarian_cyst, ovary, abnormal_region.

Dataset layout (YOLO):
  datasets/ultrasound/images/train/*.jpg
  datasets/ultrasound/labels/train/*.txt   # class cx cy w h normalized
  datasets/ultrasound/data.yaml

Metrics: mAP50, mAP50-95 (printed by Ultralytics after training).
"""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_YAML = ROOT / "datasets" / "ultrasound" / "data.yaml"
OUT_NAME = "ultrasound_yolo11"


def main(
    model: str = "yolo11n.pt",
    epochs: int = 80,
    imgsz: int = 640,
    batch: int = 16,
) -> Path:
    try:
        from ultralytics import YOLO
    except ImportError as exc:
        raise SystemExit("Install ultralytics: pip install ultralytics") from exc

    if not DATA_YAML.exists():
        raise FileNotFoundError(f"Missing {DATA_YAML}. See datasets/ultrasound/data.yaml")

    yolo = YOLO(model)
    results = yolo.train(
        data=str(DATA_YAML),
        epochs=epochs,
        imgsz=imgsz,
        batch=batch,
        project=str(ROOT / "models" / "artifacts"),
        name=OUT_NAME,
        patience=15,
        save=True,
        plots=True,
    )

    best = ROOT / "models" / "artifacts" / OUT_NAME / "weights" / "best.pt"
    print("Training complete.")
    print("Best weights:", best)
    if hasattr(results, "results_dict"):
        print("Metrics:", results.results_dict)
    return best


if __name__ == "__main__":
    main()
