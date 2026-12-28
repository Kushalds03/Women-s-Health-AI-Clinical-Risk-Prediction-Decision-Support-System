from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from app.components.widgets import trend_bar
from data.processing import load_reference_dataset
from models.tabular_predictor import predict_risk
from utils.display_names import sanitize_user_text


def render() -> None:
    st.title("📊 Reports & Insights")
    st.caption("Root cause drivers, trend view, and AI explanation")

    patient = st.session_state.get("active_patient")
    if patient is None:
        df = load_reference_dataset().head(1)
        _, details, _ = predict_risk(df)
        patient = details[0]
        st.info("Showing fallback sample. Upload patient data for real personalized insights.")

    left, right = st.columns([1.1, 1], gap="large")
    with left:
        st.markdown("### Key Contributors to Risk")
        sanitized_causes = [
            {"factor": sanitize_user_text(x.get("factor", "")), "impact": x.get("impact", 0)}
            for x in patient["root_cause"]
        ]
        trend_bar(sanitized_causes)

    with right:
        st.markdown("### AI Insight Summary")
        st.markdown(
            f"<div class='glass-card'><b>AI Doctor Note</b><ul style='margin:0.5rem 0 0 1rem;'><li>{sanitize_user_text(patient['ai_insight'])}</li><li><b>Early Warning:</b> {sanitize_user_text(patient['early_warning'])}</li></ul></div>",
            unsafe_allow_html=True,
        )

    st.markdown("### Trend Analysis")
    trend = pd.DataFrame(
        {"day": [2, 4, 6, 8, 10, 12, 14], "stress": [53, 55, 60, 66, 68, 70, 72], "progesterone": [64, 63, 61, 58, 54, 50, 47]}
    )
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=trend["day"], y=trend["stress"], mode="lines+markers", name="Stress"))
    fig.add_trace(go.Scatter(x=trend["day"], y=trend["progesterone"], mode="lines+markers", name="Progesterone"))
    fig.add_annotation(x=12, y=70, text="Rising Stress", showarrow=True, arrowhead=2)
    fig.add_annotation(x=14, y=47, text="Progesterone Drop", showarrow=True, arrowhead=2)
    fig.update_traces(line=dict(width=3))
    fig.data[0].line.color = "#F472B6"
    fig.data[1].line.color = "#7C3AED"
    fig.update_layout(
        height=280,
        paper_bgcolor="#ffffff",
        plot_bgcolor="#ffffff",
        font=dict(color="#4b3b73"),
        hoverlabel=dict(bgcolor="#f5f0ff", bordercolor="#c4b5fd", font=dict(color="#4b3b73")),
    )
    st.plotly_chart(fig, use_container_width=True)
