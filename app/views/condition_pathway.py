from __future__ import annotations

import pandas as pd
import streamlit as st

from utils.display_names import display_summary_df, internal_disease_key
from utils.pathway_tree import build_pathway_tree_html
from utils.prediction_api import predict_tabular

DISEASE_OPTIONS = [
    "PMOS",
    "Diabetes",
    "Thyroid",
    "Fibroid",
    "Endometriosis",
    "PMS",
    "Prolactin Disorder",
    "Cholesterol",
]


def render() -> None:
    st.title("🌳 Condition pathway tree")
    st.caption(
        "Upload the same patient CSV as in Patient Analysis to see how drivers branch into modeled conditions. "
        "Optional: mark conditions that are already diagnosed in the chart."
    )

    use_session = st.checkbox("Use last patient from Patient Analysis (same browser session)", value=False)
    patient: dict | None = None

    if use_session:
        if st.session_state.get("active_patient"):
            patient = st.session_state["active_patient"]
            st.success("Loaded patient snapshot from Patient Analysis.")
        else:
            st.warning("No patient in session yet. Run **Patient Analysis** on a CSV first, or upload below.")
    if patient is None:
        uploaded = st.file_uploader("Upload patient CSV", type=["csv"], key="pathway_csv")
        if uploaded is None:
            st.info("Upload a CSV, or run Patient Analysis and enable the session checkbox above.")
            return
        try:
            input_df = pd.read_csv(uploaded)
        except Exception as exc:
            st.error(f"Unable to parse CSV: {exc}")
            return
        st.dataframe(input_df.head(20), use_container_width=True)
        try:
            with st.spinner("Building pathway tree…"):
                summary_df, patient_details, warnings = predict_tabular(input_df)
        except Exception as exc:
            st.error("Prediction could not be completed.")
            with st.expander("Technical detail"):
                st.code(str(exc))
            return
        if summary_df is not None and not summary_df.empty:
            st.dataframe(display_summary_df(summary_df), use_container_width=True)
        if not patient_details:
            st.error("No patient rows could be processed.")
            return
        if len(patient_details) == 1:
            patient = patient_details[0]
        else:
            pick = st.slider("Patient row", 1, len(patient_details), 1)
            patient = patient_details[pick - 1]

    if patient is None:
        return
    clinical = patient.get("clinical_inputs") or {}
    disease_risks = patient.get("disease_risks") or {}

    confirmed = st.multiselect(
        "Clinically confirmed conditions (optional — shown separately from modeled risk)",
        options=DISEASE_OPTIONS,
        key="pathway_confirmed_conditions",
    )

    confirmed_internal = {internal_disease_key(c) for c in confirmed}
    tree_html = build_pathway_tree_html(clinical, disease_risks, confirmed_conditions=confirmed_internal)
    st.markdown(tree_html, unsafe_allow_html=True)
