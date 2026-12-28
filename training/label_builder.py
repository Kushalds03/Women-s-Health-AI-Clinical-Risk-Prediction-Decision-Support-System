"""
Build binary diagnosis targets (y_*) with explicit label provenance.

Priority per disease:
  1. real_diagnosis  — column from dataset (e.g. pcos)
  2. lab_threshold   — guideline lab cutoffs on measured values
  3. proxy_rule      — symptom composites (weak; documented)
  4. unavailable     — cannot label
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "data" / "processed" / "master_clinical.csv"
FALLBACK_INPUT = ROOT / "project_data" / "processed" / "master_dataset.csv"
DEFAULT_OUTPUT = ROOT / "data" / "processed" / "master_labeled.csv"
LEGACY_OUTPUT = ROOT / "project_data" / "processed" / "master_labeled.csv"

DISEASES: List[str] = [
    "PCOS",
    "Thyroid",
    "Diabetes",
    "Fibroid",
    "Endometriosis",
    "PMS",
    "Prolactin Disorder",
    "Cholesterol",
]

LABEL_SOURCE_REAL = "real_diagnosis"
LABEL_SOURCE_LAB = "lab_threshold"
LABEL_SOURCE_PROXY = "proxy_rule"
LABEL_SOURCE_UNAVAILABLE = "unavailable"


def _series(df: pd.DataFrame, *cols: str) -> pd.Series:
    for c in cols:
        if c in df.columns:
            return pd.to_numeric(df[c], errors="coerce")
    return pd.Series(np.nan, index=df.index, dtype=float)


def _assign_label(
    out: pd.DataFrame,
    y_col: str,
    source_col: str,
    mask: pd.Series,
    source_value: str,
) -> None:
    """Set y and source where mask is True; leave others NaN until filled."""
    out.loc[mask, y_col] = 1
    out.loc[~mask & mask.notna(), y_col] = 0  # only where we have criterion
    out.loc[mask | (~mask & _series(out, y_col.split("_")[-1]).notna()), source_col] = source_value


def build_labels(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    n = len(out)

    for col in [
        "y_pcos", "y_thyroid", "y_diabetes", "y_prolactin", "y_cholesterol",
        "y_fibroid", "y_endometriosis", "y_pms",
    ]:
        out[col] = pd.NA
    for col in [
        "label_source_pcos", "label_source_thyroid", "label_source_diabetes",
        "label_source_prolactin", "label_source_cholesterol", "label_source_fibroid",
        "label_source_endometriosis", "label_source_pms",
    ]:
        out[col] = LABEL_SOURCE_UNAVAILABLE

    # --- PCOS: real diagnosis ---
    pcos_raw = _series(out, "pcos", "pcos_y_n")
    has_pcos = pcos_raw.notna()
    if has_pcos.any():
        out.loc[has_pcos, "y_pcos"] = pcos_raw.loc[has_pcos].clip(0, 1).astype(int)
        out.loc[has_pcos, "label_source_pcos"] = LABEL_SOURCE_REAL

    # --- Thyroid: real column if present, else lab + symptom proxy ---
    if "thyroid_diagnosis" in out.columns and out["thyroid_diagnosis"].notna().any():
        td = pd.to_numeric(out["thyroid_diagnosis"], errors="coerce")
        m = td.notna()
        out.loc[m, "y_thyroid"] = td.loc[m].clip(0, 1).astype(int)
        out.loc[m, "label_source_thyroid"] = LABEL_SOURCE_REAL
    else:
        tsh = _series(out, "tsh", "tsh_miu_l", "tsh_thyroid")
        t3 = _series(out, "t3")
        t4 = _series(out, "t4")
        # Hypothyroid screen: elevated TSH; hyper: low TSH + low T3/T4 optional
        hypo = tsh > 4.5
        hyper = (tsh < 0.4) & ((t3 < 2.0) | (t4 < 8.0) | (t3.isna() & t4.isna()))
        lab_mask = hypo | hyper
        if lab_mask.notna().any():
            out.loc[lab_mask, "y_thyroid"] = lab_mask.astype(int)
            out.loc[~lab_mask & tsh.notna(), "y_thyroid"] = 0
            out.loc[tsh.notna(), "label_source_thyroid"] = LABEL_SOURCE_LAB

    # --- Diabetes: real column or RBS / fasting glucose ---
    if "diabetes_diagnosis" in out.columns and out["diabetes_diagnosis"].notna().any():
        dd = pd.to_numeric(out["diabetes_diagnosis"], errors="coerce")
        m = dd.notna()
        out.loc[m, "y_diabetes"] = dd.loc[m].clip(0, 1).astype(int)
        out.loc[m, "label_source_diabetes"] = LABEL_SOURCE_REAL
    else:
        glu = _series(out, "rbsmg_dl", "fasting_glucose", "glucose")
        dm_mask = glu >= 140
        valid = glu.notna()
        if valid.any():
            out.loc[valid, "y_diabetes"] = dm_mask.loc[valid].astype(int)
            out.loc[valid, "label_source_diabetes"] = LABEL_SOURCE_LAB

    # --- Prolactin disorder ---
    if "prolactin_disorder_diagnosis" in out.columns and out["prolactin_disorder_diagnosis"].notna().any():
        pdg = pd.to_numeric(out["prolactin_disorder_diagnosis"], errors="coerce")
        m = pdg.notna()
        out.loc[m, "y_prolactin"] = pdg.loc[m].clip(0, 1).astype(int)
        out.loc[m, "label_source_prolactin"] = LABEL_SOURCE_REAL
    else:
        prl = _series(out, "prlng_ml", "prolactin")
        valid = prl.notna()
        if valid.any():
            out.loc[valid, "y_prolactin"] = (prl.loc[valid] > 25).astype(int)
            out.loc[valid, "label_source_prolactin"] = LABEL_SOURCE_LAB

    # --- Cholesterol disorder ---
    if "cholesterol_diagnosis" in out.columns and out["cholesterol_diagnosis"].notna().any():
        cd = pd.to_numeric(out["cholesterol_diagnosis"], errors="coerce")
        m = cd.notna()
        out.loc[m, "y_cholesterol"] = cd.loc[m].clip(0, 1).astype(int)
        out.loc[m, "label_source_cholesterol"] = LABEL_SOURCE_REAL
    else:
        chol = _series(out, "cholesterol", "total_cholesterol")
        valid = chol.notna()
        if valid.any():
            out.loc[valid, "y_cholesterol"] = (chol.loc[valid] >= 200).astype(int)
            out.loc[valid, "label_source_cholesterol"] = LABEL_SOURCE_LAB

    # --- Fibroid ---
    if "fibroid_diagnosis" in out.columns and out["fibroid_diagnosis"].notna().any():
        fd = pd.to_numeric(out["fibroid_diagnosis"], errors="coerce")
        m = fd.notna()
        out.loc[m, "y_fibroid"] = fd.loc[m].clip(0, 1).astype(int)
        out.loc[m, "label_source_fibroid"] = LABEL_SOURCE_REAL
    else:
        out["label_source_fibroid"] = LABEL_SOURCE_UNAVAILABLE

    # --- Endometriosis ---
    if "endometriosis_diagnosis" in out.columns and out["endometriosis_diagnosis"].notna().any():
        ed = pd.to_numeric(out["endometriosis_diagnosis"], errors="coerce")
        m = ed.notna()
        out.loc[m, "y_endometriosis"] = ed.loc[m].clip(0, 1).astype(int)
        out.loc[m, "label_source_endometriosis"] = LABEL_SOURCE_REAL
    else:
        cramps = _series(out, "cramps")
        cvar = _series(out, "cycle_variability")
        proxy = (cramps >= 7) & (cvar >= 5)
        if cramps.notna().any() and cvar.notna().any():
            both = cramps.notna() & cvar.notna()
            out.loc[both, "y_endometriosis"] = proxy.loc[both].astype(int)
            out.loc[both, "label_source_endometriosis"] = LABEL_SOURCE_PROXY

    # --- PMS ---
    if "pms_diagnosis" in out.columns and out["pms_diagnosis"].notna().any():
        pm = pd.to_numeric(out["pms_diagnosis"], errors="coerce")
        m = pm.notna()
        out.loc[m, "y_pms"] = pm.loc[m].clip(0, 1).astype(int)
        out.loc[m, "label_source_pms"] = LABEL_SOURCE_REAL
    else:
        pms = _series(out, "pms_severity")
        valid = pms.notna()
        if valid.any():
            out.loc[valid, "y_pms"] = (pms.loc[valid] >= 7).astype(int)
            out.loc[valid, "label_source_pms"] = LABEL_SOURCE_PROXY

    return out


def label_prevalence_report(df: pd.DataFrame) -> Dict[str, Dict[str, object]]:
    mapping = {
        "PCOS": ("y_pcos", "label_source_pcos"),
        "Thyroid": ("y_thyroid", "label_source_thyroid"),
        "Diabetes": ("y_diabetes", "label_source_diabetes"),
        "Fibroid": ("y_fibroid", "label_source_fibroid"),
        "Endometriosis": ("y_endometriosis", "label_source_endometriosis"),
        "PMS": ("y_pms", "label_source_pms"),
        "Prolactin Disorder": ("y_prolactin", "label_source_prolactin"),
        "Cholesterol": ("y_cholesterol", "label_source_cholesterol"),
    }
    report: Dict[str, Dict[str, object]] = {}
    for disease, (y_col, src_col) in mapping.items():
        if y_col not in df.columns:
            report[disease] = {"status": "missing_column"}
            continue
        y = pd.to_numeric(df[y_col], errors="coerce")
        valid = y.notna()
        if not valid.any():
            src = str(df[src_col].iloc[0]) if src_col in df.columns else LABEL_SOURCE_UNAVAILABLE
            report[disease] = {"status": "no_valid_labels", "label_source": src}
            continue
        yv = y[valid].astype(int)
        pos = int((yv == 1).sum())
        neg = int((yv == 0).sum())
        sources = df.loc[valid, src_col].value_counts().to_dict() if src_col in df.columns else {}
        report[disease] = {
            "n": int(valid.sum()),
            "positive": pos,
            "negative": neg,
            "prevalence": round(pos / len(yv), 4) if len(yv) else 0,
            "label_sources": sources,
            "trainable": pos >= 20 and neg >= 20,
        }
    return report


def run(
    input_path: Optional[Path] = None,
    output_path: Path = DEFAULT_OUTPUT,
) -> Path:
    inp = input_path or (DEFAULT_INPUT if DEFAULT_INPUT.exists() else FALLBACK_INPUT)
    if not inp.exists():
        raise FileNotFoundError(f"No master clinical file. Run: python merge_datasets.py (found neither {DEFAULT_INPUT} nor {FALLBACK_INPUT})")

    df = pd.read_csv(inp)
    labeled = build_labels(df)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    labeled.to_csv(output_path, index=False)
    LEGACY_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    labeled.to_csv(LEGACY_OUTPUT, index=False)

    report = label_prevalence_report(labeled)
    report_path = output_path.parent / "label_prevalence.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(f"Wrote {output_path} ({len(labeled)} rows)")
    print(f"Wrote {LEGACY_OUTPUT}")
    print(f"Label report: {report_path}")
    for disease, stats in report.items():
        print(f"  [{disease}] {stats}")
    return output_path


if __name__ == "__main__":
    run()
