# Bloc D — Faits vérifiés complémentaires (`manuscript_facts_v2.md`)

Inventaire factuel produit sans modification de `docs/manuscript_facts.md` ni de `NoahMP_Morocco/`. Chaque entrée cite les fichiers sources et numéros de lignes exacts (code Fortran, configurations, scripts Python ou tables CSV). Toute information absente des sources est marquée `non trouvé`.

Tables extraites sous SLURM (job `8476660`, `logs/bloc_d_facts_8476660.log`, script `scripts/31_extract_manuscript_facts_v2_tables.py`) :
- `reports/phase5_facts_v2_prep_counts_2016_2020.csv`
- `reports/phase5_facts_v2_b2train_cdf_summary.csv`
- `reports/phase5_facts_v2_hyperparams.csv`

---

## 1. SMAP : flags de qualité (LIS et scripts P3) et dénominateurs du QC

### 1.1 Lecture SMAP dans LIS (Fortran)
Sources : `NoahMP_Morocco/src/lisf/lis/dataassim/obs/NASA_SMAPsm/read_NASASMAPsm.F90` et `experiments/da_v2/DA_v2_2019/generated/configs/lis_DA_v2_2019_2019-01.config`.
- **Activation du contrôle qualité SMAP dans LIS** : `SMAP(NASA) soil moisture apply SMAP QC flags: 1` (`lis_DA_v2_2019_2019-01.config:85`).
- **Ordre des passages (AM/PM)** : pour `SPL3SMP_E`, `read_NASASMAPsm` appelle `read_NASASMAP_E_data` d'abord pour le passage descendant `'D'` (AM, 6 h locales), puis pour le passage ascendant `'A'` (PM, 6 h locales) (`read_NASASMAPsm.F90:257-262,276-297`). Le passage ascendant `'A'` n'est retenu que là où le descendant est manquant (`sm_obs == -9999.0`, `l. 289-297`), ce qui plafonne l'assimilation LIS à une observation par maille et par jour.
- **Variables HDF5 lues** (`read_NASASMAP_E_data`, groupes `Soil_Moisture_Retrieval_Data_AM` et `Soil_Moisture_Retrieval_Data_PM`, `l. 1070-1128`) : `soil_moisture`, `retrieval_qual_flag`, `vegetation_water_content`.
- **Masques et filtres appliqués dans le lecteur LIS** (`l. 1148-1167`) :
  - Rejet VWC : si `vwc_field(c,r) > 5`, `sm_field(c,r)` est mis à `LIS_rc%udef` (`-9999.0`) (`l. 1152-1153`).
  - Bit 0 de `retrieval_qual_flag` : condition `sm_data(t) /= -9999.0` et `ibits(sm_qa(c,r), 0, 1) == 0` (bit 0 = 0, qualité recommandée) (`l. 1156-1161`).
  - `surface_flag` : non lu ni filtré dans `read_NASASMAP_E_data` (`l. 1070-1167`).
  - Interpolation spatiale : plus proche voisin (`neighbor_interp`, `l. 1174-1179`).

### 1.2 QC modèle dans Noah-MP 4.0.1 (Fortran)
Source : `NoahMP_Morocco/src/lisf/lis/surfacemodels/land/noahmp.4.0.1/da_soilm/noahmp401_qc_soilmobs.F90:226-276`.
Une observation est rejetée (`smobs(t) = LIS_rc%udef`) si au moins une des conditions suivantes est vérifiée :
- Pluie : `rainf_obs > 3E-6` kg m⁻² s⁻¹ (`l. 230`, soit `0.0108 mm/h`).
- Sol gelé (glace dans les 4 couches) : `abs(smc_k - sh2o_k) > 0.0001` pour `k = 1..4` (`l. 234-245`).
- Température sol ou surface sous 0 °C : `stc_k <= LIS_CONST_TKFRZ` (`273.15 K`) pour `k = 1..4` ou `t1_obs <= LIS_CONST_TKFRZ` (`l. 246-254`).
- Forêt dense : `vegt_obs <= 4` (`l. 256`).
- Neige : `sneqv_obs > 0.001` ou `sca_obs > 0.0001` (`l. 259-261`).
- Couvert végétal élevé : `shdfac_obs > 0.9` (`l. 264`).
- Proximité de saturation : `smcmax_obs - smobs < 0.02` (`l. 270`).
- Proximité du point de flétrissement : `smobs - smcwlt_obs < 0.02` (`l. 272`).

### 1.3 Lecture SMAP et QC dans les scripts P3 (Python)
Sources : `src/sar/smap.py:15-24,71-99`, `scripts/02_regrid_smap_raw.py:29-35,108-137`, `scripts/05_assemble_modeling_tables.py:193-194,217-226`, `reports/phase1_synthesis_report.md:102-115`.
- **Regrillage brut (`scripts/02_regrid_smap_raw.py`)** : conserve indépendamment les deux passages AM et PM ; lit 8 variables HDF5 (dont `retrieval_qual_flag` et `surface_flag` en `uint16`, `_FillValue = 65535`) ; projette par plus proche voisin via `latlon_to_ease2_m09` ; convertit `_FillValue`, `-9999.0` et valeurs hors `[valid_min, valid_max]` en `NaN`.
- **Inclusion dans `sar_modeling_table_{year}.parquet` (`scripts/05_assemble_modeling_tables.py:193-194`)** :
  `((qa_clean & 1) == 0) & (~np.isnan(sm_smap)) & (landmask == 1) & (~np.isnan(ol_arrays['ssm']))`.
  Le filtre appliqué à l'assemblage est donc bit 0 de `retrieval_qual_flag == 0` sur les mailles terre (`LANDMASK == 1`) avec `smap_sm` et `ol_ssm` finis. `surface_flag` est conservé comme prédicteur du groupe `removable` et non comme filtre d'exclusion.
