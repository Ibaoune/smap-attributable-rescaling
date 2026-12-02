# Rapport d'exécution autonome — Phase 5 (Blocs 1 à 10)

- **Date de génération :** 2026-12-02
- **Script générateur :** `scripts/29_generate_phase5_overnight_report.py`
- **Statut des décisions :** Les verdicts des Décisions 15 et 16 sont inchangés. Toutes les analyses exécutées sont post hoc et non décisionnelles, pré-enregistrées dans `docs/decisions.md` (commit `a3fe4a8`).
- **Compte / partition SLURM :** `empowermed-ahl6xm8o7mg-DEFAULT-CPU` / `compute`. Aucun fichier suivi de `NoahMP_Morocco` n'a été modifié ; `scripts/12_evaluate_decision16.py` et les résultats antérieurs committés n'ont pas été modifiés ; aucun log `.log`/`.err` n'a été supprimé.

## 1. Inventaire et statut par bloc

| Bloc | Statut | Commit | JobID SLURM | Sorties principales committées | Note / cause si non complet |
| --- | --- | --- | --- | --- | --- |
| Pré-enregistrement | FAIT | `a3fe4a8` | — (docs) | `docs/decisions.md` | Pré-enregistrement des Blocs 1b-1c, 2b-2c, 3a-3b, 4, 5, 6 avant calcul. |
| Bloc 1a (E2a domaine) | FAIT | `f0e987c` | `8473088` (OK) | `scripts/20_applied_water_2019.py`, `reports/phase4_precip_check_2019.csv`, `reports/phase4_applied_water_2019.csv`, `reports/phase4_applied_water_2019_report.md`, `logs/applied_water_2019_8473088.{log,err}` | Complet ; constat factuel ajouté dans `docs/decisions.md`. |
| Bloc 1b-1c (E2b Bouregreg & composantes) | FAIT | `0c52760` | `8473089` (OK), `8473176` (FAILED), `8473239` (OK) | `scripts/21_build_bouregreg_masks.py`, `data/interim/bouregreg_upstream_masks.nc`, `reports/phase4_bouregreg_masks_summary.csv`, `scripts/22_applied_water_bouregreg_and_components.py`, `reports/phase4_applied_water_bouregreg_2019.csv`, `reports/phase4_budget_components_2019.csv`, `reports/phase4_bouregreg_and_components_report.md`, `logs/bouregreg_masks_8473089.*`, `logs/bloc1bc_budget_8473176.*`, `logs/bloc1bc_budget_8473239.*` | Échec `8473176` : nom de colonne (`Periode` vs `period`), corrigé dans `8473239` ; toutes assertions E2a (< 1e-11) et OL_p1 runoff (< 1e-6) vérifiées. |
| Bloc 2 (Diagnostics fermeture & `ENS_OL_nostpert_201901`) | FAIT | `9f3c74a` | `8473157` (FAILED), `8473162` (OK, 1h29m), `8475008` (FAILED), `8475022` (OK) | `experiments/da_v2/ENS_OL_nostpert_201901/generated/configs/lis_ENS_OL_nostpert_201901.config`, `jobs/run_ens_ol_nostpert_201901.sh`, `scripts/27_phase4_closure_diagnostics.py`, `reports/phase4_closure_diagnostics_2019.csv`, `reports/phase4_closure_diagnostics_report.md`, `logs/ENS_OL_nostpert_201901_8473157.*`, `logs/ENS_OL_nostpert_201901_8473162.*`, `logs/bloc2_closure_8475008.*`, `logs/bloc2_closure_8475022.*` | Échec `8473157` (`LIS_lsmMod.F90:298` ouverture `'none'`) corrigé dans `8473162` en gardant `State attributes file` intact et en passant seul `State perturbation algorithm: "none"`. Échec `8475008` (chemin `pert_package` vers P1) corrigé dans `8475022`. |
| Bloc 3 (Satellites : 3a ASCAT & 3b GLEAM natif 0.1°) | PARTIEL (3b FAIT ; 3a audit brut FAIT, 3a apparié 5 runs ARRÊTÉ) | `8f25b62` | `8473313` (FAILED), `8475003` (FAILED), `8475031` (OK) | `scripts/25_phase4_corrected_ascat_gleam.py`, `scripts/25b_phase4_gleam_native_2019.py`, `reports/phase4_ascat_raw_audit_2019.csv`, `reports/phase4_gleam_native_2019.csv`, `reports/phase4_corrected_satellites_report.md`, `logs/bloc3_sat_8473313.*`, `logs/bloc3_sat_8475003.*`, `logs/bloc3b_gleam_8475031.*` | Règles 7 et 8 appliquées sur 3a : `8473313` échoué sur `SSF` 2D ; `8475003` a écrit `phase4_ascat_raw_audit_2019.csv` et passé l'assertion `DA_nocdf DJF`, puis échoué l'assertion `DA_nocdf MAM` (`0.678805` vs `0.626767` dans `reports/phase4_ascat_check.csv`, écart `5.204e-2`). Bloc 3a arrêté et documenté ; Bloc 3b GLEAM natif exécuté indépendamment (`8475031`, OK). |
| Bloc 4 (Benchmark hors ligne, 4 populations, bootstrap 1°) | FAIT | `d2269bb` | `8473177` (FAILED), `8473240` (OK) | `scripts/23_phase5_offline_benchmark.py`, `reports/phase5_lgb_pred_d_metrics.csv`, `reports/phase5_offline_populations.csv`, `reports/phase5_bootstrap.csv`, `reports/phase5_offline_benchmark_report.md`, `logs/bloc4_offline_8473177.*`, `logs/bloc4_offline_8473240.*` | Échec `8473177` (écart de 2 lignes sur `B2_train_CDF` par promotion float32/float64 NumPy 2 NEP 50 sur `soil_wlt + 0.02`), corrigé dans `8473240` ; toutes assertions Décision 15 et `V2_sansEtat` (< 1e-6) vérifiées. |
| Bloc 5 (`ML_noState` 56 variables) | FAIT | `acfbd0c` | `8473178` (OK, 1h02m), `8475004` (OK, 4m02s) | `scripts/24_train_phase5_ml_nostate.py`, `reports/phase5_ml_nostate_cv.csv`, `reports/phase5_ml_nostate_group_ranks.csv`, `reports/phase5_ml_nostate_pred_d_metrics.csv`, `reports/phase5_ml_nostate_metrics.csv`, `reports/phase5_ml_nostate_report.md`, `logs/bloc5_mlnostate_8473178.*`, `logs/bloc5_mlnostate_8475004.*` | Relance courte `8475004` (réutilisant les SHAP en cache) pour aligner la précision `soil_wlt + 0.02` sur `Pop4` avec le Bloc 4. |
| Bloc 6 (SHAP `I1` vs `I2`) | FAIT | `d8fc969` | `8473315` (FAILED), `8475005` (OK) | `scripts/26_phase5_shap_group_definitions.py`, `reports/phase5_shap_group_definitions.csv`, `reports/phase5_shap_group_definitions_report.md`, `logs/bloc6_shap_def_8473315.*`, `logs/bloc6_shap_def_8475005.*` | Échec `8473315` (écart `1.372e-6` > `1e-6` sur CV `I1` à 12 cœurs vs 56 cœurs dans le script 10), corrigé à 56 cœurs dans `8475005`. |
| Bloc 7 (Audit Fortran `ninnov`) | FAIT | `aa48e58` | — (lecture seule) | `docs/phase5_ninnov_audit.md` | Complet avec citations exactes des fichiers Fortran LIS. |
| Bloc 8 (Vérifications factuelles) | FAIT | `85c1ac5` | — (lecture seule) | `docs/manuscript_facts.md` | Complet (9 points vérifiés avec chemins, lignes, git/sacct). |
| Bloc 9 (Figures F17–F20, CSV, test anti-limites en dur) | FAIT | `153e4c0` | `8475054` (OK), `8475057` (OK), `8475061` (OK) | `scripts/28_phase5_publication_figures.py`, `jobs/run_bloc9_figures.sh`, `tests/test_phase5_figures_no_hardcoded.py`, `figures/phase5/en/F17..F20*.png`, `reports/phase5_fig_9a_tradeoff_2020.csv`, `reports/phase5_fig_9b_monthly_budget_2019.csv`, `reports/phase5_fig_9c_hydrographs_2019.csv`, `reports/phase5_fig_9d_domain_stations.csv`, `reports/phase5_fig_9d_basins_summary.csv`, `logs/bloc9_figs_84750{54,57,61}.*` | 3/3 tests pytest passés ; reproduction KGE <= 1e-9 (`1.421e-14`) ; retouches de mise en page vérifiées visuellement (`8475057`, `8475061`). |
| Bloc 10 (Rapport final) | FAIT | (dernier commit) | (job générateur de ce rapport) | `scripts/29_generate_phase5_overnight_report.py`, `jobs/run_bloc10_report.sh`, `docs/phase5_overnight_report.md` | Généré dynamiquement à partir des CSV committés. |


