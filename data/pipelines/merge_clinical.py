"""
Robust clinical dataset merge — preserves diagnosis and laboratory columns.

Merge priority:
  1. patient_id (menstrual/thyroid/stress id == pcos patient_file_no.)
  2. stable patient_key when id absent
  3. deduplicate + merge logs
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "project_data" / "raw"
OUT_CLINICAL = ROOT / "data" / "processed" / "master_clinical.csv"
OUT_LEGACY = ROOT / "project_data" / "processed" / "master_dataset.csv"
OUT_TRAINING_COPY = ROOT / "training" / "project_data" / "processed" / "master_dataset.csv"
LOG_PATH = ROOT / "data" / "processed" / "merge_log.json"


def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out.columns = out.columns.str.lower().str.strip().str.replace(" ", "_")
    return out


def _rename_pcos_columns(df: pd.DataFrame) -> pd.DataFrame:
    rename = {
        "pcos_y_n": "pcos",
        "age_yrs": "age_pcos",
        "weight_kg": "weight_kg",
        "heightcm": "height_cm",
        "cycle_lengthdays": "cycle_length_pcos",
        "patient_file_no.": "patient_id",
        "patient_file_no": "patient_id",
        "tsh_miu_l": "tsh_miu_l",
        "rbsmg_dl": "rbsmg_dl",
        "prlng_ml": "prlng_ml",
        "hbg_dl": "hbg_dl",
    }
    return df.rename(columns={k: v for k, v in rename.items() if k in df.columns})


@dataclass
class MergeLogger:
    steps: List[Dict[str, object]] = field(default_factory=list)

    def log(self, step: str, before: int, after: int, **extra: object) -> None:
        entry = {"step": step, "rows_before": before, "rows_after": after, **extra}
        self.steps.append(entry)
        print(f"[merge] {step}: {before} -> {after} rows", extra if extra else "")

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.steps, indent=2), encoding="utf-8")


def _load_synthetic() -> Tuple[pd.DataFrame, bool]:
    xlsx = RAW_DIR / "women_health_synthetic.xlsx"
    if not xlsx.exists():
        return pd.DataFrame(), False
    df = _normalize_columns(pd.read_excel(xlsx))
    if "id" in df.columns:
        df = df.rename(columns={"id": "patient_id"})
    return df, True


def _coalesce_numeric(df: pd.DataFrame, target: str, sources: List[str]) -> pd.DataFrame:
    out = df.copy()
    series = pd.Series(np.nan, index=out.index, dtype=float)
    for src in sources:
        if src not in out.columns:
            continue
        vals = pd.to_numeric(out[src], errors="coerce")
        series = series.fillna(vals)
    out[target] = series
    return out


def _dedupe_patients(df: pd.DataFrame, logger: MergeLogger) -> pd.DataFrame:
    before = len(df)
    if "patient_id" not in df.columns:
        return df
    dup_mask = df.duplicated(subset=["patient_id"], keep=False)
    n_dup = int(dup_mask.sum())
    if n_dup > 0:
        logger.log("duplicate_patient_id_detected", before, before, duplicate_rows=n_dup)
        # Keep row with fewest NaNs in lab columns
        lab_cols = [c for c in df.columns if c in {
            "tsh_miu_l", "rbsmg_dl", "prlng_ml", "tsh", "glucose", "cholesterol"
        }]
        if lab_cols:
            df = df.assign(_na_count=df[lab_cols].isna().sum(axis=1))
            df = df.sort_values("_na_count").drop_duplicates(subset=["patient_id"], keep="first")
            df = df.drop(columns=["_na_count"])
        else:
            df = df.drop_duplicates(subset=["patient_id"], keep="first")
    after = len(df)
    logger.log("dedupe_patient_id", before, after, removed=before - after)
    return df


def build_master_clinical(raw_dir: Path = RAW_DIR, logger: Optional[MergeLogger] = None) -> pd.DataFrame:
    log = logger or MergeLogger()

    cycle = _normalize_columns(pd.read_csv(raw_dir / "menstrual.csv", encoding="latin1"))
    pcos = _rename_pcos_columns(_normalize_columns(pd.read_csv(raw_dir / "pcos.csv", encoding="latin1")))
    thyroid = _normalize_columns(pd.read_csv(raw_dir / "thyroid.csv", encoding="latin1"))
    stress = _normalize_columns(pd.read_csv(raw_dir / "stress.csv", encoding="latin1"))
    synthetic, has_synth = _load_synthetic()

    # --- patient_id on each table ---
    if "id" in cycle.columns:
        cycle = cycle.rename(columns={"id": "patient_id"})
    if "id" in thyroid.columns:
        thyroid = thyroid.rename(columns={"id": "patient_id"})
    if "id" in stress.columns:
        stress = stress.rename(columns={"id": "patient_id"})

    if "patient_id" not in pcos.columns and "sl._no" in pcos.columns:
        pcos["patient_id"] = pcos["sl._no"]

    pcos["patient_id"] = pd.to_numeric(pcos["patient_id"], errors="coerce")
    for frame in (cycle, thyroid, stress):
        frame["patient_id"] = pd.to_numeric(frame["patient_id"], errors="coerce")

    # Stable key fallback
    for name, frame in [("cycle", cycle), ("thyroid", thyroid), ("stress", stress), ("pcos", pcos)]:
        missing = frame["patient_id"].isna()
        if missing.any():
            frame.loc[missing, "patient_key"] = frame.loc[missing].index.astype(str).radd(f"{name}_row_")
        else:
            frame["patient_key"] = "pid_" + frame["patient_id"].astype(int).astype(str)

    # --- PCOS: keep clinical columns (exclude row index noise) ---
    pcos_drop = [c for c in ["sl._no"] if c in pcos.columns]
    pcos_full = pcos.drop(columns=pcos_drop, errors="ignore")
    pcos_cols = [c for c in pcos_full.columns if c not in {"patient_key"}]
    pcos_prefixed = pcos_full[pcos_cols].copy()
    # Avoid duplicate age/bmi/cycle from pcos when we have primary sources
    for col in ["age_pcos", "cycle_length_pcos"]:
        if col in pcos_prefixed.columns:
            pcos_prefixed = pcos_prefixed.rename(columns={col: col})

    log.log("load_pcos", 0, len(pcos_prefixed), unique_patients=int(pcos_prefixed["patient_id"].nunique()))

    # --- Menstrual features ---
    cycle_keep = [c for c in [
        "patient_id", "patient_key", "age", "cycle_length", "cycle_variability", "irregular_flag",
        "cycle_num", "cycle_start_day",
    ] if c in cycle.columns]
    cycle_slim = cycle[cycle_keep].copy()

    # --- Thyroid (rename fatigue to avoid collision) ---
    thyroid = thyroid.rename(columns={"fatigue": "thyroid_fatigue", "tsh": "tsh_thyroid"})
    thyroid_slim = thyroid[[c for c in [
        "patient_id", "tsh_thyroid", "t3", "t4", "thyroid_fatigue", "metabolism",
    ] if c in thyroid.columns]]

    # --- Stress ---
    if "stress_score" in stress.columns:
        stress["stress_score"] = pd.to_numeric(stress["stress_score"], errors="coerce") / 10.0
    stress = stress.rename(columns={"fatigue": "stress_fatigue"})
    stress_slim = stress[[c for c in ["patient_id", "stress_score", "mood", "sleep_hours", "stress_fatigue"] if c in stress.columns]]

    # --- Synthetic symptom scores ---
    synth_slim = pd.DataFrame()
    if has_synth and "patient_id" in synthetic.columns:
        synthetic["patient_id"] = pd.to_numeric(synthetic["patient_id"], errors="coerce")
        synth_keep = [c for c in [
            "patient_id", "age", "cycle_length", "cycle_variability", "stress_score", "sleep_hours",
            "fatigue", "cramps", "pms_severity", "bmi", "pcos_symptom_score", "thyroid_symptom_score",
            "fibroid_symptom_score", "hormonal_stability_index",
        ] if c in synthetic.columns]
        synth_slim = synthetic[synth_keep].copy()
        # Prefix synthetic columns that collide
        rename_synth = {c: f"synth_{c}" for c in synth_slim.columns if c in cycle_slim.columns and c != "patient_id"}
        synth_slim = synth_slim.rename(columns=rename_synth)

    # --- Spine: union of all patient_ids ---
    id_sets = []
    for frame in (cycle_slim, thyroid_slim, stress_slim, pcos_prefixed, synth_slim):
        if "patient_id" in frame.columns:
            id_sets.append(frame["patient_id"].dropna().astype(int))
    all_ids = pd.unique(np.concatenate([s.values for s in id_sets if len(s)]))
    master = pd.DataFrame({"patient_id": all_ids})
    log.log("patient_spine", 0, len(master), unique_ids=len(all_ids))

    def _merge_step(left: pd.DataFrame, right: pd.DataFrame, name: str, how: str = "left") -> pd.DataFrame:
        before = len(left)
        overlap = len(set(left["patient_id"]) & set(right["patient_id"])) if "patient_id" in right.columns else 0
        merged = left.merge(right, on="patient_id", how=how, suffixes=("", f"_{name}"))
        log.log(f"merge_{name}", before, len(merged), how=how, id_overlap=overlap)
        return merged

    master = _merge_step(master, cycle_slim.drop(columns=[c for c in ["patient_key"] if c in cycle_slim.columns], errors="ignore"), "cycle")
    master = _merge_step(master, stress_slim, "stress")
    master = _merge_step(master, thyroid_slim, "thyroid")
    if not synth_slim.empty:
        master = _merge_step(master, synth_slim, "synthetic")
    master = _merge_step(master, pcos_prefixed, "pcos")

    # --- Coalesced unified labs (prefer pcos lab columns) ---
    master = _coalesce_numeric(master, "tsh", ["tsh_miu_l", "tsh_thyroid", "tsh"])
    master = _coalesce_numeric(master, "glucose", ["rbsmg_dl", "fasting_glucose", "glucose"])
    master = _coalesce_numeric(master, "prolactin", ["prlng_ml", "prolactin"])
    for lipid in ["cholesterol", "hdl", "ldl", "triglycerides"]:
        if lipid not in master.columns:
            master[lipid] = np.nan
        master = _coalesce_numeric(master, lipid, [lipid, f"{lipid}_mg_dl"])

    # Unified fatigue: prefer stress then thyroid then synth
    master = _coalesce_numeric(master, "fatigue", ["stress_fatigue", "thyroid_fatigue", "fatigue", "synth_fatigue"])

    # Unified age / bmi / cycle
    master = _coalesce_numeric(master, "age", ["age", "age_pcos", "synth_age"])
    master = _coalesce_numeric(master, "bmi", ["bmi", "synth_bmi"])
    master = _coalesce_numeric(master, "cycle_length", ["cycle_length", "cycle_length_pcos", "synth_cycle_length"])
    master = _coalesce_numeric(master, "cycle_variability", ["cycle_variability", "synth_cycle_variability"])

    # Preserve explicit diagnosis columns
    if "pcos" not in master.columns and "pcos_y_n" in master.columns:
        master["pcos"] = master["pcos_y_n"]

    # Diagnosis placeholders when absent in raw data
    for col in [
        "thyroid_diagnosis", "diabetes_diagnosis", "fibroid_diagnosis",
        "endometriosis_diagnosis", "pms_diagnosis",
    ]:
        if col not in master.columns:
            master[col] = np.nan

    # Legacy id column for downstream code
    master["id"] = master["patient_id"]

    master = _dedupe_patients(master, log)

    # Drop cartesian duplicates from old age-merge (rows with identical patient_id already handled)
    log.log("final_master", 0, len(master), columns=len(master.columns))
    return master


def missing_pct_report(df: pd.DataFrame, columns: Optional[List[str]] = None) -> Dict[str, float]:
    cols = columns or list(df.columns)
    report = {}
    for c in cols:
        if c in df.columns:
            report[c] = round(float(df[c].isna().mean() * 100), 2)
    return report


def run(
    write_legacy: bool = True,
    write_training_copy: bool = True,
) -> Tuple[pd.DataFrame, MergeLogger]:
    log = MergeLogger()
    master = build_master_clinical(logger=log)

    OUT_CLINICAL.parent.mkdir(parents=True, exist_ok=True)
    master.to_csv(OUT_CLINICAL, index=False)
    print(f"\nWrote clinical master: {OUT_CLINICAL} ({len(master)} rows, {len(master.columns)} cols)")

    if write_legacy:
        OUT_LEGACY.parent.mkdir(parents=True, exist_ok=True)
        master.to_csv(OUT_LEGACY, index=False)
        print(f"Wrote legacy path: {OUT_LEGACY}")
    if write_training_copy:
        OUT_TRAINING_COPY.parent.mkdir(parents=True, exist_ok=True)
        master.to_csv(OUT_TRAINING_COPY, index=False)
        print(f"Wrote training copy: {OUT_TRAINING_COPY}")

    log.save(LOG_PATH)
    print(f"Merge log: {LOG_PATH}")

    # Summary stats
    print("\n--- Missing % (key labs) ---")
    for k, v in missing_pct_report(master, [
        "pcos", "tsh_miu_l", "tsh", "rbsmg_dl", "glucose", "prlng_ml", "prolactin",
        "cholesterol", "hdl", "ldl", "triglycerides",
    ]).items():
        print(f"  {k}: {v}%")

    if "pcos" in master.columns:
        pcos_pos = pd.to_numeric(master["pcos"], errors="coerce")
        valid = pcos_pos.notna()
        print(f"\n--- PCOS label (pcos) ---")
        print(f"  valid: {valid.sum()}, positive: {(pcos_pos == 1).sum()}, prevalence: {(pcos_pos == 1).mean():.3f}")

    return master, log


if __name__ == "__main__":
    run()
