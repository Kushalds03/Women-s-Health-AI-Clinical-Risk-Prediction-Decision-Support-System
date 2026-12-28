from __future__ import annotations

from pathlib import Path
from typing import List

import numpy as np
import pandas as pd


def _numeric_columns(df: pd.DataFrame) -> List[str]:
    return [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]


def generate_synthetic_dataset(reference_df: pd.DataFrame, n_rows: int = 1000, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    if reference_df.empty:
        raise ValueError("Reference dataframe is empty; cannot synthesize data.")

    synth = pd.DataFrame()
    num_cols = _numeric_columns(reference_df)
    cat_cols = [c for c in reference_df.columns if c not in num_cols]

    for col in num_cols:
        series = pd.to_numeric(reference_df[col], errors="coerce").dropna()
        if series.empty:
            synth[col] = np.zeros(n_rows)
            continue
        mu = float(series.mean())
        sigma = float(series.std()) if float(series.std()) > 0 else max(1.0, abs(mu) * 0.08)
        sampled = rng.normal(mu, sigma, n_rows)
        min_v = float(series.quantile(0.01))
        max_v = float(series.quantile(0.99))
        synth[col] = np.clip(sampled, min_v, max_v)

    for col in cat_cols:
        mode = reference_df[col].mode()
        fill = mode.iloc[0] if not mode.empty else "unknown"
        synth[col] = [fill] * n_rows

    # domain-specific guards
    if "age" in synth.columns:
        synth["age"] = np.clip(synth["age"], 14, 55).round(0)
    if "sleep_hours" in synth.columns:
        synth["sleep_hours"] = np.clip(synth["sleep_hours"], 3.5, 10.5)
    if "stress_score" in synth.columns:
        synth["stress_score"] = np.clip(synth["stress_score"], 0, 10)
    if "cycle_length" in synth.columns:
        synth["cycle_length"] = np.clip(synth["cycle_length"], 20, 45)
    if "cycle_variability" in synth.columns:
        synth["cycle_variability"] = np.clip(synth["cycle_variability"], 0, 20)
    if "bmi" in synth.columns:
        synth["bmi"] = np.clip(synth["bmi"], 15, 45)

    return synth


def ensure_synthetic_file(reference_df: pd.DataFrame, out_path: Path, min_rows: int = 1000) -> pd.DataFrame:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.exists():
        existing = pd.read_csv(out_path)
        if len(existing) >= min_rows:
            return existing
    synth = generate_synthetic_dataset(reference_df, n_rows=min_rows)
    synth.to_csv(out_path, index=False)
    return synth


SYNTHETIC_REFERENCE_ORIGIN = "synthetic_demo_textbook_ranges"


def generate_public_synthetic_reference(n_rows: int = 500, seed: int = 42) -> pd.DataFrame:
    """
    Generate a standalone, schema-compatible synthetic reference dataset.

    IMPORTANT:
    - Records are generated purely from general textbook physiological ranges.
    - No raw or unlicensed clinical datasets are read or derived from.
    - These records are illustrative synthetic demo data and do NOT represent
      real clinical populations or diagnostic ground truth.
    """
    from utils.risk_engine import compute_risk_bundle

    rng = np.random.default_rng(seed)

    age = rng.integers(18, 49, size=n_rows)
    height_m = rng.uniform(1.48, 1.78, size=n_rows)
    bmi = np.clip(rng.normal(24.5, 4.5, size=n_rows), 17.5, 39.0).round(2)
    weight_kg = np.clip(bmi * (height_m ** 2), 40.0, 115.0).round(1)

    cycle_length = np.clip(np.round(rng.normal(28.5, 4.2, size=n_rows)), 21, 42).astype(int)
    cycle_variability = np.clip(rng.poisson(3.2, size=n_rows), 0, 12).astype(int)
    irregular_flag = ((cycle_variability >= 6) | (cycle_length < 24) | (cycle_length > 35)).astype(int)
    cycle_num = rng.integers(1, 4, size=n_rows)
    cycle_start_day = rng.integers(1, 6, size=n_rows)

    stress_score = np.clip(rng.normal(4.8, 2.2, size=n_rows), 1.0, 10.0).round(2)
    mood = np.clip(np.round(10.0 - stress_score * 0.55 + rng.normal(0.5, 1.6, size=n_rows)), 1, 10).astype(int)
    sleep_hours = np.clip(rng.normal(6.9, 1.3, size=n_rows), 4.0, 9.5).round(2)

    tsh = np.clip(rng.lognormal(mean=0.9, sigma=0.65, size=n_rows), 0.3, 10.0).round(2)
    tsh_thyroid = np.clip(tsh + rng.normal(0.0, 0.35, size=n_rows), 0.2, 10.0).round(2)
    t3 = np.clip(rng.normal(2.2, 0.65, size=n_rows), 0.8, 3.8).round(2)
    t4 = np.clip(rng.normal(8.8, 1.9, size=n_rows), 4.2, 13.5).round(2)

    stress_prob = np.clip(0.15 + (stress_score - 3.0) * 0.08 + np.maximum(0.0, 6.5 - sleep_hours) * 0.12, 0.05, 0.9)
    thyroid_prob = np.clip(0.15 + np.maximum(0.0, tsh - 3.0) * 0.11, 0.05, 0.9)
    stress_fatigue = (rng.random(n_rows) < stress_prob).astype(int)
    thyroid_fatigue = (rng.random(n_rows) < thyroid_prob).astype(int)
    fatigue = np.maximum(stress_fatigue, thyroid_fatigue).astype(int)
    metabolism = np.clip(np.round(5.0 - (tsh - 3.5) * 0.35 + rng.normal(0.0, 1.8, size=n_rows)), 1, 9).astype(int)

    cramps = rng.integers(0, 2, size=n_rows)
    pms_severity = np.clip(np.round(1.5 + stress_score * 0.22 + cramps * 0.7 + rng.normal(0.0, 0.7, size=n_rows)), 1, 5).astype(int)

    pcos_symptom_score = np.clip(rng.poisson(1.8, size=n_rows), 0, 8).astype(int)
    thyroid_symptom_score = np.clip(rng.poisson(2.1, size=n_rows), 0, 8).astype(int)
    fibroid_symptom_score = np.clip(rng.poisson(1.9, size=n_rows), 0, 8).astype(int)

    glucose = np.clip(rng.normal(96.0 + (bmi - 24.0) * 1.6, 16.0, size=n_rows), 70.0, 190.0).round(1)
    cholesterol = np.clip(105.0 + (bmi - 22.0) * 4.2 + rng.normal(0.0, 18.0, size=n_rows), 125.0, 280.0).round(1)
    prolactin = np.clip(rng.lognormal(mean=2.95, sigma=0.45, size=n_rows), 4.0, 70.0).round(2)

    fshmiu_ml = np.clip(rng.normal(6.2, 2.4, size=n_rows), 1.5, 16.0).round(2)
    lhmiu_ml = np.clip(rng.normal(5.5, 3.2, size=n_rows), 1.0, 20.0).round(2)
    fsh_lh = np.round(fshmiu_ml / np.maximum(lhmiu_ml, 0.1), 2)

    # Illustrative synthetic indicator (NOT a clinical diagnosis)
    pcos_flag_prob = np.clip(0.12 + irregular_flag * 0.22 + np.maximum(0.0, pcos_symptom_score - 3) * 0.06, 0.05, 0.85)
    pcos = (rng.random(n_rows) < pcos_flag_prob).astype(int)

    ids = np.arange(1, n_rows + 1, dtype=int)
    df = pd.DataFrame(
        {
            "patient_id": ids,
            "id": ids,
            "age": age,
            "weight_kg": weight_kg,
            "bmi": bmi,
            "cycle_length": cycle_length,
            "cycle_variability": cycle_variability,
            "irregular_flag": irregular_flag,
            "cycle_num": cycle_num,
            "cycle_start_day": cycle_start_day,
            "stress_score": stress_score,
            "mood": mood,
            "sleep_hours": sleep_hours,
            "stress_fatigue": stress_fatigue,
            "thyroid_fatigue": thyroid_fatigue,
            "fatigue": fatigue,
            "cramps": cramps,
            "pms_severity": pms_severity,
            "pcos_symptom_score": pcos_symptom_score,
            "thyroid_symptom_score": thyroid_symptom_score,
            "fibroid_symptom_score": fibroid_symptom_score,
            "tsh": tsh,
            "tsh_thyroid": tsh_thyroid,
            "t3": t3,
            "t4": t4,
            "metabolism": metabolism,
            "glucose": glucose,
            "cholesterol": cholesterol,
            "prolactin": prolactin,
            "fshmiu_ml": fshmiu_ml,
            "lhmiu_ml": lhmiu_ml,
            "fsh_lh": fsh_lh,
            "pcos": pcos,
        }
    )

    df["cycle_irregularity"] = ((df["cycle_variability"] / df["cycle_length"]) * 100.0).round(2)
    df["hormonal_stability_index"] = (
        100.0 - (df["cycle_variability"] * 2.0) - (df["stress_score"] * 5.0) - (df["bmi"] * 0.5)
    ).clip(0.0, 100.0).round(2)

    df["pcos_risk_score"] = (df["bmi"] * 0.3 + df["pcos_symptom_score"] * 2.0 + df["cycle_variability"] * 1.5).round(2)
    df["thyroid_risk_score"] = (df["tsh"] * 2.0 + df["fatigue"] * 2.0 + df["thyroid_symptom_score"] * 1.5).round(2)
    df["stress_impact"] = (df["stress_score"] * 2.0 + (10.0 - df["sleep_hours"])).round(2)
    df["fibroid_risk_score"] = (df["fibroid_symptom_score"] * 2.0 + df["cycle_variability"] * 1.5 + df["cramps"] * 2.0).round(2)

    pcos_risks: List[str] = []
    thyroid_risks: List[str] = []
    fibroid_risks: List[str] = []
    stress_levels: List[str] = []
    life_stages: List[str] = []
    clusters: List[int] = []
    cluster_labels: List[str] = []

    for _, row in df.iterrows():
        bundle = compute_risk_bundle(row)
        p_lbl = bundle["PCOS"].risk_label
        t_lbl = bundle["Thyroid"].risk_label
        f_lbl = bundle["Fibroid"].risk_label
        s_impact = float(row["stress_impact"])
        s_lbl = "LOW" if s_impact < 12.0 else "MODERATE" if s_impact < 18.0 else "HIGH"
        a = int(row["age"])
        stage = "Adolescent" if a < 20 else "Reproductive" if a < 40 else "Perimenopause"

        high_count = sum(1 for lbl in (p_lbl, t_lbl, f_lbl, s_lbl) if lbl == "HIGH")
        hsi = float(row["hormonal_stability_index"])
        if high_count >= 2 or hsi < 42.0:
            c_id, c_lbl = 2, "High Risk"
        elif high_count == 0 and hsi >= 58.0:
            c_id, c_lbl = 0, "Healthy"
        else:
            c_id, c_lbl = 1, "Hormonal Imbalance"

        pcos_risks.append(p_lbl)
        thyroid_risks.append(t_lbl)
        fibroid_risks.append(f_lbl)
        stress_levels.append(s_lbl)
        life_stages.append(stage)
        clusters.append(c_id)
        cluster_labels.append(c_lbl)

    df["pcos_risk"] = pcos_risks
    df["thyroid_risk"] = thyroid_risks
    df["fibroid_risk"] = fibroid_risks
    df["stress_level"] = stress_levels
    df["life_stage"] = life_stages
    df["cluster"] = clusters
    df["cluster_label"] = cluster_labels
    df["is_synthetic"] = True
    df["data_origin"] = SYNTHETIC_REFERENCE_ORIGIN

    return df

