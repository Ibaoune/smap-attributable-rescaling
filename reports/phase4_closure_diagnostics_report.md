# Bloc 2 — Diagnostics de fermeture du bilan d'eau (`ENS_OL_2019`, `ENS_OL_nostpert_201901`, `OL_p1`, `REPORT_A6b`)

- Statut : diagnostic post hoc, non décisionnel.
- Pré-enregistrement : `docs/decisions.md` (commit `a3fe4a8`).
- Table numérique complète : `reports/phase4_closure_diagnostics_2019.csv`.

## 2a. Configuration des perturbations et code Fortran LIS (chemins et lignes)

### Fichier `data/pert_package/noahmp_sm_pertattribs.txt`
```text
#perttype  std    std_max   zeromean  tcorr  xcorr ycorr ccorr
Soil Moisture Layer 1
  0  0.004    2.5             1        43200   0    0    1.0 0.0 0.0 0.0
Soil Moisture Layer 2
  0  0.00     2.5       1        43200   0    0    0.0 1.0 0.0 0.0
Soil Moisture Layer 3
  0  0.00     2.5       1        43200   0    0    0.0 0.0 1.0 0.0
Soil Moisture Layer 4
  0  0.00     2.5       1        43200   0    0    0.0 0.0 0.0 1.0
```

### Fichier `data/pert_package/forcing_pertattribs.txt`
```text
#ptype   std   std_max   zeromean   tcorr   xcorr   ycorr   ccorr
Incident Shortwave Radiation Level 001
 1       0.30    2.5        1       86400     0       0      1.0  -0.8
Rainfall Rate Level 001
 1       0.50    2.5        1       86400     0       0     -0.8   1.0
```

### Fichier `data/pert_package/noahmp_sm_attribs.txt`
```text
#nfields
4
#name  varmin  varmax  
Soil Moisture Layer 1
  0.01 0.55   
Soil Moisture Layer 2
  0.01 0.55 
Soil Moisture Layer 3
  0.01 0.55 
Soil Moisture Layer 4
  0.01 0.55
```

### Chaîne d'appels Fortran dans `NoahMP_Morocco/src/lisf/lis/`
- `core/LIS_readConfig.F90:793` : `LIS_rc%pert_bias_corr = 1` est forcé en dur (les lignes 794–798 lisant `Apply perturbation bias correction:` sont commentées).
- `core/LIS_lsmMod.F90:703-775` (`LIS_lsm_perturb_states`) : déclenché toutes les 3 h (`State perturbation frequency: "3hr"`) lorsque `LIS_rc%perturb_state(k) /= "none"` (l. 746–748) :
  1. `l. 752` : `call perturbmethod("GMAO scheme", 2, n, k, LIS_LSM_State, LIS_LSM_Pert_State)` ;
  2. `l. 760` : `call lsmdagetstatevar(...)` (`surfacemodels/land/noahmp.4.0.1/da_soilm/noahmp401_getsoilm.F90`) ;
  3. `l. 762` : `call applyLSMPert(...)` (`core/LIS_lsmMod.F90:1181-1231`) : si `LIS_rc%pert_bias_corr == 1` (l. 1189, 1210), le dernier membre (`m = nxx`) reste non perturbé et les `nxx - 1` membres perturbés sont recentrés autour de ce membre non perturbé (l. 1214–1228) ;
  4. `l. 766` : `call lsmdaqcstate(...)` → `surfacemodels/land/noahmp.4.0.1/da_soilm/noahmp401_qcsoilm.F90:65-77` : écrêtage (`clamping`) de la couche 1 uniquement (`soilm1`) aux bornes `[smmin1, smmax1] = [0.01, 0.55]` issues de `noahmp_sm_attribs.txt` (couches 2–4 commentées) ;
  5. `l. 768` : `call lsmdasetstatevar(...)` → `surfacemodels/land/noahmp.4.0.1/da_soilm/noahmp401_setsoilm.F90:66,137-209,332-470` : bornes `MIN_THRESHOLD = 0.02` (l. 66) et `sm_threshold = SMCMAX_TABLE(SOILTYP) - 0.02` (l. 139), règle des 50 % des membres (l. 205), remplacement des membres hors bornes par `(MaxEnsSM + MinEnsSM)/2` (l. 340–354), ou branche `pert_bias_corr == 1` (l. 361–470) réajustant les 19 membres perturbés vers le membre 20 non perturbé.

## 2b. Test LIS 1 mois sans perturbations d'état (`ENS_OL_nostpert_201901`, janvier 2019)

- Différence de précipitation janvier 2019 (`ENS_OL_nostpert_201901` − `ENS_OL_2019`) : écart maximal pixel×jour = `0.000e+00` kg/m²/s, `ΔP = +0.000000` mm.

### Différence exacte de configuration LIS (`diff -u`)
```diff
--- experiments/da_v2/ENS_OL_2019/generated/configs/lis_ENS_OL_2019_2019-01.config
+++ experiments/da_v2/ENS_OL_nostpert_201901/generated/configs/lis_ENS_OL_nostpert_201901.config
@@ -38,8 +38,8 @@
 Ending minute:                          00
 Ending second:                          00
 Undefined value:                       -9999
-Output directory:                       "/srv/lustre01/project/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling/experiments/da_v2/ENS_OL_2019/output/2019-01"
-Diagnostic output file:                 "/srv/lustre01/project/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling/experiments/da_v2/ENS_OL_2019/logs/012019/lislog_2019-01"
+Output directory:                       "/srv/lustre01/project/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling/experiments/da_v2/ENS_OL_nostpert_201901/output/2019-01"
+Diagnostic output file:                 "/srv/lustre01/project/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling/experiments/da_v2/ENS_OL_nostpert_201901/logs/012019/lislog_2019-01_run2"
 Number of ensembles per tile:           20
 
 #The following options are used for subgrid tiling based on vegetation
@@ -165,7 +165,7 @@
 Emissivity data source:                 none
 
 Forcing perturbation algorithm:           "GMAO scheme"
-State perturbation algorithm:             "GMAO scheme"
+State perturbation algorithm:             "none"
 Observation perturbation algorithm:       "GMAO scheme"
 
 Perturbations start mode:                 "coldstart"
```

