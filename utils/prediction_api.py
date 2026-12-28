from __future__ import annotations



from typing import Dict, List, Tuple



import pandas as pd



from models.health_engine import fuse_tabular_and_image

from models.multimodal_image_predictor import analyze_image

from models.supervised_predictor import predict_dataframe

from utils.action_plan_engine import generate_action_plan





def predict_tabular(upload_df: pd.DataFrame) -> Tuple[pd.DataFrame, List[Dict[str, object]], List[str]]:

    """Primary tabular path: supervised classifiers + rule-engine comparison layer."""

    summary_df, patient_details, warnings = predict_dataframe(upload_df)



    for patient in patient_details:

        try:

            predictions = patient.get("disease_risks") or {}

            patient["action_plan"] = generate_action_plan(patient, predictions)

        except Exception:

            patient["action_plan"] = None



    return summary_df, patient_details, warnings





def predict_image(image_bytes: bytes) -> Dict[str, object]:

    return analyze_image(image_bytes)





def combine_results(patient: Dict[str, object], image_result: Dict[str, object]) -> Dict[str, object]:

    return fuse_tabular_and_image(patient, image_result)

