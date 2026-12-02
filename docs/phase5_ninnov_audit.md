# Bloc 7 — Définition exacte de `ninnov` (innovation normalisée) dans LIS EnKF

Audit en lecture seule du code source Fortran de LISF 7.5 utilisé par P1 et P3 (`NoahMP_Morocco/src/lisf/lis/`).

## 1. Formule exacte

Pour chaque point de grille d'observation $i$ où l'assimilation est active (`Observations(i)%assim == .true.`), la variable `ninnov_01` écrite dans les fichiers d'innovations EnKF est définie par :

$$\mathrm{ninnov}_i = \frac{y_i - \overline{H(x^f)}_i}{\sqrt{\mathrm{Var}_{\mathrm{ens}}\!\left(H(x^f)_i\right) + \sigma_{\mathrm{obs},i}^2}}$$

où :
- **Numérateur (innovation brute `innov_01`)** :
  $$\mathrm{innov}_i = y_i - \frac{1}{N_{\mathrm{ens}}} \sum_{m=1}^{N_{\mathrm{ens}}} H(x^f)_{i,m}$$
- **Dénominateur** :
  $$\sigma_{\mathrm{innov},i} = \sqrt{\mathrm{diag}(H P^f H^T)_i + R_{ii}} = \sqrt{\mathrm{Var}_{\mathrm{ens}}\!\left(H(x^f)_i\right) + \sigma_{\mathrm{obs},i}^2}$$
- **Représentation de l'incertitude de prévision $\mathrm{diag}(H P^f H^T)_i$** : variance empirique non biaisée (dénominateur $N_{\mathrm{ens}} - 1$) des $N_{\mathrm{ens}} = 20$ membres d'ensemble de l'opérateur d'observation $H(x^f)_{i,m}$ (`Obs_pred(i, :)`), bornée inférieurement à `0.0` contre les erreurs d'arrondi :
  $$\mathrm{Var}_{\mathrm{ens}}\!\left(H(x^f)_i\right) = \max\!\left(\frac{\sum_{m=1}^{N_{\mathrm{ens}}} A_{i,m}^2 - \frac{1}{N_{\mathrm{ens}}}\left(\sum_{m=1}^{N_{\mathrm{ens}}} A_{i,m}\right)^2}{N_{\mathrm{ens}} - 1},\; 0.0\right)$$
- **Opérateur d'observation $H(x^f)$** : humidité totale de la couche 1 de sol Noah-MP 4.0.1 (`smc(1)`, 0–10 cm), convertie de l'espace des tuiles vers l'espace d'ensemble des observations sans mise à l'échelle additionnelle (`#if 0` désactive la mise à l'échelle linéaire et ANN).
- **Erreur d'observation $\sigma_{\mathrm{obs},i}$** : écart-type prescrit par `smap_pertattribs.txt` ($\sigma_{\mathrm{obs}} = 0.04\text{ m}^3/\text{m}^3$, perturbation additive `perttype = 0`).
- **Points non assimilés** : lorsque `Observations(i)%assim` est `.false.`, `norm_innov(i)`, `innov(i)` et `forecast_var(i)` reçoivent `LIS_rc%udef` (`-9999.0`).

## 2. Chemins et numéros de lignes exacts (Fortran et configuration)

| Élément | Fichier source | Lignes | Extrait / Détail |
|---|---|---|---|
| Calcul de `innov`, `forecast_var`, `std_innov` et `norm_innov` | `NoahMP_Morocco/src/lisf/lis/dataassim/algorithm/enkf/enkf_Mod.F90` | `428–447` | `innov = Observations(i)%value - sum(Obs_pred(i,:))/real(LIS_rc%nensem(n))` (l. 431–432) ; `call row_variance(1, LIS_rc%nensem(n), Obs_pred(i,:), std_innov(1))` (l. 434) ; `enkf_struc(n,k)%forecast_var(i) = std_innov(1)` (l. 436) ; `std_innov = std_innov + (Observations(i)%std)**2` (l. 437) ; `std_innov = sqrt(std_innov)` (l. 438) ; `enkf_struc(n,k)%norm_innov(i) = innov/std_innov(1)` (l. 439) |
| Variance d'ensemble `row_variance` | `NoahMP_Morocco/src/lisf/lis/dataassim/algorithm/enkf/my_matrix_functions.F90` | `33–77` | `N_real_minus_one = real(N-1)` (l. 59) ; `var(i) = (x2 - (sum(A(i,:))**2)/N_real)/N_real_minus_one` (l. 68) ; `var = max(var, 0.)` (l. 75) |
| Opérateur d'observation `Obs_pred` (Noah-MP 4.0.1) | `NoahMP_Morocco/src/lisf/lis/surfacemodels/land/noahmp.4.0.1/da_soilm/noahmp401_getsmpred.F90` | `20–63` | `smc1(t) = noahmp401_struc(n)%noahmp401(t)%smc(1)` (l. 55–57) ; `call LIS_convertPatchSpaceToObsEnsSpace(n, k, LIS_rc%lsm_index, smc1, obs_pred)` (l. 58–61) ; bloc de scaling désactivé par `#if 0` (l. 63) |
| Affectation de `Observations(t)%std` | `NoahMP_Morocco/src/lisf/lis/dataassim/algorithm/enkf/enkf_Mod.F90` | `1493–1513` | `Observations(t)%value = value(t)` (l. 1505) ; `Observations(t)%std = std(t)` (l. 1506) ; `Observations(t)%assim = .true.` si `assimflag(t) == 1` (l. 1508–1512) |
| Écriture NetCDF de `ninnov_01`, `innov_01`, `forecast_sigma_01` | `NoahMP_Morocco/src/lisf/lis/dataassim/algorithm/enkf/enkf_Mod.F90` | `730–849` | `varname = "ninnov_"//trim(finst)` (l. 731) ; `call LIS_writevar_innov(ftn, n, k, ninnov_id, enkf_struc(n,k)%norm_innov)` (l. 840–841) ; `forecast_sigma_01` écrit la **variance** `forecast_var` (l. 812, 847–848) |
| Paramètre $\sigma_{\mathrm{obs}}$ SMAP | `NoahMP_Morocco/data/pert_package/smap_pertattribs.txt` | `1–3` | `SMAP(NASA) soil moisture` : `perttype = 0`, `std = 0.04`, `std_max = 2.5`, `zeromean = 1`, `tcorr = 43200` |
| Activation de la sortie innovations | `experiments/da_v2/DA_v2_2019/generated/configs/lis_DA_v2_2019_2019-01.config` | `43, 80, 185` | `Number of ensembles per tile: 20` (l. 43) ; `Data assimilation output innovations: 1` (l. 80) ; `Observation perturbation attributes file: "./data/pert_package/smap_pertattribs.txt"` (l. 185) |
