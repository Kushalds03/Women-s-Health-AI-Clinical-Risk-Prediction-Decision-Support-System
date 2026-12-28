"""
Validate merged clinical dataset: IDs, duplicates, required columns, label readiness.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLINICAL = ROOT / "data" / "processed" / "master_clinical.csv"
LABELED = ROOT / "data" / "processed" / "master_labeled.csv"
LOG = ROOT / "data" / "processed" / "merge_log.json"

REQUIRED_PATIENT = ["patient_id", "age", "bmi", "cycle_length", "cycle_variability"]
REQUIRED_LABS = ["tsh_miu_l", "rbsmg_dl", "prlng_ml", "tsh", "glucose", "prolactin"]
REQUIRED_LABELS = ["y_pcos", "y_thyroid", "y_diabetes", "label_source_pcos"]


def validate() -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    info: dict = {}

    if not CLINICAL.exists():
        errors.append(f"Missing {CLINICAL} — run: python merge_datasets.py")
        return {"ok": False, "errors": errors, "warnings": warnings, "info": info}

    df = pd.read_csv(CLINICAL)
    info["rows"] = len(df)
    info["columns"] = len(df.columns)

    if df["patient_id"].duplicated().any():
        n = int(df["patient_id"].duplicated().sum())
        errors.append(f"Duplicate patient_id rows: {n}")
    else:
        info["patient_id_unique"] = True

    for col in REQUIRED_PATIENT:
        if col not in df.columns:
            warnings.append(f"Missing patient feature: {col}")
        else:
            miss = float(df[col].isna().mean() * 100)
            if miss > 50:
                warnings.append(f"{col} >50% missing ({miss:.1f}%)")

    labs_present = [c for c in REQUIRED_LABS if c in df.columns]
    info["labs_present"] = labs_present
    for col in labs_present:
        non_null = int(df[col].notna().sum())
        info[f"{col}_count"] = non_null
        if non_null < 50:
            warnings.append(f"Low lab coverage {col}: {non_null} rows")

    if "pcos" in df.columns:
        pcos = pd.to_numeric(df["pcos"], errors="coerce")
        info["pcos_labeled_rows"] = int(pcos.notna().sum())
        info["pcos_positive"] = int((pcos == 1).sum())

    if LOG.exists():
        info["merge_log_steps"] = len(json.loads(LOG.read_text(encoding="utf-8")))

    if LABELED.exists():
        lab = pd.read_csv(LABELED)
        for col in REQUIRED_LABELS:
            if col not in lab.columns:
                errors.append(f"Labeled file missing {col}")
        info["labeled_rows"] = len(lab)
    else:
        warnings.append("master_labeled.csv not found — run label_builder.py")

    ok = len(errors) == 0
    return {"ok": ok, "errors": errors, "warnings": warnings, "info": info}


def main() -> None:
    result = validate()
    print(json.dumps(result, indent=2))
    if not result["ok"]:
        sys.exit(1)
    print("\nValidation PASSED")


if __name__ == "__main__":
    main()
