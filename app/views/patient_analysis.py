from __future__ import annotations

import pandas as pd
import streamlit as st

from app.clinical_presentation import (
    PRODUCT_TAGLINES,
    render_clinical_disclaimer,
    risk_label_colors,
)
from app.components.widgets import (
    contribution_bars,
    glass_card,
    plot_disease_risk_bar_chart,
    plot_shap_bar_chart,
    plot_shap_waterfall,
    trend_bar,
)
from app.ui import render_html
from data.processing import save_results
from models.health_engine import run_report_pipeline
from utils.display_names import display_disease_name, display_summary_df, sanitize_user_text
from utils.prediction_api import predict_tabular


def _render_comparison_card(disease: str, details: dict) -> None:
    display_name = display_disease_name(disease)
    cmp = details.get("comparison") or {}
    rule_pct = float(cmp.get("rule_percent", details.get("rule_risk_percent", 0)))
    ml_pct = float(cmp.get("supervised_percent", details.get("risk_percent", 0)))
    diff = float(cmp.get("difference", abs(rule_pct - ml_pct)))
    status = str(cmp.get("status", "Aligned"))
    review = bool(cmp.get("review_recommended", diff > 20))
    border = "#f59e0b" if review else "#16a34a"
    render_html(
        f"""
        <div style="border:1px solid {border};background:#fafafa;border-radius:10px;padding:0.75rem;margin:0.5rem 0;">
            <div style="font-weight:700;color:#3b2a5c;margin-bottom:0.35rem;">Guideline vs AI Estimate — {display_name}</div>
            <div style="font-size:0.9rem;color:#4b3b73;">
                <b>Guideline estimate:</b> {rule_pct:.1f}% &nbsp;|&nbsp;
                <b>AI risk score:</b> {ml_pct:.1f}% &nbsp;|&nbsp;
                <b>Difference:</b> {diff:.1f}% &nbsp;|&nbsp;
                <b>Status:</b> {status}
            </div>
            {"<div style='color:#b45309;font-weight:700;margin-top:0.35rem;'>⚠ Clinical Review Recommended</div>" if review else ""}
        </div>
        """
    )


def _render_disease_card(disease: str, details: dict) -> None:
    display_name = display_disease_name(disease)
    model_ok = bool(details.get("model_available"))
    if model_ok:
        pct = float(details.get("risk_percent", 0))
        lbl = str(details.get("risk_label", "LOW"))
        conf = str(details.get("confidence", "—"))
        subtitle = "Estimated risk probability"
    else:
        pct = float(details.get("rule_risk_percent", 0))
        lbl = str(details.get("rule_risk_label", "LOW"))
        conf = "Guideline-based estimate"
        subtitle = "Clinical rule-based risk score"

    border, bg, fg = risk_label_colors(lbl)
    pred = details.get("prediction")
    pred_txt = "Positive" if pred == 1 else "Negative" if pred == 0 else "—"

    tops = details.get("top_features") or []
    if tops:
        contrib_lines = "".join(
            f"<li><b>{sanitize_user_text(t.get('feature'))}</b> {t.get('direction', '')} {t.get('contribution_pct', 0)}%</li>"
            for t in tops[:5]
        )
        contrib_html = f"<ul style='margin:0.25rem 0 0 1rem;padding:0;'>{contrib_lines}</ul>"
    else:
        top3 = [sanitize_user_text(x) for x in (details.get("top_contributor_labels") or [])]
        contrib_html = f"<div style='font-size:0.86rem;color:#5c4f7a;'><b>Top signals:</b> {', '.join(top3) or '—'}</div>"

    render_html(
        f"""
        <div style="border:2px solid {border};background:{bg};border-radius:14px;padding:1rem 1.1rem;margin-bottom:0.75rem;">
            <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.5rem;">
                <span style="font-weight:800;color:#3b2a5c;font-size:1.05rem;">{display_name}</span>
                <span style="display:inline-block;padding:0.18rem 0.6rem;border-radius:999px;font-size:0.76rem;font-weight:700;background:#ffffff;color:{fg};border:1px solid {border};">{lbl}</span>
            </div>
            <div style="font-size:2.1rem;font-weight:900;color:{fg};line-height:1.1;margin:0.35rem 0;">
                {pct:.1f}<span style="font-size:1.1rem;font-weight:700;">%</span>
                <span style="font-size:0.78rem;font-weight:600;color:#5c4f7a;margin-left:0.35rem;">{subtitle}</span>
            </div>
            <div style="font-size:0.95rem;font-weight:700;color:{fg};">{conf} · {lbl}{f' · Assessment: {pred_txt}' if model_ok else ''}</div>
            {contrib_html}
        </div>
        """
    )

    if model_ok:
        _render_comparison_card(display_name, details)
        with st.expander(f"SHAP explainability — {display_name}", expanded=False):
            prob = float(details.get("probability") or 0)
            st.markdown(f"**{display_name} probability:** {pct:.1f}%")
            shap_block = details.get("shap") or {}
            if shap_block.get("top_features"):
                st.markdown("**Top contributors:**")
                for t in shap_block["top_features"]:
                    st.markdown(f"- {sanitize_user_text(t.get('display', t.get('feature')))}")
            c1, c2 = st.columns(2)
            with c1:
                plot_shap_bar_chart(shap_block, display_name)
            with c2:
                plot_shap_waterfall(shap_block, display_name, prob)


