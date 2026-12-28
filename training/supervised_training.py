"""
Supervised binary classifiers per disease using real > lab > proxy label priority.
"""
from __future__ import annotations

import argparse
import json
import warnings
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

import joblib
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

try:
    from training.label_builder import (
        DISEASES,
        LABEL_SOURCE_LAB,
        LABEL_SOURCE_PROXY,
        LABEL_SOURCE_REAL,
        build_labels,
        label_prevalence_report,
    )
except ModuleNotFoundError:
    from label_builder import (
        DISEASES,
        LABEL_SOURCE_LAB,
        LABEL_SOURCE_PROXY,
        LABEL_SOURCE_REAL,
        build_labels,
        label_prevalence_report,
    )

ROOT = Path(__file__).resolve().parents[1]
LABELED_CSV = ROOT / "data" / "processed" / "master_labeled.csv"
ARTIFACT_DIR = ROOT / "models" / "artifacts" / "supervised"

MIN_POSITIVES = 20
MIN_NEGATIVES = 20

# No leakage: labs used for labels can still be features for OTHER diseases;
# for same-disease lab labels, exclude direct lab from X when training that disease.
LAB_FEATURES_BY_DISEASE = {
    "Thyroid": ["tsh", "tsh_miu_l", "tsh_thyroid", "t3", "t4"],
    "Diabetes": ["rbsmg_dl", "glucose", "fasting_glucose"],
    "Prolactin Disorder": ["prlng_ml", "prolactin"],
    "Cholesterol": ["cholesterol", "hdl", "ldl", "triglycerides"],
}

BASE_FEATURES = [
    "age",
    "cycle_length",
    "cycle_variability",
    "stress_score",
    "sleep_hours",
    "fatigue",
    "cramps",
    "pms_severity",
    "pcos_symptom_score",
    "thyroid_symptom_score",
    "fibroid_symptom_score",
    "bmi",
    "tsh",
    "glucose",
    "cholesterol",
    "prolactin",
    "weight_kg",
    "fshmiu_ml",
    "lhmiu_ml",
    "fsh_lh",
]

TARGET_MAP = {
    "PCOS": ("y_pcos", "label_source_pcos"),
    "Thyroid": ("y_thyroid", "label_source_thyroid"),
    "Diabetes": ("y_diabetes", "label_source_diabetes"),
    "Fibroid": ("y_fibroid", "label_source_fibroid"),
    "Endometriosis": ("y_endometriosis", "label_source_endometriosis"),
    "PMS": ("y_pms", "label_source_pms"),
    "Prolactin Disorder": ("y_prolactin", "label_source_prolactin"),
    "Cholesterol": ("y_cholesterol", "label_source_cholesterol"),
}

ALLOWED_SOURCES_DEFAULT: Set[str] = {LABEL_SOURCE_REAL, LABEL_SOURCE_LAB}


def _load_data() -> pd.DataFrame:
    if LABELED_CSV.exists():
        return pd.read_csv(LABELED_CSV)
    clinical = ROOT / "data" / "processed" / "master_clinical.csv"
    if clinical.exists():
        return build_labels(pd.read_csv(clinical))
    raise FileNotFoundError("Run merge_datasets.py then training/label_builder.py first.")


def _feature_list(df: pd.DataFrame, disease: str, label_source: str) -> List[str]:
    feats = [c for c in BASE_FEATURES if c in df.columns]
    extra = [c for c in df.columns if c not in feats and pd.api.types.is_numeric_dtype(df[c])]
    extra = [c for c in extra if not c.startswith("y_") and not c.startswith("label_source")]
    extra = [c for c in extra if c not in {"patient_id", "id", "pcos", "pcos_y_n"}]
    feats = list(dict.fromkeys(feats + extra[:10]))  # cap extras

    if label_source == LABEL_SOURCE_LAB:
        drop = LAB_FEATURES_BY_DISEASE.get(disease, [])
        feats = [f for f in feats if f not in drop]
    return feats


def _prepare_xy(
    df: pd.DataFrame,
    disease: str,
    allowed_sources: Set[str],
    allow_proxy: bool,
) -> Tuple[Optional[pd.DataFrame], Optional[pd.Series], str, List[str]]:
    y_col, src_col = TARGET_MAP[disease]
    if y_col not in df.columns:
        return None, None, f"Missing target column {y_col}", []

    sources = df[src_col] if src_col in df.columns else pd.Series(LABEL_SOURCE_REAL, index=df.index)
    if allow_proxy:
        allowed = allowed_sources | {LABEL_SOURCE_PROXY}
    else:
        allowed = allowed_sources

    mask = sources.isin(allowed) & pd.to_numeric(df[y_col], errors="coerce").notna()
    if not mask.any():
        return None, None, f"No rows with allowed label sources {allowed} (got {sources.value_counts().to_dict()})", []

    work = df.loc[mask].copy()
    y = pd.to_numeric(work[y_col], errors="coerce").astype(int)
    label_source = str(sources.loc[mask].mode().iloc[0]) if mask.any() else "unknown"

    feats = _feature_list(work, disease, label_source)
    for col in feats:
        if col not in work.columns:
            work[col] = 0.0
    X = work[feats].apply(pd.to_numeric, errors="coerce").fillna(0.0)

    return X, y, label_source, feats


