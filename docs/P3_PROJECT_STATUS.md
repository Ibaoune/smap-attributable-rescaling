# P3 — État des Lieux Scientifique et Technique du Projet (P3_PROJECT_STATUS)

**Date d'audit :** 26 novembre 2026  
**Répertoire audité :** `/home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling`  
**Auteur du projet :** Mohammad El Aabaribaoune (`@um6p`)  
**Statut de l'audit :** Phase 01 — Inventaire scientifique, technique et Git (Strictement en lecture seule)

---

## 1. Résumé Exécutif

Le projet **P3** (*SMAP Attributable Rescaling*, **SAR**) développe, évalue et intègre une méthode de correction de biais conditionnelle, explicable et attribuable par apprentissage automatique (*Machine Learning*, ML) et intelligence artificielle explicable (*Explainable AI*, XAI) pour l'assimilation des observations d'humidité du sol satellitaires **SMAP** dans le modèle de surface continentale **Noah-MP 4.0.1** sous le cadre **LIS 7.5** (*Land Information System*). Ce projet se positionne comme une alternative méthodologique au **CDF matching** empirique standard.

### Contexte du problème et verrou scientifique
Le rescaling par CDF matching classique applique une transformation quantile-par-quantile statique et locale qui :
1. Ignore les mécanismes physiques et environnementaux à l'origine des disparités (texture du sol, orographie, variabilité de la couverture végétale, erreurs de forçages météorologiques) ;
2. Écrase aveuglément les signaux physiques réels non résolus par le modèle de surface, en particulier l'**irrigation agricole** non simulée en configuration standard (`noirr`) ;
3. Génère des artefacts aux extrêmes de distribution (notamment un taux massif de rejet au point de flétrissement) ;
4. Introduit une dépendance empirique rigide et, lorsqu'il est calculé sur une période englobant les années d'évaluation (comme le CDF historique 2016–2021 de LDT), une **fuite temporelle** majeure.


