# Rapport d'Évaluation du Pilote DA-V2 2019 (Décision 16)

**Date de génération :** 2026-11-30

**Verdict Global Décision 16 :** Non validé (extension rejetée)

## 1. Critères Éliminatoires Formels (C1, C2, C3)

| Critere | Description | Periode | DA_nocdf | DA_cdftrain | DA_v2 | Condition | Statut |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C1 | Incrément superficiel moyen couche 1 (|mean inc L1|) | Annuel_2019 | 0.0004 | 0.0003 | 0.0001 | DA-V2 < DA-NoCDF | Validé |
| C2 | Bilan volumique d'eau ajoutée (|W_assim| mm) | Annuel_2019 | 76.1573 | 4.6291 | 9.2174 | DA-V2 < DA-NoCDF | Validé |
| C3 | KGE journalier moyen sur b_l_chafia, b_s_jabeur, b_a_loudah | Annuel_2019 | -2.2780 | -1.6921 | -3.6036 | DA-V2 >= DA-CDF-train - 0.05 | Non validé |


## 2. Bilan des Incréments et de l'Eau Ajoutée par l'Assimilation (C1 & C2)

| Experiment | Periode | N_cycles | Inc_L1_mean | Abs_Inc_L1_mean | Inc_L2_mean | Inc_L3_mean | Inc_L4_mean | Total_Water_mm | Abs_Total_Water_mm |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DA_nocdf | Annuel_2019 | 860 | -0.0004 | 0.0004 | -0.0001 | -0.0000 | -0.0000 | -76.1573 | 76.1573 |
| DA_nocdf | Fevrier_Decembre | 780 | -0.0004 | 0.0004 | -0.0001 | -0.0000 | -0.0000 | -65.8789 | 65.8789 |
| DA_nocdf | DJF | 236 | -0.0005 | 0.0005 | -0.0001 | -0.0000 | -0.0000 | -25.2546 | 25.2546 |
| DA_nocdf | MAM | 242 | -0.0006 | 0.0006 | -0.0002 | -0.0000 | -0.0000 | -37.1741 | 37.1741 |
| DA_nocdf | JJA | 143 | 0.0001 | 0.0001 | -0.0000 | -0.0000 | -0.0000 | 0.7977 | 0.7977 |
| DA_nocdf | SON | 239 | -0.0003 | 0.0003 | -0.0001 | -0.0000 | -0.0000 | -14.5263 | 14.5263 |
| DA_cdftrain | Annuel_2019 | 862 | 0.0003 | 0.0003 | -0.0000 | -0.0000 | -0.0000 | -4.6291 | 4.6291 |
| DA_cdftrain | Fevrier_Decembre | 781 | 0.0004 | 0.0004 | -0.0000 | -0.0000 | -0.0000 | -3.0570 | 3.0570 |
| DA_cdftrain | DJF | 238 | 0.0003 | 0.0003 | -0.0000 | -0.0000 | -0.0000 | -0.2151 | 0.2151 |
| DA_cdftrain | MAM | 246 | 0.0004 | 0.0004 | -0.0000 | -0.0000 | -0.0000 | -6.1796 | 6.1796 |
| DA_cdftrain | JJA | 137 | 0.0000 | 0.0000 | -0.0000 | -0.0000 | -0.0000 | -2.8524 | 2.8524 |
| DA_cdftrain | SON | 241 | 0.0005 | 0.0005 | -0.0000 | -0.0000 | -0.0000 | 4.6181 | 4.6181 |
| DA_v2 | Annuel_2019 | 859 | 0.0001 | 0.0001 | 0.0000 | 0.0000 | -0.0000 | 9.2174 | 9.2174 |
| DA_v2 | Fevrier_Decembre | 779 | 0.0001 | 0.0001 | 0.0000 | 0.0000 | -0.0000 | 10.0423 | 10.0423 |
| DA_v2 | DJF | 236 | 0.0001 | 0.0001 | 0.0000 | 0.0000 | -0.0000 | -0.5867 | 0.5867 |
| DA_v2 | MAM | 244 | 0.0001 | 0.0001 | 0.0000 | 0.0000 | -0.0000 | 1.4421 | 1.4421 |
| DA_v2 | JJA | 139 | 0.0000 | 0.0000 | -0.0000 | -0.0000 | -0.0000 | -1.3680 | 1.3680 |
| DA_v2 | SON | 240 | 0.0003 | 0.0003 | 0.0001 | 0.0000 | -0.0000 | 9.7301 | 9.7301 |


## 3. Statistiques des Innovations EnKF

| Experiment | Periode | N_cycles | N_obs_total | Innov_mean | Innov_std | Innov_norm_std | Lag1_autocorr |
| --- | --- | --- | --- | --- | --- | --- | --- |
| DA_nocdf | Annuel_2019 | 860 | 1410793 | -0.0061 | 0.0374 | 0.6384 | 0.3974 |
| DA_cdftrain | Annuel_2019 | 862 | 2028758 | 0.0035 | 0.0300 | 0.4870 | 0.2332 |
| DA_v2 | Annuel_2019 | 859 | 2003922 | 0.0022 | 0.0287 | 0.4838 | 0.2703 |


