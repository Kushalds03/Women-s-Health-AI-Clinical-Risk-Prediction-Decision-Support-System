"""
Fine-tune ViT-Base for multi-class ultrasound classification.

Classes (folder names under datasets/ultrasound/classification/):
  normal, fibroid, pcos, ovarian_cyst, endometriosis

Output:
  models/artifacts/vit_ultrasound/classifier.pt
  models/artifacts/vit_ultrasound/config.json
"""
from __future__ import annotations

import json
from pathlib import Path

import torch
from torch import nn
from torch.utils.data import DataLoader, random_split
from torchvision import datasets, transforms

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "datasets" / "ultrasound" / "classification"
OUT_DIR = ROOT / "models" / "artifacts" / "vit_ultrasound"
MODEL_NAME = "google/vit-base-patch16-224"

CLASS_NAMES = ["normal", "fibroid", "pcos", "ovarian_cyst", "endometriosis"]


def _build_dataloaders(batch_size: int = 16):
    train_tf = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.RandomHorizontalFlip(),
        transforms.RandomRotation(8),
        transforms.ColorJitter(brightness=0.15, contrast=0.15),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.5, 0.5, 0.5], std=[0.5, 0.5, 0.5]),
    ])
    val_tf = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.5, 0.5, 0.5], std=[0.5, 0.5, 0.5]),
    ])
    full = datasets.ImageFolder(str(DATA_DIR), transform=train_tf)
    n_val = max(1, int(0.2 * len(full)))
    n_train = len(full) - n_val
    train_ds, val_ds = random_split(full, [n_train, n_val], generator=torch.Generator().manual_seed(42))
    val_ds.dataset.transform = val_tf
    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True, num_workers=0)
    val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False, num_workers=0)
    return train_loader, val_loader, full.classes


def main(epochs: int = 12, lr: float = 2e-5, patience: int = 4) -> Path:
    try:
        from transformers import ViTForImageClassification, ViTImageProcessor
    except ImportError as exc:
        raise SystemExit("pip install transformers torch torchvision") from exc

    if not DATA_DIR.is_dir():
        raise FileNotFoundError(
            f"Create class folders under {DATA_DIR}/{{normal,fibroid,pcos,ovarian_cyst,endometriosis}}"
        )

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    train_loader, val_loader, folder_classes = _build_dataloaders()
    num_labels = len(folder_classes)

    model = ViTForImageClassification.from_pretrained(
        MODEL_NAME,
        num_labels=num_labels,
        ignore_mismatched_sizes=True,
    )
    processor = ViTImageProcessor.from_pretrained(MODEL_NAME)
    model.to(device)
    optim = torch.optim.AdamW(model.parameters(), lr=lr)
    criterion = nn.CrossEntropyLoss()

    best_acc = 0.0
    stale = 0
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    for epoch in range(epochs):
        model.train()
        train_loss = 0.0
        for images, labels in train_loader:
            images, labels = images.to(device), labels.to(device)
            optim.zero_grad()
            outputs = model(pixel_values=images, labels=labels)
            loss = outputs.loss
            loss.backward()
            optim.step()
            train_loss += float(loss.item())

        model.eval()
        correct = total = 0
        with torch.no_grad():
            for images, labels in val_loader:
                images, labels = images.to(device), labels.to(device)
                logits = model(pixel_values=images).logits
                preds = logits.argmax(dim=1)
                correct += int((preds == labels).sum())
                total += len(labels)
        acc = correct / max(1, total)
        print(f"Epoch {epoch + 1}/{epochs} loss={train_loss / max(1, len(train_loader)):.4f} val_acc={acc:.4f}")

        if acc > best_acc:
            best_acc = acc
            stale = 0
            ckpt = OUT_DIR / "classifier.pt"
            torch.save({
                "model_state": model.state_dict(),
                "num_labels": num_labels,
                "class_names": folder_classes,
                "model_name": MODEL_NAME,
                "val_accuracy": acc,
            }, ckpt)
            (OUT_DIR / "config.json").write_text(
                json.dumps({
                    "model_name": MODEL_NAME,
                    "class_names": folder_classes,
                    "val_accuracy": acc,
                }, indent=2),
                encoding="utf-8",
            )
            print("Saved checkpoint:", ckpt)
        else:
            stale += 1
            if stale >= patience:
                print("Early stopping.")
                break

    out = OUT_DIR / "classifier.pt"
    if not out.exists():
        raise RuntimeError("Training did not produce a checkpoint.")
    return out


if __name__ == "__main__":
    main()
