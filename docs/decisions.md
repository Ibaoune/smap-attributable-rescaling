# Registre des Décisions d'Architecture et Méthodologiques (ADR)

Ce document consigne les décisions méthodologiques formelles actées pour le projet
**SMAP Attributable Rescaling (SAR)**, ainsi que les points ouverts reportés.

---

## Décision 1 : Cible d'apprentissage signée ($d = \text{SMAP}_{\text{brut}} - \text{SSM}_{\text{OL}}$)
- **Contexte** : Le CDF matching produit une variable transformée sans référence directe à la physique du modèle. Pour rendre la correction attribuable et interprétable, nous prédisons directement l'écart de biais.
- **Décision** : La cible est la différence algébrique signée :
  $$d = \text{SMAP}_{\text{brut}} - \text{SSM}_{\text{OL}}$$
  exprimée en $\mathrm{m}^3/\mathrm{m}^3$.
- **Rationnel** : Un signe positif ($d > 0$) indique que le radiomètre SMAP voit un sol plus humide que l'Open Loop ; un signe négatif ($d < 0$) indique un sol vu plus sec. Ce formalisme permet de décomposer l'erreur en composantes attribuables (ex. forçage de pluie sous-estimé, végétation dense, irrigation omise).
- **Statut** : Acté.

---

## Décision 2 : Utilisation de la moyenne journalière de l'Open Loop (`SoilMoist_tavg`)
- **Contexte** : Dans la configuration `OPL_noirr_2016_2020` de Noah-MP sous LIS, les sorties n'ont été écrites qu'au pas journalier (`1da`, moyenne sur 24 heures). Les sorties horaires permettant d'isoler l'état du modèle à 06h00 (passage AM) et 18h00 (passage PM) ne sont disponibles sur le HPC que pour l'année 2018 (`sensitivity_2018/OL_ctrl_hourly_2018`).
- **Décision** : Pour couvrir l'ensemble des 5 années (2016–2020), nous utilisons la moyenne journalière 24h `SoilMoist_tavg` (couche 1, 0–10 cm) comme référence de l'OL.
- **POINT OUVERT (Reporté)** : L'extraction de l'OL à l'heure exacte du passage satellitaire (06h / 18h) est reportée. L'audit réalisé sur l'année 2018 (`smap-xai-audit/reports/audits/diag2018_e6_clean/ol_smap_overpass_sampling_bias.csv`) démontre que le biais d'échantillonnage diurne moyen de l'OL est faible :
  - 06h00 vs moyenne 24h : $+0,0001$ à $+0,0034\,\mathrm{m}^3/\mathrm{m}^3$ selon les saisons et textures.
  - 18h00 vs moyenne 24h : $-0,0002$ à $-0,0036\,\mathrm{m}^3/\mathrm{m}^3$.
  - Amplitude diurne globale : $0,0005$ à $0,0070\,\mathrm{m}^3/\mathrm{m}^3$.
  Ce point pourra être réexaminé si une relance complète de l'OL horaire sur 5 ans est effectuée ultérieurement.
- **Statut** : Acté (moyenne journalière retenue) avec point ouvert documenté.

---

## Décision 3 : Contrôle Qualité (QC) et Filtrage des Observations
- **Contexte** : LIS applique deux niveaux de filtrage :
  1. Le plugin d'observation SMAP (`read_NASASMAPsm.F90`) filtre sur le bit 0 du `retrieval_qual_flag == 0` et élimine les pixels où VWC > 5 kg/m².
  2. Le module de pré-assimilation Noah-MP (`noahmp401_qc_soilmobs.F90`) rejette les observations en cas de pluie incidente ($> 3\cdot 10^{-6}\,\mathrm{kg/m}^2/\mathrm{s}$), sol gelé, neige, forêt (type IGBP $\le 4$), végétation verte dense (`shdfac` $> 0,9$), ou si l'observation est trop proche des bornes physiques du sol ($\text{smobs} - \text{smcwlt} < 0,02$ ou $\text{smcmax} - \text{smobs} < 0,02$).
- **Décision** :
  - Pour définir la validité de la cible SMAP, **seul le flag de qualité SMAP** (bit 0 de `retrieval_qual_flag == 0`, qualité recommandée) est utilisé comme critère d'inclusion.
  - Les contrôles environnementaux de LIS (`noahmp401_qc_soilmobs.F90`) **ne censurent pas** l'échantillon d'apprentissage de SAR.
  - Au lieu de cela, chaque contrôle LIS est reproduit rigoureusement et conservé sous forme de **colonne de masque booléen** (`qc_lis_rain`, `qc_lis_frozen`, `qc_lis_forest`, `qc_lis_snow`, `qc_lis_high_veg`, `qc_lis_sat_limit`, `qc_lis_wilt_limit`, `qc_lis_vwc_gt_5`).
- **Rationnel** : Cela permet aux modèles SAR d'apprendre sur la distribution complète des observations satellitaires recommandées, tout en rendant possible l'audit précis de la part des données rejetées par LIS et l'analyse de sensibilité.
- **Statut** : Acté.

---

## Décision 4 : Reprojection spatiale par plus proche voisin identique à LIS
- **Contexte** : Le système LIS assimile les données SMAP Enhanced (EASE-Grid 2.0 9 km) en projetant chaque maille du domaine cible (NorthMor 121 × 181, 0,05°) vers la cellule SMAP la plus proche via la sous-routine Fortran `neighbor_interp` (`neighbor_interp_input_withgrid.F90`).
- **Décision** : Le module `src/sar/regrid.py` reproduit de manière déterministe et exacte l'arrondi au plus proche voisin de LIS (`nint(xi)`, `nint(yi)` dans le repère de grille).
- **Validation** : Cette implémentation doit être validée empiriquement par comparaison directe avec les fichiers `DAOBS` issus de la simulation `DA_nocdf_noirr_2016_2020` (écart attendu strictement nul, aux arrondis de troncature près).
- **Statut** : Acté.

---

