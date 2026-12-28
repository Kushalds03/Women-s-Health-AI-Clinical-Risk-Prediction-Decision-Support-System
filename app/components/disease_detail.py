"""Reusable educational detail page for the 8 predicted women's health conditions."""

from __future__ import annotations

import html
from typing import Any, Dict, List

import streamlit as st

from app.clinical_presentation import CLINICAL_DISCLAIMER
from app.components.disease_catalog import (
    CONDITIONS_CATALOG,
    CONDITIONS_ORDER,
    ConditionInfo,
    get_condition,
    get_condition_research_updates,
)
from app.ui import render_html
from utils.display_names import display_disease_name

_SECTION_TABS = ["All Sections", "Overview", "Leads To", "Prevention", "Recent Updates", "Resources"]


def _bullet_html(items: List[str]) -> str:
    lis = "".join(f"<li>{html.escape(item)}</li>" for item in items)
    return f"<ul class='hh-list'>{lis}</ul>"


def _clear_disease_route() -> None:
    st.session_state["selected_condition"] = None
    try:
        if "route" in st.query_params:
            del st.query_params["route"]
        if "disease" in st.query_params:
            del st.query_params["disease"]
    except Exception:
        pass


def _sync_disease_route(slug: str) -> None:
    try:
        st.query_params["route"] = f"/disease/{slug}"
    except Exception:
        pass


def _render_active_patient_banner(info: ConditionInfo) -> None:
    patient = st.session_state.get("active_patient")
    if not isinstance(patient, dict):
        return
    disease_risks: Dict[str, Any] = patient.get("disease_risks") or {}
    details = disease_risks.get(info.backend_key)
    if not isinstance(details, dict):
        return

    model_ok = bool(details.get("model_available"))
    pct = float(details.get("risk_percent") if model_ok else details.get("rule_risk_percent") or 0.0)
    lbl = str(details.get("risk_label") if model_ok else details.get("rule_risk_label") or "LOW")
    source_label = "Supervised ML score" if model_ok else "Rule-engine estimate"
    display_name = display_disease_name(info.backend_key)

    render_html(
        f"""
        <div class="hh-patient-strip">
            <div>
                <strong>Active Patient Assessment ({html.escape(display_name)}):</strong>
                <span class="hh-pill-badge">{pct:.1f}% · {html.escape(lbl)}</span>
                <span class="hh-muted-inline">({html.escape(source_label)} — educational decision support, not a medical diagnosis)</span>
            </div>
        </div>
        """
    )


