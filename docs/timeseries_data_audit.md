# Time-Series Data Audit — Women's Health AI Project

**Audit date:** Generated from repository analysis  
**Purpose:** Determine feasibility of LSTM/GRU forecasting **before** any implementation  
**Verdict:** **Not ready** for patient-level sequence models on current data.

---

## Executive Summary

| Metric | Finding |
|--------|---------|
| **Readiness score** | **22 / 100** |
| **Dataset class** | **C — Cross-sectional dataset** |
| **Recommendation** | **Option B** — Build patient history collection and tracking first |
| **LSTM/GRU now?** | **No** — would require synthetic sequences or mislabeled cross-section as time series |

---

## 1. Dataset Audit

### 1.1 Files analyzed

| File | Rows | Unique `patient_id` / `id` | Dup IDs | Temporal columns | Notes |
|------|------|---------------------------|---------|------------------|-------|
| `data/processed/master_clinical.csv` | 1,000 | 1,000 | 0 | `cycle_start_day` only | **1 row per patient** |
| `data/processed/master_labeled.csv` | 1,000 | 1,000 | 0 | `cycle_start_day` | Same spine + `y_*` labels |
| `project_data/processed/master_dataset.csv` | 1,000 | 1,000 | 0 | `cycle_start_day` | Mirror of clinical master |
| `project_data/processed/final_clustered_dataset.csv` | 864 | **40** | **824** | None | **Legacy bad merge** (age join), not longitudinal |
| `project_data/processed/final_dataset_with_scores.csv` | 864 | 40 | 824 | None | Same legacy artifact |
| `project_data/raw/menstrual.csv` | 1,000 | 1,000 | 0 | `cycle_start_day`, `cycle_num` | `cycle_num` = 1 for all rows |
| `project_data/raw/pcos.csv` | 541 | 541 patients | 0 | None | Single clinic visit per patient |
| `project_data/raw/stress.csv` | 1,000 | 1,000 | 0 | None | One snapshot per id |
| `project_data/raw/thyroid.csv` | 1,000 | 1,000 | 0 | None | One snapshot per id |
| `project_data/raw/women_health_synthetic.xlsx` | 1,000 | 1,000 | 0 | None | Cross-sectional synthetic |
| `input_patient_data.csv` | 1 | — | — | None | No `patient_id`, no date |
| `input_patient_data2.csv` | 5 | — | — | None | Independent upload rows |
| `input_patient_data3.csv` | 5 | — | — | None | Independent upload rows |
| `outputs/output_results.csv` | 1+ | — | — | None | Prediction snapshot only |

### 1.2 Patient identity

- **`patient_id` exists** in current master tables (values 1–1000).
- **No patient history table** exists in the repo (`patient_history` / SQLite not implemented).
- Streamlit **does not persist** uploads to a longitudinal store; each CSV row is scored independently.

### 1.3 Observations per patient

| Source | Max records per patient | Median |
|--------|-------------------------|--------|
| `master_clinical.csv` | **1** | 1 |
| `master_labeled.csv` | **1** | 1 |
| `menstrual.csv` (raw) | **1** | 1 |
| `final_clustered_dataset.csv` | 45 (same id repeated) | — |

**Interpretation:** The only file with repeated `id` is the **old clustered dataset** produced by merging on **age** (many patients share one age → duplicate rows). That is **not** repeated visits for the same person.

### 1.4 Timestamps and monthly tracking

| Expected field | Present? | Actual meaning |
|----------------|----------|----------------|
| `record_date` | **No** | — |
| `visit_date` | **No** | — |
| `timestamp` | **No** | — |
| `cycle_start_day` | Yes | Day index within cycle (e.g. 4, 2, 3), **not calendar date** |
| `cycle_num` | Yes | Always **1** in raw menstrual data → single cycle record per row |

**Monthly tracking availability:** **None** in stored data.

### 1.5 Streamlit / UI “trends”

`app/views/risk_analytics.py` builds a **6-month risk trend** using:

```text
base_risk + drift(stress, sleep) → simulated M1–M6
```

This is a **deterministic UI simulation**, not historical patient measurements. It must **not** be used as training labels for LSTM/GRU.

---

## 2. Time-Series Readiness Assessment

### Minimum requirements for meaningful LSTM/GRU

| Requirement | Threshold | Project status | Pass? |
|-------------|-----------|----------------|-------|
| Same patient, multiple time points | ≥ 2 visits | 1 row per patient | **Fail** |
| Sequence length | ≥ 6 timesteps (common minimum) | 1 | **Fail** |
| Consistent timestamps | Calendar or ordered visits | No dates | **Fail** |
| Sample size (patients with sequences) | Often ≥ 100–300+ | 0 patients with sequences | **Fail** |
| Stable feature schema over time | Same columns each visit | Schema exists but single shot | Partial |

