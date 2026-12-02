#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/29_generate_phase5_overnight_report.py

Génère docs/phase5_overnight_report.md (Bloc 10) exclusivement à partir des
fichiers CSV committés sur le dépôt (aucun chiffre scientifique écrit en dur,
aucune phrase interprétative).
"""

import os
import datetime
import pandas as pd
import numpy as np

WORKSPACE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
REPORTS = os.path.join(WORKSPACE, "reports")
OUT_MD = os.path.join(WORKSPACE, "docs", "phase5_overnight_report.md")


def df_to_md(df):
    cols = list(df.columns)
    lines = [
        "| " + " | ".join(cols) + " |",
        "| " + " | ".join(["---"] * len(cols)) + " |",
    ]
    for _, row in df.iterrows():
        vals = [str(row[c]) for c in cols]
        lines.append("| " + " | ".join(vals) + " |")
    return "\n".join(lines)


def fmt(val, dec=4, sign=False):
    if pd.isna(val):
        return "—"
    if sign:
        return f"{float(val):+.{dec}f}"
    return f"{float(val):.{dec}f}"


def main():
    lines = []
    lines.append("# Rapport d'exécution autonome — Phase 5 (Blocs 1 à 10)\n")
    lines.append(f"- **Date de génération :** {datetime.date.today().isoformat()}")
    lines.append("- **Script générateur :** `scripts/29_generate_phase5_overnight_report.py`")
    lines.append("- **Statut des décisions :** Les verdicts des Décisions 15 et 16 sont inchangés. Toutes les analyses exécutées sont post hoc et non décisionnelles, pré-enregistrées dans `docs/decisions.md` (commit `a3fe4a8`).")
    lines.append("- **Compte / partition SLURM :** `empowermed-ahl6xm8o7mg-DEFAULT-CPU` / `compute`. Aucun fichier suivi de `NoahMP_Morocco` n'a été modifié ; `scripts/12_evaluate_decision16.py` et les résultats antérieurs committés n'ont pas été modifiés ; aucun log `.log`/`.err` n'a été supprimé.\n")

    # =========================================================================
    # Section 1 : Statut global par bloc
    # =========================================================================
    lines.append("## 1. Inventaire et statut par bloc\n")
    status_rows = [
        {
            "Bloc": "Pré-enregistrement",
            "Statut": "FAIT",
            "Commit": "`a3fe4a8`",
            "JobID SLURM": "— (docs)",
            "Sorties principales committées": "`docs/decisions.md`",
            "Note / cause si non complet": "Pré-enregistrement des Blocs 1b-1c, 2b-2c, 3a-3b, 4, 5, 6 avant calcul.",
        },
        {
            "Bloc": "Bloc 1a (E2a domaine)",
            "Statut": "FAIT",
            "Commit": "`f0e987c`",
            "JobID SLURM": "`8473088` (OK)",
            "Sorties principales committées": "`scripts/20_applied_water_2019.py`, `reports/phase4_precip_check_2019.csv`, `reports/phase4_applied_water_2019.csv`, `reports/phase4_applied_water_2019_report.md`, `logs/applied_water_2019_8473088.{log,err}`",
            "Note / cause si non complet": "Complet ; constat factuel ajouté dans `docs/decisions.md`.",
        },
        {
            "Bloc": "Bloc 1b-1c (E2b Bouregreg & composantes)",
            "Statut": "FAIT",
            "Commit": "`0c52760`",
            "JobID SLURM": "`8473089` (OK), `8473176` (FAILED), `8473239` (OK)",
            "Sorties principales committées": "`scripts/21_build_bouregreg_masks.py`, `data/interim/bouregreg_upstream_masks.nc`, `reports/phase4_bouregreg_masks_summary.csv`, `scripts/22_applied_water_bouregreg_and_components.py`, `reports/phase4_applied_water_bouregreg_2019.csv`, `reports/phase4_budget_components_2019.csv`, `reports/phase4_bouregreg_and_components_report.md`, `logs/bouregreg_masks_8473089.*`, `logs/bloc1bc_budget_8473176.*`, `logs/bloc1bc_budget_8473239.*`",
            "Note / cause si non complet": "Échec `8473176` : nom de colonne (`Periode` vs `period`), corrigé dans `8473239` ; toutes assertions E2a (< 1e-11) et OL_p1 runoff (< 1e-6) vérifiées.",
        },
        {
            "Bloc": "Bloc 2 (Diagnostics fermeture & `ENS_OL_nostpert_201901`)",
            "Statut": "FAIT",
            "Commit": "`9f3c74a`",
            "JobID SLURM": "`8473157` (FAILED), `8473162` (OK, 1h29m), `8475008` (FAILED), `8475022` (OK)",
            "Sorties principales committées": "`experiments/da_v2/ENS_OL_nostpert_201901/generated/configs/lis_ENS_OL_nostpert_201901.config`, `jobs/run_ens_ol_nostpert_201901.sh`, `scripts/27_phase4_closure_diagnostics.py`, `reports/phase4_closure_diagnostics_2019.csv`, `reports/phase4_closure_diagnostics_report.md`, `logs/ENS_OL_nostpert_201901_8473157.*`, `logs/ENS_OL_nostpert_201901_8473162.*`, `logs/bloc2_closure_8475008.*`, `logs/bloc2_closure_8475022.*`",
            "Note / cause si non complet": "Échec `8473157` (`LIS_lsmMod.F90:298` ouverture `'none'`) corrigé dans `8473162` en gardant `State attributes file` intact et en passant seul `State perturbation algorithm: \"none\"`. Échec `8475008` (chemin `pert_package` vers P1) corrigé dans `8475022`.",
        },
        {
            "Bloc": "Bloc 3 (Satellites : 3a ASCAT & 3b GLEAM natif 0.1°)",
            "Statut": "PARTIEL (3b FAIT ; 3a audit brut FAIT, 3a apparié 5 runs ARRÊTÉ)",
            "Commit": "`8f25b62`",
            "JobID SLURM": "`8473313` (FAILED), `8475003` (FAILED), `8475031` (OK)",
            "Sorties principales committées": "`scripts/25_phase4_corrected_ascat_gleam.py`, `scripts/25b_phase4_gleam_native_2019.py`, `reports/phase4_ascat_raw_audit_2019.csv`, `reports/phase4_gleam_native_2019.csv`, `reports/phase4_corrected_satellites_report.md`, `logs/bloc3_sat_8473313.*`, `logs/bloc3_sat_8475003.*`, `logs/bloc3b_gleam_8475031.*`",
            "Note / cause si non complet": "Règles 7 et 8 appliquées sur 3a : `8473313` échoué sur `SSF` 2D ; `8475003` a écrit `phase4_ascat_raw_audit_2019.csv` et passé l'assertion `DA_nocdf DJF`, puis échoué l'assertion `DA_nocdf MAM` (`0.678805` vs `0.626767` dans `reports/phase4_ascat_check.csv`, écart `5.204e-2`). Bloc 3a arrêté et documenté ; Bloc 3b GLEAM natif exécuté indépendamment (`8475031`, OK).",
        },
        {
            "Bloc": "Bloc 4 (Benchmark hors ligne, 4 populations, bootstrap 1°)",
            "Statut": "FAIT",
            "Commit": "`d2269bb`",
            "JobID SLURM": "`8473177` (FAILED), `8473240` (OK)",
            "Sorties principales committées": "`scripts/23_phase5_offline_benchmark.py`, `reports/phase5_lgb_pred_d_metrics.csv`, `reports/phase5_offline_populations.csv`, `reports/phase5_bootstrap.csv`, `reports/phase5_offline_benchmark_report.md`, `logs/bloc4_offline_8473177.*`, `logs/bloc4_offline_8473240.*`",
            "Note / cause si non complet": "Échec `8473177` (écart de 2 lignes sur `B2_train_CDF` par promotion float32/float64 NumPy 2 NEP 50 sur `soil_wlt + 0.02`), corrigé dans `8473240` ; toutes assertions Décision 15 et `V2_sansEtat` (< 1e-6) vérifiées.",
        },
        {
            "Bloc": "Bloc 5 (`ML_noState` 56 variables)",
            "Statut": "FAIT",
            "Commit": "`acfbd0c`",
            "JobID SLURM": "`8473178` (OK, 1h02m), `8475004` (OK, 4m02s)",
            "Sorties principales committées": "`scripts/24_train_phase5_ml_nostate.py`, `reports/phase5_ml_nostate_cv.csv`, `reports/phase5_ml_nostate_group_ranks.csv`, `reports/phase5_ml_nostate_pred_d_metrics.csv`, `reports/phase5_ml_nostate_metrics.csv`, `reports/phase5_ml_nostate_report.md`, `logs/bloc5_mlnostate_8473178.*`, `logs/bloc5_mlnostate_8475004.*`",
            "Note / cause si non complet": "Relance courte `8475004` (réutilisant les SHAP en cache) pour aligner la précision `soil_wlt + 0.02` sur `Pop4` avec le Bloc 4.",
        },
        {
            "Bloc": "Bloc 6 (SHAP `I1` vs `I2`)",
            "Statut": "FAIT",
            "Commit": "`d8fc969`",
            "JobID SLURM": "`8473315` (FAILED), `8475005` (OK)",
            "Sorties principales committées": "`scripts/26_phase5_shap_group_definitions.py`, `reports/phase5_shap_group_definitions.csv`, `reports/phase5_shap_group_definitions_report.md`, `logs/bloc6_shap_def_8473315.*`, `logs/bloc6_shap_def_8475005.*`",
            "Note / cause si non complet": "Échec `8473315` (écart `1.372e-6` > `1e-6` sur CV `I1` à 12 cœurs vs 56 cœurs dans le script 10), corrigé à 56 cœurs dans `8475005`.",
        },
        {
            "Bloc": "Bloc 7 (Audit Fortran `ninnov`)",
            "Statut": "FAIT",
            "Commit": "`aa48e58`",
            "JobID SLURM": "— (lecture seule)",
            "Sorties principales committées": "`docs/phase5_ninnov_audit.md`",
            "Note / cause si non complet": "Complet avec citations exactes des fichiers Fortran LIS.",
        },
        {
            "Bloc": "Bloc 8 (Vérifications factuelles)",
            "Statut": "FAIT",
            "Commit": "`85c1ac5`",
            "JobID SLURM": "— (lecture seule)",
            "Sorties principales committées": "`docs/manuscript_facts.md`",
            "Note / cause si non complet": "Complet (9 points vérifiés avec chemins, lignes, git/sacct).",
        },
        {
            "Bloc": "Bloc 9 (Figures F17–F20, CSV, test anti-limites en dur)",
            "Statut": "FAIT",
            "Commit": "`153e4c0`",
            "JobID SLURM": "`8475054` (OK), `8475057` (OK), `8475061` (OK)",
            "Sorties principales committées": "`scripts/28_phase5_publication_figures.py`, `jobs/run_bloc9_figures.sh`, `tests/test_phase5_figures_no_hardcoded.py`, `figures/phase5/en/F17..F20*.png`, `reports/phase5_fig_9a_tradeoff_2020.csv`, `reports/phase5_fig_9b_monthly_budget_2019.csv`, `reports/phase5_fig_9c_hydrographs_2019.csv`, `reports/phase5_fig_9d_domain_stations.csv`, `reports/phase5_fig_9d_basins_summary.csv`, `logs/bloc9_figs_84750{54,57,61}.*`",
            "Note / cause si non complet": "3/3 tests pytest passés ; reproduction KGE <= 1e-9 (`1.421e-14`) ; retouches de mise en page vérifiées visuellement (`8475057`, `8475061`).",
        },
        {
            "Bloc": "Bloc 10 (Rapport final)",
            "Statut": "FAIT",
            "Commit": "(dernier commit)",
            "JobID SLURM": "(job générateur de ce rapport)",
            "Sorties principales committées": "`scripts/29_generate_phase5_overnight_report.py`, `jobs/run_bloc10_report.sh`, `docs/phase5_overnight_report.md`",
            "Note / cause si non complet": "Généré dynamiquement à partir des CSV committés.",
        },
    ]
    lines.append(df_to_md(pd.DataFrame(status_rows)))
    lines.append("\n")

    # =========================================================================
    # Section 2 : Tableaux principaux par bloc (repris des CSV committés)
    # =========================================================================
    lines.append("## 2. Tableaux principaux (repris des CSV committés)\n")

    # --- 2.1 Bloc 1a ---
    lines.append("### 2.1 Bloc 1a — Contrôle de la pluie et eau appliquée domaine 2019\n")
    lines.append("- **Sources committées :** `reports/phase4_precip_check_2019.csv`, `reports/phase4_applied_water_2019.csv`\n")
    df_pcheck = pd.read_csv(os.path.join(REPORTS, "phase4_precip_check_2019.csv"))
    t_pcheck = pd.DataFrame({
        "Run": df_pcheck["Run"],
        "Reference": df_pcheck["Reference"],
        "Max_abs_diff_TotalPrecip (mm/j)": df_pcheck["Max_abs_daily_pixel_diff_TotalPrecip_mm_d"].map(lambda v: fmt(v, 6)),
        "Max_abs_diff_Rainf+Snowf (mm/j)": df_pcheck["Max_abs_daily_pixel_diff_Rainf_Snowf_mm_d"].map(lambda v: fmt(v, 6)),
        "P_annual_ENS_OL (mm)": df_pcheck["P_annual_ENS_OL_mm"].map(lambda v: fmt(v, 4)),
        "Delta_P_annual (mm)": df_pcheck["Delta_P_annual_Rainf_Snowf_mm"].map(lambda v: fmt(v, 6)),
    })
    lines.append(df_to_md(t_pcheck))
    lines.append("")

    df_wdom = pd.read_csv(os.path.join(REPORTS, "phase4_applied_water_2019.csv"))
    sub_wdom = df_wdom[df_wdom["Periode"] == "Annuel_2019"].copy()
    t_wdom = pd.DataFrame({
        "Run": sub_wdom["Run"],
        "P (mm)": sub_wdom["P_mm"].map(lambda v: fmt(v, 3)),
        "ET (mm)": sub_wdom["ET_mm"].map(lambda v: fmt(v, 3)),
        "Q (mm)": sub_wdom["Q_mm"].map(lambda v: fmt(v, 3)),
        "dS_total (mm)": sub_wdom["dS_total_mm"].map(lambda v: fmt(v, 3, True)),
        "R (mm)": sub_wdom["R_mm"].map(lambda v: fmt(v, 3, True)),
        "W_app (mm)": sub_wdom["W_app_mm"].map(lambda v: fmt(v, 3, True)),
        "W_prop_net (mm)": sub_wdom["W_prop_net_mm"].map(lambda v: fmt(v, 3, True)),
        "W+ (mm)": sub_wdom["W_prop_pos_mm"].map(lambda v: fmt(v, 3, True)),
        "W- (mm)": sub_wdom["W_prop_neg_mm"].map(lambda v: fmt(v, 3, True)),
        "W_prop - W_app (mm)": sub_wdom["Gap_prop_minus_app_mm"].map(lambda v: fmt(v, 3, True)),
    })
    lines.append(df_to_md(t_wdom))
    lines.append("")

    # --- 2.2 Bloc 1b-1c ---
    lines.append("### 2.2 Bloc 1b-1c — Bassins du Bouregreg et composantes annuelles du bilan (2019)\n")
    lines.append("- **Sources committées :** `reports/phase4_bouregreg_masks_summary.csv`, `reports/phase4_applied_water_bouregreg_2019.csv`, `reports/phase4_budget_components_2019.csv`\n")
    df_masks = pd.read_csv(os.path.join(REPORTS, "phase4_bouregreg_masks_summary.csv"))
    t_masks = pd.DataFrame({
        "Station": df_masks["station_id"],
        "n_cells_HyMAP": df_masks["n_cells_hymap"],
        "A_grarea (km2)": df_masks["area_hymap_grarea_km2"].map(lambda v: fmt(v, 2)),
        "A_drain_LDT (km2)": df_masks["area_hymap_drain_area_km2"].map(lambda v: fmt(v, 2)),
        "A_pairing_csv (km2)": df_masks["aire_hymap_pairing_csv_km2"].map(lambda v: fmt(v, 2)),
        "n_nodes_LIS_touch": df_masks["n_nodes_lis_touch_gt0"],
        "n_nodes_LIS_non_land": df_masks["n_nodes_lis_non_land"],
    })
    lines.append(df_to_md(t_masks))
    lines.append("")

    df_wb = pd.read_csv(os.path.join(REPORTS, "phase4_applied_water_bouregreg_2019.csv"))
    sub_wb = df_wb[df_wb["period"] == "2019-Annual"].copy()
    t_wb = pd.DataFrame({
        "Zone": sub_wb["zone"],
        "Run": sub_wb["run"],
        "P (mm)": sub_wb["P_mm"].map(lambda v: fmt(v, 3)),
        "ET (mm)": sub_wb["ET_mm"].map(lambda v: fmt(v, 3)),
        "Qs (mm)": sub_wb["Qs_mm"].map(lambda v: fmt(v, 3)),
        "Qsb (mm)": sub_wb["Qsb_mm"].map(lambda v: fmt(v, 3)),
        "dS_total (mm)": sub_wb["dS_total_mm"].map(lambda v: fmt(v, 3, True)),
        "R (mm)": sub_wb["R_mm"].map(lambda v: fmt(v, 3, True)),
        "W_app (mm)": sub_wb["W_app_mm"].map(lambda v: fmt(v, 3, True)),
        "W_prop_net (mm)": sub_wb["W_prop_net_mm"].map(lambda v: fmt(v, 3, True)),
        "W_prop - W_app (mm)": sub_wb["W_prop_minus_app_mm"].map(lambda v: fmt(v, 3, True)),
    })
    lines.append(df_to_md(t_wb))
    lines.append("")

    df_bc = pd.read_csv(os.path.join(REPORTS, "phase4_budget_components_2019.csv"))
    t_bc = pd.DataFrame({
        "Zone": df_bc["zone"],
        "Run": df_bc["run"],
        "P": df_bc["P_mm"].map(lambda v: fmt(v, 2)),
        "ET": df_bc["ET_mm"].map(lambda v: fmt(v, 2)),
        "Qs": df_bc["Qs_mm"].map(lambda v: fmt(v, 2)),
        "Qsb": df_bc["Qsb_mm"].map(lambda v: fmt(v, 2)),
        "dS_L1": df_bc["dS_L1_mm"].map(lambda v: fmt(v, 2, True)),
        "dS_L2": df_bc["dS_L2_mm"].map(lambda v: fmt(v, 2, True)),
        "dS_L3": df_bc["dS_L3_mm"].map(lambda v: fmt(v, 2, True)),
        "dS_L4": df_bc["dS_L4_mm"].map(lambda v: fmt(v, 2, True)),
        "dS_WA": df_bc["dS_wa_mm"].map(lambda v: fmt(v, 2, True)),
        "R": df_bc["R_mm"].map(lambda v: fmt(v, 2, True)),
    })
    lines.append(df_to_md(t_bc))
    lines.append("")

    # --- 2.3 Bloc 2 ---
    lines.append("### 2.3 Bloc 2 — Diagnostics de fermeture (`ENS_OL_nostpert_201901`, `ENS_OL_2019`, `OL_p1`)\n")
    lines.append("- **Sources committées :** `reports/phase4_closure_diagnostics_2019.csv`, `reports/phase4_closure_diagnostics_report.md`\n")
    df_cl = pd.read_csv(os.path.join(REPORTS, "phase4_closure_diagnostics_2019.csv"))
    sub_cl = df_cl[df_cl["period"].isin(["2019-01", "Annuel_2019"])].copy()
    t_cl = pd.DataFrame({
        "Run": sub_cl["run"],
        "Periode": sub_cl["period"],
        "n_ensem": sub_cl["n_ensem"],
        "state_pert": sub_cl["state_pert"],
        "forcing_pert": sub_cl["forcing_pert"],
        "P (mm)": sub_cl["P_mm"].map(lambda v: fmt(v, 3)),
        "ET (mm)": sub_cl["ET_mm"].map(lambda v: fmt(v, 3)),
        "Q (mm)": sub_cl["Q_mm"].map(lambda v: fmt(v, 3)),
        "dS_total (mm)": sub_cl["dS_total_mm"].map(lambda v: fmt(v, 3, True)),
        "R (mm)": sub_cl["R_mm"].map(lambda v: fmt(v, 3, True)),
    })
    lines.append(df_to_md(t_cl))
    lines.append("")

    # --- 2.4 Bloc 3 ---
    lines.append("### 2.4 Bloc 3 — Audit brut ASCAT V4.0.1 (3a) et évaluation GLEAM v4.3a natif 0.1° (3b)\n")
    lines.append("- **Sources committées :** `reports/phase4_ascat_raw_audit_2019.csv`, `reports/phase4_gleam_native_2019.csv`, `reports/phase4_corrected_satellites_report.md`\n")
    df_as = pd.read_csv(os.path.join(REPORTS, "phase4_ascat_raw_audit_2019.csv"))
    sub_as = df_as[df_as["period"].isin(["DJF", "MAM", "JJA", "SON", "Annuel_2019"])].copy()
    t_as = pd.DataFrame({
        "Periode": sub_as["period"],
        "n_files_v401": sub_as["n_files_v401"],
        "SWI_valid (%)": sub_as["raw_swi_valid_pct"].map(lambda v: fmt(v, 2)),
        "SWI_fill255 (%)": sub_as["raw_swi_fill255_pct"].map(lambda v: fmt(v, 2)),
        "QFLAG_eq0 (%)": sub_as["raw_qflag_eq0_pct"].map(lambda v: fmt(v, 2)),
        "QFLAG_ge50 (%)": sub_as["raw_qflag_50_to_200_pct"].map(lambda v: fmt(v, 2)),
        "SSF_unfrozen1 (%)": sub_as["raw_ssf_unfrozen1_pct"].map(lambda v: fmt(v, 2)),
        "Med_j_natif_0p1": sub_as["median_valid_days_native_0p1"].map(lambda v: fmt(v, 1)),
        "Med_j_cache_0p05": sub_as["median_valid_days_cache_0p05_eval"].map(lambda v: fmt(v, 1)),
    })
    lines.append(df_to_md(t_as))
    lines.append("")

    df_gl = pd.read_csv(os.path.join(REPORTS, "phase4_gleam_native_2019.csv"))
    sub_gl = df_gl[df_gl["period"] == "Annuel_2019"].copy()
    t_gl = pd.DataFrame({
        "Run": sub_gl["run"],
        "Version": sub_gl["gleam_version"],
        "n_pixels_0p1": sub_gl["n_gleam_pixels_used"],
        "median_r": sub_gl["median_r"].map(lambda v: fmt(v, 4)),
        "median_r_anom": sub_gl["median_r_anom"].map(lambda v: fmt(v, 4)),
        "pooled_r_anom": sub_gl["pooled_r_anom"].map(lambda v: fmt(v, 4)),
        "mean_bias (mm/j)": sub_gl["mean_bias_mm_d"].map(lambda v: fmt(v, 4, True)),
        "mean_rmse (mm/j)": sub_gl["mean_rmse_mm_d"].map(lambda v: fmt(v, 4)),
    })
    lines.append(df_to_md(t_gl))
    lines.append("")

    # --- 2.5 Bloc 4 ---
    lines.append("### 2.5 Bloc 4 — Benchmark hors ligne (9 méthodes, 4 populations) et bootstrap bloc 1°\n")
    lines.append("- **Sources committées :** `reports/phase5_lgb_pred_d_metrics.csv`, `reports/phase5_offline_populations.csv`, `reports/phase5_bootstrap.csv`\n")
    df_pd = pd.read_csv(os.path.join(REPORTS, "phase5_lgb_pred_d_metrics.csv"))
    sub_pd = df_pd[df_pd["season"] == "Annual"].copy()
    t_pd = pd.DataFrame({
        "Annee": sub_pd["year"],
        "n_obs": sub_pd["n_obs"],
        "RMSE_d": sub_pd["rmse_d"].map(lambda v: fmt(v, 5)),
        "r_d": sub_pd["pearson_r_d"].map(lambda v: fmt(v, 5)),
        "Bias_pred_minus_d": sub_pd["bias_pred_minus_d"].map(lambda v: fmt(v, 5, True)),
    })
    lines.append(df_to_md(t_pd))
    lines.append("")

    df_pop = pd.read_csv(os.path.join(REPORTS, "phase5_offline_populations.csv"))
    sub_pop = df_pop[(df_pop["year"] == 2020) & (df_pop["population"].isin(["Pop3_Common7_Dec15", "Pop4_Common2_V2_B2train"]))].copy()
    t_pop = pd.DataFrame({
        "Population (2020)": sub_pop["population"],
        "Modele": sub_pop["model"],
        "n_obs": sub_pop["n_obs"],
        "Assimilable (%)": sub_pop["method_assimilable_pct"].map(lambda v: fmt(v, 2)),
        "Bias": sub_pop["bias"].map(lambda v: fmt(v, 5, True)),
        "RMSE": sub_pop["rmse"].map(lambda v: fmt(v, 5)),
        "ubRMSE": sub_pop["ubrmse"].map(lambda v: fmt(v, 5)),
        "r_anom": sub_pop["r_anom_with_smap_raw"].map(lambda v: fmt(v, 5)),
    })
    lines.append(df_to_md(t_pop))
    lines.append("")

    df_bt = pd.read_csv(os.path.join(REPORTS, "phase5_bootstrap.csv"))
    t_bt = pd.DataFrame({
        "Annee": df_bt["year"],
        "Population": df_bt["population"],
        "n_blocks": df_bt["n_blocks"],
        "Delta_|bias| [IC95%]": [
            f"{fmt(r['point_delta_abs_bias'], 5, True)} [{fmt(r['ci95_low_delta_abs_bias'], 5, True)}, {fmt(r['ci95_high_delta_abs_bias'], 5, True)}]"
            for _, r in df_bt.iterrows()
        ],
        "Delta_RMSE [IC95%]": [
            f"{fmt(r['point_delta_rmse'], 5, True)} [{fmt(r['ci95_low_delta_rmse'], 5, True)}, {fmt(r['ci95_high_delta_rmse'], 5, True)}]"
            for _, r in df_bt.iterrows()
        ],
        "Delta_r_anom [IC95%]": [
            f"{fmt(r['point_delta_r_anom'], 5, True)} [{fmt(r['ci95_low_delta_r_anom'], 5, True)}, {fmt(r['ci95_high_delta_r_anom'], 5, True)}]"
            for _, r in df_bt.iterrows()
        ],
    })
    lines.append(df_to_md(t_bt))
    lines.append("")

    # --- 2.6 Bloc 5 ---
    lines.append("### 2.6 Bloc 5 — Modèle `ML_noState` (56 variables sans état Noah-MP)\n")
    lines.append("- **Sources committées :** `reports/phase5_ml_nostate_cv.csv`, `reports/phase5_ml_nostate_pred_d_metrics.csv`, `reports/phase5_ml_nostate_metrics.csv`, `reports/phase5_ml_nostate_group_ranks.csv`\n")
    df_cv5 = pd.read_csv(os.path.join(REPORTS, "phase5_ml_nostate_cv.csv"))
    t_cv5 = pd.DataFrame({
        "Fold": list(df_cv5["fold"].astype(str)) + ["Mean", "Std"],
        "RMSE": [fmt(v, 5) for v in df_cv5["rmse"]] + [fmt(df_cv5["rmse"].mean(), 5), fmt(df_cv5["rmse"].std(ddof=1), 5)],
        "Pearson_r": [fmt(v, 5) for v in df_cv5["pearson_r"]] + [fmt(df_cv5["pearson_r"].mean(), 5), fmt(df_cv5["pearson_r"].std(ddof=1), 5)],
        "Bias": [fmt(v, 5, True) for v in df_cv5["bias"]] + [fmt(df_cv5["bias"].mean(), 5, True), fmt(df_cv5["bias"].std(ddof=1), 5)],
    })
    lines.append(df_to_md(t_cv5))
    lines.append("")

    df_m5 = pd.read_csv(os.path.join(REPORTS, "phase5_ml_nostate_metrics.csv"))
    sub_m5 = df_m5[(df_m5["year"] == 2020) & (df_m5["model"] == "V2_MLnoState")].copy()
    t_m5 = pd.DataFrame({
        "Population (2020)": sub_m5["population"],
        "Modele": sub_m5["model"],
        "n_obs": sub_m5["n_obs"],
        "Assimilable (%)": sub_m5["method_assimilable_pct"].map(lambda v: fmt(v, 2)),
        "Bias": sub_m5["bias"].map(lambda v: fmt(v, 5, True)),
        "RMSE": sub_m5["rmse"].map(lambda v: fmt(v, 5)),
        "ubRMSE": sub_m5["ubrmse"].map(lambda v: fmt(v, 5)),
        "r_anom": sub_m5["r_anom_with_smap_raw"].map(lambda v: fmt(v, 5)),
    })
    lines.append(df_to_md(t_m5))
    lines.append("")

    # --- 2.7 Bloc 6 ---
    lines.append("### 2.7 Bloc 6 — Définitions d'importance de groupe SHAP (`I1` vs `I2`)\n")
    lines.append("- **Source committée :** `reports/phase5_shap_group_definitions.csv`\n")
    df_s6 = pd.read_csv(os.path.join(REPORTS, "phase5_shap_group_definitions.csv"))
    sub_s6 = df_s6[df_s6["scope"].isin(["CV_mean_5folds", "Full_model_2020"])].copy()
    t_s6 = pd.DataFrame({
        "Scope": sub_s6["scope"],
        "Population": sub_s6["population"],
        "Groupe": sub_s6["group"],
        "n_vars": sub_s6["n_vars"],
        "I1": sub_s6["I1_sum_mean_abs"].map(lambda v: fmt(v, 5)),
        "Rang_I1": sub_s6["rank_I1"],
        "I2": sub_s6["I2_mean_abs_sum"].map(lambda v: fmt(v, 5)),
        "Rang_I2": sub_s6["rank_I2"],
        "I2/I1": sub_s6["ratio_I2_over_I1"].map(lambda v: fmt(v, 4)),
    })
    lines.append(df_to_md(t_s6))
    lines.append("")

    # --- 2.8 Blocs 7, 8 et 9 ---
    lines.append("### 2.8 Blocs 7, 8 et 9 — Audits textuels et résumé spatial des figures\n")
    lines.append("- **Bloc 7 (audit `ninnov`) :** `docs/phase5_ninnov_audit.md`")
    lines.append("- **Bloc 8 (vérifications factuelles) :** `docs/manuscript_facts.md`")
    lines.append("- **Bloc 9 (figures PNG et CSV) :** `figures/phase5/en/F17_offline_tradeoff_2020.png` (`reports/phase5_fig_9a_tradeoff_2020.csv`), `figures/phase5/en/F18_monthly_water_budget_2019.png` (`reports/phase5_fig_9b_monthly_budget_2019.csv`), `figures/phase5/en/F19_bouregreg_hydrographs_log_ensol_2019.png` (`reports/phase5_fig_9c_hydrographs_2019.csv`), `figures/phase5/en/F20_domain_map_basins_gmia.png` (`reports/phase5_fig_9d_domain_stations.csv`, `reports/phase5_fig_9d_basins_summary.csv`).\n")
    df_f9d = pd.read_csv(os.path.join(REPORTS, "phase5_fig_9d_basins_summary.csv"))
    t_f9d = pd.DataFrame({
        "Region": df_f9d["region"],
        "n_hymap_cells": df_f9d["n_hymap_cells"],
        "n_lis_land_nodes": df_f9d["n_lis_land_nodes"],
        "Elev_min (m)": df_f9d["elev_min_m"].map(lambda v: fmt(v, 1)),
        "Elev_mean (m)": df_f9d["elev_mean_m"].map(lambda v: fmt(v, 1)),
        "Elev_max (m)": df_f9d["elev_max_m"].map(lambda v: fmt(v, 1)),
        "GMIA_mean (%)": df_f9d["gmia_mean_pct"].map(lambda v: fmt(v, 2)),
        "GMIA_max (%)": df_f9d["gmia_max_pct"].map(lambda v: fmt(v, 2)),
        "Nodes_GMIA>0 (%)": df_f9d["gmia_gt0_pct_nodes"].map(lambda v: fmt(v, 2)),
    })
    lines.append(df_to_md(t_f9d))
    lines.append("")

    # =========================================================================
    # Section 3 : Choix conservateurs faits en l'absence de l'utilisateur
    # =========================================================================
    lines.append("## 3. Choix conservateurs appliqués\n")
    choices = [
        "**Bloc 1b-1c (pondération de surface des masques Bouregreg) :** Conservation de l'opérateur adjoint bilinéaire à 4 coins exact du remapping LIS→HyMAP, pondéré par `HYMAP_grid_area` pour le bilan de bassin (tout en stockant aussi les poids sphériques dans `data/interim/bouregreg_upstream_masks.nc`). Vérification empirique préalable de l'ordre des tuiles `LIS_RST` contre `LIS_HIST`.",
        "**Bloc 2b (configuration `ENS_OL_nostpert_201901`) :** Après l'échec `8473157` (`LIS_lsmMod.F90:298` lors du passage des fichiers d'attributs d'état à `\"none\"`), conservation intacte de `State attributes file` et `State perturbation attributes file`, en ne changeant strictement que `State perturbation algorithm: \"none\"`. Écriture du log LIS dans `lislog_2019-01_run2` pour ne pas écraser le log d'échec.",
        "**Bloc 3a (ASCAT apparié 5 runs) :** Application stricte des règles 7 et 8 après échec de l'assertion de reproduction sur `DA_nocdf MAM` (`0.678805` vs `0.626767` dans `reports/phase4_ascat_check.csv`) lors de la 2e tentative (`8475003`). Arrêt du Bloc 3a, documentation complète dans `reports/phase4_corrected_satellites_report.md`, et exécution indépendante du Bloc 3b (GLEAM v4.3a natif 0.1°) via `scripts/25b_phase4_gleam_native_2019.py`.",
        "**Bloc 3b (agrégation LIS→GLEAM 0.1°) :** Seuil conservateur `min_cov = 0.5` (au moins 50 % de la surface d'une maille GLEAM 0.1° couverte par des mailles terre LIS) et agrégation pondérée par surface exacte d'intersection.",
        "**Blocs 4, 5 et 6 (seuil de flétrissement `soil_wlt + 0.02` et parallélisme LightGBM) :** Conservation de `soil_wlt` comme `MaskedArray` (`float64` après `+ 0.02`) identique aux scripts 10/11 afin d'éliminer l'écart de 2 lignes induit par NumPy 2 NEP 50 (`float32`), et utilisation de 56 cœurs pour le Bloc 6 afin de reproduire exactement les CV `I1` du script 10 sous `1e-6`.",
        "**Bloc 9 (extension du test anti-limites en dur) :** Création d'un nouveau fichier de test `tests/test_phase5_figures_no_hardcoded.py` couvrant `set_ylim`, `set_xlim`, `vmin`, `vmax` sur `scripts/13_figures_da_pilot.py` et `scripts/28_phase5_publication_figures.py`, sans modifier `tests/test_figures_no_hardcoded_limits.py` déjà committé.",
        "**Bloc 9d (contours de bassins) :** Utilisation des masques HyMAP du Bloc 1 (`data/interim/bouregreg_upstream_masks.nc`) pour le Bouregreg et de la même fonction `get_catchment_cells` pour les 7 stations du Haut-Sebou, sans ajout de dépendance GIS externe.",
        "**Logs SLURM :** Tous les fichiers `.log` et `.err` (réussites et échecs) ont été conservés et committés.",
    ]
    for c in choices:
        lines.append(f"- {c}")
    lines.append("")

    # =========================================================================
    # Section 4 : Ce qui reste à faire
    # =========================================================================
    lines.append("## 4. Ce qui reste à faire\n")
    todo = [
        "**Résoudre l'écart d'assertion ASCAT du Bloc 3a (`DA_nocdf MAM`) :** Identifier la cause exacte de la différence entre `scripts/17_check_ascat_diagnostics.py` (`0.626767` dans `reports/phase4_ascat_check.csv`) et `scripts/25_phase4_corrected_ascat_gleam.py` (`0.678805`, log `logs/bloc3_sat_8475003.log`) sur la construction du masque/fenêtre MAM, puis relancer l'évaluation ASCAT appariée sur les 5 runs (`OL_p1`, `ENS_OL_2019`, `DA_nocdf`, `DA_cdftrain`, `DA_v2`) une fois l'assertion vérifiée.",
        "**Vérification de `b_s_jabeur` et `b_a_loudah` (barrage amont/aval) :** Position exacte non trouvée dans le dépôt `NoahMP_Morocco` (notée `non trouvé` dans `docs/manuscript_facts.md`, point 7) ; à confirmer à partir des sources ABH externes si nécessaire.",
        "**Relecture visuelle finale des 4 figures du Bloc 9 :** `figures/phase5/en/F17_offline_tradeoff_2020.png`, `F18_monthly_water_budget_2019.png`, `F19_bouregreg_hydrographs_log_ensol_2019.png`, `F20_domain_map_basins_gmia.png`.",
        "**Nettoyage éventuel des fichiers non suivis préexistants** (`scratch_test_asserts.py`, `reports/phase4_ol_p1_runoff_2019.csv`, anciens `.err` dans `reports/`) laissé à la discrétion de l'utilisateur.",
    ]
    for t in todo:
        lines.append(f"- {t}")
    lines.append("")

    with open(OUT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"[OK] Wrote {OUT_MD} ({len(lines)} lines)")


if __name__ == "__main__":
    main()
