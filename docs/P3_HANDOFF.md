# P3 — Document de Transmission Autonome du Projet (P3_HANDOFF)

**Date :** 26 novembre 2026  
**Dépôt :** `/home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling`  
**Projet :** SMAP Attributable Rescaling (SAR) — Papier 3 (P3)  
**Auteur :** Mohammad El Aabaribaoune (`@um6p`)  
**Public cible :** Chercheur, ingénieur ou collaborateur prenant en main ou évaluant le projet P3.

---

## 1. Vue d'Ensemble et Question Scientifique

### 1.1 Le Problème Fondamental
L'assimilation de données satellitaires d'humidité du sol (SMAP L-band radiomètre, 0–5 cm) dans les modèles de surface continentale (ici **Noah-MP 4.0.1** sous le cadre **NASA LIS 7.5**) nécessite une étape préalable de remise à l'échelle (*rescaling*) pour corriger les écarts systématiques entre l'observation et la climatologie du modèle.

La méthode universellement employée depuis deux décennies est le **CDF matching** (appariement de fonctions de distribution cumulative). Bien qu'efficace pour aligner les moyennes et variances empiriques locales, le CDF matching souffre de défauts majeurs identifiés dans la littérature et confirmés dans ce projet :
1. **Écrasement aveugle des signaux réels non modélisés :** Si un signal physique réel est détecté par le satellite mais absent de la physique du modèle (ex. l'**irrigation agricole** en Afrique du Nord dans une simulation sans module d'irrigation `noirr`), le CDF matching le projette sur la climatologie sèche du modèle et l'élimine purement et simplement.
2. **Ignorance des causes environnementales :** Le biais est traité comme un décalage purement statistique, sans tenir compte de la rugosité de surface, du type de végétation, de la texture du sol, de la topographie ou des incertitudes de forçage pluviométrique.
3. **Censure artificielle aux bornes physiques :** En climat semi-aride, le CDF matching projette une part massive d'observations sous le point de flétrissement du sol ($\\theta_{\\mathrm{wlt}}$), entraînant le rejet par LIS de près de la moitié des données satellitaires.
4. **Fuite temporelle (*data leakage*) :** En pratique opérationnelle ou dans les publications antérieures, les CDF sont fréquemment calculées sur l'ensemble de la période d'étude (y compris les années d'évaluation et de test), faussant la validation hors échantillon.

### 1.2 La Solution Apportée par P3 (SAR)
Le projet **SAR** (*SMAP Attributable Rescaling*) développe une correction supervisée conditionnelle fondée sur le **Machine Learning** et l'**intelligence artificielle explicable (XAI)** :
- Un modèle de gradient boosting (**LightGBM**) apprend à prédire l'écart signé $d = \\text{SMAP} - \\text{SSM}_{\\mathrm{OL}}$ à partir de 66 caractéristiques géophysiques et radiométriques.
- La théorie des jeux coopératifs (**TreeSHAP exact**) décompose cette prédiction en contributions additives attribuées à chaque variable.
- Seules les composantes de biais systématiques et d'artefacts instrumentaux (`removable`) et de contexte d'état (`context_representation`) sont soustraites de SMAP.
- Les signaux physiques réels (notamment la fraction d'irrigation GMIA et les écarts pluviométriques) sont **strictement conservés** dans l'observation avant son injection dans le filtre d'assimilation EnKF de LIS.

---


### 1.3 Précisions Méthodologiques, Physiques et Numériques (Garde-fous)
Les principes méthodologiques suivants régissent l'interprétation des données et résultats de P3 :
- **Forçages atmosphériques réels :** Les simulations LIS utilisent **MERRA2** (forçage atmosphérique principal au niveau de surface le plus bas, correction topographique lapse-rate) combiné à **GPM IMERG** (précipitations en superposition/overlay).
- **Ensemble EnKF :** Les simulations d'assimilation tournent avec **20 membres d'ensemble** par maille (Number of ensembles per tile: 20), et non 12.
- **Convention de signe :** L'écart est rigoureusement défini par  = \text{SMAP} - \text{SSM}_{\mathrm{OL}}$ sur la couche superficielle (0–10 cm).  > 0$ signifie que SMAP est plus humide que la simulation Noah-MP OL.
- **Période du CDF historique :** La climatologie CDF de référence (B2-train) a été calculée sur la fenêtre **du 2016-01-01 au 2019-01-01** (strictement les 3 années 2016–2018), excluant 2019 et 2020.
- **Attribution statistique vs Causalité physique :** TreeSHAP quantifie des **attributions statistiques additives** de prédiction. Il ne prouve pas une causalité physique directe des sources d'erreur.
- **Signification des groupes de variables :** Les groupes removable, retained, etc. sont des **choix d'ingénierie méthodologique**, non des frontières causales absolues.
- **Fraction d'irrigation FAO GMIA :** GMIA quantifie les **surfaces équipées pour l'irrigation**, et non les volumes réels d'eau apportés. Les contrastes saisonniers traduisent une corrélation spatiale, non une mesure directe de l'arrosage effectif.
- **Admissibilité QC vs Exactitude physique :** Une observation corrigée ($) satisfaisant ^* \ge \theta_{\mathrm{wlt}} + 0{,}02$ est **admissible à l'assimilation** dans Noah-MP, ce qui ne garantit pas son exactitude physique intrinsèque.
- **Signification de la RMSE vs Noah-MP :** Elle mesure la **compatibilité observation–modèle**, non une validation indépendante.
- **Statut de 2016–2018 :** Période d'entraînement supervisé, ne constituant pas une validation temporelle indépendante.
- **Grille 9 km vs Résolution effective :** La grille EASE-Grid 2.0 (9 km) est une grille d'échantillonnage Backus-Gilbert (posting), la résolution spatiale native du radiomètre SMAP étant de ~33–36 km.

## 2. Évolutions Méthodologiques Majeures

Le projet a franchi plusieurs jalons décisifs documentés dans `docs/decisions.md` :

```
[CDF matching classique]
        │
        ▼
[Phase 2a : Benchmarks B0, B1, B2] ──► Découverte de la fuite temporelle de B2 legacy (2016-2021)
        │
        ▼
[Phase 2a-bis : Diagnostic Irrigation] ──► Preuve d'un signal dynamique estival dans SMAP (DiD & régression)
        │
        ▼
[Phase 2b : Premier modèle Random Forest] ──► Preuve de concept XAI, mais limité par Saabas et N=20 obs/px
        │
        ▼
[Phase 2c : LightGBM + TreeSHAP exact] ──► N=100 obs/px, additivité exacte <= 10^-15, B2-train propre
        │
        ▼
[Décision 15 : Méthode candidate V2 figée] ──► Retrait (removable + context_rep + phi_0), retained préservé
        │
        ▼
[Phase 3 : Test scellé sur l'année 2020] ──► Succès complet : V2 bat B2-train sur biais, RMSE et r_anom
        │
        ▼
[Phase 4 : Pilote DA 2019 (LIS EnKF)] ──► 3 chaînes EnKF 12 mois achevées le 25 nov 2026
```

---

## 3. La Méthode Actuellement Retenue (Variante V2)

### 3.1 Formulation Mathématique Exacte
Pour chaque pixel $p$ et chaque passage orbital $t \\in \\{\\text{AM}, \\text{PM}\\}$, l'observation corrigée $V_2$ est définie par :
$$\\mathrm{SMAP}^*_{\\mathrm{V2}}(p, t) = \\mathrm{SMAP}(p, t) - \\left( \\sum_{j \\in \\mathrm{removable}} \\phi_j(p, t) + \\sum_{k \\in \\mathrm{context\\_rep}} \\phi_k(p, t) + \\phi_0 \\right)$$

suivie d'un bornage physique strict :
$$\\mathrm{SMAP}^*_{\\mathrm{V2}} \\leftarrow \\max(0{,}01, \\min(1{,}00, \\mathrm{SMAP}^*_{\\mathrm{V2}}))$$

### 3.2 Partitionnement Fonctionnel des 66 Prédicteurs
1. **Composantes soustraites ($\\Phi_{\\mathrm{removable}} + \\phi_0$) :**
   - $\\phi_0 = -0{,}043058\\,\\mathrm{m}^3/\\mathrm{m}^3$ : Intercept inconditionnel global capturant le biais sec structurel de SMAP face à Noah-MP.
   - **47 prédicteurs amovibles :** Altitude SRTM, pente topographique continue, `SLOPETYPE`, 16 fractions texturales STATSGO, 20 fractions MODIS-IGBP, rugosité SMAP, corps d'eau statique, température de surface, VOD, VWC, drapeau de surface, orbite AM/PM.
2. **Composante de contexte de surface soustraite ($\\Phi_{\\mathrm{context\\_rep}}$) :**
   - **4 prédicteurs :** Harmoniques saisonnières $\\sin(2\\pi \\cdot \\mathrm{DOY}/365{,}25)$ et $\\cos(2\\pi \\cdot \\mathrm{DOY}/365{,}25)$, humidité superficielle OL à J-1 ($\\mathrm{SSM}_{t-1}$) et humidité relative au flétrissement à J-1.
3. **Composantes rigoureusement CONSERVÉES (Non soustraites) :**
   - **Signal d'irrigation :** Fraction équipée pour l'irrigation FAO GMIA v5 (`irrigfrac_gmia`).
   - **Forçages pluviométriques :** Pluie journalière MSWEP v2.8, écart IMERG–MSWEP, cumuls pluviométriques antécédents à J-1, J-3, J-7, et nombre de jours consécutifs sans pluie.
4. **Composantes de processus non soustraites (`context_process`) :**
   - Les flux et couches profondes à J-1 (humidité couches 2 à 4, humidité racinaire, évapotranspiration, ruissellement, drainage profond, LAI) ne sont PAS retirés de l'observation afin de ne pas contaminer la mesure par la dynamique interne de Noah-MP.

---

## 4. Tableau de Bord des Expériences

| Expérience | Statut Réel | Données / Période | Livrable / Sortie de référence |
|---|:---:|---|---|
| **Phase 1 : Data Contract & Tables Parquet** | **COMPLETED** | 2016–2020 (20 091 609 lignes) | `data/processed/modeling_table/` (5 fichiers parquet) |
| **Phase 1 : Audit QC LIS DAOBS** | **COMPLETED** | 122 fichiers DAOBS | `reports/phase1_synthesis_report.md` |
| **Phase 2a : Benchmarks (B0, B1, B2)** | **COMPLETED** | Année 2019 | `reports/phase2a_baselines_report.md` |
| **Phase 2a-bis : Diagnostic Irrigation** | **COMPLETED** | 2016–2019 (13,8 M paires) | `reports/phase2a_irrigation_diagnostic_report.md` |
| **Phase 2b : Modèle Random Forest** | **COMPLETED** | 2016–2018 train, 2019 val | `reports/phase2b_rf_report.md` (supplanté par LGBM) |
| **Phase 2c : LightGBM & TreeSHAP exact** | **COMPLETED** | 2016–2018 train, 2019 val | `reports/phase2c_lgb_report.md`, `data/interim/lgb_model_2016_2018.txt` |
| **Phase 2c : Reconstruction B2-train LDT** | **COMPLETED** | 2016-01-01 au 2019-01-01 | `experiments/ldt_b2_train/OUTPUT_model/` et `OUTPUT_obs/` |
| **Phase 3 : Évaluation Scellée 2020** | **COMPLETED** | Année 2020 scellée | `reports/phase3_test2020_report.md`, `docs/test2020_execution_log.md` |
| **Phase 4 : Fichiers SMAP V2 9 km** | **COMPLETED** | 332 fichiers journaliers 2019 | `experiments/da_v2/obs/2019.*/*.h5`, `reports/check_da_v2_obs_2019.md` |
| **Phase 4 : Spin-up d'ensemble 2018Q4** | **COMPLETED** | 2018-10-01 au 2019-01-01 | `experiments/da_v2/restarts/` |
| **Phase 4 : Runs DA 2019 (12 mois x 3)** | **COMPLETED** | Année 2019 complète | `experiments/da_v2/{DA_nocdf,DA_cdftrain,DA_v2}_2019/output/` |
| **Phase 4 : Contrôle conformité DAOBS** | **COMPLETED** | Janvier 2019 (100% conformes) | `reports/check_obs_source_2019.csv` |
| **Phase 4 : Routage hydrodynamique HyMAP2** | **PLANNED** | Année 2019 (3 chaînes) | Script prêt : `jobs/run_auto_remap_and_route_2019.sh` |
| **Phase 4 : Évaluation Décision 16 (C1/C2/C3)** | **PLANNED** | Année 2019 | Script prêt : `scripts/12_evaluate_decision16.py` |
| **Phase 4 : Extension quinquennale 2016–2020** | **PLANNED** | 2016–2020 complet | Conditionnée à la qualification de Décision 16 |

---

## 5. Synthèse des Principaux Résultats Scientifiques

### 5.1 Supériorité de V2 face au CDF matching propre (B2-train)
Sur l'échantillon commun aux références (1,55 million d'observations sur l'année de test scellée 2020) :
- **Précision globale (RMSE) :** $V_2$ réduit la RMSE de **-8,1 %** par rapport à B2-train ($0{,}0375$ vs $0{,}0408\,\mathrm{m}^3/\mathrm{m}^3$) ;
- **Préservation de la dynamique temporelle ($r_{\mathrm{anom}}$) :** $V_2$ surpasse B2-train de **+0,0846** ($0{,}8981$ vs $0{,}8135$), démontrant que la correction attribuable préserve fidèlement les fluctuations hydrologiques réelles détectées par le satellite ;
- **Biais résiduel :** Biais absolu plus faible pour $V_2$ ($+0{,}0177$ vs $+0{,}0184\,\mathrm{m}^3/\mathrm{m}^3$) ;
- **Taux d'observations assimilables :** $V_2$ permet d'assimiler **70,6 % à 77,8 %** des observations du domaine (contre 52 % pour SMAP brut sans correction).

### 5.2 Préservation du Signal d'Irrigation
Alors que B2-train et le CDF matching standard atténuent drastiquement les contrastes estivaux entre zones irriguées et naturelles, le modèle $V_2$ préserve un contraste dynamique positif et interprétable en Clay Loam en été (+0,0129 m³/m³ sur 2020), corroborant le diagnostic d'humidification sans pluie (DiD positive de $+1{,}069\,\%$, régression continue $eta = +5{,}318\,\%$/GMIA).

---

## 6. Chemins des Fichiers et Ressources Clés

### 6.1 Documentation et Contrats
- Registre formel des décisions : [`docs/decisions.md`](file:///home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling/docs/decisions.md)
- Contrat de données Parquet : [`docs/data_contract.md`](file:///home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling/docs/data_contract.md)
- Traçabilité du test 2020 : [`docs/test2020_execution_log.md`](file:///home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling/docs/test2020_execution_log.md)
- Protocole d'évaluation Phase 4 : [`docs/phase4_eval_inventory.md`](file:///home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling/docs/phase4_eval_inventory.md)
- Conception technique du pilote DA : [`docs/phase4_da_v2_design.md`](file:///home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling/docs/phase4_da_v2_design.md)

### 6.2 Scripts Canoniques
- Entraînement LightGBM & TreeSHAP exact : [`scripts/10_train_phase2c_lightgbm.py`](file:///home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling/scripts/10_train_phase2c_lightgbm.py)
- Inférence scellée 2020 : [`scripts/11_test_2020_sealed.py`](file:///home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling/scripts/11_test_2020_sealed.py)
- Préparation des HDF5 9 km V2 : [`scripts/prepare_da_v2_obs_2019.py`](file:///home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling/scripts/prepare_da_v2_obs_2019.py)
- Contrôle de perte 9 km : [`scripts/check_da_v2_9km_2019.py`](file:///home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling/scripts/check_da_v2_9km_2019.py)
- Évaluation formelle Décision 16 : [`scripts/12_evaluate_decision16.py`](file:///home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling/scripts/12_evaluate_decision16.py)
- Orchestration routage 2019 : [`scripts/auto_remap_and_route_2019.py`](file:///home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling/scripts/auto_remap_and_route_2019.py)

### 6.3 Modèles et Données
- Modèle LightGBM exporté : `data/interim/lgb_model_2016_2018.txt`
- Tables Parquet annuelles : `data/processed/modeling_table/sar_modeling_table_{2016..2020}.parquet`
- Fichiers SMAP V2 9 km générés : `experiments/da_v2/obs/2019.*/*.h5`
- Sorties EnKF 2019 des 3 chaînes : `experiments/da_v2/{DA_nocdf,DA_cdftrain,DA_v2}_2019/output/`

---

## 7. État de Préparation pour un Article Scientifique

Le projet P3 présente un degré de maturité exceptionnellement élevé pour la publication :
- **Rigueur méthodologique :** Aucune fuite temporelle, respect scrupuleux du scellement de 2020, modèle sauvegardé traçable à $10^{-8}$.
- **Matériel graphique de publication :** 11 figures complètes (F1 à F11), toutes générées en versions bilingues français et anglais (`figures/evaluation/en/` et `figures/descriptive/en/`).
- **Absence de hardcoding :** Rapports de métriques et résultats testés unitairement (`tests/test_no_hardcoded_report_numbers.py`).
- **Ce qui reste à faire avant soumission :**
  1. Exécuter le job de routage HyMAP2 2019 (`jobs/run_auto_remap_and_route_2019.sh`) ;
  2. Lancer le script d'évaluation de la Décision 16 (`scripts/12_evaluate_decision16.py`) pour qualifier formellement le pilote 2019 selon les critères pré-enregistrés C1, C2 et C3 ;
  3. Si C1, C2 et C3 sont validés, lancer l'extension quinquennale 2016–2020 dans LIS.