## 2. Tableaux principaux (repris des CSV committés)

### 2.1 Bloc 1a — Contrôle de la pluie et eau appliquée domaine 2019

- **Sources committées :** `reports/phase4_precip_check_2019.csv`, `reports/phase4_applied_water_2019.csv`

| Run | Reference | Max_abs_diff_TotalPrecip (mm/j) | Max_abs_diff_Rainf+Snowf (mm/j) | P_annual_ENS_OL (mm) | Delta_P_annual (mm) |
| --- | --- | --- | --- | --- | --- |
| DA_nocdf | ENS_OL_2019 | 0.000000 | 0.000000 | 184.5960 | 0.000000 |
| DA_cdftrain | ENS_OL_2019 | 0.000000 | 0.000000 | 184.5960 | 0.000000 |
| DA_v2 | ENS_OL_2019 | 0.000000 | 0.000000 | 184.5960 | 0.000000 |

| Run | P (mm) | ET (mm) | Q (mm) | dS_total (mm) | R (mm) | W_app (mm) | W_prop_net (mm) | W+ (mm) | W- (mm) | W_prop - W_app (mm) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ENS_OL_2019 | 184.596 | 276.951 | 16.331 | -39.220 | +69.466 | +0.000 | — | — | — | — |
| DA_nocdf | 184.596 | 213.223 | 21.154 | -45.492 | +4.289 | -65.177 | -76.157 | +92.582 | -168.739 | -10.980 |
| DA_cdftrain | 184.596 | 289.997 | 20.807 | -24.035 | +102.173 | +32.707 | -4.629 | +166.111 | -170.740 | -37.336 |
| DA_v2 | 184.596 | 275.164 | 25.459 | -10.714 | +105.312 | +35.846 | +9.217 | +163.741 | -154.524 | -26.629 |

