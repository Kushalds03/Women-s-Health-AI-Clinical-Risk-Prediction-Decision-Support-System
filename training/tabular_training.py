from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Tuple

import joblib
import pandas as pd
from sklearn.base import clone
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    r2_score,
    recall_score,
)
from sklearn.multioutput import MultiOutputRegressor
from sklearn.model_selection import train_test_split

from data.synthetic import ensure_synthetic_file
from utils.risk_engine import compute_risk_bundle


DISEASES = [
    "PCOS",
    "Thyroid",
    "Fibroid",
    "Diabetes",
    "Endometriosis",
    "PMS",
    "Prolactin Disorder",
    "Cholesterol",
]
FEATURES = [
    "age",
    "cycle_length",
    "cycle_variability",
    "stress_score",
    "sleep_hours",
    "tsh",
    "fatigue",
    "cramps",
    "pms_severity",
    "pcos_symptom_score",
    "thyroid_symptom_score",
    "fibroid_symptom_score",
    "bmi",
    "glucose",
    "cholesterol",
    "prolactin",
]


def _prepare_features(df: pd.DataFrame) -> pd.DataFrame:
    x = df.copy()
    for col in FEATURES:
        if col not in x.columns:
            if col == "glucose":
                x[col] = pd.to_numeric(x.get("bmi", 22), errors="coerce").fillna(22) * 3.8
            elif col == "cholesterol":
                bmi = pd.to_numeric(x.get("bmi", 22), errors="coerce").fillna(22.0)
                x[col] = 105.0 + (bmi - 22.0) * 4.2
            elif col == "prolactin":
                x[col] = 12.0
            else:
                x[col] = 0.0
        x[col] = pd.to_numeric(x[col], errors="coerce").fillna(float(pd.to_numeric(x[col], errors="coerce").mean() or 0.0))
    return x[FEATURES]


