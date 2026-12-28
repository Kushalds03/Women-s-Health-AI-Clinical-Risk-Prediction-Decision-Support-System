from __future__ import annotations

from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

from data.processing import align_with_reference, load_reference_dataset
from models.model_manager import get_or_train_tabular_model
from utils.contributions import get_contributions
from utils.intelligence import ai_doctor_insight, early_warning_signal, root_cause_analysis
from utils.risk_engine import compute_risk_bundle


def _label_from_percent(percent: float) -> str:
    if percent < 40:
        return "LOW"
    if percent < 70:
        return "MODERATE"
    return "HIGH"


def _top_contributor_labels(
    disease: str, factors: List[str], shap_block: List[Dict[str, object]] | None
) -> List[str]:
    if shap_block:
        names = [str(x.get("feature", "")).strip() for x in shap_block[:3] if x.get("feature")]
        if names:
            return names
    return [str(f) for f in factors[:3]]


def _key_factors_influencing_risk(row: pd.Series) -> List[Dict[str, object]]:
    """Heuristic ranking of clinical drivers when SHAP is unavailable (presentation only)."""
    bmi = float(pd.to_numeric(row.get("bmi"), errors="coerce") or 22.0)
    glucose = float(pd.to_numeric(row.get("glucose"), errors="coerce") or (bmi * 3.8))
    stress = float(pd.to_numeric(row.get("stress_score"), errors="coerce") or 5.0)
    sleep = float(pd.to_numeric(row.get("sleep_hours"), errors="coerce") or 7.0)
    tsh = float(pd.to_numeric(row.get("tsh"), errors="coerce") or 2.5)
    cramps = float(pd.to_numeric(row.get("cramps"), errors="coerce") or 0.0)
    cvar = float(pd.to_numeric(row.get("cycle_variability"), errors="coerce") or 0.0)

    scored: List[Tuple[str, float, float]] = [
        ("BMI (metabolic load)", bmi, abs(bmi - 22.0) * 2.2),
        ("Glucose", glucose, max(0.0, glucose - 92.0) * 0.45),
        ("Stress score", stress, stress * 1.8),
        ("Sleep deficit", sleep, max(0.0, 7.5 - sleep) * 2.0),
        ("TSH", tsh, abs(tsh - 2.0) * 3.5),
        ("Menstrual cramps", cramps, cramps * 1.6),
        ("Cycle variability", cvar, cvar * 1.2),
    ]
    scored.sort(key=lambda t: t[2], reverse=True)
    return [{"factor": n, "value": round(v, 2), "influence": round(s, 2)} for n, v, s in scored[:5]]


def _safe_shap_explanations(
    model_payload: Dict[str, object], x_row: pd.DataFrame, diseases: List[str]
) -> Dict[str, List[Dict[str, object]]]:
    try:
        import shap
    except Exception:
        return {}

    model = model_payload.get("model")
    features = list(model_payload.get("features", []))
    estimators = getattr(model, "estimators_", None)
    if estimators is None:
        return {}

    disease_explanations: Dict[str, List[Dict[str, object]]] = {}
    for i, disease in enumerate(diseases):
        if i >= len(estimators):
            continue
        try:
            explainer = shap.TreeExplainer(estimators[i])
            shap_values = explainer.shap_values(x_row)
            if isinstance(shap_values, list):
                shap_arr = np.asarray(shap_values[0], dtype=float)
            else:
                shap_arr = np.asarray(shap_values, dtype=float)
            if shap_arr.ndim > 1:
                shap_arr = shap_arr[0]
            order = np.argsort(np.abs(shap_arr))[::-1][:5]
            disease_explanations[disease] = [
                {
                    "feature": features[idx],
                    "impact": "positive" if float(shap_arr[idx]) >= 0 else "negative",
                    "importance_score": round(float(abs(shap_arr[idx])), 6),
                }
                for idx in order
            ]
        except Exception:
            disease_explanations[disease] = []

    return disease_explanations


