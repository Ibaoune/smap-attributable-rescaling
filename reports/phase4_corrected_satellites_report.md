# Bloc 3 — Diagnostics satellitaires indépendants complémentaires (ASCAT brut & GLEAM natif 0,1°) — 2019

- Statut : diagnostic post hoc complémentaire, non décisionnel (ne remplace pas les fichiers de la Décision 16).
- Pré-enregistrement : `docs/decisions.md` (commit `a3fe4a8`).

## 3a. ASCAT SWI T=20 — Audit des fichiers bruts et statut de l'assertion appariée

- **Statut calcul apparié 5 runs (`scripts/25_phase4_corrected_ascat_gleam.py`)** : arrêté conformément aux Règles 7 et 8 après 2 échecs (`8473313` : dimension 2D de `SSF` dans ASCAT V4.0.1 ; `8475003` : échec d'assertion sur `DA_nocdf MAM`, `median_r_paired = 0.678805` vs `0.626767` dans `reports/phase4_ascat_check.csv`, écart `5.204e-2`, alors que `DA_nocdf DJF` concordait à `< 1e-6`).
- **Audit des 365 fichiers bruts ASCAT 2019 (`reports/phase4_ascat_raw_audit_2019.csv`, produit par le job `8475003`)** :

| Période | Jours | V4.0.1 / V3.1.1 | SWI valide (%) | SWI Fill=255 (%) | QFLAG=0 (%) | QFLAG 1–49 (%) | QFLAG ≥50 (%) | SSF Unfrozen=1 (%) | Médiane j valides brut 0,1° | Médiane j valides cache 0,05° |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2019-01 | 31 | 31/0 | 79.60 | 20.40 | 8.99 | 4.13 | 86.88 | 91.72 | 31.0 | 0.0 |
| 2019-02 | 28 | 28/0 | 83.87 | 16.13 | 1.30 | 4.99 | 93.71 | 88.49 | 28.0 | 0.0 |
| 2019-03 | 31 | 31/0 | 70.24 | 29.76 | 1.07 | 13.32 | 85.61 | 93.52 | 31.0 | 0.0 |
| 2019-04 | 30 | 30/0 | 69.08 | 30.92 | 1.21 | 22.58 | 76.21 | 90.72 | 30.0 | 0.0 |
| 2019-05 | 31 | 31/0 | 51.95 | 48.05 | 3.13 | 26.16 | 70.71 | 97.23 | 12.0 | 0.0 |
| 2019-06 | 30 | 30/0 | 40.18 | 59.82 | 6.57 | 45.41 | 48.03 | 97.23 | 0.0 | 0.0 |
| 2019-07 | 31 | 31/0 | 31.49 | 68.51 | 18.64 | 39.79 | 41.57 | 97.23 | 0.0 | 0.0 |
| 2019-08 | 31 | 31/0 | 24.60 | 75.40 | 25.47 | 41.56 | 32.96 | 97.23 | 0.0 | 0.0 |
| 2019-09 | 30 | 30/0 | 25.50 | 74.50 | 45.51 | 21.34 | 33.15 | 97.23 | 0.0 | 0.0 |
| 2019-10 | 31 | 31/0 | 27.66 | 72.34 | 48.13 | 17.06 | 34.81 | 95.93 | 0.0 | 0.0 |
| 2019-11 | 30 | 30/0 | 39.26 | 60.74 | 43.79 | 10.74 | 45.46 | 91.18 | 0.0 | 0.0 |
| 2019-12 | 31 | 31/0 | 70.75 | 29.25 | 12.57 | 8.40 | 79.03 | 84.34 | 28.0 | 0.0 |
| DJF | 90 | 90/0 | 77.88 | 22.12 | 7.83 | 5.87 | 86.30 | 88.17 | 84.0 | 20.0 |
| MAM | 92 | 92/0 | 63.70 | 36.30 | 1.81 | 20.66 | 77.53 | 93.86 | 73.0 | 0.0 |
| JJA | 92 | 92/0 | 32.00 | 68.00 | 17.01 | 42.22 | 40.78 | 97.23 | 0.0 | 0.0 |
| SON | 91 | 91/0 | 30.77 | 69.23 | 45.84 | 16.39 | 37.78 | 94.79 | 0.0 | 0.0 |
| Annuel_2019 | 365 | 365/0 | 51.00 | 49.00 | 18.10 | 21.38 | 60.52 | 93.54 | 158.0 | 31.0 |

## 3b. GLEAM v4.3a sur grille native 0,1° (`reports/phase4_gleam_native_2019.csv`)

- Fichier utilisé : `/home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-xai-audit/data/processed/value/gleam/reference/gleam_et_2019.nc`, vérifié identique bit-à-bit (`max_diff=0.0e+00`) au fichier brut `/home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/NoahMP_Morocco/data/validation/evapotranspiration/GLEAM/raw/E_2019_GLEAM_v4.3a.nc`.
- Version : `GLEAM v4.3a`, grille native `0.10° × 0.10°` (`62 × 92`), axe temps `days since 2019-01-01 00:00:00`, référence : `Miralles, D.G. et al. 2025: global land evaporation and soil moisture dataset at 0.1° resolution from 1980 to near present, Scientific Data, 12, 416, doi: 10.1038/s41597-025-04610-y`.
- Agrégation : moyenne conservatrice pondérée par aire sphérique de `Evap_tavg` Noah-MP (0,05°) vers les mailles GLEAM natives (0,10°), seuil de recouvrement terre `>= 0.5`, appariement par date explicite `YYYY-MM-DD` (365/365 jours).

| Run | Période | Mailles GLEAM | Médiane r | Médiane r_anom | r_anom poolé | Biais médian (mm/j) | Biais moyen (mm/j) | RMSE médian (mm/j) | RMSE moyen (mm/j) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| OL_p1 | DJF | 3386 | 0.3085 | 0.1854 | 0.2395 | +0.1000 | +0.0817 | 0.4127 | 0.4244 |
| OL_p1 | MAM | 3264 | 0.4759 | 0.4270 | 0.3450 | +0.2676 | +0.2527 | 0.7620 | 0.7724 |
| OL_p1 | JJA | 3264 | 0.1630 | 0.2037 | 0.1746 | +0.0448 | -0.0118 | 0.4816 | 0.5522 |
| OL_p1 | SON | 3264 | 0.5161 | 0.4957 | 0.3942 | +0.0037 | -0.0383 | 0.5165 | 0.5217 |
| OL_p1 | Annuel_2019 | 3386 | 0.4564 | 0.3398 | 0.3064 | +0.0925 | +0.0713 | 0.6054 | 0.6056 |
| ENS_OL_2019 | DJF | 3386 | 0.3156 | 0.1956 | 0.2650 | +0.2139 | +0.2113 | 0.4622 | 0.4820 |
| ENS_OL_2019 | MAM | 3264 | 0.4380 | 0.3874 | 0.3111 | +0.4911 | +0.4813 | 0.9024 | 0.8953 |
| ENS_OL_2019 | JJA | 3264 | 0.1506 | 0.1873 | 0.1591 | +0.1790 | +0.1506 | 0.5369 | 0.6007 |
| ENS_OL_2019 | SON | 3264 | 0.4722 | 0.4484 | 0.3569 | +0.1646 | +0.1329 | 0.5776 | 0.5745 |
| ENS_OL_2019 | Annuel_2019 | 3386 | 0.4313 | 0.3220 | 0.2827 | +0.2556 | +0.2445 | 0.6739 | 0.6789 |
| DA_nocdf | DJF | 3386 | 0.3479 | 0.2295 | 0.2419 | +0.0475 | +0.0469 | 0.4057 | 0.4332 |
| DA_nocdf | MAM | 3264 | 0.5022 | 0.4738 | 0.3802 | +0.0721 | +0.0970 | 0.7122 | 0.7393 |
| DA_nocdf | JJA | 3264 | 0.2732 | 0.2082 | 0.2065 | +0.1624 | +0.1117 | 0.4975 | 0.5635 |
| DA_nocdf | SON | 3264 | 0.5136 | 0.5319 | 0.4429 | +0.0461 | +0.0180 | 0.4996 | 0.5141 |
| DA_nocdf | Annuel_2019 | 3386 | 0.4800 | 0.3899 | 0.3404 | +0.0771 | +0.0686 | 0.5774 | 0.5963 |
| DA_cdftrain | DJF | 3386 | 0.3424 | 0.2046 | 0.2406 | +0.2781 | +0.2501 | 0.5007 | 0.5102 |
| DA_cdftrain | MAM | 3264 | 0.4298 | 0.4156 | 0.3497 | +0.4521 | +0.4736 | 0.8917 | 0.8712 |
| DA_cdftrain | JJA | 3264 | 0.1767 | 0.1916 | 0.1937 | +0.2262 | +0.1890 | 0.5530 | 0.6154 |
| DA_cdftrain | SON | 3264 | 0.5183 | 0.4990 | 0.4184 | +0.2132 | +0.2058 | 0.5887 | 0.5928 |
| DA_cdftrain | Annuel_2019 | 3386 | 0.4458 | 0.3541 | 0.3182 | +0.3016 | +0.2800 | 0.6828 | 0.6824 |
| DA_v2 | DJF | 3386 | 0.3764 | 0.2474 | 0.2645 | +0.1910 | +0.1954 | 0.4416 | 0.4604 |
| DA_v2 | MAM | 3264 | 0.5272 | 0.4798 | 0.4053 | +0.4331 | +0.4422 | 0.8388 | 0.8461 |
| DA_v2 | JJA | 3264 | 0.1780 | 0.2027 | 0.1915 | +0.2024 | +0.1661 | 0.5250 | 0.5945 |
| DA_v2 | SON | 3264 | 0.5516 | 0.5362 | 0.4455 | +0.1719 | +0.1528 | 0.5417 | 0.5531 |
| DA_v2 | Annuel_2019 | 3386 | 0.5025 | 0.3962 | 0.3557 | +0.2554 | +0.2396 | 0.6446 | 0.6538 |
