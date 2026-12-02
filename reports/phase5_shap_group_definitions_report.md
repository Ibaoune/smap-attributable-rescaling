# Bloc 6 — Définitions de l'importance SHAP par groupe (`I1` vs `I2`)

- Statut : diagnostic post hoc, non décisionnel ; 2020 n'est plus scellé.
- Pré-enregistrement : `docs/decisions.md` (commit `a3fe4a8`).
- Définitions : `I1(G) = Σ_{j∈G} E[|φ_j|]` et `I2(G) = E[|Σ_{j∈G} φ_j|]`.
- Assertion CV 5 plis (`I1`) contre `reports/phase2c_lgb_group_stability.csv` : validée (< `1e-6`, rangs identiques sur les 5 plis).

## Résultats complets (`reports/phase5_shap_group_definitions.csv`)

| Portée | Population | N | Groupe | N_vars | I1 | Rang I1 | I2 | Rang I2 | I2/I1 |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|
| CV_fold_0 | CV_val_sample_25k | 25,000 | removable | 47 | 0.03912 | 2 | 0.01972 | 2 | 0.5040 |
| CV_fold_0 | CV_val_sample_25k | 25,000 | retained | 7 | 0.00648 | 4 | 0.00490 | 4 | 0.7562 |
| CV_fold_0 | CV_val_sample_25k | 25,000 | context_representation | 4 | 0.04490 | 1 | 0.03858 | 1 | 0.8593 |
| CV_fold_0 | CV_val_sample_25k | 25,000 | context_process | 8 | 0.01329 | 3 | 0.00751 | 3 | 0.5654 |
| CV_fold_1 | CV_val_sample_25k | 25,000 | removable | 47 | 0.04213 | 2 | 0.02262 | 2 | 0.5367 |
| CV_fold_1 | CV_val_sample_25k | 25,000 | retained | 7 | 0.00730 | 4 | 0.00541 | 4 | 0.7415 |
| CV_fold_1 | CV_val_sample_25k | 25,000 | context_representation | 4 | 0.04306 | 1 | 0.03614 | 1 | 0.8394 |
| CV_fold_1 | CV_val_sample_25k | 25,000 | context_process | 8 | 0.01448 | 3 | 0.00810 | 3 | 0.5595 |
| CV_fold_2 | CV_val_sample_25k | 25,000 | removable | 47 | 0.03982 | 2 | 0.01954 | 2 | 0.4907 |
| CV_fold_2 | CV_val_sample_25k | 25,000 | retained | 7 | 0.00769 | 4 | 0.00561 | 4 | 0.7292 |
| CV_fold_2 | CV_val_sample_25k | 25,000 | context_representation | 4 | 0.04118 | 1 | 0.03374 | 1 | 0.8192 |
| CV_fold_2 | CV_val_sample_25k | 25,000 | context_process | 8 | 0.01765 | 3 | 0.00943 | 3 | 0.5346 |
| CV_fold_3 | CV_val_sample_25k | 25,000 | removable | 47 | 0.03943 | 2 | 0.01971 | 2 | 0.5000 |
| CV_fold_3 | CV_val_sample_25k | 25,000 | retained | 7 | 0.00742 | 4 | 0.00553 | 4 | 0.7463 |
| CV_fold_3 | CV_val_sample_25k | 25,000 | context_representation | 4 | 0.04389 | 1 | 0.03757 | 1 | 0.8560 |
| CV_fold_3 | CV_val_sample_25k | 25,000 | context_process | 8 | 0.01475 | 3 | 0.00755 | 3 | 0.5123 |
| CV_fold_4 | CV_val_sample_25k | 25,000 | removable | 47 | 0.03756 | 2 | 0.01595 | 2 | 0.4246 |
| CV_fold_4 | CV_val_sample_25k | 25,000 | retained | 7 | 0.00697 | 4 | 0.00522 | 4 | 0.7493 |
| CV_fold_4 | CV_val_sample_25k | 25,000 | context_representation | 4 | 0.04223 | 1 | 0.03620 | 1 | 0.8572 |
| CV_fold_4 | CV_val_sample_25k | 25,000 | context_process | 8 | 0.01366 | 3 | 0.00659 | 3 | 0.4828 |
| CV_mean_5folds | CV_val_sample_25k | 25,000 | removable | 47 | 0.03961 | 2 | 0.01951 | 2 | 0.4924 |
| CV_mean_5folds | CV_val_sample_25k | 25,000 | retained | 7 | 0.00717 | 4 | 0.00533 | 4 | 0.7440 |
| CV_mean_5folds | CV_val_sample_25k | 25,000 | context_representation | 4 | 0.04305 | 1 | 0.03645 | 1 | 0.8466 |
| CV_mean_5folds | CV_val_sample_25k | 25,000 | context_process | 8 | 0.01476 | 3 | 0.00784 | 3 | 0.5310 |
| Full_model_2019 | Pop1_PreWilting_QC | 3,660,799 | removable | 47 | 0.03767 | 2 | 0.01913 | 2 | 0.5079 |
| Full_model_2019 | Pop1_PreWilting_QC | 3,660,799 | retained | 7 | 0.00699 | 4 | 0.00539 | 4 | 0.7718 |
| Full_model_2019 | Pop1_PreWilting_QC | 3,660,799 | context_representation | 4 | 0.04059 | 1 | 0.03436 | 1 | 0.8465 |
| Full_model_2019 | Pop1_PreWilting_QC | 3,660,799 | context_process | 8 | 0.01353 | 3 | 0.00666 | 3 | 0.4920 |
| Full_model_2019 | Pop2_Specific_Assimilable_V2 | 2,848,005 | removable | 47 | 0.03942 | 1 | 0.01954 | 2 | 0.4958 |
| Full_model_2019 | Pop2_Specific_Assimilable_V2 | 2,848,005 | retained | 7 | 0.00783 | 4 | 0.00600 | 4 | 0.7666 |
| Full_model_2019 | Pop2_Specific_Assimilable_V2 | 2,848,005 | context_representation | 4 | 0.03638 | 2 | 0.02958 | 1 | 0.8131 |
| Full_model_2019 | Pop2_Specific_Assimilable_V2 | 2,848,005 | context_process | 8 | 0.01470 | 3 | 0.00745 | 3 | 0.5066 |
| Full_model_2019 | Pop3_Common7_Dec15 | 1,521,751 | removable | 47 | 0.04238 | 1 | 0.02046 | 2 | 0.4827 |
| Full_model_2019 | Pop3_Common7_Dec15 | 1,521,751 | retained | 7 | 0.00940 | 4 | 0.00715 | 4 | 0.7607 |
| Full_model_2019 | Pop3_Common7_Dec15 | 1,521,751 | context_representation | 4 | 0.03850 | 2 | 0.03082 | 1 | 0.8006 |
| Full_model_2019 | Pop3_Common7_Dec15 | 1,521,751 | context_process | 8 | 0.01687 | 3 | 0.00904 | 3 | 0.5358 |
| Full_model_2019 | Pop4_Common2_V2_B2train | 2,438,155 | removable | 47 | 0.04016 | 1 | 0.01934 | 2 | 0.4815 |
| Full_model_2019 | Pop4_Common2_V2_B2train | 2,438,155 | retained | 7 | 0.00821 | 4 | 0.00630 | 4 | 0.7673 |
| Full_model_2019 | Pop4_Common2_V2_B2train | 2,438,155 | context_representation | 4 | 0.03701 | 2 | 0.03008 | 1 | 0.8129 |
| Full_model_2019 | Pop4_Common2_V2_B2train | 2,438,155 | context_process | 8 | 0.01534 | 3 | 0.00777 | 3 | 0.5068 |
| Full_model_2020 | Pop1_PreWilting_QC | 3,976,522 | removable | 47 | 0.03663 | 2 | 0.01839 | 2 | 0.5022 |
| Full_model_2020 | Pop1_PreWilting_QC | 3,976,522 | retained | 7 | 0.00644 | 4 | 0.00491 | 4 | 0.7628 |
| Full_model_2020 | Pop1_PreWilting_QC | 3,976,522 | context_representation | 4 | 0.04347 | 1 | 0.03819 | 1 | 0.8785 |
| Full_model_2020 | Pop1_PreWilting_QC | 3,976,522 | context_process | 8 | 0.01300 | 3 | 0.00671 | 3 | 0.5164 |
| Full_model_2020 | Pop2_Specific_Assimilable_V2 | 2,808,751 | removable | 47 | 0.03921 | 1 | 0.01904 | 2 | 0.4855 |
| Full_model_2020 | Pop2_Specific_Assimilable_V2 | 2,808,751 | retained | 7 | 0.00755 | 4 | 0.00568 | 4 | 0.7526 |
| Full_model_2020 | Pop2_Specific_Assimilable_V2 | 2,808,751 | context_representation | 4 | 0.03673 | 2 | 0.03088 | 1 | 0.8407 |
| Full_model_2020 | Pop2_Specific_Assimilable_V2 | 2,808,751 | context_process | 8 | 0.01463 | 3 | 0.00798 | 3 | 0.5453 |
| Full_model_2020 | Pop3_Common7_Dec15 | 1,555,724 | removable | 47 | 0.04151 | 1 | 0.01956 | 2 | 0.4712 |
| Full_model_2020 | Pop3_Common7_Dec15 | 1,555,724 | retained | 7 | 0.00901 | 4 | 0.00679 | 4 | 0.7543 |
| Full_model_2020 | Pop3_Common7_Dec15 | 1,555,724 | context_representation | 4 | 0.03763 | 2 | 0.03123 | 1 | 0.8300 |
| Full_model_2020 | Pop3_Common7_Dec15 | 1,555,724 | context_process | 8 | 0.01615 | 3 | 0.00925 | 3 | 0.5728 |
| Full_model_2020 | Pop4_Common2_V2_B2train | 2,451,049 | removable | 47 | 0.03973 | 1 | 0.01883 | 2 | 0.4738 |
| Full_model_2020 | Pop4_Common2_V2_B2train | 2,451,049 | retained | 7 | 0.00788 | 4 | 0.00595 | 4 | 0.7554 |
| Full_model_2020 | Pop4_Common2_V2_B2train | 2,451,049 | context_representation | 4 | 0.03671 | 2 | 0.03081 | 1 | 0.8391 |
| Full_model_2020 | Pop4_Common2_V2_B2train | 2,451,049 | context_process | 8 | 0.01507 | 3 | 0.00823 | 3 | 0.5461 |