def _build_targets(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, row in df.iterrows():
        bundle = compute_risk_bundle(row)
        rows.append([bundle[d].risk_percent for d in DISEASES])
    return pd.DataFrame(rows, columns=DISEASES)


def _label_from_percent(percent: float) -> str:
    if percent < 40:
        return "LOW"
    if percent < 70:
        return "MODERATE"
    return "HIGH"


def _compute_metrics(y_true: pd.DataFrame, y_pred: pd.DataFrame) -> Dict[str, Dict[str, object]]:
    metrics: Dict[str, Dict[str, object]] = {}
    for disease in DISEASES:
        truth = y_true[disease]
        pred = y_pred[disease]
        truth_labels = truth.apply(_label_from_percent)
        pred_labels = pred.apply(_label_from_percent)
        labels = ["LOW", "MODERATE", "HIGH"]
        metrics[disease] = {
            "mae": round(float(mean_absolute_error(truth, pred)), 4),
            "rmse": round(float(mean_squared_error(truth, pred) ** 0.5), 4),
            "r2": round(float(r2_score(truth, pred)), 4),
            "classification": {
                "accuracy": round(float(accuracy_score(truth_labels, pred_labels)), 4),
                "precision_macro": round(float(precision_score(truth_labels, pred_labels, average="macro", zero_division=0)), 4),
                "recall_macro": round(float(recall_score(truth_labels, pred_labels, average="macro", zero_division=0)), 4),
                "labels": labels,
                "confusion_matrix": confusion_matrix(truth_labels, pred_labels, labels=labels).tolist(),
            },
        }
    return metrics


def _print_metrics(metrics: Dict[str, Dict[str, object]], model_name: str) -> None:
    print(f"\n===== {model_name} EVALUATION (per disease) =====")
    for disease, values in metrics.items():
        cls = values["classification"]
        print(f"\n[{disease}]")
        print(f"  MAE : {values['mae']}")
        print(f"  RMSE: {values['rmse']}")
        print(f"  R2  : {values['r2']}")
        print(f"  Accuracy       : {cls['accuracy']}")
        print(f"  PrecisionMacro : {cls['precision_macro']}")
        print(f"  RecallMacro    : {cls['recall_macro']}")
        print("  ConfusionMatrix (rows=true, cols=pred) [LOW, MODERATE, HIGH]:")
        print(f"    {cls['confusion_matrix']}")


def _evaluate_and_refit(
    base_model: MultiOutputRegressor, x: pd.DataFrame, y: pd.DataFrame
) -> Tuple[MultiOutputRegressor, Dict[str, Dict[str, object]], int, int]:
    x_train, x_test, y_train, y_test = train_test_split(x, y, test_size=0.2, random_state=42)
    eval_model = clone(base_model)
    eval_model.fit(x_train, y_train)
    pred_test = pd.DataFrame(eval_model.predict(x_test), columns=DISEASES, index=y_test.index)
    metrics = _compute_metrics(y_test, pred_test)
    final_model = clone(base_model)
    final_model.fit(x, y)
    return final_model, metrics, len(x_train), len(x_test)


def train_or_refresh_tabular_model(reference_df: pd.DataFrame, artifact_path: Path) -> Tuple[Path, Dict[str, str]]:
    synth_path = Path("data/processed/synthetic_training_dataset.csv")
    synthetic = ensure_synthetic_file(reference_df, synth_path, min_rows=1200)
    train_df = pd.concat([reference_df, synthetic], ignore_index=True)

    x = _prepare_features(train_df)
    y = _build_targets(train_df)

    rf_model = MultiOutputRegressor(RandomForestRegressor(n_estimators=220, random_state=42, n_jobs=-1))
    model, metrics, train_rows, test_rows = _evaluate_and_refit(rf_model, x, y)
    _print_metrics(metrics, model_name="RandomForest")

    artifact_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"model": model, "features": FEATURES, "diseases": DISEASES, "model_type": "rf"}
    joblib.dump(payload, artifact_path)

    metrics_path = artifact_path.parent / "model_metrics.json"
    metrics_payload = {
        "model_type": "rf",
        "rows_used": len(train_df),
        "train_rows": train_rows,
        "test_rows": test_rows,
        "disease_metrics": metrics,
    }
    metrics_path.write_text(json.dumps(metrics_payload, indent=2), encoding="utf-8")
    return artifact_path, {
        "rows_used": str(len(train_df)),
        "synthetic_rows": str(len(synthetic)),
        "metrics_path": str(metrics_path),
    }


def train_or_refresh_xgb_model(reference_df: pd.DataFrame, artifact_path: Path) -> Tuple[Path, Dict[str, str]]:
    try:
        from xgboost import XGBRegressor
    except Exception:
        return artifact_path, {"xgb_status": "xgboost_not_installed"}

    synth_path = Path("data/processed/synthetic_training_dataset.csv")
    synthetic = ensure_synthetic_file(reference_df, synth_path, min_rows=1200)
    train_df = pd.concat([reference_df, synthetic], ignore_index=True)

    x = _prepare_features(train_df)
    y = _build_targets(train_df)
    xgb_model = MultiOutputRegressor(
        XGBRegressor(
            n_estimators=260,
            max_depth=6,
            learning_rate=0.05,
            subsample=0.9,
            colsample_bytree=0.9,
            objective="reg:squarederror",
            random_state=42,
            n_jobs=-1,
        )
    )
    model, metrics, train_rows, test_rows = _evaluate_and_refit(xgb_model, x, y)
    _print_metrics(metrics, model_name="XGBoost")

    artifact_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"model": model, "features": FEATURES, "diseases": DISEASES, "model_type": "xgb"}
    joblib.dump(payload, artifact_path)

    metrics_path = artifact_path.parent / "model_metrics.json"
    metrics_payload = {
        "model_type": "xgb",
        "rows_used": len(train_df),
        "train_rows": train_rows,
        "test_rows": test_rows,
        "disease_metrics": metrics,
    }
    metrics_path.write_text(json.dumps(metrics_payload, indent=2), encoding="utf-8")
    return artifact_path, {
        "rows_used": str(len(train_df)),
        "synthetic_rows": str(len(synthetic)),
        "metrics_path": str(metrics_path),
        "xgb_status": "trained",
    }
