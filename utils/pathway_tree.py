from __future__ import annotations

import html
import math
from typing import Any, Dict, Set

from utils.display_names import display_disease_name


def _safe_float(value: Any, default: float) -> float:
    if value is None:
        return float(default)
    try:
        num = float(value)
    except (TypeError, ValueError):
        return float(default)
    return float(default) if math.isnan(num) or math.isinf(num) else num


def _esc(s: str) -> str:
    return html.escape(s, quote=True)


def _chol_band(mg_dl: float) -> str:
    if mg_dl < 200:
        return "desirable range"
    if mg_dl < 240:
        return "borderline high"
    return "high"


def _bmi_note(bmi: float) -> str:
    if bmi < 18.5:
        return "underweight range"
    if bmi < 25:
        return "normal weight range"
    if bmi < 30:
        return "overweight range"
    return "obesity range"


def _risk_class(label: str) -> str:
    lab = (label or "").upper()
    if lab == "HIGH":
        return "path-node--high"
    if lab == "MODERATE":
        return "path-node--mod"
    return "path-node--low"


def build_pathway_tree_html(
    clinical: Dict[str, float],
    disease_risks: Dict[str, Dict[str, object]],
    confirmed_conditions: Set[str] | None = None,
) -> str:
    """
    HTML tree: adiposity → lipids → metabolic–hormone strain, plus other axes and condition leaves.
    `confirmed_conditions` marks clinician-entered diagnoses (distinct from modeled risk).
    """
    confirmed = confirmed_conditions or set()
    bmi = _safe_float(clinical.get("bmi"), 22.0)
    chol = _safe_float(clinical.get("cholesterol"), 180.0)
    glucose = _safe_float(clinical.get("glucose"), bmi * 3.8)
    stress = _safe_float(clinical.get("stress_score"), 5.0)
    sleep = _safe_float(clinical.get("sleep_hours"), 7.0)
    tsh = _safe_float(clinical.get("tsh"), 2.5)

    metabolic_blurb = (
        "Excess adipose tissue can worsen insulin resistance and dyslipidemia; together these often disturb "
        "ovarian androgen–estrogen balance and amplify PMOS- and diabetes-related hormonal strain."
    )

    def leaf_line(name: str) -> str:
        d = disease_risks.get(name, {})
        pct = d.get("risk_percent", "?")
        lab = str(d.get("risk_label", "LOW"))
        cls = _risk_class(lab)
        display_name = display_disease_name(name)
        modeled = _esc(f"Modeled risk: {pct}% ({lab})")
        if name in confirmed or display_name in confirmed:
            tag = '<span class="path-tag path-tag--confirmed">Clinically confirmed</span>'
        else:
            tag = '<span class="path-tag path-tag--modeled">Model estimate only</span>'
        return f'<li class="path-node {cls}"><span class="path-leaf-title">{_esc(display_name)}</span> {tag}<div class="path-leaf-detail">{modeled}</div></li>'

    leaves_metabolic = "".join(
        leaf_line(n) for n in ("PCOS", "Diabetes", "Cholesterol") if n in disease_risks
    )
    leaves_cycle = "".join(
        leaf_line(n) for n in ("Fibroid", "Endometriosis", "PMS") if n in disease_risks
    )
    leaves_endocrine = "".join(
        leaf_line(n) for n in ("Thyroid", "Prolactin Disorder") if n in disease_risks
    )

    return f"""
<div class="path-tree">
  <ul class="path-root">
    <li class="path-node path-node--root">
      <span class="path-branch-title">Patient drivers</span>
      <ul>
        <li class="path-node path-node--metric">BMI {_esc(f"{bmi:.1f}")} — {_esc(_bmi_note(bmi))}</li>
        <li class="path-node path-node--metric">Total cholesterol {_esc(f"{chol:.0f}")} mg/dL — {_esc(_chol_band(chol))}</li>
        <li class="path-node path-node--metric">Glucose proxy {_esc(f"{glucose:.0f}")} mg/dL (or entered value)</li>
        <li class="path-node path-node--metric">Stress {_esc(f"{stress:.1f}")}/10, sleep {_esc(f"{sleep:.1f}")} h, TSH {_esc(f"{tsh:.2f}")} mIU/L</li>
      </ul>
    </li>
    <li class="path-node path-node--root">
      <span class="path-branch-title">Adiposity → lipids → hormone pathways</span>
      <p class="path-note">{_esc(metabolic_blurb)}</p>
      <ul>
        <li class="path-node">Fat accumulation (BMI) → insulin resistance signal → affects androgen/estrogen balance</li>
        <li class="path-node">Cholesterol / lipid burden → cardiovascular–metabolic load; often tracks with insulin resistance</li>
        <li class="path-node">Combined metabolic strain → higher modeled pressure on reproductive and glycemic hormones
          <ul class="path-leaves">{leaves_metabolic}</ul>
        </li>
      </ul>
    </li>
    <li class="path-node path-node--root">
      <span class="path-branch-title">Cycle, pelvis &amp; stress axis</span>
      <ul>
        <li class="path-node">Cycle variability, cramps, PMS severity, sleep debt, and stress converge here
          <ul class="path-leaves">{leaves_cycle}</ul>
        </li>
      </ul>
    </li>
    <li class="path-node path-node--root">
      <span class="path-branch-title">Thyroid &amp; prolactin axis</span>
      <ul>
        <li class="path-node">TSH and related symptoms modulate prolactin–thyroid cross-talk in the model
          <ul class="path-leaves">{leaves_endocrine}</ul>
        </li>
      </ul>
    </li>
  </ul>
  <p class="path-footnote">Leaves show statistical risk from your upload, not a diagnosis. Use “Clinically confirmed” only for documented conditions.</p>
</div>
"""