### 2.2 Bloc 1b-1c — Bassins du Bouregreg et composantes annuelles du bilan (2019)

- **Sources committées :** `reports/phase4_bouregreg_masks_summary.csv`, `reports/phase4_applied_water_bouregreg_2019.csv`, `reports/phase4_budget_components_2019.csv`

| Station | n_cells_HyMAP | A_grarea (km2) | A_drain_LDT (km2) | A_pairing_csv (km2) | n_nodes_LIS_touch | n_nodes_LIS_non_land |
| --- | --- | --- | --- | --- | --- | --- |
| b_l_chafia | 133 | 3333.35 | 3341.60 | 3341.60 | 180 | 0 |
| b_s_jabeur | 121 | 3130.55 | 3138.52 | 3138.52 | 170 | 0 |
| b_a_loudah | 26 | 695.85 | 697.55 | 697.55 | 41 | 0 |

| Zone | Run | P (mm) | ET (mm) | Qs (mm) | Qsb (mm) | dS_total (mm) | R (mm) | W_app (mm) | W_prop_net (mm) | W_prop - W_app (mm) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| b_l_chafia | ENS_OL_2019 | 257.765 | 404.810 | 7.040 | 27.558 | -103.794 | +77.850 | — | — | — |
| b_l_chafia | DA_nocdf | 257.765 | 413.079 | 9.645 | 70.708 | +56.854 | +292.522 | +214.672 | +173.231 | -41.441 |
| b_l_chafia | DA_cdftrain | 257.765 | 413.814 | 7.848 | 41.934 | -41.581 | +164.250 | +86.401 | +36.072 | -50.329 |
| b_l_chafia | DA_v2 | 257.765 | 463.089 | 9.544 | 71.128 | +80.360 | +366.355 | +288.505 | +267.645 | -20.861 |
| b_s_jabeur | ENS_OL_2019 | 239.562 | 378.607 | 5.441 | 20.313 | -93.127 | +71.671 | — | — | — |
| b_s_jabeur | DA_nocdf | 239.562 | 332.408 | 6.086 | 31.360 | -18.548 | +111.743 | +40.072 | +2.828 | -37.244 |
| b_s_jabeur | DA_cdftrain | 239.562 | 391.970 | 5.974 | 31.246 | -38.110 | +151.519 | +79.847 | +13.439 | -66.409 |
| b_s_jabeur | DA_v2 | 239.562 | 431.832 | 6.646 | 42.803 | +55.162 | +296.882 | +225.211 | +176.778 | -48.432 |
| b_a_loudah | ENS_OL_2019 | 173.581 | 328.656 | 2.821 | 10.227 | -86.485 | +81.638 | — | — | — |
| b_a_loudah | DA_nocdf | 173.581 | 285.359 | 2.854 | 11.601 | -25.907 | +100.327 | +18.689 | +5.340 | -13.349 |
| b_a_loudah | DA_cdftrain | 173.581 | 348.860 | 2.888 | 12.026 | -30.302 | +159.890 | +78.253 | +30.197 | -48.056 |
| b_a_loudah | DA_v2 | 173.581 | 412.039 | 3.371 | 23.485 | +70.637 | +335.950 | +254.313 | +180.668 | -73.644 |

