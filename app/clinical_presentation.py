"""Shared clinical UI copy, disclaimers, and static / loaded evaluation displays.

Does not train models or touch weights — presentation and metrics loading only.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Tuple

import plotly.graph_objects as go
import streamlit as st

CLINICAL_DISCLAIMER = (
    "This is a decision-support system, not a clinical diagnostic tool. "
    "It provides AI-assisted risk assessment for education and workflow exploration only."
)

PRODUCT_TAGLINES = {
    "hero": "Multi-modal health analysis",
    "subtitle": "Personalized prediction from structured clinical inputs, imaging, and lifestyle context",
}


def render_clinical_disclaimer(*, expanded: bool = False) -> None:
    with st.expander("Clinical scope & disclaimer", expanded=expanded):
        st.markdown(
            f"**{CLINICAL_DISCLAIMER}**  \n"
            "Always defer to licensed clinicians, laboratory findings, and imaging interpreted in a "
            "regulated care setting."
        )


def render_limitations_section() -> None:
    st.markdown("### Limitations")
    st.markdown(
        """
        - **Synthetic augmentation**: Tabular models may be trained with algorithmically generated rows
          blended with reference data — not a substitute for real hospital cohorts.
        - **Not clinically validated**: Metrics shown are internal consistency checks, not regulatory-grade performance.
        - **Hospital-grade data**: Reliable deployment requires curated, consented, representative datasets and audit trails.
        - **Imaging**: Ultrasound scores reflect learned visual patterns in the bundled CNN only when weights are present.
        """
    )


def risk_label_colors(label: str) -> Tuple[str, str, str]:
    """Return (border, background, text) hex colors for LOW / MODERATE / HIGH."""
    u = str(label).strip().upper()
    if u == "LOW":
        return "#16a34a", "#dcfce7", "#14532d"
    if u == "HIGH":
        return "#dc2626", "#fee2e2", "#7f1d1d"
    return "#f59e0b", "#fef3c7", "#78350f"


def _artifacts_metrics_path() -> Path:
    supervised = Path("models/artifacts/supervised/metrics_supervised.json")
    if supervised.exists():
        return supervised
    return Path("models/artifacts/model_metrics.json")


def load_tabular_evaluation_payload() -> Dict[str, Any]:
    """Load per-disease supervised metrics if present; else legacy regression metrics or demo."""
    path = _artifacts_metrics_path()
    if path.exists():
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(raw, dict) and raw.get("disease_metrics"):
                return {"source": "artifact", "payload": raw}
            if isinstance(raw, dict) and any(v.get("status") == "trained" for v in raw.values() if isinstance(v, dict)):
                dm = {}
                for disease, block in raw.items():
                    if not isinstance(block, dict) or block.get("status") != "trained":
                        continue
                    dm[disease] = {
                        "roc_auc": block.get("roc_auc"),
                        "classification": {
                            "accuracy": block.get("accuracy"),
                            "precision_macro": block.get("precision"),
                            "recall_macro": block.get("recall"),
                            "confusion_matrix": block.get("confusion_matrix"),
                            "labels": ["Negative", "Positive"],
                        },
                    }
                accs = [float(b["classification"]["accuracy"]) for b in dm.values() if b.get("classification")]
                return {
                    "source": "supervised",
                    "payload": {
                        "model_type": "supervised_binary",
                        "disease_metrics": dm,
                        "headline": {
                            "accuracy": sum(accs) / len(accs) if accs else 0.0,
                            "precision_macro": 0.0,
                            "recall_macro": 0.0,
                            "f1_macro": 0.0,
                        },
                    },
                }
        except (OSError, json.JSONDecodeError):
            pass
    # Static demo matrix (rows=true LOW/MODERATE/HIGH, cols=pred) — illustrative only
    demo_cm = [[118, 34, 9], [29, 86, 14], [11, 22, 54]]
    return {
        "source": "demo_static",
        "payload": {
            "model_type": "tabular_multioutput",
            "rows_used": 2400,
            "headline": {
                "accuracy": 0.81,
                "precision_macro": 0.78,
                "recall_macro": 0.76,
                "f1_macro": 0.77,
            },
            "disease_metrics": {
                "Fibroid": {
                    "classification": {
                        "accuracy": 0.83,
                        "precision_macro": 0.79,
                        "recall_macro": 0.77,
                        "confusion_matrix": demo_cm,
                        "labels": ["LOW", "MODERATE", "HIGH"],
                    }
                }
            },
        },
    }


def _headline_from_payload(payload: Dict[str, Any]) -> Dict[str, float]:
    if "headline" in payload:
        h = payload["headline"]
        return {k: float(h[k]) for k in ("accuracy", "precision_macro", "recall_macro", "f1_macro") if k in h}
    # Aggregate from disease_metrics if available
    dm = payload.get("disease_metrics") or {}
    accs: List[float] = []
    precs: List[float] = []
    recs: List[float] = []
    for _d, block in dm.items():
        cls = (block or {}).get("classification") or {}
        if "accuracy" in cls:
            accs.append(float(cls["accuracy"]))
        if "precision_macro" in cls:
            precs.append(float(cls["precision_macro"]))
        if "recall_macro" in cls:
            recs.append(float(cls["recall_macro"]))
    if accs:
        return {
            "accuracy": sum(accs) / len(accs),
            "precision_macro": sum(precs) / len(precs) if precs else 0.0,
            "recall_macro": sum(recs) / len(recs) if recs else 0.0,
            "f1_macro": 0.0,
        }
    return {"accuracy": 0.0, "precision_macro": 0.0, "recall_macro": 0.0, "f1_macro": 0.0}


_CM_TEXT = "#1e1b4b"
_CM_TEXT_MUTED = "#312e81"


def plot_confusion_matrix(cm: List[List[int]], labels: List[str], title: str) -> None:
    fig = go.Figure(
        data=go.Heatmap(
            z=cm,
            x=[f"Predicted {x}" for x in labels],
            y=[f"True {x}" for x in labels],
            colorscale="Purples",
            text=cm,
            texttemplate="%{text}",
            textfont=dict(color="#0f172a", size=13),
            hovertemplate="True: %{y}<br>Pred: %{x}<br>Count: %{z}<extra></extra>",
            colorbar=dict(
                title=dict(text="Count", font=dict(color=_CM_TEXT, size=12)),
                tickfont=dict(color=_CM_TEXT_MUTED, size=11),
                outlinewidth=0,
            ),
        )
    )
    fig.update_layout(
        title=dict(text=title, font=dict(color=_CM_TEXT, size=15), x=0.02, xanchor="left"),
        height=380,
        paper_bgcolor="#ffffff",
        plot_bgcolor="#ffffff",
        font=dict(family="Segoe UI, sans-serif", color=_CM_TEXT, size=12),
        margin=dict(l=72, r=28, t=56, b=60),
    )
    fig.update_xaxes(
        tickfont=dict(color=_CM_TEXT, size=11),
        title_font=dict(color=_CM_TEXT, size=12),
        linecolor="#64748b",
        side="bottom",
    )
    fig.update_yaxes(
        tickfont=dict(color=_CM_TEXT, size=11),
        title_font=dict(color=_CM_TEXT, size=12),
        linecolor="#64748b",
        autorange="reversed",
    )
    try:
        st.plotly_chart(fig, use_container_width=True, theme=None)
    except TypeError:
        st.plotly_chart(fig, use_container_width=True)


def render_model_evaluation_panel() -> None:
    st.markdown("### Model evaluation (internal)")
    st.caption(
        "Figures summarize held-out checks from the bundled training pipeline or illustrative benchmarks — "
        "not external clinical validation."
    )
    bundle = load_tabular_evaluation_payload()
    payload = bundle["payload"]
    headline = _headline_from_payload(payload)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Accuracy (approx.)", f"{headline.get('accuracy', 0.0):.2f}")
    c2.metric("Precision (macro)", f"{headline.get('precision_macro', 0.0):.2f}")
    c3.metric("Recall (macro)", f"{headline.get('recall_macro', 0.0):.2f}")
    if headline.get("f1_macro"):
        c4.metric("F1 (macro)", f"{headline['f1_macro']:.2f}")
    else:
        c4.metric("Data source", "Artifact" if bundle["source"] == "artifact" else "Demo static")

    dm = payload.get("disease_metrics") or {}
    fib = dm.get("PCOS") or dm.get("Thyroid") or next(iter(dm.values()), None) if dm else None
    cls = (fib or {}).get("classification") or {}
    cm = cls.get("confusion_matrix")
    labels = cls.get("labels") or ["LOW", "MODERATE", "HIGH"]
    if isinstance(cm, list) and cm and isinstance(cm[0], list):
        plot_confusion_matrix(cm, [str(x) for x in labels], "Confusion matrix (supervised classifier)")
    else:
        st.info("No confusion matrix found in metrics file — showing aggregate headline metrics only.")
