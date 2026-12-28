"""Lavender/purple Her Health AI dashboard and interactive condition explorer."""

from __future__ import annotations

import html

import streamlit as st

from app.components.disease_catalog import CONDITIONS_CATALOG, CONDITIONS_ORDER
from app.components.disease_detail import render_condition_detail
from app.ui import render_html

_LEAF_SVG = (
    '<svg viewBox="0 0 36 36" width="32" height="32" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
    '<defs><linearGradient id="hhLeaf" x1="4" y1="30" x2="31" y2="5" gradientUnits="userSpaceOnUse">'
    '<stop offset="0%" stop-color="#6D28D9"/><stop offset="100%" stop-color="#A855F7"/>'
    '</linearGradient></defs>'
    '<path d="M7 29C7 17 15 8 29 7C28 21 19 29 7 29Z" fill="url(#hhLeaf)"/>'
    '<path d="M9 27C14 21 20 15 26 10" stroke="#F5F0FF" stroke-width="2" stroke-linecap="round"/>'
    '</svg>'
)

_BRAIN_SVG = (
    '<svg viewBox="0 0 40 40" width="34" height="34" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
    '<circle cx="20" cy="20" r="18" fill="#F3E8FF" stroke="#D8C5FF" stroke-width="1.5"/>'
    '<path d="M16.5 12.5C13.8 12.5 12 14.3 12 16.7C10.9 17.5 10.5 19 11 20.5C10.5 22 11.2 23.8 12.6 24.4C12.8 26.3 14.3 27.6 16.4 27.6C17.7 27.6 18.8 27 19.5 26V13.5C18.8 12.9 17.8 12.5 16.5 12.5Z" fill="#E9D5FF" stroke="#7C3AED" stroke-width="1.7"/>'
    '<path d="M23.5 12.5C26.2 12.5 28 14.3 28 16.7C29.1 17.5 29.5 19 29 20.5C29.5 22 28.8 23.8 27.4 24.4C27.2 26.3 25.7 27.6 23.6 27.6C22.3 27.6 21.2 27 20.5 26V13.5C21.2 12.9 22.2 12.5 23.5 12.5Z" fill="#DDD6FE" stroke="#7C3AED" stroke-width="1.7"/>'
    '</svg>'
)

_HERO_ILLUSTRATION_SVG = (
    '<svg viewBox="0 0 280 230" width="100%" height="215" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
    '<defs>'
    '<linearGradient id="bgGlow" x1="30" y1="20" x2="250" y2="210" gradientUnits="userSpaceOnUse"><stop offset="0%" stop-color="#F6EEFF"/><stop offset="100%" stop-color="#E9D5FF"/></linearGradient>'
    '<linearGradient id="hairGrad" x1="80" y1="30" x2="200" y2="200" gradientUnits="userSpaceOnUse"><stop offset="0%" stop-color="#6B21A8"/><stop offset="100%" stop-color="#3B0764"/></linearGradient>'
    '<linearGradient id="shirtGrad" x1="90" y1="150" x2="195" y2="225" gradientUnits="userSpaceOnUse"><stop offset="0%" stop-color="#C4B5FD"/><stop offset="100%" stop-color="#A78BFA"/></linearGradient>'
    '</defs>'
    '<ellipse cx="152" cy="122" rx="108" ry="90" fill="url(#bgGlow)" opacity="0.72"/>'
    '<path d="M58 196C42 162 44 128 65 104C66 138 72 168 85 196H58Z" fill="#DDD6FE"/>'
    '<path d="M236 198C252 160 248 118 224 92C222 132 214 166 198 198H236Z" fill="#D8B4FE" opacity="0.8"/>'
    '<path d="M214 176C235 152 246 132 248 114C228 122 214 142 204 172Z" fill="#C084FC" opacity="0.65"/>'
    '<path d="M98 106C94 64 118 32 152 34C186 36 205 68 202 114C200 144 214 172 198 198H95C82 170 100 138 98 106Z" fill="url(#hairGrad)"/>'
    '<path d="M96 222C102 178 122 158 148 158C174 158 194 178 200 222H96Z" fill="url(#shirtGrad)"/>'
    '<rect x="135" y="132" width="26" height="32" rx="12" fill="#FDE2D4"/>'
    '<path d="M120 88C120 66 135 54 152 54C169 54 182 68 182 90C182 114 168 134 151 134C133 134 120 112 120 88Z" fill="#FFE6DA"/>'
    '<path d="M119 88C122 64 144 50 164 56C177 60 183 72 184 88C172 78 158 72 142 74C132 75 125 81 119 88Z" fill="url(#hairGrad)"/>'
    '<path d="M132 94C136 97 141 97 145 94" stroke="#4C1D95" stroke-width="2.2" stroke-linecap="round"/>'
    '<path d="M158 94C162 97 167 97 171 94" stroke="#4C1D95" stroke-width="2.2" stroke-linecap="round"/>'
    '<ellipse cx="133" cy="104" rx="6" ry="3.5" fill="#F9A8D4" opacity="0.55"/>'
    '<ellipse cx="169" cy="104" rx="6" ry="3.5" fill="#F9A8D4" opacity="0.55"/>'
    '<path d="M144 114C148 118 155 118 159 114" stroke="#9D4EDD" stroke-width="2.2" stroke-linecap="round"/>'
    '<circle cx="80" cy="66" r="5" fill="#C4B5FD"/>'
    '<circle cx="232" cy="64" r="4" fill="#A855F7" opacity="0.55"/>'
    '</svg>'
)


