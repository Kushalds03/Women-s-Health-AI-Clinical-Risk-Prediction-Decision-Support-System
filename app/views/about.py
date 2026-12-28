"""About page for Her Health AI platform."""

from __future__ import annotations

import streamlit as st

from app.clinical_presentation import CLINICAL_DISCLAIMER, render_limitations_section
from app.components.disease_catalog import CONDITIONS_CATALOG, CONDITIONS_ORDER
from app.ui import render_html


def render() -> None:
    st.title("ℹ️ About Her Health")
    st.caption("AI-powered clinical decision-support platform for women's health awareness and early risk screening")

    render_html(
        """
        <div class="glass-card">
            <h3 style="margin-top:0;color:#1F1538;">Platform Mission</h3>
            <p class="soft-text">
                <strong>Her Health</strong> brings together structured clinical risk modeling, interactive hormone cycle
                simulation, ultrasound imaging exploration, and clear medical education across 8 core women's health
                conditions—empowering earlier awareness and more informed conversations with clinicians.
            </p>
        </div>
        """
    )

    c1, c2 = st.columns(2, gap="large")
    with c1:
        st.markdown("### 8 Conditions Covered")
        for key in CONDITIONS_ORDER:
            info = CONDITIONS_CATALOG[key]
            st.markdown(f"- **{info.display_title}** — {info.card_subtitle}")

    with c2:
        st.markdown("### Core Modules")
        st.markdown(
            """
            - **Home:** Overview and interactive condition education guides.
            - **Hormone Simulation:** Interactive 28-day endocrine & ovulation simulator.
            - **Risk Prediction:** Supervised ML classifiers paired with clinical rule-engine comparisons and SHAP explainability.
            - **Disease Analysis:** Condition guides, pathway trees, and ultrasound imaging analysis.
            - **Diet & Action Plan / Deep Insights:** Lifestyle guidance, trend analytics, and exportable summaries.
            """
        )

    st.info(CLINICAL_DISCLAIMER)
    render_limitations_section()