| Zone | Run | P | ET | Qs | Qsb | dS_L1 | dS_L2 | dS_L3 | dS_L4 | dS_WA | R |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Domain | OL_p1 | 184.13 | 213.95 | 4.88 | 9.59 | -2.17 | -2.81 | -18.30 | -9.75 | -6.40 | +4.85 |
| Domain | ENS_OL_2019 | 184.60 | 276.95 | 5.06 | 11.28 | -2.07 | -2.80 | -18.17 | -9.62 | -6.56 | +69.47 |
| Domain | DA_nocdf | 184.60 | 213.22 | 5.34 | 15.82 | -4.85 | -5.76 | -19.80 | -11.46 | -3.62 | +4.29 |
| Domain | DA_cdftrain | 184.60 | 290.00 | 5.26 | 15.54 | +0.04 | -0.84 | -12.13 | -8.78 | -2.32 | +102.17 |
| Domain | DA_v2 | 184.60 | 275.16 | 5.44 | 20.02 | -1.27 | +0.18 | -6.87 | -4.18 | +1.43 | +105.31 |
| b_l_chafia | OL_p1 | 257.39 | 329.63 | 6.61 | 24.34 | -1.07 | -5.08 | -59.65 | -14.37 | -21.70 | +1.32 |
| b_l_chafia | ENS_OL_2019 | 257.76 | 404.81 | 7.04 | 27.56 | -1.05 | -5.16 | -59.69 | -14.46 | -23.44 | +77.85 |
| b_l_chafia | DA_nocdf | 257.76 | 413.08 | 9.65 | 70.71 | +4.04 | +7.29 | +6.11 | +19.38 | +20.04 | +292.52 |
| b_l_chafia | DA_cdftrain | 257.76 | 413.81 | 7.85 | 41.93 | +2.25 | +1.79 | -21.47 | -11.14 | -13.01 | +164.25 |
| b_l_chafia | DA_v2 | 257.76 | 463.09 | 9.54 | 71.13 | +5.21 | +10.99 | +15.76 | +23.86 | +24.54 | +366.36 |
| b_s_jabeur | OL_p1 | 238.99 | 306.92 | 5.17 | 18.64 | -0.02 | -4.66 | -59.20 | -11.67 | -17.49 | -1.31 |
| b_s_jabeur | ENS_OL_2019 | 239.56 | 378.61 | 5.44 | 20.31 | -0.02 | -4.62 | -58.80 | -11.71 | -17.97 | +71.67 |
| b_s_jabeur | DA_nocdf | 239.56 | 332.41 | 6.09 | 31.36 | +3.08 | +3.54 | -14.05 | -5.88 | -5.24 | +111.74 |
| b_s_jabeur | DA_cdftrain | 239.56 | 391.97 | 5.97 | 31.25 | +2.86 | +1.78 | -23.71 | -10.38 | -8.66 | +151.52 |
| b_s_jabeur | DA_v2 | 239.56 | 431.83 | 6.65 | 42.80 | +5.63 | +10.46 | +16.82 | +12.30 | +9.95 | +296.88 |
| b_a_loudah | OL_p1 | 173.20 | 249.55 | 2.69 | 9.45 | -0.57 | -4.89 | -66.83 | -6.38 | -7.95 | +1.86 |
| b_a_loudah | ENS_OL_2019 | 173.58 | 328.66 | 2.82 | 10.23 | -0.67 | -4.88 | -66.35 | -6.44 | -8.15 | +81.64 |
| b_a_loudah | DA_nocdf | 173.58 | 285.36 | 2.85 | 11.60 | +1.40 | +0.66 | -24.62 | -0.86 | -2.48 | +100.33 |
| b_a_loudah | DA_cdftrain | 173.58 | 348.86 | 2.89 | 12.03 | +2.35 | +1.56 | -29.74 | -2.72 | -1.76 | +159.89 |
| b_a_loudah | DA_v2 | 173.58 | 412.04 | 3.37 | 23.49 | +4.83 | +10.71 | +11.90 | +18.71 | +24.50 | +335.95 |

### 2.3 Bloc 2 — Diagnostics de fermeture (`ENS_OL_nostpert_201901`, `ENS_OL_2019`, `OL_p1`)

- **Sources committées :** `reports/phase4_closure_diagnostics_2019.csv`, `reports/phase4_closure_diagnostics_report.md`

| Run | Periode | n_ensem | state_pert | forcing_pert | P (mm) | ET (mm) | Q (mm) | dS_total (mm) | R (mm) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ENS_OL_nostpert_201901 | 2019-01 | 20 | none | GMAO scheme | 9.299 | 13.849 | 1.723 | -5.942 | +0.332 |
| ENS_OL_2019 | 2019-01 | 20 | GMAO scheme | GMAO scheme | 9.299 | 16.917 | 1.727 | -5.136 | +4.209 |
| OL_p1 | 2019-01 | 1 | none | none | 9.273 | 13.473 | 1.462 | -5.317 | +0.344 |
| OL_p1 | Annuel_2019 | 1 | none | none | 184.131 | 213.946 | 14.465 | -39.432 | +4.848 |
| ENS_OL_2019 | Annuel_2019 | 20 | GMAO scheme | GMAO scheme | 184.596 | 276.951 | 16.331 | -39.220 | +69.466 |