def _navigate(page_name: str) -> None:
    st.session_state["selected_condition"] = None
    st.session_state["pending_nav_page"] = page_name
    st.rerun()


def _inject_dashboard_styles() -> None:
    render_html(
        """
        <style>
            .hh-header {
                margin-bottom: 1.15rem;
            }
            .hh-title-row {
                display: flex;
                align-items: center;
                gap: 0.65rem;
                flex-wrap: wrap;
            }
            .hh-main-title {
                margin: 0;
                font-size: clamp(1.85rem, 3.2vw, 2.45rem);
                font-weight: 800;
                color: #1F1538;
                letter-spacing: -0.02em;
                line-height: 1.15;
            }
            .hh-brand-accent {
                color: #7C3AED !important;
            }
            .hh-subtitle {
                margin: 0.35rem 0 0 0;
                color: #5C4D7D !important;
                font-size: 1rem;
                font-weight: 500;
            }
            div[data-testid="stVerticalBlockBorderWrapper"]:has(.hh-hero-marker),
            div[data-testid="stVerticalBlockBorderWrapper"]:has(.hh-insights-marker) {
                background: #FFFFFF !important;
                border: 1px solid #E9DFFF !important;
                border-radius: 24px !important;
                padding: 1.25rem 1.35rem !important;
                box-shadow: 0 12px 32px rgba(109, 40, 217, 0.08) !important;
            }
            div[data-testid="stVerticalBlockBorderWrapper"]:has(.hh-cond-marker) {
                background: #FFFFFF !important;
                border: 1px solid #EAE0FF !important;
                border-radius: 20px !important;
                padding: 0.85rem 0.75rem !important;
                box-shadow: 0 8px 22px rgba(109, 40, 217, 0.07) !important;
                transition: transform 0.22s ease, box-shadow 0.22s ease, border-color 0.22s ease !important;
            }
            div[data-testid="stVerticalBlockBorderWrapper"]:has(.hh-cond-marker):hover {
                transform: translateY(-4px);
                border-color: #C4B5FD !important;
                box-shadow: 0 14px 28px rgba(109, 40, 217, 0.14) !important;
            }
            .hh-hero-heading {
                margin: 0 0 0.75rem 0;
                font-size: clamp(1.5rem, 2.5vw, 2.05rem);
                font-weight: 800;
                color: #1F1538;
                line-height: 1.22;
            }
            .hh-hero-copy {
                margin: 0 0 1rem 0;
                color: #5F5080;
                font-size: 0.94rem;
                line-height: 1.5;
            }
            .hh-insights-head {
                display: flex;
                align-items: center;
                gap: 0.6rem;
                margin-bottom: 0.8rem;
            }
            .hh-insights-title {
                margin: 0;
                font-size: 1.3rem;
                font-weight: 800;
                color: #1F1538;
            }
            .hh-insight-item {
                display: flex;
                align-items: center;
                gap: 0.65rem;
                background: #F6F2FF;
                border: 1px solid #EDE5FF;
                border-radius: 12px;
                padding: 0.56rem 0.8rem;
                margin-bottom: 0.52rem;
                color: #2D1B4E;
                font-size: 0.92rem;
                font-weight: 600;
            }
            .hh-check-dot {
                width: 22px;
                height: 22px;
                border-radius: 999px;
                background: #EAE0FF;
                color: #6D28D9 !important;
                display: inline-flex;
                align-items: center;
                justify-content: center;
                font-size: 0.78rem;
                font-weight: 800;
                flex-shrink: 0;
            }
            .hh-section-heading-wrap {
                text-align: center;
                margin: 1.55rem 0 0.35rem 0;
            }
            .hh-section-heading {
                margin: 0;
                font-size: clamp(1.4rem, 2.4vw, 1.85rem);
                font-weight: 800;
                color: #1F1538;
            }
            .hh-heading-bar {
                width: 56px;
                height: 4px;
                border-radius: 999px;
                background: linear-gradient(90deg, #7C3AED, #9333EA);
                margin: 0.55rem auto 0.5rem auto;
            }
            .hh-section-sub {
                text-align: center;
                color: #6B5A8E;
                font-size: 0.92rem;
                margin-bottom: 1rem;
            }
            .hh-cond-inner {
                text-align: center;
                padding: 0.25rem 0.25rem 0.45rem 0.25rem;
            }
            .hh-cond-icon {
                width: 66px;
                height: 66px;
                margin: 0 auto 0.6rem auto;
                border-radius: 18px;
                background: linear-gradient(145deg, #F8F4FF, #EFE6FF);
                border: 1px solid #E5D6FF;
                display: flex;
                align-items: center;
                justify-content: center;
            }
            .hh-cond-title {
                font-size: 1.02rem;
                font-weight: 800;
                color: #1F1538;
                margin-bottom: 0.25rem;
            }
            .hh-cond-sub {
                font-size: 0.81rem;
                color: #6B5A8E;
                line-height: 1.38;
                min-height: 2.2rem;
            }
            .hh-learn-panel {
                background: #FFFFFF;
                border: 1px solid #E5D8FF;
                border-radius: 20px;
                padding: 1.1rem 1.25rem;
                margin-top: 0.9rem;
                box-shadow: 0 8px 24px rgba(109, 40, 217, 0.07);
            }
            .hh-hero-flex {
                display: flex;
                align-items: center;
                justify-content: space-between;
                gap: 1rem;
                flex-wrap: wrap;
                margin-bottom: 0.65rem;
            }
            .hh-hero-text {
                flex: 1.25 1 230px;
            }
            .hh-hero-art {
                flex: 0.95 1 190px;
                display: flex;
                justify-content: center;
                align-items: center;
            }
            button[data-testid="stBaseButton-secondary"] {
                background: #FFFFFF !important;
                color: #2D1B4E !important;
                border: 1.5px solid #D8C5FF !important;
                box-shadow: 0 4px 12px rgba(109, 40, 217, 0.08) !important;
            }
            button[data-testid="stBaseButton-secondary"]:hover {
                background: #F5F0FF !important;
                border-color: #7C3AED !important;
                color: #5B21B6 !important;
            }
            button[data-testid="stBaseButton-secondary"] p,
            button[data-testid="stBaseButton-secondary"] span {
                color: #2D1B4E !important;
            }
        </style>
        """
    )


