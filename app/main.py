from __future__ import annotations

import os

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
os.environ.setdefault("TF_ENABLE_ONEDNN_OPTS", "0")

import streamlit as st

from app.components.disease_catalog import get_condition
from app.ui import apply_theme, render_html
from app.views import (
    about,
    ai_doctor_chat,
    awareness_resources,
    dashboard,
    deep_insights,
    diet_plan,
    disease_analysis,
    hormone_simulation,
    insights,
    patient_analysis,
    report,
    risk_analytics,
)


def _sync_route_from_query_params() -> None:
    """Support direct /disease/<slug> deep links via Streamlit query params."""
    try:
        route_val = str(st.query_params.get("route") or st.query_params.get("disease") or "").strip()
    except Exception:
        return
    if not route_val:
        return
    slug = route_val.split("/")[-1].strip().lower()
    if get_condition(slug) is not None and not st.session_state.get("selected_condition"):
        st.session_state["selected_condition"] = slug
        if st.session_state.get("nav_page") not in ("🏠 Home", "🔬 Disease Analysis"):
            st.session_state["nav_page"] = "🏠 Home"


def main() -> None:
    st.set_page_config(
        page_title="Her Health AI — Clinical decision support",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    apply_theme()

    render_html(
        """
        <div class="sidebar-brand">
            <div class="sidebar-brand-icon">🧬</div>
            <div>
                <div class="sidebar-brand-title">Her Health</div>
                <div class="sidebar-brand-tagline">AI-assisted risk assessment · multi-modal health analysis</div>
            </div>
        </div>
        """,
        target=st.sidebar,
    )

    st.session_state.setdefault("nav_page", "🏠 Home")
    st.session_state.setdefault("selected_condition", None)
    _sync_route_from_query_params()

    pending_nav = st.session_state.pop("pending_nav_page", None)
    if pending_nav is not None:
        st.session_state["nav_page"] = pending_nav

    st.sidebar.markdown('<div class="sidebar-nav-label">Navigate</div>', unsafe_allow_html=True)
    page = st.sidebar.radio(
        "Primary navigation",
        [
            "🏠 Home",
            "🧬 Hormone Simulation",
            "🩺 Risk Prediction",
            "🔬 Disease Analysis",
            "📚 Awareness & Resources",
            "📊 Health Insights",
            "📈 Risk Analytics",
            "🥗 Diet & Action Plan",
            "💬 AI Doctor Chat",
            "📄 Report",
            "🧠 Deep Insights",
            "ℹ️ About",
        ],
        key="nav_page",
        label_visibility="collapsed",
    )

    if page not in ("🏠 Home", "🔬 Disease Analysis") and st.session_state.get("selected_condition") is not None:
        st.session_state["selected_condition"] = None
        try:
            if "route" in st.query_params:
                del st.query_params["route"]
        except Exception:
            pass

    if page == "🏠 Home":
        dashboard.render()
    elif page == "🧬 Hormone Simulation":
        hormone_simulation.render()
    elif page == "🩺 Risk Prediction":
        patient_analysis.render()
    elif page == "🔬 Disease Analysis":
        disease_analysis.render()
    elif page == "📚 Awareness & Resources":
        awareness_resources.render()
    elif page == "📊 Health Insights":
        insights.render()
    elif page == "📈 Risk Analytics":
        risk_analytics.render()
    elif page == "🥗 Diet & Action Plan":
        diet_plan.render()
    elif page == "💬 AI Doctor Chat":
        ai_doctor_chat.render()
    elif page == "📄 Report":
        report.render()
    elif page == "🧠 Deep Insights":
        deep_insights.render()
    elif page == "ℹ️ About":
        about.render()


if __name__ == "__main__":
    main()
