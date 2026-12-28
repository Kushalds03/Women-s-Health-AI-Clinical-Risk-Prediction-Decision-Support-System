from __future__ import annotations

from typing import Dict, List

from utils.action_plan_engine import build_action_plan
from utils.display_names import display_disease_name, sanitize_user_text
from utils.intelligence import ai_doctor_insight, early_warning_signal, root_cause_analysis


def _export_rows(disease_risks: Dict[str, Dict[str, object]]) -> List[Dict[str, object]]:
    rows: List[Dict[str, object]] = []
    for disease, v in disease_risks.items():
        if not isinstance(v, dict):
            continue
        shap = v.get("shap") or {}
        tops = shap.get("top_features") or v.get("top_features") or []
        shap_summary = sanitize_user_text("; ".join(t.get("display", t.get("feature", "")) for t in tops[:5]))
        cmp = v.get("comparison") or {}
        rows.append({
            "disease": display_disease_name(disease),
            "supervised_probability": v.get("probability"),
            "supervised_percent": v.get("risk_percent"),
            "prediction": v.get("prediction"),
            "confidence": v.get("confidence"),
            "risk_label": v.get("risk_label"),
            "label_source": v.get("label_source"),
            "model_available": v.get("model_available"),
            "rule_percent": v.get("rule_risk_percent"),
            "rule_label": v.get("rule_risk_label"),
            "rule_vs_ml_difference": cmp.get("difference"),
            "comparison_status": cmp.get("status"),
            "clinical_review_recommended": cmp.get("review_recommended"),
            "shap_summary": shap_summary,
            "explanation": sanitize_user_text(v.get("explanation", "")),
        })
    return rows


def generate_report(patient: Dict[str, object]) -> Dict[str, object]:
    disease_risks = patient.get("disease_risks", {})
    contributors = root_cause_analysis({
        k: {"risk_score": v.get("risk_score", 0), "risk_label": v.get("risk_label", "LOW"), "factors": v.get("factors", [])}
        for k, v in disease_risks.items()
        if isinstance(v, dict)
    })
    warning = early_warning_signal({k: {"risk_label": v.get("risk_label", "LOW")} for k, v in disease_risks.items() if isinstance(v, dict)})
    insight = ai_doctor_insight({k: {"risk_label": v.get("risk_label", "LOW")} for k, v in disease_risks.items() if isinstance(v, dict)})

    action_plan = build_action_plan(patient, disease_risks)
    export_rows = _export_rows(disease_risks)

    return {
        "hsi": round(float(patient.get("hormonal_stability_index", 50.0)), 2),
        "cycle_irregularity": round(float(patient.get("cycle_irregularity", 20.0)), 2),
        "risk_overview": disease_risks,
        "export_rows": export_rows,
        "export_summary": f"{sum(1 for r in export_rows if r.get('model_available'))} supervised models active on this patient.",
        "contributors": contributors,
        "early_warning": warning,
        "ai_insight": insight,
        "recommendations": action_plan["recommendations"],
        "top_priorities": action_plan["top_priorities"],
        "weekly_plan": action_plan["weekly_plan"],
        "risk_simulation": action_plan["risk_simulation"],
        "personalized_summary": action_plan["personalized_summary"],
        "prediction_mode": patient.get("prediction_mode", "supervised"),
    }