### 2.4 Bloc 3 — Audit brut ASCAT V4.0.1 (3a) et évaluation GLEAM v4.3a natif 0.1° (3b)

- **Sources committées :** `reports/phase4_ascat_raw_audit_2019.csv`, `reports/phase4_gleam_native_2019.csv`, `reports/phase4_corrected_satellites_report.md`

| Periode | n_files_v401 | SWI_valid (%) | SWI_fill255 (%) | QFLAG_eq0 (%) | QFLAG_ge50 (%) | SSF_unfrozen1 (%) | Med_j_natif_0p1 | Med_j_cache_0p05 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DJF | 90 | 77.88 | 22.12 | 7.83 | 86.30 | 88.17 | 84.0 | 20.0 |
| MAM | 92 | 63.70 | 36.30 | 1.81 | 77.53 | 93.86 | 73.0 | 0.0 |
| JJA | 92 | 32.00 | 68.00 | 17.01 | 40.78 | 97.23 | 0.0 | 0.0 |
| SON | 91 | 30.77 | 69.23 | 45.84 | 37.78 | 94.79 | 0.0 | 0.0 |
| Annuel_2019 | 365 | 51.00 | 49.00 | 18.10 | 60.52 | 93.54 | 158.0 | 31.0 |

| Run | Version | n_pixels_0p1 | median_r | median_r_anom | pooled_r_anom | mean_bias (mm/j) | mean_rmse (mm/j) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OL_p1 | 4.3a | 3386 | 0.4564 | 0.3398 | 0.3064 | +0.0713 | 0.6056 |
| ENS_OL_2019 | 4.3a | 3386 | 0.4313 | 0.3220 | 0.2827 | +0.2445 | 0.6789 |
| DA_nocdf | 4.3a | 3386 | 0.4800 | 0.3899 | 0.3404 | +0.0686 | 0.5963 |
| DA_cdftrain | 4.3a | 3386 | 0.4458 | 0.3541 | 0.3182 | +0.2800 | 0.6824 |
| DA_v2 | 4.3a | 3386 | 0.5025 | 0.3962 | 0.3557 | +0.2396 | 0.6538 |

### 2.5 Bloc 4 — Benchmark hors ligne (9 méthodes, 4 populations) et bootstrap bloc 1°

- **Sources committées :** `reports/phase5_lgb_pred_d_metrics.csv`, `reports/phase5_offline_populations.csv`, `reports/phase5_bootstrap.csv`

| Annee | n_obs | RMSE_d | r_d | Bias_pred_minus_d |
| --- | --- | --- | --- | --- |
| 2019 | 3660799 | 0.02357 | 0.89147 | -0.00335 |
| 2020 | 3976522 | 0.02285 | 0.90132 | -0.00470 |

| Population (2020) | Modele | n_obs | Assimilable (%) | Bias | RMSE | ubRMSE | r_anom |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Pop3_Common7_Dec15 | B0_Raw | 1555724 | 52.68 | -0.03092 | 0.06007 | 0.05150 | 1.00000 |
| Pop3_Common7_Dec15 | B1_Climatology | 1555724 | 81.15 | +0.01555 | 0.04577 | 0.04305 | 1.00000 |
| Pop3_Common7_Dec15 | B2_CDF_Legacy | 1555724 | 69.98 | +0.01424 | 0.03564 | 0.03267 | 0.83045 |
| Pop3_Common7_Dec15 | B2_train_CDF | 1555724 | 73.62 | +0.01838 | 0.04075 | 0.03637 | 0.81353 |
| Pop3_Common7_Dec15 | LGB_V1_Removable | 1555724 | 96.44 | +0.00057 | 0.04709 | 0.04709 | 0.97287 |
| Pop3_Common7_Dec15 | LGB_V2_Rem_ContextRep | 1555724 | 70.63 | +0.01774 | 0.03752 | 0.03307 | 0.89810 |
| Pop3_Common7_Dec15 | LGB_V3_Rem_AllContext | 1555724 | 68.40 | +0.01397 | 0.03450 | 0.03154 | 0.87937 |
| Pop3_Common7_Dec15 | ML_Full | 1555724 | 69.70 | +0.01242 | 0.03155 | 0.02901 | 0.81786 |
| Pop3_Common7_Dec15 | V2_sansEtat | 1555724 | 96.42 | +0.00208 | 0.04527 | 0.04522 | 0.96828 |
| Pop4_Common2_V2_B2train | B0_Raw | 2451049 | 52.68 | -0.04438 | 0.06951 | 0.05350 | 1.00000 |
| Pop4_Common2_V2_B2train | B1_Climatology | 2451049 | 81.15 | +0.01201 | 0.04324 | 0.04153 | 1.00000 |
| Pop4_Common2_V2_B2train | B2_CDF_Legacy | 2384459 | 69.98 | +0.01055 | 0.03601 | 0.03442 | 0.81614 |
| Pop4_Common2_V2_B2train | B2_train_CDF | 2451049 | 73.62 | +0.01650 | 0.04219 | 0.03883 | 0.80267 |
| Pop4_Common2_V2_B2train | LGB_V1_Removable | 2451049 | 96.44 | -0.00414 | 0.04739 | 0.04721 | 0.97280 |
| Pop4_Common2_V2_B2train | LGB_V2_Rem_ContextRep | 2451049 | 70.63 | +0.00982 | 0.03205 | 0.03051 | 0.89143 |
| Pop4_Common2_V2_B2train | LGB_V3_Rem_AllContext | 2451049 | 68.40 | +0.00757 | 0.02940 | 0.02841 | 0.87374 |
| Pop4_Common2_V2_B2train | ML_Full | 2451049 | 69.70 | +0.00745 | 0.02728 | 0.02624 | 0.82271 |
| Pop4_Common2_V2_B2train | V2_sansEtat | 2451049 | 96.42 | -0.00233 | 0.04553 | 0.04547 | 0.96830 |

