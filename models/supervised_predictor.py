"""
Supervised clinical classifiers — primary inference path for Streamlit.

Rule engine outputs are comparison-only, not ML predictions.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import joblib
import numpy as np
import pandas as pd

from data.processing import align_with_reference, load_reference_dataset
from utils.risk_engine import compute_risk_bundle

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_DIR = ROOT / "models" / "artifacts" / "supervised"
METRICS_PATH = ARTIFACT_DIR / "metrics_supervised.json"
LABEL_PREVALENCE = ROOT / "data" / "processed" / "label_prevalence.json"

ALL_DISEASES = [
    "PCOS",
    "Thyroid",
    "Diabetes",
    "Fibroid",
    "Endometriosis",
    "PMS",
    "Prolactin Disorder",
    "Cholesterol",
]

DISEASE_SLUG = {
    "PCOS": "pcos",
    "Thyroid": "thyroid",
    "Diabetes": "diabetes",
    "Fibroid": "fibroid",
    "Endometriosis": "endometriosis",
    "PMS": "pms",
    "Prolactin Disorder": "prolactin_disorder",
    "Cholesterol": "cholesterol",
}

LABEL_SOURCE_DISPLAY = {
    "real_diagnosis": ("REAL LABEL", "🟢", "#dcfce7", "#14532d"),
    "lab_threshold": ("LAB LABEL", "🟡", "#fef3c7", "#78350f"),
    "proxy_rule": ("PROXY LABEL", "🔴", "#fee2e2", "#7f1d1d"),
    "unavailable": ("NO LABEL", "⚪", "#f3f4f6", "#4b5563"),
}

AVAILABILITY_STATUS = {
    "trained": "Supervised Model",
    "skipped": "Insufficient Labels",
    "unavailable": "No Labels",
    "proxy_only": "Proxy Only",
}


def _slug(disease: str) -> str:
    return DISEASE_SLUG.get(disease, disease.lower().replace(" ", "_"))


def _label_from_probability(prob: float) -> str:
    pct = prob * 100.0
    if pct < 40:
        return "LOW"
    if pct < 70:
        return "MODERATE"
    return "HIGH"


def _confidence_tier(prob: float, prediction: int) -> str:
    if prediction == 1:
        if prob >= 0.7:
            return "High"
        if prob >= 0.4:
            return "Moderate"
        return "Low"
    if prob <= 0.3:
        return "Low Risk"
    if prob <= 0.6:
        return "Moderate Risk"
    return "Positive Risk"


def _extract_classifier(pipeline: Any) -> Any:
    if hasattr(pipeline, "named_steps"):
        return pipeline.named_steps.get("clf", pipeline.steps[-1][1])
    if hasattr(pipeline, "steps"):
        return pipeline.steps[-1][1]
    return pipeline


def _prepare_feature_row(row: pd.Series, features: List[str]) -> pd.DataFrame:
    data = {}
    for feat in features:
        if feat in row.index:
            data[feat] = pd.to_numeric(row.get(feat), errors="coerce")
        else:
            data[feat] = 0.0
    x = pd.DataFrame([data])[features]
    return x.apply(pd.to_numeric, errors="coerce").fillna(0.0)


@lru_cache(maxsize=1)
def _load_metrics_registry() -> Dict[str, Any]:
    if METRICS_PATH.exists():
        return json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    return {}


@lru_cache(maxsize=8)
def _load_artifact(disease: str) -> Optional[Dict[str, Any]]:
    path = ARTIFACT_DIR / f"{_slug(disease)}_classifier.joblib"
    if not path.exists():
        return None
    return joblib.load(path)


def get_disease_availability() -> Dict[str, Dict[str, str]]:
    """Panel: Disease | Status for UI."""
    registry = _load_metrics_registry()
    prevalence: Dict[str, Any] = {}
    if LABEL_PREVALENCE.exists():
        prevalence = json.loads(LABEL_PREVALENCE.read_text(encoding="utf-8"))

    out: Dict[str, Dict[str, str]] = {}
    for disease in ALL_DISEASES:
        meta = registry.get(disease, {})
        status_key = str(meta.get("status", "skipped"))
        artifact_ok = _load_artifact(disease) is not None

        if artifact_ok and status_key == "trained":
            ui_status = AVAILABILITY_STATUS["trained"]
            enabled = "true"
        elif status_key == "skipped" and "proxy" in str(meta.get("reason", "")).lower():
            ui_status = AVAILABILITY_STATUS["proxy_only"]
            enabled = "false"
        elif "proxy_rule" in str(prevalence.get(disease, {}).get("label_sources", "")):
            ui_status = AVAILABILITY_STATUS["proxy_only"]
            enabled = "false"
        elif isinstance(prevalence.get(disease, {}).get("label_sources"), dict) and "proxy_rule" in prevalence.get(disease, {}).get("label_sources", {}):
            ui_status = AVAILABILITY_STATUS["proxy_only"]
            enabled = "false"
        elif "unavailable" in str(meta.get("reason", "")).lower() or prevalence.get(disease, {}).get("status") == "no_valid_labels":
            ui_status = AVAILABILITY_STATUS["unavailable"]
            enabled = "false"
        else:
            ui_status = AVAILABILITY_STATUS.get("skipped", "Insufficient Labels")
            enabled = "false"

        out[disease] = {
            "status": ui_status,
            "model_enabled": enabled,
            "label_source": str(meta.get("label_source", prevalence.get(disease, {}).get("label_sources", "unavailable"))),
            "trainable": str(prevalence.get(disease, {}).get("trainable", False)),
        }
    return out


def compute_shap_explanation(
    pipeline: Any, x_row: pd.DataFrame, features: List[str], top_k: int = 5
) -> Dict[str, Any]:
    try:
        import shap
    except ImportError:
        return {"available": False, "top_features": [], "values": [], "base_value": 0.0}

    clf = _extract_classifier(pipeline)
    try:
        explainer = shap.TreeExplainer(clf)
        shap_values = explainer.shap_values(x_row)
    except Exception:
        return {"available": False, "top_features": [], "values": [], "base_value": 0.0}

    if isinstance(shap_values, list):
        arr = np.asarray(shap_values[-1] if len(shap_values) > 1 else shap_values[0], dtype=float)
    else:
        arr = np.asarray(shap_values, dtype=float)
    if arr.ndim > 1:
        arr = arr[0]

    order = np.argsort(np.abs(arr))[::-1][:top_k]
    total = float(np.abs(arr).sum()) or 1.0
    top_features = []
    for idx in order:
        pct = round(float(abs(arr[idx]) / total) * 100.0, 1)
        top_features.append({
            "feature": features[idx],
            "shap_value": round(float(arr[idx]), 5),
            "contribution_pct": pct,
            "direction": "positive" if float(arr[idx]) >= 0 else "negative",
            "display": f"{features[idx]} {'+' if arr[idx] >= 0 else '-'}{pct}%",
        })

    base = float(getattr(explainer, "expected_value", 0.0))
    if isinstance(base, np.ndarray):
        base = float(base[-1]) if len(base) else 0.0

    return {
        "available": True,
        "top_features": top_features,
        "values": [float(arr[i]) for i in order],
        "feature_names": [features[i] for i in order],
        "base_value": base,
    }


def compare_rule_vs_ml(rule_percent: float, ml_percent: float) -> Dict[str, Any]:
    diff = round(abs(rule_percent - ml_percent), 1)
    aligned = diff <= 20.0
    return {
        "rule_percent": round(rule_percent, 1),
        "supervised_percent": round(ml_percent, 1),
        "difference": diff,
        "aligned": aligned,
        "status": "Aligned" if aligned else "Clinical Review Recommended",
        "review_recommended": not aligned,
    }


def predict_disease(
    disease: str,
    row: pd.Series,
    rule_bundle: Dict[str, Any],
) -> Dict[str, Any]:
    """Single disease prediction dict for UI."""
    rule = rule_bundle.get(disease)
    rule_pct = float(rule.risk_percent) if rule else 0.0
    rule_lbl = str(rule.risk_label) if rule else "LOW"

    artifact = _load_artifact(disease)
    availability = get_disease_availability().get(disease, {})
    label_source = "unavailable"
    if artifact:
        label_source = str(artifact.get("metrics", {}).get("label_source", "lab_threshold"))

    base: Dict[str, Any] = {
        "disease": disease,
        "model_available": artifact is not None,
        "availability_status": availability.get("status", "Unavailable"),
        "label_source": label_source,
        "rule_risk_percent": rule_pct,
        "rule_risk_label": rule_lbl,
        "rule_risk_score": round(float(rule.risk_score), 2) if rule else 0.0,
        "factors": list(rule.factors) if rule else [],
    }

    if artifact is None:
        base.update({
            "probability": None,
            "prediction": None,
            "confidence": "Unavailable",
            "risk_percent": rule_pct,
            "risk_label": rule_lbl,
            "risk_score": base["rule_risk_score"],
            "explanation": (
                f"No supervised model for {disease}. Showing rule-engine guideline score only "
                f"({rule_pct:.1f}% — {rule_lbl})."
            ),
            "comparison": compare_rule_vs_ml(rule_pct, rule_pct),
            "top_features": [],
            "shap": {"available": False},
            "top_contributor_labels": [str(f) for f in base["factors"][:3]],
        })
        return base

    metrics = artifact.get("metrics", {})
    features = list(metrics.get("features", []))
    pipeline = artifact["pipeline"]
    x = _prepare_feature_row(row, features)

    proba = float(pipeline.predict_proba(x)[0, 1])
    pred = int(proba >= 0.5)
    pct = round(proba * 100.0, 1)
    lbl = _label_from_probability(proba)
    conf = _confidence_tier(proba, pred)
    shap_block = compute_shap_explanation(pipeline, x, features)
    comparison = compare_rule_vs_ml(rule_pct, pct)

    top_labels = [t["feature"] for t in shap_block.get("top_features", [])[:3]]
    if not top_labels:
        top_labels = [str(f) for f in base["factors"][:3]]

    review_note = ""
    if comparison["review_recommended"]:
        review_note = " ⚠ Clinical review recommended (rule vs supervised difference > 20%)."

    base.update({
        "probability": round(proba, 4),
        "prediction": pred,
        "confidence": conf,
        "risk_percent": pct,
        "risk_label": lbl,
        "ml_risk_percent": pct,
        "ml_risk_label": lbl,
        "rule_risk_percent": rule_pct,
        "rule_risk_label": rule_lbl,
        "risk_score": round(float(rule.risk_score), 2) if rule else 0.0,
        "confidence_pct": pct,
        "comparison": comparison,
        "top_features": shap_block.get("top_features", []),
        "shap": shap_block,
        "top_contributor_labels": top_labels,
        "explanation": (
            f"Supervised probability {pct:.1f}% ({lbl}, {conf}). "
            f"Rule guideline {rule_pct:.1f}% ({rule_lbl}). "
            f"Label provenance: {label_source}.{review_note}"
        ),
    })
    return base


def predict_row(row: pd.Series) -> Dict[str, Dict[str, Any]]:
    bundle = compute_risk_bundle(row)
    return {d: predict_disease(d, row, bundle) for d in ALL_DISEASES}


def predict_dataframe(upload_df: pd.DataFrame) -> Tuple[pd.DataFrame, List[Dict[str, object]], List[str]]:
    """Main entry: aligned CSV → summary table + patient detail dicts."""
    reference_df = load_reference_dataset()
    aligned_df, warnings = align_with_reference(upload_df, reference_df)

    summary_rows: List[Dict[str, object]] = []
    patient_details: List[Dict[str, object]] = []

    for idx in range(len(aligned_df)):
        row = aligned_df.iloc[idx]
        ref_row = reference_df.iloc[idx % len(reference_df)]
        disease_risks = predict_row(row)

        def _fmt(disease: str, key_legacy: str) -> str:
            d = disease_risks.get(disease, {})
            if d.get("model_available"):
                return f"{d.get('risk_percent', 0):.1f}% ({d.get('risk_label', 'LOW')})"
            return f"{d.get('rule_risk_percent', 0):.1f}% ({d.get('rule_risk_label', 'LOW')}) [rule only]"

        summary_rows.append({
            "PCOS Risk": _fmt("PCOS", "PCOS"),
            "Thyroid Risk": _fmt("Thyroid", "Thyroid"),
            "Stress Impact": _fmt("PMS", "PMS"),
            "Fibroid Risk": _fmt("Fibroid", "Fibroid"),
            "Cholesterol Risk": _fmt("Cholesterol", "Cholesterol"),
            "Life Stage": row.get("life_stage", ref_row.get("life_stage", "Reproductive")),
            "Cluster": row.get("cluster_label", ref_row.get("cluster_label", "—")),
        })

        patient_details.append({
            "patient_index": idx + 1,
            "hormonal_stability_index": float(row.get("hormonal_stability_index", ref_row.get("hormonal_stability_index", 50.0))),
            "cycle_irregularity": float(row.get("cycle_irregularity", ref_row.get("cycle_irregularity", 20.0))),
            "legacy_risks": summary_rows[-1],
            "disease_risks": disease_risks,
            "supervised_predictions": {k: v for k, v in disease_risks.items() if v.get("model_available")},
            "disease_availability": get_disease_availability(),
            "prediction_mode": "supervised",
            "key_factors_ranked": _key_factors_from_shap(disease_risks),
            "diabetes_contributors": _diabetes_contributors(row),
            "clinical_inputs": {
                "bmi": float(row.get("bmi", 22)),
                "cholesterol": float(row.get("cholesterol", np.nan)) if pd.notna(row.get("cholesterol")) else None,
                "glucose": float(row.get("glucose", row.get("rbsmg_dl", np.nan))),
                "stress_score": float(row.get("stress_score", 5)),
                "sleep_hours": float(row.get("sleep_hours", 7)),
                "tsh": float(row.get("tsh", 2.5)),
            },
            "root_cause": _root_cause_supervised(disease_risks),
            "early_warning": _early_warning_supervised(disease_risks),
            "ai_insight": _ai_insight_supervised(disease_risks),
            "explanations": {k: v.get("shap", {}) for k, v in disease_risks.items()},
        })

    return pd.DataFrame(summary_rows), patient_details, warnings


def _key_factors_from_shap(disease_risks: Dict[str, Dict[str, Any]]) -> List[Dict[str, object]]:
    scored: List[Tuple[str, float]] = []
    for disease, d in disease_risks.items():
        if not d.get("model_available"):
            continue
        for t in d.get("top_features", [])[:2]:
            scored.append((f"{t.get('feature')} ({disease})", float(t.get("contribution_pct", 0))))
    scored.sort(key=lambda x: x[1], reverse=True)
    return [{"factor": n, "value": "—", "influence": s} for n, s in scored[:5]]


def _diabetes_contributors(row: pd.Series) -> Dict[str, float]:
    bmi = float(pd.to_numeric(row.get("bmi"), errors="coerce") or 22)
    glu = float(pd.to_numeric(row.get("glucose", row.get("rbsmg_dl")), errors="coerce") or (bmi * 3.8))
    from utils.contributions import get_contributions
    return get_contributions(
        "Diabetes",
        {"Glucose": glu, "BMI": bmi, "Cholesterol": float(row.get("cholesterol", 180) or 180), "Stress": float(row.get("stress_score", 5))},
    )


def _root_cause_supervised(disease_risks: Dict[str, Dict[str, Any]]) -> List[Dict[str, object]]:
    from utils.intelligence import root_cause_analysis
    compat = {k: {"risk_score": v.get("risk_score", 0), "risk_label": v.get("risk_label", "LOW"), "factors": v.get("factors", [])} for k, v in disease_risks.items()}
    return root_cause_analysis(compat)


def _early_warning_supervised(disease_risks: Dict[str, Dict[str, Any]]) -> str:
    from utils.intelligence import early_warning_signal
    compat = {k: {"risk_label": v.get("risk_label", "LOW")} for k, v in disease_risks.items()}
    return early_warning_signal(compat)


def _ai_insight_supervised(disease_risks: Dict[str, Dict[str, Any]]) -> str:
    from utils.intelligence import ai_doctor_insight
    compat = {k: {"risk_label": v.get("risk_label", "LOW")} for k, v in disease_risks.items()}
    return ai_doctor_insight(compat)


def label_badge_html(label_source: str) -> str:
    key = str(label_source).lower().replace(" ", "_")
    if "real" in key:
        key = "real_diagnosis"
    elif "lab" in key:
        key = "lab_threshold"
    elif "proxy" in key:
        key = "proxy_rule"
    else:
        key = "unavailable"
    text, emoji, bg, fg = LABEL_SOURCE_DISPLAY.get(key, LABEL_SOURCE_DISPLAY["unavailable"])
    return (
        f"<span style='display:inline-block;padding:0.2rem 0.55rem;border-radius:999px;"
        f"font-size:0.72rem;font-weight:800;background:{bg};color:{fg};'>"
        f"{emoji} {text}</span>"
    )
