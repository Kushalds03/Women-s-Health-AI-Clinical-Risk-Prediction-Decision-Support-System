# Supervised UI Migration — File Changes

## New

| File | Purpose |
|------|---------|
| `models/supervised_predictor.py` | Load artifacts, predict, SHAP, rule comparison, availability |
| `docs/SUPERVISED_UI_MIGRATION.md` | This changelog |

## Modified

| File | Change |
|------|--------|
| `utils/prediction_api.py` | Uses `predict_dataframe` from supervised_predictor |
| `models/tabular_predictor.py` | `predict_all` / `predict_risk` delegate to supervised |
| `app/views/patient_analysis.py` | Supervised cards, badges, SHAP, availability panel |
| `app/components/widgets.py` | SHAP bar/waterfall charts; gray bars for unavailable models |
| `app/views/report.py` | CSV + markdown export with supervised fields |
| `utils/reporting.py` | `export_rows` with probability, label source, SHAP summary |
| `app/clinical_presentation.py` | Evaluation panel reads `metrics_supervised.json` |

## Unchanged (backward compatible via tabular_predictor delegate)

- `app/views/risk_analytics.py`, `diet_plan.py`, `ai_doctor_chat.py`, etc. still call `predict_all` → supervised path.

## Run

```powershell
python -m streamlit run app/main.py
```

Upload CSV on **Patient Analysis** — primary numbers are **supervised probability %**; rule engine appears in comparison cards only.

## Example UI text (no screenshots in repo)

**PCOS card:** `87%` · High · Positive · 🟢 REAL LABEL  
**Comparison:** Rule 92% | Supervised 87% | Diff 5% | Aligned  
**Thyroid:** 🟡 LAB LABEL · SHAP expander with bar + waterfall  