| Annee | Population | n_blocks | Delta_|bias| [IC95%] | Delta_RMSE [IC95%] | Delta_r_anom [IC95%] |
| --- | --- | --- | --- | --- | --- |
| 2019 | Pop3_Common7_Dec15 | 50 | +0.00132 [-0.00199, +0.00451] | +0.00025 [-0.00455, +0.00484] | +0.08607 [+0.06011, +0.11993] |
| 2019 | Pop4_Common2_V2_B2train | 50 | -0.00515 [-0.00866, -0.00207] | -0.00685 [-0.01176, -0.00242] | +0.09918 [+0.07446, +0.13086] |
| 2020 | Pop3_Common7_Dec15 | 50 | -0.00064 [-0.00475, +0.00316] | -0.00323 [-0.00788, +0.00103] | +0.08457 [+0.06414, +0.10872] |
| 2020 | Pop4_Common2_V2_B2train | 50 | -0.00668 [-0.01133, -0.00316] | -0.01014 [-0.01515, -0.00603] | +0.08876 [+0.06833, +0.11015] |

### 2.6 Bloc 5 — Modèle `ML_noState` (56 variables sans état Noah-MP)

- **Sources committées :** `reports/phase5_ml_nostate_cv.csv`, `reports/phase5_ml_nostate_pred_d_metrics.csv`, `reports/phase5_ml_nostate_metrics.csv`, `reports/phase5_ml_nostate_group_ranks.csv`

| Fold | RMSE | Pearson_r | Bias |
| --- | --- | --- | --- |
| 0 | 0.02653 | 0.88580 | -0.00278 |
| 1 | 0.02760 | 0.88639 | -0.00098 |
| 2 | 0.02753 | 0.85726 | +0.00186 |
| 3 | 0.02630 | 0.87421 | -0.00189 |
| 4 | 0.02775 | 0.85747 | +0.00230 |
| Mean | 0.02714 | 0.87223 | -0.00030 |
| Std | 0.00067 | 0.01441 | 0.00227 |

| Population (2020) | Modele | n_obs | Assimilable (%) | Bias | RMSE | ubRMSE | r_anom |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Pop1_PreWilting_QC | V2_MLnoState | 3976522 | 82.45 | +0.01306 | 0.03917 | 0.03693 | 0.91569 |
| Pop2_Specific_Assimilable | V2_MLnoState | 3278696 | 82.45 | +0.01575 | 0.04219 | 0.03914 | 0.92224 |
| Pop3_Common7_Dec15 | V2_MLnoState | 1555724 | 82.45 | +0.01195 | 0.04168 | 0.03993 | 0.93174 |
| Pop4_Common2_V2_B2train | V2_MLnoState | 2451049 | 82.45 | +0.00915 | 0.03980 | 0.03874 | 0.93053 |
| Pop5_Common2_MLnoState_B2train | V2_MLnoState | 2791120 | 82.45 | +0.01491 | 0.04226 | 0.03954 | 0.92722 |

### 2.7 Bloc 6 — Définitions d'importance de groupe SHAP (`I1` vs `I2`)

- **Source committée :** `reports/phase5_shap_group_definitions.csv`

