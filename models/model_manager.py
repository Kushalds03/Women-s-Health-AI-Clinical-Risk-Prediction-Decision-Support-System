from __future__ import annotations

from pathlib import Path
from typing import Dict, Tuple

import joblib
import pandas as pd

from training.tabular_training import DISEASES as EXPECTED_TABULAR_DISEASES
from training.tabular_training import FEATURES as EXPECTED_TABULAR_FEATURES
from training.tabular_training import train_or_refresh_tabular_model
from training.tabular_training import train_or_refresh_xgb_model


ARTIFACT = Path("models/artifacts/tabular_risk_model.joblib")
XGB_ARTIFACT = Path("models/artifacts/xgb_risk_model.joblib")


def _is_payload_compatible(payload: Dict[str, object]) -> bool:
    return payload.get("features") == EXPECTED_TABULAR_FEATURES and payload.get("diseases") == EXPECTED_TABULAR_DISEASES


def get_or_train_tabular_model(reference_df: pd.DataFrame, model_type: str = "rf") -> Tuple[Dict[str, object], Dict[str, str]]:
    metadata: Dict[str, str] = {}
    requested = (model_type or "rf").lower()
    if requested not in {"rf", "xgb"}:
        requested = "rf"
    artifact = XGB_ARTIFACT if requested == "xgb" else ARTIFACT

    if artifact.exists():
        payload = joblib.load(artifact)
        if _is_payload_compatible(payload):
            payload.setdefault("model_type", requested)
            return payload, {"model_status": "loaded_existing", "model_type": requested}
        metadata["model_status"] = "retrained_stale_artifact"

    if requested == "xgb":
        path, meta = train_or_refresh_xgb_model(reference_df, artifact)
        if meta.get("xgb_status") == "xgboost_not_installed":
            metadata.update(meta)
            requested = "rf"
            artifact = ARTIFACT
            path, meta = train_or_refresh_tabular_model(reference_df, artifact)
    else:
        path, meta = train_or_refresh_tabular_model(reference_df, artifact)

    payload = joblib.load(path)
    payload.setdefault("model_type", requested)
    metadata.update(meta)
    if metadata.get("model_status") != "retrained_stale_artifact":
        metadata["model_status"] = "trained_from_reference_plus_synthetic"
    metadata["model_type"] = requested
    return payload, metadata
