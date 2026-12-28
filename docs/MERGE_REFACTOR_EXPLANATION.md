# Merge & Supervised Learning Refactor — Explanation of Changes

## 1. Analysis of old `merge_datasets.py`

### Columns dropped (intentional data loss)

| Source | Dropped columns (examples) | Impact |
|--------|---------------------------|--------|
| `pcos.csv` (44 cols) | Kept only `age`, `bmi`, `pcos` | Lost `tsh_miu_l`, `rbsmg_dl`, `prlng_ml`, FSH/LH, symptoms |
| `thyroid.csv` | `fatigue`, `metabolism` | Lost secondary thyroid signals |
| `pcos.csv` | All lab + hormone fields | Diabetes/prolactin models impossible |

### Incorrect joins

| Issue | Old behavior | Result |
|-------|--------------|--------|
| PCOS join on **`age`** | Many patients share age → row multiplication | **864 rows** from ~541 PCOS patients (inflated duplicates) |
| PCOS not joined on **`patient_id`** | `patient_file_no.` aligns with menstrual `id` 1–541 | ID link unused |

### Mismatched IDs

- Menstrual / thyroid / stress: `id` 1–1000  
- PCOS: `patient_file_no.` 1–541 (matches `id` for 541 patients)  
- Old merge ignored this overlap.

### Duplicate-column conflicts

- `fatigue` in stress and thyroid → one dropped silently in old narrow selects  
- Multiple `age`, `bmi`, `cycle_length` from PCOS vs cycle → unresolved duplicates  

### Data leakage risks (old ML pipeline)

- Training on `compute_risk_bundle()` outputs = **circular** (model learns rules)  
- Symptom scores used as both features and implicit label proxies  

---

## 2. New merge strategy (`data/pipelines/merge_clinical.py`)

1. **Patient spine:** union of all `patient_id` values (1000 rows).  
2. **Left joins** on `patient_id`: cycle → stress → thyroid → synthetic → PCOS.  
3. **Preserves** full PCOS clinical row (labs, hormones, symptoms).  
4. **Coalesced unified columns:** `tsh`, `glucose`, `prolactin`, `fatigue`, `age`, `bmi`.  
5. **Reserved lipid columns:** `cholesterol`, `hdl`, `ldl`, `triglycerides` (NaN until data exists).  
6. **Dedup** on `patient_id` (keep row with fewest lab NaNs).  
7. **Merge log:** `data/processed/merge_log.json` with row counts per step.  

### Results after refactor

| Metric | Old | New |
|--------|-----|-----|
| Rows | 864 (inflated) | **1000** (one per patient) |
| Columns | ~18 | **84** |
| PCOS labeled rows | duplicated | **541** |
| `rbsmg_dl` / `prlng_ml` | missing | **541 non-null** |
| PCOS positives | 296 (wrong merge) | **177** (true count) |

---

## 3. Label builder (`training/label_builder.py`)

| Column | Source type | Rule |
|--------|-------------|------|
| `y_pcos` | `real_diagnosis` | `pcos` / `pcos_y_n` |
| `y_thyroid` | `lab_threshold` | TSH > 4.5 or hyperthyroid pattern |
| `y_diabetes` | `lab_threshold` | `rbsmg_dl` or `glucose` ≥ 140 |
| `y_prolactin` | `lab_threshold` | `prlng_ml` > 25 |
| `y_cholesterol` | `unavailable` | no lipid data in raw files |
| `y_fibroid` | `unavailable` | needs imaging/diagnosis column |
| `y_endometriosis`, `y_pms` | `proxy_rule` | only if no real label (skipped in training by default) |

Each disease has `label_source_<disease>` ∈ `real_diagnosis | lab_threshold | proxy_rule | unavailable`.

---

## 4. Supervised training (`training/supervised_training.py`)

**Priority:** trains only `real_diagnosis` + `lab_threshold` (use `--allow-proxy` to include proxy labels).

**Skip rules:**

- &lt; 20 positives or &lt; 20 negatives  
- single class only  
- `unavailable` or proxy-only without flag  

**Leakage control:** drops direct lab columns from features when label is `lab_threshold` for that disease.

### Training results (example run)

| Disease | Status | Label source |
|---------|--------|--------------|
| PCOS | Trained | real_diagnosis |
| Thyroid | Trained | lab_threshold |
| Prolactin | Trained | lab_threshold |
| Diabetes | Skipped (9 positives) | lab_threshold |
| Fibroid, Cholesterol | Skipped | unavailable |
| Endometriosis, PMS | Skipped | proxy only |

---

## 5. New / updated files

```
data/pipelines/merge_clinical.py    # Core merge engine
data/pipelines/__init__.py
merge_datasets.py                   # Thin wrapper → merge_clinical.run()
training/label_builder.py           # y_* + label_source_*
training/supervised_training.py     # Classification + skip logic
training/validate_merge.py          # Validation script
training/generate_data_quality_report.py
data/processed/master_clinical.csv
data/processed/master_labeled.csv
data/processed/merge_log.json
data/processed/label_prevalence.json
data/processed/data_quality_report.md
docs/MERGE_REFACTOR_EXPLANATION.md
```

---

## 6. Commands (run from project root)

```powershell
python merge_datasets.py
python training/label_builder.py
python training/generate_data_quality_report.py
python training/validate_merge.py
cd training
python supervised_training.py
```

---

## 7. Next steps for full clinical coverage

1. Add lipid panel columns to raw data or merge external cholesterol dataset.  
2. Lower diabetes threshold dataset or oversample (only 9 RBS ≥ 140 cases).  
3. Map fibroid labels from `data/images/abnormal|normal` filenames to `patient_id`.  
4. Replace PMS/endometriosis proxy with real diagnosis columns when available.  
5. Wire Streamlit to read `master_labeled.csv` and show `label_source_*` in UI.
