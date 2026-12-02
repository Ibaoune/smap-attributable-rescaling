# Bloc 5 — Modèle LightGBM sans variable d'état modèle (`ML_noState`, 56 variables)

- Statut : **post hoc ; 2020 n'est plus scellé** (diagnostic non décisionnel ; les verdicts des Décisions 15 et 16 ne changent pas).
- Pré-enregistrement : `docs/decisions.md` (commit `a3fe4a8`).
- Variables conservées : 56 (`47` removable, `7` retained, `2` saisonnalité `doy_sin`/`doy_cos`).
- Variables retirées : `ssm_lag1`, `ssm_rel_wilt_ref_lag1` et les 8 variables de `context_process`.

## 1. Validation croisée spatiale 5 plis (`reports/phase5_ml_nostate_cv.csv`)

| Pli | N_train | N_val | RMSE (m³/m³) | r | Biais (ŷ - d) |
|---:|---:|---:|---:|---:|---:|
| 0 | 1,132,300 | 292,700 | 0.02653 | 0.88580 | -0.00278 |
| 1 | 1,142,000 | 283,000 | 0.02760 | 0.88639 | -0.00098 |
| 2 | 1,150,800 | 274,200 | 0.02753 | 0.85726 | +0.00186 |
| 3 | 1,135,400 | 289,600 | 0.02630 | 0.87421 | -0.00189 |
| 4 | 1,139,500 | 285,500 | 0.02775 | 0.85747 | +0.00230 |
| Moyenne ± écart-type | — | — | 0.02714 ± 0.00067 | 0.87223 ± 0.01441 | -0.00030 ± 0.00227 |

## 2. Ordre des 3 groupes restants (`reports/phase5_ml_nostate_group_ranks.csv`)

| Portée | Groupe | I1 (Σ E|φ_j|) | Rang I1 | I2 (E|Σ φ_j|) | Rang I2 |
|---|---|---:|---:|---:|---:|
| CV_fold_0 | removable | 0.06791 | 1 | 0.02815 | 1 |
| CV_fold_0 | retained | 0.01962 | 3 | 0.01335 | 3 |
| CV_fold_0 | seasonality_doy | 0.02229 | 2 | 0.01614 | 2 |
| CV_fold_1 | removable | 0.06796 | 1 | 0.02868 | 1 |
| CV_fold_1 | retained | 0.01962 | 3 | 0.01292 | 3 |
| CV_fold_1 | seasonality_doy | 0.02188 | 2 | 0.01606 | 2 |
| CV_fold_2 | removable | 0.06891 | 1 | 0.02519 | 1 |
| CV_fold_2 | retained | 0.02009 | 3 | 0.01288 | 3 |
| CV_fold_2 | seasonality_doy | 0.02199 | 2 | 0.01612 | 2 |
| CV_fold_3 | removable | 0.06540 | 1 | 0.02453 | 1 |
| CV_fold_3 | retained | 0.02136 | 2 | 0.01433 | 3 |
| CV_fold_3 | seasonality_doy | 0.02098 | 3 | 0.01533 | 2 |
| CV_fold_4 | removable | 0.05956 | 1 | 0.02092 | 1 |
| CV_fold_4 | retained | 0.02002 | 3 | 0.01331 | 3 |
| CV_fold_4 | seasonality_doy | 0.02336 | 2 | 0.01692 | 2 |
| Full_model_2019 | removable | 0.06379 | 1 | 0.02468 | 1 |
| Full_model_2019 | retained | 0.02163 | 3 | 0.01473 | 3 |
| Full_model_2019 | seasonality_doy | 0.02296 | 2 | 0.01611 | 2 |
| Full_model_2020 | removable | 0.06447 | 1 | 0.02497 | 1 |
| Full_model_2020 | retained | 0.02028 | 3 | 0.01370 | 3 |
| Full_model_2020 | seasonality_doy | 0.02233 | 2 | 0.01683 | 2 |

## 3. Performances prédictives sur d en 2019 et 2020 (`reports/phase5_ml_nostate_pred_d_metrics.csv`)

| Année | Saison | N | RMSE (m³/m³) | r | Biais (ŷ - d) |
|---:|---|---:|---:|---:|---:|
| 2019 | DJF | 994,881 | 0.03351 | 0.76094 | -0.01017 |
| 2019 | MAM | 1,029,610 | 0.03281 | 0.73774 | -0.00108 |
| 2019 | JJA | 638,878 | 0.01932 | 0.88370 | -0.00067 |
| 2019 | SON | 997,430 | 0.03324 | 0.75415 | -0.00935 |
| 2019 | Annual | 3,660,799 | 0.03121 | 0.80507 | -0.00573 |
| 2020 | DJF | 977,929 | 0.04016 | 0.77197 | -0.02493 |
| 2020 | MAM | 989,504 | 0.03716 | 0.74666 | -0.01046 |
| 2020 | JJA | 1,045,144 | 0.01725 | 0.91722 | +0.00176 |
| 2020 | SON | 963,945 | 0.03489 | 0.75132 | -0.01446 |
| 2020 | Annual | 3,976,522 | 0.03337 | 0.80484 | -0.01178 |

