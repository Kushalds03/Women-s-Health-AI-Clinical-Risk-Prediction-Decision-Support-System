from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from app.clinical_presentation import render_model_evaluation_panel
from app.components.widgets import plot_disease_risk_bar_chart
from data.processing import load_reference_dataset
from models.tabular_predictor import predict_all
from utils.display_names import display_disease_name, display_disease_risks, sanitize_user_text


def render() -> None:
    st.markdown(
        """
        <style>
            .risk-section-spacer { margin-top: 1.2rem; }
            .risk-summary-grid { margin: 0.4rem 0 0.9rem 0; }
            .risk-summary-card {
                background: #ffffff;
                border: 1px solid #e9ddff;
                border-radius: 1rem;
                padding: 0.95rem 1rem;
                box-shadow: 0 6px 18px rgba(91, 67, 140, 0.10);
                transition: transform 300ms ease, box-shadow 300ms ease;
                min-height: 112px;
            }
            .risk-summary-card:hover {
                transform: translateY(-4px);
                box-shadow: 0 14px 26px rgba(91, 67, 140, 0.16);
            }
            .risk-summary-title {
                color: #6b5c90;
                font-size: 0.82rem;
                margin-bottom: 0.35rem;
                font-weight: 600;
            }
            .risk-summary-value {
                color: #4b3b73;
                font-size: 1.05rem;
                font-weight: 700;
                line-height: 1.35;
            }
            .risk-chart-card {
                background: #ffffff;
                border: 1px solid #e9ddff;
                border-radius: 1rem;
                padding: 0.9rem 1rem 0.65rem 1rem;
                box-shadow: 0 8px 20px rgba(91, 67, 140, 0.10);
                transition: transform 300ms ease, box-shadow 300ms ease;
                margin-bottom: 1rem;
            }
            .risk-chart-card:hover {
                transform: translateY(-3px);
                box-shadow: 0 14px 24px rgba(91, 67, 140, 0.16);
            }
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.title("Risk analytics")
    st.caption("Multi-modal health analysis — cause–impact views, disease comparison, radar profile, and trend simulation")

    patient = st.session_state.get("active_patient")
    if patient is None:
        df = load_reference_dataset().head(1)
        _, details, _ = predict_all(df)
        patient = details[0]
        st.info("Showing fallback sample. Upload patient data for real risk analytics.")
    causes = patient["root_cause"][:5]
    top_driver = sanitize_user_text(causes[0]["factor"]) if causes else "N/A"

    diseases = ["PCOS", "Diabetes", "Cholesterol", "Thyroid", "Fibroid", "PMS"]
    display_diseases = [display_disease_name(d) for d in diseases]
    dr = patient.get("disease_risks") or {}
    vals = [float(dr.get(d, {}).get("risk_percent", 0) or 0) for d in diseases]
    if vals:
        max_idx = vals.index(max(vals))
        min_idx = vals.index(min(vals))
        highest_text = f"{display_diseases[max_idx]} ({vals[max_idx]:.1f}%)"
        lowest_text = f"{display_diseases[min_idx]} ({vals[min_idx]:.1f}%)"
    else:
        highest_text = "N/A"
        lowest_text = "N/A"

    base_risk = float(sum(vals) / len(vals)) if vals else 45.0
    stress = float((patient.get("clinical_inputs") or {}).get("stress_score", 5.0) or 5.0)
    sleep = float((patient.get("clinical_inputs") or {}).get("sleep_hours", 7.0) or 7.0)
    drift = (stress - 5.0) * 1.2 - (sleep - 7.0) * 1.5
    sim_vals = [
        max(5.0, min(99.0, base_risk + drift - 5.0)),
        max(5.0, min(99.0, base_risk + drift - 2.5)),
        max(5.0, min(99.0, base_risk + drift)),
        max(5.0, min(99.0, base_risk + drift + 2.0)),
        max(5.0, min(99.0, base_risk + drift + 1.0)),
        max(5.0, min(99.0, base_risk + drift + 3.0)),
    ]
    sim = pd.DataFrame({"Month": ["M1", "M2", "M3", "M4", "M5", "M6"], "Risk %": [round(v, 1) for v in sim_vals]})
    trend_delta = float(sim["Risk %"].iloc[-1] - sim["Risk %"].iloc[0])
    trend_text = f"Risk trending {'up' if trend_delta >= 0 else 'down'} by {abs(trend_delta):.1f}% over 6 months"

    causes = [{"factor": sanitize_user_text(x.get("factor", "")), "impact": x.get("impact", 0)} for x in causes]
    st.markdown("<div class='risk-section-spacer'></div>", unsafe_allow_html=True)
    st.markdown("#### Personalized prediction — bar overview")
    plot_disease_risk_bar_chart(display_disease_risks(dr), title="AI-assisted risk assessment (% )")

    st.markdown("<div class='risk-section-spacer'></div>", unsafe_allow_html=True)
    st.markdown("### 🧾 Quick Insights")
    s1, s2, s3, s4 = st.columns(4, gap="medium")
    with s1:
        st.markdown(
            f"<div class='risk-summary-card'><div class='risk-summary-title'>Highest Risk Disease</div><div class='risk-summary-value'>{highest_text}</div></div>",
            unsafe_allow_html=True,
        )
    with s2:
        st.markdown(
            f"<div class='risk-summary-card'><div class='risk-summary-title'>Key Driver</div><div class='risk-summary-value'>{top_driver}</div></div>",
            unsafe_allow_html=True,
        )
    with s3:
        st.markdown(
            f"<div class='risk-summary-card'><div class='risk-summary-title'>Lowest Risk</div><div class='risk-summary-value'>{lowest_text}</div></div>",
            unsafe_allow_html=True,
        )
    with s4:
        st.markdown(
            f"<div class='risk-summary-card'><div class='risk-summary-title'>Trend Insight</div><div class='risk-summary-value'>{trend_text}</div></div>",
            unsafe_allow_html=True,
        )

    st.markdown("<div class='risk-section-spacer'></div>", unsafe_allow_html=True)
    c1, c2 = st.columns(2, gap="large")
    with c1:
        st.markdown("### 📊 Cause vs Impact")
        factors = [x["factor"] for x in causes]
        impacts = [x["impact"] for x in causes]
        fig = go.Figure(
            go.Bar(
                x=factors,
                y=impacts,
                marker=dict(
                    color=impacts,
                    colorscale=[[0.0, "#C4B5FD"], [0.6, "#7C3AED"], [1.0, "#F472B6"]],
                    line=dict(color="#6d47bf", width=1),
                ),
                text=[f"{v:.0f}%" for v in impacts],
                textposition="outside",
                hovertemplate="<b>%{x}</b><br>Impact: %{y:.1f}%<extra></extra>",
            )
        )
        fig.update_layout(
            height=280,
            paper_bgcolor="#ffffff",
            plot_bgcolor="#ffffff",
            font=dict(color="#4b3b73"),
            hoverlabel=dict(bgcolor="#f5f0ff", bordercolor="#c4b5fd", font=dict(color="#4b3b73")),
            margin=dict(l=10, r=10, t=12, b=12),
        )
        st.markdown("<div class='risk-chart-card'>", unsafe_allow_html=True)
        st.plotly_chart(fig, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with c2:
        st.markdown("### 🧬 Disease Comparison")
        colors = ["#7C3AED", "#14b8a6", "#F472B6", "#f59e0b", "#dc2626", "#C4B5FD"]
        fig2 = go.Figure(
            go.Bar(
                x=display_diseases,
                y=vals,
                marker=dict(color=colors[: len(display_diseases)], line=dict(color="#ffffff", width=1)),
                text=[f"{v:.0f}%" for v in vals],
                textposition="outside",
                hovertemplate="<b>%{x}</b><br>Risk: %{y:.1f}%<extra></extra>",
            )
        )
        fig2.update_layout(
            height=280,
            paper_bgcolor="#ffffff",
            plot_bgcolor="#ffffff",
            font=dict(color="#4b3b73"),
            hoverlabel=dict(bgcolor="#f5f0ff", bordercolor="#c4b5fd", font=dict(color="#4b3b73")),
            margin=dict(l=10, r=10, t=12, b=12),
        )
        st.markdown("<div class='risk-chart-card'>", unsafe_allow_html=True)
        st.plotly_chart(fig2, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<div class='risk-section-spacer'></div>", unsafe_allow_html=True)
    st.markdown("### 🕸️ Health Radar Profile")
    radar_keys = ["PCOS", "Diabetes", "Cholesterol", "Thyroid", "Fibroid", "PMS", "Endometriosis"]
    radar_vals = [float(dr.get(d, {}).get("risk_percent", 0) or 0) for d in radar_keys]
    radar_labels = [display_disease_name(d) for d in radar_keys]
    radar_vals.append(radar_vals[0])
    radar_labels.append(radar_labels[0])
    fig3 = go.Figure(
        data=go.Scatterpolar(
            r=radar_vals,
            theta=radar_labels,
            fill="toself",
            line=dict(color="#7C3AED", width=3),
            fillcolor="rgba(124,58,237,0.28)",
            marker=dict(size=8, color="#F472B6"),
            hovertemplate="<b>%{theta}</b><br>Risk: %{r:.1f}%<extra></extra>",
        )
    )
    fig3.update_layout(
        height=500,
        paper_bgcolor="#ffffff",
        font=dict(color="#4b3b73"),
        polar=dict(
            bgcolor="#ffffff",
            radialaxis=dict(range=[0, 100], gridcolor="#e7d8ff"),
            angularaxis=dict(gridcolor="#efe7ff"),
        ),
        hoverlabel=dict(bgcolor="#f5f0ff", bordercolor="#c4b5fd", font=dict(color="#4b3b73")),
        margin=dict(l=26, r=26, t=16, b=16),
    )
    st.markdown("<div class='risk-chart-card'>", unsafe_allow_html=True)
    st.plotly_chart(fig3, use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<div class='risk-section-spacer'></div>", unsafe_allow_html=True)
    st.markdown("### 📉 Trend Simulation")
    fig4 = go.Figure(
        go.Scatter(
            x=sim["Month"],
            y=sim["Risk %"],
            mode="lines+markers+text",
            line=dict(color="#F472B6", width=3),
            marker=dict(size=8, color="#7C3AED"),
            text=[f"{v}%" for v in sim["Risk %"]],
            textposition="top center",
            fill="tozeroy",
            fillcolor="rgba(196,181,253,0.35)",
            hovertemplate="<b>%{x}</b><br>Risk: %{y:.1f}%<extra></extra>",
        )
    )
    fig4.add_annotation(
        x=sim["Month"].iloc[0],
        y=sim["Risk %"].iloc[0],
        text="Baseline",
        showarrow=True,
        arrowcolor="#7C3AED",
        font=dict(color="#5c4298", size=11),
    )
    fig4.add_annotation(
        x=sim["Month"].iloc[-1],
        y=sim["Risk %"].iloc[-1],
        text="Current peak",
        showarrow=True,
        arrowcolor="#F472B6",
        font=dict(color="#8e2f69", size=11),
    )
    fig4.update_layout(
        height=260,
        paper_bgcolor="#ffffff",
        plot_bgcolor="#ffffff",
        font=dict(color="#4b3b73"),
        hoverlabel=dict(bgcolor="#f5f0ff", bordercolor="#c4b5fd", font=dict(color="#4b3b73")),
        margin=dict(l=10, r=10, t=12, b=12),
    )
    st.markdown("<div class='risk-chart-card'>", unsafe_allow_html=True)
    st.plotly_chart(fig4, use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<div class='risk-section-spacer'></div>", unsafe_allow_html=True)
    st.markdown("### 🤖 AI Insight Summary")
    st.markdown(
        f"""
        <div class='risk-summary-card'>
            <div class='risk-summary-title'>Clinical Intelligence Snapshot</div>
            <div class='risk-summary-value' style='font-size:0.98rem;font-weight:600;'>
                • {patient.get('ai_insight', 'AI insight unavailable')}
            </div>
            <div class='soft-text' style='margin-top:0.45rem;'>
                • Early warning: {patient.get('early_warning', 'No warning generated')}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("<div class='risk-section-spacer'></div>", unsafe_allow_html=True)
    render_model_evaluation_panel()
