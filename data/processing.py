from __future__ import annotations

from pathlib import Path
from typing import List, Tuple

import pandas as pd

from utils.validation import validate_and_fill

ROOT = Path(__file__).resolve().parents[1]


def _ensure_cholesterol_column(df: pd.DataFrame, reference_df: pd.DataFrame) -> pd.DataFrame:
    """Total cholesterol (mg/dL) when absent: impute from reference median or BMI-linked proxy (adiposity)."""
    out = df.copy()
    if "cholesterol" not in out.columns:
        out["cholesterol"] = float("nan")
    ref_med: float | None = None
    if "cholesterol" in reference_df.columns:
        ref_med = float(pd.to_numeric(reference_df["cholesterol"], errors="coerce").median())
    bmi_series = pd.to_numeric(out.get("bmi", 22.0), errors="coerce").fillna(22.0)
    proxy = (105.0 + (bmi_series - 22.0) * 4.2).clip(125.0, 280.0)
    col = pd.to_numeric(out["cholesterol"], errors="coerce")
    if ref_med is not None and not pd.isna(ref_med):
        out["cholesterol"] = col.fillna(ref_med).fillna(proxy)
    else:
        out["cholesterol"] = col.fillna(proxy)
    return out


PROCESSED_DATA = ROOT / "training" / "project_data" / "processed" / "final_clustered_dataset.csv"
LABELED_DATA = ROOT / "data" / "processed" / "master_labeled.csv"
CLINICAL_DATA = ROOT / "data" / "processed" / "master_clinical.csv"
LEGACY_MASTER_DATA = ROOT / "training" / "project_data" / "processed" / "master_dataset.csv"
SYNTHETIC_REF_DATA = ROOT / "data" / "processed" / "synthetic_reference_dataset.csv"
SYNTHETIC_TRAINING_DATA = ROOT / "data" / "processed" / "synthetic_training_dataset.csv"
OUTPUT_DIR = ROOT / "outputs"


def get_reference_dataset_path() -> Path | None:
    """Return the first available reference dataset path, preserving local priority."""
    for candidate in (
        PROCESSED_DATA,
        LABELED_DATA,
        CLINICAL_DATA,
        LEGACY_MASTER_DATA,
        SYNTHETIC_REF_DATA,
        SYNTHETIC_TRAINING_DATA,
    ):
        if candidate.exists():
            return candidate
    return None


def get_reference_data_source() -> str:
    """Disclose whether the active reference dataset is local processed or synthetic demo data."""
    path = get_reference_dataset_path()
    if path is None:
        return "unavailable"
    if path == SYNTHETIC_REF_DATA:
        return "synthetic_demo"
    if path == SYNTHETIC_TRAINING_DATA:
        return "synthetic_training"
    return "local_processed"


def load_reference_dataset() -> pd.DataFrame:
    path = get_reference_dataset_path()
    if path is not None:
        return pd.read_csv(path)
    raise FileNotFoundError(
        "No processed or synthetic reference dataset available. "
        "Run: python merge_datasets.py or generate data/processed/synthetic_reference_dataset.csv"
    )


def align_with_reference(upload_df: pd.DataFrame, reference_df: pd.DataFrame) -> Tuple[pd.DataFrame, List[str]]:
    aligned, warnings = validate_and_fill(upload_df, reference_df)
    aligned = _ensure_cholesterol_column(aligned, reference_df)
    ordered_columns = list(upload_df.columns) + [c for c in reference_df.columns if c not in upload_df.columns]
    aligned = aligned[[c for c in ordered_columns if c in aligned.columns]]
    return aligned, warnings


def save_results(df: pd.DataFrame, filename: str = "output_results.csv") -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = OUTPUT_DIR / filename
    df.to_csv(output_path, index=False)
    return output_path