### Comparaison janvier 2019 (`reports/phase4_closure_diagnostics_2019.csv`)

| Run | Membres | Pert. état | Pert. forçage | P (mm) | ET (mm) | Qs (mm) | Qsb (mm) | ΔS_soil (mm) | ΔS_WA (mm) | ΔS_tot (mm) | R (mm) |
|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| ENS_OL_nostpert_201901 | 20 | none | GMAO scheme | 9.299 | 13.849 | 0.450 | 1.273 | -5.703 | -0.278 | -5.942 | +0.332 |
| ENS_OL_2019 | 20 | GMAO scheme | GMAO scheme | 9.299 | 16.917 | 0.451 | 1.276 | -4.856 | -0.318 | -5.136 | +4.209 |
| OL_p1 | 1 | none | none | 9.273 | 13.473 | 0.426 | 1.036 | -4.929 | -0.424 | -5.317 | +0.344 |

## 2c. Fermeture mensuelle et annuelle 2019 de `OL_p1` déterministe (`reports/phase4_closure_diagnostics_2019.csv`)

| Run | Période | P (mm) | ET (mm) | Qs (mm) | Qsb (mm) | ΔS_soil (mm) | ΔS_WA (mm) | ΔS_tot (mm) | R (mm) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| OL_p1 | 2019-01 | 9.273 | 13.473 | 0.426 | 1.036 | -4.929 | -0.424 | -5.317 | +0.344 |
| OL_p1 | 2019-02 | 11.530 | 19.436 | 0.428 | 0.908 | -8.462 | -0.443 | -8.955 | +0.287 |
| OL_p1 | 2019-03 | 34.806 | 26.638 | 0.790 | 0.965 | +7.403 | -0.715 | +6.725 | +0.313 |
| OL_p1 | 2019-04 | 27.133 | 38.735 | 0.727 | 0.882 | -12.228 | -0.606 | -12.868 | +0.344 |
| OL_p1 | 2019-05 | 7.406 | 30.274 | 0.130 | 0.869 | -22.863 | -0.615 | -23.481 | +0.386 |
| OL_p1 | 2019-06 | 3.967 | 17.052 | 0.075 | 0.792 | -12.940 | -0.616 | -13.556 | +0.396 |
| OL_p1 | 2019-07 | 4.787 | 10.335 | 0.082 | 0.774 | -5.373 | -0.602 | -5.975 | +0.430 |
| OL_p1 | 2019-08 | 10.094 | 9.582 | 0.161 | 0.736 | +0.624 | -0.558 | +0.065 | +0.449 |
| OL_p1 | 2019-09 | 12.378 | 15.933 | 0.209 | 0.682 | -3.492 | -0.503 | -3.995 | +0.451 |
| OL_p1 | 2019-10 | 19.596 | 10.177 | 0.476 | 0.678 | +9.233 | -0.490 | +8.743 | +0.479 |
| OL_p1 | 2019-11 | 19.987 | 9.341 | 0.633 | 0.633 | +10.289 | -0.434 | +9.860 | +0.480 |
| OL_p1 | 2019-12 | 23.173 | 12.970 | 0.738 | 0.635 | +9.704 | -0.390 | +9.320 | +0.489 |
| OL_p1 | Annuel_2019 | 184.131 | 213.946 | 4.876 | 9.589 | -33.034 | -6.396 | -39.432 | +4.848 |
| ENS_OL_2019 | Annuel_2019 | 184.596 | 276.951 | 5.055 | 11.276 | -32.655 | -6.563 | -39.220 | +69.466 |

## 2d. Formule utilisée dans P1 (`REPORT_A6b.md`) pour l'eau appliquée

- Rapport P1 : `NoahMP_Morocco/paper1/REPORT_A6b.md` (table section 3.2, l. 47 : `DA_nocdf 2019 Domaine complet`, `written_incr_total_net_mm = -68.747`, `applied_increment_mm = 19.37`, `diff_written_minus_applied_mm = -88.117`).
- Script d'assemblage : `NoahMP_Morocco/paper1/scripts/step_a6b_corrections_increments_and_wapor.py:46,195` lit `applied_increment_mm` dans `NoahMP_Morocco/paper1/tables/A6_annual_budget.csv`.
- Script producteur de `A6_annual_budget.csv` : `NoahMP_Morocco/paper1/scripts/step_a6_interannual_variability.py:429-433` :
```python
residu = val_p - val_et - val_qs - val_qsb - val_d_tot
if r in ["DA_nocdf", "DA_cdf"]:
    applied_incr = -residu
else:
    applied_incr = "absent"
```
- Soustraction d'un ensemble non assimilé (`ENS_OL`) : **non** (`applied_increment_mm` est calculé directement comme `-residu = ΔS + ET + Q - P`, soit `R_DA`, sans soustraction de `R_ENS_OL`). De plus, `val_p` utilise `Rainf_f_tavg` (l. 376) et `d_tot` n'inclut pas `WSLAKE` (l. 409–413).
