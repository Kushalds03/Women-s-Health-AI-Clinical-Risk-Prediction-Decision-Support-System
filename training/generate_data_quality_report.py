"""
Generate data/processed/data_quality_report.md from master_clinical + master_labeled.
"""
from __future__ import annotations

from pathlib import Path
from typing import List, Optional

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLINICAL = ROOT / "data" / "processed" / "master_clinical.csv"
LABELED = ROOT / "data" / "processed" / "master_labeled.csv"
OUT = ROOT / "data" / "processed" / "data_quality_report.md"

ML_FEATURES = [
    "age", "bmi", "cycle_length", "cycle_variability", "stress_score", "sleep_hours",
    "fatigue", "cramps", "pms_severity", "tsh", "glucose", "prolactin", "cholesterol",
    "pcos_symptom_score", "thyroid_symptom_score", "fibroid_symptom_score",
    "fshmiu_ml", "lhmiu_ml", "fsh_lh", "weight_kg",
]

LABEL_COLS = [
    "y_pcos", "y_thyroid", "y_diabetes", "y_prolactin", "y_cholesterol",
    "y_fibroid", "y_endometriosis", "y_pms",
]


def _load() -> pd.DataFrame:
    if LABELED.exists():
        return pd.read_csv(LABELED)
    if CLINICAL.exists():
        return pd.read_csv(CLINICAL)
    raise FileNotFoundError("Run merge_datasets.py first")


def _corr_block(df: pd.DataFrame, cols: List[str]) -> str:
    present = [c for c in cols if c in df.columns and pd.api.types.is_numeric_dtype(df[c])]
    if len(present) < 2:
        return "_Insufficient numeric columns for correlation._\n"
    corr = df[present].corr().round(2)
    lines = ["| | " + " | ".join(present) + " |", "|---|" + "|".join(["---"] * len(present)) + "|"]
    for idx in corr.index:
        row = " | ".join(str(corr.loc[idx, c]) for c in present)
        lines.append(f"| **{idx}** | {row} |")
    return "\n".join(lines) + "\n"


def generate() -> Path:
    df = _load()
    lines: List[str] = [
        "# Data Quality Report — Women's Health AI",
        "",
        f"**Rows:** {len(df)}  ",
        f"**Columns:** {len(df.columns)}  ",
        "",
        "## 1. Missing values (%)",
        "",
        "| Column | Missing % | Non-null count |",
        "|--------|-----------|----------------|",
    ]

    key_cols = list(dict.fromkeys(
        ["patient_id", "pcos", "tsh_miu_l", "rbsmg_dl", "prlng_ml", "tsh", "glucose", "prolactin",
         "cholesterol", "hdl", "ldl", "triglycerides", "fasting_glucose"] + ML_FEATURES + LABEL_COLS
    ))
    for col in key_cols:
        if col not in df.columns:
            continue
        miss = float(df[col].isna().mean() * 100)
        nn = int(df[col].notna().sum())
        lines.append(f"| `{col}` | {miss:.1f}% | {nn} |")

    lines.extend(["", "## 2. Label balance", "", "| Disease | y column | Positives | Negatives | Prevalence | Source |", "|---------|----------|-----------|-----------|------------|--------|"])

    pairs = [
        ("PCOS", "y_pcos", "label_source_pcos"),
        ("Thyroid", "y_thyroid", "label_source_thyroid"),
        ("Diabetes", "y_diabetes", "label_source_diabetes"),
        ("Prolactin", "y_prolactin", "label_source_prolactin"),
        ("Cholesterol", "y_cholesterol", "label_source_cholesterol"),
        ("Fibroid", "y_fibroid", "label_source_fibroid"),
        ("Endometriosis", "y_endometriosis", "label_source_endometriosis"),
        ("PMS", "y_pms", "label_source_pms"),
    ]
    for name, yc, sc in pairs:
        if yc not in df.columns:
            lines.append(f"| {name} | — | — | — | — | missing |")
            continue
        y = pd.to_numeric(df[yc], errors="coerce")
        v = y.notna()
        if not v.any():
            lines.append(f"| {name} | `{yc}` | — | — | — | unavailable |")
            continue
        pos = int((y[v] == 1).sum())
        neg = int((y[v] == 0).sum())
        prev = f"{pos / (pos + neg):.1%}" if (pos + neg) else "—"
        src = str(df.loc[v, sc].mode().iloc[0]) if sc in df.columns else "—"
        lines.append(f"| {name} | `{yc}` | {pos} | {neg} | {prev} | {src} |")

    lines.extend(["", "## 3. Feature statistics (ML-ready)", ""])
    present_ml = [c for c in ML_FEATURES if c in df.columns]
    if present_ml:
        desc = df[present_ml].describe().T[["mean", "std", "min", "50%", "max"]].round(3)
        lines.append(desc.to_markdown())
    else:
        lines.append("_No ML feature columns found._")

    lines.extend(["", "## 4. Correlation matrix (subset)", "", _corr_block(df, present_ml[:12])])

    lines.extend([
        "",
        "## 5. Recommended ML-ready features",
        "",
        "Use for supervised training (exclude label columns and same-disease lab leakage when source is `lab_threshold`):",
        "",
        "```",
        "\n".join(present_ml),
        "```",
        "",
        "## 6. Training readiness",
        "",
        "| Disease | Trainable (≥20 pos & neg, real/lab labels) |",
        "|---------|---------------------------------------------|",
    ])

    try:
        from training.label_builder import label_prevalence_report
    except ImportError:
        from label_builder import label_prevalence_report

    rep = label_prevalence_report(df) if "y_pcos" in df.columns else {}
    for disease, stats in rep.items():
        ok = stats.get("trainable", False) if isinstance(stats, dict) else False
        lines.append(f"| {disease} | {'Yes' if ok else 'No'} |")

    lines.extend([
        "",
        "## 7. Notes",
        "",
        "- **PCOS** (`pcos` / `y_pcos`): real diagnosis from `pcos.csv`.",
        "- **Diabetes / Prolactin / Thyroid**: lab-threshold labels require non-null `rbsmg_dl`, `prlng_ml`, `tsh` — only populated for PCOS cohort rows (~541 patients) unless extended.",
        "- **Cholesterol / HDL / LDL**: not present in current raw PCOS extract; columns reserved as NaN until lipid panel added.",
        "- Run `python training/validate_merge.py` after each merge.",
        "",
    ])

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {OUT}")
    return OUT


if __name__ == "__main__":
    generate()
