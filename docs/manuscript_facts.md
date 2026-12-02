# Bloc 8 — Faits vérifiés pour le manuscrit (`manuscript_facts.md`)

Inventaire factuel en lecture seule ; chaque entrée cite son fichier source et ses lignes (ou indique explicitement `non trouvé`).

---

## 1. Produit SMAP (`SPL3SMP_E`), version et DOI
- **Nom court / Désignation** : `SPL3SMP_E` (`SMAPShortName = L3_SM_P_E`), *SMAP Enhanced L3 Radiometer Global and North Polar Grid Daily 9 km EASE-Grid Soil Moisture*.
  - Source : attributs HDF5 de `NoahMP_Morocco/data/observations/SMAP_SPL3SMP_E/2015.03.31/SMAP_L3_SM_P_E_20150331_R19240_001.h5` (`Metadata/DatasetIdentification@shortName`, `Metadata/SeriesIdentification@longName`).
- **Version / Composite Release ID** : `R19` (fichiers `R19240_001`, date de création `2024-09-23` pour le fichier 2015-03-31).
  - Source : `Metadata/DatasetIdentification@fileName`, `experiments/da_v2/ENS_OL_2019/generated/configs/lis_ENS_OL_2019_2019-01.config:83-86` (`SMAP(NASA) soil moisture data designation: SPL3SMP_E`, `Composite Release ID: "R19"`).
- **DOI** : `doi:10.5067/M20OXIZHY3RJ`.
  - Source : `Metadata/SeriesIdentification@identifier_product_DOI` dans `NoahMP_Morocco/data/observations/SMAP_SPL3SMP_E/2015.03.31/SMAP_L3_SM_P_E_20150331_R19240_001.h5`.

---

## 2. Sources des données statiques (relief, texture, occupation du sol) dans LDT
- **Fichier domaine LIS utilisé** : `NoahMP_Morocco/data/lis_input/lis_input_NorthMor_5km.nc` (créé le `2026-06-13T19:23:59.358`, grille `121 × 181`, `0.05°`, `[30.00°N..36.00°N, -10.00°E..-1.00°E]`, `16 030` points terre).
  - Fichier `ldt.config` original ayant généré `lis_input_NorthMor_5km.nc` : **`non trouvé`** dans `NoahMP_Morocco/`.
- **Attributs globaux gravés dans `NoahMP_Morocco/data/lis_input/lis_input_NorthMor_5km.nc`** :
  - Projection : `EQUIDISTANT CYLINDRICAL` (`DX = 0.05`, `DY = 0.05`).
  - Occupation du sol et masque terre : `LANDCOVER_SCHEME = IGBPNCEP`, `NUMBER_LANDCATS = 20`, `LANDMASK_SOURCE = MODIS_Native`.
  - Texture du sol : `SOILTEXT_SCHEME = STATSGO`, `NUMBER_SOILTYPES = 19`.
  - Classes de pente : `NUMBER_SLOPETYPES = 9`.
  - Verdure / Albédo : `GREENNESS_DATA_INTERVAL = monthly`, `ALBEDO_DATA_INTERVAL = monthly`.
- **Fichiers sources référencés dans les configurations LDT de P1** (`NoahMP_Morocco/experiments/NorthMor/matrix_2016_2020/CDF/ldt.config.cdf.model.NorthMor:36-136`) :
  - Occupation du sol : `MODIS_Native` / `IGBPNCEP`, `data/land_params/noah_2dparms/igbp.bin` (l. 36–38).
  - Texture du sol : `data/land_params/noah_2dparms/topsoil30snew` (l. 61).
  - Relief (altitude, pente, orientation) : `data/land_params/topo_parms/SRTM/SRTM30/raw_wgtopo30antarc` (l. 73, 80, 87).
  - Albédo / Albédo neige max : `data/land_params/noah_2dparms/albedo`, `maximum_snow_albedo.hdf` (l. 97, 106).
  - Fraction de végétation verte : `NCEP_Native`, `data/land_params/noah_2dparms/gfrac` (l. 113–118).
  - Température profonde : `data/land_params/noah_2dparms/SOILTEMP.60` (l. 130).
- **Fraction irriguée** : FAO GMIA v5 (`docs/decisions.md:83-92`, Décision 8).

---