def _render_learn_more_panel() -> None:
    render_html(
        """
        <div class="hh-learn-panel">
            <h4 style="margin:0 0 0.45rem 0;color:#1F1538;">How Her Health AI Works</h4>
            <p style="margin:0 0 0.55rem 0;color:#4C3B73;font-size:0.93rem;line-height:1.55;">
                Her Health AI combines structured clinical inputs, health-guideline checks, machine learning risk
                estimation, explainability insights, and optional ultrasound image analysis to highlight risk patterns
                across 8 key women's health conditions.
            </p>
            <p style="margin:0;color:#6B5A8E;font-size:0.86rem;">
                <strong>Important:</strong> AI outputs are decision-support estimates for education and clinical exploration—not
                a medical diagnosis. Click any condition card below to explore symptoms, clinical evaluation, and research.
            </p>
        </div>
        """
    )


def _render_overview() -> None:
    _inject_dashboard_styles()
    st.session_state.setdefault("show_dashboard_learn_more", False)

    render_html(
        f"""
        <div class="hh-header">
            <div class="hh-title-row">
                <h1 class="hh-main-title">Welcome to <span class="hh-brand-accent">Her Health</span></h1>
                {_LEAF_SVG}
            </div>
            <p class="hh-subtitle">AI-powered platform to predict and manage 8 key women's health conditions.</p>
        </div>
        """
    )

    hero_col, insights_col = st.columns([1.65, 1.0], gap="large")

    with hero_col:
        with st.container(border=True):
            render_html('<span class="hh-hero-marker"></span>')
            render_html(
                f"""
                <div class="hh-hero-flex">
                    <div class="hh-hero-text">
                        <h2 class="hh-hero-heading">
                            Predict &amp; Manage<br/>
                            <span class="hh-brand-accent">8 Women's Health</span><br/>
                            Conditions Early
                        </h2>
                        <p class="hh-hero-copy">
                            Analyze structured patient records, inspect condition pathways, and explore trusted clinical
                            information for each condition.
                        </p>
                    </div>
                    <div class="hh-hero-art">
                        {_HERO_ILLUSTRATION_SVG}
                    </div>
                </div>
                """
            )
            b_primary, b_secondary, _ = st.columns([1.25, 1.0, 0.85], gap="small")
            with b_primary:
                if st.button("Check Your Risk →", key="dash_check_risk", type="primary", use_container_width=True):
                    _navigate("🩺 Risk Prediction")
            with b_secondary:
                if st.button("Learn More", key="dash_learn_more", type="secondary", use_container_width=True):
                    st.session_state["show_dashboard_learn_more"] = not st.session_state[
                        "show_dashboard_learn_more"
                    ]
                    st.rerun()

    with insights_col:
        with st.container(border=True):
            render_html('<span class="hh-insights-marker"></span>')
            render_html(
                f"""
                <div class="hh-insights-head">
                    {_BRAIN_SVG}
                    <h3 class="hh-insights-title">Deep Insights</h3>
                </div>
                <div class="hh-insight-item"><span class="hh-check-dot">✓</span> AI-based Risk Prediction</div>
                <div class="hh-insight-item"><span class="hh-check-dot">✓</span> Personalized Health Insights</div>
                <div class="hh-insight-item"><span class="hh-check-dot">✓</span> Early Risk Detection</div>
                <div class="hh-insight-item"><span class="hh-check-dot">✓</span> Patient Profiling (K-Means)</div>
                """
            )
            if st.button("Explore Deep Insights →", key="dash_deep_insights", type="secondary", use_container_width=True):
                _navigate("🧠 Deep Insights")

    if st.session_state.get("show_dashboard_learn_more"):
        _render_learn_more_panel()

    render_html(
        """
        <div class="hh-section-heading-wrap">
            <h2 class="hh-section-heading"><span class="hh-brand-accent">8</span> Conditions We Predict</h2>
            <div class="hh-heading-bar"></div>
        </div>
        <p class="hh-section-sub">
            Click any condition card to view symptoms, causes, medical evaluation, management, and latest research updates.
        </p>
        """
    )

    for row_keys in (CONDITIONS_ORDER[:4], CONDITIONS_ORDER[4:]):
        cols = st.columns(4, gap="medium")
        for col, cond_key in zip(cols, row_keys):
            info = CONDITIONS_CATALOG[cond_key]
            with col:
                with st.container(border=True):
                    render_html('<span class="hh-cond-marker"></span>')
                    render_html(
                        f"""
                        <div class="hh-cond-inner">
                            <div class="hh-cond-icon">{info.icon_svg}</div>
                            <div class="hh-cond-title">{html.escape(info.card_title)}</div>
                            <div class="hh-cond-sub">{html.escape(info.card_subtitle)}</div>
                        </div>
                        """
                    )
                    if st.button(
                        f"View {info.card_title} →",
                        key=f"cond_card_{info.key}",
                        type="secondary",
                        use_container_width=True,
                    ):
                        st.session_state["selected_condition"] = info.key
                        st.rerun()


def render() -> None:
    """Render either the selected condition detail page or the main Her Health dashboard."""
    selected_condition = st.session_state.get("selected_condition")
    if selected_condition:
        render_condition_detail(
            str(selected_condition),
            back_label="← Back to Home",
            risk_page_name="🩺 Risk Prediction",
            breadcrumb_root="Disease Analysis",
        )
        return
    _render_overview()
