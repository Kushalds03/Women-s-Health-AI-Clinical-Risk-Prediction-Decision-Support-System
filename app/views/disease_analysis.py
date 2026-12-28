"""Disease Analysis hub: 8-condition explorer, Condition Pathway Tree, and Ultrasound Analysis."""

from __future__ import annotations

import html

import streamlit as st

from app.components.disease_catalog import CONDITIONS_CATALOG, CONDITIONS_ORDER
from app.components.disease_detail import render_condition_detail
from app.ui import render_html
from app.views import condition_pathway, image_analysis


def render() -> None:
    selected_condition = st.session_state.get("selected_condition")
    if selected_condition:
        render_condition_detail(
            str(selected_condition),
            back_label="← Back to Disease Analysis",
            risk_page_name="🩺 Risk Prediction",
            breadcrumb_root="Disease Analysis",
        )
        return

    st.title("🔬 Disease Analysis")
    st.caption(
        "Explore clinical condition guides for all 8 predicted conditions, trace patient pathway trees, "
        "or analyze ultrasound imaging."
    )

    tab_guides, tab_pathways, tab_imaging = st.tabs(
        ["Condition Guides (8)", "Condition Pathway Tree", "Ultrasound Image Analysis"]
    )

    with tab_guides:
        st.markdown("#### Select a condition to view detailed educational information")
        for row_keys in (CONDITIONS_ORDER[:4], CONDITIONS_ORDER[4:]):
            cols = st.columns(4, gap="medium")
            for col, cond_key in zip(cols, row_keys):
                info = CONDITIONS_CATALOG[cond_key]
                with col:
                    with st.container(border=True):
                        render_html(
                            f"""
                            <div style="text-align:center;padding:0.3rem 0.2rem 0.4rem 0.2rem;">
                                <div style="width:60px;height:60px;margin:0 auto 0.5rem auto;border-radius:16px;
                                    background:linear-gradient(145deg,#F8F4FF,#EFE6FF);border:1px solid #E5D6FF;
                                    display:flex;align-items:center;justify-content:center;">
                                    {info.icon_svg}
                                </div>
                                <div style="font-weight:800;color:#1F1538;font-size:1rem;">{html.escape(info.card_title)}</div>
                                <div style="font-size:0.8rem;color:#6B5A8E;min-height:2.1rem;margin-top:0.2rem;">
                                    {html.escape(info.card_subtitle)}
                                </div>
                            </div>
                            """
                        )
                        if st.button(
                            f"Open {info.card_title} →",
                            key=f"da_card_{info.key}",
                            use_container_width=True,
                        ):
                            st.session_state["selected_condition"] = info.key
                            st.rerun()

    with tab_pathways:
        condition_pathway.render()

    with tab_imaging:
        image_analysis.render()
