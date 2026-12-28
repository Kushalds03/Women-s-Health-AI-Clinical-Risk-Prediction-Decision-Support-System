import json
import os
from pathlib import Path

import tensorflow as tf
from tensorflow.keras import layers, models

ROOT = Path(__file__).resolve().parent.parent

IMG_SIZE = (224, 224)
BATCH_SIZE = 32

_IMAGE_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def _class_folders_with_images(root: Path) -> list[str]:
    names: list[str] = []
    if not root.is_dir():
        return names
    for class_dir in sorted(root.iterdir()):
        if not class_dir.is_dir() or class_dir.name.startswith("."):
            continue
        has_img = any(
            p.is_file() and p.suffix.lower() in _IMAGE_EXT for p in class_dir.iterdir()
        )
        if has_img:
            names.append(class_dir.name)
    return names


def resolve_image_data_dir() -> Path:
    """Pick a root folder that contains class subfolders (each with at least one image)."""
    env = os.environ.get("WH_FIBROID_IMAGE_DIR", "").strip()
    if env:
        p = Path(env).expanduser().resolve()
        if len(_class_folders_with_images(p)) >= 2:
            print("Using WH_FIBROID_IMAGE_DIR:", p)
            return p
        raise FileNotFoundError(
            f"WH_FIBROID_IMAGE_DIR is set to {p} but it needs at least two class subfolders "
            f"(e.g. abnormal/, normal/) each containing images ({', '.join(sorted(_IMAGE_EXT))})."
        )

    candidates = [
        ROOT / "data" / "images",
        ROOT / "project_data" / "images" / "uterus_reference_images",
        ROOT / "training" / "project_data" / "images" / "uterus_reference_images",
    ]
    for p in candidates:
        if len(_class_folders_with_images(p)) >= 2:
            print("Using image data directory:", p.resolve())
            return p.resolve()

    tried = "\n".join(f"  - {c}" for c in candidates)
    raise FileNotFoundError(
        "No usable image training folder found. Checked:\n"
        f"{tried}\n\n"
        "Expected layout (two or more class folders, each with image files):\n"
        f"  {ROOT / 'data' / 'images' / 'abnormal'}/*.jpg\n"
        f"  {ROOT / 'data' / 'images' / 'normal'}/*.jpg\n\n"
        "Or set WH_FIBROID_IMAGE_DIR to the parent folder that contains those class subfolders."
    )


def train(data_dir: Path | None = None) -> Path:
    tf.keras.utils.set_random_seed(42)
    data_path = data_dir if data_dir is not None else resolve_image_data_dir()

    train_data = tf.keras.preprocessing.image_dataset_from_directory(
        str(data_path),
        validation_split=0.2,
        subset="training",
        seed=42,
        image_size=IMG_SIZE,
        batch_size=BATCH_SIZE,
    )

    val_data = tf.keras.preprocessing.image_dataset_from_directory(
        str(data_path),
        validation_split=0.2,
        subset="validation",
        seed=42,
        image_size=IMG_SIZE,
        batch_size=BATCH_SIZE,
    )

    class_names = train_data.class_names
    num_classes = len(class_names)
    print("Class Names (index = model output index):", class_names)
    if num_classes < 2:
        raise ValueError("Need at least two classes (two subfolders with images) for this trainer.")

    autotune = tf.data.AUTOTUNE
    train_data = train_data.cache().shuffle(1000).prefetch(autotune)
    val_data = val_data.cache().prefetch(autotune)

    out_activation = "softmax" if num_classes > 1 else "sigmoid"
    inputs = tf.keras.Input(shape=IMG_SIZE + (3,))
    x = layers.Rescaling(1.0 / 255)(inputs)

    base_model = tf.keras.applications.EfficientNetB0(
        include_top=False,
        weights="imagenet",
        input_shape=IMG_SIZE + (3,),
    )
    base_model.trainable = False

    x = base_model(x, training=False)
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.Dense(128, activation="relu")(x)
    x = layers.Dropout(0.35, seed=42)(x)
    outputs = layers.Dense(num_classes, activation=out_activation)(x)
    model = models.Model(inputs=inputs, outputs=outputs)

    loss = "sparse_categorical_crossentropy" if num_classes > 1 else "binary_crossentropy"
    model.compile(optimizer="adam", loss=loss, metrics=["accuracy"])

    model.fit(train_data, validation_data=val_data, epochs=8)

    models_dir = ROOT / "models"
    models_dir.mkdir(parents=True, exist_ok=True)

    out_keras = models_dir / "fibroid_cnn.keras"
    model.save(out_keras)
    print("Saved model:", out_keras)

    meta_path = models_dir / "fibroid_class_names.json"
    meta_path.write_text(
        json.dumps([str(n).lower() for n in class_names], indent=2),
        encoding="utf-8",
    )
    print("Saved class order:", meta_path)

    cfg_path = models_dir / "fibroid_image_config.json"
    cfg_path.write_text(
        json.dumps({"image_size": list(IMG_SIZE), "preprocess": "raw255"}, indent=2),
        encoding="utf-8",
    )
    print("Saved inference config:", cfg_path)
    print("MODEL TRAINED SUCCESSFULLY — restart Streamlit so the app reloads weights.")
    return out_keras


if __name__ == "__main__":
    train()