| Scope | Population | Groupe | n_vars | I1 | Rang_I1 | I2 | Rang_I2 | I2/I1 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| CV_mean_5folds | CV_val_sample_25k | removable | 47 | 0.03961 | 2 | 0.01951 | 2 | 0.4924 |
| CV_mean_5folds | CV_val_sample_25k | retained | 7 | 0.00717 | 4 | 0.00533 | 4 | 0.7440 |
| CV_mean_5folds | CV_val_sample_25k | context_representation | 4 | 0.04305 | 1 | 0.03645 | 1 | 0.8466 |
| CV_mean_5folds | CV_val_sample_25k | context_process | 8 | 0.01476 | 3 | 0.00784 | 3 | 0.5310 |
| Full_model_2020 | Pop1_PreWilting_QC | removable | 47 | 0.03663 | 2 | 0.01839 | 2 | 0.5022 |
| Full_model_2020 | Pop1_PreWilting_QC | retained | 7 | 0.00644 | 4 | 0.00491 | 4 | 0.7628 |
| Full_model_2020 | Pop1_PreWilting_QC | context_representation | 4 | 0.04347 | 1 | 0.03819 | 1 | 0.8785 |
| Full_model_2020 | Pop1_PreWilting_QC | context_process | 8 | 0.01300 | 3 | 0.00671 | 3 | 0.5164 |
| Full_model_2020 | Pop2_Specific_Assimilable_V2 | removable | 47 | 0.03921 | 1 | 0.01904 | 2 | 0.4855 |
| Full_model_2020 | Pop2_Specific_Assimilable_V2 | retained | 7 | 0.00755 | 4 | 0.00568 | 4 | 0.7526 |
| Full_model_2020 | Pop2_Specific_Assimilable_V2 | context_representation | 4 | 0.03673 | 2 | 0.03088 | 1 | 0.8407 |
| Full_model_2020 | Pop2_Specific_Assimilable_V2 | context_process | 8 | 0.01463 | 3 | 0.00798 | 3 | 0.5453 |
| Full_model_2020 | Pop3_Common7_Dec15 | removable | 47 | 0.04151 | 1 | 0.01956 | 2 | 0.4712 |
| Full_model_2020 | Pop3_Common7_Dec15 | retained | 7 | 0.00901 | 4 | 0.00679 | 4 | 0.7543 |
| Full_model_2020 | Pop3_Common7_Dec15 | context_representation | 4 | 0.03763 | 2 | 0.03123 | 1 | 0.8300 |
| Full_model_2020 | Pop3_Common7_Dec15 | context_process | 8 | 0.01615 | 3 | 0.00925 | 3 | 0.5728 |
| Full_model_2020 | Pop4_Common2_V2_B2train | removable | 47 | 0.03973 | 1 | 0.01883 | 2 | 0.4738 |
| Full_model_2020 | Pop4_Common2_V2_B2train | retained | 7 | 0.00788 | 4 | 0.00595 | 4 | 0.7554 |
| Full_model_2020 | Pop4_Common2_V2_B2train | context_representation | 4 | 0.03671 | 2 | 0.03081 | 1 | 0.8391 |
| Full_model_2020 | Pop4_Common2_V2_B2train | context_process | 8 | 0.01507 | 3 | 0.00823 | 3 | 0.5461 |

### 2.8 Blocs 7, 8 et 9 — Audits textuels et résumé spatial des figures

- **Bloc 7 (audit `ninnov`) :** `docs/phase5_ninnov_audit.md`
- **Bloc 8 (vérifications factuelles) :** `docs/manuscript_facts.md`
- **Bloc 9 (figures PNG et CSV) :** `figures/phase5/en/F17_offline_tradeoff_2020.png` (`reports/phase5_fig_9a_tradeoff_2020.csv`), `figures/phase5/en/F18_monthly_water_budget_2019.png` (`reports/phase5_fig_9b_monthly_budget_2019.csv`), `figures/phase5/en/F19_bouregreg_hydrographs_log_ensol_2019.png` (`reports/phase5_fig_9c_hydrographs_2019.csv`), `figures/phase5/en/F20_domain_map_basins_gmia.png` (`reports/phase5_fig_9d_domain_stations.csv`, `reports/phase5_fig_9d_basins_summary.csv`).

| Region | n_hymap_cells | n_lis_land_nodes | Elev_min (m) | Elev_mean (m) | Elev_max (m) | GMIA_mean (%) | GMIA_max (%) | Nodes_GMIA>0 (%) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| NorthMor_Land_Domain | 15916 | 16030 | 3.1 | 927.1 | 3549.8 | 3.45 | 95.50 | 36.92 |
| Bouregreg_3Stations_Union | 280 | 349 | 271.8 | 790.5 | 1397.6 | 0.20 | 9.48 | 8.02 |
| Upper_Sebou_7Stations_Union | 182 | 227 | 719.0 | 1669.7 | 2492.0 | 0.62 | 15.40 | 32.16 |