- **Drapeaux QC LIS reproduits (`scripts/05_assemble_modeling_tables.py:217-226`)** :
  8 drapeaux booléens : `qc_lis_rain` (`> 0.0108 mm/h`), `qc_lis_frozen` (`T_soil1 <= 273.15 K`), `qc_lis_forest` (`dom_landcover <= 4`), `qc_lis_snow` (`swe > 0.001 | snowcover > 1e-4`), `qc_lis_high_veg` (`greenness > 0.90`), `qc_lis_sat_limit` (`soil_sat - sm_obs < 0.02`), `qc_lis_wilt_limit` (`sm_obs - soil_wlt < 0.02`), `qc_lis_vwc_gt_5` (`vwc > 5.0`), et leur union `qc_lis_combined`. Différences documentées par rapport au Fortran (`reports/phase1_synthesis_report.md:102-115`) : utilisation de la température couche 1 uniquement (pas `smc - sh2o` ni couches 2–4 / `tg`), et précipitation journalière/passage au lieu du pas de temps instantané 30 min.

### 1.4 Dénominateurs du QC dans les évaluations hors ligne
Sources : `scripts/10_train_phase2c_lightgbm.py:135-145,525-568,618-643`, `scripts/11_test_2020_sealed.py:196-205`, `scripts/23_phase5_offline_benchmark.py:224-236`, `reports/phase5_offline_populations.csv`.
1. **QC de base (`Pop1_PreWilting_QC`, `n_base_qc`)** : 7 drapeaux hors flétrissement égaux à 0 (`qc_lis_rain`, `qc_lis_frozen`, `qc_lis_forest`, `qc_lis_snow`, `qc_lis_high_veg`, `qc_lis_sat_limit`, `qc_lis_vwc_gt_5`) ET `target_d`, `smap_sm` finis. C'est le dénominateur des taux d'assimilabilité et des taux de rejet au seuil de flétrissement.
   - Note sur la période `warmup` (`2016-01-01` au `2016-01-07`) : `scripts/07_run_phase2a_baselines.py:200` exclut `split == 'warmup'` pour l'entraînement de B1, tandis que `scripts/10`, `14`, `24`, `26` ne filtrent pas `split != 'warmup'` sur 2016 (`76 633` lignes parquet / `75 469` lignes QC de base en `warmup`, `reports/phase5_facts_v2_prep_counts_2016_2020.csv`).
2. **Seuil de flétrissement (`Pop2_Specific_Assimilable`)** : appliqué après rescaling sur $\text{SMAP}^*$ : `smap_star >= soil_wlt + 0.02` ET `0.01 <= smap_star <= 1.0` ET fini (`scripts/10:545,562-568,618-643`).
3. **Populations d'intersection** (`reports/phase5_offline_populations.csv`) :
   - `Pop3_Common7_Dec15` : `1 521 751` (2019), `1 555 724` (2020) — intersection des 7 méthodes de la Décision 15.
   - `Pop4_Common2_V2_B2train` : `2 438 155` (2019), `2 451 049` (2020) — intersection `V2 ∩ B2-train`.

---

## 2. Nombre de pixels et d'observations à chaque étape de préparation (2016–2020)

Source unique des comptages : `reports/phase5_facts_v2_prep_counts_2016_2020.csv` (extrait par `scripts/31_extract_manuscript_facts_v2_tables.py`, job SLURM `8476660`, croisé avec `reports/phase1_synthesis_report.md:12-20`).
- Mailles terre du domaine LIS (`LANDMASK == 1`, `NoahMP_Morocco/data/lis_input/lis_input_NorthMor_5km.nc`) : **`16 030`** (`121 × 181`).

| Année | Fichiers `.h5` / Jours | Regrillé fini (AM+PM) [pixels] | Bit0 valide = Parquet total (AM / PM) [pixels] | Dont `warmup` | QC de base hors flétr. (tous / hors warmup) [pixels] | Rejets flétr. SMAP brut | SMAP brut assimilable [pixels] | Échantillon train strat-100 [pixels] |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2016 | 364 / 366 | 4 913 297 [15 472] | 4 042 383 (2 030 375 / 2 012 008) [14 273] | 76 633 | 3 870 713 / 3 795 244 [14 250] | 1 894 417 | 1 976 296 [14 250] | 476 987 [14 250] |
| 2017 | 365 / 365 | 4 971 864 [15 470] | 4 188 499 (2 094 469 / 2 094 030) [14 273] | 0 | 4 007 400 / 4 007 400 [14 250] | 2 154 583 | 1 852 817 [14 250] | 494 772 [14 250] |
| 2018 | 365 / 365 | 4 810 654 [15 472] | 3 909 540 (1 960 409 / 1 949 131) [14 273] | 0 | 3 710 526 / 3 710 526 [14 250] | 1 629 482 | 2 081 044 [14 250] | 453 241 [14 250] |
| 2019 | 332 / 365 | 4 509 558 [15 472] | 3 815 354 (1 909 153 / 1 906 201) [14 273] | 0 | 3 660 799 / 3 660 799 [14 250] | 1 748 727 | 1 912 072 [14 250] | 0 [0] |
| 2020 | 366 / 366 | 4 881 390 [15 472] | 4 135 833 (2 101 250 / 2 034 583) [14 273] | 0 | 3 976 522 / 3 976 522 [14 250] | 1 881 775 | 2 094 747 [14 250] | 0 [0] |
| **Total 2016–2020** | **1 792 / 1 827** | **24 086 763** | **20 091 609 (10 095 656 / 9 995 953)** | **76 633** | **19 225 960 / 19 150 491 [14 250]** | **9 308 984** | **9 916 976** | **1 425 000 [14 250]** |