## Décision 5 : Séparation stricte des passages AM et PM
- **Contexte** : Dans `read_NASASMAPsm.F90` (lignes 280–298), LIS DA applique une règle asymétrique : le passage AM (06h) est prioritaire, et le passage PM (18h) n'est injecté que là où l'observation AM est absente.
- **Décision** : Pour le projet SAR, les deux passages orbitaux sont traités de manière autonome et symétrique. Chaque pixel-jour-passage constitue une ligne distincte dans la table de modélisation avec un attribut `pass` $\in \{\text{'AM'}, \text{'PM'}\}$.
- **Rationnel** : La physique de surface (température, gradients d'humidité, rosée matinale, stratification de la couche limite) diffère profondément entre 06h00 et 18h00. Écraser un passage au profit de l'autre biaiserait l'apprentissage de la correction.
- **Statut** : Acté.

---

## Décision 6 : Structuration des Prédicteurs en Trois Groupes Fonctionnels
- **Contexte** : Le rescaling par CDF matching classique projette indistinctement toutes les variations de l'observation sur la climatologie du modèle, effaçant ainsi des signaux réels comme l'irrigation agricole non simulée.
- **Décision** : Les prédicteurs de SAR sont explicitement structurés en trois groupes :
  1. `removable` (à retirer de SMAP) : Variables liées aux artefacts instrumentaux et biais systématiques (altitude, pente continue, slopetype, fractions de texture, fractions d'occupation du sol, VOD, VWC, rugosité, Tsfc, fraction d'eau libre, surface flag, passage AM/PM).
  2. `retained` (à conserver dans l'observation) : Signaux physiques réels absents du modèle et incertitudes de forçage :
     - `irrigfrac_gmia` : **conservé** impérativement pour préserver l'incrément d'irrigation détecté par SMAP et empêcher son écrasement.
     - `precip_mswep`, `delta_precip_imerg_mswep` : écarts de forçage pluviométrique.
     - `precip_1d_sum`, `precip_3d_sum`, `precip_7d_sum`, `days_since_rain_gt_1mm` : mémoire hydrique antécédente.
  3. `context` (statut testé par analyse de sensibilité) : Variables temporelles et d'état antécédent du modèle (`doy_sin`, `doy_cos`, états OL à $t-1$, `ssm_rel_wilt_ref` à $t-1$). Leur statut définitif (conservé ou retiré) sera tranché expérimentalement.
- **Statut** : Acté.

---

## Décision 7 : Règle Stricte Anti-Fuite (Étanchéité Temporelle et Non-Prédicteurs)
- **Contexte** : Dans un cadre supervisé visant à prédire $d = \text{SMAP}_{\text{brut}} - \text{SSM}_{\text{OL daily}}$, l'utilisation directe de grandeurs contemporaines au jour $t$ issues du modèle ou de la cible crée une fuite d'information directe ou un biais d'anticipation.
- **Décision** :
  1. **États du modèle à $t-1$** : Aucun prédicteur ne contient l'état de l'OL du jour $t$. Toutes les variables d'état et flux de l'OL (`ssm_lag1`, `sm_layer2_lag1` à `sm_layer4_lag1`, `rzsm_lag1`, `et_lag1`, `surface_runoff_lag1`, `baseflow_lag1`, `lai_lag1`, `ssm_rel_wilt_ref_lag1`) sont décalées d'au moins 1 jour ($t-1$).
  2. **Interdiction de `smap_sm` comme prédicteur** : L'observation SMAP brute du jour $t$ intervient exclusivement comme composante de la cible $d$. Elle n'est en aucun cas un prédicteur explicatif.
  3. **Précipitations du jour $t$** : La précipitation totale journalière IMERG du jour $t$ n'est pas connue à 06h00 (passage AM). Par conséquent, les cumuls de pluie utilisés comme prédicteurs sont strictement antécédents (`precip_1d_sum`, `precip_3d_sum`, `precip_7d_sum` arrêtés à $t-1$). Si la pluie du jour $t$ devait être utilisée, elle exigerait d'être tronquée à l'heure du passage satellitaire via les forçages demi-horaires IMERG (05h00 UTC pour AM, 17h00 UTC pour PM) ; à défaut, elle est strictement exclue des prédicteurs pour éliminer toute fuite.
  4. **Composantes de la cible dans la table** : `ssm_ol_daily` et `smap_sm` sont stockées dans la table Parquet à des fins de calcul de diagnostics et d'audit, mais sont formellement marquées « non-prédicteur » dans `docs/data_contract.md`.
- **Statut** : Acté.

---

## Décision 8 : Source autoritaire pour la fraction irriguée (FAO GMIA v5)
- **Contexte** : Dans le fichier maître de paramètres d'entrée de LIS `NoahMP_Morocco/data/lis_input/lis_input_NorthMor_5km.nc`, la variable `IRRIGFRAC` est strictement nulle sur l'ensemble des 21 901 mailles du domaine NorthMor (`min=0.0`, `max=0.0`, `mean=0.0`), de même que dans `lis_input_NorthMor_5km_irr.nc`. Cette vacuité s'explique par le fait que les simulations historiques Noah-MP ont été exécutées en configuration non irriguée (`noirr`), sans initialisation de la fraction d'irrigation dans `lis_input`.
- **Décision** : La source faisant autorité pour quantifier la fraction équipée pour l'irrigation est la base de données globale de la FAO : **GMIA v5** (*Global Map of Irrigation Areas*, version 5.0), située dans `NoahMP_Morocco/data/land_params/GMIA/gmia_v5_aei_pct.asc` (matrice binaire optimisée `gmia_v5_aei_pct.bin`).
- **Méthode** :
  - Sous-ensemble extrait sur la fenêtre géographique du domaine NorthMor ($[29.8^\circ\text{N}, 36.2^\circ\text{N}] \times [-10.2^\circ\text{E}, -0.8^\circ\text{E}]$).
  - Interpolation spatiale sur la grille cible 0,05° (`lat`, `lon`) par interpolation bi-linéaire sur grille régulière (`scipy.interpolate.RegularGridInterpolator`, `bounds_error=False`, `fill_value=0.0`).
  - Conversion d'unité : passage du pourcentage $[0, 100\,\%]$ à une fraction adimensionnelle $[0, 1]$ (`irrigfrac_gmia = gmia_5km / 100.0`).
- **Validation** : La grille interpolée présente une moyenne de 0,0255 (2,55 %) sur NorthMor, avec un maximum de 0,9550 (95,50 % dans le bassin du Gharb/Sebou).
- **Statut** : Acté.

---

## Décision 9 : Diagnostic du Signal d'Irrigation Dynamique (Événements d'Humidification sans Pluie)
- **Contexte** : Dans la Phase 2a, le contraste statique GMIA >30% vs 0% sur l'écart $d = \text{SMAP} - \text{OL}$ présente un intervalle de confiance recouvrant zéro en Clay Loam. Pour quantifier la dynamique événementielle des hausses d'humidité indépendamment du biais statique moyen, un diagnostic temporel d'« humidification sans pluie » est appliqué.
- **Décision** :
  1. **Définition de l'événement** : Paires d'observations satellitaires SMAP consécutives du même passage orbital (AM–AM ou PM–PM), séparées d'au plus 3 jours ($1 \le \Delta t \le 3$), satisfaisant simultanément :
     - Hausse de l'humidité du sol : $\Delta\text{SM} = \text{SM}(t) - \text{SM}(t - \Delta t) > \text{seuil}_{\text{SM}}$ (par défaut 0,03 m³/m³).
     - Précipitation IMERG cumulée sur l'intervalle $[t - \Delta t, t]$ : $P_{\text{cum}} < \text{seuil}_{P}$ (par défaut 1,0 mm).
  2. **Témoin modèle (Open Loop Noah-MP)** : Le même diagnostic est appliqué strictement sur la série temporelle de l'OL (`ssm_ol_daily`). Noah-MP étant simulé sans module d'irrigation (`noirr`), ce témoin permet de valider le comportement hydrologique attendu (zéro réhumidification sans apport pluviométrique).
  3. **Stratification et incertitudes** : Calcul de la fréquence d'occurrence par classe GMIA (0%, 0-10%, 10-30%, >30%) $\times$ texture $\times$ mois. Intervalles de confiance à 95% calculés par bootstrap par blocs spatiaux de 1° (500 itérations), avec décompte systématique des mailles et des blocs distincts.
  4. **Sensibilité** : Test de deux autres jeux de seuils (laxe : 0,02 m³/m³ et 1,0 mm ; strict : 0,04 m³/m³ et 0,5 mm) configurés dans `configs/irrigation_diagnostic.yaml`.
- **Statut** : Acté.

---

## Décision 10 : Protocole d'Entraînement et de Rescaling Attribuable Phase 2b (Random Forest)
- **Contexte** : Apprentissage du premier modèle de correction supervisée explicable alternative au CDF matching (Jalon H4).
- **Décision** :
  1. **Population d'entraînement (2016–2018)** : Observations passant l'ensemble des contrôles de qualité (QC) de LIS DA à l'exclusion de la règle de flétrissement.
  2. **Sous-échantillonnage stratifié spatialement** : Pour pallier l'hétérogénéité orbitale et la disparité des masquages QC entre cellules, un échantillonnage aléatoire stratifié uniforme de 20 observations par pixel est appliqué sur 2016–2018 (10 par an maximum).
  3. **Validation croisée spatiale équilibrée** : 5 plis spatiaux constitués de blocs géographiques de 1° regroupés par compacité spatiale et équilibrés en effectif de mailles.
  4. **Formulation du Rescaling Attribuable (SAR)** :
     - Modèle principal (SAR main) : $\text{SMAP}^* = \text{SMAP} - (\Phi_{\text{removable}} + \phi_0)$. Le groupe `retained` (dont `irrigfrac_gmia` et les écarts pluviométriques) est conservé intact dans l'observation corrigée.
     - Variante de sensibilité : $\text{SMAP}^*_{\text{ctx}} = \text{SMAP} - (\Phi_{\text{removable}} + \Phi_{\text{context}} + \phi_0)$, permettant de quantifier l'impact du retrait du contexte temporel/modèle.
  5. **Recalcul du flétrissement et protocole d'évaluation** : La règle $\text{SMAP}^* < \theta_{\text{wlt}} + 0.02$ est recalculée pour chaque observation corrigée sur l'année de validation 2019 (`split == 'val'`). Évaluation strictement identique au protocole Phase 2a (échantillons spécifique et commun à B0/B1/B2/RF/RF-ctx). Année 2020 scellée.
- **Statut** : Acté.

---

## Décision 11 : Remplacement du Témoin OL par Différence de Différences (DiD) et Tendance Continue
- **Contexte** : Dans la simulation Noah-MP Open Loop, l'irrigation n'est pas modélisée (`noirr`). Le témoin OL d'humidification sans pluie est donc nul par construction (0,000 % d'événements) et n'apporte aucune information empirique supplémentaire.
- **Décision** :
  1. **Différence de différences (DiD)** : Pour contrôler les effets fixes spatiaux de texture et les variations saisonnières climatiques, le signal dynamique est quantifié par :
     $$\text{DiD} = [f(>30\,\%) - f(0\,\%)]_{\text{JJA}} - [f(>30\,\%) - f(0\,\%)]_{\text{DJF}}$$
     à texture fixée, avec intervalles de confiance à 95 % par bootstrap sur blocs de 1°.
  2. **Test de tendance continue** : Régression linéaire de la fréquence d'humidification sans pluie en fonction de la fraction GMIA continue ($[0, 1]$), par texture et par saison, rapportant la pente $\beta$ (%/fraction GMIA) et la corrélation de Pearson $r$, avec intervalles de confiance à 95 % par bootstrap sur blocs de 1°.
- **Statut** : Acté et intégré dans `scripts/08_diagnose_dynamic_irrigation.py`.

---

## Décision 12 : Passage à LightGBM et Attribution TreeSHAP Exacte (Phase 2c)
- **Contexte** : Le Random Forest avec TreeExplainer Python et approximations de Saabas limitait la taille d'entraînement (20 obs/pixel) et présentait des déviations d'additivité.
- **Décision** :
  1. **Algorithme principal** : LightGBM (`LGBMRegressor`, 300 estimateurs, `learning_rate=0.05`, `num_leaves=63`). Le Random Forest est conservé uniquement à titre de comparaison historique.
  2. **Taille d'échantillon d'entraînement** : Échantillon stratifié de 100 observations par pixel tirées uniformément parmi les observations non-wilt QC-valides sur 2016–2018 (soit 1 425 000 observations sur 14 250 pixels).
  3. **Attribution TreeSHAP exacte** : Calcul natif C++ par `model.booster_.predict(X, pred_contrib=True)` sur l'intégralité des 3 660 799 observations de l'année de validation 2019. Aucune approximation de Saabas n'est autorisée. L'additivité exacte de Lundberg ($\sum \phi_j + \phi_0 = \hat{y}$) est vérifiée numériquement (déviation maximale $\le 10^{-15}$).
- **Statut** : Acté et intégré dans `scripts/10_train_phase2c_lightgbm.py`.

---

## Décision 13 : Partitionnement du Contexte et Variantes de Rescaling (V1, V2, V3)
- **Contexte** : Dans `configs/predictors.yaml`, le groupe contexte regroupe à la fois des représentations temporelles/statiques d'état et des flux dynamiques de processus.
- **Décision** :
  1. **Scission du groupe contexte** :
     - `context_representation` (4 variables) : `doy_sin`, `doy_cos`, `ssm_lag1`, `ssm_rel_wilt_ref_lag1`.
     - `context_process` (8 variables) : `sm_layer2_lag1`, `sm_layer3_lag1`, `sm_layer4_lag1`, `rzsm_lag1`, `et_lag1`, `surface_runoff_lag1`, `baseflow_lag1`, `lai_lag1`.
  2. **Trois variantes de correction additive** (toutes avec $\phi_0$) :
     - **V1 (removable)** : $\text{SMAP}^*_{\text{V1}} = \text{SMAP} - (\Phi_{\text{removable}} + \phi_0)$.
     - **V2 (removable + context_representation)** : $\text{SMAP}^*_{\text{V2}} = \text{SMAP} - (\Phi_{\text{removable}} + \Phi_{\text{context\_rep}} + \phi_0)$.
     - **V3 (removable + all context)** : $\text{SMAP}^*_{\text{V3}} = \text{SMAP} - (\Phi_{\text{removable}} + \Phi_{\text{context\_rep}} + \Phi_{\text{context\_proc}} + \phi_0)$ (analogue de RF-ctx).
  3. **Métriques requises** : Pour chaque variante, rapport systématique de la correction moyenne appliquée $\overline{\Delta\text{SMAP}}$ et du biais résiduel $\overline{d_{\text{res}}}$ par saison (DJF, MAM, JJA, SON) et en annuel, en plus du protocole complet 2a.
- **Statut** : Acté et intégré dans `configs/predictors.yaml` et `scripts/10_train_phase2c_lightgbm.py`.

---

## Décision 14 : Reconstruction LDT de la Référence CDF B2-train (2016-01-01 à 2019-01-01)
- **Contexte** : La référence historique B2 (2016–2021) englobait la période d'évaluation 2019 et la période scellée 2020.
- **Décision** : Reconstruire avec LDT les fichiers CDF observation et modèle strictement sur la période d'entraînement 2016-01-01 00:00:00 à 2019-01-01 00:00:00 dans `experiments/ldt_b2_train/` (accord utilisateur explicite reçu). Cette nouvelle référence, notée **B2-train**, élimine toute fuite temporelle et est intégrée à l'ensemble des comparaisons du protocole 2a.
- **Statut** : Exécuté et validé.

---

## Décision 15 : Méthode candidate figée avant le test 2020
- **Contexte** : À l'issue des phases d'audit et d'évaluation comparative (Phases 2a, 2a-bis, 2b et 2c), une méthode candidate unique doit être formalisée et figée méthodologiquement avant toute ouverture ou inférence sur l'année de test 2020 scellée.
- **Décision (Spécification de la méthode candidate)** :
  1. **Variante de correction retenue : V2 (Removable + Context Representation)** :
     $$\mathrm{SMAP}^*_{\mathrm{V2}} = \mathrm{SMAP} - (\Phi_{\mathrm{removable}} + \Phi_{\mathrm{context\_rep}} + \phi_0)$$
     Elle retire les biais instrumentaux et radiométriques attribués au groupe `removable` ainsi que les effets d'état/représentation temporelle du groupe `context_rep`, tout en préservant intégralement dans l'observation corrigée les signaux réels conservés (`retained`, incluant GMIA et les écarts pluviométriques) et sans soustraire les flux dynamiques de processus (`context_proc`).
  2. **Structure des 4 groupes de prédicteurs (66 variables)** :
     - `removable` (47 variables) : altitude, pente, slopetype, 16 fractions de texture, 20 fractions d'occupation du sol, corps d'eau statique, drapeau de surface, température de surface, opacité de la végétation, contenu en eau de la végétation, rugosité (`roughness_coefficient`, `roughness_is_nan`), et passage (`pass_is_pm`).
     - `retained` (7 variables) : `irrigfrac_gmia`, `delta_precip_imerg_mswep`, `precip_mswep`, `precip_1d_sum`, `precip_3d_sum`, `precip_7d_sum`, `days_since_rain_gt_1mm`.
     - `context_representation` (4 variables) : `doy_sin`, `doy_cos`, `ssm_lag1`, `ssm_rel_wilt_ref_lag1`.
     - `context_process` (8 variables) : `sm_layer2_lag1`, `sm_layer3_lag1`, `sm_layer4_lag1`, `rzsm_lag1`, `et_lag1`, `surface_runoff_lag1`, `baseflow_lag1`, `lai_lag1`.
  3. **Architecture et hyperparamètres LightGBM** :
     - Algorithme : `LGBMRegressor`
     - Paramètres : `objective='regression'`, `metric='rmse'`, `boosting_type='gbdt'`, `n_estimators=300`, `learning_rate=0.05`, `num_leaves=63`, `max_depth=-1`, `subsample=0.8`, `colsample_bytree=0.8`, `random_state=42`.
     - Traitement des données manquantes : branchement natif par LightGBM des NaN sur `roughness_coefficient` (sans imputation par zéro), couplé à l'indicateur binaire `roughness_is_nan`.
     - Attribution explicable : TreeSHAP exact natif (`pred_contrib=True`), déviation d'additivité vérifiée $\le 10^{-15}$.
  4. **Protocole d'échantillonnage d'entraînement (2016–2018)** :
     - Échantillon stratifié spatialement d'au plus 100 observations par pixel, strictement sans remise (`replace=False`, sans doublons), extrait des observations passant les filtres QC LIS hors flétrissement.
     - Suivi systématique de la distribution d'échantillonnage (minimum, médiane, et décompte des pixels à moins de 100 observations).
  5. **Protocole d'évaluation et métriques standardisées** :
     - Recalcul de la règle de flétrissement sur l'observation corrigée : $\mathrm{SMAP}^* \ge \theta_{\mathrm{wlt}} + 0{,}02$.
     - Évaluation sur l'échantillon assimilable spécifique et sur l'échantillon commun aux références (B0, B1, B2, B2-train).
     - Métriques obligatoires : Biais ($d_{\mathrm{res}} = \mathrm{SMAP}^* - \mathrm{SSM}_{\mathrm{OL}}$), RMSE, ubRMSE, corrélation avec l'open loop ($r_{\mathrm{SMAP}^* \mathrm{vs} \mathrm{OL}}$), corrélation d'anomalies temporelles avec SMAP brut ($r_{\mathrm{anom}}$), part d'observations assimilables et part de rejets au flétrissement.
     - Contraste dynamique GMIA (Clay Loam JJA, $>30\,\%$ vs $0\,\%$) avec intervalle de confiance à 95 % par bootstrap sur blocs spatiaux de 1° ($B=500$) et décompte des blocs distincts.
     - Stratification saisonnière intégrale (DJF, MAM, JJA, SON, Annuel).
  6. **Modalités d'exécution sur l'année de test 2020 scellée** :
     - Le test 2020 utilise les modèles déjà entraînés sur 2016–2018, sans réentraînement ni changement d'hyperparamètres ; la référence est le CDF B2-train existant (2016-01-01 → 2019-01-01).
     - Critère de succès fixé avant ouverture : V2 bat B2-train sur le biais absolu et sur r_anom_with_smap_raw, sur l'échantillon spécifique et sur l'échantillon commun, et la RMSE sur l'échantillon commun ne dépasse pas celle de B2-train de plus de 5 %.
     - 2020 est ouvert une seule fois ; aucune modification de code, de groupes ou de seuils après ouverture ; un résultat défavorable est rapporté tel quel.
- **Statut** : Actée.
- **Erratum de libellé (Phase 3)** : Le libellé « Verdict global avant ouverture » figurant dans le rapport de Phase 3 (`reports/phase3_test2020_report.md`, section 1) doit se lire « Verdict de la Décision 15 ». Le rapport reste strictement inchangé.
---

## Décision 16 : Protocole d'évaluation du pilote DA-V2 sur l'année 2019 et critères d'extension
- **Contexte** : Avant la fin de l'exécution du premier mois des trois chaînes pilotes de l'année 2019 (`DA_nocdf_2019`, `DA_cdftrain_2019`, `DA_v2_2019`) et avant que leurs résultats ne soient disponibles, le protocole d'évaluation de la méthode candidate V2 et les critères formels gouvernant l'éventuelle extension à la période continue quinquennale 2016–2020 sont pré-enregistrés de manière transparente et figée.
- **Statut** : **Actée** (ratifiée avant la fin du mois de janvier 2019 des trois chaînes).
- **Périodes d'évaluation** :
  1. Année 2019 complète (du 2019-01-01 au 2020-01-01) ;
  2. Sous-période février–décembre 2019 seule (afin d'isoler l'évaluation d'éventuels régimes transitoires d'initialisation en janvier consécutifs au spin-up d'ensemble coldstart).
- **Critères formels de décision** :
  - **Critère C1 (Incrément superficiel moyen)** :  
    $$|\overline{\Delta\theta_1}|_{\text{DA-V2}} < |\overline{\Delta\theta_1}|_{\text{DA-NoCDF}}$$  
    L'« incrément moyen couche 1 » $\overline{\Delta\theta_1}$ est défini strictement comme la moyenne de $(\theta_1^{\text{analyse}} - \theta_1^{\text{prévision}})$ de la couche 1 ($0\text{--}10\text{ cm}$) sur l'ensemble des cycles d'assimilation EnKF et tous les pixels terre du domaine sur l'année 2019. On prend ensuite la valeur absolue de cette moyenne spatio-temporelle. Ce critère sanctionne la réduction effective du biais structurel d'innovation.
  - **Critère C2 (Bilan volumique d'eau ajoutée par l'assimilation)** :  
    $$|W_{\text{assim}}|_{\text{DA-V2}} < |W_{\text{assim}}|_{\text{DA-NoCDF}}$$  
    La valeur absolue de l'eau cumulée ajoutée par l'assimilation sur l'année 2019 (en mm, moyenne domaine, calculée par la somme temporelle et verticale des incréments pondérés par les épaisseurs des couches de sol : $\sum_t \sum_{l=1}^4 \Delta\theta_l(t) \cdot \Delta z_l$, avec $\Delta z = [0{,}1; 0{,}3; 0{,}6; 1{,}0]\text{ m}$) doit être strictement inférieure sous DA-V2 à celle de DA-NoCDF (suppression de l'injection massive et déséquilibrante d'eau dans le bilan hydrique).
  - **Critère C3 (Performance hydrologique aux exutoires du Bouregreg)** :  
    $$\overline{\text{KGE}}_{\text{jour}}(\text{DA-V2}) \ge \overline{\text{KGE}}_{\text{jour}}(\text{DA-CDF-train}) - 0{,}05$$  
    Le KGE journalier moyen calculé sur l'année 2019 aux stations hydrométriques indépendantes du bassin du Bouregreg (`b_l_chafia`, `b_s_jabeur` et `b_a_loudah`) ne doit pas se dégrader de plus de $0{,}05$ sous DA-V2 par rapport à DA-CDF-train.  
    *Initialisation hydrodynamique commune :* Pour assurer une stricte comparabilité hydrodynamique et éliminer tout biais d'état initial, le modèle de routage HyMAP2 des trois expériences est initialisé au 2019-01-01 à partir du **même état hydraulique restart issu de l'Open-Loop corrigée de P1** :  
    `LIS_RST_HYMAP2_router_201812312345.d01.nc` (situé dans `experiments/NorthMor/routing/output/OPL_2016_2020_corrigee/ROUTING/201812/`).
- **Note méthodologique sur le doublon hydrométrique Ain Loudah / S.M. Cherif** :  
  L'inventaire technique (`docs/phase4_eval_inventory.md`) a mis en évidence que les séries journalières observées d'Ain Loudah (`b_a_loudah`, oued Korifla) et de S.M. Cherif (`b_s_cherif`, oued Mechraa) dans les fichiers originaux de l'ABH Bouregreg-Chaouia sont rigoureusement identiques à $100\,\%$ sur l'ensemble de la période 2016–2020 (1 827 jours identiques). Ces deux enregistrements administratifs ne constituent pas deux mesures indépendantes sur le terrain. En conséquence, la station `b_s_cherif` est explicitement exclue du calcul de la moyenne de C3 afin d'éviter toute surpondération artificielle d'un doublet dupliqué ; seules les 3 stations physiques indépendantes (`b_l_chafia`, `b_s_jabeur`, `b_a_loudah`) composent l'évaluation de C3.
- **Règle de décision pour la qualification du pilote** :
  - Le pilote 2019 est qualifié de **« prometteur »** si et seulement si **les trois critères C1, C2 et C3 sont simultanément satisfaits**.
  - Si le pilote est qualifié de prometteur, **l'extension de l'assimilation DA-V2 à l'ensemble de la période quinquennale 2016–2020 est alors déclenchée**.
  - Si l'un des critères n'est pas rempli, le pilote n'est pas qualifié de prometteur et l'extension à 2016–2020 n'est pas lancée.
- **Diagnostics de caractérisation rapportés (non éliminatoires)** :
  1. Moyenne, écart-type et écart-type normalisé des innovations ($y - H(x)$) ;
  2. Autocorrélation temporelle à un jour des innovations (lag-1 autocorrelation) ;
  3. Nombre et fraction d'observations effectivement assimilées sur le domaine ;
  4. **Bilan des débits par rapport à l'Open-Loop corrigée de P1** : analyse du volume annuel de ruissellement total ($Q_{\text{tot}} = Q_s + Q_{sb}$) généré par Noah-MP et confrontation aux débits cumulés observés (fermeture du bilan sans artéfact hydrodynamique) ;
  5. **Corrélation de l'évapotranspiration (ET) avec GLEAM v4.3a** : évaluation de la cohérence spatio-temporelle de l'ET simulée par rapport aux 4 110 mailles de la référence harmonisée GLEAM ;
  6. **Corrélation de l'humidité racinaire (couches 2–3) avec ASCAT SWI $T=20$** : évaluation de la dynamique temporelle du stock racinaire simulé contre l'indice satellitaire indépendant Soil Water Index d'ASCAT ($T=20\text{ jours}$) sur les mailles naturelles non irriguées ;
  7. **Évaluation du Sebou en KGE mensuel par station** : calcul du KGE au pas mensuel sur les stations disposant de données en 2019 (`ain_timedrine`, `azzaba`, `dar_el_hamra`, `pont_ait_aissa`, ainsi que `ait_khabbach` et `pont_de_mdez` sur leurs 8 mois observés), rapporté à titre purement indicatif en raison de la faible taille d'échantillon ($N \le 12$) ;
  8. Découpage saisonnier systématique (DJF, MAM, JJA, SON) et analyse sur la période février–décembre 2019 seule pour l'ensemble de ces grandeurs.
- **Amendement aux diagnostics hydrologiques (ratifié avant le lancement de l'évaluation)** :
  1. **Décomposition analytique du KGE** : Les KGE journaliers de l'année 2019 obtenus dans P1 aux stations du Bouregreg (`b_l_chafia`, `b_s_jabeur`, `b_a_loudah`) étant très négatifs (respectivement -8,95, -1,87 et -18,74 sous DA-NoCDF ; -3,25, -0,79 et -18,38 sous DA-CDF), le score KGE agrégé masque l'origine exacte des écarts. Sont donc rapportées pour chaque station du Bouregreg et chaque simulation les composantes canoniques du KGE :
     - Corrélation temporelle : $r = \text{corr}(s, o)$ ;
     - Ratio de variabilité : $\alpha = \sigma_s / \sigma_o$ ;
     - Ratio de débit moyen : $\beta = \mu_s / \mu_o$ ;
     - Pourcentage de biais volumique : $\text{PBIAS} = 100 \times \frac{\sum (s - o)}{\sum o} = 100 \times (\beta - 1)$ (en %).
  2. **Référence Open-Loop de P1** : L'Open-Loop corrigée de P1 (`OPL_2016_2020_corrigee`, routage HyMAP2 initialisé avec l'état hydraulique corrigé `LIS_RST_HYMAP2_router_201812312345`) est formellement ajoutée comme référence dans l'ensemble des tableaux de débits (`phase4_decision16_streamflow_kge.csv` et rapport synthétique).
  3. **Périmètre d'application** : Cet amendement concerne exclusivement les diagnostics de caractérisation non éliminatoires ; les critères formels de qualification C1, C2 et C3 restent strictement inchangés.

---

## Décision 16 — analyse post hoc de C3 (non décisionnelle)
- **Hypothèse** : L'élévation des débits commune à tous les runs DA (y compris DA-NoCDF, qui retire 76 mm) vient du ruissellement moyen de l'ensemble perturbé, pas des observations.
- **Expérience** : `ENS_OL_2019`, 20 membres, mêmes perturbations GMAO et même graine, départ du restart `ENS_OL_2018Q4` (`LIS_RST_NOAHMP401_201901010000.d01.nc`), sans assimilation, du 2019-01-01 au 2020-01-01, dans un répertoire `run/` isolé, puis HyMAP avec la même chaîne et le même restart HyMAP que les DA (`LIS_RST_HYMAP2_router_201812312345.d01.nc`).
- **Grandeurs rapportées (pour chaque station du Bouregreg : `b_l_chafia`, `b_s_jabeur`, `b_a_loudah`)** :
  - KGE, r, alpha, beta et PBIAS pour OL P1, ENS_OL_2019 et les 3 DA (`DA-NoCDF`, `DA-CDF-train`, `DA-V2`) ;
  - Part expliquée par l'ensemble :
    $$\text{Part expliquée} = \frac{\beta_{\text{ENSOL}} - \beta_{\text{OLP1}}}{\beta_{\text{DA}} - \beta_{\text{OLP1}}}$$
    pour chaque run DA.
- **Portée et statut** : Analyse post hoc de compréhension physique. **Le verdict de la Décision 16 ne change pas** (le verdict C3 non validé et le rejet de l'extension 2016–2020 restent définitifs).

---

## Analyses complémentaires version courte (pré-enregistrées)

Dans le cadre de l'adoption de la « version courte » de la Phase 3 (méthode, évaluation en amont du filtre et pilote DA 2019 ; extension DA 2016–2020 reportée après soumission du papier), les analyses complémentaires suivantes sont formellement pré-enregistrées avant toute soumission de calcul :

### Erratum (pré-enregistrement des analyses complémentaires)
- **Nomenclature des 4 groupes de prédicteurs** : Les 4 groupes formels sont `removable`, `retained`, `context_representation` et `context_process`. La mention « Static, Forcing, State, Seasonality » constituait une erreur de rédaction matérielle dans l'entrée initiale.
- **Critère d'ordre bloc par bloc** : Le critère d'ordre des groupes s'entend bloc par bloc : pour chaque bloc spatial (fold 0 à 4), l'ordre XGBoost doit être strictement identique à l'ordre LightGBM de ce même bloc, et cela dans **5 blocs sur 5**.

### 1. Robustesse de l'Hypothèse H4 sous XGBoost
- **Données et protocole** : Mêmes données matricielles, mêmes 66 prédicteurs, mêmes 5 blocs spatiaux (spatial block CV) et mêmes graines aléatoires que l'entraînement LightGBM de référence (Décisions 12 et 13).
- **Moteur d'apprentissage** : XGBoost exécuté sur CPU avec `tree_method=hist`.
- **Explicabilité SHAP** : Calcul SHAP exact (`pred_contribs`) sur exactement les mêmes lignes d'évaluation que celles utilisées pour LightGBM.
- **Grandeurs à rapporter** :
  - Ordre d'importance des 4 groupes de prédicteurs (Static, Forcing, State, Seasonality) dans chacun des 5 blocs spatiaux ;
  - Corrélation de rang de Spearman des importances de variables face à LightGBM : sur le Top 15 des variables d'une part, et sur l'ensemble des 66 variables d'autre part.
- **Critère formel de validation** : L'hypothèse H4 est déclarée **soutenue pour XGBoost** si et seulement si :
  1. L'ordre d'importance des 4 groupes est strictement identique à celui de LightGBM dans **5 blocs sur 5** ;
  2. Le coefficient de Spearman des rangs sur le Top 15 est d'au moins **0,80**.
- **Comparaison au Random Forest** : Le modèle Random Forest historique (Décision 10) est comparé uniquement sur l'ordre des 4 groupes, avec la mention explicite et obligatoire : *« historique, 20 obs/pixel, SHAP approché »*.

### 2. Variante V2 sans l'état du modèle ($V2_{\text{sansEtat}}$)
- **Formulation mathématique** :
  $$V2_{\text{sansEtat}} = \text{SMAP} - (\phi_0 + \Phi_{\text{removable}} + \Phi_{\text{doy\_sin}} + \Phi_{\text{doy\_cos}})$$
  Cette variante conserve dans le signal SMAP corrigé les contributions attribuées à l'état du modèle, à savoir l'humidité de surface de la veille et la distance au point de flétrissement (seules sont soustraites la constante $\phi_0$, les contributions des prédicteurs amovibles $\Phi_{\text{removable}}$ et l'harmonique annuelle $\Phi_{\text{doy}}$).
- **Protocole d'inférence** : Calcul direct par recomposition des valeurs SHAP issues du modèle LightGBM déjà sauvegardé, **sans aucun réentraînement**.
- **Métriques rapportées** : Mêmes métriques de diagnostic et d'évaluation que la Décision 15, évaluées sur l'année pilote 2019 et sur l'année de test 2020.
- **Mention obligatoire** : Rapportée avec la mention explicite et obligatoire : *« sensibilité post hoc ; 2020 n'est plus scellé »*.
- **Statut décisionnel** : Analyse purement descriptive de sensibilité physique post hoc, **sans critère de réussite ou d'échec**.

### Note de déviation — Échantillonnage d'évaluation SHAP XGBoost (`scripts/15_evaluate_xgboost_shap.py`)
- **Constat** : Le pré-enregistrement de l'analyse H4 sous XGBoost spécifiait un calcul SHAP exact sur « exactement les mêmes lignes d'évaluation que celles utilisées pour LightGBM ».
  - L'entraînement des 5 modèles XGBoost (`scripts/14_train_phase2c_xgboost_fold.py`, lignes 91–100) reproduit à l'identique le tirage stratifié par tri aléatoire (`rand_sort`, graine 42) et le mélange final de LightGBM (`scripts/10_train_phase2c_lightgbm.py`, lignes 154–162).
  - En revanche, le script d'évaluation SHAP (`scripts/15_evaluate_xgboost_shap.py`, lignes 99–110) reconstruit la table par `groupby('pixel_id')` + `group.sample(n=100, random_state=42)` sans mélange global préalable. Le tirage ultérieur des 25 000 observations par pli (`seed = 42 + fold`, lignes 179–182) porte donc sur un échantillon indépendant de même taille (25 000 lignes par pli) issu de la même population 2016–2018 et des mêmes 5 blocs spatiaux, mais non identique ligne à ligne à celui de LightGBM.
  - À titre complémentaire d'alignement des hyperparamètres : `subsample=0.8` est actif à chaque itération dans XGBoost (`scripts/14_train_phase2c_xgboost_fold.py`, l. 140), alors que `subsample_freq` n'étant pas défini dans LightGBM (`scripts/10_train_phase2c_lightgbm.py`, l. 226 et 397, valeur par défaut `0`), le sous-échantillonnage de lignes n'était pas activé dans `LGBMRegressor`.
- **Statut** : Déviation documentée sans relance ; les résultats rapportés dans `reports/phase2c_xgboost_h4_evaluation.csv` et `reports/phase2c_xgboost_h4_report.md` (commit `d911128`) restent inchangés.

---

## Décision 16 — eau réellement appliquée (diagnostic post hoc, non décisionnel)
- **Objet** : Estimer l'eau effectivement appliquée aux états de Noah-MP par l'assimilation EnKF (après passage dans `noahmp401_setsoilm.F90`) par fermeture du bilan d'eau pronostique en prenant `ENS_OL_2019` comme référence sans assimilation, sur l'année 2019.
- **Formule de bilan (moyenne sur le domaine terre `LANDMASK == 1`, en mm)** :
  $$W_{\text{app}}(\text{DA}) = R_{\text{DA}} - R_{\text{ENS\_OL}}, \qquad R = \Delta S + \text{ET} + Q - P$$
  où, pour chaque mois (2019-01 à 2019-12) et en cumul annuel 2019 :
  - $\Delta S = S(t_{\text{fin}}) - S(t_{\text{début}})$ est calculé mois par mois à partir des fichiers restarts instantanés de début et fin de mois (`LIS_RST_NOAHMP401_YYYYMM010000.d01.nc`), par moyenne des 20 membres d'ensemble de :
    $$S = \sum_{l=1}^{4} \text{SMC}_l \cdot \Delta z_l \cdot 1000 + \text{CANWAT} + \text{SNEQV} + \text{WA} + \text{WSLAKE}, \qquad \Delta z = [0{,}1;\, 0{,}3;\, 0{,}6;\, 1{,}0]\,\text{m}$$
  - $\text{ET} = 86\,400 \sum_{d} \text{Evap\_tavg}(d)$ ;
  - $Q = 86\,400 \sum_{d} \big(\text{Qs\_tavg}(d) + \text{Qsb\_tavg}(d)\big)$ ;
  - $P = 86\,400 \sum_{d} \big(\text{Rainf\_tavg}(d) + \text{Snowf\_tavg}(d)\big)$.
- **Contrôle préalable des précipitations** : vérification sous SLURM de l'écart maximal absolu journalier pixel par pixel de `TotalPrecip_tavg` et de `Rainf_tavg + Snowf_tavg` entre chaque run DA et `ENS_OL_2019`, ainsi que de $\Delta P$ annuel en moyenne sur le domaine terre.
- **Grandeurs rapportées (par mois et pour l'année 2019 complète)** :
  1. $R(\text{ENS\_OL})$, qui mesure la fermeture du bilan d'eau sans assimilation ;
  2. $W_{\text{app}}$ pour chaque run DA (`DA-NoCDF`, `DA-CDF-train`, `DA-V2`) ;
  3. Les incréments proposés issus des fichiers `anlys_incr`, en version nette ($W_{\text{prop}}$), positive ($W_+$), négative ($W_-$) et absolue ($W_{\text{abs}}$) ;
  4. L'écart proposé − appliqué ($W_{\text{prop}} - W_{\text{app}}$) pour chaque run DA.
- **Hypothèse pré-enregistrée** : $W_{\text{app}} > 0$ pour les trois runs DA, et l'écart proposé − appliqué est le plus grand pour `DA-NoCDF`.
- **Constat factuel (`reports/phase4_applied_water_2019.csv`, job SLURM `8473088`)** : $W_{\text{app}} > 0$ pour `DA-CDF-train` (`+32.707 mm/an`) et `DA-V2` (`+35.846 mm/an`), $W_{\text{app}} < 0$ pour `DA-NoCDF` (`-65.177 mm/an`), et l'écart proposé − appliqué est maximal en valeur absolue pour `DA-CDF-train` (`-37.336 mm/an`, contre `-26.629 mm/an` pour `DA-V2` et `-10.980 mm/an` pour `DA-NoCDF`) ; $R(\text{ENS\_OL}) = +69.466\text{ mm/an}$.
- **Portée et statut** : Diagnostic post hoc non décisionnel de compréhension physique. **Le verdict de la Décision 16 ne change pas** (le verdict C3 non validé et le rejet de l'extension 2016–2020 restent définitifs).

---

## Analyses complémentaires Phase 5 (pré-enregistrées — post hoc, non décisionnelles)

Les analyses diagnostiques et de robustesse ci-dessous sont pré-enregistrées avant toute exécution de calcul. Elles sont **strictement post hoc et non décisionnelles** : les verdicts des Décisions 15 et 16 restent définitivement inchangés, et pour toute évaluation incluant l'année 2020 il est rappelé que **2020 n'est plus scellé**.

### Bloc 1b & 1c — Bilan d'eau par bassin du Bouregreg et décomposition des termes (post hoc, non décisionnel)
- **But** : Décliner le bilan d'eau de l'eau réellement appliquée (E2a) aux 3 sous-bassins amont du Bouregreg (`b_l_chafia`, `b_s_jabeur`, `b_a_loudah`) et décomposer les termes du bilan sur le domaine terre et chaque bassin.
- **Règle de passage HyMAP (120×180) ↔ LIS (121×181)** : adjoint exact du stencil bilinéaire à 4 coins ($X_{\text{HyMAP}}[r,c] = \frac{1}{4}\sum_{\text{4 coins}} X_{\text{LIS}}$) pondéré par `HYMAP_grid_area` (`weight_lis_grarea_{station}` dans `data/interim/bouregreg_upstream_masks.nc`, issu de `get_catchment_cells` dans P1 `diagnostic_lalla_chafia_flux.py`).
- **Formules** : $R = \Delta S + \text{ET} + Q - P$, $W_{\text{app}}(\text{DA}) = R_{\text{DA}} - R_{\text{ENS\_OL}}$ (même définition qu'E2a).
- **Grandeurs rapportées** : par mois (2019-01 à 2019-12) et annuel 2019 pour chaque bassin (`reports/phase4_applied_water_bouregreg_2019.csv`) : $R(\text{ENS\_OL})$, $W_{\text{app}}$ des 3 DA, $W_{\text{prop}}$ (net, $W_+$, $W_-$, $W_{\text{abs}}$) et $\text{Prop} - \text{App}$ ; décomposition sur domaine et chaque bassin pour OL P1, `ENS_OL_2019` et les 3 DA (`reports/phase4_budget_components_2019.csv`) : $Q_s$, $Q_{sb}$, $\text{ET}$, $\Delta S$ par couche (1 à 4) et $\Delta S_{\text{WA}}$ (aquifère).

### Bloc 2b & 2c — Origine du résidu d'ensemble `ENS_OL` et fermeture de l'OL P1 (post hoc, non décisionnel)
- **But** : Isoler la contribution des perturbations d'état d'humidité du sol au résidu annuel de $+69{,}466\text{ mm/an}$ ($+4{,}209\text{ mm}$ en janvier 2019) observé dans `ENS_OL_2019`, et mesurer la fermeture exacte de l'OL déterministe P1 (`OPL_noirr_2016_2020`) sur 2019.
- **Expérience 2b** : `ENS_OL_nostpert_201901` (répertoire isolé `experiments/da_v2/ENS_OL_nostpert_201901`), identique à `ENS_OL_2019` pour janvier 2019 (même restart `ENS_OL_2018Q4`, mêmes forçages et perturbations de forçage GMAO), avec `State perturbation algorithm: "none"`.
- **Formule** : $R = \Delta S + \text{ET} + Q - P$ (méthode du script 20, restarts instantanés `LIS_RST_NOAHMP401_201901010000` et `201902010000` pour 2b ; `201901010000` et `202001010000` pour OL P1 en 2c).
- **Grandeurs rapportées** : $R(\text{ENS\_OL\_nostpert\_201901})$ vs $R(\text{ENS\_OL\_2019})$ en janvier 2019, $R(\text{OL\_p1})$ sur 2019 (mensuel et annuel), et diff de config (`reports/phase4_closure_diagnostics_2019.csv`, rapport `.md`).

### Bloc 3a & 3b — Diagnostics indépendants ASCAT (jours appariés) et GLEAM (grille native) (post hoc, non décisionnel)
- **But** : Fournir des diagnostics satellites complémentaires corrigeant les deux artefacts identifiés dans le script 12 (moments non appariés sur ASCAT ; interpolation fine de GLEAM vers 0,05°). Ne remplacent pas les diagnostics committés de la Décision 16.
- **Formules** :
  - **3a (ASCAT SWI T=20)** : corrélation de Pearson temporelle par maille (`LANDMASK == 1 & irrigfrac_gmia == 0`) calculée strictement sur les jours où ASCAT est fini (`m_mod` et `m_obs` centrés et réduits sur les mêmes jours valides), pour OL P1, `ENS_OL_2019` et les 3 DA, par saison (`DJF`, `MAM`, `JJA`, `SON`) et `Annuel_2019`.
  - **3b (GLEAM)** : agrégation de `Evap_tavg` Noah-MP vers la grille native du fichier GLEAM par moyenne pondérée par l'aire sphérique des mailles, appariement explicite par date, calcul de la corrélation $r$, corrélation d'anomalies $r_{\text{anom}}$ (moyenne mensuelle soustraite ou saisonnière), biais et RMSE pour OL P1, `ENS_OL_2019` et les 3 DA, par saison et en annuel.
- **Grandeurs rapportées** : médiane spatiale des métriques, nombre de pixels utilisés, médiane du nombre de jours valides par pixel, et audit des flags/valeurs des fichiers bruts ASCAT (`reports/phase4_ascat_paired_2019.csv`, `reports/phase4_gleam_native_2019.csv`).

### Bloc 4 — Évaluation hors assimilation : benchmark `ML-Full`, populations et bootstrap (post hoc, non décisionnel ; 2020 n'est plus scellé)
- **But** : Quantifier la performance prédictive de LightGBM sur $d$, ajouter le benchmark `ML-Full` sans réentraînement, comparer les 9 méthodes (`B0`, `B1`, `B2`, `B2-train`, `V1`, `V2`, `V3`, `ML-Full`, `V2_sansEtat`) sur 4 populations emboîtées, et calculer des intervalles de confiance à 95 % par bootstrap spatial.
- **Formules** :
  - `ML-Full` : $\text{SMAP}^*_{\text{ML-Full}} = \text{SMAP} - \left(\phi_0 + \sum_{j=1}^{66} \phi_j\right)$ à partir de `data/interim/lgb_contrib_2019.npy` et `lgb_contrib_2020.npy` ;
  - 4 populations : (i) avant contrôle de flétrissement (QC non-wilt) ; (ii) échantillon assimilable propre à chaque méthode ; (iii) intersection des 7 méthodes d'origine (Décision 15) ; (iv) intersection `V2 ∩ B2-train` ;
  - Bootstrap par blocs spatiaux de 1° ($B = 1000$, graine 42) sur les écarts `V2 − B2-train` de $|\text{biais}|$, $\text{RMSE}$ et $r_{\text{anom}}$ sur (iii) et (iv) en 2019 et 2020.
- **Grandeurs rapportées** : RMSE, $r$, biais de $\hat{d}$ vs $d$ (2019 et 2020, par saison) ; biais, RMSE, ubRMSE, $r_{\text{SMAP}^*\text{ vs OL}}$, $r_{\text{anom}}$ et part assimilable sur les 4 populations ; IC 95 % bootstrap (`reports/phase5_offline_populations.csv`, `reports/phase5_bootstrap.csv`, `reports/phase5_lgb_pred_d_metrics.csv`).

### Bloc 5 — Variante `ML_noState` : réentraînement sans variables d'état et de flux Noah-MP (post hoc, non décisionnel ; 2020 n'est plus scellé)
- **But** : Tester l'effet du retrait complet des variables d'état et de flux de Noah-MP dès l'entraînement du modèle LightGBM.
- **Protocole** : mêmes hyperparamètres LightGBM, mêmes données 2016–2018, même tirage stratifié (`rand_sort`, 100 obs/pixel, graine 42) et mêmes 5 blocs spatiaux que le script 10, en retirant `ssm_lag1`, `ssm_rel_wilt_ref_lag1` et les 8 variables de `context_process` (56 prédicteurs conservés : 47 `removable`, 7 `retained`, 2 saisonniers `doy_sin`, `doy_cos`).
- **Formule** : $\text{SMAP}^*_{\text{V2\_MLnoState}} = \text{SMAP} - (\phi_0 + \Phi_{\text{removable}} + \Phi_{\text{doy\_sin}} + \Phi_{\text{doy\_cos}})$ via TreeSHAP exact (`pred_contrib=True`).
- **Grandeurs rapportées** : performance de prédiction de $d$ en CV spatiale 5 blocs (RMSE, $r$, biais), ordre des groupes restants par bloc, et évaluation 2019 et 2020 sur les 4 populations du bloc 4 (`reports/phase5_ml_nostate_*.csv`, rapport `.md`).

### Bloc 6 — Importances SHAP par groupe : comparaison $I_1$ vs $I_2$ (post hoc, non décisionnel)
- **But** : Vérifier la sensibilité de l'ordre des 4 groupes de prédicteurs à la définition de l'importance de groupe (avec ou sans compensation de signes intra-groupe).
- **Formules** : pour chaque groupe $G$, $I_1(G) = \sum_{j \in G} \mathbb{E}[|\phi_j|]$ et $I_2(G) = \mathbb{E}\big[\big|\sum_{j \in G} \phi_j\big|\big]$.
- **Grandeurs rapportées** : $I_1$, $I_2$ et rang de chacun des 4 groupes pour les 5 blocs de validation croisée (modèles LightGBM de pli, 25 000 obs/pli) et pour le modèle complet sur 2019 et 2020 (sur les mêmes populations que le bloc 4) (`reports/phase5_shap_group_definitions.csv`).

### ET de GLEAM et bilan observé sur les bassins du Bouregreg (post hoc, non décisionnel)
- **Date de pré-enregistrement** : 2026-12-02 (avant tout calcul).
- **Statut** : Diagnostic post hoc, strictement non décisionnel. Les verdicts des Décisions 15 et 16 restent définitivement inchangés.
- **But** : Savoir si l'évapotranspiration (ET) simulée sur les 3 bassins amont du Bouregreg (`b_l_chafia`, `b_s_jabeur`, `b_a_loudah`) en 2019 est réaliste, en la comparant à GLEAM v4.3a sur sa grille native 0,1° et au bilan observé $P - Q_{\text{obs}}$.
- **Méthode et formules** :
  1. **ET de GLEAM v4.3a (grille native 0,1°)** : même fichier (`et_reference` vérifié bit-à-bit contre `E_2019_GLEAM_v4.3a.nc`) et même méthode d'intersection d'aires sphériques que `scripts/25b_phase4_gleam_native_2019.py`. Pour chaque bassin $b \in \{\text{b\_l\_chafia}, \text{b\_s\_jabeur}, \text{b\_a\_loudah}\}$, chaque maille GLEAM $(i,j)$ (0,10° × 0,10°) est pondérée par son aire sphérique d'intersection $a_{ij}^{(b)} = f_{ij}^{(b)} \, A_{\text{GLEAM}}(i,j)$ avec le masque HyMAP `mask_hymap_{b}` issu de `data/interim/bouregreg_upstream_masks.nc` (cumuls mensuels 2019-01 à 2019-12 et annuel 2019 en mm). La couverture en surface du bassin par les mailles GLEAM valides est rapportée : $C_{\text{GLEAM}}^{(b)} = \sum_{(i,j)\text{ valides}} a_{ij}^{(b)} / A_{\text{bassin,sph}}$.
  2. **ET des 5 runs LIS (`OL_p1`, `ENS_OL_2019`, `DA_nocdf`, `DA_cdftrain`, `DA_v2`)** : calculée mensuellement et annuellement sur les mêmes bassins via les poids `weight_lis_grarea_{b}` de `data/interim/bouregreg_upstream_masks.nc`, avec assertion obligatoire à `1e-6` contre `reports/phase4_budget_components_2019.csv` (et contre `reports/phase4_applied_water_bouregreg_2019.csv` pour les valeurs mensuelles d'`ENS_OL_2019` et des 3 DA).
  3. **Bilan observé** : débit observé journalier `q_m3s` issu de `NoahMP_Morocco/data/streamflow_clean/obs_daily.csv` (même fichier que le script 12) converti en lame d'eau mensuelle et annuelle (mm) sur la surface `area_hymap_grarea_km2` (`A_grarea` de `reports/phase4_bouregreg_masks_summary.csv`) : $Q_{\text{obs}}(\text{mm}) = \frac{0{,}0864}{A_{\text{grarea}}(\text{km}^2)} \sum_{t} q_{\text{obs}}(t)$. Calcul de $P - Q_{\text{obs}}$ à partir de la pluie de forçage $P$ (`P_OL_p1` et `P_ENS_OL`) et comparaison à `ET_GLEAM` et à l'ET de chaque run.
- **Grandeurs rapportées** : tableau mensuel et annuel 2019 par bassin dans `reports/phase4_bouregreg_et_check_2019.csv` et rapport factuel sans phrase interprétative dans `reports/phase4_bouregreg_et_check_2019_report.md`.

### Bloc C — Diagnostics hydrologiques complémentaires (post hoc, non décisionnel)
- **Date de pré-enregistrement** : 2026-12-02 (avant tout calcul).
- **Statut** : Diagnostic post hoc, strictement non décisionnel. **Le verdict de C3 (Décision 16) et le rejet de l'extension 2016–2020 restent définitivement inchangés.**
- **Données d'entrée (lecture seule)** : sorties HyMAP-2 existantes de `OL_p1` (`NoahMP_Morocco/experiments/NorthMor/routing/output/OPL_2016_2020_corrigee/t7_sim_daily_12stations_corrigee.csv`), `ENS_OL_2019`, `DA_nocdf_2019`, `DA_cdftrain_2019`, `DA_v2_2019` (`NoahMP_Morocco/experiments/NorthMor/routing/output/P3_2019/*/ROUTING`), observations journalières ABH (`NoahMP_Morocco/data/streamflow_clean/obs_daily.csv`), précipitations journalières bassin `OL_p1` (`NoahMP_Morocco/experiments/NorthMor/matrix_2016_2020/OPL_noirr_2016_2020/SURFACEMODEL`, agrégées via `weight_lis_grarea_{sid}` de `data/interim/bouregreg_upstream_masks.nc`), surfaces de bassins `area_hymap_grarea_km2` (`reports/phase4_bouregreg_masks_summary.csv`), aux 3 stations du Bouregreg (`b_l_chafia`, `b_s_jabeur`, `b_a_loudah`) sur l'année 2019.
- **Analyses et définitions pré-enregistrées** :
  1. **Métriques par régime (définitions validées et figées de P1)** : application verbatim du protocole révisé H7/H8.1 de `NoahMP_Morocco` (`experiments/NorthMor/h4_h7_evaluation/revision/scripts/rev_h6_h7.py` et `experiments/NorthMor/h8_1_floodplain/scripts/h8_1_analysis.py`, seul protocole P1 couvrant conjointement les 4 familles) :
     - *Hauts débits* (`rev_h6_h7.py:349-359,407-415` ; `h8_1_analysis.py:658-670,715-730`) : saison humide `Wet_ONDJFMAM` (mois 10–12, 1–5) et quantiles observés `P75`, `P90`, `P95` (`obs > np.nanpercentile(obs, q)`) — `N`, `KGE`, `r`, `alpha`, `beta`, `PBIAS`, `Vobs_Mm3`, `Vsim_Mm3`. Limitation documentée : les 5 fenêtres événementielles de `rev_h6_h7.py:332-338` sont spécifiques à 2018 et ne sont pas réinventées pour 2019 ; le pic annuel (`peak_obs`, `peak_sim`, `peak_bias`, `peak_timing_days`) est rapporté selon `paper1/scripts/c1_evaluate_streamflow.py:278-291`.
     - *Bas débits / Étiages* (`rev_h6_h7.py:453-497` ; `h8_1_analysis.py:785-823`) : périodes `Annual`, `JJAS` (mois 6–9) et `JJA` (mois 6–8) — `Qobs_mean`, `Qsim_mean`, `Qobs_med`, `Qsim_med`, `MAE_m3s`, `Vobs_Mm3`, `Vsim_Mm3`, `VBIAS_Mm3`, `VBIAS_mm` (sur `area_hymap_grarea_km2`), `PBIAS_pct`, `Q95exc_annual`, `Q95exc_period` (5e centile), et seuils d'assec strictement symétriques obs/sim (`==0.0`, `<=0.01`, `<=0.10`, `<=0.50`, `<=1.00 m³/s` + durées maximales consécutives pour `==0.0` et `<=0.01`).
     - *Volumes* (`rev_h6_h7.py:116-119,466-480`) : $V_{\text{obs}}$, $V_{\text{sim}}$ (Mm³), $\text{VBIAS}$ (Mm³ et mm), $\text{PBIAS}$ (%) sur `Annual`, `Wet_ONDJFMAM`, `P75`, `P90`, `P95`, `JJAS`, `JJA`.
     - *Récessions* (`rev_h6_h7.py:539-680` ; `h8_1_analysis.py:194-203,854-950`) : détection des segments observés (`Qobs[i] > 0.1`, `Qobs[i+1] < Qobs[i]`, décroissance `Qobs[j+1] <= Qobs[j]` avec `Qobs[j+1] > 0.1` et `P_day[j+1] < 1.0 mm/j`, durée `>= 5 j`, `R2_obs >= 0.80`, `alpha_obs > 1e-4`), ajustement exponentiel strictement apparié segment par segment sur chaque run sans exclusion silencieuse (5 statuts : `valid_good_fit`, `valid_very_long_tau_gt_200d`, `poor_fit_R2_lt_0.70`, `non_receding_or_rising`, `zero_or_invalid_sim`) et pente Brutsaert-Nieber `bn_slope` (`dq > 1e-4`, `qbar > 0.1`, `P_day < 1.0`, `n >= 15`).
  2. **Sensibilité sans Ain Loudah** : KGE moyen sur `b_l_chafia` et `b_s_jabeur` uniquement, évaluation de la règle C3 (`KGE_moy(DA_v2) >= KGE_moy(DA_cdftrain) - 0.05`) à titre purement diagnostique, accompagnée de `r`, `alpha`, `beta` et `PBIAS` par station et par run (5 runs).
  3. **Année entière (janv.–déc. 2019) vs février–décembre 2019** : `KGE`, `r`, `alpha`, `beta`, `PBIAS` et `N_jours` par station et par run (5 runs) sur `2019-01-01..2019-12-31` vs `2019-02-01..2019-12-31` (en utilisant `calc_metrics_p1` importé de `scripts/12_evaluate_decision16.py`).
  4. **Contrôles des figures** : dates communes aux 5 runs et aux observations, vérification des jours manquants (`reports/phase4_missing_streamflow_days_2019.csv` + `ENS_OL_2019` + `obs_daily.csv`), nombre de jours à débit observé nul (`Q_obs == 0`) et quasi nul par station, et audit exact du traitement de ces zéros par la figure `F19` (`scripts/28_phase5_publication_figures.py:544-572`, `reports/phase5_fig_9c_hydrographs_2019.csv`).
  5. **Assertion de reproduction obligatoire** : les métriques annuelles recalculées (`KGE`, `r`, `alpha`, `beta`, `PBIAS`) doivent reproduire `reports/phase4_decision16_streamflow_kge.csv` et `reports/phase4_ens_ol_2019_streamflow.csv` avec un écart absolu maximal strictement inférieur à `1e-9` (arrêt immédiat en cas d'échec).
- **Sorties prévues (nouveaux fichiers uniquement)** :
  - `reports/phase5_blocC_reproduction_check.csv`
  - `reports/phase5_blocC_sensitivity_no_ain_loudah.csv`
  - `reports/phase5_blocC_annual_vs_feb_dec_2019.csv`
  - `reports/phase5_blocC_regime_highflow_2019.csv`
  - `reports/phase5_blocC_regime_lowflow_2019.csv`
  - `reports/phase5_blocC_regime_recession_summary_2019.csv`
  - `reports/phase5_blocC_regime_recession_segments_2019.csv`
  - `reports/phase5_blocC_figure_controls_2019.csv`
  - `reports/phase5_blocC_report.md` (rapport factuel sans chiffre en dur ni phrase interprétative).

---

## Phase 6 — diagnostics de clôture (post hoc, non décisionnels)

- **Date de pré-enregistrement** : 2026-12-03 (committé et poussé avant tout calcul de Phase 6).
- **Statut et portée** : Ensemble de diagnostics de clôture pré-soumission P3, strictement **post hoc, complémentaires et non décisionnels**. Aucune nouvelle simulation LIS ou HyMAP-2, aucun réentraînement ML, aucune modification des paramètres EnKF, aucune modification dans `NoahMP_Morocco/` et aucun écrasement de fichier historique. **Les verdicts des Décisions 15 et 16 restent définitivement inchangés**, et tout résultat portant sur 2020 est étiqueté `post_hoc` (2020 n'est plus scellé).
- **Configuration centralisée** : `configs/phase6_closure.yaml` (seuils, tolérances, dates, bornes et chemins lus depuis les fichiers de configuration et CSV existants ; aucun chiffre en dur dans les scripts ; exécution de tous les calculs sous SLURM sur compte `empowermed-ahl6xm8o7mg-DEFAULT-CPU`, partition `compute`).
- **Règle d'assertion générale** : chaque bloc reproduit explicitement au moins une grandeur déjà committée avant tout résultat nouveau (seuil `1e-6`, et `1e-9` pour le Bloc C). En cas d'échec, le bloc s'arrête et la cause est documentée dans le rapport final `docs/phase6_closure_report.md`.

### Bloc D2 — Fait manquant sur le tag `decision15-pre2020` (lecture seule)
- **Données** : historique Git du dépôt (`git show --stat decision15-pre2020`, `git cat-file -p decision15-pre2020`, `git merge-base --is-ancestor decision15-pre2020 HEAD`, `git diff decision15-pre2020 c5c2318`).
- **Définitions** : hash cible, horodatage auteur/committer, parent commun, statut d'ancêtre vis-à-vis de `HEAD`, et diff exhaustif du contenu entre `decision15-pre2020` et `c5c2318`.
- **Sorties attendues** : ajout factuel dans `docs/manuscript_facts_v2.md`, section 8 (sans modification des faits existants).
- **Assertion** : vérification directe par sortie Git de la correspondance entre le hash `c5c2318` cité dans `docs/manuscript_facts_v2.md:201` et le tag `decision15-pre2020`.

### Bloc C — Hydrologie complémentaire (2019, Bouregreg)
- **Données** : sorties HyMAP-2 existantes de `OL_p1` (`NoahMP_Morocco/experiments/NorthMor/routing/output/OPL_2016_2020_corrigee/t7_sim_daily_12stations_corrigee.csv`), `ENS_OL_2019`, `DA_nocdf`, `DA_cdftrain`, `DA_v2` (`NoahMP_Morocco/experiments/NorthMor/routing/output/P3_2019/*/ROUTING`), observations ABH (`NoahMP_Morocco/data/streamflow_clean/obs_daily.csv`), précipitations bassin `OL_p1` agrégées par `weight_lis_grarea_{sid}` (`data/interim/bouregreg_upstream_masks.nc`), surfaces `area_hymap_grarea_km2` (`reports/phase4_bouregreg_masks_summary.csv`), fichier `reports/phase4_missing_streamflow_days_2019.csv`, données et script de la figure F19 (`reports/phase5_fig_9c_hydrographs_2019.csv`, `scripts/28_phase5_publication_figures.py:544-572`).
- **Populations et stations** : les 3 stations du Bouregreg (`b_l_chafia`, `b_s_jabeur`, `b_a_loudah`), et sous-ensemble sans Ain Loudah (`b_l_chafia`, `b_s_jabeur`) ; périodes `2019-01-01..2019-12-31` et `2019-02-01..2019-12-31`.
- **Définitions exactes** :
  1. *Métriques par régime* : définitions validées de `NoahMP_Morocco` appliquées verbatim sans en inventer de nouvelles — protocole H7/H8.1 (`experiments/NorthMor/h4_h7_evaluation/revision/scripts/rev_h6_h7.py` et `experiments/NorthMor/h8_1_floodplain/scripts/h8_1_analysis.py`) pour hauts débits (`Wet_ONDJFMAM`, quantiles `P75`/`P90`/`P95`), bas débits (`Annual`, `JJAS`, `JJA`, `Q95exc`, seuils d'assec `==0`, `<=0.01`, `<=0.10`, `<=0.50`, `<=1.00 m³/s` et durées consécutives), volumes ($V_{\text{obs}}$, $V_{\text{sim}}$, $\text{VBIAS}$ en Mm³ et mm, $\text{PBIAS}$) et récessions (segments observés décroissants sous $P < 1\text{ mm/j}$, durée $\ge 5\text{ j}$, $R^2_{\text{obs}} \ge 0.80$, $\alpha_{\text{obs}} > 10^{-4}$, ajustement apparié sur les 5 runs en 5 statuts et pente Brutsaert-Nieber), plus pic annuel selon `paper1/scripts/c1_evaluate_streamflow.py:278-291`. Les fenêtres événementielles 2018 de `rev_h6_h7.py:332-338` ne sont pas réinventées pour 2019 (limitation documentée).
  2. *Sensibilité sans Ain Loudah* : KGE moyen sur `b_l_chafia` et `b_s_jabeur`, évaluation diagnostique de la règle C3 ($\overline{\text{KGE}}(\text{DA\_v2}) \ge \overline{\text{KGE}}(\text{DA\_cdftrain}) - 0.05$, marge lue depuis `configs/phase6_closure.yaml`), plus $r$, $\alpha$, $\beta$, $\text{PBIAS}$ par station.
  3. *Année entière vs février–décembre 2019* : `KGE`, `r`, `alpha`, `beta`, `PBIAS`, `N_days` par station et par run.
  4. *Contrôles* : dates communes aux 5 runs et observations, jours manquants (`reports/phase4_missing_streamflow_days_2019.csv`), décompte exact des jours à $Q_{\text{obs}} = 0$ par station, et traitement exact de ces zéros en échelle logarithmique dans F19.
- **Assertion de reproduction** : écart absolu maximal `< 1e-9` sur les métriques annuelles (`KGE`, `r`, `alpha`, `beta`, `PBIAS`) face à `reports/phase4_decision16_streamflow_kge.csv` et `reports/phase4_ens_ol_2019_streamflow.csv`.
- **Sorties attendues** : `reports/phase6/blocC_reproduction_check.csv`, `blocC_sensitivity_no_ain_loudah.csv`, `blocC_annual_vs_feb_dec_2019.csv`, `blocC_regime_highflow_2019.csv`, `blocC_regime_lowflow_2019.csv`, `blocC_regime_recession_summary_2019.csv`, `blocC_regime_recession_segments_2019.csv`, `blocC_figure_controls_2019.csv`.

### Bloc B — Origine des incréments positifs sur le Bouregreg (2019)
- **Formulation prudente obligatoire** : un incrément positif ne prouve pas une erreur humide de SMAP ; $W_{\text{app}} = R_{\text{DA}} - R_{\text{ENS\_OL}}$ est une estimation indirecte qui suppose une non-fermeture identique entre les runs ; MSWEP n'est pas une vérité indépendante.
- **Données** : masques `data/interim/bouregreg_upstream_masks.nc` (`weight_lis_grarea_{sid}`), table `data/processed/modeling_table/sar_modeling_table_2019.parquet`, contributions SHAP `data/interim/lgb_contrib_2019.npy`, LUT `data/interim/lut_cdf_b2_train.npy` et `experiments/ldt_b2_train/OUTPUT_obs/smap_obs_cdf_NorthMor.nc`, sorties journalières `LIS_HIST` de `OL_p1` et `ENS_OL_2019`, fichiers EnKF (`*_innov*.nc`, `*_incr*.nc`) des 3 runs DA (`DA_nocdf`, `DA_cdftrain`, `DA_v2`), pluie MSWEP (`data/interim/mswep/mswep_northmor_2019.nc`), prédicteurs statiques (`data/interim/static/static_predictors.nc`), `reports/phase4_applied_water_bouregreg_2019.csv` et `reports/phase4_budget_components_2019.csv`.
- **Populations et supports** : 3 bassins du Bouregreg (`b_l_chafia`, `b_s_jabeur`, `b_a_loudah`), moyennes pondérées par `weight_lis_grarea_{sid}` ; séries d'humidité de surface évaluées (i) sur support strictement apparié pixel-jour-passage (`Pop1_PreWilting_QC` avec SMAP brut, SMAP-CDF-train, SMAP-V2, `OL_p1` et `ENS_OL_2019` tous finis, et `Pop4_Common2_V2_B2train`), ainsi que (ii) sur tous les jours calendaires pour `OL_p1` et `ENS_OL_2019`.
- **Définitions exactes** :
  1. Séries mensuelles et saisonnières par bassin : SMAP brut, SMAP-CDF-train, SMAP-V2, `OL_p1`, `ENS_OL_2019` (moyenne d'ensemble couche 1), et écarts $d = \text{SMAP} - \text{OL}$ (et $d_{\text{V2}}$, $d_{\text{CDF-train}}$).
  2. Innovations (`innov_01`, `ninnov_01`) et incréments proposés (`anlys_incr` L1–L4, $W_{\text{prop,net}}$, $W_+$, $W_-$, $W_{\text{abs}}$) par bassin et par mois pour les 3 runs DA.
  3. Pluie mensuelle et saisonnière par bassin : IMERG (forçage LIS `OL_p1` / `ENS_OL_2019`) et MSWEP (rappel : non indépendant).
  4. Facteurs descriptifs sur les mailles des bassins : fraction d'eau libre (`static_water_body_fraction`, `landcover_frac_17`), décomposition de `surface_flag` SMAP, texture du sol (`texture_frac_1..16`, `soil_wlt`, `soil_sat`), contributions SHAP du groupe `context_representation` (`ssm_lag1`, `ssm_rel_wilt_ref_lag1`, `doy_sin`, `doy_cos`) et des autres groupes par mois/saison ; absence de coordonnées géographiques de la retenue SMBA dans ce dépôt et dans `NoahMP_Morocco` documentée comme limitation (distance aux coordonnées des exutoires de `stations.csv` rapportée à titre descriptif).
  5. Classement décroissant et part cumulée des mois et des journées/événements portant les incréments positifs ($W_+$ et $W_{\text{net}}$) de `DA_v2` par bassin.
  6. Décomposition des écarts annuels à `ENS_OL_2019` ($\Delta S_{\text{L1..L4}}$, $\Delta S_{\text{WA}}$, $\text{ET}$, $Q_s$, $Q_{sb}$) extraite de `reports/phase4_budget_components_2019.csv`.
  7. Deux figures en anglais (`figures/phase6/en/`) : (a) bilans annuels empilés par composante par bassin et par run (`F_phase6_B1_bouregreg_annual_budget_stacked_en.png`) ; (b) série temporelle diagnostique mensuelle par bassin (`F_phase6_B2_bouregreg_diagnostic_timeseries_en.png`).
- **Assertion de reproduction** : reproduction exacte (`< 1e-6`) des valeurs annuelles (et mensuelles) de `W_app` et `W_prop` (`W_prop_net`, `W_prop_pos`, `W_prop_neg`, `W_prop_abs`) de `reports/phase4_applied_water_bouregreg_2019.csv`.
- **Sorties attendues** : `reports/phase6/blocB_reproduction_check.csv`, `blocB_sm_series_monthly_seasonal.csv`, `blocB_enkf_innov_incr_monthly.csv`, `blocB_precip_imerg_mswep_monthly.csv`, `blocB_basin_factors_static_flags.csv`, `blocB_basin_shap_context_rep.csv`, `blocB_dav2_pos_incr_ranking_monthly.csv`, `blocB_dav2_pos_incr_ranking_events.csv`, `blocB_budget_delta_vs_ensol.csv`, et les deux figures dans `figures/phase6/en/`.

### Bloc E — Calibrage du filtre EnKF (2019)
- **Données** : fichiers `*_innov*.nc` existants des 3 runs DA (`DA_nocdf`, `DA_cdftrain`, `DA_v2`) pour 2019 ; masque domaine `LANDMASK == 1` (`lis_input_NorthMor_5km.nc`) et masques Bouregreg (`data/interim/bouregreg_upstream_masks.nc`) ; paramètre $\sigma_{\text{obs}}$ lu dans `NoahMP_Morocco/data/pert_package/smap_pertattribs.txt` (`0.04`).
- **Populations** : observations assimilées (`innov_01 > -9000` et `ninnov_01 > -9000` et `forecast_sigma_01 > -9000`) sur le domaine terre complet et sur chacun des 3 bassins du Bouregreg, par saison (`DJF`, `MAM`, `JJA`, `SON`) et en annuel (`Annuel_2019`).
- **Définitions exactes** :
  - `forecast_sigma_01` contient la variance de prévision $\mathrm{Var}_{\text{ens}}(H(x^f))$ (`docs/phase5_ninnov_audit.md`).
  - Par run, zone et saison : $\overline{\text{innov}}$, $\mathrm{Var}(\text{innov})$ (estimateur non biaisé `ddof=1`), $\overline{\text{Var}_{\text{prévision}}}$, écart-type des innovations normalisées $\mathrm{std}(\text{ninnov})$ (`ddof=1`), et erreur d'observation implicite :
    $$\sigma_{\text{obs,impl}} = \sqrt{\mathrm{Var}(\text{innov}) - \overline{\text{Var}_{\text{prévision}}}}$$
    si $\mathrm{Var}(\text{innov}) \ge \overline{\text{Var}_{\text{prévision}}}$, sinon `NaN` (non défini, jamais forcé), comparé à $\sigma_{\text{obs}}$ prescrit.
  - Calcul maille par maille (`N_obs_pixel >= 2`) : décompte et proportion exacte des mailles où $\mathrm{Var}(\text{innov}) < \overline{\text{Var}_{\text{prévision}}}$ ($\sigma_{\text{obs,impl}}$ non défini), plus médiane et quartiles de $\sigma_{\text{obs,impl}}$ sur les mailles définies.
- **Assertion de reproduction** : reproduction (`< 1e-6`) de `Innov_mean` et `Innov_norm_std` par saison et en annuel des 3 runs DA face à `reports/phase4_decision16_fig_f15_innovations.csv` et `reports/phase4_decision16_innovations.csv`.
- **Sorties attendues** : `reports/phase6/blocE_reproduction_check.csv`, `blocE_filter_calibration_domain_basins.csv`, `blocE_pixel_undefined_sigma_summary.csv`.

### Bloc F — Origine de l'eau créée par l'ensemble (2019, sorties existantes uniquement)
- **Données** : sorties mensuelles `LIS_HIST` et restarts instantanés `LIS_RST_NOAHMP401_*.d01.nc` existants de `OL_p1`, `ENS_OL_2019`, `ENS_OL_2018Q4` (restart initial 2019-01-01) et `ENS_OL_nostpert_201901` (janvier 2019) ; bornes lues dans `NoahMP_Morocco/data/pert_package/noahmp_sm_attribs.txt`, `NoahMP_Morocco/data/land_params/noahmp401_parms/SOILPARM.TBL`, `lis_input_NorthMor_5km.nc` (`SOILTYPE`) et `noahmp401_setsoilm.F90` (`MIN_THRESHOLD`, marge `0.02`) ; audit Fortran de `LIS_lsmMod.F90`, `noahmp401_qcsoilm.F90`, `noahmp401_setsoilm.F90`, `LIS_readConfig.F90`.
- **Définitions exactes** :
  1. Comparaison mensuelle (2019-01 à 2019-12 et annuel) `ENS_OL_2019` vs `OL_p1` (stock $S$ et $\Delta S$ par couche `L1..L4`, `WA`, `S_total`, `ET`, `Qs`, `Qsb`, `P`, `R`, et écarts `ENS_OL - OL_p1`), ainsi que janvier 2019 `ENS_OL_2019` vs `ENS_OL_nostpert_201901`.
  2. Dans tous les restarts disponibles (`2019-01-01` à `2020-01-01`), par couche (`L1..L4`), par date de restart et par groupe de membres (tous 1–20, perturbés 1–19, non perturbé 20) : part des valeurs égales ou proches (seuils `eps_exact` et `eps_near` lus dans `configs/phase6_closure.yaml`) des bornes de perturbations d'état (`varmin`, `varmax` de `noahmp_sm_attribs.txt`) et des bornes de Noah-MP (`MIN_THRESHOLD`, `SMCMAX - 0.02`, et `SMCMAX`), plus écart moyen entre les membres 1–19 et le membre 20 non perturbé.
  3. Documentation factuelle de l'ordre réel des opérations dans le code Fortran compilé, avec mention explicite des limites d'identifiabilité à partir des seuls restarts mensuels.
- **Assertion de reproduction** : reproduction (`< 1e-6`) de `R_mm` annuel de `OL_p1` et `ENS_OL_2019` et de `R_mm` de janvier 2019 pour `ENS_OL_nostpert_201901` (et `ENS_OL_2019`) face à `reports/phase4_closure_diagnostics_2019.csv`.
- **Sorties attendues** : `reports/phase6/blocF_reproduction_check.csv`, `blocF_monthly_comparison_ensol_vs_olp1.csv`, `blocF_jan2019_ensol_vs_nostpert.csv`, `blocF_restart_bounds_hits.csv`, `blocF_fortran_operation_order.csv`.

### Bloc A — Faiblesse estivale et préservation des anomalies (2019 et 2020 post hoc, sans réentraînement)
- **Données** : tables `data/processed/modeling_table/sar_modeling_table_{2019,2020}.parquet`, contributions TreeSHAP sauvegardées `data/interim/lgb_contrib_{2019,2020}.npy` et `data/interim/lgb_contrib_ml_nostate_{2019,2020}.npy`, tables B1 (`b1_climatology_2016_2018.csv`, `b1_pixel_fallback_2016_2018.csv`), LUT CDF (`lut_cdf_rescaling.npy`, `lut_cdf_b2_train.npy`), `data/interim/static/static_predictors.nc`, `reports/phase5_offline_populations.csv` et `reports/phase5_ml_nostate_metrics.csv`.
- **Méthodes (9)** : `B0_Raw`, `B1_Climatology`, `B2_train_CDF`, `LGB_V1_Removable`, `LGB_V2_Rem_ContextRep`, `LGB_V3_Rem_AllContext`, `ML_Full`, `V2_sansEtat`, `V2_MLnoState` (plus `B2_CDF_Legacy` calculée en interne uniquement pour construire l'intersection exacte `Pop3_Common7_Dec15`).
- **Années et étiquetage** : `2019` (`validation_2019`) et `2020` (`post_hoc_unsealed_2020`), découpées en `DJF`, `MAM`, `JJA`, `SON` et `Annual`.
- **Populations (4)** : `Pop1_PreWilting_QC` (avant QC de flétrissement), `Pop2_Specific_Assimilable` (échantillon propre), `Pop3_Common7_Dec15` (commun aux 7 méthodes), `Pop4_Common2_V2_B2train` (commun `V2 ∩ B2-train`).
- **Définitions exactes** :
  - *Priorité 1* :
    1. Métriques poolées (`n_obs`, `assimilable_pct`, `wilt_rejection_pct`, `bias`, `rmse`, `ubrmse`, `r_ol`, `r_anom`, `std_anom_raw`, `std_anom_star`, `std_anom_ratio = std(anom_star) / std(anom_raw)`) pour les 9 méthodes × 4 populations × 2 années × (4 saisons + Annuel), où les anomalies sont centrées par `(pixel_id, month)` sur le sous-ensemble évalué (définition exacte de `scripts/23_phase5_offline_benchmark.py:157-161`).
    2. Effet de sélection par le QC de flétrissement en JJA : comparaison directe de `r_anom` et `std_anom_ratio` de V2 (et des autres méthodes) entre `Pop1` (avant QC) et `Pop2`/`Pop3`/`Pop4` (après QC), complétée par la décomposition JJA des observations conservées vs rejetées par le seuil de flétrissement de V2.
    3. Distribution temporelle par pixel (médiane, Q25, Q75, `n_pixels_valid` avec au moins `min_obs_pixel_corr` observations) pour `r_anom`, `std_anom_ratio`, `r_ol`, `bias`, `rmse`, `ubrmse`.
    4. Stratification séparée par passage orbital (`AM` vs `PM`).
    5. Effet de la lacune SMAP du `2019-06-20` au `2019-07-22` sur les métriques estivales (`JJA`) de 2019 : comparaison de JJA 2019 complet, JJA 2020 complet, et JJA 2020 masqué sur la même fenêtre calendaire (`06-20` au `07-22`), plus comptage des jours et observations avant/après lacune en 2019.
  - *Priorité 2* :
    7. Contributions SHAP saisonnières (`mean`, `std`, `mean_abs`, `median`, `q25`, `q75`) de `ssm_lag1`, `ssm_rel_wilt_ref_lag1`, `doy_sin`, `doy_cos` et de leur somme en 2019 et 2020 (`Pop1` et `Pop2_V2`).
    8. Stratification des métriques (`r_anom`, `std_anom_ratio`, `bias`, `rmse`, `wilt_rejection_pct`) par classes de distance au point de flétrissement (`ssm_ol_daily - soil_wlt`, classes lues dans `configs/phase6_closure.yaml`) et par classe de texture dominante STATSGO.
- **Assertion de reproduction** : reproduction (`< 1e-6`) des métriques `Pop3_Common7_Dec15` et `Pop4_Common2_V2_B2train` de 2020 de `reports/phase5_offline_populations.csv` (et de `V2_MLnoState` face à `reports/phase5_ml_nostate_metrics.csv`).
- **Sorties attendues** : `reports/phase6/blocA_reproduction_check.csv`, `blocA_seasonal_metrics_all_methods.csv`, `blocA_jja_wilting_selection_v2.csv`, `blocA_pixel_temporal_distribution.csv`, `blocA_am_pm_seasonal_metrics.csv`, `blocA_smap_gap_jja_effect.csv`, `blocA_shap_context_rep_seasonal.csv`, `blocA_stratified_wilt_distance.csv`, `blocA_stratified_texture.csv`.

### Livrables de clôture
- Script générateur `scripts/39_generate_phase6_closure_report.py` exécuté sous SLURM, produisant `docs/phase6_closure_report.md` strictement à partir des CSV committés (tableaux, chemins sources, assertions, limitations, inventaire complet des scripts/jobs/JobID/commits, sans phrase interprétative).
- Archive `reports/phase6/phase6_closure_bundle.zip` regroupant `docs/phase6_closure_report.md`, `reports/phase6/*.csv` et `figures/phase6/en/*.png`.

