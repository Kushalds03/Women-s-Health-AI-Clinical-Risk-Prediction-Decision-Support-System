from __future__ import annotations

import json

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from app.clinical_presentation import CLINICAL_DISCLAIMER, render_limitations_section
from app.components.widgets import glass_card, render_risk_panel
from data.processing import load_reference_dataset
from models.health_engine import run_report_pipeline
from utils.display_names import display_disease_name, sanitize_user_text
from utils.prediction_api import predict_tabular


def _build_pdf_markdown(report: dict) -> str:
    lines = [
        "# Women's Health AI — Patient Report",
        "",
        f"**HSI:** {report['hsi']}  ",
        f"**Cycle irregularity:** {report['cycle_irregularity']}%  ",
        f"**Mode:** {report.get('prediction_mode', 'supervised')}  ",
        "",
        "## Supervised predictions",
        "",
    ]
    for row in report.get("export_rows", []):
        lines.append(
            f"- **{display_disease_name(str(row['disease']))}**: {row.get('supervised_percent', '—')}% "
            f"({row.get('risk_label', '—')}) — source: {row.get('label_source')} — "
            f"rule {row.get('rule_percent')}% — diff {row.get('rule_vs_ml_difference')}%"
        )
        if row.get("shap_summary"):
            lines.append(f"  - SHAP: {sanitize_user_text(row['shap_summary'])}")
    lines.extend(["", "## Recommendations", ""])
    for rec in report.get("recommendations", []):
        lines.append(f"- {sanitize_user_text(rec)}")
    lines.extend(["", CLINICAL_DISCLAIMER])
    return "\n".join(lines)


def render() -> None:
    st.title("Final report")
    st.caption("Supervised predictions with rule-engine comparison (not a medical record)")
    st.info(CLINICAL_DISCLAIMER)

    patient = st.session_state.get("active_patient")
    if patient is None:
        df = load_reference_dataset().head(1)
        _, details, _ = predict_tabular(df)
        patient = details[0]
        st.info("Showing fallback sample. Upload patient CSV on Patient Analysis first.")

    report = run_report_pipeline(patient)

    st.markdown("### Supervised risk results")
    r1, r2 = st.columns([1.1, 1], gap="large")
    with r1:
        glass_card("HSI Score", report.get("export_summary", ""), value=str(report["hsi"]))
        st.markdown("### Summary")
        st.markdown(
            f"<div class='glass-card'><ul style='margin:0;padding-left:1rem;'>"
            f"<li>Cycle irregularity: {report['cycle_irregularity']}%</li>"
            f"<li>{report['early_warning']}</li></ul></div>",
            unsafe_allow_html=True,
        )
    with r2:
        st.markdown("### Risk overview")
        panel = []
        for name, val in report["risk_overview"].items():
            if not isinstance(val, dict):
                continue
            disp = display_disease_name(str(name))
            if val.get("model_available"):
                panel.append((disp, f"{val.get('risk_percent')}% ({val.get('risk_label')}) [{val.get('confidence')}]"))
            else:
                panel.append((disp, f"Rule {val.get('rule_risk_percent')}% — no supervised model"))
        render_risk_panel(panel)

    export_df = pd.DataFrame(report.get("export_rows", []))
    st.markdown("### Export")
    st.dataframe(export_df, use_container_width=True)

    csv_bytes = export_df.to_csv(index=False).encode("utf-8")
    st.download_button("Download Report CSV", data=csv_bytes, file_name="patient_report_supervised.csv", mime="text/csv")

    md_report = _build_pdf_markdown(report)
    st.download_button(
        "Download Report Markdown (print to PDF)",
        data=md_report.encode("utf-8"),
        file_name="patient_report.md",
        mime="text/markdown",
    )

    st.markdown("### Hormone Levels (illustrative)")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[1, 4, 7, 10, 13, 16], y=[44, 52, 60, 57, 49, 54], mode="lines+markers", name="Estrogen"))
    fig.add_trace(go.Scatter(x=[1, 4, 7, 10, 13, 16], y=[64, 62, 59, 56, 50, 48], mode="lines+markers", name="Progesterone"))
    fig.update_layout(height=250, paper_bgcolor="#ffffff", plot_bgcolor="#ffffff")
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("### Recommendations")
    for rec in report["recommendations"]:
        st.markdown(f"- {rec}")

    render_limitations_section()
