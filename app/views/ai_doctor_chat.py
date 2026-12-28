from __future__ import annotations

from typing import Any, Dict

import streamlit as st

from data.processing import load_reference_dataset
from models.tabular_predictor import predict_all
from utils.health_ui_engine import format_ai_doctor_response


def _active_patient() -> Dict[str, Any]:
    patient = st.session_state.get("active_patient")
    if isinstance(patient, dict):
        return patient
    df = load_reference_dataset().head(1)
    _, details, _ = predict_all(df)
    if details:
        return details[0]
    return {}


def render() -> None:
    st.markdown(
        """
        <style>
            .chat-wrap { margin-top: 0.75rem; }
            .chat-row-user { display: flex; justify-content: flex-end; margin: 0.45rem 0; }
            .chat-row-ai { display: flex; justify-content: flex-start; margin: 0.55rem 0 0.8rem 0; }
            .chat-bubble-user {
                max-width: 74%;
                background: linear-gradient(135deg, #5b3dc4, #3f2a8e);
                color: #ffffff !important;
                padding: 0.75rem 0.9rem;
                border-radius: 14px 14px 4px 14px;
                box-shadow: 0 4px 14px rgba(63, 42, 142, 0.25);
            }
            .doctor-card {
                max-width: 82%;
                background: #ffffff;
                color: #2D1B4E !important;
                border: 1px solid #eadfff;
                border-radius: 14px;
                padding: 0.85rem 1rem;
                box-shadow: 0 6px 16px rgba(67, 47, 117, 0.10);
                animation: fadeIn 0.35s ease;
            }
            .doctor-title { font-weight: 800; margin-bottom: 0.4rem; }
            .doctor-sec { margin-top: 0.45rem; }
            .risk-pill { display: inline-block; border-radius: 999px; padding: 0.2rem 0.55rem; font-weight: 700; }
            .risk-safe { background: #e7f8ee; color: #176b3d !important; border: 1px solid #9fdfbb; }
            .risk-mod { background: #fff3e0; color: #8a6400 !important; border: 1px solid #f1c885; }
            .risk-avoid { background: #ffe9e9; color: #9f1f1f !important; border: 1px solid #f3a8a8; }
            .mini-summary {
                background: #f5f0ff;
                border: 1px solid #e7dcff;
                border-radius: 10px;
                padding: 0.5rem 0.65rem;
                margin-bottom: 0.55rem;
                font-size: 0.9rem;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.title("💬 AI Doctor Chat")
    st.caption("Ask diet questions based on your current profile.")
    patient = _active_patient()
    if "chat_history" not in st.session_state:
        st.session_state["chat_history"] = []

    with st.form("doctor_chat_form", clear_on_submit=True):
        user_input = st.text_input(
            "Ask your diet question",
            placeholder="Can I eat pizza?",
            key="chat_input",
        )
        submitted = st.form_submit_button("Send")

    if submitted and user_input.strip():
        st.session_state["chat_history"].append(("user", user_input.strip()))
        with st.spinner("Analyzing your meal..."):
            response = format_ai_doctor_response(user_input.strip(), patient)
        st.session_state["chat_history"].append(("ai", response))

    if not st.session_state["chat_history"]:
        st.markdown(
            '<div class="chat-ai">Ask about any food (e.g., "Can I eat pizza?"). '
            "I will return verdict, reason, and better alternatives.</div>",
            unsafe_allow_html=True,
        )
    st.markdown('<div class="chat-wrap">', unsafe_allow_html=True)
    for role, msg in st.session_state["chat_history"]:
        if role == "user":
            st.markdown(
                f'<div class="chat-row-user"><div class="chat-bubble-user">👤 {msg}</div></div>',
                unsafe_allow_html=True,
            )
        else:
            if isinstance(msg, dict):
                verdict = str(msg.get("verdict", "🟡 MODERATE"))
                risk_cls = "risk-mod"
                if "SAFE" in verdict:
                    risk_cls = "risk-safe"
                elif "AVOID" in verdict:
                    risk_cls = "risk-avoid"
                nutrition = msg.get("nutrition", {}) or {}
                risk_items = msg.get("risk_interpretation", []) or []
                advice = msg.get("advice", []) or []
                alternatives = msg.get("alternatives", []) or []
                st.markdown(
                    "<div class='chat-row-ai'><div class='doctor-card'>"
                    "<div class='doctor-title'>🩺 Doctor Response</div>"
                    f"<div class='mini-summary'><b>🧠 Quick Summary:</b> {msg.get('quick_summary', '')}</div>"
                    "<div class='doctor-sec'><b>🩺 Clinical Verdict</b><br/>"
                    f"<span class='risk-pill {risk_cls}'>{verdict}</span></div>"
                    "<div class='doctor-sec'><b>📊 Nutritional Breakdown</b>"
                    f"<ul><li>Calories: {float(nutrition.get('calories', 0.0)):.0f} kcal</li>"
                    f"<li>Protein: {float(nutrition.get('protein', 0.0)):.1f}g</li>"
                    f"<li>Carbs: {float(nutrition.get('carbs', 0.0)):.1f}g</li>"
                    f"<li>Fat: {float(nutrition.get('fat', 0.0)):.1f}g</li></ul></div>"
                    "<div class='doctor-sec'><b>⚠️ Risk Interpretation</b>"
                    + "".join(f"<li>{x}</li>" for x in risk_items[:3])
                    + "</div>"
                    "<div class='doctor-sec'><b>💡 Personalized Advice</b>"
                    + "".join(f"<li>{x}</li>" for x in advice[:3])
                    + "</div>"
                    "<div class='doctor-sec'><b>🔄 Better Alternative</b>"
                    + "".join(f"<li>{x}</li>" for x in alternatives[:2])
                    + f"<div style='margin-top:0.35rem;font-size:0.85rem;'>{msg.get('confidence_note', '')}</div>"
                    + "</div>"
                    "</div></div>",
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    f'<div class="chat-row-ai"><div class="doctor-card">🩺 {msg}</div></div>',
                    unsafe_allow_html=True,
                )
    st.markdown("</div>", unsafe_allow_html=True)