## 3. Paramètres et options physiques Noah-MP 4.0.1
Source : `experiments/da_v2/ENS_OL_2019/generated/configs/lis_ENS_OL_2019_2019-01.config:9-19,103-146` et `NoahMP_Morocco/experiments/NorthMor/SPINUP/SPINUP_OPL/README.md:42-60` :
- **Modèle et pas de temps** : `Noah-MP.4.0.1`, pas de temps `15mn` (l. 9, 103), sorties journalières `1da` (l. 8).
- **Forçages météorologiques** : `MERRA2` (niveau le plus bas `1`, précipitations corrigées `1`, correction topographique `lapse-rate`) recouvert (`overlay`) par `GPM IMERG` `V07B` `final` (interpolation spatiale `bilinear`, temporelle `linear`) (l. 12–19, 192–198).
- **Discrétisation verticale** : 4 couches de sol d'épaisseurs `0.1`, `0.3`, `0.6`, `1.0` m (total `2.0` m) ; 3 couches de neige (l. 111–113).
- **Tables de paramètres** : `VEGPARM.TBL`, `SOILPARM.TBL`, `GENPARM.TBL`, `MPTABLE.TBL` dans `./data/land_params/noahmp401_parms/` (l. 107–110).
- **Schémas physiques** :
  - Ruissellement et nappe : `1` (SIMGM, l. 115).
  - Végétation dynamique : `2` (phénologie dynamique / LAI en ligne, l. 116).
  - Résistance stomatique : `1` (Ball-Berry, l. 117) ; facteur d'humidité du sol : `1` (l. 125).
  - Transfert radiatif canopée : `1` (modified two-stream, l. 118).
  - Traînée de surface : `1` (Monin-Obukhov, l. 119).
  - Albédo de neige : `1` (BATS, l. 120) ; partition pluie/neige : `1` (Jordan 1991, l. 121).
  - Condition limite inférieure thermique du sol : `2` (diffusion thermique, l. 122).
  - Modèle de culture / irrigation : `crop model option: 0`, `Irrigation scheme: "none"` (l. 100, 123).
  - Eau liquide surfondue : `1` ; perméabilité sol gelé : `1` ; schéma temporel neige/sol : `1` ; glacier : `1` ; résistance de surface : `1` ; configuration sol : `1` ; pédotransfert : `1` ; physique urbaine : `0` ; hauteur de référence T/q : `6.0` m (l. 126–134).

---

## 4. Durée du spin-up P1 (et pré-conditionnement P3)
Sources : `NoahMP_Morocco/experiments/NorthMor/SPINUP/README.md:15-99` et `SPINUP_OPL/README.md:9-22` :
1. **`SPINUP_OPL` (étape 1, déterministe 1 membre)** : **11 années calendaires** (`2005-01-01 00:00:00` à `2016-01-01 00:00:00`, 4 017 jours continus depuis coldstart `2005-01-01` avec `SMC = 0.20`, `WA = 4900 mm`, `WT = 2.5 m`). Fournit le restart `2016-01-01` pour `OPL_noirr_2016_2020` et le restart `2015-01-01` pour l'expansion d'ensemble.
2. **`ENS_OPL_2015` (étape 2, ensemble 20 membres sans DA)** : **3 mois** pour le spin-up des perturbations avant DA (`2015-01-01` à `2015-04-01`, après réplication 20× via `expand_restart.py`), prolongé jusqu'au `2016-01-01` comme témoin d'ensemble.
3. **`SPINUP_DA` (étape 3, ensemble 20 membres avec EnKF SMAP NoCDF)** : **9 mois** (`2015-04-01` à `2016-01-01`), fournissant les restarts de surface et de perturbations au `2016-01-01` pour les runs DA P1 2016–2020.
4. **Pilote P3 2019 (`ENS_OL_2018Q4`)** : **3 mois** (`2018-10-01` à `2019-01-01`, 20 membres sans DA, initialisé depuis `OL_p1` 2018-10-01) fournissant le restart commun `LIS_RST_NOAHMP401_201901010000.d01.nc` pour `ENS_OL_2019` et les 3 runs DA 2019 (commit `6a540d3`, job `8393307`).

---

## 5. Période exacte des CDF historiques (`B2_CDF_Legacy`) vs `B2-train`
- **`B2_CDF_Legacy` (P1)** : **`2016-01-01 00:00:00` à `2021-01-01 00:00:00`** (5 années complètes 2016–2020, 60 mois, résolution temporelle `monthly` = 12 CDF mensuelles, `100` bins, seuil minimal `20` observations).
  - Sources : `NoahMP_Morocco/experiments/NorthMor/matrix_2016_2020/CDF/ldt.config.cdf.model.NorthMor:147-181`, `ldt.config.cdf.obs.NorthMor:147-171`, `README.md:5-9`, et attributs NetCDF de `data/raw_copied/noahmp_model_cdf_NorthMor.nc` et `smap_obs_cdf_NorthMor.nc` (`history = 2026-10-25`, `temporal_resolution_CDF = 12`).