## 4. Évaluation de `V2_MLnoState` et `MLnoState_Full` sur les populations hors ligne (`reports/phase5_ml_nostate_metrics.csv`)

| Année | Population | Méthode | N | Assimilable (%) | Biais | RMSE | ubRMSE | r_vs_OL | r_anom |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|
| 2019 | Pop1_PreWilting_QC | V2_MLnoState | 3,660,799 | 86.69 | +0.00788 | 0.03682 | 0.03597 | 0.82149 | 0.91960 |
| 2019 | Pop2_Specific_Assimilable | V2_MLnoState | 3,173,583 | 86.69 | +0.01007 | 0.03861 | 0.03727 | 0.79238 | 0.92423 |
| 2019 | Pop3_Common7_Dec15 | V2_MLnoState | 1,521,751 | 86.69 | +0.00796 | 0.03921 | 0.03839 | 0.77544 | 0.93123 |
| 2019 | Pop4_Common2_V2_B2train | V2_MLnoState | 2,438,155 | 86.69 | +0.00597 | 0.03721 | 0.03673 | 0.77164 | 0.93185 |
| 2019 | Pop5_Common2_MLnoState_B2train | V2_MLnoState | 2,691,773 | 86.69 | +0.00968 | 0.03821 | 0.03696 | 0.78537 | 0.92875 |
| 2019 | Pop1_PreWilting_QC | MLnoState_Full | 3,660,799 | 81.23 | +0.00573 | 0.03121 | 0.03068 | 0.88163 | 0.80575 |
| 2019 | Pop2_Specific_Assimilable | MLnoState_Full | 2,973,719 | 81.23 | +0.00845 | 0.03363 | 0.03255 | 0.83610 | 0.82402 |
| 2019 | Pop3_Common7_Dec15 | MLnoState_Full | 1,521,751 | 81.23 | +0.01113 | 0.03714 | 0.03543 | 0.81569 | 0.83305 |
| 2019 | Pop4_Common2_V2_B2train | MLnoState_Full | 2,438,155 | 81.23 | +0.00716 | 0.03358 | 0.03281 | 0.82802 | 0.83731 |
| 2019 | Pop5_Common2_MLnoState_B2train | MLnoState_Full | 2,691,773 | 81.23 | +0.00861 | 0.03313 | 0.03199 | 0.85170 | 0.82793 |
| 2020 | Pop1_PreWilting_QC | V2_MLnoState | 3,976,522 | 82.45 | +0.01306 | 0.03917 | 0.03693 | 0.81781 | 0.91569 |
| 2020 | Pop2_Specific_Assimilable | V2_MLnoState | 3,278,696 | 82.45 | +0.01575 | 0.04219 | 0.03914 | 0.78148 | 0.92224 |
| 2020 | Pop3_Common7_Dec15 | V2_MLnoState | 1,555,724 | 82.45 | +0.01195 | 0.04168 | 0.03993 | 0.76362 | 0.93174 |
| 2020 | Pop4_Common2_V2_B2train | V2_MLnoState | 2,451,049 | 82.45 | +0.00915 | 0.03980 | 0.03874 | 0.75191 | 0.93053 |
| 2020 | Pop5_Common2_MLnoState_B2train | V2_MLnoState | 2,791,120 | 82.45 | +0.01491 | 0.04226 | 0.03954 | 0.76684 | 0.92722 |
| 2020 | Pop1_PreWilting_QC | MLnoState_Full | 3,976,522 | 76.26 | +0.01178 | 0.03337 | 0.03122 | 0.88340 | 0.80108 |
| 2020 | Pop2_Specific_Assimilable | MLnoState_Full | 3,032,631 | 76.26 | +0.01619 | 0.03729 | 0.03359 | 0.83456 | 0.82601 |
| 2020 | Pop3_Common7_Dec15 | MLnoState_Full | 1,555,724 | 76.26 | +0.01691 | 0.03962 | 0.03584 | 0.81483 | 0.83401 |
| 2020 | Pop4_Common2_V2_B2train | MLnoState_Full | 2,451,049 | 76.26 | +0.01325 | 0.03666 | 0.03418 | 0.81502 | 0.83929 |
| 2020 | Pop5_Common2_MLnoState_B2train | MLnoState_Full | 2,791,120 | 76.26 | +0.01574 | 0.03662 | 0.03306 | 0.84866 | 0.82401 |
