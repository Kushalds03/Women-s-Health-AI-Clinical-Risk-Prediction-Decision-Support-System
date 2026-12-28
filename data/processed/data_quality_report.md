# Data Quality Report — Women's Health AI

**Rows:** 1000  
**Columns:** 100  

## 1. Missing values (%)

| Column | Missing % | Non-null count |
|--------|-----------|----------------|
| `patient_id` | 0.0% | 1000 |
| `pcos` | 45.9% | 541 |
| `tsh_miu_l` | 45.9% | 541 |
| `rbsmg_dl` | 45.9% | 541 |
| `prlng_ml` | 45.9% | 541 |
| `tsh` | 0.0% | 1000 |
| `glucose` | 45.9% | 541 |
| `prolactin` | 45.9% | 541 |
| `cholesterol` | 100.0% | 0 |
| `hdl` | 100.0% | 0 |
| `ldl` | 100.0% | 0 |
| `triglycerides` | 100.0% | 0 |
| `age` | 0.0% | 1000 |
| `bmi` | 0.0% | 1000 |
| `cycle_length` | 0.0% | 1000 |
| `cycle_variability` | 0.0% | 1000 |
| `stress_score` | 0.0% | 1000 |
| `sleep_hours` | 0.0% | 1000 |
| `fatigue` | 0.0% | 1000 |
| `cramps` | 0.0% | 1000 |
| `pms_severity` | 0.0% | 1000 |
| `pcos_symptom_score` | 0.0% | 1000 |
| `thyroid_symptom_score` | 0.0% | 1000 |
| `fibroid_symptom_score` | 0.0% | 1000 |
| `fshmiu_ml` | 45.9% | 541 |
| `lhmiu_ml` | 45.9% | 541 |
| `fsh_lh` | 45.9% | 541 |
| `weight_kg` | 45.9% | 541 |
| `y_pcos` | 45.9% | 541 |
| `y_thyroid` | 0.0% | 1000 |
| `y_diabetes` | 45.9% | 541 |
| `y_prolactin` | 45.9% | 541 |
| `y_cholesterol` | 100.0% | 0 |
| `y_fibroid` | 100.0% | 0 |
| `y_endometriosis` | 0.0% | 1000 |
| `y_pms` | 0.0% | 1000 |

## 2. Label balance

| Disease | y column | Positives | Negatives | Prevalence | Source |
|---------|----------|-----------|-----------|------------|--------|
| PCOS | `y_pcos` | 177 | 364 | 32.7% | real_diagnosis |
| Thyroid | `y_thyroid` | 369 | 631 | 36.9% | lab_threshold |
| Diabetes | `y_diabetes` | 9 | 532 | 1.7% | lab_threshold |
| Prolactin | `y_prolactin` | 208 | 333 | 38.4% | lab_threshold |
| Cholesterol | `y_cholesterol` | — | — | — | unavailable |
| Fibroid | `y_fibroid` | — | — | — | unavailable |
| Endometriosis | `y_endometriosis` | 0 | 1000 | 0.0% | proxy_rule |
| PMS | `y_pms` | 0 | 1000 | 0.0% | proxy_rule |

## 3. Feature statistics (ML-ready)

|                       |    mean |     std |    min |    50% |     max |
|:----------------------|--------:|--------:|-------:|-------:|--------:|
| age                   |  29.328 |   5.816 |  20    |  29    |   39    |
| bmi                   |  26.796 |   5.258 |  18    |  27    |   35    |
| cycle_length          |  33.121 |   5.559 |  24    |  33    |   42    |
| cycle_variability     |   4.932 |   2.579 |   1    |   5    |    9    |
| stress_score          |   3.643 |   1.831 |   0    |   3.7  |    8.4  |
| sleep_hours           |   5.946 |   1.719 |   3    |   5.9  |    9    |
| fatigue               |   0.351 |   0.478 |   0    |   0    |    1    |
| cramps                |   0.48  |   0.5   |   0    |   0    |    1    |
| pms_severity          |   2.999 |   1.447 |   1    |   3    |    5    |
| tsh                   |   4.026 |   3.567 |   0.04 |   3.1  |   65    |
| glucose               |  99.836 |  18.559 |  60    | 100    |  350    |
| prolactin             |  24.321 |  14.97  |   0.4  |  21.92 |  128.24 |
| cholesterol           | nan     | nan     | nan    | nan    |  nan    |
| pcos_symptom_score    |   4.752 |   3.191 |   0    |   4    |   10    |
| thyroid_symptom_score |   2.537 |   1.674 |   0    |   3    |    5    |
| fibroid_symptom_score |   2.393 |   1.75  |   0    |   2    |    5    |
| fshmiu_ml             |  14.602 | 217.022 |   0.21 |   4.85 | 5052    |
| lhmiu_ml              |   6.47  |  86.673 |   0.02 |   2.3  | 2018    |
| fsh_lh                |   6.905 |  60.692 |   0    |   2.17 | 1372.83 |
| weight_kg             |  59.637 |  11.028 |  31    |  59    |  108    |