- **`B2-train` (P3, Décision 14)** : **`2016-01-01 00:00:00` à `2019-01-01 00:00:00`** (3 années 2016–2018 uniquement, éliminant toute fuite sur 2019 et 2020).
  - Source : `docs/decisions.md:158-160`, `experiments/ldt_b2_train/`.

---

## 6. Construction des 5 blocs spatiaux (`spatial_fold`)
Sources : `configs/splits.yaml:28-32`, `configs/balanced_block_mapping.csv:1-64`, `scripts/05_assemble_modeling_tables.py:12,48-51,207` :
- **Maille élémentaire** : blocs géographiques de **`1.0° × 1.0°`** ancrés sur des bornes entières `(floor(lat), floor(lon))` (identifiant `spatial_block_id = "{floor_lat}_{floor_lon}"`).
- **Affectation aux 5 plis (`spatial_fold` 0 à 4)** : affectation déterministe équilibrée en poids géométrique (`block_weight`, fonction du nombre de mailles Noah-MP et GLEAM par bloc), lue depuis `configs/balanced_block_mapping.csv` (63 blocs définis dans la table, dont **50 blocs terre actifs** présents dans les tables de modélisation 2019–2020, vérifié dans `reports/phase5_bootstrap.csv`).
- **Règles anti-fuite** : découpage aléatoire pixel×jour interdit ; découpage fondé sur la cible interdit (`configs/splits.yaml:35-36`).

---

## 7. Lacunes temporelles SMAP (`SPL3SMP_E`) sur 2016–2020
Inventaire exhaustif des fichiers journaliers `NoahMP_Morocco/data/observations/SMAP_SPL3SMP_E/YYYY.MM.DD/SMAP_L3_SM_P_E_*.h5` du `2016-01-01` au `2020-12-31` (1 827 jours calendaires) :

| Année | Jours présents | Jours calendaires | Jours manquants | Dates manquantes |
|---:|---:|---:|---:|---|
| 2016 | 364 | 366 | 2 | `2016-05-01`, `2016-09-27` |
| 2017 | 365 | 365 | 0 | aucune |
| 2018 | 365 | 365 | 0 | aucune |
| 2019 | 332 | 365 | 33 | `2019-06-20` au `2019-07-22` (33 jours consécutifs, interruption *safe-mode* SMAP) |
| 2020 | 366 | 366 | 0 | aucune |
| **Total 2016–2020** | **1 792** | **1 827** | **35** | — |

---

## 8. Position des 3 stations du Bouregreg par rapport aux barrages (strictement d'après la documentation P1)
Sources : `NoahMP_Morocco/experiments/NorthMor/routing/checks/05_evaluation_debits_historiques.md:63-95,126-130`, `NoahMP_Morocco/experiments/NorthMor/routing/docs/Hymap_troubleshooting.txt:970-980`, `NoahMP_Morocco/paper1/REPORT_NIGHT_3.md:70`, `NoahMP_Morocco/experiments/NorthMor/routing/stations/hymap_stations_pairing.csv:2-5` :
- **Remarque générale P1** : `Hymap_troubleshooting.txt:973-974` indique qu'aucune métadonnée de barrage ou de régulation ne figure dans les fichiers hydrométriques bruts d'origine.
- **`b_l_chafia` (Lalla Chafia, Oued Bouregreg, IRE `963/21`, `A_sim = 3 341.60 km²`, `A_grarea = 3 333.35 km²`)** :
  - Documenté dans `05_evaluation_debits_historiques.md:93` : *« Lalla Chafia se situe à l'amont immédiat de la retenue du barrage Sidi Mohamed Ben Abdellah (SMBA) ; de potentielles influences de remous ou de tarage de crue peuvent affecter les très hauts débits. »*
  - Précision d'aire (`REPORT_NIGHT_3.md:70`) : la surface de 3 333,35 km² correspond au bassin amont contrôlé à la station Lalla Chafia (et non au bassin global jusqu'à la retenue SMBA / embouchure).
- **`b_s_jabeur` (Sidi Jabeur, Oued Grou, IRE `964/21`, `A_sim = 3 138.52 km²`, `A_grarea = 3 130.55 km²`)** :
  - Position vis-à-vis d'un barrage : **`non trouvé`** dans la documentation P1.
  - Régime documenté (`05_evaluation_debits_historiques.md:94`) : *« régime naturel intermittent méditerranéen marqué (310 jours à débit strictement nul Q_obs = 0 sur 2016–2020) »*.
- **`b_a_loudah` (Ain Loudah, Oued Korifla, IRE `2673/20`, `A_sim = 697.55 km²`, `A_grarea = 695.85 km²`)** :
  - Position vis-à-vis d'un barrage : **`non trouvé`** dans la documentation P1.
  - Anomalie critique documentée (`05_evaluation_debits_historiques.md:78-89`) : la chronique observée 2016–2020 de `b_a_loudah` est identique au bit près (`max diff = 0.0 m³/s`, 1 827/1 827 jours, étiquette `flag = 'doublon_suspect'`) à celle de `b_s_cherif` (S.M. Cherif, Oued Mechraa).

