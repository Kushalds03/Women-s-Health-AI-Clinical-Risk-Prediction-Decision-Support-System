from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st


@dataclass(frozen=True)
class PhaseImpact:
    phase: str
    affected: List[str]
    note: str


_PHASE_RANGES: List[Tuple[str, int, int]] = [
    ("Menses", 1, 5),
    ("Follicular", 6, 13),
    ("Ovulation", 14, 15),
    ("Luteal", 16, 28),
]


_DISEASE_PHASE_MAP: Dict[str, List[PhaseImpact]] = {
    "PMOS": [
        PhaseImpact(
            phase="Follicular",
            affected=["Follicle development", "LH/FSH balance", "Ovulation timing"],
            note="Often disrupts follicle maturation and can delay/skip ovulation via androgen/insulin pathways.",
        ),
        PhaseImpact(
            phase="Ovulation",
            affected=["LH surge", "Ovulation"],
            note="Anovulation or weak/shifted LH surge can occur in irregular cycles.",
        ),
    ],
    "Thyroid": [
        PhaseImpact(
            phase="All phases",
            affected=["Cycle regularity", "Luteal stability"],
            note="Thyroid imbalance can affect gonadotropin signaling and overall cycle regularity.",
        )
    ],
    "Fibroid": [
        PhaseImpact(
            phase="Menses",
            affected=["Uterine bleeding", "Cramping"],
            note="Can increase bleeding volume and pain during menstruation due to uterine structural effects.",
        )
    ],
    "Endometriosis": [
        PhaseImpact(
            phase="Menses",
            affected=["Pain", "Inflammation"],
            note="Pain often peaks around menstruation and can persist across phases.",
        ),
        PhaseImpact(
            phase="Luteal",
            affected=["Pelvic pain", "Inflammation"],
            note="Symptoms may flare premenstrually as inflammatory signaling rises.",
        ),
    ],
    "PMS": [
        PhaseImpact(
            phase="Luteal",
            affected=["Mood", "Bloating", "Breast tenderness"],
            note="Typically driven by luteal-phase sensitivity to progesterone/allopregnanolone and stress/sleep factors.",
        )
    ],
    "Prolactin Disorder": [
        PhaseImpact(
            phase="Follicular",
            affected=["FSH/LH signaling", "Ovulation timing"],
            note="Elevated prolactin can suppress gonadotropin release and impair ovulation.",
        )
    ],
    "Cholesterol": [
        PhaseImpact(
            phase="All phases",
            affected=["Steroid hormone synthesis substrate", "Metabolic–hormone strain"],
            note="Lipid burden is linked with insulin resistance and can amplify hormone dysregulation patterns.",
        )
    ],
}


def _gaussian(x: np.ndarray, mu: float, sigma: float) -> np.ndarray:
    return np.exp(-0.5 * ((x - mu) / sigma) ** 2)


def _simulate_hormones(
    days: np.ndarray,
    estrogen_amp: float,
    progesterone_amp: float,
    lh_amp: float,
    fsh_amp: float,
    ovulation_shift_days: float,
    luteal_drop_pct: float,
) -> pd.DataFrame:
    # Baseline cartoon physiology curves (0-100)
    ov_mu = 14.0 + ovulation_shift_days
    estrogen = 25 + 55 * _gaussian(days, ov_mu - 1.0, 2.4) + 35 * _gaussian(days, 22.0 + ovulation_shift_days * 0.2, 4.2)
    progesterone = 10 + 70 * _gaussian(days, 21.0 + ovulation_shift_days * 0.25, 4.6)
    lh = 18 + 65 * _gaussian(days, ov_mu, 1.1)
    fsh = 22 + 22 * _gaussian(days, ov_mu - 1.8, 2.2) + 14 * _gaussian(days, 3.0, 2.2)

    # Apply user effect multipliers
    estrogen *= estrogen_amp
    progesterone *= progesterone_amp
    lh *= lh_amp
    fsh *= fsh_amp

    # Luteal progesterone drop simulation (pre-menses drop)
    drop_start = 25
    drop = np.ones_like(days, dtype=float)
    drop_mask = days >= drop_start
    drop[drop_mask] = 1.0 - (luteal_drop_pct / 100.0) * ((days[drop_mask] - drop_start) / max(1.0, (days.max() - drop_start)))
    progesterone *= np.clip(drop, 0.0, 1.0)

    df = pd.DataFrame(
        {
            "day": days,
            "Estrogen": np.clip(estrogen, 0, 100),
            "Progesterone": np.clip(progesterone, 0, 100),
            "LH": np.clip(lh, 0, 100),
            "FSH": np.clip(fsh, 0, 100),
        }
    )
    return df


