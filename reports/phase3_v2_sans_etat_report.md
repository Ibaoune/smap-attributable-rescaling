# Analyse de Sensibilité Post Hoc : Variante V2_sansEtat

> **Mention méthodologique obligatoire** : sensibilité post hoc ; 2020 n'est plus scellé.
> Cette analyse est **purement descriptive** et ne comporte aucun critère succès/échec.

## 1. Définition Mathématique

La variante $V2_{\text{sansEtat}}$ est définie par :

$$\mathrm{SMAP}^*_{V2\_\text{sansEtat}} = \mathrm{SMAP} - (\phi_0 + \Phi_{\text{removable}} + \Phi_{\text{doy\_sin}} + \Phi_{\text{doy\_cos}})$$

Elle retire du signal SMAP la constante $\phi_0$, l'ensemble des 47 variables statiques et d'observation ($\Phi_{\text{removable}}$), ainsi que l'harmonique du cycle saisonnier ($\Phi_{\text{doy\_sin}} + \Phi_{\text{doy\_cos}}$). À la différence de la variante nominale $V2$, les contributions de l'état de surface antécédent ($\phi(\text{ssm\_lag1})$) et de la distance au point de flétrissement ($\phi(\text{ssm\_rel\_wilt\_ref\_lag1})$) sont **conservées** dans SMAP.

## 2. Performances Globales (2019)

### Échantillon Spécifique Assimilable (2019)

| Modèle | Obs Assimilables | % Assimilables | Rejets Flétrissement | Biais (m³/m³) | RMSE (m³/m³) | ubRMSE (m³/m³) | $r(\mathrm{SMAP}^*, \mathrm{SSM}_{\mathrm{OL}})$ | $r_{\mathrm{anom}}$ | Contraste GMIA (JJA) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| V2_sansEtat | 3,521,634 | 96.20% | 139,165 (3.80%) | +0.0080 | 0.0466 | 0.0460 | 0.6604 | 0.9618 | +0.0055 |
| LGB_V2_Nominal | 2,848,005 | 77.80% | 812,794 (22.20%) | +0.0059 | 0.0311 | 0.0305 | 0.8638 | 0.8783 | +0.0030 |
| B2_train_CDF | 2,787,534 | 76.15% | 596,740 (16.30%) | +0.0168 | 0.0433 | 0.0399 | 0.7451 | 0.7801 | +0.0026 |

### Échantillon Commun à Deux Méthodes : V2 et B2-train (2019)

| Modèle | Obs Communes | Biais (m³/m³) | RMSE (m³/m³) | ubRMSE (m³/m³) | $r(\mathrm{SMAP}^*, \mathrm{SSM}_{\mathrm{OL}})$ | $r_{\mathrm{anom}}$ | Contraste GMIA (JJA) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| V2_sansEtat | 2,438,155 | -0.0077 | 0.0459 | 0.0452 | 0.5930 | 0.9653 | +0.0064 |
| LGB_V2_Nominal | 2,438,155 | +0.0068 | 0.0327 | 0.0320 | 0.8469 | 0.8898 | +0.0038 |
| B2_train_CDF | 2,438,155 | +0.0119 | 0.0395 | 0.0377 | 0.7436 | 0.7907 | +0.0022 |

### Échantillon Commun à Trois Méthodes : V2, B2-train et V2_sansEtat (2019)

| Modèle | Obs Communes | Biais (m³/m³) | RMSE (m³/m³) | ubRMSE (m³/m³) | $r(\mathrm{SMAP}^*, \mathrm{SSM}_{\mathrm{OL}})$ | $r_{\mathrm{anom}}$ | Contraste GMIA (JJA) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| V2_sansEtat | 2,368,661 | -0.0061 | 0.0451 | 0.0447 | 0.6086 | 0.9656 | +0.0042 |
| LGB_V2_Nominal | 2,368,661 | +0.0078 | 0.0327 | 0.0317 | 0.8531 | 0.8885 | +0.0022 |
| B2_train_CDF | 2,368,661 | +0.0124 | 0.0399 | 0.0380 | 0.7446 | 0.7862 | +0.0012 |

## 2. Performances Globales (2020)

### Échantillon Spécifique Assimilable (2020)

| Modèle | Obs Assimilables | % Assimilables | Rejets Flétrissement | Biais (m³/m³) | RMSE (m³/m³) | ubRMSE (m³/m³) | $r(\mathrm{SMAP}^*, \mathrm{SSM}_{\mathrm{OL}})$ | $r_{\mathrm{anom}}$ | Contraste GMIA (JJA) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| V2_sansEtat | 3,834,341 | 96.42% | 142,181 (3.58%) | +0.0183 | 0.0497 | 0.0462 | 0.6667 | 0.9628 | +0.0151 |
| LGB_V2_Nominal | 2,808,751 | 70.63% | 1,167,771 (29.37%) | +0.0092 | 0.0308 | 0.0294 | 0.8777 | 0.8841 | +0.0124 |
| B2_train_CDF | 2,927,357 | 73.62% | 763,665 (19.20%) | +0.0234 | 0.0476 | 0.0415 | 0.7353 | 0.7893 | +0.0112 |

### Échantillon Commun à Deux Méthodes : V2 et B2-train (2020)

| Modèle | Obs Communes | Biais (m³/m³) | RMSE (m³/m³) | ubRMSE (m³/m³) | $r(\mathrm{SMAP}^*, \mathrm{SSM}_{\mathrm{OL}})$ | $r_{\mathrm{anom}}$ | Contraste GMIA (JJA) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| V2_sansEtat | 2,451,049 | -0.0023 | 0.0455 | 0.0455 | 0.5797 | 0.9683 | +0.0286 |
| LGB_V2_Nominal | 2,451,049 | +0.0098 | 0.0321 | 0.0305 | 0.8627 | 0.8914 | +0.0145 |
| B2_train_CDF | 2,451,049 | +0.0165 | 0.0422 | 0.0388 | 0.7259 | 0.8027 | +0.0159 |