---

## 3. CDF `B2-train` (`experiments/ldt_b2_train/`)

### 3.1 Paramètres de construction LDT
Sources : `experiments/ldt_b2_train/ldt.config.model:141-181`, `experiments/ldt_b2_train/ldt.config.obs:141-171`, `NoahMP_Morocco/src/lisf/ldt/core/LDT_DrangeMod.F90:229-245`, `LDT_DAmetricsMod.F90:633`, `LDT_CDFMod.F90:134-139,230-238`.
- **Période** : `2016-01-01 00:00:00` à `2019-01-01 00:00:00` (3 années, pas d'agrégation `1da`).
- **Fréquence** : `Temporal resolution of CDFs: monthly` (`12` CDF mensuelles, attribut NetCDF `temporal_resolution_CDF = 12`).
- **Nombre de bins** : `Number of bins to use in the CDF: 100`.
- **Seuil minimal d'observations** : `Observation count threshold: 20` (`ldt.config.model:153`, `ldt.config.obs:153`). Dans `LDT_DrangeMod.F90:229-233`, la condition est stricte `count_drange_total <= 20` : en dessous ou égal à 20, `minval = maxval = mask = LDT_rc%udef (-9999.0)`, ce qui fixe `delta = 0`, `xrange = 0` (`LDT_DAmetricsMod.F90:633`) et une CDF nulle (`LDT_CDFMod.F90:230`).
- **Rayon de détection eau libre (observations SMAP)** : `NASA SMAP search radius for openwater proximity detection: 3` (`ldt.config.obs:156`).
- **Discrétisation des bins** : pas uniforme `delta = (maxval - minval) / (nbins - 1)` (`LDT_DrangeMod.F90:236-245`), affectation par arrondi `binval = nint((obs - minval)/delta) + 1` (`LDT_CDFMod.F90:134-139`), puis somme cumulée normalisée (`LDT_CDFMod.F90:230-238`).
- **Comptage d'observations par pixel stocké dans `smap_obs_cdf_b2_train.nc`** : **`non trouvé`** (aucune variable de comptage `N` dans le fichier NetCDF final ; colonnes `obs_N_min_valid` et `obs_N_max` vides dans `reports/phase5_facts_v2_b2train_cdf_summary.csv`).

### 3.2 Opérateur de rescaling en ligne dans LIS (Fortran)
Sources : `NoahMP_Morocco/src/lisf/lis/core/LIS_dataAssimMod.F90:628-781` (`LIS_rescale_with_CDF_matching`), appelé par `read_NASASMAPsm.F90:539-560` ; configuration `experiments/da_v2/DA_cdftrain_2019/generated/configs/lis_DA_cdftrain_2019_2019-01.config:77,87-91`.
- **Opérateur d'interpolation** : pas d'interpolation linéaire ; recherche discrète par plus proche bin côté observation et premier bin atteint côté modèle :
  - Indice observation : `binval = nint((obs_value - obs_xrange(1)) / obs_delta) + 1` (`l. 742-743`).
  - **Traitement des queues de distribution** : écrêtage strict aux bornes `[1, nbins]` (`if (binval > nbins) binval = nbins`, `if (binval <= 0) binval = 1`, `l. 744-745`), puis `cdf_obsval = min(obs_cdf(binval), 1.0)` (`l. 746-747`).
  - Recherche modèle : `do while (model_cdf(i) < cdf_obsval .and. i <= nbins)` (`l. 748-754`), renvoyant `obs_tmp = model_xrange(i)` (`l. 755`).
- **Traitement des CDF manquantes ou trop étroites** (`l. 714-737,741,767-769`) : si `obs_delta <= 0` OU `iqr_obs < 0.05 * (obs_xrange(nbins) - obs_xrange(1))` OU `iqr_model < 0.05 * (model_xrange(nbins) - model_xrange(1))`, `obs_delta` est mis à `0` et `obs_value` est mis à `LIS_rc%udef` (`-9999.0`, observation rejetée sans repli).
- **Filtrage post-rescaling en ligne** (`l. 757-765`, bornes définies dans `read_NASASMAPsm.F90:68`) : `MAX_SM_VALUE = 0.45`, `MIN_SM_VALUE = 0.0001`. Si `obs_tmp > 0.45` ou `obs_tmp <= 0.0001`, l'observation est rejetée (`LIS_rc%udef`).

### 3.3 Opérateur hors ligne (Python) et couverture mensuelle
Sources : `scripts/10_train_phase2c_lightgbm.py:411-458,595-643`, `reports/phase5_facts_v2_b2train_cdf_summary.csv`.
- Reproduit le filtre IQR (`< 0.05 * range`, `scripts/10:438-447`), `np.searchsorted(mc, np.minimum(oc, 1.0))` borné à `nbins - 1` (`l. 449-450`), l'écrêtage des queues sur `[1, 100]` (`l. 607-608`), et filtre `vals <= 0.01 | vals > 1.0` → `NaN` (`l. 452`, bornes issues de `smap_attribs.txt:5` au lieu de `[0.0001, 0.45]` dans LIS).
- **Couverture mensuelle sur `16 030` mailles terre** (`reports/phase5_facts_v2_b2train_cdf_summary.csv`) :
  - `noahmp_model_cdf_b2_train.nc` : `16 030 / 16 030` pixels valides chaque mois (`0` manquant).
  - `smap_obs_cdf_b2_train.nc` : `14 656` à `14 667` pixels valides (`1 363` à `1 374` manquants selon le mois).
  - `lut_cdf_b2_train.npy` (après filtre IQR et bornes) : `17` (juin) à `1 675` (mai) pixels terre entièrement `NaN` (ex. janv. `1 534`, mai `1 675`, sept. `1 157`, nov. `1 170`).

---

## 4. Hyperparamètres complets de LightGBM et XGBoost (effectifs + défauts)

Source complète (324 paramètres extraits des API, en-têtes des boosters sauvegardés et configs JSON) : `reports/phase5_facts_v2_hyperparams.csv` (job SLURM `8476660`).

### 4.1 LightGBM (`lightgbm 4.7.0`)
Sources : `scripts/10_train_phase2c_lightgbm.py:218-231,389-402`, `scripts/24_train_phase5_ml_nostate.py:147-160,203-216`, `models/lgb_model_2016_2018.txt`, `models/lgb_model_ml_nostate_2016_2018.txt`, `reports/phase5_facts_v2_hyperparams.csv:2-264`.
- **Explicites** : `objective='regression'`, `metric='rmse'`, `boosting_type='gbdt'`, `n_estimators=300` (`num_iterations=300`), `learning_rate=0.05`, `num_leaves=63`, `max_depth=-1`, `subsample=0.8` (`bagging_fraction=0.8`), `colsample_bytree=0.8` (`feature_fraction=0.8`), `random_state=42+fold` (CV) / `42` (modèle complet), `n_jobs=8` (`scripts/10`, `lgb_model_2016_2018.txt`) ou `16` (`scripts/24`, `lgb_model_ml_nostate_2016_2018.txt`), `verbose=-1`.
- **Valeurs par défaut effectives** (confirmées dans l'en-tête des deux boosters sauvegardés) :
  - **`subsample_freq=0` (`bagging_freq=0`)** : le sous-échantillonnage des lignes est **inactif** malgré `subsample=0.8`.
  - `min_child_samples=20` (`min_data_in_leaf=20`), `min_child_weight=0.001` (`min_sum_hessian_in_leaf=0.001`), `min_split_gain=0.0` (`min_gain_to_split=0`), `reg_alpha=0.0` (`lambda_l1=0`), `reg_lambda=0.0` (`lambda_l2=0`), `max_bin=255`, `min_data_in_bin=3`, `subsample_for_bin=200000` (`bin_construct_sample_cnt=200000`), `feature_fraction_bynode=1`, `extra_trees=0`, `use_missing=1`, `zero_as_missing=0`, `boost_from_average=1`, `deterministic=0`, `early_stopping_round=0`, `max_delta_step=0`, `path_smooth=0`, `tree_learner='serial'`, `device_type='cpu'`.

### 4.2 XGBoost (`xgboost 3.4.2`)
Sources : `scripts/14_train_phase2c_xgboost_fold.py:134-147`, `scripts/15_evaluate_xgboost_shap.py:141-156`, `models/xgb_model_fold_0.json`, `reports/phase5_facts_v2_hyperparams.csv:265-325`.
- **Explicites à l'entraînement (`scripts/14_train_phase2c_xgboost_fold.py:134-147`)** : `objective='reg:squarederror'`, `eval_metric='rmse'`, `tree_method='hist'`, `learning_rate=0.05`, `max_depth=6`, `subsample=0.8` (actif à chaque arbre sous XGBoost), `colsample_bytree=0.8`, `random_state=42+fold`, `nthread=n_cpus`, `num_boost_round=300`.
- **Valeurs par défaut effectives** (`reports/phase5_facts_v2_hyperparams.csv:265-325`, `xgb_model_fold_0.json`) : `booster='gbtree'`, `grow_policy='depthwise'`, `max_leaves=0`, `max_bin=256`, `gamma` (`min_split_loss`)=`0`, `min_child_weight=1`, `reg_lambda` (`lambda`)=`1`, `reg_alpha` (`alpha`)=`0`, `colsample_bylevel=1`, `colsample_bynode=1`, `max_delta_step=0`, `sampling_method='uniform'`, `num_parallel_tree=1`, `boost_from_average=1`, `device='cpu'`, `updater='grow_quantile_histmaker'`, `num_trees=300`, `num_feature=66`.
- Note technique de sérialisation : `bst.save_config()` après `bst.load_model()` réinitialise les paramètres d'entraînement non stockés dans l'arbre (`eta=0.3`, `subsample=1`, `colsample_bytree=1`, `tree_method='auto'`, `seed=0`) ; les valeurs d'entraînement effectives proviennent de `scripts/14:134-147`.

---

## 5. Définitions exactes de `I1` et `I2` et usage (H1 / F7 vs H4)

Sources : `scripts/26_phase5_shap_group_definitions.py:9-10,94-100`, `docs/decisions.md:353`, `scripts/10_train_phase2c_lightgbm.py:259,264-266,940-960`, `scripts/15_evaluate_xgboost_shap.py:160-171`, `reports/phase5_shap_group_definitions.csv`.
- **Définition `I1`** (somme des moyennes des valeurs absolues individuelles, sans annulation de signe intra-groupe) :
  $$I_1(G) = \sum_{j \in G} \mathbb{E}[|\phi_j|]$$
  Implémentation : `mean_abs = np.mean(np.abs(shap_vals), axis=0)` puis `np.sum(mean_abs[idxs])` (`scripts/26:95-96`).
- **Définition `I2`** (moyenne de la valeur absolue de la somme signée de groupe, incluant les compensations de signe intra-groupe) :
  $$I_2(G) = \mathbb{E}\!\left[\left|\sum_{j \in G} \phi_j\right|\right]$$
  Implémentation : `np.mean(np.abs(np.sum(shap_vals[:, idxs], axis=1)))` (`scripts/26:97`).
- **Usage dans H1** :
  - Table de stabilité par pli spatial (`reports/phase2c_lgb_group_stability.csv`, `scripts/10:259,264-266`) : utilise **`I1`**.
  - Figure `F7_shap_group_importance.png` / `_en.png` (`scripts/10:945-948`) : utilise **`I2`** (`np.mean(np.abs(shap_2019[:, idx_g].sum(axis=1)))`) sur `Pop1_PreWilting_QC` 2019 (`3 660 799` lignes).
  - Correspondance de `F7` avec une numérotation « Figure 3 » du manuscrit : **`non trouvé`** dans le dépôt.
- **Usage dans H4 (`scripts/15_evaluate_xgboost_shap.py:160-166`)** : utilise **`I1`** (`np.sum(mean_abs_shap[g_indices])`), aligné sur `scripts/10:259-266`.
- **Résultats comparés (`reports/phase5_shap_group_definitions.csv`)** : sur la CV 5 plis et sur `Pop1_PreWilting_QC` (2019 et 2020), `I1` et `I2` donnent le même classement (`context_representation > removable > context_process > retained`). Sur les populations assimilables (`Pop2`, `Pop3`, `Pop4` en 2019 et 2020), `I1` place `removable > context_representation` tandis que `I2` maintient `context_representation > removable`.

---

## 6. Perturbations GMAO et comportement effectif de `pert_bias_corr` dans le binaire compilé

### 6.1 Configuration et fichiers d'attributs GMAO
Sources : `experiments/da_v2/DA_v2_2019/generated/configs/lis_DA_v2_2019_2019-01.config:96,167-185` (identique dans `DA_nocdf_2019`, `DA_cdftrain_2019`, `ENS_OL_2019`) et `NoahMP_Morocco/data/pert_package/`.
- **Algorithmes** (`l. 167-169`) : Forcing = `"GMAO scheme"`, State = `"GMAO scheme"`, Observation = `"GMAO scheme"`.
- **Fréquences** (`l. 175, 179, 183`) : Forcing = `"1hr"`, State = `"3hr"`, Observation = `"6hr"`.
- **Fichiers d'attributs** :
  - Forçage : `forcing_attribs.txt:1-7` (`SWdown [0.0, 1600.0]`, `Rainfall [0.0, 1.0]`) ; `forcing_pertattribs.txt:1-6` (multiplicatif `ptype=1`, `SWdown std=0.30`, `Rainfall std=0.50`, `std_max=2.5`, `zeromean=1`, `tcorr=86400`, corrélation croisée `-0.8`).
  - État : `noahmp_sm_attribs.txt:1-11` (`Soil Moisture Layer 1..4 : [0.01, 0.55]`) ; `noahmp_sm_pertattribs.txt:1-10` (additif `perttype=0`, L1 `std=0.004`, L2–L4 `std=0.00`, `std_max=2.5`, `zeromean=1`, `tcorr=43200`, matrice `ccorr` identité).
  - Observation : `smap_attribs.txt:1-5` (`SMAP(NASA) soil moisture : [0.01, 1.0]`) ; `smap_pertattribs.txt:1-3` (additif `perttype=0`, `std=0.04`, `std_max=2.5`, `zeromean=1`, `tcorr=43200`).

### 6.2 Comportement effectif de `pert_bias_corr` dans le binaire exécuté
Sources : `experiments/da_v2/DA_v2_2019/generated/jobs/job_DA_v2_2019_2019-01.sh:29`, `NoahMP_Morocco/src/lisf/lis/core/LIS_readConfig.F90:793-798`, `NoahMP_Morocco/src/lisf/lis/core/LIS_lsmMod.F90:1181-1231`, `noahmp401_qcsoilm.F90:65-77`, `noahmp401_setsoilm.F90:66,139,205,340-470`.
- La ligne 96 de la config LIS demande `Apply perturbation bias correction: 0`.
- Le binaire exécuté par tous les jobs P3 est `NoahMP_Morocco/src/lisf/lis/LIS` (mtime `2026-10-24 22:48:26`), lié depuis `make/LIS_readConfig.o` (`2026-10-24 22:46:57`), compilé depuis `LIS_readConfig.F90` (`2026-05-19 23:47:00`).
- Dans `LIS_readConfig.F90:793`, la valeur **`LIS_rc%pert_bias_corr = 1`** est codée en dur ; les lignes `794-798` lisant la clé `"Apply perturbation bias correction:"` sont commentées.
- Vérification sur le binaire compilé : `strings NoahMP_Morocco/src/lisf/lis/LIS | grep -i "Apply perturbation bias correction"` ne retourne aucune correspondance.
- En conséquence, **`pert_bias_corr = 1` est toujours actif à l'exécution** : le membre 20 reste non perturbé et les membres 1–19 sont recentrés autour du membre 20 (schéma Ryu et al. 2009), avant écrêtage et règle des 50 % dans `noahmp401_setsoilm.F90`.

---

## 7. Définitions exactes de l'incrément proposé (`W_prop`) et du résidu différentiel (`W_app`)

### 7.1 Incrément proposé (`W_prop`)
Sources : `scripts/20_applied_water_2019.py:178-227,353-356,374-376`, `scripts/12_evaluate_decision16.py:387-418`, `scripts/22_applied_water_bouregreg_and_components.py:289-336`.
- Pour chaque fichier d'incrément EnKF `output/**/EnKF/**/*_incr*.nc`, on lit `anlys_incr_Soil Moisture Layer {1..4}_01` sur les mailles `LANDMASK == 1` (filtrage des valeurs manquantes `> -9000.0`).
- Incrément colonne par pixel $i$ (`scripts/20:203-212`, `scripts/22:311-323`) avec $\Delta z = [0.1, 0.3, 0.6, 1.0]\text{ m}$ :
  $$w_{\text{col}}(i) = \sum_{l=1}^{4} \Delta\theta_l(i)\,\Delta z_l \times 1000\quad[\text{mm}]$$
- Agrégation spatiale par cycle (`scripts/20:217-220` pour la moyenne arithmétique domaine ; `scripts/22:326-329` avec `np.dot(w, ...)` sur `weight_lis_grarea_{sid}` pour les bassins du Bouregreg) :
  - `W_prop_net` : moyenne pondérée de $w_{\text{col}}$ ;
  - `W_prop_pos` : moyenne pondérée de $\max(w_{\text{col}}, 0)$ ;
  - `W_prop_neg` : moyenne pondérée de $\min(w_{\text{col}}, 0)$ ;
  - `W_prop_abs` : moyenne pondérée de $|w_{\text{col}}|$ (avec vérification `|(W_pos - W_neg) - W_abs| < 1e-9`, `scripts/22:335`).
- Agrégation temporelle : somme sur les cycles du mois puis sur les 12 mois (`scripts/20:374-376`).

### 7.2 Résidu différentiel (`W_app = R_DA − R_ENS_OL`)
Sources : `scripts/20_applied_water_2019.py:84-175,316-336,401-438` (domaine) et `scripts/22_applied_water_bouregreg_and_components.py:169-286,377-436` (domaine et 3 bassins du Bouregreg).
- Pour chaque run et chaque mois $m \in \{1,\dots,12\}$ :
  - Flux cumulés mensuels à partir des moyennes journalières LIS multipliées par `86400.0` (`scripts/20:153-166`, `scripts/22:259-277`) : $\text{ET} = \text{Evap\_tavg}$, $Q = \text{Qs\_tavg} + \text{Qsb\_tavg}$, $P = \text{Rainf\_tavg} + \text{Snowf\_tavg}$.
  - Variation de stock instantané : $\Delta S = S(t_{m}) - S(t_{m-1})$ à partir des restarts de début de mois à 00:00 UTC (`scripts/20:320-327`, `scripts/22:386-397`).
  - Résidu de bilan d'eau (`scripts/20:335`, `scripts/22:399`) :
    $$R = \Delta S + \text{ET} + Q - P$$
  - Eau réellement appliquée par différentiel par rapport à `ENS_OL_2019` (`scripts/20:405,412-413`, `scripts/22:422,426,435`) :
    $$W_{\text{app}}(\text{DA}) = R_{\text{DA}} - R_{\text{ENS\_OL}}, \qquad \text{Gap} = W_{\text{prop,net}} - W_{\text{app}}$$
  - Vérification de télescopage exact entre la somme des 12 $\Delta S$ mensuels et $S(\text{2020-01-01}) - S(\text{2019-01-01})$ à `1e-9 mm` près (`scripts/20:360-362`).

---

## 8. Chronologie complète (`git log` et `sacct`) : analyses descriptives touchant 2020, gel (Décision 15) et test final

Sources : `git log --reverse --format="%h | %ai | %s"` et `sacct -u $USER --starttime=2026-11-22 --endtime=2026-12-02` (fuseau `+01:00`), et contenu de `logs/`.

| Étape / Script | Touche 2020 ? | Commit git | Horodatage commit | Job SLURM (`sacct`) | Démarrage – Fin SLURM | Détail factuel |
|---|---|---|---|---|---|---|
| `scripts/02_regrid_smap_raw.py` | Oui (regrillage 2016–2020) | `f6cc13e` / `c6f39ee` | `2026-11-22 21:27:59` / `22:25:59` | `8363928_2016..2020` (`sar_regrid_smap`) | `2026-11-22 21:43:42` – `21:54:04` | Regrillage brut SMAP 2016–2020 (`8363928_2020` inclus). |
| `scripts/05_assemble_modeling_tables.py` (`l. 551-654,743-768`) | Oui (tables + stats descriptives 2016–2020) | `c6f39ee` / `bf24fd7` | `2026-11-22 22:25:59` / `23:12:32` | **`non trouvé`** dans `sacct` ni `logs/` | **`non trouvé`** | Construit `sar_modeling_table_2016..2020.parquet` et produit les statistiques descriptives poolées 2016–2020 dans `reports/phase1_synthesis_report.md`. |
| `scripts/06_generate_descriptive_figures.py` (`l. 49-59,64-678`) | Oui (figures descriptives F1–F5 sur 2016–2020) | `bf24fd7` (F1–F4) / `8613561` (F5) | `2026-11-22 23:12:32` / `2026-11-23 11:21:30` | **`non trouvé`** dans `sacct` ni `logs/` | **`non trouvé`** | Charge les 5 parquets 2016–2020 pour générer `figures/descriptive/F1..F5`. |
| `scripts/07_run_phase2a_baselines.py` (`l. 46-47,723,824-842`) | Indirect (`B2_CDF_Legacy` 2016–2020 ; tables F3/F5) | `78d5774` / `8613561` | `2026-11-23 04:21:34` / `11:21:30` | **`non trouvé`** dans `sacct` ni `logs/` | **`non trouvé`** | Ne lit pas `sar_modeling_table_2020.parquet` directement, mais évalue `B2_CDF_Legacy` (CDF 2016–2020) et cite les sorties F3/F5 de `scripts/06`. |
| `scripts/08`, `09`, `10` (Phase 2a-bis, 2b RF, 2c LightGBM) | Non (2016–2019 uniquement) | `6ca5b1e` à `e4dfad6` | `2026-11-23 12:37:09` à `18:48:39` | `8371568`, `8371705`, `8372227` (`sar_phase2c_lgb`) | `2026-11-23 18:18:50` – `18:45:20` | `e4dfad6` (`18:48:39`) fixe le candidat V2 sur 2016–2019 sans lecture de 2020. |
| Exécution test final 2020 (`scripts/11_test_2020_sealed.py`) | Oui (test 2020) | `eadd1d1` | `2026-11-23 19:28:04` | `8372828`, `8372891`, `8372947`, **`8373104`** (`sar_phase3_2020`) | `19:03:50`..`19:09:23` ; final `8373104` : **`19:13:51` – `19:26:18`** | `8373104` a démarré 14 min avant et s'est terminé 1 min 31 s avant le commit de ratification `c5c2318`. |
| Gel formel (ratification Décision 15) | — | **`c5c2318`** | **`2026-11-23 19:27:49`** | — | — | Commit de ratification dans `docs/decisions.md` postérieur au démarrage (`19:13:51`) et à la fin (`19:26:18`) de `8373104`. |
| Contrôle modèle sauvegardé sur 2020 | Oui | `5b7f2ac` | `2026-11-23 21:09:01` | `8373784`, `8373851` (`sar_chk_saved_mod`) | `19:41:50` ; `19:44:51` – `19:54:15` | Vérification de reproductibilité du modèle sauvegardé sur 2020. |
| Analyses post hoc sur 2020 (après ouverture) | Oui (post hoc) | `d911128`, `d2269bb`, `acfbd0c`, `d8fc969`, `153e4c0` | `2026-11-30` à `2026-12-02` | `8464663`, `8473240`, `8473178`/`8475004`, `8475005`, `8475061` | Post `2026-11-30` | `V2_sansEtat`, Blocs 4, 5, 6 et 9 (tous pré-enregistrés avant exécution). |

### 8.1 Complément (Phase 6 — Bloc D2) : tag Git `decision15-pre2020` et comparaison avec `c5c2318`

Sources : `git show --stat decision15-pre2020`, `git cat-file -p decision15-pre2020`, `git merge-base --is-ancestor decision15-pre2020 HEAD`, `git diff decision15-pre2020 c5c2318`.
- **Type et cible du tag** : tag léger pointant directement vers le commit **`16f8651ccd2bd531cd448337a8dcf843781cb2b1`** (`parent = e4dfad6fd9e0d02c3db80db01f230ed8c0a24654`, même parent que `c5c231882b72e710af23fb38ace51cc4d0f6a78b`).
- **Horodatage (`author` et `committer`)** : **`2026-11-23 18:55:38 +0100`** (`1795456538 +0100`), soit antérieur de `8 min 12 s` au premier job SLURM du test 2020 (`8372828`, `19:03:50`) et de `18 min 13 s` au démarrage du job final `8373104` (`19:13:51`).
- **Statut vis-à-vis de `HEAD`** : `git merge-base --is-ancestor decision15-pre2020 HEAD` retourne le code de sortie **`1` (faux)** — le commit `16f8651` n'est **pas** un ancêtre de la branche `main` actuelle (`HEAD`), alors que `c5c2318` (même message et même parent `e4dfad6`, horodaté `2026-11-23 19:27:49 +0100`) figure sur l'historique linéaire de `main`.
- **Sortie `git show --stat decision15-pre2020`** :
  - `docs/decisions.md` : `+5 / -1` (`6` lignes modifiées)
  - `figures/evaluation/F9_shap_fold_stability.png` : binaire (`305680 -> 349863` octets)
  - `figures/evaluation/en/F9_shap_fold_stability_en.png` : binaire (`311832 -> 342470` octets)
  - `scripts/10_train_phase2c_lightgbm.py` : `+10 / -2` (`12` lignes modifiées)
  - Total : `4 files changed, 15 insertions(+), 3 deletions(-)`.
- **Diff intégral du contenu entre `decision15-pre2020` (`16f8651`) et `c5c2318` (`git diff decision15-pre2020 c5c2318`)** :
  - `1 file changed, 1 insertion(+)` ; aucune différence dans `docs/decisions.md` ni dans les figures `F9`.
  - Unique ligne ajoutée dans `scripts/10_train_phase2c_lightgbm.py` (ligne 56) :
    ```diff
    diff --git a/scripts/10_train_phase2c_lightgbm.py b/scripts/10_train_phase2c_lightgbm.py
    index 8f31b81..4715f88 100644
    --- a/scripts/10_train_phase2c_lightgbm.py
    +++ b/scripts/10_train_phase2c_lightgbm.py
    @@ -53,6 +53,7 @@ import shap
     # Paths (Relative to repository root)
     BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
     TABLE_DIR = os.path.join(BASE_DIR, "data", "processed", "modeling_table")
    +INTERIM_DIR = os.path.join(BASE_DIR, "data", "interim")
     STATIC_FILE = os.path.join(BASE_DIR, "data", "interim", "static", "static_predictors.nc")
     CONFIG_PREDICTORS = os.path.join(BASE_DIR, "configs", "predictors.yaml")
     REPORTS_DIR = os.path.join(BASE_DIR, "reports")
    ```

---

## 9. Composantes de stock d'eau et conventions d'agrégation spatiale

### 9.1 Composantes de stock d'eau (`S_total`)
Sources : `scripts/20_applied_water_2019.py:84-119`, `scripts/22_applied_water_bouregreg_and_components.py:96-145,169-216`, `experiments/da_v2/DA_v2_2019/generated/configs/lis_DA_v2_2019_2019-01.config:111-112`.
- **Fichiers lus** : restarts instantanés mensuels `LIS_RST_NOAHMP401_YYYYMM010000.d01.nc` (1er du mois à 00:00 UTC) ; `ntiles = n_land × n_ensem` (`16 030 × 20 = 320 600` pour `ENS_OL_2019` et les 3 runs DA ; `16 030 × 1` pour `OL_p1`), ordonnés en ordre C sur `LANDMASK == 1` avec les 20 membres contigus par pixel (`scripts/22:96-145`).
- **5 compartiments sommés dans $S_{\text{total}}$ (en mm, moyenne des 20 membres)** :
  1. Humidité des 4 couches de sol : `SMC[0..3]` × $\Delta z \times 1000\text{ mm}$, avec $\Delta z = [0.1, 0.3, 0.6, 1.0]\text{ m}$ (`2.0 m` au total).
  2. Nappe libre : `WA` (mm). `WT` (profondeur de nappe) et `WS` ne sont pas ajoutés séparément afin d'éviter un double comptage.
  3. Eau interceptée par la canopée : `CANWAT` (mm).
  4. Équivalent en eau de la neige : `SNEQV` (mm).
  5. Stock lacustre : `WSLAKE` (mm ; identiquement `0.0` sur toutes les mailles terre en 2019).
- Différence documentée avec P1 (`reports/phase4_closure_diagnostics_report.md:124`) : `NoahMP_Morocco/.../step_a6_interannual_variability.py:409-413` omettait `WSLAKE`.

### 9.2 Conventions d'agrégation spatiale (poids et masques)
- **Moyenne domaine terre** (`scripts/12_evaluate_decision16.py:177-186,398-402,1073-1095`, `scripts/20:106-110,162-166,217-220`, `scripts/22:155`) : moyenne arithmétique non pondérée (`1 / 16 030`) sur `LANDMASK == 1` (`lis_input_NorthMor_5km.nc`).
- **Masque non irrigué (Décision 16 ASCAT / GLEAM)** (`scripts/12:189-199`, `scripts/17_check_ascat_diagnostics.py`) : `LANDMASK == 1 & irrigfrac_gmia == 0.0` (`data/interim/static_predictors.nc`).
- **Bassins amont du Bouregreg (`b_l_chafia`, `b_s_jabeur`, `b_a_loudah`)** (`scripts/21_build_bouregreg_masks.py:44-49,106-130`, `scripts/22:156-165`, `data/interim/bouregreg_upstream_masks.nc`) :
  - Délimitation sur la grille HyMAP `120 × 180` via `get_catchment_cells` (`NoahMP_Morocco/experiments/NorthMor/routing/scripts/diagnostic_lalla_chafia_flux.py`).
  - Transfert sur la grille LIS `121 × 181` par opérateur adjoint bilinéaire exact aux 4 coins pondéré par `HYMAP_grid_area` (`weight_lis_grarea_{sid}`, normalisé à somme `= 1` ; variante sphérique `weight_lis_sph_{sid}` également stockée).
- **GLEAM v4.3a grille native `0.1°`** (`scripts/25_phase4_corrected_ascat_gleam.py:250-300`, `scripts/25b_phase4_gleam_native_2019.py:80,102`, `scripts/30_bouregreg_gleam_et_and_obs_balance_2019.py:72-145`) :
  - Intersection géométrique conservative pondérée par la surface sphérique ($R_{\text{Terre}} = 6\,371\,000\text{ m}$) entre les mailles `0.05°` (LIS / HyMAP) et les mailles `0.10°` de GLEAM (`min_cov = 0.5` pour l'évaluation domaine LIS→GLEAM ; bords contigus exacts pour les masques de bassins du Bouregreg).
- **Conversion des débits observés en lame d'eau (mm/an)** (`scripts/30_bouregreg_gleam_et_and_obs_balance_2019.py:290-302`) : normalisation par `A_grarea` (`area_hymap_grarea_km2` de `reports/phase4_bouregreg_masks_summary.csv`).