## 4. Correlation matrix (subset)

| | age | bmi | cycle_length | cycle_variability | stress_score | sleep_hours | fatigue | cramps | pms_severity | tsh | glucose | prolactin |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **age** | 1.0 | -0.02 | 0.05 | 0.01 | 0.01 | 0.0 | -0.02 | 0.05 | 0.0 | -0.01 | 0.02 | 0.0 |
| **bmi** | -0.02 | 1.0 | 0.01 | -0.02 | 0.02 | 0.0 | -0.01 | 0.0 | 0.03 | -0.03 | 0.03 | 0.0 |
| **cycle_length** | 0.05 | 0.01 | 1.0 | 0.05 | -0.01 | 0.0 | -0.02 | 0.0 | 0.02 | -0.0 | 0.08 | 0.04 |
| **cycle_variability** | 0.01 | -0.02 | 0.05 | 1.0 | -0.01 | -0.02 | 0.05 | 0.01 | -0.02 | 0.01 | -0.01 | 0.06 |
| **stress_score** | 0.01 | 0.02 | -0.01 | -0.01 | 1.0 | -0.71 | 0.6 | 0.05 | 0.01 | -0.05 | 0.04 | -0.02 |
| **sleep_hours** | 0.0 | 0.0 | 0.0 | -0.02 | -0.71 | 1.0 | -0.81 | -0.02 | -0.02 | -0.01 | -0.04 | 0.01 |
| **fatigue** | -0.02 | -0.01 | -0.02 | 0.05 | 0.6 | -0.81 | 1.0 | 0.06 | 0.04 | 0.02 | -0.01 | 0.04 |
| **cramps** | 0.05 | 0.0 | 0.0 | 0.01 | 0.05 | -0.02 | 0.06 | 1.0 | -0.0 | 0.05 | 0.08 | 0.05 |
| **pms_severity** | 0.0 | 0.03 | 0.02 | -0.02 | 0.01 | -0.02 | 0.04 | -0.0 | 1.0 | -0.03 | 0.04 | -0.0 |
| **tsh** | -0.01 | -0.03 | -0.0 | 0.01 | -0.05 | -0.01 | 0.02 | 0.05 | -0.03 | 1.0 | -0.03 | 0.02 |
| **glucose** | 0.02 | 0.03 | 0.08 | -0.01 | 0.04 | -0.04 | -0.01 | 0.08 | 0.04 | -0.03 | 1.0 | -0.04 |
| **prolactin** | 0.0 | 0.0 | 0.04 | 0.06 | -0.02 | 0.01 | 0.04 | 0.05 | -0.0 | 0.02 | -0.04 | 1.0 |


## 5. Recommended ML-ready features

Use for supervised training (exclude label columns and same-disease lab leakage when source is `lab_threshold`):

```
age
bmi
cycle_length
cycle_variability
stress_score
sleep_hours
fatigue
cramps
pms_severity
tsh
glucose
prolactin
cholesterol
pcos_symptom_score
thyroid_symptom_score
fibroid_symptom_score
fshmiu_ml
lhmiu_ml
fsh_lh
weight_kg
```

## 6. Training readiness

| Disease | Trainable (≥20 pos & neg, real/lab labels) |
|---------|---------------------------------------------|
| PCOS | Yes |
| Thyroid | Yes |
| Diabetes | No |
| Fibroid | No |
| Endometriosis | No |
| PMS | No |
| Prolactin Disorder | Yes |
| Cholesterol | No |

## 7. Notes

- **PCOS** (`pcos` / `y_pcos`): real diagnosis from `pcos.csv`.
- **Diabetes / Prolactin / Thyroid**: lab-threshold labels require non-null `rbsmg_dl`, `prlng_ml`, `tsh` — only populated for PCOS cohort rows (~541 patients) unless extended.
- **Cholesterol / HDL / LDL**: not present in current raw PCOS extract; columns reserved as NaN until lipid panel added.
- Run `python training/validate_merge.py` after each merge.
