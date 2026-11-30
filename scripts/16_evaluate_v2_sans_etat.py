#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/16_evaluate_v2_sans_etat.py

Evaluation of the post hoc sensitivity variant V2_sansEtat:
V2_sansEtat = SMAP - (phi_0 + Phi_removable + Phi_doy_sin + Phi_doy_cos)
Keeping antecedent surface soil moisture (ssm_lag1) and distance to wilting point (ssm_rel_wilt_ref_lag1) in SMAP.

Protocol:
- Computed directly from saved LightGBM TreeSHAP attributions without retraining.
- Evaluated on both 2019 and 2020 test years.
- Same Decision 15 metrics: Bias, RMSE, ubRMSE, r(SMAP*, SSM_OL), r_anom(SMAP*, SMAP_raw),
  GMIA contrast with block bootstrap, and seasonal breakdowns.
- Evaluated on:
  1. Specific Assimilable sample
  2. Common-2 Assimilable sample (V2 and B2-train, identical to Decision 15)
  3. Common-3 Assimilable sample (V2, B2-train, and V2_sansEtat)
- Strict assertion: bit-for-bit reproduction of Decision 15 for V2 and B2-train (< 1e-6).
- Purely descriptive (no pass/fail criteria).
- Mandatory mention: "sensibilité post hoc ; 2020 n'est plus scellé".
"""

import os
import sys
import time
import yaml
import netCDF4 as nc
import numpy as np
import pandas as pd

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TABLE_DIR = os.path.join(BASE_DIR, "data", "processed", "modeling_table")
INTERIM_DIR = os.path.join(BASE_DIR, "data", "interim")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")
CONFIG_PREDICTORS = os.path.join(BASE_DIR, "configs", "predictors.yaml")

STATIC_FILE = os.path.join(INTERIM_DIR, "static", "static_predictors.nc")
CDF_B2_TRAIN_OBS = os.path.join(BASE_DIR, "experiments", "ldt_b2_train", "OUTPUT_obs", "smap_obs_cdf_NorthMor.nc")
LUT_B2_TRAIN_FILE = os.path.join(INTERIM_DIR, "lut_cdf_b2_train.npy")

TEXTURE_NAMES = {
    1: 'Sand', 2: 'Loamy Sand', 3: 'Sandy Loam', 4: 'Silt Loam', 5: 'Silt',
    6: 'Loam', 7: 'Sandy Clay Loam', 8: 'Silty Clay Loam', 9: 'Clay Loam',
    10: 'Sandy Clay', 11: 'Silty Clay', 12: 'Clay', 13: 'Organic Material',
    14: 'Water', 15: 'Bedrock', 16: 'Other'
}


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


def compute_gmia_contrast_bootstrap(df_sub, d_col, B=1000):
    jja_clay = df_sub[(df_sub['season'] == 'JJA') & (df_sub['texture_name'] == 'Clay Loam')].copy()
    if len(jja_clay) == 0:
        return np.nan, np.nan, np.nan, 0, 0, 0, 0, "aucun point"

    sub_0 = jja_clay[jja_clay['gmia_class'] == '0%']
    sub_gt30 = jja_clay[jja_clay['gmia_class'] == '>30%']

    n_px_0 = sub_0['pixel_id'].nunique()
    n_px_gt30 = sub_gt30['pixel_id'].nunique()

    sub_both = pd.concat([sub_0, sub_gt30])
    blocks_gt30 = set(sub_gt30['spatial_block_id'].unique())
    blocks_0 = set(sub_0['spatial_block_id'].unique())
    n_blk_gt30 = len(blocks_gt30)
    n_blk_0 = len(blocks_0)

    mean_0 = sub_0[d_col].mean() if len(sub_0) > 0 else np.nan
    mean_gt30 = sub_gt30[d_col].mean() if len(sub_gt30) > 0 else np.nan
    contrast = mean_gt30 - mean_0 if (not np.isnan(mean_0) and not np.isnan(mean_gt30)) else np.nan

    all_blocks = sub_both['spatial_block_id'].unique()
    n_blocks = len(all_blocks)

    if n_blk_0 < 5 or n_blk_gt30 < 5:
        ci_low, ci_high = np.nan, np.nan
        status = "non interprétable (< 5 blocs)"
    elif len(sub_0) >= 10 and len(sub_gt30) >= 10 and n_blocks > 1:
        stats = sub_both.groupby(['spatial_block_id', 'gmia_class'])[d_col].agg(['sum', 'count']).unstack('gmia_class').fillna(0)
        sum_0 = stats[('sum', '0%')].values if ('sum', '0%') in stats else np.zeros(len(stats))
        cnt_0 = stats[('count', '0%')].values if ('count', '0%') in stats else np.zeros(len(stats))
        sum_gt30 = stats[('sum', '>30%')].values if ('sum', '>30%') in stats else np.zeros(len(stats))
        cnt_gt30 = stats[('count', '>30%')].values if ('count', '>30%') in stats else np.zeros(len(stats))

        np.random.seed(42)
        boot_diffs = np.empty(B)
        for b in range(B):
            idx = np.random.choice(n_blocks, size=n_blocks, replace=True)
            c0 = cnt_0[idx].sum()
            cgt = cnt_gt30[idx].sum()
            m0 = (sum_0[idx].sum() / c0) if c0 > 0 else np.nan
            mgt = (sum_gt30[idx].sum() / cgt) if cgt > 0 else np.nan
            boot_diffs[b] = mgt - m0
        valid_boot = boot_diffs[~np.isnan(boot_diffs)]
        if len(valid_boot) > 50:
            ci_low = float(np.percentile(valid_boot, 2.5))
            ci_high = float(np.percentile(valid_boot, 97.5))
            status = "interprétable"
        else:
            ci_low, ci_high = np.nan, np.nan
            status = "non interprétable"
    else:
        ci_low, ci_high = np.nan, np.nan
        status = "non interprétable"

    return contrast, ci_low, ci_high, n_px_gt30, n_px_0, n_blk_gt30, n_blk_0, status


def evaluate_year(year, feature_cols, idx_rem, idx_doy_sin, idx_doy_cos, idx_ctx_rep, landmask, soil_wlt, dom_soil, lut_b2_train):
    print(f"\n=======================================================")
    print(f"=== Evaluating V2_sansEtat on Year {year} ===")
    print(f"=======================================================")
    t_start = time.time()

    # 1. Load Parquet table
    pq_file = os.path.join(TABLE_DIR, f"sar_modeling_table_{year}.parquet")
    meta_cols = [
        'pixel_id', 'month', 'season', 'gmia_class', 'spatial_block_id',
        'smap_sm', 'ssm_ol_daily', 'target_d',
        'qc_lis_rain', 'qc_lis_frozen', 'qc_lis_forest', 'qc_lis_snow',
        'qc_lis_high_veg', 'qc_lis_sat_limit', 'qc_lis_vwc_gt_5'
    ]
    load_cols = list(set(meta_cols))
    df_raw = pd.read_parquet(pq_file, columns=load_cols)
    n_total = len(df_raw)

    qc_nw = (
        (df_raw['qc_lis_rain'] == 0) &
        (df_raw['qc_lis_frozen'] == 0) &
        (df_raw['qc_lis_forest'] == 0) &
        (df_raw['qc_lis_snow'] == 0) &
        (df_raw['qc_lis_high_veg'] == 0) &
        (df_raw['qc_lis_sat_limit'] == 0) &
        (df_raw['qc_lis_vwc_gt_5'] == 0) &
        (~df_raw['smap_sm'].isna())
    )
    df = df_raw[qc_nw].copy().reset_index(drop=True)
    n_base_qc = len(df)
    print(f"Year {year}: Total raw = {n_total:,}, Valid QC (non-wilt) = {n_base_qc:,}")

    # Pixel geometry and wilting threshold
    r_idx = df['pixel_id'].values // 181
    c_idx = df['pixel_id'].values % 181
    wlt_thresh = soil_wlt[r_idx, c_idx] + 0.02
    soil_ids = dom_soil[r_idx, c_idx]
    df['texture_name'] = [TEXTURE_NAMES.get(int(s), "Other") for s in soil_ids]
    df['wlt_thresh'] = wlt_thresh

    # Tile map for CDF matching
    tile_map = np.full((121, 181), -1, dtype=int)
    t = 0
    for r in range(121):
        for c in range(181):
            if landmask[r, c] == 1:
                tile_map[r, c] = t
                t += 1
    tiles = tile_map[r_idx, c_idx]

    # Baseline B2-train (CDF Matching)
    months = df['month'].values
    with nc.Dataset(CDF_B2_TRAIN_OBS) as ds_o:
        obs_x = ds_o.variables['SoilMoist_xrange'][:, 0, :, :]
    obs_delta = obs_x[1, :, :] - obs_x[0, :, :]
    obs_x0 = obs_x[0, :, :]
    m_indices = months - 1
    smap_vals = df['smap_sm'].values

    smap_star_b2_train = np.full(len(df), np.nan, dtype=np.float32)
    for m in range(12):
        mask_m = (m_indices == m)
        if not np.any(mask_m):
            continue
        sub_tiles = tiles[mask_m]
        sub_smap = smap_vals[mask_m]
        sub_delta = obs_delta[m, sub_tiles]
        sub_x0 = obs_x0[m, sub_tiles]
        valid_sub = (sub_delta > 0) & (sub_tiles >= 0) & (sub_smap >= 0.01) & (sub_smap <= 1.0)
        binvals = np.zeros(len(sub_tiles), dtype=int)
        binvals[valid_sub] = np.floor((sub_smap[valid_sub] - sub_x0[valid_sub]) / sub_delta[valid_sub] + 0.5).astype(int) + 1
        binvals = np.clip(binvals, 1, 100) - 1
        rescaled_m = np.full(len(sub_tiles), np.nan, dtype=np.float32)
        rescaled_m[valid_sub] = lut_b2_train[binvals[valid_sub], m, sub_tiles[valid_sub]]
        smap_star_b2_train[mask_m] = rescaled_m

    df['smap_star_b2_train'] = smap_star_b2_train
    df['d_res_b2_train'] = df['smap_star_b2_train'] - df['ssm_ol_daily']
    df['under_wlt_b2_train'] = (df['smap_star_b2_train'] < df['wlt_thresh']).astype(int)
    df['assimilable_b2_train'] = (
        (df['under_wlt_b2_train'] == 0) &
        (df['smap_star_b2_train'] >= 0.01) &
        (df['smap_star_b2_train'] <= 1.0) &
        (~df['smap_star_b2_train'].isna())
    )

    # 2. Load Cached TreeSHAP Attributions
    contrib_file = os.path.join(INTERIM_DIR, f"lgb_contrib_{year}.npy")
    print(f"Loading TreeSHAP attributions from {contrib_file}...")
    contrib = np.load(contrib_file)
    assert contrib.shape[0] == len(df), f"Mismatch: contrib rows {contrib.shape[0]} != df rows {len(df)}"

    phi_0 = float(contrib[0, -1])
    shap_vals = contrib[:, :-1]

    # Components
    phi_removable = shap_vals[:, idx_rem].sum(axis=1)
    phi_doy_sin = shap_vals[:, idx_doy_sin]
    phi_doy_cos = shap_vals[:, idx_doy_cos]
    phi_context_rep = shap_vals[:, idx_ctx_rep].sum(axis=1)

    # 3. Define Variants
    # Variant 1: Nominal V2 (LGB_V2_Rem_ContextRep)
    df['smap_star_v2'] = df['smap_sm'] - (phi_0 + phi_removable + phi_context_rep)
    df['d_res_v2'] = df['smap_star_v2'] - df['ssm_ol_daily']
    df['under_wlt_v2'] = (df['smap_star_v2'] < df['wlt_thresh']).astype(int)
    df['assimilable_v2'] = (
        (df['under_wlt_v2'] == 0) &
        (df['smap_star_v2'] >= 0.01) &
        (df['smap_star_v2'] <= 1.0) &
        (~df['smap_star_v2'].isna())
    )

    # Variant 2: V2_sansEtat = SMAP - (phi_0 + phi_removable + phi_doy_sin + phi_doy_cos)
    # Keeping antecedent surface soil moisture and distance to wilting point in SMAP
    phi_sans_etat = phi_0 + phi_removable + phi_doy_sin + phi_doy_cos
    df['smap_star_v2_sans_etat'] = df['smap_sm'] - phi_sans_etat
    df['d_res_v2_sans_etat'] = df['smap_star_v2_sans_etat'] - df['ssm_ol_daily']
    df['under_wlt_v2_sans_etat'] = (df['smap_star_v2_sans_etat'] < df['wlt_thresh']).astype(int)
    df['assimilable_v2_sans_etat'] = (
        (df['under_wlt_v2_sans_etat'] == 0) &
        (df['smap_star_v2_sans_etat'] >= 0.01) &
        (df['smap_star_v2_sans_etat'] <= 1.0) &
        (~df['smap_star_v2_sans_etat'].isna())
    )

    # 4. Populations
    # Common-2 (V2 and B2-train, identical to Decision 15 reference)
    df['assimilable_common_2'] = (
        df['assimilable_b2_train'] &
        df['assimilable_v2']
    )

    # Common-3 (V2, B2-train, and V2_sansEtat)
    df['assimilable_common_3'] = (
        df['assimilable_b2_train'] &
        df['assimilable_v2'] &
        df['assimilable_v2_sans_etat']
    )

    # 5. STRICT ASSERTIONS: Bit-for-bit reproduction of Decision 15 on Specific Assimilable sample (< 1e-6)
    ref_file = os.path.join(REPORTS_DIR, "phase2c_lgb_metrics.csv" if year == 2019 else "phase3_test2020_metrics.csv")
    if not os.path.exists(ref_file):
        raise FileNotFoundError(f"Missing reference metrics file: {ref_file}")
    ref_df = pd.read_csv(ref_file)

    for model_name, star_col, d_col, assim_col, ref_model in [
        ('LGB_V2_Nominal', 'smap_star_v2', 'd_res_v2', 'assimilable_v2', 'LGB_V2_Rem_ContextRep'),
        ('B2_train_CDF', 'smap_star_b2_train', 'd_res_b2_train', 'assimilable_b2_train', 'B2_train_CDF')
    ]:
        sub_chk = df[df[assim_col]].copy()
        n_calc = len(sub_chk)
        pct_calc = n_calc / n_base_qc * 100.0
        bias_calc = float(np.mean(sub_chk[d_col].values))
        rmse_calc = float(np.sqrt(np.mean(sub_chk[d_col].values ** 2)))

        anom_raw = (sub_chk['smap_sm'] - sub_chk.groupby(['pixel_id', 'month'])['smap_sm'].transform('mean')).values
        anom_star = (sub_chk[star_col] - sub_chk.groupby(['pixel_id', 'month'])[star_col].transform('mean')).values
        valid_a = ~(np.isnan(anom_raw) | np.isnan(anom_star))
        ranom_calc = float(np.corrcoef(anom_raw[valid_a], anom_star[valid_a])[0, 1])

        ref_row = ref_df[(ref_df['evaluation_population'] == 'Specific_Assimilable') & (ref_df['model'] == ref_model)].iloc[0]

        diff_bias = abs(bias_calc - ref_row['bias'])
        diff_rmse = abs(rmse_calc - ref_row['rmse'])
        diff_ranom = abs(ranom_calc - ref_row['r_anom_with_smap_raw'])
        diff_pct = abs(pct_calc - ref_row['assimilable_pct'])
        diff_n = abs(n_calc - ref_row['n_assimilable'])

        print(f"[{year} {model_name}] ASSERT CHECK vs Decision 15: diff_bias={diff_bias:.2e}, diff_rmse={diff_rmse:.2e}, diff_ranom={diff_ranom:.2e}, diff_pct={diff_pct:.2e}")
        if diff_bias >= 1e-6 or diff_rmse >= 1e-6 or diff_ranom >= 1e-6 or diff_pct >= 1e-6 or diff_n != 0:
            err_msg = (
                f"Discrepancy in Year {year} for {model_name}:\n"
                f"  n_assimilable: calc={n_calc}, ref={ref_row['n_assimilable']} (diff={diff_n})\n"
                f"  pct: calc={pct_calc}, ref={ref_row['assimilable_pct']} (diff={diff_pct})\n"
                f"  bias: calc={bias_calc}, ref={ref_row['bias']} (diff={diff_bias})\n"
                f"  rmse: calc={rmse_calc}, ref={ref_row['rmse']} (diff={diff_rmse})\n"
                f"  r_anom: calc={ranom_calc}, ref={ref_row['r_anom_with_smap_raw']} (diff={diff_ranom})"
            )
            raise AssertionError(err_msg)

    print(f"=== Year {year} Decision 15 reproductions verified (< 1e-6)! ===")

    models_to_eval = [
        ('V2_sansEtat', 'd_res_v2_sans_etat', 'smap_star_v2_sans_etat', 'assimilable_v2_sans_etat', 'under_wlt_v2_sans_etat'),
        ('LGB_V2_Nominal', 'd_res_v2', 'smap_star_v2', 'assimilable_v2', 'under_wlt_v2'),
        ('B2_train_CDF', 'd_res_b2_train', 'smap_star_b2_train', 'assimilable_b2_train', 'under_wlt_b2_train'),
    ]

    populations = [
        ('Specific_Assimilable', None),
        ('Common_Assimilable_2', 'assimilable_common_2'),
        ('Common_Assimilable_3', 'assimilable_common_3'),
    ]

    # 6. Compute Protocol 2a Metrics
    print(f"Computing overall metrics for Year {year}...")
    metrics_rows = []
    for pop_name, pop_col in populations:
        for name, d_col, star_col, assim_col, wlt_col in models_to_eval:
            if pop_col is None:
                sub = df[df[assim_col]].copy()
                n_wlt = int(df[wlt_col].sum())
            else:
                sub = df[df[pop_col]].copy()
                n_wlt = 0

            n_assim = len(sub)
            d_vals = sub[d_col].values
            bias = float(np.mean(d_vals))
            rmse = float(np.sqrt(np.mean(d_vals ** 2)))
            ubrmse = float(np.sqrt(np.var(d_vals)))

            ol_vals = sub['ssm_ol_daily'].values
            star_vals = sub[star_col].values
            r_ol = float(np.corrcoef(star_vals, ol_vals)[0, 1]) if len(sub) > 1 else np.nan

            anom_raw = (sub['smap_sm'] - sub.groupby(['pixel_id', 'month'])['smap_sm'].transform('mean')).values
            anom_star = (sub[star_col] - sub.groupby(['pixel_id', 'month'])[star_col].transform('mean')).values
            valid_a = ~(np.isnan(anom_raw) | np.isnan(anom_star))
            r_anom = float(np.corrcoef(anom_raw[valid_a], anom_star[valid_a])[0, 1]) if valid_a.sum() > 10 else np.nan

            contrast, ci_low, ci_high, n_px_gt30, n_px_0, n_blocks_gt30, n_blocks_0, status = compute_gmia_contrast_bootstrap(sub, d_col)

            metrics_rows.append({
                'year': year,
                'evaluation_population': pop_name,
                'model': name,
                'n_assimilable': n_assim,
                'assimilable_pct': n_assim / n_base_qc * 100.0,
                'wilt_rejections': n_wlt,
                'wilt_rejection_pct': n_wlt / n_base_qc * 100.0,
                'bias': bias,
                'rmse': rmse,
                'ubrmse': ubrmse,
                'r_smapstar_vs_ol': r_ol,
                'r_anom_with_smap_raw': r_anom,
                'gmia_contrast_cl_jja': contrast,
                'gmia_contrast_ci_low': ci_low,
                'gmia_contrast_ci_high': ci_high,
                'n_px_gt30': n_px_gt30,
                'n_px_0': n_px_0,
                'n_blocks_gt30': n_blocks_gt30,
                'n_blocks_0': n_blocks_0,
                'contrast_status': status
            })

    df_metrics = pd.DataFrame(metrics_rows)
    csv_metrics = os.path.join(REPORTS_DIR, f"phase3_v2_sans_etat_metrics_{year}.csv")
    df_metrics.to_csv(csv_metrics, index=False)
    print(f"Saved: {csv_metrics}")

    # 7. Seasonal Metrics
    seasons = ['DJF', 'MAM', 'JJA', 'SON', 'Annual']
    seasonal_rows = []
    for pop_name, pop_col in populations:
        for name, d_col, star_col, assim_col, wlt_col in models_to_eval:
            for s in seasons:
                df_s = df if s == 'Annual' else df[df['season'] == s]
                n_s_qc = len(df_s)

                if pop_col is None:
                    sub_s = df_s[df_s[assim_col]].copy()
                    n_wlt_s = int(df_s[wlt_col].sum())
                else:
                    sub_s = df_s[df_s[pop_col]].copy()
                    n_wlt_s = 0

                n_assim_s = len(sub_s)
                d_vals_s = sub_s[d_col].values
                bias_s = float(np.mean(d_vals_s)) if n_assim_s > 0 else np.nan
                rmse_s = float(np.sqrt(np.mean(d_vals_s ** 2))) if n_assim_s > 0 else np.nan
                ubrmse_s = float(np.sqrt(np.var(d_vals_s))) if n_assim_s > 0 else np.nan

                ol_vals_s = sub_s['ssm_ol_daily'].values
                star_vals_s = sub_s[star_col].values
                r_ol_s = float(np.corrcoef(star_vals_s, ol_vals_s)[0, 1]) if n_assim_s > 1 else np.nan

                anom_raw_s = (sub_s['smap_sm'] - sub_s.groupby(['pixel_id', 'month'])['smap_sm'].transform('mean')).values
                anom_star_s = (sub_s[star_col] - sub_s.groupby(['pixel_id', 'month'])[star_col].transform('mean')).values
                valid_as = ~(np.isnan(anom_raw_s) | np.isnan(anom_star_s))
                r_anom_s = float(np.corrcoef(anom_raw_s[valid_as], anom_star_s[valid_as])[0, 1]) if valid_as.sum() > 10 else np.nan

                seasonal_rows.append({
                    'year': year,
                    'evaluation_population': pop_name,
                    'model': name,
                    'season': s,
                    'n_eval_qc': n_s_qc,
                    'n_assimilable': n_assim_s,
                    'assimilable_pct': n_assim_s / n_s_qc * 100.0,
                    'wilt_rejections': n_wlt_s,
                    'wilt_rejection_pct': n_wlt_s / n_s_qc * 100.0,
                    'bias': bias_s,
                    'rmse': rmse_s,
                    'ubrmse': ubrmse_s,
                    'r_smapstar_vs_ol': r_ol_s,
                    'r_anom_with_smap_raw': r_anom_s
                })

    df_seasonal = pd.DataFrame(seasonal_rows)
    csv_seasonal = os.path.join(REPORTS_DIR, f"phase3_v2_sans_etat_seasonal_{year}.csv")
    df_seasonal.to_csv(csv_seasonal, index=False)
    print(f"Saved: {csv_seasonal}")
    print(f"Year {year} evaluated in {time.time()-t_start:.1f}s")

    return df_metrics, df_seasonal


def main():
    t0 = time.time()
    print("=== STARTING V2_sansEtat SENSITIVITY EVALUATION ===")

    # 1. Feature groups and indices
    cols_rem, cols_ret, cols_ctx_rep, cols_ctx_proc, feature_cols = load_feature_groups()
    idx_rem = [feature_cols.index(c) for c in cols_rem]
    idx_doy_sin = feature_cols.index('doy_sin')
    idx_doy_cos = feature_cols.index('doy_cos')
    idx_ctx_rep = [feature_cols.index(c) for c in cols_ctx_rep]

    # 2. Static fields & CDF LUT
    with nc.Dataset(STATIC_FILE) as ds:
        landmask = ds.variables['landmask'][:]
        soil_wlt = ds.variables['soil_wlt'][:]
        dom_soil = ds.variables['dominant_soiltype'][:]

    lut_b2_train = np.load(LUT_B2_TRAIN_FILE)

    # 3. Evaluate 2019 and 2020
    df_metrics_2019, df_seasonal_2019 = evaluate_year(
        2019, feature_cols, idx_rem, idx_doy_sin, idx_doy_cos, idx_ctx_rep,
        landmask, soil_wlt, dom_soil, lut_b2_train
    )
    df_metrics_2020, df_seasonal_2020 = evaluate_year(
        2020, feature_cols, idx_rem, idx_doy_sin, idx_doy_cos, idx_ctx_rep,
        landmask, soil_wlt, dom_soil, lut_b2_train
    )

    # 4. Generate Markdown synthesis report (ZERO hardcoded numbers)
    md_path = os.path.join(REPORTS_DIR, "phase3_v2_sans_etat_report.md")
    print(f"\nGenerating Markdown report: {md_path}...")

    with open(md_path, "w", encoding="utf-8") as f:
        f.write("# Analyse de Sensibilité Post Hoc : Variante V2_sansEtat\n\n")
        f.write("> **Mention méthodologique obligatoire** : sensibilité post hoc ; 2020 n'est plus scellé.\n")
        f.write("> Cette analyse est **purement descriptive** et ne comporte aucun critère succès/échec.\n\n")

        f.write("## 1. Définition Mathématique\n\n")
        f.write("La variante $V2_{\\text{sansEtat}}$ est définie par :\n\n")
        f.write("$$\\mathrm{SMAP}^*_{V2\\_\\text{sansEtat}} = \\mathrm{SMAP} - (\\phi_0 + \\Phi_{\\text{removable}} + \\Phi_{\\text{doy\\_sin}} + \\Phi_{\\text{doy\\_cos}})$$\n\n")
        f.write("Elle retire du signal SMAP la constante $\\phi_0$, l'ensemble des 47 variables statiques et d'observation ($\\Phi_{\\text{removable}}$), ainsi que l'harmonique du cycle saisonnier ($\\Phi_{\\text{doy\\_sin}} + \\Phi_{\\text{doy\\_cos}}$). ")
        f.write("À la différence de la variante nominale $V2$, les contributions de l'état de surface antécédent ($\\phi(\\text{ssm\\_lag1})$) et de la distance au point de flétrissement ($\\phi(\\text{ssm\\_rel\\_wilt\\_ref\\_lag1})$) sont **conservées** dans SMAP.\n\n")

        for yr, df_m in [(2019, df_metrics_2019), (2020, df_metrics_2020)]:
            f.write(f"## 2. Performances Globales ({yr})\n\n")

            f.write(f"### Échantillon Spécifique Assimilable ({yr})\n\n")
            f.write("| Modèle | Obs Assimilables | % Assimilables | Rejets Flétrissement | Biais (m³/m³) | RMSE (m³/m³) | ubRMSE (m³/m³) | $r(\\mathrm{SMAP}^*, \\mathrm{SSM}_{\\mathrm{OL}})$ | $r_{\\mathrm{anom}}$ | Contraste GMIA (JJA) |\n")
            f.write("| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |\n")
            sub_spec = df_m[df_m['evaluation_population'] == 'Specific_Assimilable']
            for _, r in sub_spec.iterrows():
                f.write(f"| {r['model']} | {int(r['n_assimilable']):,} | {r['assimilable_pct']:.2f}% | {int(r['wilt_rejections']):,} ({r['wilt_rejection_pct']:.2f}%) | {r['bias']:+.4f} | {r['rmse']:.4f} | {r['ubrmse']:.4f} | {r['r_smapstar_vs_ol']:.4f} | {r['r_anom_with_smap_raw']:.4f} | {r['gmia_contrast_cl_jja']:+.4f} |\n")
            f.write("\n")

            f.write(f"### Échantillon Commun à Deux Méthodes : V2 et B2-train ({yr})\n\n")
            f.write("| Modèle | Obs Communes | Biais (m³/m³) | RMSE (m³/m³) | ubRMSE (m³/m³) | $r(\\mathrm{SMAP}^*, \\mathrm{SSM}_{\\mathrm{OL}})$ | $r_{\\mathrm{anom}}$ | Contraste GMIA (JJA) |\n")
            f.write("| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |\n")
            sub_comm2 = df_m[df_m['evaluation_population'] == 'Common_Assimilable_2']
            for _, r in sub_comm2.iterrows():
                f.write(f"| {r['model']} | {int(r['n_assimilable']):,} | {r['bias']:+.4f} | {r['rmse']:.4f} | {r['ubrmse']:.4f} | {r['r_smapstar_vs_ol']:.4f} | {r['r_anom_with_smap_raw']:.4f} | {r['gmia_contrast_cl_jja']:+.4f} |\n")
            f.write("\n")

            f.write(f"### Échantillon Commun à Trois Méthodes : V2, B2-train et V2_sansEtat ({yr})\n\n")
            f.write("| Modèle | Obs Communes | Biais (m³/m³) | RMSE (m³/m³) | ubRMSE (m³/m³) | $r(\\mathrm{SMAP}^*, \\mathrm{SSM}_{\\mathrm{OL}})$ | $r_{\\mathrm{anom}}$ | Contraste GMIA (JJA) |\n")
            f.write("| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |\n")
            sub_comm3 = df_m[df_m['evaluation_population'] == 'Common_Assimilable_3']
            for _, r in sub_comm3.iterrows():
                f.write(f"| {r['model']} | {int(r['n_assimilable']):,} | {r['bias']:+.4f} | {r['rmse']:.4f} | {r['ubrmse']:.4f} | {r['r_smapstar_vs_ol']:.4f} | {r['r_anom_with_smap_raw']:.4f} | {r['gmia_contrast_cl_jja']:+.4f} |\n")
            f.write("\n")

        f.write("## 3. Synthèse Comparative Saisonnée (Échantillon Spécifique)\n\n")
        f.write("| Année | Saison | Modèle | Biais (m³/m³) | RMSE (m³/m³) | ubRMSE (m³/m³) | $r(\\mathrm{SMAP}^*, \\mathrm{SSM}_{\\mathrm{OL}})$ | $r_{\\mathrm{anom}}$ |\n")
        f.write("| :---: | :---: | :--- | :---: | :---: | :---: | :---: | :---: |\n")
        for yr, df_s in [(2019, df_seasonal_2019), (2020, df_seasonal_2020)]:
            sub_s = df_s[df_s['evaluation_population'] == 'Specific_Assimilable']
            for _, r in sub_s.iterrows():
                f.write(f"| {yr} | {r['season']} | {r['model']} | {r['bias']:+.4f} | {r['rmse']:.4f} | {r['ubrmse']:.4f} | {r['r_smapstar_vs_ol']:.4f} | {r['r_anom_with_smap_raw']:.4f} |\n")
        f.write("\n")

    print(f"Report successfully saved to {md_path}")
    print(f"=== V2_sansEtat Evaluation completed in {time.time()-t0:.1f}s ===")


if __name__ == "__main__":
    main()
