# Women's Health AI — ML Redesign Architecture
## From Rule-Generated Targets → Real Diagnosis-Label Prediction

**Version:** 1.0  
**Audience:** Final-year project, research, internships, production CDS roadmap  
**Current repo issue:** `training/tabular_training.py` trains RF/XGB on `compute_risk_bundle()` percentages (rule engine), so models **imitate formulas**, not clinical outcomes.

---

## Table of Contents

1. [Critical Data Reality Check](#1-critical-data-reality-check)
2. [Target Architecture](#2-target-architecture)
3. [Diagnosis Labels (0/1) — Sources & Rules](#3-diagnosis-labels-01--sources--rules)
4. [Recommended Models Per Disease](#4-recommended-models-per-disease)
5. [Evaluation Metrics](#5-evaluation-metrics)
6. [SHAP Integration](#6-shap-integration)
7. [Rule Engine — Retained Role](#7-rule-engine--retained-role)
8. [Folder Structure](#8-folder-structure)
9. [Database Schema](#9-database-schema)
10. [Training Pipeline](#10-training-pipeline)
11. [Inference Pipeline](#11-inference-pipeline)
12. [Streamlit Integration](#12-streamlit-integration)
13. [Implementation Steps & Code](#13-implementation-steps--code)
14. [Why This Improves Your Project](#14-why-this-improves-your-project)
15. [Copy-Paste Prompt (for AI assistants)](#15-copy-paste-prompt-for-ai-assistants)

---

## 1. Critical Data Reality Check

Before redesigning ML, audit **what is actually labeled** in your repo today:

| Disease | Real diagnosis in raw data? | Current state |
|---------|----------------------------|---------------|
| **PCOS** | **Yes** — `pcos_y_n` → `pcos` (0/1) in `pcos.csv` | Only trustworthy ground-truth label |
| Thyroid | No binary diagnosis | `tsh` numeric only; thyroid.csv has fatigue, not diagnosis |
| Diabetes | No diagnosis | `rbsmg_dl` exists in **pcos.csv** but was **dropped** in `merge_datasets.py` |
| Fibroid | No diagnosis | Symptom scores only (synthetic) |
| Endometriosis | No diagnosis | Cramps / synthetic proxies only |
| PMS | No diagnosis | `pms_severity` is severity, not diagnosis |
| Prolactin Disorder | No diagnosis | `prlng_ml` in pcos.csv but not merged |
| Cholesterol | No diagnosis | No LDL/HDL panel in merged master |

**Implication:** You cannot honestly claim “8 diseases trained on real diagnoses” until you:

1. **Fix merges** (patient-level join, keep lab columns from `pcos.csv`).
2. **Add external datasets** (e.g. thyroid disease Kaggle, diabetes UCI, fibroid imaging + reports).
3. **Or** use **clinician-defined proxy labels** (TSH thresholds, glucose thresholds) and document them as **screening proxies**, not hospital diagnoses.

**Research-grade path:** PCOS = gold label; others = proxy or external data, clearly disclosed.

---

## 2. Target Architecture

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ LAYER 1: DATA INGESTION                                                       │
│  raw CSV/Excel │ external Kaggle │ ultrasound images │ food YOLO dataset      │
└───────────────────────────────┬──────────────────────────────────────────────┘
                                ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ LAYER 2: PREPROCESSING (data/pipelines/preprocess.py)                         │
│  schema validation │ missing values │ outliers │ unit normalization           │
│  patient-level merge (NOT age-only join)                                      │
└───────────────────────────────┬──────────────────────────────────────────────┘
                                ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ LAYER 3: LABEL BUILDER (training/label_builder.py)                            │
│  y_pcos from pcos_y_n │ y_thyroid from TSH+T3/T4 rules OR external label       │
│  y_diabetes from rbs/hba1c thresholds │ ... │ audit log per label source       │
└───────────────────────────────┬──────────────────────────────────────────────┘
                                ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ LAYER 4: FEATURE ENGINEERING (training/features.py)                           │
│  clinical ratios (FSH/LH, waist:hip) │ cycle irregularity │ lab transforms    │
│  exclude label leakage columns from X                                         │
└───────────────────────────────┬──────────────────────────────────────────────┘
                                ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ LAYER 5: MODELING (training/supervised_training.py)                           │
│  per-disease OR multi-label classifier │ SMOTE on train only │ CV tuning      │
│  artifacts: model.joblib, scaler.joblib, metrics.json, feature_list.json      │
└───────────────────────────────┬──────────────────────────────────────────────┘
                                ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ LAYER 6: DUAL INFERENCE                                                       │
│  PRIMARY: ML probability P(y=1) per disease                                   │
│  SECONDARY: rule_engine risk % (guideline / sanity check / narrative)         │
│  FUSION: flag disagreement → “needs clinical review”                          │
└───────────────────────────────┬──────────────────────────────────────────────┘
                                ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ LAYER 7: EXPLAINABILITY + UI                                                  │
│  SHAP per disease │ Streamlit cards │ PDF report │ image CNN branch unchanged │
└──────────────────────────────────────────────────────────────────────────────┘
```

### Mermaid — inference flow

```mermaid
flowchart LR
    CSV[Patient CSV] --> PRE[Preprocess + impute]
    PRE --> X[Feature matrix X]
    X --> ML[Per-disease classifiers]
    X --> RULE[Rule engine]
    ML --> P[Probability + label]
    RULE --> R[Risk % + tier]
    P --> FUSE[Fusion layer]
    R --> FUSE
    FUSE --> UI[Streamlit]
    ML --> SHAP[SHAP plots]
```

---

## 3. Diagnosis Labels (0/1) — Sources & Rules

### Tier A — True labels (use for training & publication)

| Target column | Source | Definition |
|---------------|--------|------------|
| `y_pcos` | `pcos.csv` → `pcos_y_n` | 1 = PCOS positive, 0 = negative |

### Tier B — Lab-proxy labels (document as screening, not diagnosis)

Use only after clinician review of thresholds:

| Target | Suggested proxy (example — tune with medical advisor) |
|--------|------------------------------------------------------|
| `y_thyroid` | `tsh > 4.5` OR (`tsh < 0.4` and symptoms) — hypothyroid/hyperthyroid screen |
| `y_diabetes` | `rbsmg_dl >= 140` or `glucose >= 126` fasting equivalent |
| `y_prolactin` | `prlng_ml > 25` ng/mL (hyperprolactinemia screen) |
| `y_cholesterol` | Total cholesterol ≥ 200 mg/dL when available |

### Tier C — Requires new data

| Target | Action |
|--------|--------|
| `y_fibroid` | Imaging labels (`abnormal/` folders) + radiology report NLP, or dedicated fibroid dataset |
| `y_endometriosis` | Laparoscopy-confirmed dataset or validated symptom index |
| `y_pms` | DSM/clinical PMS/PMDD criteria questionnaire labels |

### Label builder output schema

```
patient_id, y_pcos, y_thyroid, y_diabetes, y_fibroid, y_endometriosis, y_pms, y_prolactin, y_cholesterol,
label_source_pcos, label_source_thyroid, ... (audit columns)
```

**Never train on:** `pcos_risk_score`, `rule_risk_percent`, or any column derived from `compute_risk_bundle()`.

---

## 4. Recommended Models Per Disease

Train **one binary classifier per disease** (handles imbalance and different optimal models). Use `MultiOutputClassifier` only if all eight labels are reliable on the same rows.

| Disease | Recommended primary | Alternative | Rationale |
|---------|-------------------|-------------|-----------|
| PCOS | **XGBoost** or **CatBoost** | LightGBM | Mixed numeric + moderate N; handles nonlinearity |
| Thyroid | **Logistic Regression** (regularized) | XGBoost | Often near-linear TSH relationship |
| Diabetes | **LightGBM** | Random Forest | Glucose/BMI interactions |
| Fibroid | **EfficientNet** (images) + XGB tabular | CatBoost tabular | Multimodal; tabular alone is weak without labels |
| Endometriosis | **Random Forest** | XGBoost | Small N expected; RF stable |
| PMS | **Logistic Regression** | CatBoost | Interpretable if questionnaire features |
| Prolactin | **XGBoost** | LightGBM | Lab-driven |
| Cholesterol | **LightGBM** | Elastic Net | Lipid + metabolic features |

**Neural networks (tabular):** Use only if N > 5,000 per disease after merge; otherwise overfit.

**Hyperparameter tuning:** `Optuna` or `GridSearchCV` with stratified 5-fold on **train only**; hold out 15% validation + 15% test.

---

## 5. Evaluation Metrics

For each disease (binary classification):

| Metric | Purpose |
|--------|---------|
| **Accuracy** | Overall correctness (misleading if imbalanced) |
| **Precision** | False alarm rate for positive class |
| **Recall** | Missed cases (critical in screening) |
| **F1** | Balance precision/recall |
| **ROC-AUC** | Ranking quality across thresholds |
| **PR-AUC** | Preferred when positives are rare |
| **Confusion matrix** | TN, FP, FN, TP at default threshold 0.5 |
| **Brier score** | Calibration quality |

**Reporting template (per disease):**

```json
{
  "disease": "PCOS",
  "model": "xgboost",
  "test_roc_auc": 0.87,
  "test_f1": 0.72,
  "confusion_matrix": [[120, 15], [22, 45]],
  "threshold": 0.42
}
```

**Do not** evaluate ML against rule-based LOW/MODERATE/HIGH buckets as ground truth.

---

## 6. SHAP Integration

Replace regression SHAP on risk % with **classification SHAP**:

```python
import shap

# Tree model per disease
explainer = shap.TreeExplainer(model)
shap_values = explainer.shap_values(X_row)

# For binary XGBoost: shap_values[1] = positive class
# UI: top 5 features by |SHAP| for "why positive?"
```

**Streamlit (`tabular_predictor.py` changes):**

- `risk_percent` → `probability_positive * 100`
- `risk_label` → `HIGH` if p ≥ 0.7, `MODERATE` if p ≥ 0.4, else `LOW` (tune per disease on validation)
- Keep `rule_risk_percent` from `compute_risk_bundle()` as secondary line

**Kernel SHAP** for logistic regression thyroid model.

---

## 7. Rule Engine — Retained Role

Keep `utils/risk_engine.py` as **three non-training roles:**

| Role | Description |
|------|-------------|
| **Clinical guideline support** | Transparent weighted scores clinicians can audit |
| **Secondary validation** | If ML says HIGH PCOS but rule says LOW → UI warning “discordant signals” |
| **Explainability layer** | Narrative text: “elevated BMI and cycle variability contribute to…” |

**Fusion policy example:**

```
if ml_pcos_prob > 0.7 and rule_pcos_tier == "LOW":
    show "ML-screen positive; guideline score low — correlate with labs/imaging"
```

---

## 8. Folder Structure

```
Data-Science-main/
├── data/
│   ├── pipelines/
│   │   ├── preprocess.py          # NEW: unified cleaning
│   │   └── merge_patient_level.py # NEW: fix id-based merge
│   ├── external/                  # NEW: downloaded public datasets
│   └── processed/
│       ├── master_labeled.csv     # NEW: features + y_* columns
│       └── feature_manifest.json
├── training/
│   ├── label_builder.py           # NEW: Tier A/B labels + audit
│   ├── features.py                # NEW: FE + leakage checks
│   ├── supervised_training.py     # NEW: classification pipeline
│   ├── tuning.py                  # NEW: Optuna/GridSearch
│   ├── evaluate_supervised.py     # NEW: ROC, CM, reports
│   ├── tabular_training.py        # DEPRECATE or legacy flag
│   └── image_training.py          # KEEP
├── models/
│   ├── artifacts/
│   │   ├── pcos_xgb.joblib
│   │   ├── thyroid_lr.joblib
│   │   ├── ...                    # per-disease
│   │   ├── scaler.joblib
│   │   └── metrics_supervised.json
│   ├── supervised_predictor.py      # NEW
│   └── model_manager.py           # UPDATE: load classifiers
├── db/
│   ├── schema.sql                 # NEW
│   └── repository.py              # NEW (optional SQLite)
├── docs/
│   └── ML_REDESIGN_ARCHITECTURE.md
└── app/                           # UPDATE views to show prob + discordance
```

---

## 9. Database Schema

SQLite/PostgreSQL for production CDS audit trail:

```sql
-- patients
CREATE TABLE patients (
    patient_id TEXT PRIMARY KEY,
    age INTEGER,
    sex TEXT DEFAULT 'F',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- encounters (one row per upload / visit)
CREATE TABLE encounters (
    encounter_id TEXT PRIMARY KEY,
    patient_id TEXT REFERENCES patients(patient_id),
    source_file TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- raw features snapshot
CREATE TABLE clinical_features (
    encounter_id TEXT PRIMARY KEY REFERENCES encounters(encounter_id),
    bmi REAL, cycle_length REAL, cycle_variability REAL,
    tsh REAL, glucose REAL, cholesterol REAL,
    stress_score REAL, sleep_hours REAL,
    -- JSON for extended labs
    labs_json TEXT
);

-- ground truth / proxy labels (training only)
CREATE TABLE diagnosis_labels (
    encounter_id TEXT PRIMARY KEY,
    y_pcos INTEGER, y_thyroid INTEGER, y_diabetes INTEGER,
    y_fibroid INTEGER, y_endometriosis INTEGER,
    y_pms INTEGER, y_prolactin INTEGER, y_cholesterol INTEGER,
    label_provenance TEXT  -- e.g. 'pcos_csv', 'tsh_proxy_v1'
);

-- model predictions
CREATE TABLE predictions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    encounter_id TEXT,
    disease TEXT,
    model_name TEXT,
    probability REAL,
    predicted_label INTEGER,
    threshold REAL,
    shap_json TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- rule engine snapshot (secondary)
CREATE TABLE rule_scores (
    encounter_id TEXT,
    disease TEXT,
    risk_percent REAL,
    risk_tier TEXT,
    PRIMARY KEY (encounter_id, disease)
);
```

---

## 10. Training Pipeline

```
1. python data/pipelines/merge_patient_level.py
      → master_labeled.csv

2. python training/label_builder.py
      → adds y_* + label_source_* columns

3. python training/features.py
      → X, y, train/val/test indices (stratified per disease)

4. For each disease with sufficient positives (e.g. ≥ 30):
      a. SMOTE on train fold only (imblearn)
      b. Fit scaler on train
      c. Train candidate models (LR, RF, XGB, LGBM, CatBoost)
      d. Select best by validation ROC-AUC
      e. Refit on train+val, evaluate on held-out test
      f. Save artifact + metrics + SHAP background sample

5. python training/evaluate_supervised.py
      → outputs/reports/supervised_metrics.html
```

**Split:** 70% train / 15% val / 15% test, `stratify=y`, `random_state=42`.

**Leakage prevention:** Drop `y_*`, `label_source_*`, symptom scores used **only** to construct same disease label, and duplicate BMI from alternate sources.

---

## 11. Inference Pipeline

```python
def predict_patient(row: dict) -> dict:
    x = feature_pipeline.transform(row)
    out = {}
    for disease, bundle in models.items():
        p = bundle["model"].predict_proba(x)[0, 1]
        out[disease] = {
            "probability": round(p, 4),
            "risk_percent": round(p * 100, 1),
            "risk_label": tier(p),
            "ml_predicted_positive": int(p >= bundle["threshold"]),
        }
    rule = compute_risk_bundle(row)  # secondary
    for disease in out:
        out[disease]["rule_risk_percent"] = rule[disease].risk_percent
        out[disease]["discordant"] = check_discordance(out[disease], rule[disease])
    out["shap"] = explain_all(x)
    return out
```

---

## 12. Streamlit Integration

| UI element | Old | New |
|------------|-----|-----|
| Disease card headline | ML risk % from regressor | **Probability of diagnosis** (e.g. 73% PCOS positive) |
| Subtext | Rule % only | Rule tier + “discordant” badge |
| Model eval panel | R² vs rule % | ROC-AUC, F1, confusion matrix on **real y** |
| Patient Analysis | `get_or_train_tabular_model` | `get_or_train_supervised_models` |
| Image Analysis | Unchanged | CNN fibroid + fusion with `y_fibroid` ML prob |

**Session state:** `active_patient["disease_risks"]["PCOS"]["probability"]` + `label_provenance`.

---

## 13. Implementation Steps & Code

### Step 1 — Fix merge (patient-level, keep labs)

Replace age-merge with `patient_file_no.` or row index alignment when IDs match; retain from `pcos.csv`:

- `rbsmg_dl` → `glucose`
- `tsh_miu_l` → `tsh`
- `prlng_ml` → `prolactin`
- `pcos_y_n` → `y_pcos`

### Step 2 — Label builder (starter in `training/label_builder.py`)

```python
def build_labels(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["y_pcos"] = pd.to_numeric(out["pcos"], errors="coerce").fillna(0).astype(int)
    out["label_source_pcos"] = "pcos_csv"

    tsh = pd.to_numeric(out.get("tsh"), errors="coerce")
    out["y_thyroid"] = (tsh > 4.5).astype(int)  # PROXY — document in UI
    out["label_source_thyroid"] = "tsh_threshold_proxy_v1"

    glu = pd.to_numeric(out.get("glucose", out.get("rbsmg_dl")), errors="coerce")
    out["y_diabetes"] = (glu >= 140).astype(int)
    out["label_source_diabetes"] = "rbs_threshold_proxy_v1"

    # y_fibroid, y_endometriosis, y_pms: NaN until real labels exist
    return out
```

### Step 3 — Supervised training skeleton

```python
from imblearn.pipeline import Pipeline as ImbPipeline
from imblearn.over_sampling import SMOTE
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier
from sklearn.metrics import roc_auc_score, f1_score, confusion_matrix, classification_report

def train_disease(X, y, disease: str):
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=42
    )
    pipe = ImbPipeline([
        ("scaler", StandardScaler()),
        ("smote", SMOTE(random_state=42)),
        ("clf", XGBClassifier(
            n_estimators=300, max_depth=5, learning_rate=0.05,
            eval_metric="logloss", random_state=42
        )),
    ])
    pipe.fit(X_train, y_train)
    proba = pipe.predict_proba(X_test)[:, 1]
    pred = (proba >= 0.5).astype(int)
    return {
        "roc_auc": roc_auc_score(y_test, proba),
        "f1": f1_score(y_test, pred),
        "confusion_matrix": confusion_matrix(y_test, pred).tolist(),
        "report": classification_report(y_test, pred),
        "pipeline": pipe,
    }
```

### Step 4 — Deprecate rule-as-target training

In `training/tabular_training.py`:

- Add `LEGACY_RULE_TARGETS = False` flag.
- When `False`, call `supervised_training.train_all()` instead of `_build_targets(compute_risk_bundle)`.

### Step 5 — Update `model_manager.py`

```python
def get_supervised_model(disease: str):
    path = Path(f"models/artifacts/{disease.lower()}_classifier.joblib")
    if path.exists():
        return joblib.load(path)
    raise FileNotFoundError(f"Train with: python training/supervised_training.py --disease {disease}")
```

### Step 6 — Migration checklist

- [ ] Re-merge datasets with labs + `y_pcos`
- [ ] Run `label_builder.py`; export label prevalence report
- [ ] Train PCOS first (only true labels); publish metrics
- [ ] Add proxy labels only with disclaimer in UI
- [ ] Collect fibroid labels from `data/images/abnormal|normal` filenames
- [ ] Remove synthetic target generation for ML (synthetic OK for **feature augmentation**, not for **y**)
- [ ] Update `PROJECT_DOCUMENTATION.md` methodology section
- [ ] Retrain Streamlit evaluation panel

---

## 14. Why This Improves Your Project

| Dimension | Before (rule targets) | After (real/proxy labels) |
|-----------|----------------------|-------------------------|
| **Research quality** | Circularity: model learns formulas | Predictive validity against labels |
| **Model validity** | High R² on rules means nothing clinically | ROC-AUC on held-out diagnoses |
| **Clinical usefulness** | Duplicate of calculator | Screening + discordance alerts |
| **Resume / portfolio** | “Built RF on custom scores” | “Binary classification CDS, SMOTE, SHAP, multimodal” |
| **Interviews** | Hard to defend leakage | Clear train/test, label provenance, limitations |

**Elevator pitch:**  
*“We replaced circular rule-regression with stratified binary classifiers trained on PCOS ground truth and lab-screening proxies, kept the rule engine as a clinical safety layer, and report ROC-AUC and SHAP per condition.”*

---

## 15. Copy-Paste Prompt (for AI assistants)

Use this in ChatGPT / Gemini / Cursor to implement file-by-file:

---

> I have a Women's Health AI project (Python, Streamlit, sklearn, XGBoost, TensorFlow, SHAP, YOLO, EfficientNet). Random Forest/XGB currently regress on rule-engine risk percentages from `utils/risk_engine.compute_risk_bundle`. Only `pcos` (0/1) is a true label in my merged data; other diseases need proxy labels or external datasets.
>
> Redesign for **binary diagnosis prediction** (8 diseases), with:
> - Patient-level merge keeping labs from pcos.csv
> - `training/label_builder.py`, `training/supervised_training.py` with SMOTE, train/val/test, per-disease model selection (XGB/LGBM/CatBoost/LR)
> - Metrics: accuracy, precision, recall, F1, ROC-AUC, confusion matrix
> - SHAP for classifiers; rule engine as secondary validation only
> - New folder structure, SQLite schema, Streamlit probability UI
>
> Implement incrementally: PCOS classifier first, then thyroid/diabetes proxies with UI disclaimers. Provide code that integrates with existing `app/views/patient_analysis.py` and `models/model_manager.py`.

---

*End of ML Redesign Architecture document*
