#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/15_evaluate_xgboost_shap.py

Computes exact TreeSHAP (pred_contribs=True) for XGBoost across the 5 spatial folds.
Protocol:
- Evaluated on EXACTLY the same lines as LightGBM (np.random.seed(42+fold), min(len(va), 25000)).
- Reports the order of the 4 groups in each fold.
- Computes Spearman rank correlation of feature importances against LightGBM (top 15 and all 66).
- Tests Criterion: H4 supported if group order identical in 5/5 folds AND Spearman(top 15) >= 0.80.
- Compares against Random Forest (Decision 10) on group order with mention:
  "historique, 20 obs/pixel, SHAP approché".
"""

import os
import sys
import time
import json
import yaml
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
import xgboost as xgb

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TABLE_DIR = os.path.join(BASE_DIR, "data", "processed", "modeling_table")
CONFIG_PREDICTORS = os.path.join(BASE_DIR, "configs", "predictors.yaml")
MODELS_DIR = os.path.join(BASE_DIR, "models")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")
LGB_RANKS_CSV = os.path.join(REPORTS_DIR, "phase2c_lgb_feature_ranks.csv")


def load_feature_groups():
    with open(CONFIG_PREDICTORS, 'r') as f:
        cfg = yaml.safe_load(f)

    cols_removable = [
        'elevation', 'slope_deg', 'slopetype',
        'texture_frac_1', 'texture_frac_2', 'texture_frac_3', 'texture_frac_4',
        'texture_frac_5', 'texture_frac_6', 'texture_frac_7', 'texture_frac_8',
        'texture_frac_9', 'texture_frac_10', 'texture_frac_11', 'texture_frac_12',
        'texture_frac_13', 'texture_frac_14', 'texture_frac_15', 'texture_frac_16',
        'landcover_frac_1', 'landcover_frac_2', 'landcover_frac_3', 'landcover_frac_4',
        'landcover_frac_5', 'landcover_frac_6', 'landcover_frac_7', 'landcover_frac_8',
        'landcover_frac_9', 'landcover_frac_10', 'landcover_frac_11', 'landcover_frac_12',
        'landcover_frac_13', 'landcover_frac_14', 'landcover_frac_15', 'landcover_frac_16',
        'landcover_frac_17', 'landcover_frac_18', 'landcover_frac_19', 'landcover_frac_20',
        'static_water_body_fraction', 'surface_flag',
        'surface_temperature', 'roughness_coefficient', 'roughness_is_nan',
        'vegetation_opacity', 'vegetation_water_content', 'pass_is_pm'
    ]
    cols_retained = [
        'irrigfrac_gmia', 'delta_precip_imerg_mswep', 'precip_mswep',
        'precip_1d_sum', 'precip_3d_sum', 'precip_7d_sum', 'days_since_rain_gt_1mm'
    ]
    cols_context_rep = [
        'doy_sin', 'doy_cos', 'ssm_lag1', 'ssm_rel_wilt_ref_lag1'
    ]
    cols_context_proc = [
        'sm_layer2_lag1', 'sm_layer3_lag1', 'sm_layer4_lag1',
        'rzsm_lag1', 'et_lag1', 'surface_runoff_lag1', 'baseflow_lag1', 'lai_lag1'
    ]
    feature_cols = cols_removable + cols_retained + cols_context_rep + cols_context_proc
    return cols_removable, cols_retained, cols_context_rep, cols_context_proc, feature_cols


def load_training_data(feature_cols):
    t0 = time.time()
    meta_cols = ['pixel_id', 'month', 'target_d', 'spatial_block_id', 'spatial_fold',
                 'qc_lis_rain', 'qc_lis_frozen', 'qc_lis_forest', 'qc_lis_snow',
                 'qc_lis_high_veg', 'qc_lis_sat_limit', 'qc_lis_vwc_gt_5', 'smap_sm']
    load_cols = list(set(feature_cols + meta_cols))

    dfs = []
    for year in [2016, 2017, 2018]:
        pq_path = os.path.join(TABLE_DIR, f"sar_modeling_table_{year}.parquet")
        df_y = pd.read_parquet(pq_path, columns=load_cols)
        qc_nw = (
            (df_y['qc_lis_rain'] == 0) &
            (df_y['qc_lis_frozen'] == 0) &
            (df_y['qc_lis_forest'] == 0) &
            (df_y['qc_lis_snow'] == 0) &
            (df_y['qc_lis_high_veg'] == 0) &
            (df_y['qc_lis_sat_limit'] == 0) &
            (df_y['qc_lis_vwc_gt_5'] == 0) &
            (~df_y['target_d'].isna()) &
            (~df_y['smap_sm'].isna())
        )
        df_valid = df_y[qc_nw][['pixel_id', 'target_d', 'spatial_block_id', 'spatial_fold'] + feature_cols].copy()
        dfs.append(df_valid)

    full_train_df = pd.concat(dfs, ignore_index=True)
    full_train_df['rand_sort'] = np.random.RandomState(42).rand(len(full_train_df))
    train_sampled = (
        full_train_df.sort_values(['pixel_id', 'rand_sort'])
        .groupby('pixel_id')
        .head(100)
        .drop(columns=['rand_sort'])
        .sample(frac=1.0, random_state=42)
        .reset_index(drop=True)
    )
    print(f"Training data loaded: {len(train_sampled):,} rows in {time.time()-t0:.2f}s")
    return train_sampled


def main():
    print("=== Starting XGBoost Exact TreeSHAP Evaluation (H4 Robustness) ===")
    t_start = time.time()

    cols_rem, cols_ret, cols_ctx_rep, cols_ctx_proc, feature_cols = load_feature_groups()
    train_df = load_training_data(feature_cols)

    idx_rem = [feature_cols.index(c) for c in cols_rem]
    idx_ret = [feature_cols.index(c) for c in cols_ret]
    idx_ctx_rep = [feature_cols.index(c) for c in cols_ctx_rep]
    idx_ctx_proc = [feature_cols.index(c) for c in cols_ctx_proc]

    group_dict = {
        'removable': idx_rem,
        'retained': idx_ret,
        'context_representation': idx_ctx_rep,
        'context_process': idx_ctx_proc
    }
    grp_names = list(group_dict.keys())

    n_folds = 5
    fold_shaps = []
    fold_group_importances = {}
    fold_group_orders = {}

    n_cpus = int(os.environ.get("SLURM_CPUS_PER_TASK", 8))

    for fold in range(n_folds):
        model_path = os.path.join(MODELS_DIR, f"xgb_model_fold_{fold}.json")
        if not os.path.exists(model_path):
            raise FileNotFoundError(f"Model file not found: {model_path}. Ensure XGBoost fold array completed!")

        bst = xgb.Booster({'nthread': n_cpus})
        bst.load_model(model_path)

        va = train_df[train_df['spatial_fold'] == fold]
        X_va = va[feature_cols].values.astype(np.float32)

        # EXACT SAME sample selection as LightGBM
        n_sample_shap = min(len(va), 25000)
        np.random.seed(42 + fold)
        shap_idx = np.random.choice(len(va), n_sample_shap, replace=False)
        X_shap_val = X_va[shap_idx]

        print(f"Computing exact TreeSHAP on fold {fold} ({n_sample_shap:,} points)...")
        t0 = time.time()
        dval_shap = xgb.DMatrix(X_shap_val, feature_names=feature_cols)
        contrib = bst.predict(dval_shap, pred_contribs=True)
        shap_val = contrib[:, :-1]
        print(f"Fold {fold} TreeSHAP computed in {time.time()-t0:.1f}s")

        mean_abs_shap = np.mean(np.abs(shap_val), axis=0)
        fold_shaps.append(mean_abs_shap)

        # Group importances
        grp_imp = {}
        for g_name, g_indices in group_dict.items():
            grp_imp[g_name] = float(np.sum(mean_abs_shap[g_indices]))
        fold_group_importances[fold] = grp_imp

        # Group ordering
        ordered_groups = sorted(grp_imp.keys(), key=lambda k: -grp_imp[k])
        fold_group_orders[fold] = ordered_groups
        print(f"Fold {fold} Group order: {' > '.join(ordered_groups)} (importances: {grp_imp})")

    # Check if group order is identical across all 5 folds
    all_orders = list(fold_group_orders.values())
    order_identical = all(o == all_orders[0] for o in all_orders)
    xgb_consensus_order = all_orders[0] if order_identical else "Non-consensus"

    # Feature ranks across folds
    fold_shaps_arr = np.array(fold_shaps)  # (5, 66)
    mean_shaps_xgb = np.mean(fold_shaps_arr, axis=0)

    rank_records = []
    for j, col in enumerate(feature_cols):
        rec = {'feature': col, 'xgb_mean_shap': float(mean_shaps_xgb[j])}
        for f in range(n_folds):
            ranks_f = np.argsort(-fold_shaps_arr[f])
            rank_of_j = int(np.where(ranks_f == j)[0][0]) + 1
            rec[f'fold_{f}_rank'] = rank_of_j
        rec['xgb_mean_rank'] = float(np.mean([rec[f'fold_{f}_rank'] for f in range(n_folds)]))
        rank_records.append(rec)

    df_xgb_ranks = pd.DataFrame(rank_records).sort_values('xgb_mean_rank').reset_index(drop=True)

    # Compare against LightGBM
    spearman_top15 = np.nan
    spearman_all66 = np.nan
    lgb_consensus_order = "context_representation > removable > retained > context_process"

    if os.path.exists(LGB_RANKS_CSV):
        df_lgb_ranks = pd.read_csv(LGB_RANKS_CSV)
        merged = pd.merge(df_xgb_ranks, df_lgb_ranks[['feature', 'mean_rank']], on='feature', suffixes=('_xgb', '_lgb'))

        # Spearman all 66
        rho_all, _ = spearmanr(merged['xgb_mean_rank'], merged['mean_rank'])
        spearman_all66 = float(rho_all)

        # Spearman Top 15 (based on LightGBM top 15)
        top15_lgb = df_lgb_ranks.sort_values('mean_rank').head(15)['feature'].tolist()
        merged_top15 = merged[merged['feature'].isin(top15_lgb)]
        rho_top15, _ = spearmanr(merged_top15['xgb_mean_rank'], merged_top15['mean_rank'])
        spearman_top15 = float(rho_top15)

        print(f"Spearman rank correlation vs LightGBM: Top 15 = {spearman_top15:.4f}, All 66 = {spearman_all66:.4f}")

    # Decision on H4
    # Criterion: H4 supported for XGBoost if group order is identical in 5/5 folds AND Spearman(top 15) >= 0.80
    h4_supported = (order_identical) and (spearman_top15 >= 0.80)
    verdict_h4 = "Validé (H4 soutenue)" if h4_supported else "Non validé (H4 non soutenue)"

    # RF historical comparison
    rf_group_order = "context_representation > removable > retained > context_process"
    rf_mention = "historique, 20 obs/pixel, SHAP approché"

    # Save summary evaluation CSV
    h4_eval_records = [{
        'Model': 'XGBoost',
        'Tree_Method': 'hist (CPU)',
        'Folds_Evaluated': n_folds,
        'Group_Order_Identical_5_of_5': order_identical,
        'XGB_Group_Order': ' > '.join(xgb_consensus_order) if isinstance(xgb_consensus_order, list) else xgb_consensus_order,
        'LGB_Group_Order': lgb_consensus_order,
        'RF_Group_Order': rf_group_order,
        'RF_Mention': rf_mention,
        'Spearman_Top15_vs_LGB': spearman_top15,
        'Spearman_All66_vs_LGB': spearman_all66,
        'Criterion_Spearman_ge_08': spearman_top15 >= 0.80,
        'Criterion_Group_Order_Match_5of5': order_identical,
        'H4_Verdict': verdict_h4
    }]
    df_h4_eval = pd.DataFrame(h4_eval_records)
    csv_h4_eval = os.path.join(REPORTS_DIR, "phase2c_xgboost_h4_evaluation.csv")
    df_h4_eval.to_csv(csv_h4_eval, index=False)
    print(f"Saved: {csv_h4_eval}")

    # Save group ranks CSV
    grp_records = []
    for f in range(n_folds):
        for g_name in grp_names:
            grp_records.append({
                'fold': f,
                'group': g_name,
                'importance': fold_group_importances[f][g_name],
                'rank_in_fold': fold_group_orders[f].index(g_name) + 1
            })
    df_grp_ranks = pd.DataFrame(grp_records)
    csv_grp_ranks = os.path.join(REPORTS_DIR, "phase2c_xgboost_group_ranks.csv")
    df_grp_ranks.to_csv(csv_grp_ranks, index=False)
    print(f"Saved: {csv_grp_ranks}")

    # Save feature ranks CSV
    csv_xgb_ranks = os.path.join(REPORTS_DIR, "phase2c_xgboost_feature_ranks.csv")
    df_xgb_ranks.to_csv(csv_xgb_ranks, index=False)
    print(f"Saved: {csv_xgb_ranks}")

    # Markdown synthesis report (dynamically generated, no hardcoded numbers)
    md_report_path = os.path.join(REPORTS_DIR, "phase2c_xgboost_h4_report.md")
    with open(md_report_path, "w", encoding="utf-8") as f:
        f.write("# Évaluation de l'Hypothèse H4 sous XGBoost\n\n")
        f.write("## 1. Cadre expérimental et Protocole\n")
        f.write("- **Algorithme** : XGBoost (tree_method=hist sur CPU)\n")
        f.write("- **Données d'entraînement** : Échantillon stratifié identique à LightGBM (100 obs/pixel, non-wilt QC valid, 2016–2018)\n")
        f.write("- **Prédicteurs** : 66 variables structurées en 4 groupes\n")
        f.write("- **Validation croisée** : 5 blocs spatiaux (spatial_fold 0 à 4)\n")
        f.write("- **Explicabilité** : SHAP exact via `pred_contribs=True` sur les mêmes lignes d'évaluation que LightGBM\n\n")

        f.write("## 2. Ordre des Groupes de Prédicteurs par Bloc Spatial\n\n")
        f.write("| Bloc (Fold) | Ordre des Groupes (du plus au moins contributif) |\n")
        f.write("| :---: | :--- |\n")
        for fold_idx in range(n_folds):
            f.write(f"| Fold {fold_idx} | {' > '.join(fold_group_orders[fold_idx])} |\n")
        f.write("\n")

        f.write("## 3. Comparaison des Rangs de Variables face à LightGBM\n\n")
        f.write(f"- **Corrélation de rang de Spearman (Top 15 variables)** : {spearman_top15:.4f}\n")
        f.write(f"- **Corrélation de rang de Spearman (Ensemble des 66 variables)** : {spearman_all66:.4f}\n\n")

        f.write("## 4. Comparaison avec le Random Forest Historique\n\n")
        f.write(f"- **Random Forest (Décision 10)** : {rf_group_order} ({rf_mention})\n")
        f.write(f"- **XGBoost (Consensus)** : {' > '.join(xgb_consensus_order) if isinstance(xgb_consensus_order, list) else xgb_consensus_order}\n")
        f.write(f"- **LightGBM (Décision 13)** : {lgb_consensus_order}\n\n")

        f.write("## 5. Bilan du Critère Formel H4\n\n")
        f.write("| Critère | Condition | Valeur Observée | Statut |\n")
        f.write("| :--- | :--- | :---: | :---: |\n")
        f.write(f"| Ordre des 4 groupes | Identique dans 5/5 blocs | {'5/5 blocs' if order_identical else 'Non identique'} | {'Validé' if order_identical else 'Non validé'} |\n")
        f.write(f"| Spearman Top 15 | $\\ge 0.80$ | {spearman_top15:.4f} | {'Validé' if spearman_top15 >= 0.80 else 'Non validé'} |\n")
        f.write(f"| **Verdict Global H4** | Deux critères satisfaits | **{verdict_h4}** | **{verdict_h4}** |\n")

    print(f"Report saved to {md_report_path}")
    print(f"=== XGBoost SHAP Evaluation completed in {time.time()-t_start:.1f}s ===")


if __name__ == "__main__":
    main()
