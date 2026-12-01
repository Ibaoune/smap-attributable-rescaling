# P3 — Rapport d'Audit Méthodologique de la Décision 16 et Clôture du Pilote 2019

**Date :** 26 novembre 2026  
**Auteur :** Mohammad El Aabaribaoune (@um6p)  
**Dépôt :** `/home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling`  
**Statut :** Document d'audit méthodologique et garde-fous formels (Phase 02)  
**Mode d'exécution :** Strictement en lecture seule sur les simulations et le dépôt Git

---

## 1. Contexte et Objectifs de l'Audit

L'audit d'inventaire (Phase 01) a établi que les 12 mois des trois simulations d'assimilation EnKF pilotes de l'année 2019 (`DA_nocdf_2019`, `DA_cdftrain_2019`, `DA_v2_2019`) se sont achevés avec succès sur le cluster Toubkal le 25 novembre 2026.

Conformément aux directives de recherche et aux engagements de pré-enregistrement :
- La méthode **$V_2$** (soustraction des attributions TreeSHAP du groupe `removable` et du contexte de représentation `context_representation`, avec préservation intégrale du groupe `retained`),
- La **Décision 15** (ratification et scellement de $V_2$ sur le test scellé 2020),
- Le **test scellé 2020** (scellé sous le tag Git `decision15-pre2020`),
- Les **seuils et critères de la Décision 16** ($C_1$, $C_2$, $C_3$),
doivent être **strictement préservés sans aucune altération**.

L'objectif impératif de cette Phase 02 est de **sécuriser méthodologiquement l'évaluation du pilote 2019** avant de lancer les chaînes de remapping/routage hydraulique HyMAP2 et le calcul du verdict de la Décision 16. Cet audit examine la chaîne observationnelle, les mécanismes internes du binaire LIS, l'ordonnancement CDF–QC, la nature exacte des incréments d'analyse, et la formulation du script d'évaluation [`scripts/12_evaluate_decision16.py`](file:///home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling/scripts/12_evaluate_decision16.py).

---

## 2. Résolution des Contradictions des Documents d'Audit

L'examen contradictoire des fichiers de configuration réels (`experiments/da_v2/*/generated/configs/*.config`), des scripts de soumission SLURM, des journaux d'exécution (`logs/`), des métadonnées NetCDF et du code source Fortran compilé permet de résoudre définitivement les ambiguïtés identifiées dans les documents de Phase 01 :

| Paramètre / Question | Mention erronée ou ambiguë | Valeur Réelle et Preuve Factuelle | Source de Preuve |
| :--- | :--- | :--- | :--- |
| **Nombre de membres EnKF** | 12 membres | **20 membres par maille** (`Number of ensembles per tile: 20`). Le chiffre 12 désignait les 12 mois calendaires de l'année pilote 2019. | `experiments/da_v2/*/generated/configs/lis_*.config:77` |
| **Forçages météorologiques** | ERA5 / ERA5-Land | **MERRA2 (principal) + GPM IMERG (overlay pluie)**. MERRA2 fournit l'état atmosphérique au niveau le plus bas avec correction lapse-rate ; IMERG fournit les précipitations. | `experiments/da_v2/*/generated/configs/lis_*.config:49-51` |
| **Convention de signe $d$** | Ambiguë ($OL - SMAP$ ou $SMAP - OL$) | **$d = \mathrm{SMAP} - \mathrm{SSM}_{\mathrm{OL}}$** sur la couche 1 (0–10 cm). $d > 0$ = SMAP plus humide que Noah-MP OL ; $d < 0$ = SMAP plus sèche que Noah-MP OL. | `scripts/05_assemble_modeling_tables.py:348` |
| **Période du CDF historique (LDT)** | 2016–2020 ou 2016–2019 ambigu | **Strictement 2016-01-01 00:00 au 2019-01-01 00:00 UTC** (les 3 années 2016–2018). Exclut formellement 2019 et 2020 pour bannir tout data leakage. | `experiments/ldt_b2_train/ldt.config.model:53-60` et `ldt.config.obs:52-59` |
| **Dénominateurs de rejet QC** | Pourcentage global sans base explicite | **Cinq dénominateurs distincts et non interchangeables** (détaillés ci-dessous). | Rapport P1 `REPORT_A5b.md` et `scripts/05_assemble_modeling_tables.py` |
| **Grille SMAP 9 km vs Résolution** | 9 km qualifié de résolution physique | **Grille de distribution (posting) à 9 km EASE2** issue d'interpolation Backus-Gilbert, pour une **résolution physique effective radiomètre de ~33 à 36 km**. | Spécifications SMAP JPL/NASA et métadonnées HDF5 SPL3SMP_E |
| **État Git HEAD** | `32ba327` | **`9b90297`** (`chore(phase4): track monthly LIS configs and jobs for the 2019 DA pilot`). Local et distant `origin/main` en synchronisation stricte. | Sortie formelle `git log -n 1` et `git status` |

