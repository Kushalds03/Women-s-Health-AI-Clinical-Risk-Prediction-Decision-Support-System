from __future__ import annotations

import pandas as pd
import streamlit as st

from app.clinical_presentation import CLINICAL_DISCLAIMER, render_clinical_disclaimer
from app.components.widgets import glass_card
from app.ui import render_html
from models.multimodal_fusion import fuse_disease
from models.multimodal_image_predictor import analyze_ultrasound, run_yolo_detection
from utils.display_names import display_disease_name, sanitize_user_text
from utils.follicle_detection import detect_follicles_experimental
from utils.prediction_api import combine_results, predict_tabular


def _prob_card(title: str, prob_pct: float, evidence: list[str]) -> None:
    color = "#dc2626" if prob_pct >= 70 else "#f59e0b" if prob_pct >= 40 else "#16a34a"
    tier = "High" if prob_pct >= 70 else "Moderate" if prob_pct >= 40 else "Low"
    render_html(
        f"""
        <div class="glass-card" style="border-left:4px solid {color};">
            <h4 style="margin:0;color:#3b2a5c;">{title}</h4>
            <p style="font-size:2rem;font-weight:900;color:{color};margin:0.2rem 0;">{prob_pct:.0f}%</p>
            <p style="margin:0;font-weight:700;color:{color};">{tier} Risk</p>
        </div>
        """
    )
    if evidence:
        st.caption("Top evidence: " + sanitize_user_text(evidence[0]))


def _render_fusion_block(patient: dict, result: dict) -> None:
    dr = patient.get("disease_risks") or {}
    st.markdown("#### Multimodal fusion (tabular + ultrasound)")
    for disease in ("PCOS", "Fibroid", "Prolactin Disorder"):
        tab = dr.get(disease) or {}
        img_key = {
            "PCOS": "pcos_probability",
            "Fibroid": "fibroid_probability",
            "Prolactin Disorder": None,
        }.get(disease)
        probs = result.get("disease_probabilities") or {}
        img_p = float(probs.get(img_key, 0)) if img_key else None
        tab_pct = tab.get("risk_percent")
        if tab_pct is None:
            continue
        fx = fuse_disease(disease, float(tab_pct), img_p)
        disp = display_disease_name(disease)
        c1, c2, c3 = st.columns(3)
        c1.metric("Tabular", f"{fx.get('tabular_percent', '—')}%")
        c2.metric("Imaging", f"{fx.get('image_percent', '—')}%")
        c3.metric("Fused", f"{fx.get('fused_percent', '—')}%")
        if fx.get("discordant"):
            st.warning(f"⚠ Clinical Review Recommended — {disp} difference {fx.get('difference')}%")
        else:
            st.success(f"{disp}: Aligned ({fx.get('status')})")


def render() -> None:
    st.title("Multi-disease ultrasound analysis")
    st.caption("AI-assisted ultrasound screening, visual explainability, and tabular risk fusion")
    st.info(CLINICAL_DISCLAIMER)
    render_clinical_disclaimer(expanded=False)

    left, right = st.columns([1, 1.2], gap="large")

    with left:
        st.markdown("### Upload ultrasound")
        image_file = st.file_uploader("Ultrasound image", type=["png", "jpg", "jpeg"], key="scan_image")
        patient_csv = st.file_uploader("Optional: patient CSV for fusion", type=["csv"], key="fusion_csv")
        if image_file is None:
            st.info("Upload an image to run the ultrasound analysis.")
            return
        image_bytes = image_file.read()
        try:
            with st.spinner("Analyzing ultrasound image…"):
                result = analyze_ultrasound(image_bytes)
                follicle_result = detect_follicles_experimental(image_bytes)
        except Exception as exc:
            st.error("Image analysis failed.")
            with st.expander("Technical detail"):
                st.code(str(exc))
            return

        st.image(result["annotated_image"], caption="Detected regions of interest", use_container_width=True)
        if result.get("attention_image") is not None:
            st.image(result["attention_image"], caption="Visual attention map overlay", use_container_width=True)

    with right:
        st.markdown("### Ultrasound condition probabilities")
        probs = result.get("disease_probabilities") or {}
        evidence = (result.get("explanation") or {}).get("evidence", [])

        _prob_card("Fibroid", float(probs.get("fibroid_probability", 0)) * 100, evidence)
        _prob_card("PMOS", float(probs.get("pcos_probability", 0)) * 100, evidence)
        _prob_card("Ovarian cyst", float(probs.get("ovarian_cyst_probability", 0)) * 100, evidence)
        _prob_card("Endometriosis", float(probs.get("endometriosis_probability", 0)) * 100, evidence)

        st.markdown(f"**Primary finding:** {sanitize_user_text(result.get('primary_finding', '—'))} ({result.get('primary_probability', 0)}%)")
        st.markdown(f"**Summary:** {sanitize_user_text(result.get('explanation_text', ''))}")

        with st.expander("Detected regions", expanded=True):
            dets = result.get("detections") or []
            if dets:
                st.dataframe(pd.DataFrame(dets), use_container_width=True, hide_index=True)
            else:
                st.caption("No localized bounding boxes detected — full-image assessment displayed.")

        with st.expander("Medical explanation bullets"):
            for line in evidence:
                st.markdown(f"- {sanitize_user_text(line)}")

        if str(result.get("label", "")).lower() == "abnormal" or float(probs.get("fibroid_probability", 0)) >= 0.5:
            with st.expander("Additional measurements (experimental)"):
                i1, i2 = st.columns(2)
                with i1:
                    glass_card("Follicle count", follicle_result.get("note", ""), value=str(follicle_result.get("count", "—")))
                with i2:
                    glass_card("Endometrial thickness", "", value=str(follicle_result.get("thickness_mm", "—")))

        if patient_csv is not None:
            try:
                p_df = pd.read_csv(patient_csv)
                _, details, _ = predict_tabular(p_df.head(1))
                fusion = combine_results(details[0], result)
                st.session_state["active_patient"] = details[0]
                st.markdown("#### Fused clinical view")
                st.markdown(fusion.get("fusion_status", ""))
                for line in fusion.get("fusion_details", [])[:6]:
                    st.markdown(f"- {sanitize_user_text(line)}")
                _render_fusion_block(details[0], result)
            except Exception as exc:
                st.warning(f"Fusion skipped: {exc}")