def _make_pipeline() -> Pipeline:
    try:
        from xgboost import XGBClassifier
        clf = XGBClassifier(
            n_estimators=280,
            max_depth=5,
            learning_rate=0.05,
            subsample=0.9,
            colsample_bytree=0.9,
            eval_metric="logloss",
            random_state=42,
            n_jobs=-1,
        )
    except ImportError:
        from sklearn.ensemble import RandomForestClassifier
        clf = RandomForestClassifier(n_estimators=300, class_weight="balanced", random_state=42)

    try:
        from imblearn.over_sampling import SMOTE
        from imblearn.pipeline import Pipeline as ImbPipeline
        return ImbPipeline([
            ("scaler", StandardScaler()),
            ("smote", SMOTE(random_state=42)),
            ("clf", clf),
        ])
    except ImportError:
        return Pipeline([("scaler", StandardScaler()), ("clf", clf)])


def train_disease(
    disease: str,
    min_positives: int = MIN_POSITIVES,
    min_negatives: int = MIN_NEGATIVES,
    allow_proxy: bool = False,
) -> Dict[str, Any]:
    df = _load_data()
    X, y, label_source, feats = _prepare_xy(df, disease, ALLOWED_SOURCES_DEFAULT, allow_proxy)

    if X is None or y is None:
        msg = label_source  # holds reason string when failed
        warnings.warn(f"[{disease}] SKIPPED: {msg}")
        return {"disease": disease, "status": "skipped", "reason": msg}

    pos = int(y.sum())
    neg = int(len(y) - pos)
    if pos < min_positives:
        reason = f"Only {pos} positive samples (need >= {min_positives})"
        warnings.warn(f"[{disease}] SKIPPED: {reason}")
        return {"disease": disease, "status": "skipped", "reason": reason, "label_source": label_source}
    if neg < min_negatives:
        reason = f"Only {neg} negative samples (need >= {min_negatives})"
        warnings.warn(f"[{disease}] SKIPPED: {reason}")
        return {"disease": disease, "status": "skipped", "reason": reason, "label_source": label_source}

    if y.nunique() < 2:
        reason = "Only one class present"
        warnings.warn(f"[{disease}] SKIPPED: {reason}")
        return {"disease": disease, "status": "skipped", "reason": reason}

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=42
    )
    pipe = _make_pipeline()
    pipe.fit(X_train, y_train)
    proba = pipe.predict_proba(X_test)[:, 1]
    pred = (proba >= 0.5).astype(int)

    metrics: Dict[str, Any] = {
        "disease": disease,
        "status": "trained",
        "label_source": label_source,
        "n_samples": len(y),
        "positives": pos,
        "negatives": neg,
        "model_type": type(pipe.named_steps.get("clf", pipe.steps[-1][1])).__name__,
        "n_train": len(X_train),
        "n_test": len(X_test),
        "accuracy": round(float(accuracy_score(y_test, pred)), 4),
        "precision": round(float(precision_score(y_test, pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_test, pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_test, proba)), 4),
        "confusion_matrix": confusion_matrix(y_test, pred).tolist(),
        "features": feats,
        "target": TARGET_MAP[disease][0],
    }

    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    slug = disease.lower().replace(" ", "_")
    joblib.dump({"pipeline": pipe, "metrics": metrics}, ARTIFACT_DIR / f"{slug}_classifier.joblib")
    return metrics


def train_all(allow_proxy: bool = False) -> Dict[str, Any]:
    prev = label_prevalence_report(_load_data())
    print("=== Label prevalence before training ===")
    print(json.dumps(prev, indent=2))

    results: Dict[str, Any] = {}
    for d in DISEASES:
        print(f"\n--- {d} ---")
        results[d] = train_disease(d, allow_proxy=allow_proxy)
        print(json.dumps({k: v for k, v in results[d].items() if k != "classification_report"}, indent=2))

    out_path = ARTIFACT_DIR / "metrics_supervised.json"
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved: {out_path}")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train supervised disease classifiers")
    parser.add_argument("--disease", default=None)
    parser.add_argument("--allow-proxy", action="store_true", help="Include proxy_rule labels (not recommended for publication)")
    args = parser.parse_args()
    if args.disease:
        print(json.dumps(train_disease(args.disease, allow_proxy=args.allow_proxy), indent=2))
    else:
        train_all(allow_proxy=args.allow_proxy)
