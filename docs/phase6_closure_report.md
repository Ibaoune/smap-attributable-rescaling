# Phase 6 — Rapport factuel des diagnostics de clôture (P3)

- **Date de génération :** `2026-12-03`
- **Statut :** Diagnostics post hoc, complémentaires et strictement non décisionnels. Les verdicts des Décisions 15 et 16 restent inchangés. Tout résultat portant sur 2020 est étiqueté `post_hoc` (`2020` n'est plus scellé).
- **Configuration centralisée :** `configs/phase6_closure.yaml`.
- **Compte et partition SLURM :** `empowermed-ahl6xm8o7mg-DEFAULT-CPU` / `compute`.
- **Hash du pré-enregistrement (Étape 0) :** `cbe09ff` (`docs/decisions.md`, `configs/phase6_closure.yaml`).

## 0. Tableau de synthèse et traçabilité

| Bloc | Statut | Commit | JobID SLURM | Assertion | Sorties principales |
| --- | --- | --- | --- | --- | --- |
| Étape 0 | TERMINÉ | `cbe09ff` | N/A (pré-enregistrement) | N/A | `docs/decisions.md`, `configs/phase6_closure.yaml` |
| Bloc D2 | TERMINÉ | `d32fb1b` | N/A (lecture seule Git) | Tag `decision15-pre2020` -> `16f8651` (`is_ancestor=False`, rc=1) | `docs/manuscript_facts_v2.md` (section 8.1) |
| Bloc C | TERMINÉ | `3762e7d` | `8479522` (COMPLETED (0:0, 00:01:34)) | PASS (138/138, max_diff=1.421e-14 < 1e-09) | `reports/phase6/blocC_*.csv` (8 CSV) |
| Bloc B | TERMINÉ | `5f17b59` | `8479548` (FAILED (1:0, 00:00:35)); `8479565` (FAILED (1:0, 00:02:51)); `8479826` (FAILED (1:0, 00:04:25)); `8480087` (COMPLETED (0:0, 00:03:35)); `8480088` (COMPLETED (0:0, 00:03:35)) | PASS (45/45, max_diff=1.705e-13 < 1e-06) | `reports/phase6/blocB_*.csv` (9 CSV), `figures/phase6/en/F_phase6_B1_*.png`, `F_phase6_B2_*.png` |
| Bloc E | TERMINÉ | `2d8c152` | `8479523` (COMPLETED (0:0, 00:01:29)) | PASS (39/39, max_diff=1.110e-16 < 1e-06) | `reports/phase6/blocE_*.csv` (3 CSV) |
| Bloc F | TERMINÉ | `b1d64e5` | `8479524` (COMPLETED (0:0, 00:01:02)) | PASS (4/4, max_diff=9.095e-13 < 1e-06) | `reports/phase6/blocF_*.csv` (5 CSV) |
| Bloc A | TERMINÉ (P1 + P2) | `844a0ba` | `8479549` (FAILED (1:0, 00:00:22)); `8479566` (COMPLETED (0:0, 00:06:52)) | PASS (90/90, max_diff=5.038e-09 < 1e-06) | `reports/phase6/blocA_*.csv` (9 CSV) |

## 1. Bloc D2 — Tag Git `decision15-pre2020` (lecture seule)

- **Source :** `docs/manuscript_facts_v2.md` (section 8.1) et dépôt Git local.
- **Commit cible :** `16f8651ccd2bd531cd448337a8dcf843781cb2b1`
- **Horodatage :** `2026-11-23 18:55:38 +0100`
- **`git merge-base --is-ancestor decision15-pre2020 HEAD` :** code de sortie `1` (`False`).
- **`git diff --stat decision15-pre2020 c5c2318` :** `scripts/10_train_phase2c_lightgbm.py | 1 +
 1 file changed, 1 insertion(+)` (ajout de `INTERIM_DIR = os.path.join(BASE_DIR, "data", "interim")` à `scripts/10_train_phase2c_lightgbm.py:56` ; `0` différence dans `docs/decisions.md`).

## 2. Bloc C — Hydrologie complémentaire (2019, Bouregreg)

- **Assertion :** `138/138` contrôles validés (`max_diff = 1.421e-14 < 1e-09`, source : `reports/phase6/blocC_reproduction_check.csv`).
- **Protocoles P1 appliqués verbatim :** `NoahMP_Morocco/experiments/NorthMor/h4_h7_evaluation/revision/scripts/rev_h6_h7.py`, `NoahMP_Morocco/experiments/NorthMor/h8_1_floodplain/scripts/h8_1_analysis.py`, `NoahMP_Morocco/paper1/scripts/c1_evaluate_streamflow.py:278-291`.
- **Limitation documentée :** les 5 fenêtres événementielles de `rev_h6_h7.py:332-338` sont spécifiques à 2018 et ne sont pas réinventées pour 2019.

### 2.1 Sensibilité sans Ain Loudah et composantes KGE (`reports/phase6/blocC_sensitivity_no_ain_loudah.csv`)

| scope | station_set | run | KGE | r | alpha | beta | PBIAS_pct | delta_KGE_v2_minus_cdftrain | c3_rule_diagnostic_pass |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Station | b_l_chafia | OL_p1 | -0.5229 | 0.3858 | 0.4408 | 2.2764 | 127.6444 | NaN | NaN |
| Station | b_l_chafia | ENS_OL_2019 | -0.7310 | 0.3798 | 0.5115 | 2.5405 | 154.0536 | NaN | NaN |
| Station | b_l_chafia | DA_nocdf | -3.7794 | 0.3380 | 2.1132 | 5.6006 | 460.0582 | NaN | NaN |
| Station | b_l_chafia | DA_cdftrain | -1.7177 | 0.2670 | 0.7109 | 3.6010 | 260.0965 | NaN | NaN |
| Station | b_l_chafia | DA_v2 | -3.8058 | 0.3213 | 2.1698 | 5.6116 | 461.1574 | NaN | NaN |
| Station | b_s_jabeur | OL_p1 | -0.1665 | 0.2688 | 0.0931 | 1.0584 | 5.8424 | NaN | NaN |
| Station | b_s_jabeur | ENS_OL_2019 | -0.1699 | 0.2639 | 0.1020 | 1.1433 | 14.3298 | NaN | NaN |
| Station | b_s_jabeur | DA_nocdf | -0.2526 | 0.2877 | 0.1667 | 1.6061 | 60.6132 | NaN | NaN |
| Station | b_s_jabeur | DA_cdftrain | -0.3047 | 0.2528 | 0.1318 | 1.6247 | 62.4704 | NaN | NaN |
| Station | b_s_jabeur | DA_v2 | -0.5154 | 0.2611 | 0.2649 | 2.1000 | 110.0040 | NaN | NaN |
| Station | b_a_loudah | OL_p1 | -2.2537 | 0.1591 | 0.3748 | 4.0803 | 308.0336 | NaN | NaN |
| Station | b_a_loudah | ENS_OL_2019 | -2.5349 | 0.1642 | 0.3954 | 4.3811 | 338.1063 | NaN | NaN |
| Station | b_a_loudah | DA_nocdf | -2.8018 | 0.1096 | 0.5037 | 4.6626 | 366.2622 | NaN | NaN |
| Station | b_a_loudah | DA_cdftrain | -3.0538 | 0.1149 | 0.3683 | 4.9052 | 390.5217 | NaN | NaN |
| Station | b_a_loudah | DA_v2 | -6.4895 | 0.1508 | 3.0234 | 8.1609 | 716.0861 | NaN | NaN |
| Aggregate | Mean_3_stations_all | OL_p1 | -0.9810 | 0.2712 | 0.3029 | 2.4717 | 147.1735 | NaN | NaN |
| Aggregate | Mean_3_stations_all | ENS_OL_2019 | -1.1453 | 0.2693 | 0.3363 | 2.6883 | 168.8299 | NaN | NaN |
| Aggregate | Mean_3_stations_all | DA_nocdf | -2.2780 | 0.2451 | 0.9279 | 3.9564 | 295.6445 | NaN | NaN |
| Aggregate | Mean_3_stations_all | DA_cdftrain | -1.6921 | 0.2116 | 0.4037 | 3.3770 | 237.6962 | NaN | NaN |
| Aggregate | Mean_3_stations_all | DA_v2 | -3.6036 | 0.2444 | 1.8194 | 5.2908 | 429.0825 | -1.9115 | FAIL |
| Aggregate | Mean_2_stations_no_AL | OL_p1 | -0.3447 | 0.3273 | 0.2669 | 1.6674 | 66.7434 | NaN | NaN |
| Aggregate | Mean_2_stations_no_AL | ENS_OL_2019 | -0.4505 | 0.3219 | 0.3068 | 1.8419 | 84.1917 | NaN | NaN |
| Aggregate | Mean_2_stations_no_AL | DA_nocdf | -2.0160 | 0.3129 | 1.1400 | 3.6034 | 260.3357 | NaN | NaN |
| Aggregate | Mean_2_stations_no_AL | DA_cdftrain | -1.0112 | 0.2599 | 0.4213 | 2.6128 | 161.2834 | NaN | NaN |
| Aggregate | Mean_2_stations_no_AL | DA_v2 | -2.1606 | 0.2912 | 1.2174 | 3.8558 | 285.5807 | -1.1494 | FAIL |

### 2.2 Année entière vs février–décembre 2019 (`reports/phase6/blocC_annual_vs_feb_dec_2019.csv`)

| station_id | run | N_days | KGE | delta_KGE_FebDec_minus_Annual | r | alpha | beta | PBIAS_pct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| b_l_chafia | OL_p1 | 334 | -0.7241 | -0.2012 | 0.3193 | 0.4251 | 2.4760 | 147.6003 |
| b_l_chafia | ENS_OL_2019 | 334 | -0.9538 | -0.2227 | 0.3091 | 0.4909 | 2.7552 | 175.5210 |
| b_l_chafia | DA_nocdf | 334 | -4.6654 | -0.8860 | 0.3825 | 2.1844 | 6.5057 | 550.5740 |
| b_l_chafia | DA_cdftrain | 334 | -2.1564 | -0.4387 | 0.2522 | 0.7313 | 4.0547 | 305.4748 |
| b_l_chafia | DA_v2 | 334 | -4.6939 | -0.8881 | 0.3642 | 2.2444 | 6.5198 | 551.9761 |
| b_s_jabeur | OL_p1 | 334 | -0.1657 | 7.394e-04 | 0.2688 | 0.0933 | 1.0462 | 4.6173 |
| b_s_jabeur | ENS_OL_2019 | 334 | -0.1680 | 0.0019 | 0.2641 | 0.1018 | 1.1264 | 12.6397 |
| b_s_jabeur | DA_nocdf | 334 | -0.2636 | -0.0110 | 0.2915 | 0.1647 | 1.6300 | 63.0012 |
| b_s_jabeur | DA_cdftrain | 334 | -0.3161 | -0.0114 | 0.2584 | 0.1283 | 1.6498 | 64.9796 |
| b_s_jabeur | DA_v2 | 334 | -0.5644 | -0.0490 | 0.2711 | 0.2553 | 2.1668 | 116.6834 |
| b_a_loudah | OL_p1 | 334 | -3.1988 | -0.9452 | 0.1706 | 0.3836 | 5.0697 | 406.9700 |
| b_a_loudah | ENS_OL_2019 | 334 | -3.5510 | -1.0160 | 0.1720 | 0.4046 | 5.4352 | 443.5216 |
| b_a_loudah | DA_nocdf | 334 | -3.9196 | -1.1178 | 0.1267 | 0.5144 | 5.8171 | 481.7081 |
| b_a_loudah | DA_cdftrain | 334 | -4.2530 | -1.1992 | 0.1521 | 0.3718 | 6.1459 | 514.5886 |
| b_a_loudah | DA_v2 | 334 | -8.8064 | -2.3168 | 0.1806 | 3.0741 | 10.5494 | 954.9410 |
| Mean_3_stations | OL_p1 | 334 | -1.3629 | -0.3819 | 0.2529 | 0.3007 | 2.8640 | 186.3959 |
| Mean_3_stations | ENS_OL_2019 | 334 | -1.5576 | -0.4123 | 0.2484 | 0.3325 | 3.1056 | 210.5608 |
| Mean_3_stations | DA_nocdf | 334 | -2.9496 | -0.6716 | 0.2669 | 0.9545 | 4.6509 | 365.0944 |
| Mean_3_stations | DA_cdftrain | 334 | -2.2418 | -0.5497 | 0.2209 | 0.4105 | 3.9501 | 295.0143 |
| Mean_3_stations | DA_v2 | 334 | -4.6882 | -1.0846 | 0.2720 | 1.8579 | 6.4120 | 541.2002 |
| Mean_2_stations_no_AL | OL_p1 | 334 | -0.4449 | -0.1002 | 0.2941 | 0.2592 | 1.7611 | 76.1088 |
| Mean_2_stations_no_AL | ENS_OL_2019 | 334 | -0.5609 | -0.1104 | 0.2866 | 0.2964 | 1.9408 | 94.0804 |
| Mean_2_stations_no_AL | DA_nocdf | 334 | -2.4645 | -0.4485 | 0.3370 | 1.1745 | 4.0679 | 306.7876 |
| Mean_2_stations_no_AL | DA_cdftrain | 334 | -1.2362 | -0.2250 | 0.2553 | 0.4298 | 2.8523 | 185.2272 |
| Mean_2_stations_no_AL | DA_v2 | 334 | -2.6291 | -0.4686 | 0.3177 | 1.2499 | 4.3433 | 334.3297 |

### 2.3 Régimes hydrologiques : hauts débits, bas débits et récessions

- Tables complètes : `reports/phase6/blocC_regime_highflow_2019.csv`, `reports/phase6/blocC_regime_lowflow_2019.csv`, `reports/phase6/blocC_regime_recession_summary_2019.csv`, `reports/phase6/blocC_regime_recession_segments_2019.csv`.

**Hauts débits (`Wet_ONDJFMAM` et `HighFlow_gt_P90`) :**

| station_id | regime | run | N_days | KGE | r | alpha | beta | Vobs_Mm3 | Vsim_Mm3 | PBIAS_pct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| b_l_chafia | Wet_ONDJFMAM | OL_p1 | 243 | -0.2747 | 0.3453 | 0.4506 | 1.9457 | 40.0459 | 77.9165 | 94.5680 |
| b_l_chafia | HighFlow_gt_P90 | OL_p1 | 37 | -0.4796 | -0.2579 | 0.3035 | 0.6508 | 22.8433 | 14.8665 | -34.9198 |
| b_l_chafia | Wet_ONDJFMAM | ENS_OL_2019 | 243 | -0.4304 | 0.3418 | 0.5252 | 2.1779 | 40.0459 | 87.2139 | 117.7850 |
| b_l_chafia | HighFlow_gt_P90 | ENS_OL_2019 | 37 | -0.4354 | -0.2557 | 0.3593 | 0.7301 | 22.8433 | 16.6786 | -26.9868 |
| b_l_chafia | Wet_ONDJFMAM | DA_nocdf | 243 | -3.3535 | 0.3106 | 2.2818 | 5.1030 | 40.0459 | 204.3540 | 410.2998 |
| b_l_chafia | HighFlow_gt_P90 | DA_nocdf | 37 | 0.1828 | 0.4161 | 1.3264 | 1.4694 | 22.8433 | 33.5669 | 46.9444 |
| b_l_chafia | Wet_ONDJFMAM | DA_cdftrain | 243 | -1.2317 | 0.2067 | 0.7283 | 3.0681 | 40.0459 | 122.8663 | 206.8139 |
| b_l_chafia | HighFlow_gt_P90 | DA_cdftrain | 37 | -0.3137 | -0.1405 | 0.3569 | 0.8920 | 22.8433 | 20.3759 | -10.8014 |
| b_l_chafia | Wet_ONDJFMAM | DA_v2 | 243 | -3.3440 | 0.2982 | 2.3757 | 5.0602 | 40.0459 | 202.6396 | 406.0185 |
| b_l_chafia | HighFlow_gt_P90 | DA_v2 | 37 | 0.1489 | 0.4135 | 1.4202 | 1.4515 | 22.8433 | 33.1576 | 45.1522 |
| b_s_jabeur | Wet_ONDJFMAM | OL_p1 | 243 | -0.1763 | 0.2603 | 0.0872 | 0.9414 | 58.7206 | 55.2775 | -5.8635 |
| b_s_jabeur | HighFlow_gt_P90 | OL_p1 | 37 | -0.6701 | -0.1082 | 0.0562 | 0.1814 | 55.5967 | 10.0826 | -81.8648 |
| b_s_jabeur | Wet_ONDJFMAM | ENS_OL_2019 | 243 | -0.1722 | 0.2546 | 0.0955 | 1.0190 | 58.7206 | 59.8386 | 1.9040 |
| b_s_jabeur | HighFlow_gt_P90 | ENS_OL_2019 | 37 | -0.6527 | -0.0962 | 0.0611 | 0.1948 | 55.5967 | 10.8300 | -80.5205 |
| b_s_jabeur | Wet_ONDJFMAM | DA_nocdf | 243 | -0.1818 | 0.2906 | 0.1623 | 1.4376 | 58.7206 | 84.4191 | 43.7642 |
| b_s_jabeur | HighFlow_gt_P90 | DA_nocdf | 37 | -0.4451 | 0.1475 | 0.0854 | 0.2753 | 55.5967 | 15.3067 | -72.4683 |
| b_s_jabeur | Wet_ONDJFMAM | DA_cdftrain | 243 | -0.1875 | 0.2834 | 0.1307 | 1.3754 | 58.7206 | 80.7642 | 37.5400 |
| b_s_jabeur | HighFlow_gt_P90 | DA_cdftrain | 37 | -0.5064 | 0.0691 | 0.0730 | 0.2628 | 55.5967 | 14.6102 | -73.7211 |
| b_s_jabeur | Wet_ONDJFMAM | DA_v2 | 243 | -0.3448 | 0.2709 | 0.2693 | 1.8619 | 58.7206 | 109.3335 | 86.1929 |
| b_s_jabeur | HighFlow_gt_P90 | DA_v2 | 37 | -0.3191 | 0.2404 | 0.1307 | 0.3618 | 55.5967 | 20.1158 | -63.8184 |
| b_a_loudah | Wet_ONDJFMAM | OL_p1 | 243 | -1.4765 | 0.0770 | 0.3243 | 3.1965 | 1.9559 | 6.2521 | 219.6483 |
| b_a_loudah | HighFlow_gt_P90 | OL_p1 | 37 | -0.3028 | -0.0034 | 0.1714 | 0.9396 | 1.0841 | 1.0186 | -6.0438 |
| b_a_loudah | Wet_ONDJFMAM | ENS_OL_2019 | 243 | -1.6806 | 0.0821 | 0.3403 | 3.4306 | 1.9559 | 6.7099 | 243.0561 |
| b_a_loudah | HighFlow_gt_P90 | ENS_OL_2019 | 37 | -0.3071 | -0.0161 | 0.1779 | 1.0118 | 1.0841 | 1.0970 | 1.1850 |
| b_a_loudah | Wet_ONDJFMAM | DA_nocdf | 243 | -1.9148 | 0.0241 | 0.4459 | 3.6901 | 1.9559 | 7.2176 | 269.0134 |
| b_a_loudah | HighFlow_gt_P90 | DA_nocdf | 37 | -0.2969 | -0.0093 | 0.1858 | 1.0186 | 1.0841 | 1.1043 | 1.8634 |
| b_a_loudah | Wet_ONDJFMAM | DA_cdftrain | 243 | -1.9389 | 0.0482 | 0.3405 | 3.7012 | 1.9559 | 7.2393 | 270.1210 |
| b_a_loudah | HighFlow_gt_P90 | DA_cdftrain | 37 | -0.2464 | 0.0456 | 0.1990 | 1.0316 | 1.0841 | 1.1184 | 3.1576 |
| b_a_loudah | Wet_ONDJFMAM | DA_v2 | 243 | -5.2169 | 0.1159 | 3.0018 | 6.8190 | 1.9559 | 13.3375 | 581.9023 |
| b_a_loudah | HighFlow_gt_P90 | DA_v2 | 37 | 0.0631 | 0.4280 | 1.2303 | 1.7054 | 1.0841 | 1.8489 | 70.5355 |

**Bas débits (`JJA` et `Annual`) :**

| station_id | period | run | Qobs_mean_m3s | Qsim_mean_m3s | Vobs_Mm3 | Vsim_Mm3 | PBIAS_pct | days_eq0_obs | days_eq0_sim | days_le0p01_obs | days_le0p01_sim |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| b_l_chafia | Annual | OL_p1 | 1.4510 | 3.3031 | 45.7590 | 104.1678 | 127.6444 | 0 | 0 | 0 | 0 |
| b_l_chafia | JJA | OL_p1 | 0.0944 | 2.4651 | 0.7502 | 19.5945 | 2511.8668 | 0 | 0 | 0 | 0 |
| b_l_chafia | Annual | ENS_OL_2019 | 1.4510 | 3.6863 | 45.7590 | 116.2524 | 154.0536 | 0 | 0 | 0 | 0 |
| b_l_chafia | JJA | ENS_OL_2019 | 0.0944 | 2.7475 | 0.7502 | 21.8390 | 2811.0494 | 0 | 0 | 0 | 0 |
| b_l_chafia | Annual | DA_nocdf | 1.4510 | 8.1265 | 45.7590 | 256.2770 | 460.0582 | 0 | 0 | 0 | 0 |
| b_l_chafia | JJA | DA_nocdf | 0.0944 | 5.0456 | 0.7502 | 40.1065 | 5246.0325 | 0 | 0 | 0 | 0 |
| b_l_chafia | Annual | DA_cdftrain | 1.4510 | 5.2250 | 45.7590 | 164.7765 | 260.0965 | 0 | 0 | 0 | 0 |
| b_l_chafia | JJA | DA_cdftrain | 0.0944 | 4.0738 | 0.7502 | 32.3817 | 4216.3435 | 0 | 0 | 0 | 0 |
| b_l_chafia | Annual | DA_v2 | 1.4510 | 8.1424 | 45.7590 | 256.7800 | 461.1574 | 0 | 0 | 0 | 0 |
| b_l_chafia | JJA | DA_v2 | 0.0944 | 5.3534 | 0.7502 | 42.5533 | 5572.1774 | 0 | 0 | 0 | 0 |
| b_s_jabeur | Annual | OL_p1 | 2.2514 | 2.3829 | 70.9987 | 75.1467 | 5.8424 | 98 | 0 | 126 | 0 |
| b_s_jabeur | JJA | OL_p1 | 3.043e-04 | 1.8403 | 0.0024 | 14.6281 | 604567.3719 | 82 | 0 | 92 | 0 |
| b_s_jabeur | Annual | ENS_OL_2019 | 2.2514 | 2.5740 | 70.9987 | 81.1727 | 14.3298 | 98 | 0 | 126 | 0 |
| b_s_jabeur | JJA | ENS_OL_2019 | 3.043e-04 | 1.9827 | 0.0024 | 15.7604 | 651373.1514 | 82 | 0 | 92 | 0 |
| b_s_jabeur | Annual | DA_nocdf | 2.2514 | 3.6160 | 70.9987 | 114.0332 | 60.6132 | 98 | 0 | 126 | 0 |
| b_s_jabeur | JJA | DA_nocdf | 3.043e-04 | 2.8046 | 0.0024 | 22.2930 | 921403.6563 | 82 | 0 | 92 | 0 |
| b_s_jabeur | Annual | DA_cdftrain | 2.2514 | 3.6578 | 70.9987 | 115.3519 | 62.4704 | 98 | 0 | 126 | 0 |
| b_s_jabeur | JJA | DA_cdftrain | 3.043e-04 | 3.3888 | 0.0024 | 26.9368 | 1113357.9582 | 82 | 0 | 92 | 0 |
| b_s_jabeur | Annual | DA_v2 | 2.2514 | 4.7279 | 70.9987 | 149.1001 | 110.0040 | 98 | 0 | 126 | 0 |
| b_s_jabeur | JJA | DA_v2 | 3.043e-04 | 3.8831 | 0.0024 | 30.8664 | 1275791.6744 | 82 | 0 | 92 | 0 |
| b_a_loudah | Annual | OL_p1 | 0.0659 | 0.2689 | 2.0784 | 8.4804 | 308.0336 | 0 | 0 | 0 | 0 |
| b_a_loudah | JJA | OL_p1 | 0.0113 | 0.2079 | 0.0899 | 1.6528 | 1737.6195 | 0 | 0 | 0 | 0 |
| b_a_loudah | Annual | ENS_OL_2019 | 0.0659 | 0.2887 | 2.0784 | 9.1054 | 338.1063 | 0 | 0 | 0 | 0 |
| b_a_loudah | JJA | ENS_OL_2019 | 0.0113 | 0.2243 | 0.0899 | 1.7831 | 1882.5150 | 0 | 0 | 0 | 0 |
| b_a_loudah | Annual | DA_nocdf | 0.0659 | 0.3073 | 2.0784 | 9.6906 | 366.2622 | 0 | 0 | 0 | 0 |
| b_a_loudah | JJA | DA_nocdf | 0.0113 | 0.2324 | 0.0899 | 1.8472 | 1953.7740 | 0 | 0 | 0 | 0 |
| b_a_loudah | Annual | DA_cdftrain | 0.0659 | 0.3233 | 2.0784 | 10.1948 | 390.5217 | 0 | 0 | 0 | 0 |
| b_a_loudah | JJA | DA_cdftrain | 0.0113 | 0.2812 | 0.0899 | 2.2355 | 2385.4716 | 0 | 0 | 0 | 0 |
| b_a_loudah | Annual | DA_v2 | 0.0659 | 0.5378 | 2.0784 | 16.9611 | 716.0861 | 0 | 0 | 0 | 0 |
| b_a_loudah | JJA | DA_v2 | 0.0113 | 0.3452 | 0.0899 | 2.7441 | 2950.9039 | 0 | 0 | 0 | 0 |

**Récessions appariées (`reports/phase6/blocC_regime_recession_summary_2019.csv`) :**

| station_id | run | N_obs_segs | N_valid_R2ge070 | N_non_receding_rising | tau_obs_med_paired_R2ge070_d | tau_sim_med_paired_R2ge070_d | bn_slope_obs | bn_slope_sim |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| b_l_chafia | OL_p1 | 10 | 7 | 0 | 9.6636 | 17.6000 | 1.2490 | 4.1926 |
| b_l_chafia | ENS_OL_2019 | 10 | 9 | 0 | 9.6636 | 18.9189 | 1.2490 | 3.9542 |
| b_l_chafia | DA_nocdf | 10 | 7 | 3 | 15.2326 | 50.8975 | 1.2490 | 2.5493 |
| b_l_chafia | DA_cdftrain | 10 | 8 | 0 | 12.4481 | 41.8243 | 1.2490 | 3.0311 |
| b_l_chafia | DA_v2 | 10 | 7 | 3 | 15.2326 | 42.8107 | 1.2490 | 2.5638 |
| b_s_jabeur | OL_p1 | 10 | 7 | 1 | 2.4883 | 17.3251 | 1.3272 | 4.0851 |
| b_s_jabeur | ENS_OL_2019 | 10 | 8 | 2 | 2.1844 | 19.4431 | 1.3272 | 4.1205 |
| b_s_jabeur | DA_nocdf | 10 | 6 | 3 | 1.7724 | 29.8298 | 1.3272 | 3.0136 |
| b_s_jabeur | DA_cdftrain | 10 | 7 | 2 | 1.8805 | 28.3414 | 1.3272 | 2.9597 |
| b_s_jabeur | DA_v2 | 10 | 5 | 4 | 1.6643 | 23.8623 | 1.3272 | 2.1584 |
| b_a_loudah | OL_p1 | 0 | 0 | 0 | NaN | NaN | 1.9618 | 6.0156 |
| b_a_loudah | ENS_OL_2019 | 0 | 0 | 0 | NaN | NaN | 1.9618 | 5.7771 |
| b_a_loudah | DA_nocdf | 0 | 0 | 0 | NaN | NaN | 1.9618 | 5.5382 |
| b_a_loudah | DA_cdftrain | 0 | 0 | 0 | NaN | NaN | 1.9618 | 5.7865 |
| b_a_loudah | DA_v2 | 0 | 0 | 0 | NaN | NaN | 1.9618 | 4.1790 |

### 2.4 Contrôles de dates, zéros et figure F19 (`reports/phase6/blocC_figure_controls_2019.csv`)

| station_id | N_common_valid_days | N_obs_missing_days | phase4_missing_csv_sum | N_days_Qobs_eq_0 | N_days_Qsim_eq0_OL_p1 | F19_obs_days_masked_on_log | F19_log_offset_used | F19_ymin_log_m3s | F19_ymax_log_m3s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| b_l_chafia | 365 | 0 | 0 | 0 | 0 | 0 | none | 0.0350 | 57.1011 |
| b_s_jabeur | 365 | 0 | 0 | 98 | 0 | 98 | none | 5.000e-04 | 148.4800 |
| b_a_loudah | 365 | 0 | 0 | 0 | 0 | 0 | none | 0.0055 | 6.7879 |

## 3. Bloc B — Origine des incréments positifs sur le Bouregreg (2019)

- **Précautions méthodologiques obligatoires :** un incrément positif ne prouve pas une erreur humide de SMAP ; `W_app = R_DA - R_ENS_OL` est une estimation indirecte supposant une non-fermeture identique entre runs ; MSWEP n'est pas une vérité indépendante.
- **Assertion :** `45/45` contrôles validés (`max_diff = 1.705e-13 < 1e-06`, source : `reports/phase6/blocB_reproduction_check.csv`).
- **Limitation documentée :** aucune coordonnée géographique de la retenue SMBA ne figure dans ce dépôt ni dans `NoahMP_Morocco` (`smba_dam_coords_in_repo_or_p1 = not_found` dans `reports/phase6/blocB_basin_factors_static_flags.csv`).
- **Figures en anglais :** `figures/phase6/en/F_phase6_B1_bouregreg_annual_budget_stacked_en.png` et `figures/phase6/en/F_phase6_B2_bouregreg_diagnostic_timeseries_en.png`.

### 3.1 Décomposition annuelle des écarts à `ENS_OL_2019` (`reports/phase6/blocB_budget_delta_vs_ensol.csv`)

| zone | run | W_app_mm | delta_vs_ENS_OL_ET_mm | delta_vs_ENS_OL_Qs_mm | delta_vs_ENS_OL_Qsb_mm | delta_vs_ENS_OL_dS_L1_mm | delta_vs_ENS_OL_dS_L2_mm | delta_vs_ENS_OL_dS_L3_mm | delta_vs_ENS_OL_dS_L4_mm | delta_vs_ENS_OL_dS_wa_mm |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| b_l_chafia | OL_p1 | -76.53 | -75.18 | -0.43 | -3.22 | -0.02 | 0.08 | 0.03 | 0.09 | 1.73 |
| b_l_chafia | ENS_OL_2019 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| b_l_chafia | DA_nocdf | 214.67 | 8.27 | 2.61 | 43.15 | 5.08 | 12.46 | 65.79 | 33.84 | 43.47 |
| b_l_chafia | DA_cdftrain | 86.40 | 9.00 | 0.81 | 14.38 | 3.30 | 6.95 | 38.21 | 3.32 | 10.43 |
| b_l_chafia | DA_v2 | 288.51 | 58.28 | 2.50 | 43.57 | 6.25 | 16.15 | 75.45 | 38.32 | 47.97 |
| b_s_jabeur | OL_p1 | -72.98 | -71.69 | -0.27 | -1.67 | -0.00 | -0.04 | -0.40 | 0.04 | 0.48 |
| b_s_jabeur | ENS_OL_2019 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| b_s_jabeur | DA_nocdf | 40.07 | -46.20 | 0.64 | 11.05 | 3.10 | 8.16 | 44.75 | 5.83 | 12.73 |
| b_s_jabeur | DA_cdftrain | 79.85 | 13.36 | 0.53 | 10.93 | 2.89 | 6.40 | 35.09 | 1.33 | 9.31 |
| b_s_jabeur | DA_v2 | 225.21 | 53.23 | 1.21 | 22.49 | 5.65 | 15.08 | 75.62 | 24.01 | 27.93 |
| b_a_loudah | OL_p1 | -79.77 | -79.11 | -0.13 | -0.77 | 0.09 | -0.02 | -0.48 | 0.07 | 0.20 |
| b_a_loudah | ENS_OL_2019 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| b_a_loudah | DA_nocdf | 18.69 | -43.30 | 0.03 | 1.37 | 2.07 | 5.53 | 41.72 | 5.59 | 5.67 |
| b_a_loudah | DA_cdftrain | 78.25 | 20.20 | 0.07 | 1.80 | 3.02 | 6.44 | 36.61 | 3.72 | 6.39 |
| b_a_loudah | DA_v2 | 254.31 | 83.38 | 0.55 | 13.26 | 5.49 | 15.58 | 78.24 | 25.16 | 32.65 |

### 3.2 Séries saisonnières d'humidité sur support comparable (`reports/phase6/blocB_sm_series_monthly_seasonal.csv`)

| basin | period | n_obs | smap_raw_mean | smap_cdftrain_mean | smap_v2_mean | ol_p1_mean | ens_ol_mean | d_raw_minus_ol | d_v2_minus_ol |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| b_l_chafia | DJF | 13281 | 0.2326 | 0.2232 | 0.2463 | 0.2078 | 0.2072 | 0.0249 | 0.0385 |
| b_l_chafia | MAM | 14430 | 0.1381 | 0.1803 | 0.1774 | 0.1770 | 0.1771 | -0.0390 | 4.153e-04 |
| b_l_chafia | JJA | 8987 | 0.0837 | 0.0957 | 0.0880 | 0.0882 | 0.0906 | -0.0045 | -2.294e-04 |
| b_l_chafia | SON | 13494 | 0.1510 | 0.1614 | 0.1773 | 0.1471 | 0.1476 | 0.0038 | 0.0302 |
| b_l_chafia | Annuel_2019 | 50192 | 0.1569 | 0.1714 | 0.1796 | 0.1612 | 0.1617 | -0.0044 | 0.0184 |
| b_s_jabeur | DJF | 12284 | 0.1994 | 0.2085 | 0.2303 | 0.1851 | 0.1849 | 0.0143 | 0.0452 |
| b_s_jabeur | MAM | 13180 | 0.1222 | 0.1681 | 0.1711 | 0.1704 | 0.1704 | -0.0482 | 7.320e-04 |
| b_s_jabeur | JJA | 8161 | 0.0835 | 0.0941 | 0.0874 | 0.0833 | 0.0858 | 1.996e-04 | 0.0041 |
| b_s_jabeur | SON | 11846 | 0.1352 | 0.1544 | 0.1703 | 0.1410 | 0.1417 | -0.0058 | 0.0293 |
| b_s_jabeur | Annuel_2019 | 45471 | 0.1395 | 0.1621 | 0.1718 | 0.1511 | 0.1516 | -0.0116 | 0.0208 |
| b_a_loudah | DJF | 3153 | 0.1990 | 0.2227 | 0.2465 | 0.1944 | 0.1941 | 0.0046 | 0.0520 |
| b_a_loudah | MAM | 3179 | 0.1051 | 0.1706 | 0.1724 | 0.1695 | 0.1694 | -0.0644 | 0.0029 |
| b_a_loudah | JJA | 1913 | 0.0667 | 0.1013 | 0.0947 | 0.0990 | 0.1011 | -0.0323 | -0.0043 |
| b_a_loudah | SON | 2928 | 0.1245 | 0.1570 | 0.1782 | 0.1563 | 0.1567 | -0.0318 | 0.0219 |
| b_a_loudah | Annuel_2019 | 11173 | 0.1301 | 0.1698 | 0.1816 | 0.1610 | 0.1614 | -0.0309 | 0.0205 |

### 3.3 Innovations, incréments proposés et pluies annuels par bassin (`blocB_enkf_innov_incr_monthly.csv`, `blocB_precip_imerg_mswep_monthly.csv`)

| basin | run | n_cycles | innov_wmean_m3m3 | ninnov_wmean | pct_innov_pos | W_prop_net_mm | W_prop_pos_mm | W_prop_neg_mm | W_app_mm |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| b_l_chafia | DA_nocdf | 860 | 0.006 | 0.128 | 51.622 | 173.231 | 426.078 | -252.847 | 214.672 |
| b_s_jabeur | DA_nocdf | 860 | 0.002 | 0.036 | 47.751 | 2.828 | 265.743 | -262.915 | 40.072 |
| b_a_loudah | DA_nocdf | 860 | 6.293e-05 | 0.011 | 44.284 | 5.340 | 220.457 | -215.117 | 18.689 |
| b_l_chafia | DA_cdftrain | 862 | 0.004 | 0.058 | 57.120 | 36.072 | 256.079 | -220.007 | 86.401 |
| b_s_jabeur | DA_cdftrain | 862 | 0.004 | 0.064 | 56.678 | 13.439 | 224.645 | -211.206 | 79.847 |
| b_a_loudah | DA_cdftrain | 862 | 0.003 | 0.049 | 56.180 | 30.197 | 223.122 | -192.925 | 78.253 |
| b_l_chafia | DA_v2 | 859 | 0.010 | 0.177 | 57.100 | 267.645 | 476.413 | -208.768 | 288.505 |
| b_s_jabeur | DA_v2 | 859 | 0.008 | 0.149 | 56.228 | 176.778 | 377.745 | -200.966 | 225.211 |
| b_a_loudah | DA_v2 | 859 | 0.008 | 0.144 | 53.499 | 180.668 | 380.824 | -200.155 | 254.313 |

| basin | period | P_IMERG_OL_p1_mm | P_IMERG_ENS_OL_mm | P_MSWEP_mm | Diff_IMERG_ENS_minus_MSWEP_mm | Ratio_IMERG_to_MSWEP |
| --- | --- | --- | --- | --- | --- | --- |
| b_l_chafia | DJF | 96.55 | 96.69 | 130.10 | -33.41 | 0.74 |
| b_l_chafia | MAM | 86.28 | 86.40 | 121.77 | -35.38 | 0.71 |
| b_l_chafia | JJA | 7.34 | 7.35 | 16.27 | -8.92 | 0.45 |
| b_l_chafia | SON | 67.22 | 67.33 | 101.31 | -33.98 | 0.66 |
| b_l_chafia | Annuel_2019 | 257.39 | 257.76 | 369.46 | -111.69 | 0.70 |
| b_s_jabeur | DJF | 68.93 | 69.03 | 124.01 | -54.98 | 0.56 |
| b_s_jabeur | MAM | 98.00 | 98.15 | 141.05 | -42.90 | 0.70 |
| b_s_jabeur | JJA | 8.66 | 8.68 | 19.41 | -10.73 | 0.45 |
| b_s_jabeur | SON | 63.41 | 63.70 | 92.31 | -28.60 | 0.69 |
| b_s_jabeur | Annuel_2019 | 238.99 | 239.56 | 376.77 | -137.21 | 0.64 |
| b_a_loudah | DJF | 58.96 | 59.08 | 94.82 | -35.73 | 0.62 |
| b_a_loudah | MAM | 57.24 | 57.31 | 95.15 | -37.84 | 0.60 |
| b_a_loudah | JJA | 3.82 | 3.84 | 5.83 | -2.00 | 0.66 |
| b_a_loudah | SON | 53.18 | 53.35 | 73.34 | -19.99 | 0.73 |
| b_a_loudah | Annuel_2019 | 173.20 | 173.58 | 269.14 | -95.56 | 0.64 |

### 3.4 Classement décroissant des 5 premiers mois portant `W_prop_pos` de `DA_v2` (`reports/phase6/blocB_dav2_pos_incr_ranking_monthly.csv`)

| basin | rank_by_W_pos | month | W_prop_pos_mm | share_W_pos_pct | cum_share_W_pos_pct | W_prop_net_mm | cum_share_W_net_pct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| b_l_chafia | 1 | 2019-12 | 118.39 | 24.85 | 24.85 | 87.54 | 32.71 |
| b_l_chafia | 2 | 2019-11 | 113.19 | 23.76 | 48.61 | 97.41 | 69.10 |
| b_l_chafia | 3 | 2019-02 | 57.98 | 12.17 | 60.78 | 11.91 | 73.55 |
| b_l_chafia | 4 | 2019-01 | 53.92 | 11.32 | 72.10 | 38.94 | 88.10 |
| b_l_chafia | 5 | 2019-04 | 50.51 | 10.60 | 82.70 | 19.18 | 95.27 |
| b_s_jabeur | 1 | 2019-12 | 92.55 | 24.50 | 24.50 | 75.20 | 42.54 |
| b_s_jabeur | 2 | 2019-11 | 80.73 | 21.37 | 45.87 | 68.44 | 81.26 |
| b_s_jabeur | 3 | 2019-01 | 49.89 | 13.21 | 59.08 | 36.97 | 102.17 |
| b_s_jabeur | 4 | 2019-02 | 39.73 | 10.52 | 69.60 | -1.09 | 101.55 |
| b_s_jabeur | 5 | 2019-03 | 32.03 | 8.48 | 78.08 | 13.36 | 109.11 |
| b_a_loudah | 1 | 2019-12 | 108.96 | 28.61 | 28.61 | 76.57 | 42.38 |
| b_a_loudah | 2 | 2019-11 | 79.01 | 20.75 | 49.36 | 62.20 | 76.81 |
| b_a_loudah | 3 | 2019-01 | 53.14 | 13.95 | 63.31 | 34.67 | 96.00 |
| b_a_loudah | 4 | 2019-02 | 48.01 | 12.61 | 75.92 | 24.08 | 109.32 |
| b_a_loudah | 5 | 2019-04 | 39.07 | 10.26 | 86.18 | -2.46 | 107.97 |

### 3.5 Facteurs statiques, eau libre, `surface_flag` et SHAP `context_representation` (`blocB_basin_factors_static_flags.csv`, `blocB_basin_shap_context_rep.csv`)

| basin | n_lis_cells_weight_gt0 | static_water_body_frac_wmean | landcover_frac_17_water_wmean | pct_obs_surface_flag_nonzero | soil_wlt_wmean | soil_sat_wmean | smba_dam_coords_in_repo_or_p1 | top_soil_textures_weighted |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| b_l_chafia | 180 | 4.279e-04 | 0.0000 | 0.0000 | 0.0761 | 0.4163 | not_found | class_7(SANDY CLAY LOAM)=0.7609; class_6(LOAM)=0.0975; class_12(CLAY)=0.0743; class_9(CLAY LOAM)=0.0674 |
| b_s_jabeur | 170 | 2.478e-05 | 0.0000 | 0.0000 | 0.0716 | 0.4072 | not_found | class_7(SANDY CLAY LOAM)=0.9412; class_12(CLAY)=0.0380; class_6(LOAM)=0.0208 |
| b_a_loudah | 41 | 9.473e-05 | 0.0000 | 0.0000 | 0.0837 | 0.4257 | not_found | class_7(SANDY CLAY LOAM)=0.6485; class_9(CLAY LOAM)=0.2742; class_12(CLAY)=0.0774 |

| basin | period | phi_context_rep_wmean | phi_ssm_lag1_wmean | phi_ssm_rel_wilt_ref_lag1_wmean | phi_doy_sin_wmean | phi_doy_cos_wmean | smap_v2_minus_raw_wmean |
| --- | --- | --- | --- | --- | --- | --- | --- |
| b_l_chafia | DJF | -0.0224 | -0.0195 | -0.0027 | -0.0015 | 0.0012 | 0.0137 |
| b_l_chafia | MAM | -0.0278 | -0.0166 | -0.0028 | -0.0078 | -6.520e-04 | 0.0394 |
| b_l_chafia | JJA | 0.0311 | 0.0246 | 0.0040 | 0.0015 | 9.992e-04 | 0.0043 |
| b_l_chafia | SON | 0.0011 | -0.0029 | -0.0011 | 0.0067 | -0.0017 | 0.0264 |
| b_l_chafia | Annuel_2019 | -0.0081 | -0.0063 | -0.0011 | -5.787e-04 | -1.208e-04 | 0.0228 |
| b_s_jabeur | DJF | -0.0236 | -0.0179 | -0.0037 | -0.0021 | 1.106e-04 | 0.0309 |
| b_s_jabeur | MAM | -0.0256 | -0.0149 | -0.0027 | -0.0077 | -3.381e-04 | 0.0489 |
| b_s_jabeur | JJA | 0.0366 | 0.0293 | 0.0044 | 0.0015 | 0.0014 | 0.0039 |
| b_s_jabeur | SON | 0.0011 | -0.0021 | -0.0015 | 0.0062 | -0.0015 | 0.0350 |
| b_s_jabeur | Annuel_2019 | -0.0069 | -0.0044 | -0.0014 | -8.737e-04 | -2.079e-04 | 0.0324 |
| b_a_loudah | DJF | -0.0264 | -0.0214 | -0.0040 | -0.0013 | 3.549e-04 | 0.0475 |
| b_a_loudah | MAM | -0.0289 | -0.0181 | -0.0028 | -0.0074 | -6.408e-04 | 0.0673 |
| b_a_loudah | JJA | 0.0243 | 0.0189 | 0.0036 | 0.0012 | 6.308e-04 | 0.0281 |
| b_a_loudah | SON | -0.0058 | -0.0085 | -0.0017 | 0.0063 | -0.0018 | 0.0533 |
| b_a_loudah | Annuel_2019 | -0.0130 | -0.0102 | -0.0018 | -5.471e-04 | -4.631e-04 | 0.0514 |

## 4. Bloc E — Calibrage du filtre EnKF (2019)

- **Assertion :** `39/39` contrôles validés (`max_diff = 1.110e-16 < 1e-06`, source : `reports/phase6/blocE_reproduction_check.csv`).
- **Rappel Fortran (`docs/phase5_ninnov_audit.md`) :** `forecast_sigma_01` stocke la variance de prévision $\mathrm{Var}_{\mathrm{ens}}(H(x^f))$.
- **Tables complètes :** `reports/phase6/blocE_filter_calibration_domain_basins.csv`, `reports/phase6/blocE_pixel_undefined_sigma_summary.csv`.

### 4.1 Domaine et bassins du Bouregreg (`reports/phase6/blocE_filter_calibration_domain_basins.csv`, agrégation `pooled_unweighted`)

| run | zone | period | n_obs | innov_mean | innov_var | mean_forecast_var | ninnov_std | sigma_obs_impl | sigma_obs_prescribed | is_sigma_impl_defined |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DA_nocdf | Domain | DJF | 374342 | -0.00865 | 0.00149 | 0.00250 | 0.64902 | NaN | 0.04000 | FAIL |
| DA_nocdf | b_l_chafia | DJF | 9188 | 0.01128 | 0.00149 | 0.00224 | 0.71071 | NaN | 0.04000 | FAIL |
| DA_nocdf | b_s_jabeur | DJF | 8820 | 0.00653 | 0.00155 | 0.00254 | 0.66878 | NaN | 0.04000 | FAIL |
| DA_nocdf | b_a_loudah | DJF | 2179 | 0.00523 | 0.00207 | 0.00280 | 0.73410 | NaN | 0.04000 | FAIL |
| DA_nocdf | Domain | MAM | 386642 | -0.01185 | 0.00181 | 0.00227 | 0.73800 | NaN | 0.04000 | FAIL |
| DA_nocdf | b_l_chafia | MAM | 7656 | -0.00572 | 0.00143 | 0.00243 | 0.64820 | NaN | 0.04000 | FAIL |
| DA_nocdf | b_s_jabeur | MAM | 6768 | -0.00970 | 0.00167 | 0.00242 | 0.68745 | NaN | 0.04000 | FAIL |
| DA_nocdf | b_a_loudah | MAM | 1051 | -0.01274 | 0.00153 | 0.00265 | 0.63322 | NaN | 0.04000 | FAIL |
| DA_nocdf | Domain | JJA | 226191 | 0.00443 | 6.166e-04 | 0.00209 | 0.42385 | NaN | 0.04000 | FAIL |
| DA_nocdf | b_l_chafia | JJA | 3211 | 0.00331 | 2.750e-04 | 0.00218 | 0.27231 | NaN | 0.04000 | FAIL |
| DA_nocdf | b_s_jabeur | JJA | 2414 | 0.00520 | 2.569e-04 | 0.00210 | 0.26927 | NaN | 0.04000 | FAIL |
| DA_nocdf | b_a_loudah | JJA | 44 | 0.00912 | 9.764e-05 | 0.00214 | 0.15930 | NaN | 0.04000 | FAIL |
| DA_nocdf | Domain | SON | 423618 | -0.00436 | 0.00127 | 0.00234 | 0.60169 | NaN | 0.04000 | FAIL |
| DA_nocdf | b_l_chafia | SON | 7780 | 0.01056 | 0.00167 | 0.00222 | 0.70615 | NaN | 0.04000 | FAIL |
| DA_nocdf | b_s_jabeur | SON | 7428 | 0.00315 | 0.00125 | 0.00231 | 0.58380 | NaN | 0.04000 | FAIL |
| DA_nocdf | b_a_loudah | SON | 1161 | 9.470e-04 | 0.00191 | 0.00248 | 0.70137 | NaN | 0.04000 | FAIL |
| DA_nocdf | Domain | Annuel_2019 | 1410793 | -0.00614 | 0.00140 | 0.00232 | 0.63837 | NaN | 0.04000 | FAIL |
| DA_nocdf | b_l_chafia | Annuel_2019 | 27835 | 0.00548 | 0.00144 | 0.00228 | 0.66955 | NaN | 0.04000 | FAIL |
| DA_nocdf | b_s_jabeur | Annuel_2019 | 25430 | 0.00110 | 0.00142 | 0.00240 | 0.63379 | NaN | 0.04000 | FAIL |
| DA_nocdf | b_a_loudah | Annuel_2019 | 4435 | -1.110e-04 | 0.00193 | 0.00268 | 0.71011 | NaN | 0.04000 | FAIL |
| DA_cdftrain | Domain | DJF | 574764 | 0.00323 | 8.235e-04 | 0.00252 | 0.45256 | NaN | 0.04000 | FAIL |
| DA_cdftrain | b_l_chafia | DJF | 9671 | 0.00504 | 4.315e-04 | 0.00242 | 0.34747 | NaN | 0.04000 | FAIL |
| DA_cdftrain | b_s_jabeur | DJF | 8985 | 0.00574 | 4.540e-04 | 0.00257 | 0.33853 | NaN | 0.04000 | FAIL |
| DA_cdftrain | b_a_loudah | DJF | 2273 | 0.00734 | 6.798e-04 | 0.00273 | 0.40584 | NaN | 0.04000 | FAIL |
| DA_cdftrain | Domain | MAM | 652606 | 0.00235 | 9.189e-04 | 0.00241 | 0.50520 | NaN | 0.04000 | FAIL |
| DA_cdftrain | b_l_chafia | MAM | 10285 | 0.00182 | 5.826e-04 | 0.00247 | 0.39368 | NaN | 0.04000 | FAIL |
| DA_cdftrain | b_s_jabeur | MAM | 9773 | 2.482e-04 | 7.061e-04 | 0.00246 | 0.43734 | NaN | 0.04000 | FAIL |
| DA_cdftrain | b_a_loudah | MAM | 2378 | -2.051e-04 | 7.663e-04 | 0.00264 | 0.43940 | NaN | 0.04000 | FAIL |
| DA_cdftrain | Domain | JJA | 205302 | 0.00228 | 8.712e-04 | 0.00246 | 0.49372 | NaN | 0.04000 | FAIL |
| DA_cdftrain | b_l_chafia | JJA | 2770 | 0.00194 | 3.505e-04 | 0.00253 | 0.29586 | NaN | 0.04000 | FAIL |
| DA_cdftrain | b_s_jabeur | JJA | 3038 | 0.00253 | 3.466e-04 | 0.00242 | 0.29703 | NaN | 0.04000 | FAIL |
| DA_cdftrain | b_a_loudah | JJA | 458 | -2.406e-04 | 3.069e-04 | 0.00311 | 0.26353 | NaN | 0.04000 | FAIL |
| DA_cdftrain | Domain | SON | 596086 | 0.00533 | 9.663e-04 | 0.00251 | 0.49454 | NaN | 0.04000 | FAIL |
| DA_cdftrain | b_l_chafia | SON | 8925 | 0.00633 | 6.884e-04 | 0.00236 | 0.43056 | NaN | 0.04000 | FAIL |
| DA_cdftrain | b_s_jabeur | SON | 7734 | 0.00668 | 7.264e-04 | 0.00242 | 0.42930 | NaN | 0.04000 | FAIL |
| DA_cdftrain | b_a_loudah | SON | 1582 | 0.00707 | 9.641e-04 | 0.00257 | 0.49118 | NaN | 0.04000 | FAIL |
| DA_cdftrain | Domain | Annuel_2019 | 2028758 | 0.00347 | 9.026e-04 | 0.00248 | 0.48699 | NaN | 0.04000 | FAIL |
| DA_cdftrain | b_l_chafia | Annuel_2019 | 31651 | 0.00409 | 5.497e-04 | 0.00243 | 0.38502 | NaN | 0.04000 | FAIL |
| DA_cdftrain | b_s_jabeur | Annuel_2019 | 29530 | 0.00384 | 6.053e-04 | 0.00248 | 0.39718 | NaN | 0.04000 | FAIL |
| DA_cdftrain | b_a_loudah | Annuel_2019 | 6691 | 0.00407 | 7.655e-04 | 0.00269 | 0.43534 | NaN | 0.04000 | FAIL |
| DA_v2 | Domain | DJF | 568604 | 0.00123 | 8.324e-04 | 0.00257 | 0.47829 | NaN | 0.04000 | FAIL |
| DA_v2 | b_l_chafia | DJF | 9486 | 0.01154 | 0.00113 | 0.00221 | 0.61997 | NaN | 0.04000 | FAIL |
| DA_v2 | b_s_jabeur | DJF | 8872 | 0.01195 | 0.00124 | 0.00236 | 0.61136 | NaN | 0.04000 | FAIL |
| DA_v2 | b_a_loudah | DJF | 2242 | 0.01326 | 0.00166 | 0.00254 | 0.68925 | NaN | 0.04000 | FAIL |
| DA_v2 | Domain | MAM | 668536 | 0.00198 | 8.410e-04 | 0.00242 | 0.50169 | NaN | 0.04000 | FAIL |
| DA_v2 | b_l_chafia | MAM | 9590 | 0.00217 | 8.893e-04 | 0.00248 | 0.51605 | NaN | 0.04000 | FAIL |
| DA_v2 | b_s_jabeur | MAM | 9352 | 0.00155 | 8.001e-04 | 0.00248 | 0.47847 | NaN | 0.04000 | FAIL |
| DA_v2 | b_a_loudah | MAM | 2164 | 0.00101 | 8.601e-04 | 0.00263 | 0.47974 | NaN | 0.04000 | FAIL |
| DA_v2 | Domain | JJA | 204280 | 9.973e-04 | 4.665e-04 | 0.00239 | 0.34921 | NaN | 0.04000 | FAIL |
| DA_v2 | b_l_chafia | JJA | 1695 | 0.00298 | 2.456e-04 | 0.00234 | 0.24939 | NaN | 0.04000 | FAIL |
| DA_v2 | b_s_jabeur | JJA | 1874 | 0.00238 | 2.504e-04 | 0.00232 | 0.25479 | NaN | 0.04000 | FAIL |
| DA_v2 | b_a_loudah | JJA | 230 | 0.00437 | 2.233e-04 | 0.00233 | 0.23711 | NaN | 0.04000 | FAIL |
| DA_v2 | Domain | SON | 562502 | 0.00372 | 9.156e-04 | 0.00242 | 0.50791 | NaN | 0.04000 | FAIL |
| DA_v2 | b_l_chafia | SON | 8369 | 0.01613 | 0.00140 | 0.00219 | 0.66095 | NaN | 0.04000 | FAIL |
| DA_v2 | b_s_jabeur | SON | 8409 | 0.01202 | 0.00109 | 0.00231 | 0.55970 | NaN | 0.04000 | FAIL |
| DA_v2 | b_a_loudah | SON | 1865 | 0.01167 | 0.00135 | 0.00241 | 0.61054 | NaN | 0.04000 | FAIL |
| DA_v2 | Domain | Annuel_2019 | 2003922 | 0.00216 | 8.224e-04 | 0.00246 | 0.48378 | NaN | 0.04000 | FAIL |
| DA_v2 | b_l_chafia | Annuel_2019 | 29140 | 0.00928 | 0.00111 | 0.00230 | 0.59423 | NaN | 0.04000 | FAIL |
| DA_v2 | b_s_jabeur | Annuel_2019 | 28507 | 0.00793 | 0.00101 | 0.00238 | 0.54391 | NaN | 0.04000 | FAIL |
| DA_v2 | b_a_loudah | Annuel_2019 | 6501 | 0.00841 | 0.00129 | 0.00253 | 0.59861 | NaN | 0.04000 | FAIL |

### 4.2 Mailles où $\mathrm{Var}(\mathrm{innov}) < \overline{\mathrm{Var}_{\mathrm{pr\acute{e}vision}}}$ (`reports/phase6/blocE_pixel_undefined_sigma_summary.csv`)

| run | zone | period | n_pixels_eval_ge2_obs | n_pixels_defined | n_pixels_undefined_var_lt_fvar | pct_pixels_undefined | sigma_obs_impl_defined_median | sigma_obs_impl_defined_q25 | sigma_obs_impl_defined_q75 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DA_nocdf | Domain | DJF | 12714 | 1683 | 11031 | 86.7626 | 0.0279 | 0.0172 | 0.0424 |
| DA_nocdf | b_l_chafia | DJF | 178 | 9 | 169 | 94.9438 | 0.0099 | 0.0082 | 0.0131 |
| DA_nocdf | b_s_jabeur | DJF | 170 | 1 | 169 | 99.4118 | 0.0082 | 0.0082 | 0.0082 |
| DA_nocdf | b_a_loudah | DJF | 41 | 0 | 41 | 100.0000 | NaN | NaN | NaN |
| DA_nocdf | Domain | MAM | 14242 | 5192 | 9050 | 63.5444 | 0.0435 | 0.0237 | 0.0610 |
| DA_nocdf | b_l_chafia | MAM | 178 | 2 | 176 | 98.8764 | 0.0105 | 0.0093 | 0.0118 |
| DA_nocdf | b_s_jabeur | MAM | 170 | 9 | 161 | 94.7059 | 0.0161 | 0.0141 | 0.0171 |
| DA_nocdf | b_a_loudah | MAM | 41 | 1 | 40 | 97.5610 | 0.0095 | 0.0095 | 0.0095 |
| DA_nocdf | Domain | JJA | 11103 | 591 | 10512 | 94.6771 | 0.0172 | 0.0117 | 0.0259 |
| DA_nocdf | b_l_chafia | JJA | 126 | 0 | 126 | 100.0000 | NaN | NaN | NaN |
| DA_nocdf | b_s_jabeur | JJA | 161 | 0 | 161 | 100.0000 | NaN | NaN | NaN |
| DA_nocdf | b_a_loudah | JJA | 17 | 0 | 17 | 100.0000 | NaN | NaN | NaN |
| DA_nocdf | Domain | SON | 14019 | 2416 | 11603 | 82.7662 | 0.0311 | 0.0180 | 0.0499 |
| DA_nocdf | b_l_chafia | SON | 178 | 21 | 157 | 88.2022 | 0.0114 | 0.0085 | 0.0139 |
| DA_nocdf | b_s_jabeur | SON | 170 | 0 | 170 | 100.0000 | NaN | NaN | NaN |
| DA_nocdf | b_a_loudah | SON | 41 | 4 | 37 | 90.2439 | 0.0095 | 0.0065 | 0.0115 |
| DA_nocdf | Domain | Annuel_2019 | 14250 | 3499 | 10751 | 75.4456 | 0.0303 | 0.0187 | 0.0425 |
| DA_nocdf | b_l_chafia | Annuel_2019 | 178 | 0 | 178 | 100.0000 | NaN | NaN | NaN |
| DA_nocdf | b_s_jabeur | Annuel_2019 | 170 | 0 | 170 | 100.0000 | NaN | NaN | NaN |
| DA_nocdf | b_a_loudah | Annuel_2019 | 41 | 0 | 41 | 100.0000 | NaN | NaN | NaN |
| DA_cdftrain | Domain | DJF | 13770 | 118 | 13652 | 99.1431 | 0.0173 | 0.0105 | 0.0240 |
| DA_cdftrain | b_l_chafia | DJF | 178 | 0 | 178 | 100.0000 | NaN | NaN | NaN |
| DA_cdftrain | b_s_jabeur | DJF | 170 | 0 | 170 | 100.0000 | NaN | NaN | NaN |
| DA_cdftrain | b_a_loudah | DJF | 41 | 0 | 41 | 100.0000 | NaN | NaN | NaN |
| DA_cdftrain | Domain | MAM | 13902 | 267 | 13635 | 98.0794 | 0.0183 | 0.0091 | 0.0300 |
| DA_cdftrain | b_l_chafia | MAM | 178 | 0 | 178 | 100.0000 | NaN | NaN | NaN |
| DA_cdftrain | b_s_jabeur | MAM | 170 | 0 | 170 | 100.0000 | NaN | NaN | NaN |
| DA_cdftrain | b_a_loudah | MAM | 41 | 0 | 41 | 100.0000 | NaN | NaN | NaN |
| DA_cdftrain | Domain | JJA | 13645 | 1282 | 12363 | 90.6046 | 0.0222 | 0.0164 | 0.0291 |
| DA_cdftrain | b_l_chafia | JJA | 178 | 0 | 178 | 100.0000 | NaN | NaN | NaN |
| DA_cdftrain | b_s_jabeur | JJA | 170 | 0 | 170 | 100.0000 | NaN | NaN | NaN |
| DA_cdftrain | b_a_loudah | JJA | 41 | 0 | 41 | 100.0000 | NaN | NaN | NaN |
| DA_cdftrain | Domain | SON | 13836 | 208 | 13628 | 98.4967 | 0.0268 | 0.0160 | 0.0392 |
| DA_cdftrain | b_l_chafia | SON | 178 | 0 | 178 | 100.0000 | NaN | NaN | NaN |
| DA_cdftrain | b_s_jabeur | SON | 170 | 0 | 170 | 100.0000 | NaN | NaN | NaN |
| DA_cdftrain | b_a_loudah | SON | 41 | 0 | 41 | 100.0000 | NaN | NaN | NaN |
| DA_cdftrain | Domain | Annuel_2019 | 13906 | 2 | 13904 | 99.9856 | 0.0049 | 0.0039 | 0.0059 |
| DA_cdftrain | b_l_chafia | Annuel_2019 | 178 | 0 | 178 | 100.0000 | NaN | NaN | NaN |
| DA_cdftrain | b_s_jabeur | Annuel_2019 | 170 | 0 | 170 | 100.0000 | NaN | NaN | NaN |
| DA_cdftrain | b_a_loudah | Annuel_2019 | 41 | 0 | 41 | 100.0000 | NaN | NaN | NaN |
| DA_v2 | Domain | DJF | 14099 | 462 | 13637 | 96.7232 | 0.0198 | 0.0137 | 0.0273 |
| DA_v2 | b_l_chafia | DJF | 178 | 1 | 177 | 99.4382 | 0.0063 | 0.0063 | 0.0063 |
| DA_v2 | b_s_jabeur | DJF | 170 | 0 | 170 | 100.0000 | NaN | NaN | NaN |
| DA_v2 | b_a_loudah | DJF | 41 | 0 | 41 | 100.0000 | NaN | NaN | NaN |
| DA_v2 | Domain | MAM | 14248 | 105 | 14143 | 99.2631 | 0.0153 | 0.0092 | 0.0205 |
| DA_v2 | b_l_chafia | MAM | 178 | 0 | 178 | 100.0000 | NaN | NaN | NaN |
| DA_v2 | b_s_jabeur | MAM | 170 | 0 | 170 | 100.0000 | NaN | NaN | NaN |
| DA_v2 | b_a_loudah | MAM | 41 | 0 | 41 | 100.0000 | NaN | NaN | NaN |
| DA_v2 | Domain | JJA | 12529 | 337 | 12192 | 97.3102 | 0.0244 | 0.0154 | 0.0380 |
| DA_v2 | b_l_chafia | JJA | 139 | 0 | 139 | 100.0000 | NaN | NaN | NaN |
| DA_v2 | b_s_jabeur | JJA | 162 | 0 | 162 | 100.0000 | NaN | NaN | NaN |
| DA_v2 | b_a_loudah | JJA | 27 | 0 | 27 | 100.0000 | NaN | NaN | NaN |
| DA_v2 | Domain | SON | 14210 | 700 | 13510 | 95.0739 | 0.0170 | 0.0110 | 0.0231 |
| DA_v2 | b_l_chafia | SON | 178 | 10 | 168 | 94.3820 | 0.0080 | 0.0052 | 0.0099 |
| DA_v2 | b_s_jabeur | SON | 170 | 0 | 170 | 100.0000 | NaN | NaN | NaN |
| DA_v2 | b_a_loudah | SON | 41 | 0 | 41 | 100.0000 | NaN | NaN | NaN |
| DA_v2 | Domain | Annuel_2019 | 14250 | 96 | 14154 | 99.3263 | 0.0125 | 0.0084 | 0.0182 |
| DA_v2 | b_l_chafia | Annuel_2019 | 178 | 0 | 178 | 100.0000 | NaN | NaN | NaN |
| DA_v2 | b_s_jabeur | Annuel_2019 | 170 | 0 | 170 | 100.0000 | NaN | NaN | NaN |
| DA_v2 | b_a_loudah | Annuel_2019 | 41 | 0 | 41 | 100.0000 | NaN | NaN | NaN |

## 5. Bloc F — Origine de l'eau créée par l'ensemble (2019, sorties existantes)

- **Assertion :** `4/4` contrôles validés (`max_diff = 9.095e-13 < 1e-06`, source : `reports/phase6/blocF_reproduction_check.csv`).
- **Limitation documentée :** les sorties existantes ne contiennent que des restarts instantanés mensuels et des moyennes journalières, sans instantanés avant/après chaque cycle trihoraire de perturbation d'état ; les données disponibles ne permettent donc pas de ventiler quantitativement la part exacte de $R$ attribuable séparément à l'écrêtage `qcsoilm`, au remplacement médian `setsoilm` et à la non-linéarité de l'ET.

### 5.1 Comparaison mensuelle et annuelle `ENS_OL_2019` vs `OL_p1` (`reports/phase6/blocF_monthly_comparison_ensol_vs_olp1.csv`)

| period | OL_p1_ET_mm | ENS_OL_ET_mm | Diff_ENS_minus_OL_ET_mm | Diff_ENS_minus_OL_Qs_mm | Diff_ENS_minus_OL_Qsb_mm | Diff_ENS_minus_OL_dS_L1_mm | Diff_ENS_minus_OL_dS_total_mm | OL_p1_R_mm | ENS_OL_R_mm | Diff_ENS_minus_OL_R_mm |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2019-01 | 13.473 | 16.917 | 3.445 | 0.025 | 0.240 | -0.049 | 0.181 | 0.344 | 4.209 | 3.865 |
| 2019-02 | 19.436 | 23.685 | 4.249 | 0.025 | 0.265 | 0.076 | 0.333 | 0.287 | 5.131 | 4.844 |
| 2019-03 | 26.638 | 32.121 | 5.482 | 0.031 | 0.263 | -0.063 | -0.097 | 0.313 | 5.908 | 5.595 |
| 2019-04 | 38.735 | 46.776 | 8.041 | 0.036 | 0.195 | 0.078 | 0.131 | 0.344 | 8.680 | 8.336 |
| 2019-05 | 30.274 | 37.715 | 7.441 | 0.006 | 0.174 | 0.117 | 0.061 | 0.386 | 8.049 | 7.664 |
| 2019-06 | 17.052 | 22.143 | 5.091 | 0.004 | 0.125 | 0.131 | -0.007 | 0.396 | 5.597 | 5.201 |
| 2019-07 | 10.335 | 14.881 | 4.546 | 0.004 | 0.100 | 0.011 | -0.124 | 0.430 | 4.944 | 4.514 |
| 2019-08 | 9.582 | 14.827 | 5.245 | 0.004 | 0.082 | -0.124 | -0.224 | 0.449 | 5.530 | 5.081 |
| 2019-09 | 15.933 | 23.385 | 7.452 | 0.006 | 0.067 | 0.013 | -0.031 | 0.451 | 7.915 | 7.464 |
| 2019-10 | 10.177 | 14.649 | 4.472 | 0.011 | 0.062 | -0.067 | -0.123 | 0.479 | 4.852 | 4.373 |
| 2019-11 | 9.341 | 12.929 | 3.589 | 0.015 | 0.054 | -0.026 | -0.068 | 0.480 | 4.016 | 3.536 |
| 2019-12 | 12.970 | 16.923 | 3.953 | 0.013 | 0.059 | 0.005 | 0.181 | 0.489 | 4.634 | 4.145 |
| Annuel_2019 | 213.946 | 276.951 | 63.005 | 0.179 | 1.687 | 0.102 | 0.212 | 4.848 | 69.466 | 64.618 |

### 5.2 Janvier 2019 : `ENS_OL_2019` vs `ENS_OL_nostpert_201901` (`reports/phase6/blocF_jan2019_ensol_vs_nostpert.csv`)

| run | P_mm | ET_mm | Qs_mm | Qsb_mm | dS_L1_mm | dS_L2_mm | dS_L3_mm | dS_L4_mm | dS_wa_mm | dS_total_mm | R_mm |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| OL_p1 | 9.273 | 13.473 | 0.426 | 1.036 | -0.137 | -0.237 | -2.122 | -2.434 | -0.424 | -5.317 | 0.344 |
| ENS_OL_nostpert_201901 | 9.299 | 13.849 | 0.450 | 1.273 | -0.962 | -0.620 | -2.129 | -1.992 | -0.278 | -5.942 | 0.332 |
| ENS_OL_2019 | 9.299 | 16.917 | 0.451 | 1.276 | -0.187 | -0.219 | -2.068 | -2.383 | -0.318 | -5.136 | 4.209 |
| Diff_ENS_OL_minus_nostpert | 0.000 | 3.068 | 6.563e-04 | 0.003 | 0.775 | 0.402 | 0.061 | -0.391 | -0.041 | 0.806 | 3.878 |

### 5.3 Fréquence aux bornes dans les restarts disponibles — Couche 1 (`reports/phase6/blocF_restart_bounds_hits.csv`)

| run | restart_date | mean_smc | min_smc | max_smc | mean_ens_std | mean_m1_19_minus_m20 | frac_le_pert_min_near | frac_lt_noahmp_min | frac_le_noahmp_min_near | frac_ge_sm_thr_near | frac_ge_pert_max_near |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ENS_OL_2018Q4_init | 2019-01-01 | 0.18366 | 0.02000 | 0.44465 | 0.06141 | 4.965e-04 | 0.00000 | 0.00000 | 0.00112 | 0.00000 | 0.00000 |
| ENS_OL_2019 | 2019-02-01 | 0.18180 | 0.02001 | 0.44729 | 0.05878 | 2.316e-04 | 0.00000 | 0.00000 | 0.00157 | 3.119e-06 | 0.00000 |
| ENS_OL_2019 | 2019-03-01 | 0.15672 | 0.02000 | 0.44534 | 0.05908 | 8.964e-04 | 0.00000 | 0.00000 | 0.00222 | 0.00000 | 0.00000 |
| ENS_OL_2019 | 2019-04-01 | 0.23761 | 0.02002 | 0.44335 | 0.03912 | -1.279e-04 | 0.00000 | 0.00000 | 1.092e-04 | 0.00000 | 0.00000 |
| ENS_OL_2019 | 2019-05-01 | 0.17643 | 0.02000 | 0.44197 | 0.05517 | 6.632e-04 | 0.00000 | 0.00000 | 0.00145 | 0.00000 | 0.00000 |
| ENS_OL_2019 | 2019-06-01 | 0.10854 | 0.01695 | 0.44450 | 0.05110 | 0.00190 | 0.00000 | 6.238e-04 | 0.00519 | 0.00000 | 0.00000 |
| ENS_OL_2019 | 2019-07-01 | 0.08062 | 0.00931 | 0.44327 | 0.03891 | 0.00306 | 7.580e-04 | 0.01932 | 0.02682 | 0.00000 | 0.00000 |
| ENS_OL_2019 | 2019-08-01 | 0.08494 | 0.00970 | 0.44475 | 0.04146 | 0.00307 | 5.178e-04 | 0.01476 | 0.02181 | 0.00000 | 0.00000 |
| ENS_OL_2019 | 2019-09-01 | 0.11996 | 0.02000 | 0.44435 | 0.05054 | 0.00174 | 0.00000 | 0.00000 | 0.00361 | 0.00000 | 0.00000 |
| ENS_OL_2019 | 2019-10-01 | 0.10587 | 0.02000 | 0.43902 | 0.05098 | 0.00221 | 0.00000 | 0.00000 | 0.00483 | 0.00000 | 0.00000 |
| ENS_OL_2019 | 2019-11-01 | 0.14634 | 0.01653 | 0.44690 | 0.05595 | 0.00149 | 0.00000 | 0.00136 | 0.00549 | 0.00000 | 0.00000 |
| ENS_OL_2019 | 2019-12-01 | 0.16012 | 0.00997 | 0.44660 | 0.05732 | 0.00110 | 2.807e-05 | 0.00428 | 0.00814 | 0.00000 | 0.00000 |
| ENS_OL_2019 | 2020-01-01 | 0.16301 | 0.00990 | 0.44390 | 0.05862 | 0.00108 | 5.614e-05 | 0.00297 | 0.00629 | 0.00000 | 0.00000 |
| ENS_OL_nostpert_201901 | 2019-02-01 | 0.17405 | 0.01283 | 0.39923 | 0.03068 | -0.00835 | 0.00000 | 0.00108 | 0.00124 | 0.00000 | 0.00000 |
| OL_p1 | 2019-01-01 | 0.18344 | 0.08230 | 0.36099 | NaN | NaN | 0.00000 | 0.00000 | 0.00000 | 0.00000 | 0.00000 |
| OL_p1 | 2019-02-01 | 0.18206 | 0.06877 | 0.37671 | NaN | NaN | 0.00000 | 0.00000 | 0.00000 | 0.00000 | 0.00000 |
| OL_p1 | 2019-03-01 | 0.15623 | 0.05907 | 0.36322 | NaN | NaN | 0.00000 | 0.00000 | 0.00000 | 0.00000 | 0.00000 |
| OL_p1 | 2019-04-01 | 0.23775 | 0.10936 | 0.39245 | NaN | NaN | 0.00000 | 0.00000 | 0.00000 | 0.00000 | 0.00000 |
| OL_p1 | 2019-05-01 | 0.17579 | 0.05529 | 0.36733 | NaN | NaN | 0.00000 | 0.00000 | 0.00000 | 0.00000 | 0.00000 |
| OL_p1 | 2019-06-01 | 0.10673 | 0.01672 | 0.35962 | NaN | NaN | 0.00000 | 0.00156 | 0.00206 | 0.00000 | 0.00000 |
| OL_p1 | 2019-07-01 | 0.07750 | 0.00931 | 0.35825 | NaN | NaN | 0.02633 | 0.03119 | 0.03150 | 0.00000 | 0.00000 |
| OL_p1 | 2019-08-01 | 0.08170 | 0.00970 | 0.35714 | NaN | NaN | 0.02732 | 0.03038 | 0.03051 | 0.00000 | 0.00000 |
| OL_p1 | 2019-09-01 | 0.11796 | 0.02326 | 0.35713 | NaN | NaN | 0.00000 | 0.00000 | 0.00000 | 0.00000 | 0.00000 |
| OL_p1 | 2019-10-01 | 0.10375 | 0.03529 | 0.35626 | NaN | NaN | 0.00000 | 0.00000 | 0.00000 | 0.00000 | 0.00000 |
| OL_p1 | 2019-11-01 | 0.14488 | 0.01732 | 0.36208 | NaN | NaN | 0.00000 | 0.00424 | 0.00636 | 0.00000 | 0.00000 |
| OL_p1 | 2019-12-01 | 0.15893 | 0.00997 | 0.36338 | NaN | NaN | 0.00356 | 0.02102 | 0.02158 | 0.00000 | 0.00000 |
| OL_p1 | 2020-01-01 | 0.16176 | 0.00983 | 0.35918 | NaN | NaN | 0.00873 | 0.01697 | 0.01728 | 0.00000 | 0.00000 |

### 5.4 Ordre réel des opérations dans le code Fortran (`reports/phase6/blocF_fortran_operation_order.csv`)

| step_order | operation | source_file | line_number | code_excerpt |
| --- | --- | --- | --- | --- |
| 0 | Config initialization (hardcoded pert_bias_corr) | LIS_readConfig.F90 | 793 | LIS_rc%pert_bias_corr = 1 |
| 1 | Generate state perturbations (perturbmethod) | LIS_lsmMod.F90 | 752 | call perturbmethod(trim(LIS_rc%perturb_state(k))//char(0),2, n,k,& |
| 2 | Read prognostic soil moisture state (lsmdagetstatevar) | LIS_lsmMod.F90 | 760 | call lsmdagetstatevar(trim(LIS_rc%lsm)//"+"//& |
| 3 | Apply perturbations to members 1..N-1 & keep member N unperturbed (applyLSMPert) | LIS_lsmMod.F90 | 1150 | if(LIS_rc%pert_bias_corr.eq.1) then |
| 4 | Recenter members 1..N-1 around member N (applyLSMPert, Ryu et al. 2009) | LIS_lsmMod.F90 | 1226 | stvar(j,t) = stvar(j,t) - delta(j) |
| 5 | Clamp Layer 1 only to [smmin1, smmax1] from noahmp_sm_attribs.txt (NoahMP401_qcsoilm) | noahmp401_qcsoilm.F90 | 76 | if(soilm1(t).lt.smmin1) soilm1(t) = smmin1 |
| 6 | Check Noah-MP bounds [MIN_THRESHOLD, SMCMAX-0.02] & T>273.15K per tile (NoahMP401_setsoilm) | noahmp401_setsoilm.F90 | 66 | real, parameter        :: MIN_THRESHOLD = 0.02 |
| 7 | Evaluate 50% ensemble validity rule (NoahMP401_setsoilm) | noahmp401_setsoilm.F90 | 205 | if (pcount.lt.LIS_rc%nensem(n)*0.5) then   ! 50% |
| 8 | If >=50% valid: update valid members, replace invalid members by midpoint (Max+Min)/2 | noahmp401_setsoilm.F90 | 340 | smc_tmp = (MaxEnsSM1 - MinEnsSM1)/2 + MinEnsSM1 |
| 9 | If <50% valid & pert_bias_corr==1: iterative recentering against member N + clamping to [MIN_THRESHOLD, sm_threshold] | noahmp401_setsoilm.F90 | 371 | do while(bounds_violation) |

## 6. Bloc A — Faiblesse estivale et préservation des anomalies (2019 et 2020 post hoc)

- **Assertion :** `90/90` contrôles validés sur 2020 `Pop3_Common7_Dec15` et `Pop4_Common2_V2_B2train` (`max_diff = 5.038e-09 < 1e-06`, source : `reports/phase6/blocA_reproduction_check.csv`).
- **Étiquetage obligatoire :** tous les résultats 2020 sont étiquetés `post_hoc_unsealed_2020` ; le verdict de la Décision 15 reste inchangé.
- **Tables complètes (Priorités 1 et 2) :** `blocA_seasonal_metrics_all_methods.csv`, `blocA_jja_wilting_selection_v2.csv`, `blocA_pixel_temporal_distribution.csv`, `blocA_am_pm_seasonal_metrics.csv`, `blocA_smap_gap_jja_effect.csv`, `blocA_shap_context_rep_seasonal.csv`, `blocA_stratified_wilt_distance.csv`, `blocA_stratified_texture.csv`.

### 6.1 Métriques JJA (9 méthodes × 4 populations, `reports/phase6/blocA_seasonal_metrics_all_methods.csv`)

| year | eval_status | population | model | n_obs | method_assimilable_pct | bias | rmse | r_smapstar_vs_ol | r_anom_with_smap_raw | std_anom_ratio |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2020 | post_hoc_unsealed_2020 | Pop1_PreWilting_QC | B0_Raw | 1045144 | 44.1727 | -0.0042 | 0.0433 | 0.3223 | 1.0000 | 1.0000 |
| 2020 | post_hoc_unsealed_2020 | Pop1_PreWilting_QC | B1_Climatology | 1045144 | 44.2284 | 3.406e-04 | 0.0232 | 0.8394 | 1.0000 | 1.0000 |
| 2020 | post_hoc_unsealed_2020 | Pop1_PreWilting_QC | B2_train_CDF | 995885 | 39.8751 | 3.524e-04 | 0.0253 | 0.7947 | 0.7489 | 1.1256 |
| 2020 | post_hoc_unsealed_2020 | Pop1_PreWilting_QC | LGB_V1_Removable | 1045144 | 94.2301 | 0.0405 | 0.0572 | 0.3233 | 0.9062 | 0.8622 |
| 2020 | post_hoc_unsealed_2020 | Pop1_PreWilting_QC | LGB_V2_Rem_ContextRep | 1045144 | 42.1522 | 0.0014 | 0.0153 | 0.9340 | 0.6406 | 1.1180 |
| 2020 | post_hoc_unsealed_2020 | Pop1_PreWilting_QC | LGB_V3_Rem_AllContext | 1045144 | 38.9084 | -9.162e-04 | 0.0138 | 0.9505 | 0.6071 | 1.1371 |
| 2020 | post_hoc_unsealed_2020 | Pop1_PreWilting_QC | ML_Full | 1045144 | 40.1892 | 3.018e-04 | 0.0133 | 0.9519 | 0.5568 | 1.0775 |
| 2020 | post_hoc_unsealed_2020 | Pop1_PreWilting_QC | V2_sansEtat | 1045144 | 93.7192 | 0.0371 | 0.0540 | 0.3870 | 0.8893 | 0.8499 |
| 2020 | post_hoc_unsealed_2020 | Pop1_PreWilting_QC | V2_MLnoState | 1045144 | 47.3447 | 0.0030 | 0.0233 | 0.8391 | 0.7096 | 1.0415 |
| 2020 | post_hoc_unsealed_2020 | Pop2_Specific_Assimilable | B0_Raw | 461668 | 44.1727 | 0.0169 | 0.0411 | 0.5045 | 1.0000 | 1.0000 |
| 2020 | post_hoc_unsealed_2020 | Pop2_Specific_Assimilable | B1_Climatology | 462250 | 44.2284 | 0.0029 | 0.0286 | 0.7975 | 1.0000 | 1.0000 |
| 2020 | post_hoc_unsealed_2020 | Pop2_Specific_Assimilable | B2_train_CDF | 416752 | 39.8751 | 0.0063 | 0.0332 | 0.7309 | 0.7439 | 1.0989 |
| 2020 | post_hoc_unsealed_2020 | Pop2_Specific_Assimilable | LGB_V1_Removable | 984840 | 94.2301 | 0.0454 | 0.0577 | 0.3854 | 0.9080 | 0.8741 |
| 2020 | post_hoc_unsealed_2020 | Pop2_Specific_Assimilable | LGB_V2_Rem_ContextRep | 440551 | 42.1522 | 0.0049 | 0.0201 | 0.8975 | 0.6452 | 1.1586 |
| 2020 | post_hoc_unsealed_2020 | Pop2_Specific_Assimilable | LGB_V3_Rem_AllContext | 406649 | 38.9084 | 0.0033 | 0.0180 | 0.9059 | 0.6213 | 1.1771 |
| 2020 | post_hoc_unsealed_2020 | Pop2_Specific_Assimilable | ML_Full | 420035 | 40.1892 | 0.0036 | 0.0170 | 0.9179 | 0.5569 | 1.0975 |
| 2020 | post_hoc_unsealed_2020 | Pop2_Specific_Assimilable | V2_sansEtat | 979501 | 93.7192 | 0.0422 | 0.0545 | 0.4489 | 0.8917 | 0.8623 |
| 2020 | post_hoc_unsealed_2020 | Pop2_Specific_Assimilable | V2_MLnoState | 494820 | 47.3447 | 0.0040 | 0.0279 | 0.8249 | 0.7010 | 1.0599 |
| 2020 | post_hoc_unsealed_2020 | Pop3_Common7_Dec15 | B0_Raw | 173602 | 44.1727 | -0.0050 | 0.0432 | 0.1819 | 1.0000 | 1.0000 |
| 2020 | post_hoc_unsealed_2020 | Pop3_Common7_Dec15 | B1_Climatology | 173602 | 44.2284 | -0.0027 | 0.0314 | 0.6147 | 1.0000 | 1.0000 |
| 2020 | post_hoc_unsealed_2020 | Pop3_Common7_Dec15 | B2_train_CDF | 173602 | 39.8751 | -0.0019 | 0.0320 | 0.5875 | 0.7688 | 0.9954 |
| 2020 | post_hoc_unsealed_2020 | Pop3_Common7_Dec15 | LGB_V1_Removable | 173602 | 94.2301 | 0.0227 | 0.0492 | 0.0728 | 0.9634 | 1.0136 |
| 2020 | post_hoc_unsealed_2020 | Pop3_Common7_Dec15 | LGB_V2_Rem_ContextRep | 173602 | 42.1522 | 0.0118 | 0.0244 | 0.8370 | 0.7216 | 1.3288 |
| 2020 | post_hoc_unsealed_2020 | Pop3_Common7_Dec15 | LGB_V3_Rem_AllContext | 173602 | 38.9084 | 0.0091 | 0.0225 | 0.8607 | 0.6925 | 1.3592 |
| 2020 | post_hoc_unsealed_2020 | Pop3_Common7_Dec15 | ML_Full | 173602 | 40.1892 | 0.0072 | 0.0211 | 0.8662 | 0.6218 | 1.2845 |
| 2020 | post_hoc_unsealed_2020 | Pop3_Common7_Dec15 | V2_sansEtat | 173602 | 93.7192 | 0.0186 | 0.0451 | 0.1643 | 0.9473 | 1.0105 |
| 2020 | post_hoc_unsealed_2020 | Pop3_Common7_Dec15 | V2_MLnoState | 173602 | 47.3447 | -0.0076 | 0.0315 | 0.6497 | 0.7868 | 1.2988 |
| 2020 | post_hoc_unsealed_2020 | Pop4_Common2_V2_B2train | B0_Raw | 301476 | 44.1727 | -0.0246 | 0.0587 | 0.0439 | 1.0000 | 1.0000 |
| 2020 | post_hoc_unsealed_2020 | Pop4_Common2_V2_B2train | B1_Climatology | 301476 | 44.2284 | -0.0037 | 0.0295 | 0.7537 | 1.0000 | 1.0000 |
| 2020 | post_hoc_unsealed_2020 | Pop4_Common2_V2_B2train | B2_train_CDF | 301476 | 39.8751 | -0.0031 | 0.0310 | 0.7196 | 0.7621 | 1.0432 |
| 2020 | post_hoc_unsealed_2020 | Pop4_Common2_V2_B2train | LGB_V1_Removable | 301476 | 94.2301 | 0.0125 | 0.0490 | 0.0840 | 0.9375 | 0.9608 |
| 2020 | post_hoc_unsealed_2020 | Pop4_Common2_V2_B2train | LGB_V2_Rem_ContextRep | 301476 | 42.1522 | 0.0051 | 0.0217 | 0.8768 | 0.6658 | 1.2961 |
| 2020 | post_hoc_unsealed_2020 | Pop4_Common2_V2_B2train | LGB_V3_Rem_AllContext | 301476 | 38.9084 | 0.0045 | 0.0190 | 0.9101 | 0.6345 | 1.3345 |
| 2020 | post_hoc_unsealed_2020 | Pop4_Common2_V2_B2train | ML_Full | 301476 | 40.1892 | 0.0041 | 0.0181 | 0.9170 | 0.5673 | 1.2594 |
| 2020 | post_hoc_unsealed_2020 | Pop4_Common2_V2_B2train | V2_sansEtat | 301476 | 93.7192 | 0.0098 | 0.0461 | 0.1701 | 0.9191 | 0.9558 |
| 2020 | post_hoc_unsealed_2020 | Pop4_Common2_V2_B2train | V2_MLnoState | 301476 | 47.3447 | -0.0072 | 0.0293 | 0.7761 | 0.7368 | 1.2413 |
| 2019 | validation_2019 | Pop1_PreWilting_QC | B0_Raw | 638878 | 42.7506 | -0.0052 | 0.0413 | 0.2647 | 1.0000 | 1.0000 |
| 2019 | validation_2019 | Pop1_PreWilting_QC | B1_Climatology | 638878 | 45.9844 | 8.286e-04 | 0.0260 | 0.7546 | 1.0000 | 1.0000 |
| 2019 | validation_2019 | Pop1_PreWilting_QC | B2_train_CDF | 607902 | 39.4831 | 6.700e-04 | 0.0286 | 0.6917 | 0.7913 | 1.2724 |
| 2019 | validation_2019 | Pop1_PreWilting_QC | LGB_V1_Removable | 638878 | 93.2784 | 0.0399 | 0.0545 | 0.2726 | 0.9137 | 0.8848 |
| 2019 | validation_2019 | Pop1_PreWilting_QC | LGB_V2_Rem_ContextRep | 638878 | 40.9080 | 1.216e-04 | 0.0160 | 0.9081 | 0.7315 | 1.2034 |
| 2019 | validation_2019 | Pop1_PreWilting_QC | LGB_V3_Rem_AllContext | 638878 | 37.0410 | -0.0025 | 0.0143 | 0.9340 | 0.7093 | 1.1923 |
| 2019 | validation_2019 | Pop1_PreWilting_QC | ML_Full | 638878 | 38.1718 | -0.0017 | 0.0138 | 0.9357 | 0.6728 | 1.0604 |
| 2019 | validation_2019 | Pop1_PreWilting_QC | V2_sansEtat | 638878 | 92.6059 | 0.0361 | 0.0511 | 0.3209 | 0.9026 | 0.8432 |
| 2019 | validation_2019 | Pop1_PreWilting_QC | V2_MLnoState | 638878 | 48.1881 | 0.0041 | 0.0253 | 0.7761 | 0.7947 | 1.0558 |
| 2019 | validation_2019 | Pop2_Specific_Assimilable | B0_Raw | 273124 | 42.7506 | 0.0199 | 0.0388 | 0.5234 | 1.0000 | 1.0000 |
| 2019 | validation_2019 | Pop2_Specific_Assimilable | B1_Climatology | 293784 | 45.9844 | 0.0121 | 0.0282 | 0.8069 | 1.0000 | 1.0000 |
| 2019 | validation_2019 | Pop2_Specific_Assimilable | B2_train_CDF | 252249 | 39.4831 | 0.0156 | 0.0343 | 0.7179 | 0.7885 | 1.1912 |
| 2019 | validation_2019 | Pop2_Specific_Assimilable | LGB_V1_Removable | 595935 | 93.2784 | 0.0453 | 0.0553 | 0.3555 | 0.9215 | 0.8990 |
| 2019 | validation_2019 | Pop2_Specific_Assimilable | LGB_V2_Rem_ContextRep | 261352 | 40.9080 | 0.0048 | 0.0208 | 0.8634 | 0.7527 | 1.1285 |
| 2019 | validation_2019 | Pop2_Specific_Assimilable | LGB_V3_Rem_AllContext | 236647 | 37.0410 | 0.0026 | 0.0185 | 0.8854 | 0.7276 | 1.1149 |
| 2019 | validation_2019 | Pop2_Specific_Assimilable | ML_Full | 243871 | 38.1718 | 0.0022 | 0.0171 | 0.9019 | 0.6759 | 0.9857 |
| 2019 | validation_2019 | Pop2_Specific_Assimilable | V2_sansEtat | 591639 | 92.6059 | 0.0417 | 0.0517 | 0.3977 | 0.9121 | 0.8565 |
| 2019 | validation_2019 | Pop2_Specific_Assimilable | V2_MLnoState | 307863 | 48.1881 | 0.0130 | 0.0302 | 0.7937 | 0.7969 | 0.9991 |
| 2019 | validation_2019 | Pop3_Common7_Dec15 | B0_Raw | 96776 | 42.7506 | 0.0053 | 0.0395 | 0.2487 | 1.0000 | 1.0000 |
| 2019 | validation_2019 | Pop3_Common7_Dec15 | B1_Climatology | 96776 | 45.9844 | 0.0078 | 0.0343 | 0.4890 | 1.0000 | 1.0000 |
| 2019 | validation_2019 | Pop3_Common7_Dec15 | B2_train_CDF | 96776 | 39.4831 | 0.0112 | 0.0382 | 0.4123 | 0.7919 | 1.0608 |
| 2019 | validation_2019 | Pop3_Common7_Dec15 | LGB_V1_Removable | 96776 | 93.2784 | 0.0348 | 0.0539 | 0.1240 | 0.9719 | 0.9991 |
| 2019 | validation_2019 | Pop3_Common7_Dec15 | LGB_V2_Rem_ContextRep | 96776 | 40.9080 | 0.0141 | 0.0271 | 0.7810 | 0.8427 | 1.2448 |
| 2019 | validation_2019 | Pop3_Common7_Dec15 | LGB_V3_Rem_AllContext | 96776 | 37.0410 | 0.0106 | 0.0242 | 0.8222 | 0.8278 | 1.2320 |
| 2019 | validation_2019 | Pop3_Common7_Dec15 | ML_Full | 96776 | 38.1718 | 0.0070 | 0.0222 | 0.8198 | 0.7841 | 1.0988 |
| 2019 | validation_2019 | Pop3_Common7_Dec15 | V2_sansEtat | 96776 | 92.6059 | 0.0301 | 0.0496 | 0.1314 | 0.9601 | 0.9516 |
| 2019 | validation_2019 | Pop3_Common7_Dec15 | V2_MLnoState | 96776 | 48.1881 | 0.0072 | 0.0339 | 0.5333 | 0.8888 | 1.1712 |
| 2019 | validation_2019 | Pop4_Common2_V2_B2train | B0_Raw | 160326 | 42.7506 | -0.0116 | 0.0523 | 0.0658 | 1.0000 | 1.0000 |
| 2019 | validation_2019 | Pop4_Common2_V2_B2train | B1_Climatology | 160326 | 45.9844 | 0.0057 | 0.0306 | 0.7167 | 1.0000 | 1.0000 |
| 2019 | validation_2019 | Pop4_Common2_V2_B2train | B2_train_CDF | 160326 | 39.4831 | 0.0089 | 0.0335 | 0.6748 | 0.7906 | 1.0963 |
| 2019 | validation_2019 | Pop4_Common2_V2_B2train | LGB_V1_Removable | 160326 | 93.2784 | 0.0253 | 0.0527 | 0.0961 | 0.9529 | 0.9697 |
| 2019 | validation_2019 | Pop4_Common2_V2_B2train | LGB_V2_Rem_ContextRep | 160326 | 40.9080 | 0.0075 | 0.0237 | 0.8454 | 0.8197 | 1.2064 |
| 2019 | validation_2019 | Pop4_Common2_V2_B2train | LGB_V3_Rem_AllContext | 160326 | 37.0410 | 0.0057 | 0.0203 | 0.8910 | 0.8022 | 1.1952 |
| 2019 | validation_2019 | Pop4_Common2_V2_B2train | ML_Full | 160326 | 38.1718 | 0.0039 | 0.0190 | 0.8994 | 0.7625 | 1.0703 |
| 2019 | validation_2019 | Pop4_Common2_V2_B2train | V2_sansEtat | 160326 | 92.6059 | 0.0217 | 0.0497 | 0.1184 | 0.9400 | 0.9281 |
| 2019 | validation_2019 | Pop4_Common2_V2_B2train | V2_MLnoState | 160326 | 48.1881 | 0.0066 | 0.0307 | 0.7324 | 0.8660 | 1.1360 |

### 6.2 Sélection par le QC de flétrissement en JJA (`reports/phase6/blocA_jja_wilting_selection_v2.csv`)

| year | eval_status | subset | model | n_obs | pct_of_jja_pop1 | r_anom_pooled | std_anom_ratio_pooled | r_anom_pixel_med | std_anom_ratio_pixel_med | bias | rmse |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2020 | post_hoc_unsealed_2020 | Pop1_PreWilting_QC | LGB_V2_Rem_ContextRep | 1045144 | 100.0000 | 0.6406 | 1.1180 | 0.6022 | 1.0838 | 0.0014 | 0.0153 |
| 2020 | post_hoc_unsealed_2020 | Pop1_PreWilting_QC | B2_train_CDF | 995885 | 95.2869 | 0.7489 | 1.1256 | 0.8457 | 1.2256 | 3.524e-04 | 0.0253 |
| 2020 | post_hoc_unsealed_2020 | Pop1_PreWilting_QC | V2_sansEtat | 1045144 | 100.0000 | 0.8893 | 0.8499 | 0.8718 | 0.8617 | 0.0371 | 0.0540 |
| 2020 | post_hoc_unsealed_2020 | Pop1_PreWilting_QC | V2_MLnoState | 1045144 | 100.0000 | 0.7096 | 1.0415 | 0.6467 | 1.0778 | 0.0030 | 0.0233 |
| 2020 | post_hoc_unsealed_2020 | Pop2_V2_Kept_Assimilable | LGB_V2_Rem_ContextRep | 440551 | 42.1522 | 0.6452 | 1.1586 | 0.5504 | 1.1133 | 0.0049 | 0.0201 |
| 2020 | post_hoc_unsealed_2020 | Pop2_V2_Kept_Assimilable | B2_train_CDF | 420814 | 40.2637 | 0.7830 | 1.0656 | 0.8848 | 1.2051 | -0.0084 | 0.0311 |
| 2020 | post_hoc_unsealed_2020 | Pop2_V2_Kept_Assimilable | V2_sansEtat | 440551 | 42.1522 | 0.9102 | 0.8894 | 0.8900 | 0.8599 | 0.0158 | 0.0469 |
| 2020 | post_hoc_unsealed_2020 | Pop2_V2_Kept_Assimilable | V2_MLnoState | 440551 | 42.1522 | 0.7272 | 1.1157 | 0.6416 | 1.1245 | -0.0068 | 0.0282 |
| 2020 | post_hoc_unsealed_2020 | Rejected_by_V2_Wilting_QC | LGB_V2_Rem_ContextRep | 604593 | 57.8478 | 0.4898 | 0.7382 | 0.4993 | 0.7906 | -0.0012 | 0.0105 |
| 2020 | post_hoc_unsealed_2020 | Rejected_by_V2_Wilting_QC | B2_train_CDF | 575071 | 55.0231 | 0.7017 | 1.3798 | 0.8753 | 1.2381 | 0.0068 | 0.0200 |
| 2020 | post_hoc_unsealed_2020 | Rejected_by_V2_Wilting_QC | V2_sansEtat | 604593 | 57.8478 | 0.7705 | 0.6669 | 0.7863 | 0.7208 | 0.0527 | 0.0587 |
| 2020 | post_hoc_unsealed_2020 | Rejected_by_V2_Wilting_QC | V2_MLnoState | 604593 | 57.8478 | 0.5365 | 0.7971 | 0.5625 | 0.8343 | 0.0102 | 0.0190 |
| 2020 | post_hoc_unsealed_2020 | Pop3_Common7_Dec15 | LGB_V2_Rem_ContextRep | 173602 | 16.6103 | 0.7216 | 1.3288 | 0.6539 | 1.4466 | 0.0118 | 0.0244 |
| 2020 | post_hoc_unsealed_2020 | Pop3_Common7_Dec15 | B2_train_CDF | 173602 | 16.6103 | 0.7688 | 0.9954 | 0.8622 | 1.0758 | -0.0019 | 0.0320 |
| 2020 | post_hoc_unsealed_2020 | Pop3_Common7_Dec15 | V2_sansEtat | 173602 | 16.6103 | 0.9473 | 1.0105 | 0.9316 | 1.0313 | 0.0186 | 0.0451 |
| 2020 | post_hoc_unsealed_2020 | Pop3_Common7_Dec15 | V2_MLnoState | 173602 | 16.6103 | 0.7868 | 1.2988 | 0.7362 | 1.3499 | -0.0076 | 0.0315 |
| 2020 | post_hoc_unsealed_2020 | Pop4_Common2_V2_B2train | LGB_V2_Rem_ContextRep | 301476 | 28.8454 | 0.6658 | 1.2961 | 0.5659 | 1.4202 | 0.0051 | 0.0217 |
| 2020 | post_hoc_unsealed_2020 | Pop4_Common2_V2_B2train | B2_train_CDF | 301476 | 28.8454 | 0.7621 | 1.0432 | 0.8867 | 1.2534 | -0.0031 | 0.0310 |
| 2020 | post_hoc_unsealed_2020 | Pop4_Common2_V2_B2train | V2_sansEtat | 301476 | 28.8454 | 0.9191 | 0.9558 | 0.8851 | 0.9597 | 0.0098 | 0.0461 |
| 2020 | post_hoc_unsealed_2020 | Pop4_Common2_V2_B2train | V2_MLnoState | 301476 | 28.8454 | 0.7368 | 1.2413 | 0.6416 | 1.3175 | -0.0072 | 0.0293 |
| 2019 | validation_2019 | Pop1_PreWilting_QC | LGB_V2_Rem_ContextRep | 638878 | 100.0000 | 0.7315 | 1.2034 | 0.7413 | 1.1563 | 1.216e-04 | 0.0160 |
| 2019 | validation_2019 | Pop1_PreWilting_QC | B2_train_CDF | 607902 | 95.1515 | 0.7913 | 1.2724 | 0.8877 | 1.2679 | 6.700e-04 | 0.0286 |
| 2019 | validation_2019 | Pop1_PreWilting_QC | V2_sansEtat | 638878 | 100.0000 | 0.9026 | 0.8432 | 0.9027 | 0.8493 | 0.0361 | 0.0511 |
| 2019 | validation_2019 | Pop1_PreWilting_QC | V2_MLnoState | 638878 | 100.0000 | 0.7947 | 1.0558 | 0.7767 | 1.0587 | 0.0041 | 0.0253 |
| 2019 | validation_2019 | Pop2_V2_Kept_Assimilable | LGB_V2_Rem_ContextRep | 261352 | 40.9080 | 0.7527 | 1.1285 | 0.7422 | 1.0841 | 0.0048 | 0.0208 |
| 2019 | validation_2019 | Pop2_V2_Kept_Assimilable | B2_train_CDF | 247549 | 38.7475 | 0.8162 | 1.1673 | 0.9156 | 1.2375 | -0.0054 | 0.0368 |
| 2019 | validation_2019 | Pop2_V2_Kept_Assimilable | V2_sansEtat | 261352 | 40.9080 | 0.9270 | 0.8709 | 0.9268 | 0.8571 | 0.0216 | 0.0472 |
| 2019 | validation_2019 | Pop2_V2_Kept_Assimilable | V2_MLnoState | 261352 | 40.9080 | 0.8372 | 1.0680 | 0.8149 | 1.0770 | -0.0013 | 0.0310 |
| 2019 | validation_2019 | Rejected_by_V2_Wilting_QC | LGB_V2_Rem_ContextRep | 377526 | 59.0920 | 0.4889 | 0.7370 | 0.4935 | 0.7879 | -0.0031 | 0.0115 |
| 2019 | validation_2019 | Rejected_by_V2_Wilting_QC | B2_train_CDF | 360353 | 56.4040 | 0.6944 | 1.4970 | 0.8944 | 1.4639 | 0.0049 | 0.0212 |
| 2019 | validation_2019 | Rejected_by_V2_Wilting_QC | V2_sansEtat | 377526 | 59.0920 | 0.7410 | 0.6530 | 0.7710 | 0.7322 | 0.0461 | 0.0536 |
| 2019 | validation_2019 | Rejected_by_V2_Wilting_QC | V2_MLnoState | 377526 | 59.0920 | 0.4982 | 0.7796 | 0.5124 | 0.8791 | 0.0078 | 0.0204 |
| 2019 | validation_2019 | Pop3_Common7_Dec15 | LGB_V2_Rem_ContextRep | 96776 | 15.1478 | 0.8427 | 1.2448 | 0.8572 | 1.2453 | 0.0141 | 0.0271 |
| 2019 | validation_2019 | Pop3_Common7_Dec15 | B2_train_CDF | 96776 | 15.1478 | 0.7919 | 1.0608 | 0.9031 | 1.1364 | 0.0112 | 0.0382 |
| 2019 | validation_2019 | Pop3_Common7_Dec15 | V2_sansEtat | 96776 | 15.1478 | 0.9601 | 0.9516 | 0.9584 | 0.9445 | 0.0301 | 0.0496 |
| 2019 | validation_2019 | Pop3_Common7_Dec15 | V2_MLnoState | 96776 | 15.1478 | 0.8888 | 1.1712 | 0.8736 | 1.2055 | 0.0072 | 0.0339 |
| 2019 | validation_2019 | Pop4_Common2_V2_B2train | LGB_V2_Rem_ContextRep | 160326 | 25.0949 | 0.8197 | 1.2064 | 0.8204 | 1.1613 | 0.0075 | 0.0237 |
| 2019 | validation_2019 | Pop4_Common2_V2_B2train | B2_train_CDF | 160326 | 25.0949 | 0.7906 | 1.0963 | 0.9088 | 1.1930 | 0.0089 | 0.0335 |
| 2019 | validation_2019 | Pop4_Common2_V2_B2train | V2_sansEtat | 160326 | 25.0949 | 0.9400 | 0.9281 | 0.9368 | 0.9237 | 0.0217 | 0.0497 |
| 2019 | validation_2019 | Pop4_Common2_V2_B2train | V2_MLnoState | 160326 | 25.0949 | 0.8660 | 1.1360 | 0.8423 | 1.1606 | 0.0066 | 0.0307 |

### 6.3 Distribution temporelle par pixel en JJA et Annuel — V2, B2-train, V2_sansEtat, V2_MLnoState (`reports/phase6/blocA_pixel_temporal_distribution.csv`)

| year | eval_status | season | population | model | n_pixels_eval | r_anom_med | r_anom_q25 | r_anom_q75 | std_anom_ratio_med | std_anom_ratio_q25 | std_anom_ratio_q75 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2020 | post_hoc_unsealed_2020 | JJA | Pop1_PreWilting_QC | B2_train_CDF | 13867 | 0.8457 | 0.7916 | 0.8892 | 1.2256 | 0.9082 | 1.7596 |
| 2020 | post_hoc_unsealed_2020 | JJA | Pop1_PreWilting_QC | LGB_V2_Rem_ContextRep | 14211 | 0.6022 | 0.4342 | 0.7286 | 1.0838 | 0.8944 | 1.3547 |
| 2020 | post_hoc_unsealed_2020 | JJA | Pop1_PreWilting_QC | V2_sansEtat | 14211 | 0.8718 | 0.8021 | 0.9197 | 0.8617 | 0.7392 | 0.9492 |
| 2020 | post_hoc_unsealed_2020 | JJA | Pop1_PreWilting_QC | V2_MLnoState | 14211 | 0.6467 | 0.5218 | 0.7569 | 1.0778 | 0.8632 | 1.2188 |
| 2020 | post_hoc_unsealed_2020 | JJA | Pop2_Specific_Assimilable | B2_train_CDF | 12356 | 0.8909 | 0.8242 | 0.9368 | 1.4686 | 0.9838 | 2.2232 |
| 2020 | post_hoc_unsealed_2020 | JJA | Pop2_Specific_Assimilable | LGB_V2_Rem_ContextRep | 9754 | 0.5504 | 0.3148 | 0.7298 | 1.1133 | 0.8859 | 1.4473 |
| 2020 | post_hoc_unsealed_2020 | JJA | Pop2_Specific_Assimilable | V2_sansEtat | 13745 | 0.8730 | 0.8018 | 0.9202 | 0.8701 | 0.7561 | 0.9533 |
| 2020 | post_hoc_unsealed_2020 | JJA | Pop2_Specific_Assimilable | V2_MLnoState | 12146 | 0.5957 | 0.3781 | 0.7510 | 1.0384 | 0.8093 | 1.2107 |
| 2020 | post_hoc_unsealed_2020 | JJA | Pop4_Common2_V2_B2train | B2_train_CDF | 8270 | 0.8867 | 0.8214 | 0.9337 | 1.2534 | 0.8940 | 1.7329 |
| 2020 | post_hoc_unsealed_2020 | JJA | Pop4_Common2_V2_B2train | LGB_V2_Rem_ContextRep | 8270 | 0.5659 | 0.3210 | 0.7547 | 1.4202 | 1.1233 | 1.8721 |
| 2020 | post_hoc_unsealed_2020 | JJA | Pop4_Common2_V2_B2train | V2_sansEtat | 8270 | 0.8851 | 0.7807 | 0.9381 | 0.9597 | 0.8723 | 1.0313 |
| 2020 | post_hoc_unsealed_2020 | JJA | Pop4_Common2_V2_B2train | V2_MLnoState | 8270 | 0.6416 | 0.4231 | 0.7878 | 1.3175 | 1.1580 | 1.5924 |
| 2020 | post_hoc_unsealed_2020 | Annual | Pop1_PreWilting_QC | B2_train_CDF | 13906 | 0.7775 | 0.6708 | 0.8613 | 0.9878 | 0.7472 | 1.4054 |
| 2020 | post_hoc_unsealed_2020 | Annual | Pop1_PreWilting_QC | LGB_V2_Rem_ContextRep | 14250 | 0.8246 | 0.7263 | 0.9081 | 1.2350 | 1.0394 | 1.5115 |
| 2020 | post_hoc_unsealed_2020 | Annual | Pop1_PreWilting_QC | V2_sansEtat | 14250 | 0.9561 | 0.9363 | 0.9698 | 0.9530 | 0.9155 | 1.0078 |
| 2020 | post_hoc_unsealed_2020 | Annual | Pop1_PreWilting_QC | V2_MLnoState | 14250 | 0.8980 | 0.8448 | 0.9291 | 0.9886 | 0.9074 | 1.1120 |
| 2020 | post_hoc_unsealed_2020 | Annual | Pop2_Specific_Assimilable | B2_train_CDF | 13906 | 0.7818 | 0.6811 | 0.8667 | 0.9025 | 0.7192 | 1.2218 |
| 2020 | post_hoc_unsealed_2020 | Annual | Pop2_Specific_Assimilable | LGB_V2_Rem_ContextRep | 14250 | 0.8524 | 0.7669 | 0.9165 | 1.1441 | 0.9984 | 1.3446 |
| 2020 | post_hoc_unsealed_2020 | Annual | Pop2_Specific_Assimilable | V2_sansEtat | 14246 | 0.9563 | 0.9362 | 0.9701 | 0.9536 | 0.9153 | 1.0084 |
| 2020 | post_hoc_unsealed_2020 | Annual | Pop2_Specific_Assimilable | V2_MLnoState | 14250 | 0.9079 | 0.8574 | 0.9341 | 0.9785 | 0.9083 | 1.0908 |
| 2020 | post_hoc_unsealed_2020 | Annual | Pop4_Common2_V2_B2train | B2_train_CDF | 13712 | 0.7926 | 0.6976 | 0.8706 | 0.8332 | 0.6763 | 1.1085 |
| 2020 | post_hoc_unsealed_2020 | Annual | Pop4_Common2_V2_B2train | LGB_V2_Rem_ContextRep | 13712 | 0.8669 | 0.7807 | 0.9234 | 1.1356 | 0.9930 | 1.3717 |
| 2020 | post_hoc_unsealed_2020 | Annual | Pop4_Common2_V2_B2train | V2_sansEtat | 13712 | 0.9660 | 0.9502 | 0.9755 | 0.9626 | 0.9265 | 1.0139 |
| 2020 | post_hoc_unsealed_2020 | Annual | Pop4_Common2_V2_B2train | V2_MLnoState | 13712 | 0.9240 | 0.8827 | 0.9441 | 0.9712 | 0.9022 | 1.0647 |
| 2019 | validation_2019 | JJA | Pop1_PreWilting_QC | B2_train_CDF | 13867 | 0.8877 | 0.8303 | 0.9268 | 1.2679 | 0.9209 | 1.7785 |
| 2019 | validation_2019 | JJA | Pop1_PreWilting_QC | LGB_V2_Rem_ContextRep | 14211 | 0.7413 | 0.5594 | 0.8490 | 1.1563 | 0.8986 | 1.4869 |
| 2019 | validation_2019 | JJA | Pop1_PreWilting_QC | V2_sansEtat | 14211 | 0.9027 | 0.8216 | 0.9426 | 0.8493 | 0.7330 | 0.9241 |
| 2019 | validation_2019 | JJA | Pop1_PreWilting_QC | V2_MLnoState | 14211 | 0.7767 | 0.6092 | 0.8679 | 1.0587 | 0.8525 | 1.2542 |
| 2019 | validation_2019 | JJA | Pop2_Specific_Assimilable | B2_train_CDF | 10147 | 0.9158 | 0.8622 | 0.9564 | 1.3286 | 0.9803 | 1.8336 |
| 2019 | validation_2019 | JJA | Pop2_Specific_Assimilable | LGB_V2_Rem_ContextRep | 10046 | 0.7422 | 0.5089 | 0.8690 | 1.0841 | 0.8912 | 1.3539 |
| 2019 | validation_2019 | JJA | Pop2_Specific_Assimilable | V2_sansEtat | 13485 | 0.9066 | 0.8330 | 0.9446 | 0.8583 | 0.7508 | 0.9291 |
| 2019 | validation_2019 | JJA | Pop2_Specific_Assimilable | V2_MLnoState | 11403 | 0.7438 | 0.5173 | 0.8696 | 0.9842 | 0.7895 | 1.1343 |
| 2019 | validation_2019 | JJA | Pop4_Common2_V2_B2train | B2_train_CDF | 5758 | 0.9088 | 0.8556 | 0.9509 | 1.1930 | 0.8634 | 1.5929 |
| 2019 | validation_2019 | JJA | Pop4_Common2_V2_B2train | LGB_V2_Rem_ContextRep | 5758 | 0.8204 | 0.6214 | 0.9009 | 1.1613 | 0.9818 | 1.4586 |
| 2019 | validation_2019 | JJA | Pop4_Common2_V2_B2train | V2_sansEtat | 5758 | 0.9368 | 0.8609 | 0.9687 | 0.9237 | 0.8546 | 0.9980 |
| 2019 | validation_2019 | JJA | Pop4_Common2_V2_B2train | V2_MLnoState | 5758 | 0.8423 | 0.6920 | 0.9169 | 1.1606 | 1.0295 | 1.3246 |
| 2019 | validation_2019 | Annual | Pop1_PreWilting_QC | B2_train_CDF | 13906 | 0.7849 | 0.6723 | 0.8761 | 0.9905 | 0.7396 | 1.4020 |
| 2019 | validation_2019 | Annual | Pop1_PreWilting_QC | LGB_V2_Rem_ContextRep | 14250 | 0.8486 | 0.7726 | 0.9130 | 1.2021 | 1.0112 | 1.4244 |
| 2019 | validation_2019 | Annual | Pop1_PreWilting_QC | V2_sansEtat | 14250 | 0.9611 | 0.9466 | 0.9714 | 0.9662 | 0.9190 | 1.0103 |
| 2019 | validation_2019 | Annual | Pop1_PreWilting_QC | V2_MLnoState | 14250 | 0.9157 | 0.8852 | 0.9390 | 1.0102 | 0.8904 | 1.1131 |
| 2019 | validation_2019 | Annual | Pop2_Specific_Assimilable | B2_train_CDF | 13906 | 0.7939 | 0.6670 | 0.8809 | 0.8919 | 0.6939 | 1.1681 |
| 2019 | validation_2019 | Annual | Pop2_Specific_Assimilable | LGB_V2_Rem_ContextRep | 14250 | 0.8666 | 0.7934 | 0.9195 | 1.1477 | 0.9918 | 1.3198 |
| 2019 | validation_2019 | Annual | Pop2_Specific_Assimilable | V2_sansEtat | 14250 | 0.9615 | 0.9472 | 0.9715 | 0.9667 | 0.9209 | 1.0103 |
| 2019 | validation_2019 | Annual | Pop2_Specific_Assimilable | V2_MLnoState | 14250 | 0.9216 | 0.8937 | 0.9420 | 0.9907 | 0.8888 | 1.0801 |
| 2019 | validation_2019 | Annual | Pop4_Common2_V2_B2train | B2_train_CDF | 13892 | 0.7977 | 0.6741 | 0.8825 | 0.8301 | 0.6576 | 1.0982 |
| 2019 | validation_2019 | Annual | Pop4_Common2_V2_B2train | LGB_V2_Rem_ContextRep | 13892 | 0.8827 | 0.8248 | 0.9240 | 1.1066 | 0.9746 | 1.3192 |
| 2019 | validation_2019 | Annual | Pop4_Common2_V2_B2train | V2_sansEtat | 13892 | 0.9686 | 0.9545 | 0.9771 | 0.9738 | 0.9253 | 1.0280 |
| 2019 | validation_2019 | Annual | Pop4_Common2_V2_B2train | V2_MLnoState | 13892 | 0.9337 | 0.9109 | 0.9505 | 0.9842 | 0.8894 | 1.0780 |

### 6.4 Passages AM et PM séparés en JJA et Annuel (`reports/phase6/blocA_am_pm_seasonal_metrics.csv`, extrait V2 et B2-train)

| year | eval_status | pass | season | population | model | n_obs | bias | rmse | r_anom_with_smap_raw | std_anom_ratio |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2020 | post_hoc_unsealed_2020 | AM | JJA | Pop1_PreWilting_QC | B2_train_CDF | 516458 | 0.0029 | 0.0219 | 0.7440 | 1.1541 |
| 2020 | post_hoc_unsealed_2020 | AM | JJA | Pop1_PreWilting_QC | LGB_V2_Rem_ContextRep | 544604 | 0.0016 | 0.0142 | 0.7062 | 1.3454 |
| 2020 | post_hoc_unsealed_2020 | AM | JJA | Pop1_PreWilting_QC | V2_sansEtat | 544604 | 0.0365 | 0.0519 | 0.9492 | 0.9335 |
| 2020 | post_hoc_unsealed_2020 | AM | JJA | Pop1_PreWilting_QC | V2_MLnoState | 544604 | 0.0031 | 0.0223 | 0.7732 | 1.2142 |
| 2020 | post_hoc_unsealed_2020 | AM | JJA | Pop2_Specific_Assimilable | B2_train_CDF | 238065 | 0.0067 | 0.0287 | 0.7424 | 1.0943 |
| 2020 | post_hoc_unsealed_2020 | AM | JJA | Pop2_Specific_Assimilable | LGB_V2_Rem_ContextRep | 234405 | 0.0046 | 0.0183 | 0.7105 | 1.3565 |
| 2020 | post_hoc_unsealed_2020 | AM | JJA | Pop2_Specific_Assimilable | V2_sansEtat | 513387 | 0.0409 | 0.0523 | 0.9471 | 0.9326 |
| 2020 | post_hoc_unsealed_2020 | AM | JJA | Pop2_Specific_Assimilable | V2_MLnoState | 255638 | 0.0038 | 0.0266 | 0.7657 | 1.2052 |
| 2020 | post_hoc_unsealed_2020 | AM | JJA | Pop4_Common2_V2_B2train | B2_train_CDF | 175564 | 1.308e-04 | 0.0274 | 0.7519 | 1.0725 |
| 2020 | post_hoc_unsealed_2020 | AM | JJA | Pop4_Common2_V2_B2train | LGB_V2_Rem_ContextRep | 175564 | 0.0039 | 0.0192 | 0.7060 | 1.4337 |
| 2020 | post_hoc_unsealed_2020 | AM | JJA | Pop4_Common2_V2_B2train | V2_sansEtat | 175564 | 0.0089 | 0.0412 | 0.9652 | 0.9733 |
| 2020 | post_hoc_unsealed_2020 | AM | JJA | Pop4_Common2_V2_B2train | V2_MLnoState | 175564 | -0.0076 | 0.0278 | 0.7733 | 1.3277 |
| 2020 | post_hoc_unsealed_2020 | AM | Annual | Pop1_PreWilting_QC | B2_train_CDF | 1899676 | 0.0228 | 0.0440 | 0.7766 | 0.7469 |
| 2020 | post_hoc_unsealed_2020 | AM | Annual | Pop1_PreWilting_QC | LGB_V2_Rem_ContextRep | 2049385 | 0.0071 | 0.0279 | 0.9003 | 1.1223 |
| 2020 | post_hoc_unsealed_2020 | AM | Annual | Pop1_PreWilting_QC | V2_sansEtat | 2049385 | 0.0164 | 0.0491 | 0.9837 | 0.9610 |
| 2020 | post_hoc_unsealed_2020 | AM | Annual | Pop1_PreWilting_QC | V2_MLnoState | 2049385 | 0.0134 | 0.0389 | 0.9452 | 0.9571 |
| 2020 | post_hoc_unsealed_2020 | AM | Annual | Pop2_Specific_Assimilable | B2_train_CDF | 1557231 | 0.0284 | 0.0478 | 0.7971 | 0.7064 |
| 2020 | post_hoc_unsealed_2020 | AM | Annual | Pop2_Specific_Assimilable | LGB_V2_Rem_ContextRep | 1457951 | 0.0100 | 0.0323 | 0.9206 | 1.0695 |
| 2020 | post_hoc_unsealed_2020 | AM | Annual | Pop2_Specific_Assimilable | V2_sansEtat | 1983835 | 0.0184 | 0.0489 | 0.9835 | 0.9595 |
| 2020 | post_hoc_unsealed_2020 | AM | Annual | Pop2_Specific_Assimilable | V2_MLnoState | 1686569 | 0.0161 | 0.0420 | 0.9492 | 0.9484 |
| 2020 | post_hoc_unsealed_2020 | AM | Annual | Pop4_Common2_V2_B2train | B2_train_CDF | 1305104 | 0.0228 | 0.0428 | 0.8134 | 0.6755 |
| 2020 | post_hoc_unsealed_2020 | AM | Annual | Pop4_Common2_V2_B2train | LGB_V2_Rem_ContextRep | 1305104 | 0.0103 | 0.0332 | 0.9231 | 1.0676 |
| 2020 | post_hoc_unsealed_2020 | AM | Annual | Pop4_Common2_V2_B2train | V2_sansEtat | 1305104 | -0.0011 | 0.0447 | 0.9854 | 0.9605 |
| 2020 | post_hoc_unsealed_2020 | AM | Annual | Pop4_Common2_V2_B2train | V2_MLnoState | 1305104 | 0.0094 | 0.0397 | 0.9526 | 0.9403 |
| 2020 | post_hoc_unsealed_2020 | PM | JJA | Pop1_PreWilting_QC | B2_train_CDF | 479427 | -0.0024 | 0.0286 | 0.7447 | 1.1184 |
| 2020 | post_hoc_unsealed_2020 | PM | JJA | Pop1_PreWilting_QC | LGB_V2_Rem_ContextRep | 500540 | 0.0011 | 0.0165 | 0.6477 | 1.1732 |
| 2020 | post_hoc_unsealed_2020 | PM | JJA | Pop1_PreWilting_QC | V2_sansEtat | 500540 | 0.0379 | 0.0563 | 0.9375 | 0.9227 |
| 2020 | post_hoc_unsealed_2020 | PM | JJA | Pop1_PreWilting_QC | V2_MLnoState | 500540 | 0.0029 | 0.0244 | 0.7363 | 1.1262 |
| 2020 | post_hoc_unsealed_2020 | PM | JJA | Pop2_Specific_Assimilable | B2_train_CDF | 178687 | 0.0057 | 0.0384 | 0.7593 | 1.1001 |
| 2020 | post_hoc_unsealed_2020 | PM | JJA | Pop2_Specific_Assimilable | LGB_V2_Rem_ContextRep | 206146 | 0.0052 | 0.0220 | 0.6672 | 1.1755 |
| 2020 | post_hoc_unsealed_2020 | PM | JJA | Pop2_Specific_Assimilable | V2_sansEtat | 466114 | 0.0436 | 0.0568 | 0.9362 | 0.9205 |
| 2020 | post_hoc_unsealed_2020 | PM | JJA | Pop2_Specific_Assimilable | V2_MLnoState | 239182 | 0.0043 | 0.0292 | 0.7291 | 1.1293 |
| 2020 | post_hoc_unsealed_2020 | PM | JJA | Pop4_Common2_V2_B2train | B2_train_CDF | 125912 | -0.0076 | 0.0355 | 0.7901 | 1.0034 |
| 2020 | post_hoc_unsealed_2020 | PM | JJA | Pop4_Common2_V2_B2train | LGB_V2_Rem_ContextRep | 125912 | 0.0068 | 0.0247 | 0.6763 | 1.2727 |
| 2020 | post_hoc_unsealed_2020 | PM | JJA | Pop4_Common2_V2_B2train | V2_sansEtat | 125912 | 0.0112 | 0.0522 | 0.9606 | 0.9794 |
| 2020 | post_hoc_unsealed_2020 | PM | JJA | Pop4_Common2_V2_B2train | V2_MLnoState | 125912 | -0.0066 | 0.0313 | 0.7575 | 1.2577 |
| 2020 | post_hoc_unsealed_2020 | PM | Annual | Pop1_PreWilting_QC | B2_train_CDF | 1791346 | 0.0105 | 0.0440 | 0.7624 | 0.9299 |
| 2020 | post_hoc_unsealed_2020 | PM | Annual | Pop1_PreWilting_QC | LGB_V2_Rem_ContextRep | 1927137 | 0.0055 | 0.0251 | 0.8483 | 1.1912 |
| 2020 | post_hoc_unsealed_2020 | PM | Annual | Pop1_PreWilting_QC | V2_sansEtat | 1927137 | 0.0155 | 0.0508 | 0.9763 | 0.9853 |
| 2020 | post_hoc_unsealed_2020 | PM | Annual | Pop1_PreWilting_QC | V2_MLnoState | 1927137 | 0.0127 | 0.0394 | 0.9234 | 0.9795 |
| 2020 | post_hoc_unsealed_2020 | PM | Annual | Pop2_Specific_Assimilable | B2_train_CDF | 1370126 | 0.0177 | 0.0475 | 0.7935 | 0.8509 |
| 2020 | post_hoc_unsealed_2020 | PM | Annual | Pop2_Specific_Assimilable | LGB_V2_Rem_ContextRep | 1350800 | 0.0084 | 0.0291 | 0.8807 | 1.1229 |
| 2020 | post_hoc_unsealed_2020 | PM | Annual | Pop2_Specific_Assimilable | V2_sansEtat | 1850506 | 0.0181 | 0.0506 | 0.9758 | 0.9824 |
| 2020 | post_hoc_unsealed_2020 | PM | Annual | Pop2_Specific_Assimilable | V2_MLnoState | 1592127 | 0.0154 | 0.0424 | 0.9317 | 0.9709 |
| 2020 | post_hoc_unsealed_2020 | PM | Annual | Pop4_Common2_V2_B2train | B2_train_CDF | 1145945 | 0.0093 | 0.0415 | 0.8070 | 0.8213 |
| 2020 | post_hoc_unsealed_2020 | PM | Annual | Pop4_Common2_V2_B2train | LGB_V2_Rem_ContextRep | 1145945 | 0.0093 | 0.0307 | 0.8923 | 1.1159 |
| 2020 | post_hoc_unsealed_2020 | PM | Annual | Pop4_Common2_V2_B2train | V2_sansEtat | 1145945 | -0.0038 | 0.0464 | 0.9818 | 0.9855 |
| 2020 | post_hoc_unsealed_2020 | PM | Annual | Pop4_Common2_V2_B2train | V2_MLnoState | 1145945 | 0.0089 | 0.0399 | 0.9443 | 0.9553 |
| 2019 | validation_2019 | AM | JJA | Pop1_PreWilting_QC | B2_train_CDF | 321395 | 0.0028 | 0.0259 | 0.8193 | 1.2725 |
| 2019 | validation_2019 | AM | JJA | Pop1_PreWilting_QC | LGB_V2_Rem_ContextRep | 339703 | 6.435e-04 | 0.0162 | 0.8604 | 1.3548 |
| 2019 | validation_2019 | AM | JJA | Pop1_PreWilting_QC | V2_sansEtat | 339703 | 0.0353 | 0.0493 | 0.9727 | 0.9085 |
| 2019 | validation_2019 | AM | JJA | Pop1_PreWilting_QC | V2_MLnoState | 339703 | 0.0046 | 0.0252 | 0.9136 | 1.1655 |
| 2019 | validation_2019 | AM | JJA | Pop2_Specific_Assimilable | B2_train_CDF | 146830 | 0.0140 | 0.0321 | 0.8102 | 1.1862 |
| 2019 | validation_2019 | AM | JJA | Pop2_Specific_Assimilable | LGB_V2_Rem_ContextRep | 142011 | 0.0055 | 0.0211 | 0.8500 | 1.2520 |
| 2019 | validation_2019 | AM | JJA | Pop2_Specific_Assimilable | V2_sansEtat | 315611 | 0.0405 | 0.0499 | 0.9741 | 0.9090 |
| 2019 | validation_2019 | AM | JJA | Pop2_Specific_Assimilable | V2_MLnoState | 166977 | 0.0135 | 0.0301 | 0.9001 | 1.1150 |
| 2019 | validation_2019 | AM | JJA | Pop4_Common2_V2_B2train | B2_train_CDF | 96644 | 0.0096 | 0.0336 | 0.7974 | 1.1001 |
| 2019 | validation_2019 | AM | JJA | Pop4_Common2_V2_B2train | LGB_V2_Rem_ContextRep | 96644 | 0.0071 | 0.0235 | 0.8729 | 1.2941 |
| 2019 | validation_2019 | AM | JJA | Pop4_Common2_V2_B2train | V2_sansEtat | 96644 | 0.0202 | 0.0468 | 0.9832 | 0.9406 |
| 2019 | validation_2019 | AM | JJA | Pop4_Common2_V2_B2train | V2_MLnoState | 96644 | 0.0052 | 0.0310 | 0.9192 | 1.1738 |
| 2019 | validation_2019 | AM | Annual | Pop1_PreWilting_QC | B2_train_CDF | 1716515 | 0.0166 | 0.0425 | 0.7679 | 0.8021 |
| 2019 | validation_2019 | AM | Annual | Pop1_PreWilting_QC | LGB_V2_Rem_ContextRep | 1857921 | 0.0042 | 0.0290 | 0.9035 | 1.1168 |
| 2019 | validation_2019 | AM | Annual | Pop1_PreWilting_QC | V2_sansEtat | 1857921 | 0.0063 | 0.0465 | 0.9826 | 0.9549 |
| 2019 | validation_2019 | AM | Annual | Pop1_PreWilting_QC | V2_MLnoState | 1857921 | 0.0082 | 0.0366 | 0.9497 | 0.9558 |
| 2019 | validation_2019 | AM | Annual | Pop2_Specific_Assimilable | B2_train_CDF | 1454124 | 0.0221 | 0.0442 | 0.7922 | 0.7446 |
| 2019 | validation_2019 | AM | Annual | Pop2_Specific_Assimilable | LGB_V2_Rem_ContextRep | 1446560 | 0.0063 | 0.0322 | 0.9180 | 1.0694 |
| 2019 | validation_2019 | AM | Annual | Pop2_Specific_Assimilable | V2_sansEtat | 1790798 | 0.0082 | 0.0462 | 0.9826 | 0.9547 |
| 2019 | validation_2019 | AM | Annual | Pop2_Specific_Assimilable | V2_MLnoState | 1607674 | 0.0104 | 0.0385 | 0.9519 | 0.9430 |
| 2019 | validation_2019 | AM | Annual | Pop4_Common2_V2_B2train | B2_train_CDF | 1269540 | 0.0179 | 0.0405 | 0.8039 | 0.7169 |
| 2019 | validation_2019 | AM | Annual | Pop4_Common2_V2_B2train | LGB_V2_Rem_ContextRep | 1269540 | 0.0068 | 0.0334 | 0.9230 | 1.0596 |
| 2019 | validation_2019 | AM | Annual | Pop4_Common2_V2_B2train | V2_sansEtat | 1269540 | -0.0069 | 0.0453 | 0.9833 | 0.9551 |
| 2019 | validation_2019 | AM | Annual | Pop4_Common2_V2_B2train | V2_MLnoState | 1269540 | 0.0058 | 0.0374 | 0.9549 | 0.9353 |
| 2019 | validation_2019 | PM | JJA | Pop1_PreWilting_QC | B2_train_CDF | 286507 | -0.0017 | 0.0313 | 0.7737 | 1.3828 |
| 2019 | validation_2019 | PM | JJA | Pop1_PreWilting_QC | LGB_V2_Rem_ContextRep | 299175 | -4.710e-04 | 0.0158 | 0.6082 | 1.2812 |
| 2019 | validation_2019 | PM | JJA | Pop1_PreWilting_QC | V2_sansEtat | 299175 | 0.0370 | 0.0530 | 0.9274 | 0.9211 |
| 2019 | validation_2019 | PM | JJA | Pop1_PreWilting_QC | V2_MLnoState | 299175 | 0.0036 | 0.0254 | 0.6967 | 1.1533 |
| 2019 | validation_2019 | PM | JJA | Pop2_Specific_Assimilable | B2_train_CDF | 105419 | 0.0179 | 0.0370 | 0.7709 | 1.3086 |
| 2019 | validation_2019 | PM | JJA | Pop2_Specific_Assimilable | LGB_V2_Rem_ContextRep | 119341 | 0.0038 | 0.0204 | 0.6492 | 1.1597 |
| 2019 | validation_2019 | PM | JJA | Pop2_Specific_Assimilable | V2_sansEtat | 276028 | 0.0430 | 0.0536 | 0.9279 | 0.9263 |
| 2019 | validation_2019 | PM | JJA | Pop2_Specific_Assimilable | V2_MLnoState | 140886 | 0.0123 | 0.0303 | 0.7387 | 1.0575 |
| 2019 | validation_2019 | PM | JJA | Pop4_Common2_V2_B2train | B2_train_CDF | 63682 | 0.0077 | 0.0334 | 0.8031 | 1.1357 |
| 2019 | validation_2019 | PM | JJA | Pop4_Common2_V2_B2train | LGB_V2_Rem_ContextRep | 63682 | 0.0081 | 0.0239 | 0.7824 | 1.1618 |
| 2019 | validation_2019 | PM | JJA | Pop4_Common2_V2_B2train | V2_sansEtat | 63682 | 0.0240 | 0.0538 | 0.9701 | 0.9873 |
| 2019 | validation_2019 | PM | JJA | Pop4_Common2_V2_B2train | V2_MLnoState | 63682 | 0.0088 | 0.0302 | 0.8074 | 1.1750 |
| 2019 | validation_2019 | PM | Annual | Pop1_PreWilting_QC | B2_train_CDF | 1667759 | 0.0039 | 0.0422 | 0.7383 | 0.9589 |
| 2019 | validation_2019 | PM | Annual | Pop1_PreWilting_QC | LGB_V2_Rem_ContextRep | 1802878 | 0.0035 | 0.0271 | 0.8451 | 1.1770 |
| 2019 | validation_2019 | PM | Annual | Pop1_PreWilting_QC | V2_sansEtat | 1802878 | 0.0054 | 0.0476 | 0.9789 | 0.9776 |
| 2019 | validation_2019 | PM | Annual | Pop1_PreWilting_QC | V2_MLnoState | 1802878 | 0.0076 | 0.0370 | 0.9273 | 0.9721 |
| 2019 | validation_2019 | PM | Annual | Pop2_Specific_Assimilable | B2_train_CDF | 1333410 | 0.0110 | 0.0422 | 0.7761 | 0.8555 |
| 2019 | validation_2019 | PM | Annual | Pop2_Specific_Assimilable | LGB_V2_Rem_ContextRep | 1401445 | 0.0056 | 0.0299 | 0.8755 | 1.1156 |
| 2019 | validation_2019 | PM | Annual | Pop2_Specific_Assimilable | V2_sansEtat | 1730836 | 0.0077 | 0.0471 | 0.9787 | 0.9770 |
| 2019 | validation_2019 | PM | Annual | Pop2_Specific_Assimilable | V2_MLnoState | 1565909 | 0.0098 | 0.0387 | 0.9354 | 0.9607 |
| 2019 | validation_2019 | PM | Annual | Pop4_Common2_V2_B2train | B2_train_CDF | 1168615 | 0.0055 | 0.0385 | 0.7881 | 0.8328 |
| 2019 | validation_2019 | PM | Annual | Pop4_Common2_V2_B2train | LGB_V2_Rem_ContextRep | 1168615 | 0.0067 | 0.0319 | 0.8959 | 1.0980 |
| 2019 | validation_2019 | PM | Annual | Pop4_Common2_V2_B2train | V2_sansEtat | 1168615 | -0.0087 | 0.0464 | 0.9829 | 0.9770 |
| 2019 | validation_2019 | PM | Annual | Pop4_Common2_V2_B2train | V2_MLnoState | 1168615 | 0.0061 | 0.0370 | 0.9469 | 0.9496 |

### 6.5 Effet de la lacune SMAP du 20 juin au 22 juillet (`reports/phase6/blocA_smap_gap_jja_effect.csv`, extrait V2 et B2-train)

| year | eval_status | scenario | population | model | n_unique_dates_jja | n_obs | bias | rmse | r_anom_pooled | std_anom_ratio_pooled | r_anom_pixel_med |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2020 | post_hoc_unsealed_2020 | JJA_actual | Pop1_PreWilting_QC | B2_train_CDF | 91 | 995885 | 3.524e-04 | 0.0253 | 0.7489 | 1.1256 | 0.8457 |
| 2020 | post_hoc_unsealed_2020 | JJA_actual | Pop1_PreWilting_QC | LGB_V2_Rem_ContextRep | 91 | 1045144 | 0.0014 | 0.0153 | 0.6406 | 1.1180 | 0.6022 |
| 2020 | post_hoc_unsealed_2020 | JJA_actual | Pop1_PreWilting_QC | V2_sansEtat | 91 | 1045144 | 0.0371 | 0.0540 | 0.8893 | 0.8499 | 0.8718 |
| 2020 | post_hoc_unsealed_2020 | JJA_actual | Pop1_PreWilting_QC | V2_MLnoState | 91 | 1045144 | 0.0030 | 0.0233 | 0.7096 | 1.0415 | 0.6467 |
| 2020 | post_hoc_unsealed_2020 | JJA_actual | Pop2_Specific_Assimilable | B2_train_CDF | 91 | 416752 | 0.0063 | 0.0332 | 0.7439 | 1.0989 | 0.8909 |
| 2020 | post_hoc_unsealed_2020 | JJA_actual | Pop2_Specific_Assimilable | LGB_V2_Rem_ContextRep | 91 | 440551 | 0.0049 | 0.0201 | 0.6452 | 1.1586 | 0.5504 |
| 2020 | post_hoc_unsealed_2020 | JJA_actual | Pop2_Specific_Assimilable | V2_sansEtat | 91 | 979501 | 0.0422 | 0.0545 | 0.8917 | 0.8623 | 0.8730 |
| 2020 | post_hoc_unsealed_2020 | JJA_actual | Pop2_Specific_Assimilable | V2_MLnoState | 91 | 494820 | 0.0040 | 0.0279 | 0.7010 | 1.0599 | 0.5957 |
| 2020 | post_hoc_unsealed_2020 | JJA_actual | Pop4_Common2_V2_B2train | B2_train_CDF | 91 | 301476 | -0.0031 | 0.0310 | 0.7621 | 1.0432 | 0.8867 |
| 2020 | post_hoc_unsealed_2020 | JJA_actual | Pop4_Common2_V2_B2train | LGB_V2_Rem_ContextRep | 91 | 301476 | 0.0051 | 0.0217 | 0.6658 | 1.2961 | 0.5659 |
| 2020 | post_hoc_unsealed_2020 | JJA_actual | Pop4_Common2_V2_B2train | V2_sansEtat | 91 | 301476 | 0.0098 | 0.0461 | 0.9191 | 0.9558 | 0.8851 |
| 2020 | post_hoc_unsealed_2020 | JJA_actual | Pop4_Common2_V2_B2train | V2_MLnoState | 91 | 301476 | -0.0072 | 0.0293 | 0.7368 | 1.2413 | 0.6416 |
| 2020 | post_hoc_unsealed_2020 | JJA_2020_masked_0620_0722 | Pop1_PreWilting_QC | B2_train_CDF | 58 | 636414 | -0.0023 | 0.0272 | 0.7567 | 1.2132 | 0.8985 |
| 2020 | post_hoc_unsealed_2020 | JJA_2020_masked_0620_0722 | Pop1_PreWilting_QC | LGB_V2_Rem_ContextRep | 58 | 668353 | 7.499e-04 | 0.0155 | 0.7206 | 1.0519 | 0.6707 |
| 2020 | post_hoc_unsealed_2020 | JJA_2020_masked_0620_0722 | Pop1_PreWilting_QC | V2_sansEtat | 58 | 668353 | 0.0338 | 0.0523 | 0.8955 | 0.8497 | 0.8673 |
| 2020 | post_hoc_unsealed_2020 | JJA_2020_masked_0620_0722 | Pop1_PreWilting_QC | V2_MLnoState | 58 | 668353 | 0.0012 | 0.0236 | 0.7791 | 0.9734 | 0.7018 |
| 2020 | post_hoc_unsealed_2020 | JJA_2020_masked_0620_0722 | Pop2_Specific_Assimilable | B2_train_CDF | 58 | 271735 | 0.0022 | 0.0351 | 0.7568 | 1.1229 | 0.9160 |
| 2020 | post_hoc_unsealed_2020 | JJA_2020_masked_0620_0722 | Pop2_Specific_Assimilable | LGB_V2_Rem_ContextRep | 58 | 296592 | 0.0040 | 0.0201 | 0.7361 | 1.0810 | 0.6512 |
| 2020 | post_hoc_unsealed_2020 | JJA_2020_masked_0620_0722 | Pop2_Specific_Assimilable | V2_sansEtat | 58 | 627917 | 0.0385 | 0.0526 | 0.8970 | 0.8629 | 0.8662 |
| 2020 | post_hoc_unsealed_2020 | JJA_2020_masked_0620_0722 | Pop2_Specific_Assimilable | V2_MLnoState | 58 | 325322 | 0.0014 | 0.0284 | 0.7884 | 0.9915 | 0.6843 |
| 2020 | post_hoc_unsealed_2020 | JJA_2020_masked_0620_0722 | Pop4_Common2_V2_B2train | B2_train_CDF | 58 | 201071 | -0.0080 | 0.0335 | 0.7784 | 1.0597 | 0.9167 |
| 2020 | post_hoc_unsealed_2020 | JJA_2020_masked_0620_0722 | Pop4_Common2_V2_B2train | LGB_V2_Rem_ContextRep | 58 | 201071 | 0.0047 | 0.0220 | 0.7626 | 1.1701 | 0.7058 |
| 2020 | post_hoc_unsealed_2020 | JJA_2020_masked_0620_0722 | Pop4_Common2_V2_B2train | V2_sansEtat | 58 | 201071 | 0.0060 | 0.0455 | 0.9265 | 0.9490 | 0.8950 |
| 2020 | post_hoc_unsealed_2020 | JJA_2020_masked_0620_0722 | Pop4_Common2_V2_B2train | V2_MLnoState | 58 | 201071 | -0.0081 | 0.0304 | 0.8267 | 1.1023 | 0.7701 |
| 2019 | validation_2019 | JJA_actual | Pop1_PreWilting_QC | B2_train_CDF | 55 | 607902 | 6.700e-04 | 0.0286 | 0.7913 | 1.2724 | 0.8877 |
| 2019 | validation_2019 | JJA_actual | Pop1_PreWilting_QC | LGB_V2_Rem_ContextRep | 55 | 638878 | 1.216e-04 | 0.0160 | 0.7315 | 1.2034 | 0.7413 |
| 2019 | validation_2019 | JJA_actual | Pop1_PreWilting_QC | V2_sansEtat | 55 | 638878 | 0.0361 | 0.0511 | 0.9026 | 0.8432 | 0.9027 |
| 2019 | validation_2019 | JJA_actual | Pop1_PreWilting_QC | V2_MLnoState | 55 | 638878 | 0.0041 | 0.0253 | 0.7947 | 1.0558 | 0.7767 |
| 2019 | validation_2019 | JJA_actual | Pop2_Specific_Assimilable | B2_train_CDF | 55 | 252249 | 0.0156 | 0.0343 | 0.7885 | 1.1912 | 0.9158 |
| 2019 | validation_2019 | JJA_actual | Pop2_Specific_Assimilable | LGB_V2_Rem_ContextRep | 55 | 261352 | 0.0048 | 0.0208 | 0.7527 | 1.1285 | 0.7422 |
| 2019 | validation_2019 | JJA_actual | Pop2_Specific_Assimilable | V2_sansEtat | 55 | 591639 | 0.0417 | 0.0517 | 0.9121 | 0.8565 | 0.9066 |
| 2019 | validation_2019 | JJA_actual | Pop2_Specific_Assimilable | V2_MLnoState | 55 | 307863 | 0.0130 | 0.0302 | 0.7969 | 0.9991 | 0.7438 |
| 2019 | validation_2019 | JJA_actual | Pop4_Common2_V2_B2train | B2_train_CDF | 55 | 160326 | 0.0089 | 0.0335 | 0.7906 | 1.0963 | 0.9088 |
| 2019 | validation_2019 | JJA_actual | Pop4_Common2_V2_B2train | LGB_V2_Rem_ContextRep | 55 | 160326 | 0.0075 | 0.0237 | 0.8197 | 1.2064 | 0.8204 |
| 2019 | validation_2019 | JJA_actual | Pop4_Common2_V2_B2train | V2_sansEtat | 55 | 160326 | 0.0217 | 0.0497 | 0.9400 | 0.9281 | 0.9368 |
| 2019 | validation_2019 | JJA_actual | Pop4_Common2_V2_B2train | V2_MLnoState | 55 | 160326 | 0.0066 | 0.0307 | 0.8660 | 1.1360 | 0.8423 |
| 2019 | validation_2019 | JJA_2019_outside_0620_0722 | Pop1_PreWilting_QC | B2_train_CDF | 55 | 607902 | 6.700e-04 | 0.0286 | 0.7913 | 1.2724 | 0.8877 |
| 2019 | validation_2019 | JJA_2019_outside_0620_0722 | Pop1_PreWilting_QC | LGB_V2_Rem_ContextRep | 55 | 638878 | 1.216e-04 | 0.0160 | 0.7315 | 1.2034 | 0.7413 |
| 2019 | validation_2019 | JJA_2019_outside_0620_0722 | Pop1_PreWilting_QC | V2_sansEtat | 55 | 638878 | 0.0361 | 0.0511 | 0.9026 | 0.8432 | 0.9027 |
| 2019 | validation_2019 | JJA_2019_outside_0620_0722 | Pop1_PreWilting_QC | V2_MLnoState | 55 | 638878 | 0.0041 | 0.0253 | 0.7947 | 1.0558 | 0.7767 |
| 2019 | validation_2019 | JJA_2019_outside_0620_0722 | Pop2_Specific_Assimilable | B2_train_CDF | 55 | 252249 | 0.0156 | 0.0343 | 0.7885 | 1.1912 | 0.9158 |
| 2019 | validation_2019 | JJA_2019_outside_0620_0722 | Pop2_Specific_Assimilable | LGB_V2_Rem_ContextRep | 55 | 261352 | 0.0048 | 0.0208 | 0.7527 | 1.1285 | 0.7422 |
| 2019 | validation_2019 | JJA_2019_outside_0620_0722 | Pop2_Specific_Assimilable | V2_sansEtat | 55 | 591639 | 0.0417 | 0.0517 | 0.9121 | 0.8565 | 0.9066 |
| 2019 | validation_2019 | JJA_2019_outside_0620_0722 | Pop2_Specific_Assimilable | V2_MLnoState | 55 | 307863 | 0.0130 | 0.0302 | 0.7969 | 0.9991 | 0.7438 |
| 2019 | validation_2019 | JJA_2019_outside_0620_0722 | Pop4_Common2_V2_B2train | B2_train_CDF | 55 | 160326 | 0.0089 | 0.0335 | 0.7906 | 1.0963 | 0.9088 |
| 2019 | validation_2019 | JJA_2019_outside_0620_0722 | Pop4_Common2_V2_B2train | LGB_V2_Rem_ContextRep | 55 | 160326 | 0.0075 | 0.0237 | 0.8197 | 1.2064 | 0.8204 |
| 2019 | validation_2019 | JJA_2019_outside_0620_0722 | Pop4_Common2_V2_B2train | V2_sansEtat | 55 | 160326 | 0.0217 | 0.0497 | 0.9400 | 0.9281 | 0.9368 |
| 2019 | validation_2019 | JJA_2019_outside_0620_0722 | Pop4_Common2_V2_B2train | V2_MLnoState | 55 | 160326 | 0.0066 | 0.0307 | 0.8660 | 1.1360 | 0.8423 |

### 6.6 Priorité 2 — Contributions SHAP `context_representation` par saison (`reports/phase6/blocA_shap_context_rep_seasonal.csv`)

| year | eval_status | season | feature | mean_shap | std_shap | mean_abs_shap | median_shap |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2020 | post_hoc_unsealed_2020 | DJF | doy_sin | -0.0015 | 0.0043 | 0.0040 | -0.0025 |
| 2020 | post_hoc_unsealed_2020 | DJF | doy_cos | -7.627e-04 | 0.0018 | 0.0015 | -0.0011 |
| 2020 | post_hoc_unsealed_2020 | DJF | ssm_lag1 | -0.0071 | 0.0309 | 0.0279 | -0.0188 |
| 2020 | post_hoc_unsealed_2020 | DJF | ssm_rel_wilt_ref_lag1 | -0.0018 | 0.0051 | 0.0048 | -0.0036 |
| 2020 | post_hoc_unsealed_2020 | DJF | sum_context_representation | -0.0111 | 0.0349 | 0.0325 | -0.0225 |
| 2020 | post_hoc_unsealed_2020 | MAM | doy_sin | -0.0070 | 0.0032 | 0.0070 | -0.0064 |
| 2020 | post_hoc_unsealed_2020 | MAM | doy_cos | -2.575e-04 | 0.0024 | 0.0018 | -2.844e-04 |
| 2020 | post_hoc_unsealed_2020 | MAM | ssm_lag1 | -0.0023 | 0.0353 | 0.0313 | -0.0154 |
| 2020 | post_hoc_unsealed_2020 | MAM | ssm_rel_wilt_ref_lag1 | -5.951e-04 | 0.0055 | 0.0048 | -0.0021 |
| 2020 | post_hoc_unsealed_2020 | MAM | sum_context_representation | -0.0102 | 0.0422 | 0.0390 | -0.0245 |
| 2020 | post_hoc_unsealed_2020 | JJA | doy_sin | 0.0017 | 0.0035 | 0.0035 | 0.0030 |
| 2020 | post_hoc_unsealed_2020 | JJA | doy_cos | 0.0016 | 0.0015 | 0.0018 | 0.0015 |
| 2020 | post_hoc_unsealed_2020 | JJA | ssm_lag1 | 0.0311 | 0.0287 | 0.0377 | 0.0396 |
| 2020 | post_hoc_unsealed_2020 | JJA | ssm_rel_wilt_ref_lag1 | 0.0047 | 0.0045 | 0.0058 | 0.0058 |
| 2020 | post_hoc_unsealed_2020 | JJA | sum_context_representation | 0.0392 | 0.0338 | 0.0464 | 0.0504 |
| 2020 | post_hoc_unsealed_2020 | SON | doy_sin | 0.0056 | 0.0023 | 0.0056 | 0.0052 |
| 2020 | post_hoc_unsealed_2020 | SON | doy_cos | -0.0018 | 0.0020 | 0.0020 | -0.0015 |
| 2020 | post_hoc_unsealed_2020 | SON | ssm_lag1 | 0.0117 | 0.0306 | 0.0293 | 0.0191 |
| 2020 | post_hoc_unsealed_2020 | SON | ssm_rel_wilt_ref_lag1 | 0.0011 | 0.0051 | 0.0046 | 0.0016 |
| 2020 | post_hoc_unsealed_2020 | SON | sum_context_representation | 0.0166 | 0.0348 | 0.0342 | 0.0240 |
| 2020 | post_hoc_unsealed_2020 | Annual | doy_sin | -2.954e-04 | 0.0057 | 0.0050 | -3.262e-04 |
| 2020 | post_hoc_unsealed_2020 | Annual | doy_cos | -2.657e-04 | 0.0023 | 0.0018 | -4.024e-04 |
| 2020 | post_hoc_unsealed_2020 | Annual | ssm_lag1 | 0.0087 | 0.0348 | 0.0317 | 0.0071 |
| 2020 | post_hoc_unsealed_2020 | Annual | ssm_rel_wilt_ref_lag1 | 9.133e-04 | 0.0056 | 0.0050 | -7.535e-04 |
| 2020 | post_hoc_unsealed_2020 | Annual | sum_context_representation | 0.0091 | 0.0422 | 0.0382 | 0.0084 |
| 2019 | validation_2019 | DJF | doy_sin | -0.0014 | 0.0048 | 0.0043 | -0.0027 |
| 2019 | validation_2019 | DJF | doy_cos | -8.210e-04 | 0.0018 | 0.0016 | -0.0010 |
| 2019 | validation_2019 | DJF | ssm_lag1 | -0.0115 | 0.0274 | 0.0269 | -0.0215 |
| 2019 | validation_2019 | DJF | ssm_rel_wilt_ref_lag1 | -0.0025 | 0.0046 | 0.0048 | -0.0042 |
| 2019 | validation_2019 | DJF | sum_context_representation | -0.0163 | 0.0312 | 0.0314 | -0.0251 |
| 2019 | validation_2019 | MAM | doy_sin | -0.0070 | 0.0033 | 0.0070 | -0.0063 |
| 2019 | validation_2019 | MAM | doy_cos | -2.425e-04 | 0.0022 | 0.0017 | -1.906e-04 |
| 2019 | validation_2019 | MAM | ssm_lag1 | -0.0067 | 0.0300 | 0.0276 | -0.0166 |
| 2019 | validation_2019 | MAM | ssm_rel_wilt_ref_lag1 | -0.0018 | 0.0047 | 0.0044 | -0.0028 |
| 2019 | validation_2019 | MAM | sum_context_representation | -0.0157 | 0.0362 | 0.0352 | -0.0268 |
| 2019 | validation_2019 | JJA | doy_sin | 0.0018 | 0.0040 | 0.0041 | 0.0035 |
| 2019 | validation_2019 | JJA | doy_cos | 0.0020 | 0.0017 | 0.0021 | 0.0018 |
| 2019 | validation_2019 | JJA | ssm_lag1 | 0.0314 | 0.0252 | 0.0360 | 0.0368 |
| 2019 | validation_2019 | JJA | ssm_rel_wilt_ref_lag1 | 0.0046 | 0.0038 | 0.0054 | 0.0053 |
| 2019 | validation_2019 | JJA | sum_context_representation | 0.0398 | 0.0295 | 0.0445 | 0.0464 |
| 2019 | validation_2019 | SON | doy_sin | 0.0061 | 0.0027 | 0.0061 | 0.0057 |
| 2019 | validation_2019 | SON | doy_cos | -0.0015 | 0.0020 | 0.0019 | -0.0013 |
| 2019 | validation_2019 | SON | ssm_lag1 | 0.0068 | 0.0304 | 0.0268 | 0.0047 |
| 2019 | validation_2019 | SON | ssm_rel_wilt_ref_lag1 | 3.848e-04 | 0.0049 | 0.0043 | -0.0012 |
| 2019 | validation_2019 | SON | sum_context_representation | 0.0118 | 0.0333 | 0.0299 | 0.0096 |
| 2019 | validation_2019 | Annual | doy_sin | -3.771e-04 | 0.0062 | 0.0055 | -0.0012 |
| 2019 | validation_2019 | Annual | doy_cos | -3.490e-04 | 0.0023 | 0.0018 | -4.951e-04 |
| 2019 | validation_2019 | Annual | ssm_lag1 | 0.0023 | 0.0324 | 0.0287 | -0.0038 |
| 2019 | validation_2019 | Annual | ssm_rel_wilt_ref_lag1 | -2.693e-04 | 0.0052 | 0.0046 | -0.0016 |
| 2019 | validation_2019 | Annual | sum_context_representation | 0.0013 | 0.0392 | 0.0344 | -0.0044 |

### 6.7 Priorité 2 — Stratification JJA par distance au point de flétrissement et texture (`blocA_stratified_wilt_distance.csv`, `blocA_stratified_texture.csv`)

| year | eval_status | dist_wilt_class | model | n_obs | wilt_rejection_pct | bias | rmse | r_anom | std_anom_ratio |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2020 | post_hoc_unsealed_2020 | <0.00 | B2_train_CDF | 307246 | 77.7238 | 0.0129 | 0.0223 | 0.6795 | 1.3909 |
| 2020 | post_hoc_unsealed_2020 | <0.00 | LGB_V2_Rem_ContextRep | 327641 | 97.6056 | 0.0027 | 0.0108 | 0.7195 | 0.7481 |
| 2020 | post_hoc_unsealed_2020 | <0.00 | V2_sansEtat | 327641 | 0.1187 | 0.0670 | 0.0684 | 0.8529 | 0.7794 |
| 2020 | post_hoc_unsealed_2020 | [0.00,0.02) | B2_train_CDF | 297099 | 69.2557 | 0.0050 | 0.0202 | 0.7375 | 1.1901 |
| 2020 | post_hoc_unsealed_2020 | [0.00,0.02) | LGB_V2_Rem_ContextRep | 308769 | 76.8018 | 0.0022 | 0.0131 | 0.7606 | 0.8295 |
| 2020 | post_hoc_unsealed_2020 | [0.00,0.02) | V2_sansEtat | 308769 | 3.3449 | 0.0496 | 0.0542 | 0.8667 | 0.7911 |
| 2020 | post_hoc_unsealed_2020 | [0.02,0.05) | B2_train_CDF | 220377 | 39.3183 | -0.0039 | 0.0220 | 0.7714 | 0.9772 |
| 2020 | post_hoc_unsealed_2020 | [0.02,0.05) | LGB_V2_Rem_ContextRep | 230399 | 19.7683 | 0.0013 | 0.0166 | 0.7690 | 0.8401 |
| 2020 | post_hoc_unsealed_2020 | [0.02,0.05) | V2_sansEtat | 230399 | 13.0057 | 0.0220 | 0.0373 | 0.8895 | 0.8074 |
| 2020 | post_hoc_unsealed_2020 | [0.05,0.10) | B2_train_CDF | 136600 | 13.1117 | -0.0203 | 0.0338 | 0.7829 | 1.0835 |
| 2020 | post_hoc_unsealed_2020 | [0.05,0.10) | LGB_V2_Rem_ContextRep | 142994 | 1.4763 | -0.0014 | 0.0207 | 0.7518 | 1.0076 |
| 2020 | post_hoc_unsealed_2020 | [0.05,0.10) | V2_sansEtat | 142994 | 17.0567 | -0.0130 | 0.0342 | 0.9138 | 0.8688 |
| 2020 | post_hoc_unsealed_2020 | [0.10,0.20) | B2_train_CDF | 33633 | 3.7890 | -0.0431 | 0.0549 | 0.7963 | 1.1108 |
| 2020 | post_hoc_unsealed_2020 | [0.10,0.20) | LGB_V2_Rem_ContextRep | 34310 | 0.0000 | -0.0056 | 0.0266 | 0.8963 | 0.9652 |
| 2020 | post_hoc_unsealed_2020 | [0.10,0.20) | V2_sansEtat | 34310 | 1.6584 | -0.0440 | 0.0535 | 0.9472 | 0.9394 |
| 2020 | post_hoc_unsealed_2020 | >=0.20 | B2_train_CDF | 930 | 0.0000 | -0.0080 | 0.0202 | 0.6297 | 0.1622 |
| 2020 | post_hoc_unsealed_2020 | >=0.20 | LGB_V2_Rem_ContextRep | 1031 | 0.0000 | -0.0637 | 0.0693 | 0.8380 | 0.6957 |
| 2020 | post_hoc_unsealed_2020 | >=0.20 | V2_sansEtat | 1031 | 0.1940 | -0.1352 | 0.1397 | 0.9009 | 0.7276 |
| 2019 | validation_2019 | <0.00 | B2_train_CDF | 134691 | 77.2117 | 0.0121 | 0.0238 | 0.6892 | 1.6271 |
| 2019 | validation_2019 | <0.00 | LGB_V2_Rem_ContextRep | 143486 | 97.5754 | 0.0021 | 0.0107 | 0.7012 | 0.7016 |
| 2019 | validation_2019 | <0.00 | V2_sansEtat | 143486 | 0.2781 | 0.0642 | 0.0660 | 0.8318 | 0.7272 |
| 2019 | validation_2019 | [0.00,0.02) | B2_train_CDF | 232060 | 61.6541 | 0.0073 | 0.0225 | 0.7688 | 1.3986 |
| 2019 | validation_2019 | [0.00,0.02) | LGB_V2_Rem_ContextRep | 242438 | 78.9274 | 0.0013 | 0.0128 | 0.7210 | 0.8369 |
| 2019 | validation_2019 | [0.00,0.02) | V2_sansEtat | 242438 | 4.3834 | 0.0475 | 0.0522 | 0.8286 | 0.7878 |
| 2019 | validation_2019 | [0.02,0.05) | B2_train_CDF | 161396 | 43.8777 | -0.0052 | 0.0272 | 0.7840 | 1.1206 |
| 2019 | validation_2019 | [0.02,0.05) | LGB_V2_Rem_ContextRep | 169870 | 25.8197 | -9.070e-04 | 0.0178 | 0.7775 | 0.8804 |
| 2019 | validation_2019 | [0.02,0.05) | V2_sansEtat | 169870 | 13.5574 | 0.0216 | 0.0372 | 0.8891 | 0.8398 |
| 2019 | validation_2019 | [0.05,0.10) | B2_train_CDF | 67914 | 26.3756 | -0.0219 | 0.0429 | 0.8161 | 1.1427 |
| 2019 | validation_2019 | [0.05,0.10) | LGB_V2_Rem_ContextRep | 71134 | 3.2460 | -0.0033 | 0.0230 | 0.7705 | 0.9225 |
| 2019 | validation_2019 | [0.05,0.10) | V2_sansEtat | 71134 | 18.5242 | -0.0105 | 0.0361 | 0.9199 | 0.8505 |
| 2019 | validation_2019 | [0.10,0.20) | B2_train_CDF | 11308 | 18.4387 | -0.0532 | 0.0712 | 0.8022 | 1.2394 |
| 2019 | validation_2019 | [0.10,0.20) | LGB_V2_Rem_ContextRep | 11362 | 0.0000 | -0.0091 | 0.0331 | 0.8355 | 0.8785 |
| 2019 | validation_2019 | [0.10,0.20) | V2_sansEtat | 11362 | 0.0352 | -0.0450 | 0.0587 | 0.9411 | 0.8085 |
| 2019 | validation_2019 | >=0.20 | B2_train_CDF | 533 | 0.0000 | -0.0030 | 0.0080 | 0.6573 | 0.1274 |
| 2019 | validation_2019 | >=0.20 | LGB_V2_Rem_ContextRep | 588 | 0.0000 | -0.0704 | 0.0725 | 0.6941 | 0.6773 |
| 2019 | validation_2019 | >=0.20 | V2_sansEtat | 588 | 0.3401 | -0.1446 | 0.1459 | 0.8302 | 0.6278 |

## 7. Inventaire complet des scripts, jobs, fichiers, JobIDs SLURM et commits

### 7.1 Commits Phase 6

| short | full | date | subject |
| --- | --- | --- | --- |
| cbe09ff | cbe09ffe67c8570e689e920056796e35e16e3cba | 2026-12-03 00:27:57 +0100 | Phase 6 Etape 0: Pre-register closure diagnostics in docs/decisions.md and configs/phase6_closure.yaml |
| d32fb1b | d32fb1b80942b58ee280e497e723a441c3b28616 | 2026-12-03 00:29:09 +0100 | Phase 6 Bloc D2: Add decision15-pre2020 tag audit and diff with c5c2318 in manuscript_facts_v2.md |
| 3762e7d | 3762e7d4e911107df6a54d3e20a5856cf2cb843f | 2026-12-03 00:41:51 +0100 | Phase 6 Bloc C: Complementary Bouregreg hydrological diagnostics (JobID 8479522) |
| 5f17b59 | 5f17b5937dc3ebebc575c8fb1329dd0019c3cd17 | 2026-12-03 01:12:19 +0100 | Phase 6 Bloc B: Bouregreg positive increments origin, factors, and English figures (JobID 8480087) |
| 2d8c152 | 2d8c15253281c8ce3aa9e02fee0dcafd4eeb151b | 2026-12-03 01:12:19 +0100 | Phase 6 Bloc E: EnKF filter calibration and implied observation error (JobID 8479523) |
| b1d64e5 | b1d64e5a5649b5aa1912f38e8507b19e267383b4 | 2026-12-03 01:14:33 +0100 | Phase 6 Bloc F: Ensemble water origin, restart bounds audit, and Fortran operation order (JobID 8479524) |
| 844a0ba | 844a0ba42f6cf4a6eb01eadf1bc3b9ce4c6747c6 | 2026-12-03 01:14:34 +0100 | Phase 6 Bloc A: Summer weakness, wilting selection, anomaly preservation, AM/PM, SMAP gap, and stratifications (JobID 8479566) |

### 7.2 Jobs SLURM (réussis et échoués)

| tag | job_id | status | log_file | err_file |
| --- | --- | --- | --- | --- |
| blocA | 8479549 | FAILED (1:0, 00:00:22) | logs/p6_blocA_8479549.log | logs/p6_blocA_8479549.err |
| blocA | 8479566 | COMPLETED (0:0, 00:06:52) | logs/p6_blocA_8479566.log | logs/p6_blocA_8479566.err |
| blocB | 8479548 | FAILED (1:0, 00:00:35) | logs/p6_blocB_8479548.log | logs/p6_blocB_8479548.err |
| blocB | 8479565 | FAILED (1:0, 00:02:51) | logs/p6_blocB_8479565.log | logs/p6_blocB_8479565.err |
| blocB | 8479826 | FAILED (1:0, 00:04:25) | logs/p6_blocB_8479826.log | logs/p6_blocB_8479826.err |
| blocB | 8480087 | COMPLETED (0:0, 00:03:35) | logs/p6_blocB_8480087.log | logs/p6_blocB_8480087.err |
| blocB | 8480088 | COMPLETED (0:0, 00:03:35) | logs/p6_blocB_8480088.log | logs/p6_blocB_8480088.err |
| blocC | 8479522 | COMPLETED (0:0, 00:01:34) | logs/p6_blocC_8479522.log | logs/p6_blocC_8479522.err |
| blocE | 8479523 | COMPLETED (0:0, 00:01:29) | logs/p6_blocE_8479523.log | logs/p6_blocE_8479523.err |
| blocF | 8479524 | COMPLETED (0:0, 00:01:02) | logs/p6_blocF_8479524.log | logs/p6_blocF_8479524.err |
| report | 8480337 | RUNNING (0:0, 00:01:49) | logs/p6_report_8480337.log | logs/p6_report_8480337.err |

### 7.3 Fichiers créés (Phase 6)

- `configs/phase6_closure.yaml`
- `docs/phase6_closure_report.md`
- `figures/phase6/en/F_phase6_B1_bouregreg_annual_budget_stacked_en.png`
- `figures/phase6/en/F_phase6_B2_bouregreg_diagnostic_timeseries_en.png`
- `jobs/run_phase6_blocA.sh`
- `jobs/run_phase6_blocB.sh`
- `jobs/run_phase6_blocC.sh`
- `jobs/run_phase6_blocE.sh`
- `jobs/run_phase6_blocF.sh`
- `jobs/run_phase6_report_and_bundle.sh`
- `logs/p6_blocA_8479549.err`
- `logs/p6_blocA_8479549.log`
- `logs/p6_blocA_8479566.err`
- `logs/p6_blocA_8479566.log`
- `logs/p6_blocB_8479548.err`
- `logs/p6_blocB_8479548.log`
- `logs/p6_blocB_8479565.err`
- `logs/p6_blocB_8479565.log`
- `logs/p6_blocB_8479826.err`
- `logs/p6_blocB_8479826.log`
- `logs/p6_blocB_8480087.err`
- `logs/p6_blocB_8480087.log`
- `logs/p6_blocB_8480088.err`
- `logs/p6_blocB_8480088.log`
- `logs/p6_blocC_8479522.err`
- `logs/p6_blocC_8479522.log`
- `logs/p6_blocE_8479523.err`
- `logs/p6_blocE_8479523.log`
- `logs/p6_blocF_8479524.err`
- `logs/p6_blocF_8479524.log`
- `logs/p6_report_8480337.err`
- `logs/p6_report_8480337.log`
- `reports/phase6/blocA_am_pm_seasonal_metrics.csv`
- `reports/phase6/blocA_jja_wilting_selection_v2.csv`
- `reports/phase6/blocA_pixel_temporal_distribution.csv`
- `reports/phase6/blocA_reproduction_check.csv`
- `reports/phase6/blocA_seasonal_metrics_all_methods.csv`
- `reports/phase6/blocA_shap_context_rep_seasonal.csv`
- `reports/phase6/blocA_smap_gap_jja_effect.csv`
- `reports/phase6/blocA_stratified_texture.csv`
- `reports/phase6/blocA_stratified_wilt_distance.csv`
- `reports/phase6/blocB_basin_factors_static_flags.csv`
- `reports/phase6/blocB_basin_shap_context_rep.csv`
- `reports/phase6/blocB_budget_delta_vs_ensol.csv`
- `reports/phase6/blocB_dav2_pos_incr_ranking_events.csv`
- `reports/phase6/blocB_dav2_pos_incr_ranking_monthly.csv`
- `reports/phase6/blocB_enkf_innov_incr_monthly.csv`
- `reports/phase6/blocB_precip_imerg_mswep_monthly.csv`
- `reports/phase6/blocB_reproduction_check.csv`
- `reports/phase6/blocB_sm_series_monthly_seasonal.csv`
- `reports/phase6/blocC_annual_vs_feb_dec_2019.csv`
- `reports/phase6/blocC_figure_controls_2019.csv`
- `reports/phase6/blocC_regime_highflow_2019.csv`
- `reports/phase6/blocC_regime_lowflow_2019.csv`
- `reports/phase6/blocC_regime_recession_segments_2019.csv`
- `reports/phase6/blocC_regime_recession_summary_2019.csv`
- `reports/phase6/blocC_reproduction_check.csv`
- `reports/phase6/blocC_sensitivity_no_ain_loudah.csv`
- `reports/phase6/blocE_filter_calibration_domain_basins.csv`
- `reports/phase6/blocE_pixel_undefined_sigma_summary.csv`
- `reports/phase6/blocE_reproduction_check.csv`
- `reports/phase6/blocF_fortran_operation_order.csv`
- `reports/phase6/blocF_jan2019_ensol_vs_nostpert.csv`
- `reports/phase6/blocF_monthly_comparison_ensol_vs_olp1.csv`
- `reports/phase6/blocF_reproduction_check.csv`
- `reports/phase6/blocF_restart_bounds_hits.csv`
- `reports/phase6/phase6_closure_bundle.zip`
- `scripts/33_phase6_blocC_hydrology.py`
- `scripts/34_phase6_blocB_bouregreg_increments.py`
- `scripts/35_phase6_blocE_filter_calibration.py`
- `scripts/36_phase6_blocF_ensemble_water_origin.py`
- `scripts/37_phase6_blocA_summer_weakness.py`
- `scripts/39_generate_phase6_closure_report.py`

