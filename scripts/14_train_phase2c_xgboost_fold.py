#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/14_train_phase2c_xgboost_fold.py

Trains XGBoost on 4 folds of the 5-fold spatial block CV, evaluates on the held-out fold.
Protocol:
- Same 66 predictors, same 2016-2018 training data, same stratified sample (100 obs/pixel, random_state=42) as LightGBM.
- Model: XGBoost on CPU with tree_method='hist'.
- Hyperparameters aligned with LightGBM: n_estimators=300, lr=0.05, max_depth=6 (64 leaves), subsample=0.8, colsample_bytree=0.8, seed=42+fold.
"""

import os
import sys
import time
import argparse
import json
import yaml
import numpy as np
import pandas as pd
import xgboost as xgb

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TABLE_DIR = os.path.join(BASE_DIR, "data", "processed", "modeling_table")
CONFIG_PREDICTORS = os.path.join(BASE_DIR, "configs", "predictors.yaml")
MODELS_DIR = os.path.join(BASE_DIR, "models")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")
os.makedirs(MODELS_DIR, exist_ok=True)
os.makedirs(REPORTS_DIR, exist_ok=True)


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
    parser = argparse.ArgumentParser()
    parser.add_argument("--fold", type=int, default=-1, help="Spatial fold to evaluate (0 to 4)")
    args = parser.parse_args()

    fold = args.fold
    if fold < 0:
        fold = int(os.environ.get("SLURM_ARRAY_TASK_ID", 0))

    print(f"=== Starting XGBoost Training for Spatial Fold {fold} ===")
    t_start = time.time()

    cols_rem, cols_ret, cols_ctx_rep, cols_ctx_proc, feature_cols = load_feature_groups()
    train_df = load_training_data(feature_cols)

    tr = train_df[train_df['spatial_fold'] != fold]
    va = train_df[train_df['spatial_fold'] == fold]

    X_tr = tr[feature_cols].values.astype(np.float32)
    y_tr = tr['target_d'].values.astype(np.float32)
    X_va = va[feature_cols].values.astype(np.float32)
    y_va = va['target_d'].values.astype(np.float32)

    n_cpus = int(os.environ.get("SLURM_CPUS_PER_TASK", 8))
    print(f"Training samples: {len(X_tr):,}, Validation samples: {len(X_va):,}, CPUs: {n_cpus}")

    dtrain = xgb.DMatrix(X_tr, label=y_tr, feature_names=feature_cols)
    dval = xgb.DMatrix(X_va, label=y_va, feature_names=feature_cols)

    params = {
        'objective': 'reg:squarederror',
        'eval_metric': 'rmse',
        'tree_method': 'hist',
        'learning_rate': 0.05,
        'max_depth': 6,
        'subsample': 0.8,
        'colsample_bytree': 0.8,
        'random_state': 42 + fold,
        'nthread': n_cpus,
    }

    t0 = time.time()
    bst = xgb.train(params, dtrain, num_boost_round=300)
    train_time = time.time() - t0
    print(f"Training completed in {train_time:.1f}s")

    # Evaluate on full validation fold
    y_pred = bst.predict(dval)
    rmse_val = float(np.sqrt(np.mean((y_va - y_pred) ** 2)))
    bias_val = float(np.mean(y_pred - y_va))
    r_val = float(np.corrcoef(y_va, y_pred)[0, 1])

    metrics = {
        'fold': fold,
        'n_train': len(tr),
        'n_val': len(va),
        'rmse': rmse_val,
        'pearson_r': r_val,
        'bias': bias_val,
        'train_time_sec': train_time,
        'total_time_sec': time.time() - t_start
    }
    print(f"Fold {fold} Results: RMSE={rmse_val:.4f}, r={r_val:.4f}, Bias={bias_val:+.4f}")

    # Save model and metrics
    model_path = os.path.join(MODELS_DIR, f"xgb_model_fold_{fold}.json")
    bst.save_model(model_path)
    metrics_path = os.path.join(REPORTS_DIR, f"xgb_fold_{fold}_val_metrics.json")
    with open(metrics_path, "w") as f:
        json.dump(metrics, f, indent=2)

    print(f"Saved model to {model_path} and metrics to {metrics_path}")
    print(f"=== Fold {fold} finished successfully in {time.time()-t_start:.1f}s ===")


if __name__ == "__main__":
    main()
