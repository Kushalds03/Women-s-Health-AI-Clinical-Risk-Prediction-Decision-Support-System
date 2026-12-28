"""Display-name mapping utilities for consistent PMOS terminology across the UI.

Preserves internal ML model keys, dataset column names, and trained artifact lookups
(which may remain keyed as 'PCOS' internally for compatibility) while ensuring every
user-facing label, chart, report, and explanation displays 'PMOS'.
"""

from __future__ import annotations

import re
from typing import Any, Dict

import pandas as pd

DISPLAY_DISEASE_MAP: Dict[str, str] = {
    "PCOS": "PMOS",
    "pcos": "pmos",
    "PCOS Risk": "PMOS Risk",
    "pcos_symptom_score": "pmos_symptom_score",
    "pcos_risk": "pmos_risk",
}

INTERNAL_DISEASE_MAP: Dict[str, str] = {
    "PMOS": "PCOS",
    "pmos": "pcos",
}

_RE_FULL_NAME = re.compile(r"polycystic\s+ovary\s+syndrome", re.IGNORECASE)
_RE_PCOS_WORD = re.compile(r"\bPCOS\b")
_RE_PCOS_LOWER = re.compile(r"\bpcos\b")


def display_disease_name(name: str) -> str:
    """Return user-facing condition/feature display label (PCOS -> PMOS)."""
    raw = str(name)
    if raw in DISPLAY_DISEASE_MAP:
        return DISPLAY_DISEASE_MAP[raw]
    return sanitize_user_text(raw)


def internal_disease_key(name: str) -> str:
    """Convert a UI condition name back to the internal ML dictionary key."""
    raw = str(name).strip()
    return INTERNAL_DISEASE_MAP.get(raw, raw)


def sanitize_user_text(text: Any) -> str:
    """Replace user-facing PCOS references with PMOS terminology."""
    raw = str(text or "")
    if not raw:
        return raw
    out = _RE_FULL_NAME.sub("Polycystic Metabolic Ovarian Syndrome", raw)
    out = _RE_PCOS_WORD.sub("PMOS", out)
    out = _RE_PCOS_LOWER.sub("pmos", out)
    out = out.replace("pcos_symptom_score", "pmos_symptom_score")
    out = out.replace("pcos_risk", "pmos_risk")
    return out


def display_disease_risks(disease_risks: Dict[str, Any] | None) -> Dict[str, Any]:
    """Return a display-keyed copy of disease_risks (e.g. 'PCOS' -> 'PMOS') for charts."""
    if not isinstance(disease_risks, dict):
        return {}
    return {display_disease_name(k): v for k, v in disease_risks.items()}


def display_summary_df(df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy of a summary DataFrame with user-facing PMOS column/cell labels."""
    if df is None or df.empty:
        return df
    out = df.copy()
    out = out.rename(columns=lambda c: display_disease_name(str(c)))
    for col in out.columns:
        if out[col].dtype == object:
            out[col] = out[col].map(lambda v: sanitize_user_text(v) if isinstance(v, str) else v)
    return out
