from __future__ import annotations

import streamlit as st

from app.components.widgets import glass_card, trend_bar
from data.processing import load_reference_dataset
from models.health_engine import run_report_pipeline
from models.tabular_predictor import predict_all
from utils.display_names import display_disease_name, sanitize_user_text


def render() -> None:
    st.title("🧠 Deep Insights")
    st.caption("Why each disease is predicted, what caused it, and what to improve")

    patient = st.session_state.get("active_patient")
    if patient is None:
        df = load_reference_dataset().head(1)
        _, details, _ = predict_all(df)
        patient = details[0]
        st.info("Showing fallback sample. Upload patient data for deep personalized insights.")
    report = run_report_pipeline(patient)

    l, r = st.columns([1.2, 1], gap="large")
    with l:
        st.markdown("### Why Disease Risk is Predicted")
        for disease, d in patient["disease_risks"].items():
            display_name = display_disease_name(disease)
            explanation = sanitize_user_text(d.get("explanation", ""))
            st.markdown(
                f"<div class='glass-card'><b>{display_name}</b><br/><span class='status-pill' style='background:#f5f0ff;color:#5a3b99;border:1px solid #d8c6ff;'>Risk: {d['risk_percent']}% ({d['risk_label']})</span><ul style='margin:0.55rem 0 0 1rem;'><li>{explanation}</li></ul></div>",
                unsafe_allow_html=True,
            )

    with r:
        glass_card("AI Summary", sanitize_user_text(report["ai_insight"]), "Insight")
        glass_card("Early Warning", sanitize_user_text(report["early_warning"]), "Signal")
        st.markdown("### Improvement Priorities")
        sanitized_causes = [
            {"factor": sanitize_user_text(x.get("factor", "")), "impact": x.get("impact", 0)}
            for x in patient["root_cause"]
        ]
        trend_bar(sanitized_causes)

    st.markdown("### Action Plan")
    for rec in report["recommendations"]:
        st.markdown(f"- {sanitize_user_text(rec)}")
