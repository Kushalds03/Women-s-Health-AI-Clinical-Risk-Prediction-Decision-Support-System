from __future__ import annotations

from typing import Iterable, List, Tuple

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from utils.display_names import display_disease_name, sanitize_user_text


RISK_COLORS = {"LOW": "#16a34a", "MODERATE": "#f59e0b", "HIGH": "#dc2626"}

# High-contrast plot text (Streamlit's plotly theme can otherwise force low-contrast labels on white).
_PLOT_TEXT = "#1e1b4b"
_PLOT_TEXT_MUTED = "#312e81"
_PLOT_GRID = "#e5e7eb"


def glass_card(title: str, subtitle: str = "", value: str = "", color: str = "#8ab4ff") -> None:
    st.markdown(
        f"""
        <div class="glass-card">
            <div style="color:#6b5c90;font-size:0.85rem;font-weight:600;">{title}</div>
            <div style="font-size:1.7rem;font-weight:700;color:{color};margin:4px 0;">{value}</div>
            <div class="soft-text">{subtitle}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def risk_chip(name: str, label: str) -> str:
    normalized = "HIGH" if "HIGH" in label else "MODERATE" if "MODERATE" in label else "LOW" if "LOW" in label else label
    color = RISK_COLORS.get(normalized, "#8ab4ff")
    text_color = "#14532d" if normalized == "LOW" else "#78350f" if normalized == "MODERATE" else "#7f1d1d"
    bg = "#dcfce7" if normalized == "LOW" else "#fef3c7" if normalized == "MODERATE" else "#fee2e2"
    return (
        f"<div class='risk-row'><span>{name}</span>"
        f"<span class='status-pill' style='background:{bg};border:1px solid {color};color:{text_color};font-weight:700;'>{label}</span></div>"
    )


def render_risk_panel(risks: List[Tuple[str, str]]) -> None:
    html = "".join([risk_chip(name, label) for name, label in risks])
    st.markdown(f"<div class='glass-card'><h4 style='margin:0 0 0.75rem 0;'>Risk Assessment</h4>{html}</div>", unsafe_allow_html=True)


def render_warning_panel(messages: List[str], title: str = "Data Quality Notices") -> None:
    if not messages:
        return
    max_show = 8
    items = "".join([f"<div class='warning-pill'>{m}</div>" for m in messages[:max_show]])
    extra = len(messages) - max_show
    if extra > 0:
        items += f"<div class='soft-text' style='margin-top:0.5rem;'>+ {extra} more notice(s) omitted for brevity.</div>"
    st.markdown(f"<div class='glass-card'><h4>{title}</h4>{items}</div>", unsafe_allow_html=True)


def hsi_gauge(value: float) -> None:
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=value,
            number={"font": {"color": "#432f75", "size": 34}},
            gauge={
                "axis": {"range": [0, 100], "tickcolor": "#6b5c90"},
                "bar": {"color": "#7C3AED"},
                "bgcolor": "#ffffff",
                "steps": [
                    {"range": [0, 40], "color": "#fee2e2"},
                    {"range": [40, 70], "color": "#fef3c7"},
                    {"range": [70, 100], "color": "#dcfce7"},
                ],
            },
        )
    )
    fig.update_layout(height=220, margin=dict(l=8, r=8, t=20, b=8), paper_bgcolor="#ffffff")
    st.plotly_chart(fig, use_container_width=True)


def hormone_line_chart(df: pd.DataFrame) -> None:
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df["day"], y=df["estrogen"], mode="lines+markers", name="Estrogen", line=dict(color="#7C3AED")))
    fig.add_trace(go.Scatter(x=df["day"], y=df["progesterone"], mode="lines+markers", name="Progesterone", line=dict(color="#F472B6")))
    fig.add_trace(go.Scatter(x=df["day"], y=df["stress"], mode="lines+markers", name="Stress Marker", line=dict(color="#14b8a6")))
    fig.update_layout(
        height=250,
        margin=dict(l=10, r=10, t=10, b=10),
        paper_bgcolor="#ffffff",
        plot_bgcolor="#ffffff",
        legend_font_color="#4b3b73",
        xaxis_title="Cycle Day",
        yaxis_title="Score",
        font=dict(color="#4b3b73"),
        hoverlabel=dict(bgcolor="#f5f0ff", bordercolor="#c4b5fd", font=dict(color="#4b3b73")),
    )
    st.plotly_chart(fig, use_container_width=True)


def trend_bar(contributors: Iterable[dict]) -> None:
    rows = list(contributors)
    for row in rows:
        factor = str(row.get("factor", "Factor"))
        impact = float(row.get("impact", 0.0))
        st.markdown(f"**{factor}**")
        st.progress(int(max(1, min(100, impact))))


def contribution_bars(title: str, contrib: dict) -> None:
    st.markdown(f"#### {title}")
    for k, v in contrib.items():
        st.markdown(f"**{k}: {v}%**")
        st.progress(int(max(1, min(100, float(v)))))


def plot_shap_bar_chart(shap_block: dict, disease: str) -> None:
    """SHAP contribution bar chart for one disease."""
    if not shap_block or not shap_block.get("available"):
        st.caption("SHAP unavailable for this model.")
        return
    names = shap_block.get("feature_names") or [t.get("feature") for t in shap_block.get("top_features", [])]
    names = [sanitize_user_text(n) for n in names]
    display_name = display_disease_name(disease)
    values = shap_block.get("values") or [t.get("shap_value") for t in shap_block.get("top_features", [])]
    if not names:
        return
    colors = ["#dc2626" if float(v) >= 0 else "#2563eb" for v in values]
    fig = go.Figure(go.Bar(x=values, y=names, orientation="h", marker_color=colors))
    fig.update_layout(
        title=dict(text=f"{display_name} — SHAP contributions", font=dict(color=_PLOT_TEXT, size=14)),
        height=max(220, 36 * len(names)),
        paper_bgcolor="#ffffff",
        plot_bgcolor="#fafafa",
        font=dict(color=_PLOT_TEXT),
        margin=dict(l=8, r=24, t=40, b=24),
    )
    try:
        st.plotly_chart(fig, use_container_width=True, theme=None)
    except TypeError:
        st.plotly_chart(fig, use_container_width=True)


def plot_shap_waterfall(shap_block: dict, disease: str, probability: float) -> None:
    """Approximate SHAP waterfall using top features + base value."""
    if not shap_block or not shap_block.get("available"):
        return
    try:
        import shap
    except ImportError:
        st.caption("Install `shap` for waterfall charts.")
        return
    tops = shap_block.get("top_features", [])
    if not tops:
        return
    measures = ["relative"] * len(tops) + ["total"]
    labels = [sanitize_user_text(t["feature"]) for t in tops] + ["Predicted"]
    display_name = display_disease_name(disease)
    values = [t["shap_value"] for t in tops] + [probability]
    fig = go.Figure(go.Waterfall(
        name=display_name,
        orientation="v",
        measure=measures,
        x=labels,
        y=values,
        connector={"line": {"color": "#c4b5fd"}},
    ))
    fig.update_layout(
        title=dict(text=f"{display_name} — SHAP waterfall", font=dict(color=_PLOT_TEXT, size=14)),
        height=320,
        paper_bgcolor="#ffffff",
        font=dict(color=_PLOT_TEXT),
    )
    try:
        st.plotly_chart(fig, use_container_width=True, theme=None)
    except TypeError:
        st.plotly_chart(fig, use_container_width=True)


def plot_disease_risk_bar_chart(disease_risks: dict, title: str = "Supervised probability (% )") -> None:
    """Horizontal bar chart of supervised risk_percent per disease (presentation)."""
    diseases = list(disease_risks.keys())
    display_diseases = [display_disease_name(d) for d in diseases]
    values = []
    colors = []
    for d in diseases:
        det = disease_risks.get(d) or {}
        v = float(det.get("risk_percent") or det.get("rule_risk_percent") or 0)
        values.append(v)
        if not det.get("model_available"):
            colors.append("#9ca3af")
            continue
        if v < 40:
            colors.append("#16a34a")
        elif v < 70:
            colors.append("#f59e0b")
        else:
            colors.append("#dc2626")
    fig = go.Figure(
        go.Bar(
            x=values,
            y=display_diseases,
            orientation="h",
            marker=dict(color=colors, line=dict(color="#ffffff", width=1)),
            text=[f"{v:.0f}%" for v in values],
            textfont=dict(color=_PLOT_TEXT, size=12),
            textposition="outside",
            hovertemplate="<b>%{y}</b><br>ML risk %: %{x:.1f}<extra></extra>",
        )
    )
    fig.update_layout(
        title=dict(text=title, font=dict(color=_PLOT_TEXT, size=16), x=0.02, xanchor="left"),
        height=max(280, 40 * len(diseases)),
        paper_bgcolor="#ffffff",
        plot_bgcolor="#fafafa",
        font=dict(family="Segoe UI, sans-serif", color=_PLOT_TEXT, size=13),
        xaxis=dict(
            range=[0, 105],
            title=dict(text="Percent", font=dict(color=_PLOT_TEXT, size=13)),
            tickfont=dict(color=_PLOT_TEXT_MUTED, size=12),
            gridcolor=_PLOT_GRID,
            zerolinecolor="#cbd5e1",
            linecolor="#94a3b8",
        ),
        yaxis=dict(
            tickfont=dict(color=_PLOT_TEXT, size=12),
            linecolor="#94a3b8",
        ),
        margin=dict(l=8, r=88, t=52, b=48),
        showlegend=False,
    )
    try:
        st.plotly_chart(fig, use_container_width=True, theme=None)
    except TypeError:
        st.plotly_chart(fig, use_container_width=True)