### Readiness score: **22 / 100**

**Scoring breakdown (approximate):**

| Component | Max | Score | Reason |
|-----------|-----|-------|--------|
| Longitudinal depth | 40 | 0 | No multi-visit patients |
| Temporal encoding | 20 | 4 | `cycle_start_day` is cycle-phase, not time |
| Sample size for sequences | 20 | 8 | 1000 patients but width=1 time |
| Label continuity | 10 | 5 | Disease labels are cross-sectional |
| Infrastructure | 10 | 5 | No history DB or append API |

**Reason in one sentence:**  
Patients have **only one observation each**; there is **no dated follow-up**, so sequence models have nothing to learn transitions from.

**Could anything be trained?**

- **Population-level** forecasting across unrelated snapshots (treating 1000 rows as i.i.d.) is **not** valid LSTM use (violates sequence semantics).
- **Aggregated** monthly cohort statistics could be plotted, but that is descriptive analytics, not patient-level GRU.

---

## 3. Current Limitation — Classification

### **Class C: Cross-sectional dataset**

**Why not A (true longitudinal)?**

- No multiple dated records per `patient_id`.
- No visit timeline or EHR-style follow-up.

**Why not B (partial longitudinal)?**

- `final_clustered_dataset.csv` appears to have repeated ids (40 unique, 864 rows) but rows are **duplicate merges on age**, not temporal repeats.
- `cycle_num == 1` everywhere in menstrual raw data.

**Why C fits:**

- Each row is a **single-point clinical snapshot**: labs, symptoms, and risk scores at one implicit time.
- Supervised models (PCOS/Thyroid/Prolactin) and rule engine are **cross-sectional predictors**, which matches the data.

---

## 4. What Can Be Forecasted (per feature)

| Feature | Forecastable now? | Additional data required | Recommended sequence length |
|---------|-------------------|------------------------|----------------------------|
| **cycle_length** | **No** (patient-level) | Dated cycle logs per patient; ≥6 consecutive cycles | 6–12 cycles |
| **stress_score** | **No** | Weekly/monthly self-reports with `record_date` | 6–12 months |
| **sleep_hours** | **No** | Same as stress | 6–12 months |
| **bmi** | **No** | Infrequent but dated weights (monthly+) | 6–24 months |
| **pcos_probability** | **No** | Historical labels or probs per visit (not one-shot model output) | 6+ visits with confirmed PCOS status |
| **thyroid_probability** | **No** | Serial TSH/T3/T4 with dates | 4–6 lab dates minimum |

**Note:** `pcos_probability` / `thyroid_probability` in the app are **model outputs**, not stored longitudinal outcomes. Forecasting them requires saving **each visit’s** inputs + outputs to a history table.

---

## 5. Historical Data Requirements

Industry-typical minimums for **patient-level** women's health forecasting (planning targets):

| Use case | Min patients with sequences | Min months / cycles per patient | Min total records | Notes |
|----------|----------------------------|---------------------------------|-------------------|-------|
| **Next cycle length** | 300+ | 6–12 cycles | 1,800–3,600 | Needs cycle start dates |
| **Ovulation window** | 200+ | 6–12 cycles + LH/temp optional | 1,200+ | Daily or cycle-day features |
| **Fertility window** | 200+ | 6–12 months | 1,200+ | Cycle + biomarkers |
| **Symptom progression** | 150+ | 6 months (monthly) | 900+ | stress, sleep, PMS scores dated |
| **Risk progression** (PCOS/thyroid) | 200+ | 4–6 clinic visits | 800+ | Labs + diagnosis per visit |

**Your current totals:**

- 1,000 patients × **1 visit** = 1,000 records (cross-section).
- **Gap to next-cycle LSTM:** ~800–2,600 **additional** dated cycle records minimum (depending on patients continuing tracking).

---

## 6. Patient History Database Design

No longitudinal store exists today. Recommended schema if you collect data going forward:

