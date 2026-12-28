from __future__ import annotations

# Example training script for your custom food detector.
# Assumes a YOLO dataset layout with:
#   dataset/
#     images/train, images/val
#     labels/train, labels/val
#     data.yaml (with classes and train/val paths)

from ultralytics import YOLO


def main() -> None:
    model = YOLO("yolov8m.pt")
    model.train(
        data="dataset/data.yaml",
        epochs=50,
        imgsz=640,
        batch=16,
        flipud=0.1,
        fliplr=0.5,
        hsv_v=0.3,
        scale=0.2,
        name="food_detector",
    )


if __name__ == "__main__":
    main()