---

## 9. Chronologie réelle des Décisions 12 à 16 (commits git vs dates de démarrage SLURM `sacct`)
Sources : `git log --format="%h | %ai | %s"` et `sacct -u $USER --starttime=2026-11-23 --endtime=2026-12-01` (fuseau `+01:00`) :

| Décision / Jalon | Commit git | Horodatage commit | Job SLURM associé | Horodatage démarrage SLURM | Écart / Observation factuelle |
|---|---|---|---|---|---|
| **Décisions 12, 13, 14** (LightGBM, V1/V2/V3, B2-train) | `3eb5b23` | `2026-11-23 13:57:31` | `8371568` / `8371705` / `8372227` (`sar_phase2c_lgb`) | `2026-11-23 18:18:50` / `18:22:50` / `18:40:50` | Commits initiaux `3eb5b23`, `02549bc` (`15:48:29`), `97e51c6` (`16:43:43`) antérieurs au run SLURM final `8372227` (`18:40:50`–`18:45:20`), committé en `e4dfad6` (`18:48:39`). |
| **Décision 15** (ratification avant test scellé 2020) | `c5c2318` | `2026-11-23 19:27:49` | `8373104` (`sar_phase3_2020`, 12m27s ; précédé de `8372828`/`8372891`/`8372947` dès `19:03:50`) | `2026-11-23 19:13:51` | **Écart horaire constaté** : le job `8373104` a démarré `19:13:51` et s'est achevé vers `19:26:18`, soit ~14 min **avant** l'horodatage du commit `c5c2318` (`19:27:49`, suivi de `eadd1d1` à `19:28:04`). La proposition de la méthode candidate V2 existait dans `e4dfad6` (`18:48:39`), mais le commit formel de ratification `c5c2318` a été enregistré après l'exécution SLURM de `8373104`. |
| **Décision 16** (proposition et ratification du protocole pilote DA 2019) | `356774d` (prop.) / `6b8ebc3` (ratif.) | `2026-11-24 12:51:51` / `2026-11-24 13:19:49` | 1er essai invalidé : `8396509–8396511` (`2019-01`) ; relance isolée valide : `8398447–8398450` (`2019-01`) à `2019-12` ; routage HyMAP : `8458491–8458493` ; évaluation finale : `8460480` (`eval_d16`) et `8460605` (`fig_da16`) | 1er essai : `2026-11-24 12:39:43` ; relance valide : `2026-11-24 18:26:40` ; HyMAP : `2026-11-29 16:59:16` ; `eval_d16` : `2026-11-30 00:10:04` ; `fig_da16` : `2026-11-30 00:35:53` | Le 1er essai (`12:39:43`, ultérieurement invalidé par le bug `SMAP_filelist.dat`) a démarré avant `6b8ebc3` (`13:19:49`) et s'achevait vers `14:12`. La chaîne de production valide isolée (`8398447–8398450`, `18:26:40`), le routage HyMAP (`2026-11-29 16:59:16`), l'amendement `5f17350` (`2026-11-30 00:01:45`), l'évaluation finale `8460480` (`00:10:04`) et `fig_da16` `8460605` (`00:35:53`, committé `32d1857` à `00:39:09`) sont tous postérieurs à la ratification `6b8ebc3`. |
| **Décision 16 — post hoc C3 (`ENS_OL_2019`)** | `3f2e1e0` | `2026-11-30 00:51:42` | `8463329` (`ENS_OL_2019` janv.) à `8464267` (HyMAP) ; `8472854` (éval.) | `2026-11-30` (post `3f2e1e0`) / `2026-12-02` | Pré-enregistré avant les calculs. |
| **Analyses complémentaires version courte (XGBoost H4, `V2_sansEtat`)** | `25ff67b` / `5e8ae2f` | `2026-11-30 14:32:23` / `14:55:32` | `8464268`, `8464662`, `8464663`, `8472853` | Post `25ff67b` (`2026-11-30` / `2026-12-02`) | Pré-enregistré avant les calculs (avec note de déviation `30efa6f` puis correction `de467bb`). |
| **Eau réellement appliquée (E2a) & Phase 5 (Blocs 1b–6)** | `4a90f6f` / `a3fe4a8` | `2026-12-02 00:25:34` / `2026-12-02 00:50:37` | `8473088`, `8473157`, `8473162`, `8473176–8475031` | Tous postérieurs à `4a90f6f` / `a3fe4a8` | Pré-enregistré avant tous les calculs. |