```sql
-- Core patient registry
CREATE TABLE patients (
    patient_id       TEXT PRIMARY KEY,
    created_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    date_of_birth    DATE,
    sex              TEXT DEFAULT 'F'
);

-- One row per clinic visit or self-reported check-in
CREATE TABLE patient_visits (
    visit_id         TEXT PRIMARY KEY,
    patient_id       TEXT NOT NULL REFERENCES patients(patient_id),
    record_date      DATE NOT NULL,
    visit_type       TEXT,  -- 'clinic', 'self_report', 'lab'
    age              INTEGER,
    bmi              REAL,
    cycle_length     REAL,
    cycle_variability REAL,
    period_duration  REAL,
    cycle_day        INTEGER,  -- day in cycle if known
    stress_score     REAL,
    sleep_hours      REAL,
    fatigue          REAL,
    cramps           REAL,
    pms_severity     REAL,
    tsh              REAL,
    glucose          REAL,
    prolactin        REAL,
    cholesterol      REAL,
    symptoms_json    TEXT,
    UNIQUE (patient_id, record_date)
);

-- Model outputs (append-only per visit)
CREATE TABLE disease_probabilities (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    visit_id         TEXT NOT NULL REFERENCES patient_visits(visit_id),
    disease          TEXT NOT NULL,
    supervised_prob  REAL,
    rule_percent     REAL,
    label_source     TEXT,
    predicted_class  INTEGER,
    created_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Imaging (optional)
CREATE TABLE imaging_studies (
    study_id         TEXT PRIMARY KEY,
    visit_id         TEXT REFERENCES patient_visits(visit_id),
    study_date       DATE,
    modality         TEXT DEFAULT 'ultrasound',
    fibroid_prob     REAL,
    pcos_pattern_prob REAL,
    cyst_prob        REAL,
    report_json      TEXT
);

CREATE INDEX idx_visits_patient_date ON patient_visits(patient_id, record_date);
```

**Streamlit integration:** On each CSV upload, `INSERT` rows with `patient_id` + `record_date` (user-provided or default today) instead of overwrite-only scoring.

---

## 7. Synthetic Time-Series Data — Risks

| Use case | Valid? | Risk |
|----------|--------|------|
| **Research / publication** | **Generally no** as substitute for real longitudinal data | Reviewers expect provenance; synthetic sequences simulate patterns you already assume |
| **Demonstrations / UI mock** | **Yes**, with clear disclaimer | Acceptable for “future feature preview” |
| **Training LSTM then claiming clinical forecasting** | **No** | Overfits generator rules; false sense of accuracy |
| **Augmenting small real cohort** | **Maybe** (research only) | Must report hybrid data %; still needs real seed sequences |

**If you generate synthetic monthly rows from cross-section:**

- Methods like repeating noise around each patient’s single row → **invalid** (not temporal structure).
- Simulating from `data/synthetic.py` Gaussian draws per month → **demo only**, label **“synthetic longitudinal — not clinically validated”**.

---

## 8. Implementation Recommendation

### **Option B — First build patient history collection and tracking**

**Reasoning:**

1. Audit proves **zero patients** with sequence length ≥ 2 in production tables.
2. LSTM/GRU on current CSVs would either:
   - fail to train meaningfully, or
   - learn artifacts (age-merge duplicates in legacy files), or
   - require fully synthetic timelines (misleading).
3. Your stack already succeeds at **cross-sectional** supervised CDS (PCOS, Thyroid, Prolactin) and imaging — align time-series work with **new data capture**, not relabeling snapshots.
4. Risk analytics “6-month trend” should be renamed **simulated projection** until real visits exist.

**Do not choose Option A yet** unless you acquire an external longitudinal dataset (e.g. menstrual tracking app dump with user consent) and ingest via `patient_visits`.

**Option C (traditional ML only)** is what you **already have**; no new forecasting module needed until Option B is satisfied.

### Suggested roadmap

| Phase | Action | Enables |
|-------|--------|---------|
| 1 | Add `patient_visits` table + dated CSV column `record_date` | Longitudinal storage |
| 2 | Require `patient_id` on uploads; append visits | ≥2 rows per patient |
| 3 | Collect 6+ months for 100+ pilot patients | Pilot LSTM/GRU |
| 4 | Retrain readiness audit → target score ≥ 70 | Production forecasting |
| 5 | Then implement `training/train_cycle_lstm.py` | Real sequences |

---

## Appendix A — Commands to reproduce audit

```powershell
python -c "
import pandas as pd
mc = pd.read_csv('data/processed/master_clinical.csv')
print('patients', mc['patient_id'].nunique(), 'rows', len(mc))
print('dups', mc['patient_id'].duplicated().sum())
men = pd.read_csv('project_data/raw/menstrual.csv', encoding='latin1')
print('menstrual ids>1', (men.groupby('id').size()>1).sum())
"
```

---

## Appendix B — Misleading files to avoid for time-series

| File | Why misleading |
|------|----------------|
| `final_clustered_dataset.csv` | Repeated `id` from age-merge, not time |
| Risk analytics M1–M6 chart | Simulated from stress/sleep drift |
| `data/synthetic.py` row generator | Creates new patients, not visits |

---

*End of audit — recommend sharing this document with supervisors before funding LSTM/GRU development.*
