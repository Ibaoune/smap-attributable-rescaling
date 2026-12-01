# Évaluation post hoc de C3 : ENS_OL_2019 (Décision 16)

- **Date de génération :** 2026-12-01
- **Statut :** Analyse post hoc non décisionnelle (Décision 16). Le verdict de la Décision 16 reste inchangé.
- **Vérification de reproduction (OL P1 et 3 DA vs `reports/phase4_decision16_streamflow_kge.csv`) :** écart maximal absolu = `1.421e-14` (seuil `1e-09`).
- **Sorties CSV :** `reports/phase4_ens_ol_2019_streamflow.csv`, `reports/phase4_ens_ol_2019_runoff.csv`

## 1. Métriques hydrologiques journalières aux 3 stations du Bouregreg (2019)

| Station_ID | Run | N_jours | KGE | r | alpha | beta | PBIAS (%) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| b_l_chafia | OL_p1 | 365 | -0.5229 | 0.3858 | 0.4408 | 2.2764 | 127.64 |
| b_l_chafia | ENS_OL_2019 | 365 | -0.7310 | 0.3798 | 0.5115 | 2.5405 | 154.05 |
| b_l_chafia | DA_nocdf | 365 | -3.7794 | 0.3380 | 2.1132 | 5.6006 | 460.06 |
| b_l_chafia | DA_cdftrain | 365 | -1.7177 | 0.2670 | 0.7109 | 3.6010 | 260.10 |
| b_l_chafia | DA_v2 | 365 | -3.8058 | 0.3213 | 2.1698 | 5.6116 | 461.16 |
| b_s_jabeur | OL_p1 | 365 | -0.1665 | 0.2688 | 0.0931 | 1.0584 | 5.84 |
| b_s_jabeur | ENS_OL_2019 | 365 | -0.1699 | 0.2639 | 0.1020 | 1.1433 | 14.33 |
| b_s_jabeur | DA_nocdf | 365 | -0.2526 | 0.2877 | 0.1667 | 1.6061 | 60.61 |
| b_s_jabeur | DA_cdftrain | 365 | -0.3047 | 0.2528 | 0.1318 | 1.6247 | 62.47 |
| b_s_jabeur | DA_v2 | 365 | -0.5154 | 0.2611 | 0.2649 | 2.1000 | 110.00 |
| b_a_loudah | OL_p1 | 365 | -2.2537 | 0.1591 | 0.3748 | 4.0803 | 308.03 |
| b_a_loudah | ENS_OL_2019 | 365 | -2.5349 | 0.1642 | 0.3954 | 4.3811 | 338.11 |
| b_a_loudah | DA_nocdf | 365 | -2.8018 | 0.1096 | 0.5037 | 4.6626 | 366.26 |
| b_a_loudah | DA_cdftrain | 365 | -3.0538 | 0.1149 | 0.3683 | 4.9052 | 390.52 |
| b_a_loudah | DA_v2 | 365 | -6.4895 | 0.1508 | 3.0234 | 8.1609 | 716.09 |


## 2. Part expliquée par l'ensemble : $(\beta_{\text{ENSOL}} - \beta_{\text{OLP1}}) / (\beta_{\text{DA}} - \beta_{\text{OLP1}})$

| Station_ID | beta_OL_p1 | beta_ENS_OL_2019 | Part_DA_nocdf | Part_DA_cdftrain | Part_DA_v2 |
| --- | --- | --- | --- | --- | --- |
| b_l_chafia | 2.2764 | 2.5405 | 0.0794 | 0.1994 | 0.0792 |
| b_s_jabeur | 1.0584 | 1.1433 | 0.1550 | 0.1499 | 0.0815 |
| b_a_loudah | 4.0803 | 4.3811 | 0.5165 | 0.3646 | 0.0737 |


## 3. Bilan de ruissellement Noah-MP en moyenne sur le domaine terre (`Qs + Qsb`, mm/an)

| Run | n_LIS_HIST | first_date | last_date | Runoff_Qs_plus_Qsb_mm_an |
| --- | --- | --- | --- | --- |
| OL_p1 | 365 | 2019-01-01 | 2019-12-31 | 14.4649 |
| ENS_OL_2019 | 365 | 2019-01-01 | 2019-12-31 | 16.3308 |
| DA_nocdf | 365 | 2019-01-01 | 2019-12-31 | 21.1541 |
| DA_cdftrain | 365 | 2019-01-01 | 2019-12-31 | 20.8065 |
| DA_v2 | 365 | 2019-01-01 | 2019-12-31 | 25.4587 |
