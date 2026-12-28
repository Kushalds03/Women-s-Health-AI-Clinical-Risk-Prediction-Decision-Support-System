"""Awareness & Resources hub with verified credible women's health links."""

from __future__ import annotations

import html

import streamlit as st

from app.clinical_presentation import CLINICAL_DISCLAIMER
from app.components.disease_catalog import CONDITIONS_CATALOG, CONDITIONS_ORDER
from app.ui import render_html

_CREDIBLE_PORTALS = [
    (
        "World Health Organization (WHO) — Women's Health",
        "Global fact sheets and evidence-based reproductive health guidance.",
        "https://www.who.int/health-topics/women-s-health",
        "WHO",
    ),
    (
        "NIH NICHD — Women's Health & Reproductive Research",
        "National Institutes of Health clinical topics on endocrine, fibroid, and pelvic health.",
        "https://www.nichd.nih.gov/health/topics",
        "NIH · NICHD",
    ),
    (
        "Centers for Disease Control and Prevention (CDC) — Women's Health",
        "Preventive screening guidelines, diabetes, and cardiometabolic health resources.",
        "https://www.cdc.gov/womens-health/",
        "CDC",
    ),
    (
        "NHS — Women's Health Conditions A–Z",
        "Patient-friendly symptom guides and guidance on when to consult a healthcare professional.",
        "https://www.nhs.uk/conditions/",
        "NHS",
    ),
    (
        "PubMed — National Library of Medicine",
        "Search peer-reviewed biomedical literature and clinical practice guidelines.",
        "https://pubmed.ncbi.nlm.nih.gov/",
        "PubMed",
    ),
]


def render() -> None:
    st.title("📚 Awareness & Resources")
    st.caption("Trusted medical education, screening awareness, and verified clinical reference portals")
    st.info(CLINICAL_DISCLAIMER)

    st.markdown("### Credible Medical Reference Portals")
    c1, c2 = st.columns(2, gap="medium")
    for idx, (title, desc, url, badge) in enumerate(_CREDIBLE_PORTALS):
        target = c1 if idx % 2 == 0 else c2
        with target:
            render_html(
                f"""
                <div class="glass-card">
                    <span style="background:#EDE3FF;color:#5B21B6;border-radius:999px;padding:0.18rem 0.6rem;font-size:0.76rem;font-weight:700;">
                        {html.escape(badge)}
                    </span>
                    <div style="font-size:1.05rem;font-weight:800;color:#1F1538;margin:0.45rem 0 0.25rem 0;">
                        {html.escape(title)}
                    </div>
                    <div class="soft-text" style="margin-bottom:0.55rem;">{html.escape(desc)}</div>
                    <a href="{html.escape(url)}" target="_blank" rel="noopener noreferrer"
                       style="color:#6D28D9;font-weight:700;font-size:0.88rem;text-decoration:none;">
                        Visit official resource ↗
                    </a>
                </div>
                """
            )

    st.markdown("### Quick Jump to Condition Guides")
    cols = st.columns(4, gap="medium")
    for idx, key in enumerate(CONDITIONS_ORDER):
        info = CONDITIONS_CATALOG[key]
        with cols[idx % 4]:
            if st.button(f"{info.card_title} Guide →", key=f"aw_jump_{key}", use_container_width=True):
                st.session_state["selected_condition"] = key
                st.session_state["pending_nav_page"] = "🔬 Disease Analysis"
                st.rerun()

    st.markdown("### Preventive Awareness Checklist")
    st.markdown(
        """
        - **Menstrual cycle patterns:** Track cycle length, missed periods, heavy bleeding, and severe pain.
        - **Metabolic & lipid screening:** Ask a clinician about fasting glucose, HbA1c, and lipid panels when indicated.
        - **Thyroid & pituitary checks:** Persistent fatigue, temperature sensitivity, or unexplained cycle changes warrant lab evaluation (TSH, Free T4, prolactin).
        - **Clinical follow-up:** Always confirm AI-assisted screening outputs with qualified healthcare professionals.
        """
    )