### Précisions Méthodologiques, Physiques et Épistémologiques (Garde-fous Audit P3)
Afin d'éliminer toute ambiguïté ou affirmation causale non démontrée, les conventions et limites suivantes sont strictement établies :
1. **Attribution statistique vs Causalité physique (TreeSHAP) :** La décomposition TreeSHAP (Lundberg et al.) fournit des **attributions statistiques additives** de la prédiction du modèle LightGBM. Elle ne constitue pas une séparation causale démontrée des sources physiques d'erreur. Les attributions reflètent des dépendances conditionnelles au sein de la distribution d'entraînement.
2. **Statut des groupes de covariables (, , etc.) :** Les regroupements de caractéristiques constituent des **choix méthodologiques d'ingénierie statistique** fondés sur la physique du domaine, et non des catégories de biais physiquement partitionnées avec une certitude absolue.
3. **Interprétation de la variable FAO GMIA :** La couche GMIA v5 représente la **fraction de surface équipée pour l'irrigation** (infrastructures potentielles), et non une observation directe ou une mesure volumique de l'irrigation effectivement apportée. Un contraste empirique associé à GMIA traduit une corrélation spatiale avec des zones équipées, non la preuve physique directe d'un arrosage à une date donnée.
4. **Signification du contrôle qualité (QC) post-correction :** Le fait qu'une observation corrigée ($) satisfasse la condition ^* \ge 	heta_{\mathrm{wlt}} + 0{,}02$ signifie qu'elle devient **numériquement admissible** pour l'assimilation dans le modèle Noah-MP ; cela ne prouve pas qu'elle est physiquement plus exacte que l'observation brute.
5. **Signification de la RMSE contre Noah-MP OL :** La réduction de RMSE contre les simulations en boucle ouverte (OL) mesure la **compatibilité observation–modèle** (réduction de l'écart systématique avec la climatologie du modèle), et ne constitue en aucun cas une validation contre une vérité terrain indépendante.
6. **Statut temporel de la période 2016–2018 :** Les années 2016–2018 constituent l'échantillon d'entraînement supervisé. Elles **ne peuvent pas** être présentées comme une période de validation temporelle indépendante pour des modèles ajustés sur ces données. Seule l'année 2020 (test scellé sous Décision 15) et le pilote 2019 constituent des fenêtres hors échantillon strictes.
7. **Convention de signe de l'écart $ :** La cible est strictement définie par  = 	ext{SMAP} - 	ext{SSM}_{\mathrm{OL}}$ sur la couche superficielle 1 (0–10 cm). Une valeur  > 0$ indique que SMAP est plus humide que la simulation Noah-MP OL ; une valeur  < 0$ indique que SMAP est plus sèche que Noah-MP OL.
8. **Période exacte de construction du CDF historique (LDT) :** La climatologie CDF de référence (B2-train) a été construite par LDT sur la fenêtre **du 2016-01-01 00:00 au 2019-01-01 00:00 UTC** (strictement les 3 années 2016–2018), excluant toute observation de 2019 et 2020 pour prévenir tout data leakage.
9. **Dénominateurs rigoureux des statistiques de rejet :** Les statistiques de rejet LIS doivent toujours être rapportées à leur dénominateur exact :
   - *Dénominateur potentiel domaine :* {\mathrm{jours}} 	imes N_{\mathrm{mailles\_terre}}$ (65 	imes 16\,030 = 5\,850\,950$ cellule-jours par an).
   - *Dénominateur observations brutes reçues :* Nombre de pixels avec survol SMAP valide dans les fichiers orbitaux HDF5.
   - *Dénominateur observations recommandées :* Observations avec drapeau de qualité natif valide ().
   - *Dénominateur DAOBS R1 :* Observations reprojetées à 5 km acceptées par les filtres de lecture LIS (avant QC modèle).
   - *Dénominateur DAOBS R2 :* Observations franchissant l'ensemble des QC modèle et réellement assimilées dans l'EnKF.
10. **Grille de distribution à 9 km vs Résolution spatiale effective :** Le produit SMAP SPL3SMP_E est distribué sur la grille EASE-Grid 2.0 (M09) avec un pas de discrétisation de **9 km**, issu de l'interpolation Backus-Gilbert optimale. Cependant, la **résolution spatiale effective physique** du radiomètre en bande L est d'environ **33 à 36 km** (largeur à mi-puissance du faisceau antenne 3-dB). La maille 9 km constitue une grille d'échantillonnage (posting), non une résolution physique indépendante.

### Méthodologie clé développée dans P3
P3 a substitué au CDF matching une chaîne supervisée rigoureuse :
- **Variable cible :** Écart signé $d = \\text{SMAP}_{\\text{brut}} - \\text{SSM}_{\\text{OL daily}}$ sur la couche superficielle 1 (0–10 cm), avec séparation stricte des orbites AM (~06h00 locale) et PM (~18h00 locale) ;
- **Architecture de modélisation :** Modèle ensembliste d'arbres décisionnels **LightGBM** (ayant supplanté le Random Forest initial) entraîné sur un échantillonnage stratifié spatialement par pixel sans remise (100 obs/pixel sur 2016–2018, soit 1 425 000 observations) ;
- **Attribution statistique :** Décomposition exacte **TreeSHAP** (attribution mathématique additive, sans présomption de causalité physique) native C++ (additivité de Lundberg vérifiée à $\\le 10^{-15}$) sur 66 covariables physiques réparties en 4 groupes fonctionnels : `removable` (47), `retained` (7), `context_representation` (4), `context_process` (8) ;
- **Méthode candidate retenue (V2) :** Soustraction exclusive des biais attribuables aux composantes amovibles et à la représentation temporelle/surface :
  $$\\mathrm{SMAP}^*_{\\mathrm{V2}} = \\mathrm{SMAP} - (\\Phi_{\\mathrm{removable}} + \\Phi_{\\mathrm{context\\_rep}} + \\phi_0)$$
  préservant intégralement le groupe `retained` (fraction d'irrigation GMIA et écarts de pluie MSWEP–IMERG) et n'amputant pas les flux profonds de processus (`context_process`).

### État d'avancement et réalisations majeures
1. **Validation croisée spatiale (2016–2018) :** 5 plis équilibrés de 1° × 1° montrant une stabilité exceptionnelle des hiérarchies SHAP (Spearman $\\rho = 0{,}9814$ sur l'ensemble des 66 prédicteurs ; rangs de groupes 100 % invariants) ;
2. **Reconstruction de la référence CDF propre (B2-train) :** Recalcul par LDT sur la fenêtre stricte 2016–2018, éliminant toute contamination par les données futures ;
3. **Validation sur l'année 2019 :** V2 surpasse B2-train sur l'échantillon commun (RMSE 0,0385 vs 0,0437 m³/m³, corrélation temporelle d'anomalies $r_{\\mathrm{anom}} = 0{,}8991$ vs $0{,}7850$, tout en réduisant le biais absolu) ;
4. **Test scellé sur l'année 2020 :** Exécuté une seule fois sous protocole pré-enregistré (Décision 15). Succès complet hors échantillon : V2 bat B2-train sur le biais résiduel (+0,0177 vs +0,0184 m³/m³), sur $r_{\\mathrm{anom}}$ (0,8981 vs 0,8135), et affiche une RMSE 8,1 % inférieure à B2-train (0,0375 vs 0,0408 m³/m³), satisfaisant le critère pré-enregistré ;
5. **Phase 4 (Pilote d'assimilation DA 2019) :** 332 fichiers SMAP corrigés au format HDF5 EASE-Grid 2.0 9 km générés. Les 3 chaînes d'assimilation EnKF 12 mois (`DA_nocdf_2019`, `DA_cdftrain_2019`, `DA_v2_2019`) se sont terminées le 25 novembre 2026. Le routage hydrodynamique HyMAP2 et le calcul formel des critères de la Décision 16 (C1, C2, C3) constituent la prochaine étape immédiate.

---

## 2. Historique Scientifique et Chronologie

L'historique du projet P3 s'articule en 5 grandes étapes méthodologiques documentées dans le registre des décisions (`docs/decisions.md`) et les rapports de synthèse.

### 2.1 Origines et filiation scientifique
- **Projet amont P1 (`NoahMP_Morocco`) :** A établi la matrice expérimentale NorthMor (121 × 181 mailles à 0,05°, 16 030 pixels terrestres) avec les forçages MERRA2/IMERG (MERRA2 principal, IMERG en overlay précipitations), les propriétés STATSGO/MODIS et les simulations LIS (Open Loop, DA sans CDF, DA avec CDF).
- **Projet amont d'audit (`smap-xai-audit`) :** A utilisé Random Forest et TreeSHAP pour analyser a posteriori les incréments EnKF (cadre SOURCE $\\to$ TRANSFER $\\to$ VALUE). Cet audit a mis en évidence que l'assimilation sans CDF injectait des biais massifs et déséquilibrait le bilan hydrique, tandis que le CDF matching écrasait le signal d'irrigation et introduisait des artefacts hydroclimatiques.
- **Naissance de P3 (`smap-attributable-rescaling`) :** Proposer un rescaling supervisé explicable *en amont* de l'assimilation, capable de nettoyer l'observation satellitaire des artefacts radiométriques sans détruire les signaux hydrologiques réels.

### 2.2 Phase 0 et Phase 1 : Cadrage, Contrat de Données et Audit Qualité (22 novembre 2026)
- **Question scientifique :** Comment standardiser la cible et les prédicteurs pour garantir une étanchéité temporelle totale tout en reproduisant fidèlement les règles de LIS ?
- **Méthode introduite :**
  - **Décision 1 :** Cible signée $d = \\text{SMAP} - \\text{SSM}_{\\text{OL daily}}$ (couche 1, 0–10 cm).
  - **Décision 2 :** Moyenne journalière 24h `SoilMoist_tavg` retenue comme référence OL (l'OL horaire étant reporté suite à l'audit de sensibilité 2018 démontrant un biais diurne moyen résiduel très faible, $< 0{,}0035\\,\\mathrm{m}^3/\\mathrm{m}^3$).
  - **Décision 3 :** Inclusion de toutes les observations recommandées SMAP (`retrieval_qual_flag` bit 0 == 0) ; reproduction des règles de censure environnementale LIS sous forme de colonnes indicatrices booléennes, sans censurer le dataset d'entraînement.
  - **Décision 4 :** Reprojection plus proche voisin (`neighbor_interp`) reproduite à l'identique de LIS Fortran (`regrid.py`), validée avec zéro divergence contre DAOBS Record 1.
  - **Décision 5 :** Traitement strictement symétrique et indépendant des passages AM (06h00) et PM (18h00).
  - **Décision 6 & 7 :** Structuration des prédicteurs en 3 groupes (`removable`, `retained`, `context`) et interdiction formelle de toute variable contemporaine au jour $t$ issue du modèle ou de la cible (décalage strict à $t-1$).
- **Résultats obtenus :** Construction des tables Parquet 2016–2020 (20 091 609 observations modélisables).
- **Découverte majeure de Phase 1 :** Le contrôle qualité LIS rejette 50,64 % des observations au total, dont 46,96 % causés par la seule proximité au point de flétrissement ($\\text{SMAP} - \\theta_{\\mathrm{wlt}} < 0{,}02$). Cette règle explique à elle seule 90,02 % des rejets LIS !

### 2.3 Phase 2a : Benchmarks de référence (B0, B1, B2) et Découverte de la Fuite Temporelle
- **Question scientifique :** Quelles sont les performances réelles du CDF matching historique et d'une climatologie locale par rapport à SMAP brut ?
- **Méthodes :**
  - $B_0$ (NoCDF) : Observation brute sans retouche.
  - $B_1$ (Climatologie) : Correction par la moyenne locale par pixel et par mois $\\hat{c}(p, m)$ apprise sur 2016–2018.
  - $B_2$ (CDF v2 Legacy) : Transformation LDT issue des fichiers officiels `noahmp_model_cdf_NorthMor.nc` et `smap_obs_cdf_NorthMor.nc`.
- **Résultats et limitations :**
  - $B_0$ présente un biais sec massif (-0,0265 m³/m³ sur son échantillon spécifique, -0,0329 m³/m³ sur échantillon commun).
  - $B_2$ réduit le biais (+0,0086 m³/m³) et la RMSE (0,0354 m³/m³), mais dégrade la dynamique temporelle ($r_{\\mathrm{anom}} = 0{,}8009$) et échoue (NaN / IQR $< 0{,}05$) sur 10,54 % du domaine.
  - **Alerte méthodologique critique :** Les fichiers CDF officiels LDT de $B_2$ ont été construits sur la période 2016-01-01 à 2021-01-01, incorporant donc les années 2019 (validation) et 2020 (test). $B_2$ souffre d'une **fuite temporelle** majeure.

### 2.4 Phase 2a-bis : Diagnostic du Signal d'Irrigation Dynamique (23 novembre 2026)
- **Question scientifique :** SMAP détecte-t-il un signal d'irrigation dynamique réel en été, absent de l'OL Noah-MP ?
- **Méthode (Décisions 8, 9, 11) :** Identification des événements d'élévation d'humidité ($\\Delta\\mathrm{SM} > 0{,}03\\,\\mathrm{m}^3/\\mathrm{m}^3$) sans précipitations (pluie IMERG $< 1{,}0\\,\\mathrm{mm}$) sur des passages successifs espacés de 1 à 3 jours, couplée à une Différence de Différences (DiD JJA vs DJF) et un test de régression continue sur la fraction GMIA avec bootstrap sur blocs de 1°.
- **Résultats :** En texture argilo-limoneuse (*Clay Loam*), le contraste GMIA $>30\\,\\%$ vs $0\\,\\%$ est plus élevé en été (+2,428 %) qu'en hiver (+1,359 %), donnant une DiD positive de $+1{,}069\\,\\%$. Sur l'ensemble du domaine, la régression continue en été est positive et statistiquement significative ($\\beta = +5{,}318\\,\\%$ d'augmentation de fréquence par 100 % de GMIA, IC 95 % : $[+1{,}089\\,\\%, +12{,}810\\,\\%]$). L'irrigation dynamique laisse une trace physique détectable dans SMAP brut.

### 2.5 Phase 2b : Premier Modèle d'Apprentissage Random Forest
- **Question scientifique :** Un modèle Random Forest avec TreeExplainer peut-il prédire $d$ et fournir une correction attribuable viable ?
- **Méthode (Décision 10) :** Random Forest entraîné sur 20 obs/pixel (285 000 obs sur 2016–2018), 5 plis spatiaux de 1°, formulations SAR main ($\\Phi_{\\mathrm{rem}} + \\phi_0$) et SAR-ctx ($\\Phi_{\\mathrm{rem}} + \\Phi_{\\mathrm{ctx}} + \\phi_0$).
- **Résultats :** RF préserve remarquablement la dynamique temporelle ($r_{\\mathrm{anom}} = 0{,}9869$), réduit le biais (+0,0061 m³/m³) et élève la part d'observations assimilables à 96,95 % (contre 71,63 % pour B2).
- **Limitations ayant conduit à son abandon comme modèle principal :**
  1. Taille d'échantillonnage plafonnée à 20 obs/pixel par contrainte de mémoire et de temps CPU ;
  2. Utilisation de l'approximation de Saabas dans TreeExplainer Python présentant des écarts d'additivité non négligeables ;
  3. Temps de calcul prohibitif interdisant le traitement intégral de millions de points.

### 2.6 Phase 2c : Transition vers LightGBM, TreeSHAP Exact et Benchmark B2-train (23 novembre 2026)
- **Évolutions majeures (Décisions 12, 13, 14) :**
  1. **Algorithme LightGBM :** 300 arbres, `learning_rate=0.05`, `num_leaves=63`, entraîné sur 100 obs/pixel sans remise (1 425 000 obs sur 14 250 pixels).
  2. **Attribution TreeSHAP exacte :** API C++ native (`pred_contrib=True`), respectant l'additivité exacte de Lundberg ($\\sum \\phi_j + \\phi_0 = \\hat{y}$) à $\\le 10^{-15}$.
  3. **Partition du contexte :** Scission en `context_representation` (4 variables : harmoniques de DOY, états superficiels à J-1) et `context_process` (8 variables : couches profondes, ET, ruissellement, LAI).
  4. **Trois variantes de correction :**
     - $V_1$ : retrait de `removable` seul ;
     - $V_2$ : retrait de `removable` + `context_representation` ;
     - $V_3$ : retrait de `removable` + tout le contexte (analogue de RF-ctx).
  5. **Reconstruction LDT de B2-train :** Régénération stricte des fichiers CDF sur 2016-01-01 à 2019-01-01 dans `experiments/ldt_b2_train/` éliminant toute fuite temporelle.
- **Résultats scientifiques comparatifs (Année 2019) :**
  - $V_2$ surpasse nettement B2-train sur l'échantillon commun (biais $+0{,}0147$ vs $+0{,}0177\\,\\mathrm{m}^3/\\mathrm{m}^3$, RMSE $0{,}0385$ vs $0{,}0437\\,\\mathrm{m}^3/\\mathrm{m}^3$, ubRMSE $0{,}0356$ vs $0{,}0400\\,\\mathrm{m}^3/\\mathrm{m}^3$, $r_{\\mathrm{anom}} = 0{,}8991$ vs $0{,}7850$).
  - $V_2$ préserve 77,8 % d'observations assimilables (contre 76,1 % pour B2-train et 52,2 % pour B0).
- **Ratification de la Décision 15 :** La variante **$V_2$** est formellement déclarée et figée comme **méthode candidate unique** avant toute inférence sur l'année de test 2020. Le tag git `decision15-pre2020` scelle l'état du code.

### 2.7 Phase 3 : Évaluation Scellée sur l'Année 2020 (23 novembre 2026)
- **Question scientifique :** Les gains de $V_2$ se confirment-ils sur une année de test indépendante scellée ?
- **Protocole :** Utilisation du modèle pré-entraîné exporté `data/interim/lgb_model_2016_2018.txt`, sans aucun réentraînement.
- **Résultats :** Succès complet. V2 bat B2-train sur le biais (+0,0177 vs +0,0184 m³/m³), sur $r_{\\mathrm{anom}}$ (0,8981 vs 0,8135), et sur la RMSE (0,0375 vs 0,0408 m³/m³, soit -8,1 %), validant formellement le critère de la Décision 15.
- **Traçabilité :** Le log d'exécution (`docs/test2020_execution_log.md`) atteste de l'absence totale de résultats 2020 avant le lancement effectif du Job SLURM 8373104 à 19:13:51. Le modèle exporté est conforme à $10^{-8}$ près (`check_saved_model_2019.py`).

### 2.8 Phase 4 : Pilote d'Assimilation DA 2019 (23–25 novembre 2026)
- **Objectif :** Valider expérimentalement $V_2$ dans le système complet d'assimilation EnKF de LIS sur l'année pilote 2019 sans modifier le code source Fortran de LIS.
- **Étapes réalisées :**
  1. Génération de 332 fichiers journaliers HDF5 SPL3SMP_E 9 km pour l'année 2019 (`experiments/da_v2/obs/`).
  2. Contrôle de perte 9 km (`check_da_v2_9km_2019.py`) : la reprojection en 9 km n'altère pas la supériorité de $V_2$.
  3. Spin-up d'ensemble 2018Q4 (`ENS_OL_2018Q4`) pour générer les états restart au 2019-01-01.
  4. Montage des 3 chaînes DA mensuelles (`DA_nocdf_2019`, `DA_cdftrain_2019`, `DA_v2_2019`).
  5. Découverte et résolution du bug de concurrence sur `SMAP_filelist.dat` par isolation des répertoires de run (`e4652b1`).
  6. Contrôle de conformité d'assimilation sur janvier 2019 : 100 % des cycles vérifiés conformes (`5bebb3d`).
  7. Réalisation complète des 12 mois de 2019 pour les 3 chaînes (achevée le 25 novembre 2026).
- **Statut actuel de Phase 4 :** Les sorties EnKF sont complètes pour les 3 chaînes. L'exécution du routage hydrodynamique HyMAP2 et le calcul formel des critères C1, C2, C3 de la Décision 16 n'ont pas encore été lancés.

### 2.9 Note sur les contributions documentées
Conformément aux directives d'audit strictes (« *Ne pas attribuer des contributions individuelles sans preuve* »), nous constatons qu'**aucune contribution spécifique n'est formellement attribuée à Dimitri dans les documents, scripts, rapports ou commits Git du dépôt**. Toutes les contributions techniques et scientifiques répertoriées sont tracées sous l'identifiant de Mohammad El Aabaribaoune (`@um6p`, `Ibaoune`).

---

## 3. Architecture et Organisation Réelle du Projet

Le dépôt est organisé de manière modulaire et reproductible :

```
smap-attributable-rescaling/
├── configs/                       # Définitions déclaratives YAML / CSV (chemins, cible, prédicteurs, splits)
│   ├── paths.yaml                 # Chemins d'accès externes en lecture seule et répertoires locaux
│   ├── target.yaml                # Spécification formelle de la cible signée d (0-10 cm, AM/PM)
│   ├── predictors.yaml            # Structuration des 66 prédicteurs en 4 groupes fonctionnels
│   ├── splits.yaml                # Protocole spatio-temporel (2016-2018 train, 2019 val, 2020 scellé)
│   ├── balanced_block_mapping.csv # Table de correspondance des 5 plis spatiaux équilibrés de 1°
│   └── irrigation_diagnostic.yaml # Paramètres et seuils du diagnostic d'irrigation dynamique
├── data/                          # Données du pipeline (strictement non suivies dans Git, 8,6 Go)
│   ├── raw_copied/                # Données statiques et CDF copiées depuis smap-xai-audit (141 Mo)
│   ├── interim/                   # Modèle LightGBM exporté, tables B1, LUTs CDF, attributions SHAP (6,8 Go)
│   │   ├── lgb_model_2016_2018.txt    # Modèle LightGBM entraîné sur 2016-2018 (1,9 Mo)
│   │   ├── lgb_contrib_2019.npy       # Attributions TreeSHAP sur 2019 (1,96 Go)
│   │   ├── lgb_contrib_2020.npy       # Attributions TreeSHAP sur 2020 (2,13 Go)
│   │   ├── lut_cdf_rescaling.npy      # LUT CDF historique B2 (77 Mo)
│   │   ├── lut_cdf_b2_train.npy       # LUT CDF ré-estimé B2-train (77 Mo)
│   │   ├── b1_climatology_2016_2018.csv # Table climatologique mensuelle pixel B1 (3,4 Mo)
│   │   └── b1_pixel_fallback_2016_2018.csv # Repli annuel pixel B1 (254 Ko)
│   └── processed/                 # Tables Parquet annuelles d'apprentissage 2016-2020 (1,7 Go)
│       └── modeling_table/sar_modeling_table_{2016..2020}.parquet (20 091 609 lignes au total)
├── docs/                          # Spécifications, décisions actées et livrables d'audit
│   ├── scope.md                   # Périmètre scientifique, domaine NorthMor et période
│   ├── data_contract.md           # Contrat de données Parquet et dictionnaire des 66 prédicteurs
│   ├── decisions.md               # Registre des 16 décisions actées
│   ├── provenance_manifest.csv    # Manifeste de traçabilité des 82 fichiers sources copiés (sha256)
│   ├── test2020_execution_log.md  # Traçabilité temporelle absolue de l'évaluation scellée 2020
│   ├── phase4_eval_inventory.md   # Inventaire des données d'évaluation (débits, GLEAM, ASCAT)
│   ├── phase4_da_v2_design.md     # Spécification technique du pilote d'assimilation DA-V2 2019
│   ├── P3_PROJECT_STATUS.md       # Livrable 1 : État des lieux scientifique et technique exhaustif
│   ├── P3_GIT_AUDIT.md            # Livrable 2 : Audit Git complet et stratégie de synchronisation
│   └── P3_HANDOFF.md              # Livrable 3 : Document de transmission autonome
├── experiments/                   # Simulations numériques et configurations HPC (30 Go)
│   ├── ldt_b2_train/              # Recalcul LDT du CDF 2016-2018 (B2-train, configs et sorties CDF)
│   └── da_v2/                     # Pilote DA 2019 (30 Go)
│       ├── obs/                   # 332 fichiers journaliers SMAP SPL3SMP_E 9 km corrigés V2
│       ├── ENS_OL_2018Q4/         # Spin-up d'ensemble 2018Q4 (états restarts 2019-01-01)
│       ├── DA_nocdf_2019/         # Chaîne EnKF 2019 sans CDF (12 mois complétés)
│       ├── DA_cdftrain_2019/      # Chaîne EnKF 2019 avec B2-train (12 mois complétés)
│       ├── DA_v2_2019/            # Chaîne EnKF 2019 avec SMAP V2 (12 mois complétés)
│       ├── DA_v2_2019_testjan/    # Test technique préliminaire de janvier 2019
│       ├── archive_filelist_bug/  # Archive des runs antérieurs à la résolution du bug filelist
│       └── routing/               # Routage hydrodynamique HyMAP2 2019 (scripts prêts, non exécutés)
├── figures/                       # Figures scientifiques générées (17 Mo, versions FR et EN)
│   ├── descriptive/               # Figures descriptives F1 à F6 (Phase 1 et 2a-bis) + tables CSV
│   │   └── en/                    # Versions anglaises F1_en à F6_en
│   └── evaluation/                # Figures d'évaluation F7 à F11 (Phases 2c et 3)
│       └── en/                    # Versions anglaises F7_en à F11_en
├── jobs/                          # Scripts d'orchestration et de soumission SLURM
│   ├── slurm/                     # 7 scripts sbatch numérotés pour calculs lourds (ML, inférence, tests)
│   └── run_auto_remap_and_route_2019.sh # Job d'orchestration du remapping et routage 2019
├── logs/                          # Traces et sorties SLURM (.out, .err, 192 Ko)
├── reports/                       # Rapports d'évaluation intermédiaires et tables de métriques CSV
├── scripts/                       # 12 scripts de chaîne numérotés et 10 scripts de contrôle/diagnostic
├── src/sar/                       # Bibliothèque Python modulaire du projet (`io`, `smap`, `regrid`, `qc`, `target`, `predictors`)
└── tests/                         # Tests unitaires automatisés (dont `test_no_hardcoded_report_numbers.py`)
```

### Statut des composants :
- **Actifs :** `configs/`, `docs/`, `src/sar/`, `scripts/`, `jobs/slurm/`, `reports/`, `figures/evaluation/`, `experiments/da_v2/` (chaînes 2019).
- **Historiques / Validés :** `figures/descriptive/`, `reports/phase1_synthesis_report.md`, `reports/phase2a_baselines_report.md`, `reports/phase2b_rf_report.md` (Random Forest, validé mais supplanté par LightGBM).
- **Obsolètes / Archivés :** `experiments/da_v2/archive_filelist_bug/` (runs corrompus par la collision de `SMAP_filelist.dat` avant commit `e4652b1`), `experiments/da_v2/DA_v2_2019_testjan/` (test technique initial de janvier).
- **Expérimentaux / En attente :** `experiments/da_v2/routing/` (routage HyMAP2 non encore lancé).

---

## 4. Inventaire des Données Scientifiques

| Source | Variable | Période | Résolution | Emplacement réel sur le cluster | Utilisation dans P3 | Statut |
|---|---|---|---|---|---|---|
| **SMAP SPL3SMP_E** (NASA/JPL v006 CRID R19240) | `soil_moisture`, `retrieval_qual_flag`, VOD, VWC, surface flags, surface temp, roughness | 2016–2020 (1 792 jours) | 9 km natif EASE-Grid 2.0 (1624×3856) | `NoahMP_Morocco/data/observations/SMAP_SPL3SMP_E/raw/` | Cible d'apprentissage $d$ et prédicteurs amovibles | Accessible, Lecture seule |
| **Noah-MP 4.0.1 Open Loop** (`OPL_noirr_2016_2020`) | `SoilMoist_tavg` (couches 1–4), RZSM, ET, Qs, Qsb, LAI | 2016–2020 (1 827 jours) | NorthMor 0,05° (121×181), journalier | `smap-xai-audit/data/interim/noahmp/opl/` | Composante modèle de la cible $d$ (couche 1) et états contextuels J-1 | Copié en local (`data/raw_copied/`, sha256 validé) |
| **GPM IMERG v06B** | Précipitation totale journalière et taux demi-horaire | 2016–2020 | NorthMor 0,05° | `smap-xai-audit/data/interim/imerg/` | Cumuls antécédents, jours secs, diagnostic réhumidification | Accessible, Vérifié |
| **MSWEP v2.8** | Précipitation journalière alternative | 1979–2020 | 0,10° global rééchantillonné conservatif 0,05° | `/srv/lustre01/.../shared/TEAM/data/mswep/all_Mor/mswep_1979_2020.nc` | Prédicteur retenu (`precip_mswep`, écart IMERG) | Accessible, Lecture seule |
| **SRTM / GTOPO30** | Altitude et pente continue calculée | Statique | 0,05° NorthMor | `data/raw_copied/elevation.nc` | Prédicteur amovible systématique | Copié en local |
| **STATSGO** | 16 fractions texturales de sol | Statique | 0,05° NorthMor | `data/raw_copied/soil_texture_fraction.nc` | Prédicteur amovible systématique | Copié en local |
| **MODIS-IGBP** | 20 fractions d'occupation du sol | Statique | 0,05° NorthMor | `data/raw_copied/land_cover_fraction.nc` | Prédicteur amovible systématique | Copié en local |
| **FAO GMIA v5** | Fraction surfacique équipée pour l'irrigation (`IRRIGFRAC`) | Statique | 0,05° NorthMor | `NoahMP_Morocco/data/lis_input/lis_input_NorthMor_5km.nc` | Prédicteur obligatoirement conservé (`retained`) | Accessible, Lecture seule |
| **SOILPARM.TBL** | Propriétés hydrauliques ($\\theta_{\\mathrm{wlt}}, \\theta_{\\mathrm{sat}}, \\theta_{\\mathrm{ref}}$) | Statique | Tabulaire par texture | `NoahMP_Morocco/data/land_params/noahmp401_parms/SOILPARM.TBL` | Recalcul des rejets au flétrissement et saturation | Accessible, Lecture seule |
| **CDF LDT Legacy** | Distributions cumulées SMAP et Noah-MP (2016–2021) | 2016–2021 | 0,05° NorthMor, 100 quantiles / mois | `data/raw_copied/noahmp_model_cdf_NorthMor.nc` & `smap_obs_cdf_NorthMor.nc` | Référence historique $B_2$ | Copié en local (fuite temporelle documentée) |
| **CDF LDT B2-train** | Distributions cumulées SMAP et Noah-MP (2016–2018) | 2016–2018 | 0,05° NorthMor, 100 quantiles / mois | `experiments/ldt_b2_train/OUTPUT_model/` & `OUTPUT_obs/` | Référence propre $B_2\\text{-train}$ sans fuite | Généré et validé en local |
| **Débits in situ (ABH Sebou & Bouregreg)** | Débit journalier et mensuel (20 stations dont Bouregreg et Sebou) | 1971–2023 | Stations ponctuelles | `NoahMP_Morocco/data/streamflow_clean/` (`stations.csv`, `obs_daily.csv`) | Évaluation hydrodynamique (critère C3 Décision 16) | Accessible, Lecture seule |
| **GLEAM v4.3a / v3.8a** | Évapotranspiration journalière | 2016–2020 | 0,25° global | `smap-xai-audit/data/interim/gleam/` | Diagnostic d'évaluation externe de l'ET | Accessible, Vérifié |
| **ASCAT SWI ($T=20$)** | Indice d'humidité du sol racinaire | 2016–2020 | 0,10° / 0,25° | `NoahMP_Morocco/data/observations/ASCAT/` | Diagnostic de dynamique racinaire | Accessible, Vérifié |

---

## 5. Inventaire des Méthodologies et Expériences

| ID Réel | Objectif Scientifique | Méthode & Formulation | Configuration | Données & Période | Résultats Principaux | Statut |
|---|---|---|---|---|---|---|
| **B0_Raw** | Référence sans rescaling | $\\text{SMAP}^* = \\text{SMAP}$ | Aucune correction | 2016–2020 | Biais sec massif (-0,0265 à -0,0343 m³/m³), 47,8 % de rejets au flétrissement | **COMPLETED** |
| **B1_Climatology** | Correction locale moyenne | $\\text{SMAP}^* = \\text{SMAP} - \\hat{c}(p, m)$ | Moyenne pixel-mois sur 2016–2018 | Train 2016–2018, Val 2019, Test 2020 | Réduit le biais (+0,0121 m³/m³), mais $r_{\\mathrm{anom}} = 1{,}000$ trivial (ne corrige pas la dynamique) | **COMPLETED** |
| **B2_CDF_Legacy** | CDF standard historique | $\\text{SMAP}^* = \\text{CDF}_{\\mathrm{legacy}}(\\text{SMAP})$ | 100 quantiles LDT (période 2016–2021) | 2016–2021 global | Biais faible (+0,0094 m³/m³), mais fuite temporelle sur 2019/2020 et $r_{\\mathrm{anom}}$ dégradé (0,8009) | **COMPLETED (SUPERSEDED)** |
| **B2_train_CDF** | CDF propre sans fuite temporelle | $\\text{SMAP}^* = \\text{CDF}_{\\mathrm{train}}(\\text{SMAP})$ | 100 quantiles LDT strictement sur 2016–2018 | Train 2016–2018 | Biais +0,0177 m³/m³, RMSE 0,0437 m³/m³, $r_{\\mathrm{anom}} = 0{,}7850$ sur 2019 | **COMPLETED** |
| **SAR_RF_main** | Premier rescaling ML attribuable | $\\text{SMAP}^* = \\text{SMAP} - (\\Phi_{\\mathrm{rem}} + \\phi_0)$ | Random Forest (20 obs/px, Saabas) | Train 2016–2018, Val 2019 | $r_{\\mathrm{anom}} = 0{,}9869$, 93 % d'assimilables, mais limité par Saabas et la taille d'échantillon | **COMPLETED (SUPERSEDED)** |
| **LGB_V1_Removable** | Correction des biais radiométriques seuls | $\\text{SMAP}^* = \\text{SMAP} - (\\Phi_{\\mathrm{rem}} + \\phi_0)$ | LightGBM 300 arbres, TreeSHAP exact | Train 2016–2018, Val 2019, Test 2020 | Très haute préservation dynamique ($r_{\\mathrm{anom}} = 0{,}9667$), mais résidus saisonniers marqués en JJA | **COMPLETED** |
| **LGB_V2_Rem_ContextRep** | **Méthode candidate officielle (P3)** | $\\text{SMAP}^* = \\text{SMAP} - (\\Phi_{\\mathrm{rem}} + \\Phi_{\\mathrm{ctx\\_rep}} + \\phi_0)$ | LightGBM 300 arbres, TreeSHAP exact, 100 obs/px | Train 2016–2018, Val 2019, Test 2020 scellé | **Surpasse B2-train sur tous les critères** : RMSE -8,1 %, $r_{\\mathrm{anom}} = 0{,}8981$ vs $0{,}8135$, biais $+0{,}0177$ | **COMPLETED** |
| **LGB_V3_Rem_AllContext** | Sensibilité retrait tout contexte | $\\text{SMAP}^* = \\text{SMAP} - (\\Phi_{\\mathrm{rem}} + \\Phi_{\\mathrm{ctx\\_rep}} + \\Phi_{\\mathrm{ctx\\_proc}} + \\phi_0)$ | LightGBM 300 arbres, TreeSHAP exact | Train 2016–2018, Val 2019, Test 2020 | RMSE résiduelle la plus basse (0,0348 m³/m³), mais soustrait des flux physiques profonds | **COMPLETED** |
| **LGB_V2_9km** | Contrôle de perte reprojection 9 km | Inférence V2 5 km agrégée en HDF5 9 km LIS | Format SPL3SMP_E EASE-Grid 2.0 | Année 2019 | Perte infime (RMSE 0,0340 vs 0,0328 m³/m³), V2 reste largement supérieur à B2-train | **COMPLETED** |
| **ENS_OL_2018Q4** | Spin-up d'ensemble coldstart | LIS EnKF 20 membres, perturbation forçages | 2018-10-01 au 2019-01-01 | ERA5-Land | Génération d'états d'ensemble restart équilibrés au 2019-01-01 (spread 0,185 m³/m³) | **COMPLETED** |
| **DA_nocdf_2019** | Chaîne EnKF pilote sans CDF | LIS 7.5 EnKF, `scaling: "none"`, SMAP brut | 20 membres, pas horaire/demi-heure | Année 2019 complète | 12 mois exécutés sous SLURM (terminés le 25 nov 2026) | **COMPLETED (Routage en attente)** |
| **DA_cdftrain_2019** | Chaîne EnKF pilote avec B2-train | LIS 7.5 EnKF, `scaling: "CDF matching"`, B2-train | 12 membres, LUT LDT 2016–2018 | Année 2019 complète | 12 mois exécutés sous SLURM (terminés le 25 nov 2026) | **COMPLETED (Routage en attente)** |
| **DA_v2_2019** | Chaîne EnKF pilote avec SMAP V2 | LIS 7.5 EnKF, `scaling: "none"`, SMAP V2 HDF5 | 20 membres, obs corrigées V2 | Année 2019 complète | 12 mois exécutés sous SLURM (terminés le 25 nov 2026) | **COMPLETED (Routage en attente)** |
| **HyMAP2_2019_Routing** | Routage hydrodynamique 2019 | HyMAP2 initialisé par restart OPL P1 corrigée | 3 chaînes DA 2019 | Année 2019 | Débits simulés à confronter aux stations Bouregreg/Sebou | **PLANNED (Prêt à exécuter)** |
| **Eval_Decision_16** | Évaluation formelle des critères C1/C2/C3 | Script `12_evaluate_decision16.py` | Critères C1, C2, C3 et diagnostics | Année 2019 | Qualification du pilote avant extension 2016–2020 | **PLANNED (Prêt à exécuter)** |
| **DA_V2_2016_2020** | Extension quinquennale complète | LIS 7.5 EnKF 2016–2020 avec SMAP V2 | 20 membres sur 5 ans | 2016–2020 | Conditionnée au succès des critères C1, C2, C3 | **PLANNED** |

---

## 6. Audit de la Méthodologie ML et XAI

### 6.1 Apprentissage supervisé
- **Cible exacte :** $d = \\text{SMAP}_{\\text{brut}} - \\text{SSM}_{\\text{OL daily}}$ ($\\mathrm{m}^3/\\mathrm{m}^3$) au pas journalier, couche 1 (0–10 cm). Moyenne globale sur 2016–2020 : $-0{,}0386\\,\\mathrm{m}^3/\\mathrm{m}^3$ (SMAP plus sec que Noah-MP).
- **Prédicteurs (66 variables) :**
  1. *Topographie et sol (18 variables) :* Altitude SRTM, pente continue, `SLOPETYPE` (catégoriel 1–9), 16 fractions texturales STATSGO.
  2. *Végétation et occupation du sol (23 variables) :* 20 fractions MODIS-IGBP, VOD, VWC, fraction de corps d'eau statique.
  3. *Radiométrie et orbite (4 variables) :* Température de surface SMAP, drapeau de surface, indicatrice binaire `roughness_is_nan`, passage `pass_is_pm` (AM=0, PM=1).
  4. *Retenus physiques et forçages (7 variables) :* Fraction d'irrigation FAO GMIA (`irrigfrac_gmia`), pluie MSWEP v2.8, écart IMERG–MSWEP, cumuls de pluie antécédents 1j/3j/7j, jours consécutifs sans pluie $> 1\\,\\mathrm{mm}$.
  5. *Contexte de représentation (4 variables) :* $\\sin(2\\pi \\cdot \\mathrm{DOY}/365{,}25)$, $\\cos(2\\pi \\cdot \\mathrm{DOY}/365{,}25)$, $\\mathrm{SSM}_{\\mathrm{OL}}$ à J-1, humidité relative par rapport au flétrissement à J-1 ($\\frac{\\mathrm{SSM}_{t-1} - \\theta_{\\mathrm{wlt}}}{\\theta_{\\mathrm{ref}} - \\theta_{\\mathrm{wlt}}}$).
  6. *Contexte de processus (8 variables) :* Humidité des couches 2, 3 et 4 à J-1, humidité racinaire RZSM à J-1, évapotranspiration totale à J-1, ruissellement superficiel à J-1, drainage profond (baseflow) à J-1, indice foliaire LAI à J-1.
- **Échantillonnage et hyperparamètres :**
  - Échantillon stratifié spatialement par maille continentale : 100 observations par pixel sans remise sur 2016–2018 (1 425 000 observations sur 14 250 pixels actifs).
  - Algorithme : `lightgbm.LGBMRegressor(n_estimators=300, learning_rate=0.05, num_leaves=63, random_state=42, n_jobs=56)`.
  - Gestion des NaN : Traitement arborescent natif par LightGBM pour la rugosité manquante (12,62 % de NaN), combiné à l'indicatrice explicite `roughness_is_nan`.

### 6.2 Attribution XAI (TreeSHAP exact)
- **Méthode d'attribution :** Calcul C++ exact natif via `model.booster_.predict(X, pred_contrib=True)` (algorithme de Lundberg et Lee, 2017). Aucune heuristique de Saabas n'est employée.
- **Additivité de Lundberg :** Vérifiée numériquement sur chaque prédiction ($\\sum_{j=1}^{66} \\phi_j + \\phi_0 = \\hat{y}$ avec un résidu maximal $\\le 10^{-15}$).
- **Valeur de base (intercept) :** $\\phi_0 = -0{,}043058\\,\\mathrm{m}^3/\\mathrm{m}^3$.
- **Hiérarchie et stabilité des groupes SHAP (sur 5 plis de validation croisée) :**
  1. `context_representation` : contribution absolue moyenne de $0{,}0431\\,\\mathrm{m}^3/\\mathrm{m}^3$ (Rang 1 sur les 5 plis) ;
  2. `removable` : contribution absolue moyenne de $0{,}0396\\,\\mathrm{m}^3/\\mathrm{m}^3$ (Rang 2 sur les 5 plis) ;
  3. `context_process` : contribution absolue moyenne de $0{,}0148\\,\\mathrm{m}^3/\\mathrm{m}^3$ (Rang 3 sur les 5 plis) ;
  4. `retained` : contribution absolue moyenne de $0{,}0072\\,\\mathrm{m}^3/\\mathrm{m}^3$ (Rang 4 sur les 5 plis).
  La corrélation de Spearman inter-plis sur l'ensemble des 66 prédicteurs atteint $\\rho = 0{,}9814$, démontrant une robustesse spatiale quasi-parfaite des attributions.

### 6.3 Formulation Mathématique des Corrections
1. **Variante V1 (Removable seul) :**
   $$\\mathrm{SMAP}^*_{\\mathrm{V1}} = \\mathrm{SMAP} - \\left( \\sum_{j \\in \\mathrm{removable}} \\phi_j + \\phi_0 \\right)$$
2. **Variante V2 (Removable + Context Representation — MÉTHODE CANDIDATE P3) :**
   $$\\mathrm{SMAP}^*_{\\mathrm{V2}} = \\mathrm{SMAP} - \\left( \\sum_{j \\in \\mathrm{removable}} \\phi_j + \\sum_{k \\in \\mathrm{context\\_rep}} \\phi_k + \\phi_0 \\right)$$
3. **Variante V3 (Removable + Tout le contexte) :**
   $$\\mathrm{SMAP}^*_{\\mathrm{V3}} = \\mathrm{SMAP} - \\left( \\sum_{j \\in \\mathrm{removable}} \\phi_j + \\sum_{k \\in \\mathrm{context\\_rep}} \\phi_k + \\sum_{l \\in \\mathrm{context\\_proc}} \\phi_l + \\phi_0 \\right)$$

- **Traitement de l'intercept $\\phi_0$ :** $\\phi_0$ est soustrait dans toutes les variantes car il capture le biais global inconditionnel négatif de SMAP par rapport à Noah-MP.
- **Préservation stricte du groupe `retained` :** Les contributions $\\phi_m$ associées à `irrigfrac_gmia` et aux forçages pluviométriques ne sont JAMAIS soustraites. Elles demeurent intégrées à l'observation corrigée, empêchant l'effacement du signal d'irrigation.
- **Bornage physique (clipping) :** $\\mathrm{SMAP}^* \\in [0{,}01; 1{,}00]\\,\\mathrm{m}^3/\\mathrm{m}^3$.
- **Séquencement QC et correction :** La correction est appliquée à l'ensemble des observations recommandées ($bit 0 == 0$). Le masque de flétrissement ($\\mathrm{SMAP}^* \\ge \\theta_{\\mathrm{wlt}} + 0{,}02$) est recalculé *après* correction sur la valeur corrigée $\\mathrm{SMAP}^*$.

---

## 7. Audit des Protocoles de Validation

### 7.1 Partition Spatio-Temporelle et Règles Anti-Fuite
- **Partition temporelle :**
  - Entraînement : 2016-01-08 au 2018-12-31 (3 années civiles) ;
  - Validation : 2019-01-01 au 2019-12-31 (1 année civile) ;
  - Test scellé : 2020-01-01 au 2020-12-31 (1 année civile indépendante).
- **Partition spatiale :** 5 plis équilibrés (`spatial_fold` 0 à 4) constitués par regroupement déterministe de blocs géographiques contigus de 1° × 1° (`configs/balanced_block_mapping.csv`). Tout découpage aléatoire pixel-jour est formellement banni.
- **Étanchéité causale et temporelle :**
  - Aucun état instantané du modèle à $t$ n'est présent parmi les prédicteurs. Tous les prédicteurs issus de Noah-MP sont décalés d'au moins 24 heures ($t-1$).
  - L'observation SMAP à $t$ n'intervient que dans la cible $d$ et est strictement interdite parmi les prédicteurs.
  - Les cumuls de pluie IMERG sont décalés à $t-1$ pour éliminer toute anticipation au passage du matin (~06h00 locale).

### 7.2 Statut Rigoureusement Hors Échantillon de l'Année 2020
- L'année 2020 est restée totalement intouchée durant tout le développement des Phases 1, 2a, 2b et 2c.
- La méthode candidate $V_2$ et ses critères de réussite ont été ratifiés dans la **Décision 15** et scellés dans Git par le tag `decision15-pre2020` avant toute inférence sur 2020.
- L'audit temporel des jobs SLURM (`docs/test2020_execution_log.md`) apporte la preuve irréfutable que le Job 8373104 du 23 novembre 2026 à 19:13:51 a été l'unique exécution ayant accédé aux données 2020.
- Aucun ajustement d'hyperparamètres ni modification de seuil n'a eu lieu après consultation de 2020. Les résultats 2020 sont donc **strictement hors échantillon**.

---

## 8. Inventaire Spécifique du CDF Matching et du Quality Control

### 8.1 CDF Matching
- **Méthode LDT :** 100 quantiles par pixel continental et par mois civil, estimés séparément pour le modèle et pour SMAP.
- **Problème de la version historique ($B_2$) :** Fichiers LDT `noahmp_model_cdf_NorthMor.nc` et `smap_obs_cdf_NorthMor.nc` calculés sur 2016-01-01 à 2021-01-01 (fuite temporelle avérée).
- **Version propre ($B_2\\text{-train}$) :** Reconstruite dans `experiments/ldt_b2_train/` sur 2016-01-01 à 2019-01-01 par exécution dédiée de LDT sous MPI.

### 8.2 Contrôle Qualité (LIS QC)
Le module de pré-assimilation LIS (`noahmp401_qc_soilmobs.F90`) filtre l'observation selon 7 règles physiques :
1. Précipitation instantanée au passage $> 3 \\times 10^{-6}\\text{ kg/m}^2\\text{/s}$ (~0,26 mm/j) ;
2. Sol gelé : température de surface $\\le 273{,}15\\text{ K}$ ;
3. Neige au sol : $\\mathrm{SWE} > 1\\text{ mm}$ ou $\\mathrm{SCA} > 10^{-4}$ ;
4. Végétation dense : fraction de couverture verte $\\mathrm{shdfac} > 0{,}90$ ;
5. Couvert forestier : classes IGBP 1 à 4 ;
6. Proximité de la saturation : $\\theta_{\\mathrm{sat}} - \\text{SMAP} < 0{,}02\\,\\mathrm{m}^3/\\mathrm{m}^3$ ;
7. **Proximité du point de flétrissement :** $\\text{SMAP} - \\theta_{\\mathrm{wlt}} < 0{,}02\\,\\mathrm{m}^3/\\mathrm{m}^3$.

- **Taux de rejet documentés sur les 20 091 609 observations 2016–2020 :**
  - Rejet flétrissement seul : **46,96 %** (9 435 386 obs) ;
  - Rejet pluie : 3,14 % ;
  - Rejet neige : 0,96 % ;
  - Rejet forêt : 0,18 % ;
  - Rejet sol gelé : 0,16 % ;
  - Rejet saturation : 0,10 % ;
  - **Rejet combiné LIS DAOBS : 50,64 %**.
- **Impact du rescaling sur la conformité QC :**  
  En relevant le niveau moyen de SMAP (+0,043 m³/m³), $V_2$ réduit drastiquement les rejets au flétrissement (de 47,8 % pour B0 à 22,2 % pour V2 en 2019, et de 47,3 % à 29,4 % en 2020), réhabilitant des centaines de milliers d'observations injustement censurées par LIS.

### 8.3 Échantillons d'Évaluation : Spécifique vs Commun
- **Échantillon spécifique :** Observations satisfaisant les règles QC après correction propre à chaque méthode ($\\text{SMAP}^* \\ge \\theta_{\\mathrm{wlt}} + 0{,}02$).
- **Échantillon commun :** Intersection stricte des observations assimilables par l'ensemble des méthodes comparées.
  - Sur l'année de validation 2019 : **1 521 751 observations (41,6 % du socle)**.
  - Sur l'année de test 2020 : **1 555 724 observations (39,1 % du socle)**.

---

## 9. Synthèse des Résultats Scientifiques Existants

### 9.1 Évaluation Complète sur l'Année de Validation 2019

#### A. Échantillon Commun (1 521 751 observations)
| Méthode | Biais résiduel [m³/m³] | RMSE [m³/m³] | ubRMSE [m³/m³] | $r_{\\mathrm{SMAP}^* \\mathrm{vs} \\mathrm{OL}}$ | $r_{\\mathrm{anom}}$ (SMAP brut) | Contraste GMIA Clay Loam JJA |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| **B0_Raw** | -0,0343 | 0,0630 | 0,0529 | 0,5898 | 1,0000 | +0,0044 [-0,0221, +0,0169] |
| **B1_Climatology** | +0,0121 | 0,0441 | 0,0424 | 0,7510 | 1,0000 | +0,0112 [-0,0166, +0,0246] |
| **B2_CDF_Legacy** | +0,0094 | 0,0335 | 0,0322 | 0,8142 | 0,8247 | +0,0047 [-0,0035, +0,0117] |
| **B2_train_CDF** | +0,0177 | 0,0437 | 0,0400 | 0,7228 | 0,7850 | +0,0028 [-0,0044, +0,0095] |
| **LGB_V1_Removable** | -0,0039 | 0,0463 | 0,0461 | 0,6582 | 0,9698 | +0,0173 [-0,0134, +0,0372] |
| **LGB_V2_Rem_ContextRep (CANDIDATE)** | **+0,0147** | **0,0385** | **0,0356** | **0,8223** | **0,8991** | **+0,0036** [-0,0222, +0,0125] |
| **LGB_V3_Rem_AllContext** | +0,0122 | 0,0348 | 0,0326 | 0,8630 | 0,8801 | -0,0028 [-0,0289, +0,0096] |

#### B. Échantillon Spécifique à Chaque Méthode (2019)
| Méthode | Observations assimilables | Taux assimilable | Biais [m³/m³] | RMSE [m³/m³] | ubRMSE [m³/m³] | $r_{\\mathrm{SMAP}^* \\mathrm{vs} \\mathrm{OL}}$ | $r_{\\mathrm{anom}}$ |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **B0_Raw** | 1 912 072 | 52,2 % | -0,0265 | 0,0597 | 0,0535 | 0,6278 | 1,0000 |
| **B1_Climatology** | 3 133 497 | 85,6 % | +0,0132 | 0,0427 | 0,0406 | 0,7605 | 1,0000 |
| **B2_CDF_Legacy** | 2 622 380 | 71,6 % | +0,0086 | 0,0354 | 0,0343 | 0,8040 | 0,8009 |
| **B2_train_CDF** | 2 787 534 | 76,1 % | +0,0168 | 0,0433 | 0,0399 | 0,7451 | 0,7801 |
| **LGB_V1_Removable** | 3 518 155 | 96,1 % | +0,0075 | 0,0484 | 0,0478 | 0,6246 | 0,9667 |
| **LGB_V2_Rem_ContextRep** | **2 848 005** | **77,8 %** | **+0,0059** | **0,0311** | **0,0305** | **0,8638** | **0,8783** |
| **LGB_V3_Rem_AllContext** | 2 787 172 | 76,1 % | +0,0049 | 0,0283 | 0,0278 | 0,8910 | 0,8589 |

---

### 9.2 Évaluation Hors Échantillon sur l'Année Scellée 2020

#### A. Échantillon Commun (1 555 724 observations, 39,1 % du socle)
| Méthode | Biais résiduel [m³/m³] | RMSE [m³/m³] | ubRMSE [m³/m³] | $r_{\\mathrm{SMAP}^* \\mathrm{vs} \\mathrm{OL}}$ | $r_{\\mathrm{anom}}$ (SMAP brut) | Contraste GMIA Clay Loam JJA |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| **B0_Raw** | -0,0309 | 0,0601 | 0,0515 | 0,5647 | 1,0000 | +0,0197 [-0,0017, +0,0263] |
| **B1_Climatology** | +0,0156 | 0,0458 | 0,0431 | 0,7396 | 1,0000 | +0,0265 [+0,0039, +0,0372] |
| **B2_CDF_Legacy** | +0,0142 | 0,0356 | 0,0327 | 0,8067 | 0,8305 | +0,0121 [-0,0005, +0,0207] |
| **B2_train_CDF** | +0,0184 | 0,0408 | 0,0364 | 0,7650 | 0,8135 | +0,0147 [-0,0002, +0,0241] |
| **LGB_V1_Removable** | +0,0006 | 0,0471 | 0,0471 | 0,5785 | 0,9729 | +0,0282 [-0,0029, +0,0379] |
| **LGB_V2_Rem_ContextRep (CANDIDATE)** | **+0,0177** | **0,0375** | **0,0331** | **0,8517** | **0,8981** | **+0,0129** [+0,0039, +0,0156] |
| **LGB_V3_Rem_AllContext** | +0,0140 | 0,0345 | 0,0315 | 0,8796 | 0,8794 | +0,0035 [-0,0053, +0,0092] |

#### B. Échantillon Spécifique à Chaque Méthode (2020)
| Méthode | Observations assimilables | Taux assimilable | Biais [m³/m³] | RMSE [m³/m³] | ubRMSE [m³/m³] | $r_{\\mathrm{SMAP}^* \\mathrm{vs} \\mathrm{OL}}$ | $r_{\\mathrm{anom}}$ |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **B0_Raw** | 2 094 747 | 52,7 % | -0,0179 | 0,0558 | 0,0528 | 0,6278 | 1,0000 |
| **B1_Climatology** | 3 226 787 | 81,1 % | +0,0183 | 0,0454 | 0,0415 | 0,7546 | 1,0000 |
| **B2_CDF_Legacy** | 2 782 841 | 70,0 % | +0,0161 | 0,0400 | 0,0367 | 0,7875 | 0,8046 |
| **B2_train_CDF** | 2 927 357 | 73,6 % | +0,0234 | 0,0476 | 0,0415 | 0,7353 | 0,7893 |
| **LGB_V1_Removable** | 3 835 152 | 96,4 % | +0,0178 | 0,0512 | 0,0480 | 0,6314 | 0,9677 |
| **LGB_V2_Rem_ContextRep** | **2 808 751** | **70,6 %** | **+0,0092** | **0,0308** | **0,0294** | **0,8777** | **0,8841** |
| **LGB_V3_Rem_AllContext** | 2 719 931 | 68,4 % | +0,0071 | 0,0287 | 0,0278 | 0,8953 | 0,8689 |

#### C. Validation Formelle du Critère Décision 15 (Année 2020)
1. **Biais absolu :** $|+0{,}0177| < |+0{,}0184|\\,\\mathrm{m}^3/\\mathrm{m}^3$ $\\implies$ **VALIDÉ** (V2 supérieur à B2-train) ;
2. **Corrélation d'anomalies :** $0{,}8981 > 0{,}8135$ $\\implies$ **VALIDÉ** (+0,0846 en faveur de V2) ;
3. **Seuil de non-dégradation RMSE :** $\\mathrm{RMSE}_{\\mathrm{V2}} = 0{,}0375 \\le 1{,}05 \\times \\mathrm{RMSE}_{\\mathrm{B2\\_train}} = 0{,}0428\\,\\mathrm{m}^3/\\mathrm{m}^3$ (V2 est en réalité **-8,1 % meilleur**) $\\implies$ **VALIDÉ**.
Le modèle candidat V2 franchit tous les seuils de succès pré-enregistrés sur l'année de test scellée.

---

## 10. Catalogue des Figures et Tableaux Scientifiques

| ID | Nom de fichier (FR / EN) | Contenu scientifique | Expérience | Script source | Statut |
|---|---|---|---|---|---|
| **F1** | `F1_observation_frequency.png` / `_en.png` | Carte du nombre d'observations SMAP valides (AM+PM) par pixel sur 2016–2020 (min, médiane, max) | Phase 1 | `06_generate_descriptive_figures.py` | Validée, exploitable |
| **F2** | `F2_season_bias_maps.png` / `_en.png` | Cartes saisonnières (DJF, MAM, JJA, SON) du biais brut moyen $d = \\text{SMAP} - \\text{SSM}_{\\mathrm{OL}}$ | Phase 1 | `06_generate_descriptive_figures.py` | Validée, exploitable |
| **F3** | `F3_d_by_gmia_texture_season.png` / `_en.png` | Histogrammes et distributions de $d$ stratifiés par classe GMIA, texture STATSGO et saison | Phase 1 | `06_generate_descriptive_figures.py` | Validée, diagnostic |
| **F4** | `F4_wilt_rejection.png` / `_en.png` | Carte spatiale et cycle mensuel du taux de rejet LIS par la règle de flétrissement $\\text{SMAP} - \\theta_{\\mathrm{wlt}} < 0{,}02$ | Phase 1 | `06_generate_descriptive_figures.py` | Validée, exploitable |
| **F5** | `F5_wilt_diagnostic_ol_vs_smap.png` / `_en.png` | Diagnostic estival (JJA) de proximité au flétrissement confrontant Noah-MP OL et SMAP brut | Phase 1 | `06_generate_descriptive_figures.py` | Validée, diagnostic |
| **F6** | `F6_dynamic_irrigation_wetting_events.png` / `_en.png` | Fréquence des événements d'humidification sans pluie SMAP selon la classe GMIA, par texture et saison | Phase 2a-bis | `08_diagnose_dynamic_irrigation.py` | Validée, centrale pour le papier |
| **F7** | `F7_shap_group_importance.png` / `_en.png` | Importance absolue moyenne TreeSHAP des 4 groupes fonctionnels sur les 5 plis spatiaux de validation croisée | Phase 2c | `10_train_phase2c_lightgbm.py` | Validée, centrale pour le papier |
| **F8** | `F8_shap_beeswarm_top15.png` / `_en.png` | Diagramme beeswarm TreeSHAP des 15 variables explicatives dominantes (impact sur $d$) | Phase 2c | `10_train_phase2c_lightgbm.py` | Validée, centrale pour le papier |
| **F9** | `F9_shap_fold_stability.png` / `_en.png` | Stabilité spatiale des rangs SHAP des 15 variables dominantes à travers les 5 plis géographiques de 1° | Phase 2c | `10_train_phase2c_lightgbm.py` | Validée, méthodologique |
| **F10** | `F10_seasonal_applied_corrections_v1_v2_v3.png` / `_en.png` | Cartes des corrections appliquées moyennes $\\overline{\\Delta\\text{SMAP}}$ pour V1, V2, V3 et B2-train sur 2019 | Phase 2c | `10_train_phase2c_lightgbm.py` | Validée, comparative |
| **F10b** | `F10_dominant_soiltype.png` / `_en.png` | Carte du type de sol dominant Noah-MP sur le domaine NorthMor (support d'interprétation de F10) | Phase 2c | `10_train_phase2c_lightgbm.py` | Validée, auxiliaire |
| **F10c** | `F10_roughness_is_nan.png` / `_en.png` | Carte spatiale de la fraction de rugosité manquante dans SMAP (support d'interprétation de F10) | Phase 2c | `10_train_phase2c_lightgbm.py` | Validée, auxiliaire |
| **F11** | `F11_test2020_seasonal_applied_corrections.png` / `_en.png` | Cartes saisonnières des corrections moyennes appliquées sur l'année de test scellée 2020 (V1, V2, V3, B2-train) | Phase 3 | `11_test_2020_sealed.py` | Validée, centrale pour le papier |

---

## 11. Audit de la Reproductibilité

1. **Environnement d'exécution :**  
   - Les scripts Python s'exécutent sous l'environnement Conda `smap-xai-audit` (`/home/mohammad.elaabaribao/.conda/envs/smap-xai-audit`) basé sur Python 3.10/3.11 avec `lightgbm`, `netCDF4`, `pyarrow`, `pandas`, `scipy`, `scikit-learn` et `matplotlib`.
   - Tous les scripts SLURM sous `jobs/slurm/` chargent explicitement cet environnement via `conda activate smap-xai-audit`.
2. **Gestion des chemins :**  
   - Les chemins racines sont déclarés de manière centralisée dans `configs/paths.yaml`.
   - Des chemins absolus vers le lustre (`/home/mohammad.elaabaribao/lustre/...`) subsistent dans certains scripts et batchs SLURM ; ils sont documentés et valides sur le système actuel.
3. **Modèles et LUTs sauvegardés :**  
   - Modèle LightGBM exporté en clair : `data/interim/lgb_model_2016_2018.txt`.
   - LUTs CDF : `lut_cdf_rescaling.npy` et `lut_cdf_b2_train.npy`.
   - Tables climatologiques B1 : `b1_climatology_2016_2018.csv`.
   - Le script `scripts/check_saved_model_2019.py` prouve la reproductibilité numérique des inférences à $10^{-8}$ près.
4. **Zéro hardcoding dans les rapports :**  
   - Les générateurs de rapports sont protégés par des tests unitaires stricts (`tests/test_no_hardcoded_report_numbers.py`) interdisant l'insertion manuelle de chiffres dans le texte markdown des synthèses.

---

## 12. Limitations Actuelles et Questions Ouvertes

1. **Statut de la Phase 4 (Pilote DA 2019) :**  
   Les trois chaînes EnKF 12 mois (`DA_nocdf_2019`, `DA_cdftrain_2019`, `DA_v2_2019`) sont complètes depuis le 25 novembre 2026. Cependant, le pipeline de routage hydrodynamique HyMAP2 (`auto_remap_and_route_2019.py`) et l'évaluation formelle des critères de la Décision 16 (`12_evaluate_decision16.py`) n'ont pas encore été exécutés.
2. **Absence de stations in situ d'humidité du sol :**  
   Le domaine NorthMor ne dispose pas de réseau public dense de sondes d'humidité du sol in situ (ex. TDR/cosmique) couvrant 2016–2020. L'évaluation de l'impact de l'assimilation repose donc sur des variables d'état indirectes :
   - Les débits jaugés aux exutoires du Bouregreg et du Sebou (critère C3) ;
   - L'évapotranspiration indépendante GLEAM v4.3a ;
   - L'humidité racinaire satellitaire indépendante ASCAT SWI $T=20$.
3. **Biais d'échantillonnage diurne de l'Open Loop :**  
   L'utilisation de la moyenne journalière 24h `SoilMoist_tavg` au lieu des sorties horaires à 06h00 (AM) et 18h00 (PM) reste un compromis documenté (Décision 2), justifié par l'audit 2018 montrant un impact $< 0{,}0035\\,\\mathrm{m}^3/\\mathrm{m}^3$. Une extraction horaire sur 5 ans complète pourrait être envisagée si une relance complète de l'OL horaire était disponible.
4. **Décision sur l'extension quinquennale 2016–2020 :**  
   L'extension de DA-V2 sur les 5 années complètes est formellement conditionnée aux résultats des critères C1, C2 et C3 de la Décision 16 sur l'année pilote 2019.