def render_condition_detail(
    condition_key: str,
    *,
    back_label: str = "← Back to Home",
    risk_page_name: str = "🩺 Risk Prediction",
    breadcrumb_root: str = "Disease Analysis",
) -> None:
    """Render the full reusable educational detail view for one condition."""
    info = get_condition(condition_key)
    if info is None:
        st.warning("Selected condition could not be found.")
        if st.button(back_label, key="detail_back_missing"):
            _clear_disease_route()
            st.rerun()
        return

    _sync_disease_route(info.key)

    render_html(
        """
        <style>
            .hh-breadcrumb {
                color: #6B5A8E;
                font-size: 0.88rem;
                font-weight: 600;
                margin-bottom: 0.55rem;
            }
            .hh-breadcrumb strong {
                color: #4C1D95;
            }
            .hh-detail-hero {
                background: #FFFFFF;
                border: 1px solid #E9DFFF;
                border-radius: 22px;
                padding: 1.35rem 1.5rem;
                box-shadow: 0 10px 28px rgba(109, 40, 217, 0.08);
                margin-bottom: 1.05rem;
            }
            .hh-detail-top {
                display: flex;
                align-items: center;
                gap: 1.1rem;
                flex-wrap: wrap;
            }
            .hh-detail-icon-box {
                width: 78px;
                height: 78px;
                border-radius: 20px;
                background: linear-gradient(145deg, #F6F0FF, #EDE2FF);
                border: 1px solid #DFCCFF;
                display: flex;
                align-items: center;
                justify-content: center;
                flex-shrink: 0;
            }
            .hh-detail-title {
                margin: 0;
                font-size: 1.75rem;
                font-weight: 800;
                color: #1F1538;
                line-height: 1.2;
            }
            .hh-detail-subtitle {
                margin: 0.25rem 0 0.45rem 0;
                color: #6B5A8E;
                font-size: 0.96rem;
                font-weight: 500;
            }
            .hh-scope-badge {
                display: inline-block;
                background: #F3EBFF;
                color: #6D28D9;
                border: 1px solid #D8C5FF;
                border-radius: 999px;
                padding: 0.2rem 0.72rem;
                font-size: 0.77rem;
                font-weight: 700;
            }
            .hh-overview-box {
                margin-top: 0.95rem;
                background: #F9F6FF;
                border: 1px solid #EBE0FF;
                border-radius: 14px;
                padding: 0.85rem 1.05rem;
                color: #2D1B4E;
                font-size: 0.95rem;
                line-height: 1.55;
            }
            .hh-patient-strip {
                background: #FFFFFF;
                border: 1px solid #D8C5FF;
                border-left: 4px solid #7C3AED;
                border-radius: 14px;
                padding: 0.75rem 1rem;
                margin-bottom: 1rem;
                color: #2D1B4E;
                font-size: 0.92rem;
            }
            .hh-pill-badge {
                display: inline-block;
                background: linear-gradient(90deg, #7C3AED, #6D28D9);
                color: #FFFFFF !important;
                border-radius: 999px;
                padding: 0.15rem 0.65rem;
                font-size: 0.82rem;
                font-weight: 700;
                margin: 0 0.35rem;
            }
            .hh-muted-inline {
                color: #6B5A8E;
                font-size: 0.85rem;
            }
            .hh-sec-card {
                background: #FFFFFF;
                border: 1px solid #E9DFFF;
                border-radius: 18px;
                padding: 1.15rem 1.25rem;
                box-shadow: 0 6px 20px rgba(109, 40, 217, 0.06);
                margin-bottom: 1rem;
                height: 100%;
            }
            .hh-sec-title {
                margin: 0 0 0.6rem 0;
                font-size: 1.08rem;
                font-weight: 800;
                color: #2D1B4E;
            }
            .hh-sec-p {
                margin: 0 0 0.55rem 0;
                color: #3D2E5C;
                font-size: 0.94rem;
                line-height: 1.58;
            }
            .hh-facts-grid {
                display: grid;
                grid-template-columns: repeat(3, minmax(0, 1fr));
                gap: 0.65rem;
                margin-top: 0.5rem;
            }
            .hh-fact-item {
                background: #F7F3FF;
                border: 1px solid #E7DBFF;
                border-radius: 14px;
                padding: 0.8rem 0.7rem;
                text-align: center;
            }
            .hh-fact-val {
                font-size: 1.04rem;
                font-weight: 800;
                color: #5B21B6;
                margin-bottom: 0.25rem;
            }
            .hh-fact-lbl {
                font-size: 0.8rem;
                color: #524273;
                line-height: 1.35;
            }
            .hh-note-box {
                background: #F6F1FF;
                border-radius: 12px;
                padding: 0.65rem 0.85rem;
                color: #553C8B;
                font-size: 0.87rem;
                line-height: 1.48;
                margin-top: 0.55rem;
            }
            .hh-warn-box {
                background: #FFF9EB;
                border: 1px solid #FDE68A;
                border-radius: 12px;
                padding: 0.75rem 0.95rem;
                margin-top: 0.6rem;
                color: #78350F;
                font-size: 0.9rem;
            }
            .hh-list {
                margin: 0.35rem 0 0 1.15rem;
                padding: 0;
                color: #352754;
                font-size: 0.93rem;
                line-height: 1.58;
            }
            .hh-list li {
                margin-bottom: 0.35rem;
            }
            .hh-research-card {
                background: #FAF7FF;
                border: 1px solid #E5D8FF;
                border-radius: 16px;
                padding: 1rem 1.15rem;
                margin-bottom: 0.8rem;
                transition: transform 0.2s ease, box-shadow 0.2s ease;
            }
            .hh-research-card:hover {
                transform: translateY(-2px);
                box-shadow: 0 8px 20px rgba(109, 40, 217, 0.10);
            }
            .hh-research-meta {
                display: flex;
                align-items: center;
                gap: 0.55rem;
                flex-wrap: wrap;
                margin-bottom: 0.4rem;
            }
            .hh-source-tag {
                background: #EDE3FF;
                color: #5B21B6 !important;
                border-radius: 999px;
                padding: 0.18rem 0.62rem;
                font-size: 0.77rem;
                font-weight: 700;
            }
            .hh-date-tag {
                color: #6B5A8E;
                font-size: 0.8rem;
                font-weight: 600;
            }
            .hh-research-title {
                font-size: 1rem;
                font-weight: 700;
                color: #1F1538;
                margin-bottom: 0.35rem;
                line-height: 1.38;
            }
            .hh-research-summary {
                font-size: 0.91rem;
                color: #443466;
                line-height: 1.5;
                margin-bottom: 0.55rem;
            }
            .hh-research-link {
                display: inline-block;
                color: #6D28D9 !important;
                font-weight: 700;
                font-size: 0.88rem;
                text-decoration: none;
            }
            .hh-research-link:hover {
                text-decoration: underline;
            }
            .hh-takeaway-card {
                background: linear-gradient(135deg, #F6F0FF 0%, #FFFFFF 100%);
                border: 1.5px solid #D8C5FF;
                border-radius: 18px;
                padding: 1.15rem 1.3rem;
                margin: 0.85rem 0 1rem 0;
                box-shadow: 0 8px 22px rgba(109, 40, 217, 0.08);
            }
            @media (max-width: 768px) {
                .hh-detail-hero { padding: 1.05rem; }
                .hh-detail-title { font-size: 1.35rem; }
                .hh-detail-icon-box { width: 60px; height: 60px; }
                .hh-facts-grid { grid-template-columns: 1fr; }
            }
        </style>
        """
    )

    render_html(
        f"<div class='hh-breadcrumb'>{html.escape(breadcrumb_root)} &gt; "
        f"<strong>{html.escape(info.card_title)}</strong> &nbsp;·&nbsp; "
        f"<code>/disease/{html.escape(info.key)}</code></div>"
    )

    nav_left, nav_mid, nav_right = st.columns([1.2, 1.8, 1.4])
    with nav_left:
        if st.button(back_label, key="detail_back_top", use_container_width=True):
            _clear_disease_route()
            st.rerun()
    with nav_mid:
        selected_idx = CONDITIONS_ORDER.index(info.key) if info.key in CONDITIONS_ORDER else 0
        chosen_key = st.selectbox(
            "Switch condition",
            options=CONDITIONS_ORDER,
            index=selected_idx,
            format_func=lambda k: CONDITIONS_CATALOG[k].display_title,
            label_visibility="collapsed",
            key="detail_condition_switcher",
        )
        if chosen_key != info.key:
            st.session_state["selected_condition"] = chosen_key
            _sync_disease_route(chosen_key)
            st.rerun()
    with nav_right:
        if st.button("Check Your Risk →", key="detail_check_risk_top", use_container_width=True):
            _clear_disease_route()
            st.session_state["pending_nav_page"] = risk_page_name
            st.rerun()

    render_html(
        f"""
        <div class="hh-detail-hero">
            <div class="hh-detail-top">
                <div class="hh-detail-icon-box">{info.icon_svg}</div>
                <div style="flex:1;min-width:220px;">
                    <span class="hh-scope-badge">Educational Guide · Not a Medical Diagnosis</span>
                    <h1 class="hh-detail-title">{html.escape(info.display_title)}</h1>
                    <p class="hh-detail-subtitle">{html.escape(info.card_subtitle)}</p>
                </div>
            </div>
            <div class="hh-overview-box">
                <strong>Overview:</strong> {html.escape(info.overview)}
            </div>
        </div>
        """
    )

    _render_active_patient_banner(info)

    active_section = st.radio(
        "Section view",
        options=_SECTION_TABS,
        horizontal=True,
        label_visibility="collapsed",
        key=f"detail_section_tab_{info.key}",
    )

    show_all = active_section == "All Sections"

    if show_all or active_section == "Overview":
        facts_html = "".join(
            f"<div class='hh-fact-item'><div class='hh-fact-val'>{html.escape(v)}</div>"
            f"<div class='hh-fact-lbl'>{html.escape(lbl)}</div></div>"
            for v, lbl in info.key_facts
        )
        ov1, ov2 = st.columns([1.15, 1.0], gap="medium")
        with ov1:
            render_html(
                f"""
                <div class="hh-sec-card">
                    <div class="hh-sec-title">What is {html.escape(info.card_title)}?</div>
                    <p class="hh-sec-p">{html.escape(info.about_what)}</p>
                    <p class="hh-sec-p"><strong>How it affects the body:</strong> {html.escape(info.about_body_impact)}</p>
                    <div class="hh-note-box">{html.escape(info.about_note)}</div>
                </div>
                """
            )
        with ov2:
            render_html(
                f"""
                <div class="hh-sec-card">
                    <div class="hh-sec-title">Key Facts</div>
                    <div class="hh-facts-grid">{facts_html}</div>
                </div>
                """
            )

        sym_col, cause_col = st.columns(2, gap="medium")
        with sym_col:
            render_html(
                f"""
                <div class="hh-sec-card">
                    <div class="hh-sec-title">Common Symptoms</div>
                    {_bullet_html(info.common_symptoms)}
                    <div class="hh-warn-box">
                        <strong>When to seek prompt evaluation:</strong>
                        {_bullet_html(info.warning_signs)}
                    </div>
                    <div class="hh-note-box">{html.escape(info.symptom_variation_note)}</div>
                </div>
                """
            )
        with cause_col:
            render_html(
                f"""
                <div class="hh-sec-card">
                    <div class="hh-sec-title">Causes &amp; Risk Factors</div>
                    <p class="hh-sec-p">Hormonal, genetic, metabolic, and lifestyle contributors include:</p>
                    {_bullet_html(info.causes_factors)}
                </div>
                """
            )

    if show_all or active_section == "Leads To":
        lt1, lt2 = st.columns(2, gap="medium")
        with lt1:
            render_html(
                f"""
                <div class="hh-sec-card">
                    <div class="hh-sec-title">What Can It Lead To?</div>
                    <p class="hh-sec-p">If left unmonitored over time, potential longer-term effects may include:</p>
                    {_bullet_html(info.complications)}
                    <div class="hh-note-box">{html.escape(info.complications_note)}</div>
                </div>
                """
            )
        with lt2:
            render_html(
                f"""
                <div class="hh-sec-card">
                    <div class="hh-sec-title">Diagnosis &amp; Clinical Evaluation</div>
                    {_bullet_html(info.diagnosis_methods)}
                    <div class="hh-note-box">
                        <strong>AI Predictions vs. Clinical Diagnosis:</strong> {html.escape(info.ai_vs_diagnosis_note)}
                    </div>
                </div>
                """
            )

    if show_all or active_section == "Prevention":
        st.markdown("#### Prevention & Management")
        m1, m2, m3 = st.columns(3, gap="medium")
        with m1:
            render_html(
                f"""
                <div class="hh-sec-card">
                    <div class="hh-sec-title">Lifestyle Approaches</div>
                    {_bullet_html(info.lifestyle_management)}
                </div>
                """
            )
        with m2:
            render_html(
                f"""
                <div class="hh-sec-card">
                    <div class="hh-sec-title">Monitoring &amp; Medical Care</div>
                    {_bullet_html(info.medical_management)}
                </div>
                """
            )
        with m3:
            render_html(
                f"""
                <div class="hh-sec-card">
                    <div class="hh-sec-title">When to Consult a Clinician</div>
                    {_bullet_html(info.when_to_consult)}
                </div>
                """
            )

    if show_all or active_section in ("Recent Updates", "Resources"):
        st.markdown("#### Recent Updates & Research")
        st.info(
            "Live research retrieval is not enabled in this offline clinical app—entries below are **not live breaking news** "
            "and are not verified as real-time current updates. They link to verified credible medical guidelines and "
            "resources from WHO, NIH, CDC, and PubMed."
        )
        updates = get_condition_research_updates(info.key)
        for upd in updates:
            render_html(
                f"""
                <div class="hh-research-card">
                    <div class="hh-research-meta">
                        <span class="hh-source-tag">{html.escape(upd.source)}</span>
                        <span class="hh-date-tag">{html.escape(upd.published)}</span>
                    </div>
                    <div class="hh-research-title">{html.escape(upd.title)}</div>
                    <div class="hh-research-summary">{html.escape(upd.summary)}</div>
                    <a class="hh-research-link" href="{html.escape(upd.url)}" target="_blank" rel="noopener noreferrer">
                        Open original source ↗
                    </a>
                </div>
                """
            )

    render_html(
        f"""
        <div class="hh-takeaway-card">
            <div class="hh-sec-title">Key Takeaway</div>
            <p class="hh-sec-p" style="margin-bottom:0.4rem;">{html.escape(info.key_takeaway)}</p>
            <p class="hh-muted-inline" style="margin:0;">
                Early awareness empowers proactive conversations with a qualified healthcare professional.
            </p>
        </div>
        """
    )

    st.info(CLINICAL_DISCLAIMER)

    b1, b2, _ = st.columns([1.2, 1.4, 2.0])
    with b1:
        if st.button(back_label, key="detail_back_bottom", use_container_width=True):
            _clear_disease_route()
            st.rerun()
    with b2:
        if st.button("Check Your Risk →", key="detail_patient_bottom", use_container_width=True):
            _clear_disease_route()
            st.session_state["pending_nav_page"] = risk_page_name
            st.rerun()