### Échantillon Commun à Trois Méthodes : V2, B2-train et V2_sansEtat (2020)

| Modèle | Obs Communes | Biais (m³/m³) | RMSE (m³/m³) | ubRMSE (m³/m³) | $r(\mathrm{SMAP}^*, \mathrm{SSM}_{\mathrm{OL}})$ | $r_{\mathrm{anom}}$ | Contraste GMIA (JJA) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| V2_sansEtat | 2,374,215 | -0.0004 | 0.0448 | 0.0448 | 0.5989 | 0.9684 | +0.0227 |
| LGB_V2_Nominal | 2,374,215 | +0.0110 | 0.0321 | 0.0302 | 0.8696 | 0.8890 | +0.0099 |
| B2_train_CDF | 2,374,215 | +0.0172 | 0.0427 | 0.0390 | 0.7279 | 0.7965 | +0.0127 |

## 3. Synthèse Comparative Saisonnée (Échantillon Spécifique)

| Année | Saison | Modèle | Biais (m³/m³) | RMSE (m³/m³) | ubRMSE (m³/m³) | $r(\mathrm{SMAP}^*, \mathrm{SSM}_{\mathrm{OL}})$ | $r_{\mathrm{anom}}$ |
| :---: | :---: | :--- | :---: | :---: | :---: | :---: | :---: |
| 2019 | DJF | V2_sansEtat | -0.0099 | 0.0452 | 0.0441 | 0.6782 | 0.9640 |
| 2019 | MAM | V2_sansEtat | -0.0043 | 0.0454 | 0.0452 | 0.6234 | 0.9643 |
| 2019 | JJA | V2_sansEtat | +0.0417 | 0.0517 | 0.0306 | 0.3977 | 0.9121 |
| 2019 | SON | V2_sansEtat | +0.0181 | 0.0460 | 0.0423 | 0.6559 | 0.9640 |
| 2019 | Annual | V2_sansEtat | +0.0080 | 0.0466 | 0.0460 | 0.6604 | 0.9618 |
| 2019 | DJF | LGB_V2_Nominal | +0.0038 | 0.0308 | 0.0306 | 0.8540 | 0.9282 |
| 2019 | MAM | LGB_V2_Nominal | +0.0030 | 0.0307 | 0.0306 | 0.8582 | 0.8644 |
| 2019 | JJA | LGB_V2_Nominal | +0.0048 | 0.0208 | 0.0202 | 0.8634 | 0.7527 |
| 2019 | SON | LGB_V2_Nominal | +0.0123 | 0.0345 | 0.0323 | 0.8501 | 0.8783 |
| 2019 | Annual | LGB_V2_Nominal | +0.0059 | 0.0311 | 0.0305 | 0.8638 | 0.8783 |
| 2019 | DJF | B2_train_CDF | +0.0172 | 0.0441 | 0.0406 | 0.7184 | 0.8135 |
| 2019 | MAM | B2_train_CDF | +0.0111 | 0.0413 | 0.0398 | 0.7190 | 0.7682 |
| 2019 | JJA | B2_train_CDF | +0.0156 | 0.0343 | 0.0305 | 0.7179 | 0.7885 |
| 2019 | SON | B2_train_CDF | +0.0229 | 0.0469 | 0.0409 | 0.6867 | 0.7775 |
| 2019 | Annual | B2_train_CDF | +0.0168 | 0.0433 | 0.0399 | 0.7451 | 0.7801 |
| 2020 | DJF | V2_sansEtat | +0.0010 | 0.0447 | 0.0447 | 0.6452 | 0.9569 |
| 2020 | MAM | V2_sansEtat | +0.0063 | 0.0507 | 0.0504 | 0.6668 | 0.9728 |
| 2020 | JJA | V2_sansEtat | +0.0422 | 0.0545 | 0.0345 | 0.4489 | 0.8917 |
| 2020 | SON | V2_sansEtat | +0.0235 | 0.0483 | 0.0422 | 0.6099 | 0.9651 |
| 2020 | Annual | V2_sansEtat | +0.0183 | 0.0497 | 0.0462 | 0.6667 | 0.9628 |
| 2020 | DJF | LGB_V2_Nominal | +0.0102 | 0.0322 | 0.0306 | 0.8404 | 0.9033 |
| 2020 | MAM | LGB_V2_Nominal | +0.0087 | 0.0342 | 0.0331 | 0.8694 | 0.9017 |
| 2020 | JJA | LGB_V2_Nominal | +0.0049 | 0.0201 | 0.0195 | 0.8975 | 0.6452 |
| 2020 | SON | LGB_V2_Nominal | +0.0113 | 0.0304 | 0.0282 | 0.8690 | 0.8823 |
| 2020 | Annual | LGB_V2_Nominal | +0.0092 | 0.0308 | 0.0294 | 0.8777 | 0.8841 |
| 2020 | DJF | B2_train_CDF | +0.0292 | 0.0482 | 0.0383 | 0.7203 | 0.7836 |
| 2020 | MAM | B2_train_CDF | +0.0191 | 0.0484 | 0.0444 | 0.7365 | 0.8093 |
| 2020 | JJA | B2_train_CDF | +0.0063 | 0.0332 | 0.0326 | 0.7309 | 0.7439 |
| 2020 | SON | B2_train_CDF | +0.0307 | 0.0525 | 0.0426 | 0.6437 | 0.7958 |
| 2020 | Annual | B2_train_CDF | +0.0234 | 0.0476 | 0.0415 | 0.7353 | 0.7893 |