def predict_from_csv(upload_df: pd.DataFrame) -> Tuple[pd.DataFrame, List[Dict[str, object]], List[str]]:
    reference_df = load_reference_dataset()
    aligned_df, warnings = align_with_reference(upload_df, reference_df)
    model_payload, _model_meta = get_or_train_tabular_model(reference_df)

    summary_rows: List[Dict[str, object]] = []
    patient_details: List[Dict[str, object]] = []

    for idx in range(len(aligned_df)):
        try:
            row = aligned_df.iloc[idx]
            ref_row = reference_df.iloc[idx % len(reference_df)]

            # preserve compatibility with existing output columns
            pcos_label = row.get("pcos_risk", ref_row.get("pcos_risk", "MODERATE"))
            thyroid_label = row.get("thyroid_risk", ref_row.get("thyroid_risk", "MODERATE"))
            fibroid_label = row.get("fibroid_risk", ref_row.get("fibroid_risk", "MODERATE"))
            stress_label = row.get("stress_level", ref_row.get("stress_level", "MODERATE"))
            life_stage = row.get("life_stage", ref_row.get("life_stage", "Reproductive"))
            cluster = row.get("cluster_label", ref_row.get("cluster_label", "Hormonal Imbalance"))

            risk_bundle = compute_risk_bundle(row)
            x = pd.DataFrame([row]).copy()
            for feat in model_payload["features"]:
                if feat not in x.columns:
                    x[feat] = float(reference_df[feat].mean()) if feat in reference_df.columns else 0.0
            x = x[model_payload["features"]].apply(pd.to_numeric, errors="coerce").fillna(0.0)
            pred = model_payload["model"].predict(x)[0]
            predicted_percent = {disease: float(pred[i]) for i, disease in enumerate(model_payload["diseases"])}
            explanations = _safe_shap_explanations(model_payload, x, model_payload["diseases"])
            risk_dict: Dict[str, Dict[str, object]] = {}
            for disease, result in risk_bundle.items():
                ml_pct = round(float(predicted_percent.get(disease, result.risk_percent)), 1)
                ml_lbl = _label_from_percent(float(ml_pct))
                shap_d = explanations.get(disease) if explanations else None
                top3 = _top_contributor_labels(disease, list(result.factors), shap_d)
                risk_dict[disease] = {
                    "risk_score": round(result.risk_score, 2),
                    "risk_percent": ml_pct,
                    "risk_label": ml_lbl,
                    "ml_risk_percent": ml_pct,
                    "ml_risk_label": ml_lbl,
                    "rule_risk_percent": float(result.risk_percent),
                    "rule_risk_label": str(result.risk_label),
                    "top_contributor_labels": top3,
                    "explanation": (
                        f"{result.explanation} **AI-assisted risk assessment (ML):** {ml_pct}% ({ml_lbl}). "
                        f"**Rule-based estimation:** {float(result.risk_percent):.1f}% ({result.risk_label}) — "
                        "transparent scoring from the same inputs (not a second model)."
                    ),
                    "factors": result.factors,
                    "confidence_pct": ml_pct,
                }

            summary_rows.append(
                {
                    "PCOS Risk": f"{risk_dict['PCOS']['risk_percent']}% ({risk_dict['PCOS']['risk_label']})",
                    "Thyroid Risk": f"{risk_dict['Thyroid']['risk_percent']}% ({risk_dict['Thyroid']['risk_label']})",
                    "Stress Impact": f"{risk_dict['PMS']['risk_percent']}% ({risk_dict['PMS']['risk_label']})",
                    "Fibroid Risk": f"{risk_dict['Fibroid']['risk_percent']}% ({risk_dict['Fibroid']['risk_label']})",
                    "Cholesterol Risk": f"{risk_dict['Cholesterol']['risk_percent']}% ({risk_dict['Cholesterol']['risk_label']})",
                    "Life Stage": life_stage,
                    "Cluster": cluster,
                }
            )

            bmi_v = float(row.get("bmi", 20))
            chol_v = float(row.get("cholesterol", 105.0 + max(0.0, bmi_v - 22.0) * 4.2))
            diabetes_contrib = get_contributions(
                "Diabetes",
                {
                    "Glucose": float(row.get("glucose", bmi_v * 3.8)),
                    "BMI": bmi_v,
                    "Cholesterol": chol_v,
                    "Stress": float(row.get("stress_score", 5)),
                },
            )

            patient_details.append(
                {
                    "patient_index": idx + 1,
                    "hormonal_stability_index": float(row.get("hormonal_stability_index", ref_row.get("hormonal_stability_index", 50.0))),
                    "cycle_irregularity": float(row.get("cycle_irregularity", ref_row.get("cycle_irregularity", 20.0))),
                    "legacy_risks": summary_rows[-1],
                    "disease_risks": risk_dict,
                    "key_factors_ranked": _key_factors_influencing_risk(row),
                    "diabetes_contributors": diabetes_contrib,
                    "clinical_inputs": {
                        "bmi": bmi_v,
                        "cholesterol": chol_v,
                        "glucose": float(row.get("glucose", bmi_v * 3.8)),
                        "stress_score": float(row.get("stress_score", 5)),
                        "sleep_hours": float(row.get("sleep_hours", 7)),
                        "tsh": float(row.get("tsh", 2.5)),
                    },
                    "root_cause": root_cause_analysis(risk_dict),
                    "early_warning": early_warning_signal(risk_dict),
                    "ai_insight": ai_doctor_insight(risk_dict),
                    "explanations": explanations,
                }
            )
        except Exception as exc:
            warnings.append(f"Patient row {idx + 1} used safe fallback due to parsing issue: {exc}")
            safe_row = reference_df.iloc[idx % len(reference_df)]
            fallback_bundle = compute_risk_bundle(safe_row)
            summary_rows.append(
                {
                    "PCOS Risk": f"{fallback_bundle['PCOS'].risk_percent}% ({fallback_bundle['PCOS'].risk_label})",
                    "Thyroid Risk": f"{fallback_bundle['Thyroid'].risk_percent}% ({fallback_bundle['Thyroid'].risk_label})",
                    "Stress Impact": f"{fallback_bundle['PMS'].risk_percent}% ({fallback_bundle['PMS'].risk_label})",
                    "Fibroid Risk": f"{fallback_bundle['Fibroid'].risk_percent}% ({fallback_bundle['Fibroid'].risk_label})",
                    "Cholesterol Risk": f"{fallback_bundle['Cholesterol'].risk_percent}% ({fallback_bundle['Cholesterol'].risk_label})",
                    "Life Stage": safe_row.get("life_stage", "Reproductive"),
                    "Cluster": safe_row.get("cluster_label", "Hormonal Imbalance"),
                }
            )

    return pd.DataFrame(summary_rows), patient_details, warnings


def predict_risk(upload_df: pd.DataFrame) -> Tuple[pd.DataFrame, List[Dict[str, object]], List[str]]:
    """Delegates to supervised classifiers (rule engine = comparison only)."""
    from models.supervised_predictor import predict_dataframe
    return predict_dataframe(upload_df)


def predict_all(upload_df: pd.DataFrame) -> Tuple[pd.DataFrame, List[Dict[str, object]], List[str]]:
    return predict_risk(upload_df)