### Précisions épistémologiques et élimination des affirmations causales non démontrées
Les corrections suivantes ont été appliquées aux trois documents d'audit :
1. **TreeSHAP fournit des attributions statistiques, non une causalité physique :** Les valeurs SHAP calculées par l'algorithme de Lundberg fournissent une décomposition mathématique additive de la prédiction du modèle LightGBM conditionnellement aux covariables d'entraînement. Elles ne démontrent pas la séparation causale physique des sources réelles d'erreur.
2. **Statut des groupes `removable` et `retained` :** Ces groupes constituent des **choix méthodologiques d'ingénierie statistique** fondés sur la physique du système sol-végétation-atmosphère, et non des catégories de biais physiquement partitionnées avec une certitude expérimentale absolue.
3. **Variable FAO GMIA :** GMIA quantifie le **pourcentage de surface équipée pour l'irrigation** (infrastructures potentielles). Un contraste associé à GMIA traduit une corrélation spatiale et temporelle avec les zones aménagées, et ne constitue pas une observation directe d'un apport d'irrigation effectif.
4. **Admissibilité QC vs Exactitude physique :** Une observation corrigée franchissant le seuil $smap^* \ge \theta_{\mathrm{wlt}} + 0{,}02$ est **admissible à l'assimilation** par le modèle numérique ; cela ne constitue pas la preuve d'une plus grande exactitude physique de la mesure satellitaire.
5. **RMSE contre Noah-MP OL :** Elle mesure la **compatibilité observation–modèle** (réduction de l'écart moyen systématique avec la climatologie de Noah-MP), et non une validation contre une vérité terrain indépendante.
6. **Statut de la période 2016–2018 :** Les années 2016–2018 constituent l'échantillon d'entraînement supervisé du modèle LightGBM ; elles ne peuvent en aucun cas servir de période de validation temporelle indépendante.

---

## 3. Configuration Réelle des Trois Simulations Pilotes 2019

Les trois expériences d'assimilation de l'année 2019 partagent rigoureusement le même domaine NorthMor (121 × 181 mailles à 0,05°), le même modèle de surface Noah-MP 4.0.1, le même nombre de membres EnKF (20), le même forçage MERRA2/IMERG, le même état initial coldstart issu d'ENS_OL_2018Q4 au 2019-01-01 00:00 UTC, et la même allocation SLURM (32 cœurs MPI sur partition compute Toubkal) :

| Paramètre LIS | `DA_nocdf_2019` | `DA_cdftrain_2019` | `DA_v2_2019` |
| :--- | :---: | :---: | :---: |
| **Algorithme d'assimilation** | EnKF (1 instance) | EnKF (1 instance) | EnKF (1 instance) |
| **Membres d'ensemble par maille** | 20 | 20 | 20 |
| **Observation assimilée** | SMAP SPL3SMP_E brut | SMAP SPL3SMP_E brut | SMAP V2 ($smap^*_{\mathrm{V2}}$) |
| **Répertoire des observations** | `./data/observations/SMAP_SPL3SMP_E` | `./data/observations/SMAP_SPL3SMP_E` | `experiments/da_v2/obs` |
| **Stratégie de rescaling LIS** | `"none"` | `"CDF matching"` | `"none"` |
| **Fichier CDF modèle** | Dummies non lus | `experiments/ldt_b2_train/OUTPUT_model/noahmp_model_cdf_NorthMor.nc` | Dummies non lus |
| **Fichier CDF observation** | Dummies non lus | `experiments/ldt_b2_train/OUTPUT_obs/smap_obs_cdf_NorthMor.nc` | Dummies non lus |
| **Nombre de bins CDF** | 100 | 100 | 100 |
| **Forçages météorologiques** | MERRA2 + GPM IMERG | MERRA2 + GPM IMERG | MERRA2 + GPM IMERG |
| **Correction de biais de perturbation** | 0 (`Apply perturbation bias correction: 0`) | 0 (`Apply perturbation bias correction: 0`) | 0 (`Apply perturbation bias correction: 0`) |
| **Période exécutée** | 2019-01-01 au 2020-01-01 | 2019-01-01 au 2020-01-01 | 2019-01-01 au 2020-01-01 |
| **Statut d'exécution Toubkal** | 12 mois terminés (25 nov 2026) | 12 mois terminés (25 nov 2026) | 12 mois terminés (25 nov 2026) |

---

## 4. Exploitation des Découvertes Méthodologiques de P1

### 4.1 Preuve matérielle de l'identité binaire entre P1 et P3
L'inspection des scripts SLURM générés (`experiments/da_v2/DA_v2_2019/generated/jobs/job_DA_v2_2019_*.sh`) démontre que le répertoire d'exécution `run/` crée des liens symboliques pointant directement vers l'arborescence compilée de P1 :
```bash
RUN_DIR=".../experiments/da_v2/DA_v2_2019/run"
ln -sfn "/home/mohammad.elaabaribao/lustre/.../NoahMP_Morocco/src" "$RUN_DIR/src"
cd "$RUN_DIR"
mpirun -n 32 ./src/lisf/lis/LIS ...
```
Le binaire exécuté par P3 est **strictement le binaire de P1** :
- Chemin réel : `/srv/lustre01/project/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/NoahMP_Morocco/src/lisf/lis/LIS`
- Empreinte MD5 : `04150c14d7bcee2f83567688254b5a95`
En conséquence, **l'intégralité des découvertes méthodologiques documentées dans P1 (`REPORT_A0b.md`, `REPORT_A4c.md`, `REPORT_A5b.md`, `REPORT_A6b.md`) s'applique rigoureusement aux simulations P3 2019**.

### 4.2 Nature des incréments : Écrits vs Appliqués
L'analyse approfondie du code Fortran de LIS 7.5 révèle la séquence exacte d'exécution :
1. **Calcul de l'incrément d'analyse brut :** Dans `enkf_Mod.F90` (l. 414–641), l'incrément d'ensemble est calculé par la mise à jour de Kalman sans contrainte physique :
   $$\Delta x_k = K (y - H(x_k))$$
2. **Sauvegarde dans `anlys_incr` :** La routine `writeAnalysisIncr` écrit dans le fichier NetCDF `LIS_DA_EnKF_*_incr.*.nc` la variable `anlys_incr_Soil Moisture Layer X_01`.
   - **Signification du suffixe `_01` :** Il s'agit de l'**indice de l'instance DA** ($k=1$ formaté en `(i2.2)`), et **NON du membre 1 de l'ensemble**.
   - **Quantité enregistrée :** Il s'agit de la **moyenne spatiale d'ensemble** de l'incrément EnKF brut proposé (`gtmp(c,r) = var_avg/npatch`).
3. **Application des contraintes physiques dans `noahmp401_setsoilm.F90` :** La routine `NoahMP401_setsoilm` intervient ensuite pour appliquer les incréments aux variables pronostiques de Noah-MP (`SMC` et `SH2O`). Cette sous-routine impose :
   - Le test des bornes physiques : $\theta_{\mathrm{wlt}} < \theta + \Delta \theta < \theta_{\mathrm{sat}}$ (`MIN_THRESHOLD` et `sm_threshold`) et la non-congélation ($T_{\mathrm{soil}} > 273{,}15\,\mathrm{K}$) ;
   - La **règle des 50 % des membres** : si moins de 50 % des membres respectent les bornes, l'application de l'incrément est modifiée ou annulée sur la maille ;
   - Pour les membres hors bornes, la valeur est écrasée par la moyenne d'ensemble $(\mathrm{Max}+\mathrm{Min})/2$ ou l'incrément est sauté couche par couche ;
   - Le recentrage d'ensemble sous la garde `if(LIS_rc%pert_bias_corr.eq.1)`.
   - **Erratum (2026-12-02) :** Dans la branche compilée de `NoahMP_Morocco/src/lisf/lis/surfacemodels/land/noahmp.4.0.1/da_soilm/noahmp401_setsoilm.F90` (`#ifndef USAF_LIS75_SMDA`, actif d'après `LIS_misc.h` l. 13), la borne basse testée sur `sh2o(k) + delta_k` est la constante fixe **`MIN_THRESHOLD = 0.02`** (l. 66), et **non** $\theta_{\mathrm{wlt}}$. Le tableau `SMCWLT_TABLE` est importé (l. 52) et la variable `SMCWLT` est déclarée (l. 87), mais ni l'un ni l'autre ne sont utilisés dans le corps de la sous-routine. La borne haute effective est `sm_threshold = SMCMAX_TABLE(SOILTYP) - 0.02` (l. 139, avec `MAX_THRESHOLD = SMCMAX_TABLE(SOILTYP)` l. 138), testée avec `tslb(k) > LIS_CONST_TKFRZ` sur les 4 couches aux lignes 153–190 (règle des 50 % aux lignes 197–209 ; remplacement des membres hors bornes par `(MaxEnsSM - MinEnsSM)/2 + MinEnsSM` aux lignes 332–355 ; recentrage `LIS_rc%pert_bias_corr.eq.1` aux lignes 361–527, inactif dans nos configurations car `Apply perturbation bias correction: 0`).
4. **Preuve de la divergence Écrit vs Appliqué (Rapports P1 A4c et A6b) :**
   Les fichiers `anlys_incr` contiennent l'incrément EnKF **proposé avant l'application des contraintes physiques**. L'eau réellement injectée dans le sol du modèle diffère substantiellement de l'incrément écrit.
   - Exemple documenté dans `REPORT_A6b.md` (Domaine complet 2019, `DA_nocdf`) :
     * Incrément total écrit : **$-68{,}75\,\mathrm{mm}$**
     * Incrément réellement appliqué aux états : **$+19{,}37\,\mathrm{mm}$**
     * Écart écrit − appliqué : **$-88{,}12\,\mathrm{mm}$** !
5. **Mesurabilité :** Les quantités effectivement appliquées **ne peuvent pas être mesurées directement** à partir des fichiers `anlys_incr` existants. Elles ne sont estimables qu'indirectement via le bilan hydrique pronostique complet de Noah-MP (variation du stock d'humidité $\Delta S$ diminuée des flux intégrés $P - E - Q$).

---

## 5. Audit Critique des Critères C1 et C2 dans `scripts/12_evaluate_decision16.py`

Le script [`scripts/12_evaluate_decision16.py`](file:///home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling/scripts/12_evaluate_decision16.py) évalue les critères de succès de la Décision 16 :
- **$C_1$ :** Incrément superficiel moyen en valeur absolue sur la couche 1 : $|\overline{\Delta \theta_1}|_{\mathrm{V2}} < |\overline{\Delta \theta_1}|_{\mathrm{NoCDF}}$
- **$C_2$ :** Bilan volumique d'eau ajoutée par l'assimilation : $|W_{\mathrm{assim}}|_{\mathrm{V2}} < |W_{\mathrm{assim}}|_{\mathrm{NoCDF}}$ avec $\Delta z = [0{,}1, 0{,}3, 0{,}6, 1{,}0]\,\mathrm{m}$

### 5.1 Faille mathématique de l'agrégation spatio-temporelle actuelle
L'inspection des lignes 93–109 de `scripts/12_evaluate_decision16.py` révèle le traitement suivant :
```python
land_vals = arr[land_mask]
valid_vals = land_vals[land_vals > -9000]
if len(valid_vals) > 0:
    layer_means.append(float(np.mean(valid_vals)))
else:
    layer_means.append(0.0)
water_mm = sum(l_m * dz for l_m, dz in zip(layer_means, LAYER_THICKNESSES_M)) * 1000.0
```
Puis aux lignes 213 et 230 :
```python
tot_w = float(sub_df["water_mm"].sum())
```

**Analyse contradictoire sur les fichiers NetCDF réels (`LIS_DA_EnKF_*_incr.*.nc`) :**
1. Sur le domaine NorthMor ($121 \times 181$), il y a $16\,030$ mailles terrestres (`LANDMASK == 1`).
2. Dans un fichier d'incrément donné (ex. cycle du 2019-01-25 18:00 UTC) :
   - $5\,871$ mailles marines ou extérieures ont la valeur de remplissage $-9999{,}0$.
   - **$12\,558$ mailles terrestres** ont la valeur **strictement égale à $0{,}0$** (mailles hors trace satellitaire ou sans observation assimilée au cycle).
   - **$3\,472$ mailles terrestres** ont une valeur non nulle ($> -9000$ et $\neq 0{,}0$).
3. Le filtre `land_vals > -9000` conserve les $16\,030$ mailles (dont les $12\,558$ zéros).
   - La moyenne calculée `np.mean(valid_vals)` est donc une moyenne spatiale sur le domaine fixe de $16\,030$ mailles (`0.001327 m³/m³`).
   - Si les zéros avaient été exclus (`valid_vals != 0.0`), la moyenne conditionnelle aurait été de `0.006127 m³/m³` (soit 4,6 fois plus élevée !).
4. **Le problème de la somme temporelle :**
   En sommant `water_mm` cycle par cycle sur l'année :
   - Si un cycle ne couvre que 50 mailles et qu'une moyenne conditionnelle sur mailles valides est utilisée, sommer cette valeur équivaudrait à injecter cette humidité sur **l'ensemble du Maroc**, ce qui surestimerait massivement l'eau ajoutée au domaine.
   - En incluant les zéros des mailles non observées, la moyenne spatiale instantanée représente correctement la tranche d'eau équivalente moyenne ajoutée au domaine lors de ce cycle. Sa somme temporelle représente l'**eau nette équivalente écrite** :
     $$W_{\mathrm{net}} = 1000 \sum_{t} \sum_{l=1}^4 \Delta z_l \cdot \overline{\Delta \theta_l}(t)$$
   - Cependant, sommer algébriquement des incréments positifs et négatifs peut conduire à une compensation massive (un ajout de $+200\,\mathrm{mm}$ compensé par un retrait de $-200\,\mathrm{mm}$ donnerait $W_{\mathrm{net}} = 0$).
   - Or, la Décision 16 visait à contrôler la **perturbation hydrologique totale** imposée par l'assimilation.

### 5.2 Proposition de clarification des grandeurs diagnostiques
Pour préserver la Décision 16 sans altérer ses critères formels, le protocole d'évaluation doit explicitement distinguer et rapporter :
1. **Incrément superficiel net moyen (Critère C1 formel) :**
   $$\overline{\Delta \theta_1}_{\mathrm{domaine}} = \frac{1}{N_{\mathrm{cycles}}} \sum_{t=1}^{N_{\mathrm{cycles}}} \left( \frac{1}{N_{\mathrm{terre}}} \sum_{i=1}^{N_{\mathrm{terre}}} \Delta \theta_{1,i}(t) \right)$$
2. **Incrément superficiel absolu moyen (Diagnostic complémentaire) :**
   $$\overline{|\Delta \theta_1|}_{\mathrm{domaine}} = \frac{1}{N_{\mathrm{cycles}}} \sum_{t=1}^{N_{\mathrm{cycles}}} \left( \frac{1}{N_{\mathrm{terre}}} \sum_{i=1}^{N_{\mathrm{terre}}} |\Delta \theta_{1,i}(t)| \right)$$
3. **Moyenne conditionnelle sur les mailles assimilées :**
   $$\overline{\Delta \theta_1}_{\mathrm{assimilated}} = \frac{1}{\sum N_{\mathrm{obs}}(t)} \sum_{t} \sum_{i \in \mathrm{assimilated}} \Delta \theta_{1,i}(t)$$
4. **Tranche d'eau nette écrite (Critère C2 formel) :**
   $$W_{\mathrm{net}} = 1000 \sum_{t=1}^{N_{\mathrm{cycles}}} \sum_{l=1}^4 \Delta z_l \cdot \left( \frac{1}{N_{\mathrm{terre}}} \sum_{i=1}^{N_{\mathrm{terre}}} \Delta \theta_{l,i}(t) \right)$$
5. **Tranche d'eau absolue écrite (Diagnostic de perturbation totale) :**
   $$W_{\mathrm{abs}} = 1000 \sum_{t=1}^{N_{\mathrm{cycles}}} \sum_{l=1}^4 \Delta z_l \cdot \left( \frac{1}{N_{\mathrm{terre}}} \sum_{i=1}^{N_{\mathrm{terre}}} |\Delta \theta_{l,i}(t)| \right)$$
6. **Cumuls positifs ($W^+$) et négatifs ($W^-$) d'eau écrite.**
7. **Tranche d'eau effectivement appliquée aux états :** Rappeler formellement qu'elle n'est pas contenue dans `anlys_incr` et ne peut résulter que d'une fermeture de bilan hydrique pronostique.

### 5.3 Vulnérabilités logicielles identifiées dans `12_evaluate_decision16.py`
L'audit critique du code met en évidence six vulnérabilités devant être impérativement corrigées :
1. **Remplacement silencieux par zéro (l. 104, 106) :** Si une variable de couche est absente ou corrompue dans un fichier NetCDF, le script insère `0.0` sans générer d'alerte bloquante.
2. **Erreurs de lecture silencieuses (l. 122–123, 182–183, 389–390) :** Les blocs `except Exception as e: warnings.warn(...)` interceptent les erreurs d'E/S sans faire échouer l'évaluation, risquant de biaiser les cumuls sur un échantillon tronqué.
3. **Globbing de secours non contraint (l. 81, 136, 297, 364) :** Si le chemin attendu n'est pas trouvé, le script effectue un glob récursif `**` sur l'ensemble du répertoire d'expérience, risquant d'incorporer des fichiers de tests archivés (`archive_filelist_bug/`).
4. **Absence de filtrage temporel strict de 2019 :** Le parseur de date n'interdit pas formellement les fichiers de 2018 (spin-up) ou de 2020 s'ils se trouvent dans le répertoire.
5. **Risque de comptage de cycles dupliqués :** Si plusieurs fichiers d'incrément existent pour le même cycle (ex. re-run partiel), ils sont tous sommés.
6. **Conversion des débits manquants en zéro (l. 379) :** `flow = np.nan_to_num(ds["Streamflow_tavg"][:].filled(0.0))` convertit les valeurs manquantes ou masquées en débit nul au lieu de les propager comme `NaN`, risquant d'artificiellement dégrader ou améliorer le KGE.

---

## 6. Vérification de la Chaîne CDF–QC

### 6.1 Ordonnancement réel des opérations dans le binaire LIS
L'analyse du code source compilé dans `NoahMP_Morocco/src/lisf/lis/` établit l'ordonnancement univoque suivant pour chaque cycle d'assimilation :
```
[1. Lecture fichier HDF5 SMAP] (read_NASASMAPsm.F90)
       │
[2. Sélection orbite AM vs PM] (read_NASASMAPsm.F90:373-393)
       │ (AM descendant 'D' lu en priorité ; PM ascendant 'A' lu seulement si AM absent)
       │ (Garantie stricte : au maximum 1 observation par cellule et par jour)
       ▼
[3. Reprojection EASE-Grid 2.0 (9 km) -> NorthMor (5 km)]
       │ (Plus proche voisin / neighbor_interp)
       ▼
[4. Contrôles qualité natifs SMAP] (read_NASASMAPsm.F90:1152-1161)
       │ - Valeurs manquantes (-9999.0)
       │ - retrieval_qual_flag bit 0 == 0 (observation recommandée)
       │ - VWC <= 5.0 kg/m²
       ▼
       ├──► DAOBS Enregistrement R1 (smobs_unsc : observations non remises à l'échelle)
       │
[5. Remise à l'échelle / CDF matching]
       │ - Pour DA_cdftrain : LIS_rescale_with_CDF_matching (interpolation linéaire 100 bins)
       │ - Pour DA_nocdf et DA_v2 : Aucune transformation (scaling strategy: "none")
       ▼
[6. Contrôles qualité dépendants du modèle Noah-MP] (noahmp401_qc_soilmobs.F90:230-274)
       │ - Précipitation en cours (Rainf_f_tavg > 0)
       │ - Température du sol gelée (SoilTemp_tavg(1) < 273.15 K ou AvgSurfT < 273.15 K)
       │ - Végétation forestière dense (dom_landcover <= 4, MODIS IGBP)
       │ - Neige au sol (SWE > 0 ou Snowcover > 0)
       │ - Couverture végétale excessive (Shdfac > 0.9)
       │ - Dépassement de la porosité saturée (smobs > SMCMAX)
       │ - Point de flétrissement (smobs < SMCWLT) : DÉSACTIVÉ en code Fortran (l. 272-274)
       ▼
       ├──► DAOBS Enregistrement R2 (smobs : observations réellement retenues pour assimilation)
       │
[7. Calcul de l'innovation]
       │ y - H(x) = smobs - ensemble_mean(SH2O_layer1)
       ▼
[8. Filtre de Kalman d'Ensemble (EnKF)] (enkf_Mod.F90)
       │ Calcul du gain K et des incréments d'analyse bruts
       │ Écriture dans anlys_incr_Soil Moisture Layer X_01
       ▼
[9. Application et bornage physique] (noahmp401_setsoilm.F90)
       │ Bornage MIN_THRESHOLD / sm_threshold, règle 50%, recentrage pert_bias_corr
       ▼
[10. Mise à jour des états pronostiques Noah-MP] (SMC et SH2O)
```

### 6.2 Comparabilité entre CDF-train et V2
Un point méthodologique fondamental doit être souligné :
- **Pour `DA_cdftrain_2019` :** La remise à l'échelle CDF matching est effectuée **dans LIS à l'étape 5**, après la lecture et avant les filtres modèle. Elle projette SMAP directement dans la gamme dynamique de Noah-MP (entre point de flétrissement et saturation).
- **Pour `DA_v2_2019` :** La correction V2 est effectuée **hors-ligne avant injection dans LIS**. Lors de sa préparation (`scripts/prepare_da_v2_obs_2019.py`), les observations ont été pré-filtrées par les masques non-wilt de Phase 1. Dans LIS, V2 entre avec `scaling: "none"`.
- **Étape du point de flétrissement :** En LIS Fortran, le filtre `SMCWLT` est désactivé (`l. 272-274, 0 obs rejetées`). Les deux chaînes sont donc soumises aux mêmes filtres en ligne (pluie, gel, forêt, neige, saturation). La comparaison des observations assimilées dans DAOBS R2 est rigoureusement équitable.

### 6.3 Définition formelle des unités d'observation
Pour éviter toute confusion dans les métriques :
- **Cellule-passage :** Intersection d'une maille du domaine et d'une orbite (AM ou PM).
- **Cellule-jour :** Maille observée au cours d'une journée calendaire (AM en priorité, ou PM si AM absent). Maximum $16\,030$ par jour.
- **Cycle EnKF :** Instant temporel d'assimilation (06h, 07h, 18h, 19h UTC).
- **Observation assimilée :** Maille d'un cycle franchissant tous les filtres et entrant dans le calcul du filtre EnKF (enregistrement R2 de DAOBS).

---

## 7. Audit du Protocole HyMAP2 et du Critère C3

### 7.1 Architecture de routage HyMAP2
Le protocole de routage hydraulique pour l'année pilote 2019 s'appuie sur l'architecture validée dans P1 :
- **Version :** Stand-alone HYMAP2 router (`Routing model: "HYMAP2 router"`).
- **Méthode :** Onde cinématique (`kinematic`), pas de temps constant de 15 minutes, écriture journalière (`1da`).
- **Processus actifs :** Dynamique de plaine d'inondation activée (`HYMAP2 floodplain dynamics: 1`), réservoir linéaire activé (`HYMAP2 routing model linear reservoir flag: 1`), évaporation en cours de route désactivée (`none`).
- **Restart hydraulique commun :** Démarrage en mode `restart` depuis l'état stabilisé au 2018-12-31 23:45 UTC :
  `experiments/NorthMor/routing/output/OPL_2016_2020_corrigee/ROUTING/201812/LIS_RST_HYMAP2_router_201812312345.d01.nc`.
- **Grille de routage et remapping :**
  * La grille de surface Noah-MP est de $121 \times 181$ à pas nodal de 0,05°.
  * La grille de routage HyMAP2 est de $120 \times 180$ centrée sur les mailles.
  * Le script `remap_runoff_da_*.py` applique une **interpolation conservative à 4 points** sur $Q_s$ (ruissellement de surface) et $Q_{sb}$ (drainage sous-terrain) :
    $$Q_{\mathrm{tgt}} = 0{,}25 \cdot (Q_{i,j} + Q_{i+1,j} + Q_{i,j+1} + Q_{i+1,j+1})$$
    assurant une conservation spatiale rigoureuse des volumes d'eau avant injection dans HyMAP2.

### 7.2 Définition des stations du critère C3
Le critère $C_3$ exige :
$$\overline{\mathrm{KGE}}_{\mathrm{V2}} \ge \overline{\mathrm{KGE}}_{\mathrm{cdftrain}} - 0{,}05$$
calculé sur la moyenne des stations hydrométriques indépendantes du bassin du Bouregreg :
1. **Lalla Chafia (`b_l_chafia`) :** Cours principal amont du Bouregreg ($3\,341{,}6\,\mathrm{km}^2$), pas journalier.
2. **Sidi Jabeur (`b_s_jabeur`) :** Sous-bassin du Grou ($3\,138{,}5\,\mathrm{km}^2$), pas journalier.
3. **Ain Loudah (`b_a_loudah`) :** Sous-bassin de la Mellah ($697{,}5\,\mathrm{km}^2$), pas journalier.

**Justification de l'indépendance et exclusion du doublon :**
- Ces trois stations contrôlent trois sous-bassins géographiquement distincts en amont de leurs confluences et de la retenue SMBA.
- La station **`b_s_cherif`** (S.M. Cherif) est **formellement exclue** de la moyenne $C_3$ car elle constitue un **doublon strict à 100 %** de la station `b_a_loudah` (même pixel de sortie HyMAP et même cours d'eau dans la matrice LDT).
- Les trois sous-bassins partagent le même forçage climatique régional (MERRA2/IMERG) ; l'indépendance est donc une indépendance de **séries temporelles hydrométriques distinctes**, et non une indépendance statistique totale de bassins non corrélés.

### 7.3 Audit de l'extraction des débits dans `12_evaluate_decision16.py`
1. **Unités :** `Streamflow_tavg` dans HyMAP2 est en $\mathrm{m}^3/\mathrm{s}$, strictement identique aux observations ABH (`q_m3s`).
2. **Décalage temporel d'un jour (l. 376) :**
   `sim_dt = file_dt - datetime.timedelta(days=1)`.
   Ce décalage est **méthodologiquement parfaitement justifié** : dans LIS, le fichier journalier écrit à `00:00:00` du jour $J+1$ contient la moyenne temporelle intégrée sur les 24 heures du jour $J$.
3. **Traitement des données manquantes :**
   L'instruction `np.nan_to_num(ds["Streamflow_tavg"][:].filled(0.0))` doit être sécurisée pour ne pas remplacer des jours entiers de simulation corrompus par un débit nul.

---

## 8. Disponibilité des Diagnostics Secondaires

L'inspection de [`scripts/12_evaluate_decision16.py`](file:///home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling/scripts/12_evaluate_decision16.py) permet d'établir la disponibilité réelle des diagnostics prescrits par la Décision 16 :

| Diagnostic Secondaire | Statut dans le Script | Fonction Associée | Remarque / Disponibilité |
| :--- | :---: | :--- | :--- |
| **Innovations EnKF (moyenne, écart-type, normalisé)** | **Calculé** | `compute_innovations_for_experiment` | Extrait de `innov_01` et `forecast_sigma_01` |
| **Autocorrélation lag-1 des innovations** | **Calculé** | `aggregate_innovations_by_period` | Calculé sur la série journalière (`daily_series.autocorr(lag=1)`) |
| **Nombre d'observations assimilées** | **Calculé** | `aggregate_innovations_by_period` | Somme des mailles valides par cycle (`tot_obs`) |
| **Ruissellement total annuel Noah-MP ($Q_s + Q_{sb}$)** | **Calculé** | `compute_noahmp_runoff_budget` | Intégration temporelle et spatiale en mm/an |
| **KGE journalier Bouregreg (C3)** | **Calculé** (si HyMAP présent) | `evaluate_streamflow_for_experiments` | 3 stations indépendantes (Lalla Chafia, Sidi Jabeur, Ain Loudah) |
| **KGE mensuel du Sebou** | **Calculé** (si HyMAP présent) | `evaluate_streamflow_for_experiments` | Agrégation mensuelle pour stations non journalières |
| **Découpage saisonnier (DJF, MAM, JJA, SON)** | **Calculé** | `aggregate_increments_by_period` | Découpage standard préenregistré |
| **Période Février–Décembre 2019** | **Calculé** | `aggregate_increments_by_period` | Exclut le mois de spin-up de janvier |
| **Corrélation ET contre GLEAM v4.3a** | **Différé (NaN)** | `build_decision16_summary_table` | Marqué `Statut: Différé`, renvoie `np.nan` |
| **Corrélation RZSM contre ASCAT SWI T=20** | **Différé (NaN)** | `build_decision16_summary_table` | Marqué `Statut: Différé`, renvoie `np.nan` |
| **Bilan hydrique complet ($P - E - Q - \Delta S$)** | **Partiel** | Uniquement $Q$ calculé | L'évaporation et la variation de stock ne sont pas bouclées |

---

## 9. Préparation de la Prochaine Exécution

### 9.1 Statut actuel des scripts et ordonnanceurs
- `scripts/check_obs_source_2019.py` : Exécuté sur janvier 2019 (100 % conforme). En attente d'exécution complète sur les 12 mois.
- `jobs/run_auto_remap_and_route_2019.sh` : Prêt, non soumis.
- `scripts/auto_remap_and_route_2019.py` : Prêt, non lancé.
- Scripts de remapping `remap_runoff_da_*.py` : Prêts dans `NoahMP_Morocco/experiments/NorthMor/routing/scripts/`.
- Scripts SLURM HyMAP `run_hymap2_da_*.sh` : Prêts dans `NoahMP_Morocco/experiments/NorthMor/routing/jobs/`.
- `scripts/12_evaluate_decision16.py` : Requiert les corrections techniques identifiées avant exécution du verdict.

### 9.2 Commandes ordonnancées pour l'étape suivante (Phase 03)
Une fois les corrections techniques validées par l'utilisateur, l'exécution complète devra être réalisée selon la séquence stricte suivante :

```bash
# Étape 1 : Contrôle d'intégrité de la source des observations sur l'ensemble des 12 mois
python3 scripts/check_obs_source_2019.py

# Étape 2 : Remapping conservatif du ruissellement (Qs/Qsb) vers la grille HyMAP (180x120)
python3 /home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/NoahMP_Morocco/experiments/NorthMor/routing/scripts/remap_runoff_da_nocdf_2019.py
python3 /home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/NoahMP_Morocco/experiments/NorthMor/routing/scripts/remap_runoff_da_cdftrain_2019.py
python3 /home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/NoahMP_Morocco/experiments/NorthMor/routing/scripts/remap_runoff_da_v2_2019.py

# Étape 3 : Soumission des 3 jobs HyMAP2 (partition compute Toubkal)
sbatch /home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/NoahMP_Morocco/experiments/NorthMor/routing/jobs/run_hymap2_da_nocdf_2019.sh
sbatch /home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/NoahMP_Morocco/experiments/NorthMor/routing/jobs/run_hymap2_da_cdftrain_2019.sh
sbatch /home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/NoahMP_Morocco/experiments/NorthMor/routing/jobs/run_hymap2_da_v2_2019.sh

# Étape 4 : Contrôle de l'intégrité des débits simulés (365 fichiers par expérience)
ls -1 /home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/NoahMP_Morocco/experiments/NorthMor/routing/output/P3_2019/*/ROUTING/**/*.nc | wc -l

# Étape 5 : Évaluation formelle de la Décision 16 (après validation des corrections du script)
python3 scripts/12_evaluate_decision16.py \
    --hymap-dir /home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/NoahMP_Morocco/experiments/NorthMor/routing/output/P3_2019
```

---

## 10. Commandes Git Proposées pour Clôturer la Phase 02

Conformément à la règle de non-exécution des opérations d'écriture Git :
```bash
# Inspection de l'état
git status

# Indexation des 3 documents d'audit corrigés et du présent rapport méthodologique
git add docs/P3_PROJECT_STATUS.md docs/P3_GIT_AUDIT.md docs/P3_HANDOFF.md docs/P3_DECISION16_METHODOLOGICAL_AUDIT.md docs/P3_DECISION16_METHODODOLOGICAL_AUDIT.md

# Commit formel de documentation et garde-fous méthodologiques
git commit -m "docs(p3): phase 02 Decision 16 methodological safeguards and audit reconciliations"
```
*Note : Le tag `decision15-pre2020` demeure strictement inchangé sur le commit `c5c2318`.*

---

## 11. Verdict Méthodologique Formel

### **VERDICT : CORRECTIONS REQUIRED**

### Justification précise et détaillée :
Le lancement immédiat du calcul du verdict de la Décision 16 est suspendu en raison des quatre constats techniques et méthodologiques majeurs suivants :
1. **Ambiguïté d'agrégation spatiale dans le calcul de $C_2$ ($W_{\mathrm{assim}}$) :**
   La formulation actuelle du script d'évaluation [`scripts/12_evaluate_decision16.py`](file:///home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling/scripts/12_evaluate_decision16.py) ne distingue pas formellement la moyenne conditionnelle sur mailles mises à jour et la tranche d'eau équivalente moyenne sur le domaine fixe de $16\,030$ mailles, et ne sépare pas le cumul net compensé du cumul absolu des perturbations.
2. **Non-mesurabilité des incréments effectivement appliqués dans `anlys_incr` :**
   Comme prouvé par les rapports P1 (`REPORT_A4c.md` et `REPORT_A6b.md`) et confirmé par l'identité du binaire LIS, les fichiers `anlys_incr` contiennent l'incrément brut non contraint de l'EnKF, et non l'eau réellement appliquée après le passage dans `NoahMP401_setsoilm.F90`. Évaluer un bilan d'eau sans consigner cette distinction méthodologique induirait une fausse équivalence physique.
3. **Chaîne hydraulique non encore exécutée :**
   Les scripts de remapping conservatif et les trois simulations HyMAP2 n'ont pas encore été lancés sur Toubkal ; le critère $C_3$ ne peut être évalué à cet instant.
4. **Vulnérabilités de robustesse logicielle :**
   Le remplacement silencieux de couches manquantes par zéro, l'absence de filtrage strict sur l'année 2019 et la conversion de débits manquants en zéro (`np.nan_to_num`) doivent être rectifiés et validés avant l'exécution du verdict final.

Le projet est méthodologiquement prêt à recevoir les corrections techniques du script d'évaluation et à déclencher la chaîne de routage dès validation par l'utilisateur.