## 4. Évaluation Hydrologique HyMAP (C3 & Stations du Sebou)

### 4.1 Synthèse KGE par station (Référence OL P1 incluse)

| Station_ID | Bassin | Pas | KGE_OL_p1 | KGE_DA_nocdf | KGE_DA_cdftrain | KGE_DA_v2 | Delta_KGE_v2_vs_cdftrain | Statut |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| b_l_chafia | Bouregreg | Journalier | -0.5229 | -3.7794 | -1.7177 | -3.8058 | -2.0881 | Calculé |
| b_s_jabeur | Bouregreg | Journalier | -0.1665 | -0.2526 | -0.3047 | -0.5154 | -0.2106 | Calculé |
| b_a_loudah | Bouregreg | Journalier | -2.2537 | -2.8018 | -3.0538 | -6.4895 | -3.4358 | Calculé |
| ain_timedrine | Sebou | Mensuel | -0.5076 | -0.1546 | -0.3046 | -0.1969 | 0.1077 | Calculé (indicatif N<=12) |
| azzaba | Sebou | Mensuel | -0.2842 | -0.1140 | -0.1954 | -0.1068 | 0.0886 | Calculé (indicatif N<=12) |
| dar_el_hamra | Sebou | Mensuel | -0.3406 | -0.1187 | -0.4082 | -0.2354 | 0.1728 | Calculé (indicatif N<=12) |
| pont_ait_aissa | Sebou | Mensuel | -0.2367 | -0.2328 | -0.2402 | -0.2747 | -0.0346 | Calculé (indicatif N<=12) |
| ait_khabbach | Sebou | Mensuel | 0.1875 | 0.1594 | 0.1391 | 0.0723 | -0.0668 | Calculé (indicatif N<=12) |
| pont_de_mdez | Sebou | Mensuel | 0.0196 | 0.0821 | -0.0848 | 0.0549 | 0.1397 | Calculé (indicatif N<=12) |


### 4.2 Décomposition analytique du KGE (Stations du Bouregreg)

| Station | Expérience | KGE | r | alpha (dispersion) | beta (volume) | PBIAS (%) |
| --- | --- | --- | --- | --- | --- | --- |
| b_l_chafia | Open-Loop (P1) | -0.5229 | 0.3858 | 0.4408 | 2.2764 | 127.64% |
| b_l_chafia | DA-NoCDF | -3.7794 | 0.3380 | 2.1132 | 5.6006 | 460.06% |
| b_l_chafia | DA-CDF-train | -1.7177 | 0.2670 | 0.7109 | 3.6010 | 260.10% |
| b_l_chafia | DA-V2 | -3.8058 | 0.3213 | 2.1698 | 5.6116 | 461.16% |
| b_s_jabeur | Open-Loop (P1) | -0.1665 | 0.2688 | 0.0931 | 1.0584 | 5.84% |
| b_s_jabeur | DA-NoCDF | -0.2526 | 0.2877 | 0.1667 | 1.6061 | 60.61% |
| b_s_jabeur | DA-CDF-train | -0.3047 | 0.2528 | 0.1318 | 1.6247 | 62.47% |
| b_s_jabeur | DA-V2 | -0.5154 | 0.2611 | 0.2649 | 2.1000 | 110.00% |
| b_a_loudah | Open-Loop (P1) | -2.2537 | 0.1591 | 0.3748 | 4.0803 | 308.03% |
| b_a_loudah | DA-NoCDF | -2.8018 | 0.1096 | 0.5037 | 4.6626 | 366.26% |
| b_a_loudah | DA-CDF-train | -3.0538 | 0.1149 | 0.3683 | 4.9052 | 390.52% |
| b_a_loudah | DA-V2 | -6.4895 | 0.1508 | 3.0234 | 8.1609 | 716.09% |


## 5. Diagnostics de Caractérisation et Garde-Fou

| Diagnostic | Description | DA_nocdf | DA_cdftrain | DA_v2 | Unite | Statut |
| --- | --- | --- | --- | --- | --- | --- |
| Garde_Fou_Source_Obs | Conformité de source des observations assimilées (check_obs_source) | 100.00% | 100.00% | 100.00% | % | Validé |
| Bilan_Ruissellement_NoahMP | Ruissellement total simulé par Noah-MP (Qs + Qsb) | 21.1541 | 20.8065 | 25.4587 | mm/an | Calculé |
| Correlation_ET_GLEAM | Corrélation spatio-temporelle médiane avec GLEAM v4.3a (Annuel) | 0.4416 | 0.4088 | 0.4777 | - | Calculé |
| Correlation_RZSM_ASCAT | Corrélation temporelle médiane avec ASCAT SWI T=20 (Couches 2-3, GMIA=0) | 0.0927 | 0.0802 | 0.1866 | - | Calculé |