def render() -> None:
    st.title("Patient Analysis")
    st.caption(
        f"{PRODUCT_TAGLINES['hero']} — AI-assisted risk assessment and clinical explainability"
    )
    render_clinical_disclaimer(expanded=False)

    st.markdown("---")
    st.markdown("### Patient input")
    left, right = st.columns([1, 1.25], gap="large")

    with left:
        st.markdown("Upload a **CSV** of patient records to generate your risk assessment.")
        uploaded_file = st.file_uploader("Patient CSV", type=["csv"], key="patient_csv")
        if uploaded_file is None:
            st.info("Upload a patient CSV to run AI-assisted risk predictions across all 8 conditions.")
            return
        try:
            input_df = pd.read_csv(uploaded_file)
        except Exception as exc:
            st.error(f"Unable to parse CSV: {exc}")
            return
        st.dataframe(input_df.head(20), use_container_width=True)

    with right:
        st.markdown("### Risk prediction results")
        try:
            loading_box = st.empty()
            loading_box.markdown(
                "<div class='glass-card'><div class='skeleton-line'></div><div class='skeleton-line'></div></div>",
                unsafe_allow_html=True,
            )
            with st.spinner("Running AI risk assessment…"):
                summary_df, patient_details, _warnings = predict_tabular(input_df)
            loading_box.empty()
        except Exception as exc:
            st.error("Prediction could not be completed. Check that the CSV is valid.")
            with st.expander("Technical detail"):
                st.code(str(exc))
            return

        output_path = save_results(summary_df)
        st.success(f"Results saved to `{output_path}`.")
        st.dataframe(display_summary_df(summary_df), use_container_width=True)

        if not patient_details:
            return

        patient = patient_details[0] if len(patient_details) == 1 else patient_details[
            st.slider("Patient record", 1, len(patient_details), 1) - 1
        ]
        st.session_state["active_patient"] = patient

        c1, c2 = st.columns(2)
        c1.metric("Hormonal stability index", round(patient["hormonal_stability_index"], 2))
        c2.metric("Cycle irregularity", f"{round(patient['cycle_irregularity'], 2)}%")

        st.markdown("#### Condition risk assessments")
        dr = patient.get("disease_risks") or {}
        for disease, details in dr.items():
            if isinstance(details, dict):
                _render_disease_card(str(disease), details)

        st.markdown("#### Probability overview")
        plot_disease_risk_bar_chart(dr, title="Estimated risk % by condition")

        st.markdown("#### Key factors (SHAP-ranked)")
        kf = patient.get("key_factors_ranked") or []
        if kf:
            for item in kf:
                st.markdown(f"- **{sanitize_user_text(item.get('factor', ''))}** (influence `{item.get('influence', '—')}`)")
        else:
            st.caption("No SHAP-ranked factors.")

        st.markdown("#### Diabetes pathway (rule contributors)")
        contribution_bars("Weighted contributors (normalized)", patient.get("diabetes_contributors", {}))

        d1, d2 = st.columns(2)
        with d1:
            glass_card("Early warning signal", sanitize_user_text(patient["early_warning"]), value="Signal")
        with d2:
            glass_card("Clinical intelligence summary", sanitize_user_text(patient["ai_insight"]), value="Insight")

        report = run_report_pipeline(patient)
        with st.expander("Care pathway recommendations", expanded=True):
            for rec in report["recommendations"]:
                st.markdown(f"- {sanitize_user_text(rec)}")

        st.markdown("---")
        st.markdown("#### Root-cause drivers")
        trend_bar(patient["root_cause"])