def _phase_shapes(y0: float, y1: float) -> List[dict]:
    colors = {
        "Menses": "rgba(255, 107, 107, 0.08)",
        "Follicular": "rgba(91, 124, 255, 0.08)",
        "Ovulation": "rgba(100, 227, 181, 0.10)",
        "Luteal": "rgba(247, 184, 75, 0.08)",
    }
    shapes: List[dict] = []
    for phase, start, end in _PHASE_RANGES:
        shapes.append(
            {
                "type": "rect",
                "xref": "x",
                "yref": "y",
                "x0": start,
                "x1": end,
                "y0": y0,
                "y1": y1,
                "fillcolor": colors.get(phase, "rgba(255,255,255,0.05)"),
                "line": {"width": 0},
                "layer": "below",
            }
        )
    return shapes


def render() -> None:
    st.title("🩺 Cycle simulation & phase impact")
    st.caption("Visual cycle reference + sliders to simulate hormone effects, and a phase map showing which conditions tend to impact which parts of the cycle.")

    left, right = st.columns([1.1, 1.2], gap="large")

    with left:
        st.markdown("### Reference cycle diagram")
        asset_path = Path("assets/cycle_reference.png")
        if asset_path.exists():
            st.image(str(asset_path), use_container_width=True, caption="Reference diagram (static image).")
        else:
            st.info("Reference image not found at `assets/cycle_reference.png`.")

        st.markdown("### Condition → cycle phase mapping")
        conditions = list(_DISEASE_PHASE_MAP.keys())
        selected = st.multiselect("Highlight conditions", options=conditions, default=["PMS", "PMOS"])
        rows = []
        for cond in selected:
            for imp in _DISEASE_PHASE_MAP.get(cond, []):
                rows.append(
                    {
                        "Condition": cond,
                        "Phase": imp.phase,
                        "Affected part": ", ".join(imp.affected),
                        "What it can do": imp.note,
                    }
                )
        if rows:
            st.dataframe(pd.DataFrame(rows), use_container_width=True)
        else:
            st.info("Select one or more conditions to view phase impacts.")

    with right:
        st.markdown("### Hormone simulation controls")
        c1, c2 = st.columns(2)
        with c1:
            estrogen_amp = st.slider("Estrogen effect", 0.5, 1.8, 1.0, 0.05)
            lh_amp = st.slider("LH surge effect", 0.5, 2.2, 1.0, 0.05)
            ov_shift = st.slider("Ovulation shift (days)", -4.0, 6.0, 0.0, 0.5)
        with c2:
            progesterone_amp = st.slider("Progesterone effect", 0.4, 2.2, 1.0, 0.05)
            fsh_amp = st.slider("FSH effect", 0.5, 1.8, 1.0, 0.05)
            luteal_drop = st.slider("Late luteal progesterone drop (%)", 0, 75, 25, 1)

        days = np.arange(1, 29)
        sim = _simulate_hormones(
            days,
            estrogen_amp=estrogen_amp,
            progesterone_amp=progesterone_amp,
            lh_amp=lh_amp,
            fsh_amp=fsh_amp,
            ovulation_shift_days=ov_shift,
            luteal_drop_pct=luteal_drop,
        )

        st.markdown("### Simulated hormone curves (overlay by phase)")
        fig = go.Figure()
        for col, color in [
            ("FSH", "#5b7cff"),
            ("LH", "#64e3b5"),
            ("Estrogen", "#f7b84b"),
            ("Progesterone", "#ff6b6b"),
        ]:
            fig.add_trace(go.Scatter(x=sim["day"], y=sim[col], mode="lines", name=col, line=dict(width=3, color=color)))

        fig.update_layout(
            height=420,
            margin=dict(l=10, r=10, t=10, b=10),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(255,255,255,0.02)",
            font=dict(color="#e8ebff"),
            xaxis=dict(title="Cycle day", range=[1, 28], dtick=1, gridcolor="rgba(255,255,255,0.06)"),
            yaxis=dict(title="Relative level (0–100)", range=[0, 105], gridcolor="rgba(255,255,255,0.06)"),
            shapes=_phase_shapes(0, 105),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        )
        st.plotly_chart(fig, use_container_width=True)

        st.markdown("### What this simulation means")
        st.markdown(
            "- This chart is a **simulation/visualization** (not lab-grade).\n"
            "- Use it to understand **how a change in progesterone/estrogen/LH/FSH** could shift symptoms by phase.\n"
            "- The phase mapping is a **clinical-style guide** to where conditions commonly show up in the cycle."
        )