## 3. Choix conservateurs appliqués

- **Bloc 1b-1c (pondération de surface des masques Bouregreg) :** Conservation de l'opérateur adjoint bilinéaire à 4 coins exact du remapping LIS→HyMAP, pondéré par `HYMAP_grid_area` pour le bilan de bassin (tout en stockant aussi les poids sphériques dans `data/interim/bouregreg_upstream_masks.nc`). Vérification empirique préalable de l'ordre des tuiles `LIS_RST` contre `LIS_HIST`.
- **Bloc 2b (configuration `ENS_OL_nostpert_201901`) :** Après l'échec `8473157` (`LIS_lsmMod.F90:298` lors du passage des fichiers d'attributs d'état à `"none"`), conservation intacte de `State attributes file` et `State perturbation attributes file`, en ne changeant strictement que `State perturbation algorithm: "none"`. Écriture du log LIS dans `lislog_2019-01_run2` pour ne pas écraser le log d'échec.
- **Bloc 3a (ASCAT apparié 5 runs) :** Application stricte des règles 7 et 8 après échec de l'assertion de reproduction sur `DA_nocdf MAM` (`0.678805` vs `0.626767` dans `reports/phase4_ascat_check.csv`) lors de la 2e tentative (`8475003`). Arrêt du Bloc 3a, documentation complète dans `reports/phase4_corrected_satellites_report.md`, et exécution indépendante du Bloc 3b (GLEAM v4.3a natif 0.1°) via `scripts/25b_phase4_gleam_native_2019.py`.
- **Bloc 3b (agrégation LIS→GLEAM 0.1°) :** Seuil conservateur `min_cov = 0.5` (au moins 50 % de la surface d'une maille GLEAM 0.1° couverte par des mailles terre LIS) et agrégation pondérée par surface exacte d'intersection.
- **Blocs 4, 5 et 6 (seuil de flétrissement `soil_wlt + 0.02` et parallélisme LightGBM) :** Conservation de `soil_wlt` comme `MaskedArray` (`float64` après `+ 0.02`) identique aux scripts 10/11 afin d'éliminer l'écart de 2 lignes induit par NumPy 2 NEP 50 (`float32`), et utilisation de 56 cœurs pour le Bloc 6 afin de reproduire exactement les CV `I1` du script 10 sous `1e-6`.
- **Bloc 9 (extension du test anti-limites en dur) :** Création d'un nouveau fichier de test `tests/test_phase5_figures_no_hardcoded.py` couvrant `set_ylim`, `set_xlim`, `vmin`, `vmax` sur `scripts/13_figures_da_pilot.py` et `scripts/28_phase5_publication_figures.py`, sans modifier `tests/test_figures_no_hardcoded_limits.py` déjà committé.
- **Bloc 9d (contours de bassins) :** Utilisation des masques HyMAP du Bloc 1 (`data/interim/bouregreg_upstream_masks.nc`) pour le Bouregreg et de la même fonction `get_catchment_cells` pour les 7 stations du Haut-Sebou, sans ajout de dépendance GIS externe.
- **Logs SLURM :** Tous les fichiers `.log` et `.err` (réussites et échecs) ont été conservés et committés.

## 4. Ce qui reste à faire

- **Résoudre l'écart d'assertion ASCAT du Bloc 3a (`DA_nocdf MAM`) :** Identifier la cause exacte de la différence entre `scripts/17_check_ascat_diagnostics.py` (`0.626767` dans `reports/phase4_ascat_check.csv`) et `scripts/25_phase4_corrected_ascat_gleam.py` (`0.678805`, log `logs/bloc3_sat_8475003.log`) sur la construction du masque/fenêtre MAM, puis relancer l'évaluation ASCAT appariée sur les 5 runs (`OL_p1`, `ENS_OL_2019`, `DA_nocdf`, `DA_cdftrain`, `DA_v2`) une fois l'assertion vérifiée.
- **Vérification de `b_s_jabeur` et `b_a_loudah` (barrage amont/aval) :** Position exacte non trouvée dans le dépôt `NoahMP_Morocco` (notée `non trouvé` dans `docs/manuscript_facts.md`, point 7) ; à confirmer à partir des sources ABH externes si nécessaire.
- **Relecture visuelle finale des 4 figures du Bloc 9 :** `figures/phase5/en/F17_offline_tradeoff_2020.png`, `F18_monthly_water_budget_2019.png`, `F19_bouregreg_hydrographs_log_ensol_2019.png`, `F20_domain_map_basins_gmia.png`.
- **Nettoyage éventuel des fichiers non suivis préexistants** (`scratch_test_asserts.py`, `reports/phase4_ol_p1_runoff_2019.csv`, anciens `.err` dans `reports/`) laissé à la discrétion de l'utilisateur.
