#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/41_generate_p3_note_spatial_tradeoff_2020.py

Generates a publication-quality 2 x 3 spatial figure for the P3 scientific
discussion note comparing NoCDF (raw SMAP), CDF-train (2016-2018 LDT CDF),
and SAR-V2 (saved LightGBM + exact TreeSHAP model trained on 2016-2018)
over northern Morocco during the independent test year 2020.

Evaluation protocol (read-only, zero retraining, zero new assimilation):
- Uses the saved 2020 modeling table, saved TreeSHAP attributions
  (data/interim/lgb_contrib_2020.npy), and saved B2-train CDF LUT fitted
  strictly on 2016-01-01 to 2019-01-01 (experiments/ldt_b2_train/).
- Evaluates on the exact common evaluation sample of manuscript Table 8
  (Pop3_Common7_Dec15: intersection of the 7 Decision-15 methods passing
  pre-wilting LIS QC and post-rescaling wilting-point/valid-range checks;
  N = 1,555,724 pixel-day-overpass observations), guaranteeing identical
  temporal support across methods at every pixel.
- Follows the existing anomaly definition (monthly pixel-mean removal within
  the evaluation sample) and minimum per-pixel sample threshold
  (min_obs_pixel_corr = 10, from configs/phase6_closure.yaml).
- Asserts exact reproduction (< 1e-6) against committed Table 8 pooled metrics
  (reports/phase3_test2020_metrics.csv and reports/phase5_offline_populations.csv)
  and Phase 6 Bloc A pixel-wise quantiles
  (reports/phase6/blocA_pixel_temporal_distribution.csv).

Deliverables:
- figures/p3_note/F_p3_note_spatial_tradeoff_2020.png (600 dpi)
- figures/p3_note/F_p3_note_spatial_tradeoff_2020.pdf (vector PDF)
- reports/p3_note_spatial_tradeoff_2020_pixel_metrics.csv
- reports/p3_note_spatial_tradeoff_2020_pixel_metrics.nc
- reports/p3_note_spatial_tradeoff_2020_summary.csv
"""

import os
import time
import yaml
import numpy as np
import pandas as pd
import netCDF4 as nc

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.ticker import FixedLocator, FuncFormatter

# =============================================================================
# Paths and Configuration
# =============================================================================
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CFG_PHASE6 = os.path.join(BASE_DIR, "configs", "phase6_closure.yaml")
CFG_TARGET = os.path.join(BASE_DIR, "configs", "target.yaml")

TABLE_2020 = os.path.join(
    BASE_DIR, "data", "processed", "modeling_table", "sar_modeling_table_2020.parquet"
)
INTERIM_DIR = os.path.join(BASE_DIR, "data", "interim")
STATIC_NC = os.path.join(INTERIM_DIR, "static", "static_predictors.nc")
CONTRIB_2020_NPY = os.path.join(INTERIM_DIR, "lgb_contrib_2020.npy")

B1_CLIM_CSV = os.path.join(INTERIM_DIR, "b1_climatology_2016_2018.csv")
B1_PIX_CSV = os.path.join(INTERIM_DIR, "b1_pixel_fallback_2016_2018.csv")
CDF_B2_OBS_NC = os.path.join(BASE_DIR, "data", "raw_copied", "smap_obs_cdf_NorthMor.nc")
LUT_B2_NPY = os.path.join(INTERIM_DIR, "lut_cdf_rescaling.npy")
CDF_B2_TRAIN_OBS_NC = os.path.join(
    BASE_DIR, "experiments", "ldt_b2_train", "OUTPUT_obs", "smap_obs_cdf_NorthMor.nc"
)
LUT_B2_TRAIN_NPY = os.path.join(INTERIM_DIR, "lut_cdf_b2_train.npy")

REF_TEST2020_CSV = os.path.join(BASE_DIR, "reports", "phase3_test2020_metrics.csv")
REF_OFFLINE_POP_CSV = os.path.join(BASE_DIR, "reports", "phase5_offline_populations.csv")
REF_BLOCA_PIX_CSV = os.path.join(
    BASE_DIR, "reports", "phase6", "blocA_pixel_temporal_distribution.csv"
)

OUT_FIG_DIR = os.path.join(BASE_DIR, "figures", "p3_note")
OUT_PNG = os.path.join(OUT_FIG_DIR, "F_p3_note_spatial_tradeoff_2020.png")
OUT_PDF = os.path.join(OUT_FIG_DIR, "F_p3_note_spatial_tradeoff_2020.pdf")
OUT_CSV = os.path.join(BASE_DIR, "reports", "p3_note_spatial_tradeoff_2020_pixel_metrics.csv")
OUT_NC = os.path.join(BASE_DIR, "reports", "p3_note_spatial_tradeoff_2020_pixel_metrics.nc")
OUT_SUMMARY_CSV = os.path.join(BASE_DIR, "reports", "p3_note_spatial_tradeoff_2020_summary.csv")

# Feature ordering matching lgb_model_2016_2018.txt and scripts/10, 11, 23, 37
COLS_REMOVABLE = [
    "elevation", "slope_deg", "slopetype",
    "texture_frac_1", "texture_frac_2", "texture_frac_3", "texture_frac_4",
    "texture_frac_5", "texture_frac_6", "texture_frac_7", "texture_frac_8",
    "texture_frac_9", "texture_frac_10", "texture_frac_11", "texture_frac_12",
    "texture_frac_13", "texture_frac_14", "texture_frac_15", "texture_frac_16",
    "landcover_frac_1", "landcover_frac_2", "landcover_frac_3", "landcover_frac_4",
    "landcover_frac_5", "landcover_frac_6", "landcover_frac_7", "landcover_frac_8",
    "landcover_frac_9", "landcover_frac_10", "landcover_frac_11", "landcover_frac_12",
    "landcover_frac_13", "landcover_frac_14", "landcover_frac_15", "landcover_frac_16",
    "landcover_frac_17", "landcover_frac_18", "landcover_frac_19", "landcover_frac_20",
    "static_water_body_fraction", "surface_flag",
    "surface_temperature", "roughness_coefficient", "roughness_is_nan",
    "vegetation_opacity", "vegetation_water_content", "pass_is_pm",
]
COLS_RETAINED = [
    "irrigfrac_gmia", "delta_precip_imerg_mswep", "precip_mswep",
    "precip_1d_sum", "precip_3d_sum", "precip_7d_sum", "days_since_rain_gt_1mm",
]
COLS_CONTEXT_REP = ["doy_sin", "doy_cos", "ssm_lag1", "ssm_rel_wilt_ref_lag1"]
COLS_CONTEXT_PROC = [
    "sm_layer2_lag1", "sm_layer3_lag1", "sm_layer4_lag1",
    "rzsm_lag1", "et_lag1", "surface_runoff_lag1", "baseflow_lag1", "lai_lag1",
]
FEATURE_COLS = COLS_REMOVABLE + COLS_RETAINED + COLS_CONTEXT_REP + COLS_CONTEXT_PROC


# =============================================================================
# Core Computation Helpers (Matching scripts/11, 23, 37 verbatim)
# =============================================================================
def apply_lut(lut_arr, obs_x, months, tiles, smap_vals):
    """Apply precomputed LDT monthly 100-bin CDF matching lookup table."""
    obs_delta = obs_x[1, :, :] - obs_x[0, :, :]
    obs_x0 = obs_x[0, :, :]
    m_indices = months - 1
    res = np.full(len(months), np.nan, dtype=np.float32)
    for m in range(12):
        mask_m = m_indices == m
        if not np.any(mask_m):
            continue
        sub_tiles = tiles[mask_m]
        sub_smap = smap_vals[mask_m]
        sub_delta = obs_delta[m, sub_tiles]
        sub_x0 = obs_x0[m, sub_tiles]
        valid_sub = (sub_delta > 0) & (sub_tiles >= 0) & (sub_smap >= 0.01) & (sub_smap <= 1.0)
        binvals = np.zeros(len(sub_tiles), dtype=int)
        binvals[valid_sub] = (
            np.floor((sub_smap[valid_sub] - sub_x0[valid_sub]) / sub_delta[valid_sub] + 0.5).astype(int) + 1
        )
        binvals = np.clip(binvals, 1, 100) - 1
        rescaled_m = np.full(len(sub_tiles), np.nan, dtype=np.float32)
        rescaled_m[valid_sub] = lut_arr[binvals[valid_sub], m, sub_tiles[valid_sub]]
        res[mask_m] = rescaled_m
    return res.astype(np.float64)


def center_anomalies_by_pixel_month(pm_inv, vals):
    """Subtract (pixel_id, month) mean within the evaluation sample."""
    n_keys = int(pm_inv.max()) + 1
    cnt = np.bincount(pm_inv, minlength=n_keys)
    means = np.bincount(pm_inv, weights=vals, minlength=n_keys) / np.maximum(cnt, 1)
    return vals - means[pm_inv]


def compute_pooled_metrics(ol_v, star_v, anom_raw, anom_star):
    """Compute pooled Table-8 metrics on the common evaluation sample."""
    d = star_v - ol_v
    bias = float(np.mean(d))
    rmse = float(np.sqrt(np.mean(d * d)))
    ubrmse = float(np.sqrt(np.var(d)))
    r_ol = float(np.corrcoef(star_v, ol_v)[0, 1])
    r_anom = float(np.corrcoef(anom_raw, anom_star)[0, 1])
    return dict(
        n_obs=int(len(d)),
        bias=bias,
        rmse=rmse,
        ubrmse=ubrmse,
        r_ol=r_ol,
        r_anom=r_anom,
    )


def compute_pixel_metrics(p_inv, n_p, cnt, ol_v, star_v, anom_raw, anom_star, min_obs):
    """
    Compute per-pixel RMSE, bias, ubRMSE, and temporal anomaly correlation r_anom
    for all pixels present in the common sample, masking pixels with n_obs < min_obs
    or undefined correlation (zero anomaly variance).
    """
    c = cnt.astype(np.float64)
    d = star_v - ol_v
    sd = np.bincount(p_inv, weights=d, minlength=n_p)
    sd2 = np.bincount(p_inv, weights=d * d, minlength=n_p)
    bias_all = sd / c
    rmse_all = np.sqrt(np.maximum(sd2 / c, 0.0))
    ubrmse_all = np.sqrt(np.maximum(sd2 / c - bias_all * bias_all, 0.0))

    sx = np.bincount(p_inv, weights=anom_raw, minlength=n_p)
    sy = np.bincount(p_inv, weights=anom_star, minlength=n_p)
    sx2 = np.bincount(p_inv, weights=anom_raw * anom_raw, minlength=n_p)
    sy2 = np.bincount(p_inv, weights=anom_star * anom_star, minlength=n_p)
    sxy = np.bincount(p_inv, weights=anom_raw * anom_star, minlength=n_p)

    var_x = np.maximum(sx2 - sx * sx / c, 0.0)
    var_y = np.maximum(sy2 - sy * sy / c, 0.0)
    denom = np.sqrt(var_x * var_y)
    defined_corr = denom > 1e-12
    r_anom_all = np.where(
        defined_corr,
        (sxy - sx * sy / c) / np.where(defined_corr, denom, 1.0),
        np.nan,
    )
    # Clip floating-point overshoot beyond [-1, 1]
    r_anom_all = np.where(np.isfinite(r_anom_all), np.clip(r_anom_all, -1.0, 1.0), np.nan)

    keep = cnt >= min_obs
    rmse_masked = np.where(keep, rmse_all, np.nan)
    bias_masked = np.where(keep, bias_all, np.nan)
    ubrmse_masked = np.where(keep, ubrmse_all, np.nan)
    r_anom_masked = np.where(keep & defined_corr, r_anom_all, np.nan)

    return dict(
        rmse=rmse_masked,
        bias=bias_masked,
        ubrmse=ubrmse_masked,
        r_anom=r_anom_masked,
        defined_corr_all=defined_corr,
        n_undef_ge_min_obs=int(np.sum(keep & (~defined_corr))),
        n_undef_lt_min_obs=int(np.sum((~keep) & (~defined_corr))),
    )


# =============================================================================
# Data Preparation & Audits
# =============================================================================
def compute_all_2020_metrics():
    t0 = time.time()
    with open(CFG_PHASE6, "r", encoding="utf-8") as f:
        cfg6 = yaml.safe_load(f)
    with open(CFG_TARGET, "r", encoding="utf-8") as f:
        cfgt = yaml.safe_load(f)

    n_rows = int(cfgt["domain"]["rows_lat"])
    n_cols = int(cfgt["domain"]["cols_lon"])
    wilt_off = float(cfg6["constants"]["wilting_qc_offset_m3m3"])
    sm_min_v = float(cfg6["constants"]["smap_valid_min_m3m3"])
    sm_max_v = float(cfg6["constants"]["smap_valid_max_m3m3"])
    min_obs = int(cfg6["blocA"]["min_obs_pixel_corr"])  # 10 (project convention)
    tol = float(cfg6["assertions"]["default_atol"])     # 1e-6

    with nc.Dataset(STATIC_NC, "r") as ds:
        lat = np.asarray(ds.variables["lat"][:], dtype=np.float64)
        lon = np.asarray(ds.variables["lon"][:], dtype=np.float64)
        landmask = np.asarray(ds.variables["landmask"][:], dtype=np.int32)
        soil_wlt = np.asarray(ds.variables["soil_wlt"][:], dtype=np.float64)

    n_land_total = int(np.sum(landmask == 1))
    assert (n_rows, n_cols) == landmask.shape == (121, 181)

    tile_map = np.full((n_rows, n_cols), -1, dtype=int)
    t_idx = 0
    for r in range(n_rows):
        for c in range(n_cols):
            if landmask[r, c] == 1:
                tile_map[r, c] = t_idx
                t_idx += 1

    # Load 2020 modeling table & apply standard pre-wilting LIS QC
    cols_load = [
        "pixel_id", "month", "smap_sm", "ssm_ol_daily", "target_d",
        "qc_lis_rain", "qc_lis_frozen", "qc_lis_forest", "qc_lis_snow",
        "qc_lis_high_veg", "qc_lis_sat_limit", "qc_lis_vwc_gt_5",
    ]
    df_raw = pd.read_parquet(TABLE_2020, columns=cols_load)
    qc_nw = (
        (df_raw["qc_lis_rain"] == 0)
        & (df_raw["qc_lis_frozen"] == 0)
        & (df_raw["qc_lis_forest"] == 0)
        & (df_raw["qc_lis_snow"] == 0)
        & (df_raw["qc_lis_high_veg"] == 0)
        & (df_raw["qc_lis_sat_limit"] == 0)
        & (df_raw["qc_lis_vwc_gt_5"] == 0)
        & (~df_raw["target_d"].isna())
        & (~df_raw["smap_sm"].isna())
    )
    df = df_raw.loc[qc_nw].copy().reset_index(drop=True)
    n_base_qc = len(df)
    n_qc_valid_pixels = int(df["pixel_id"].nunique())
    del df_raw

    # Load B1 climatology and CDF LUTs (all 7 methods needed solely to reproduce
    # the exact Pop3_Common7_Dec15 intersection of manuscript Table 8)
    b1_clim = pd.read_csv(B1_CLIM_CSV)
    b1_pix = pd.read_csv(B1_PIX_CSV)
    global_fb = float(b1_pix["b1_pixel_fallback"].mean())
    df = df.merge(b1_clim, on=["pixel_id", "month"], how="left")
    df = df.merge(b1_pix, on="pixel_id", how="left")
    b1_bias = df["b1_bias"].fillna(df["b1_pixel_fallback"]).fillna(global_fb).values.astype(np.float64)

    px = df["pixel_id"].values.astype(np.int32)
    mo = df["month"].values.astype(np.int16)
    raw_v = df["smap_sm"].values.astype(np.float64)
    ol_v = df["ssm_ol_daily"].values.astype(np.float64)

    r_idx = px // n_cols
    c_idx = px % n_cols
    tiles = tile_map[r_idx, c_idx]
    wlt_thr = soil_wlt[r_idx, c_idx] + wilt_off

    lut_b2 = np.load(LUT_B2_NPY)
    lut_b2_train = np.load(LUT_B2_TRAIN_NPY)
    with nc.Dataset(CDF_B2_OBS_NC, "r") as ds_o:
        obs_x_b2 = ds_o.variables["SoilMoist_xrange"][:, 0, :, :]
    with nc.Dataset(CDF_B2_TRAIN_OBS_NC, "r") as ds_ot:
        obs_x_tr = ds_ot.variables["SoilMoist_xrange"][:, 0, :, :]

    # Load saved exact TreeSHAP attributions for 2020 (no retraining)
    contrib = np.load(CONTRIB_2020_NPY)
    assert contrib.shape == (n_base_qc, len(FEATURE_COLS) + 1)
    idx_rem = [FEATURE_COLS.index(c) for c in COLS_REMOVABLE]
    idx_crep = [FEATURE_COLS.index(c) for c in COLS_CONTEXT_REP]
    idx_cproc = [FEATURE_COLS.index(c) for c in COLS_CONTEXT_PROC]
    phi0 = contrib[:, -1].astype(np.float64)
    phi_rem = contrib[:, idx_rem].sum(axis=1, dtype=np.float64)
    phi_crep = contrib[:, idx_crep].sum(axis=1, dtype=np.float64)
    phi_cproc = contrib[:, idx_cproc].sum(axis=1, dtype=np.float64)
    del contrib

    stars_7 = {
        "B0_Raw": raw_v,
        "B1_Climatology": raw_v - b1_bias,
        "B2_CDF_Legacy": apply_lut(lut_b2, obs_x_b2, mo, tiles, raw_v),
        "B2_train_CDF": apply_lut(lut_b2_train, obs_x_tr, mo, tiles, raw_v),
        "LGB_V1_Removable": raw_v - (phi0 + phi_rem),
        "LGB_V2_Rem_ContextRep": raw_v - (phi0 + phi_rem + phi_crep),
        "LGB_V3_Rem_AllContext": raw_v - (phi0 + phi_rem + phi_crep + phi_cproc),
    }

    # Exact Table-8 / Pop3_Common7_Dec15 intersection
    mask_pop3 = np.ones(n_base_qc, dtype=bool)
    for arr in stars_7.values():
        mask_pop3 &= np.isfinite(arr) & (arr >= wlt_thr) & (arr >= sm_min_v) & (arr <= sm_max_v)

    px3 = px[mask_pop3]
    mo3 = mo[mask_pop3]
    ol3 = ol_v[mask_pop3]
    series_3 = {
        "NoCDF": ("B0_Raw", stars_7["B0_Raw"][mask_pop3]),
        "CDF-train": ("B2_train_CDF", stars_7["B2_train_CDF"][mask_pop3]),
        "SAR-V2": ("LGB_V2_Rem_ContextRep", stars_7["LGB_V2_Rem_ContextRep"][mask_pop3]),
    }

    # Monthly pixel-mean anomaly centering on Pop3_Common7_Dec15
    pm_keys = px3.astype(np.int64) * 16 + mo3.astype(np.int64)
    uniq_pm, pm_inv = np.unique(pm_keys, return_inverse=True)
    anom_raw = center_anomalies_by_pixel_month(pm_inv, series_3["NoCDF"][1])

    uniq_px, p_inv = np.unique(px3, return_inverse=True)
    n_p = len(uniq_px)
    cnt_px = np.bincount(p_inv, minlength=n_p)

    # Distinct months and effective anomaly DoF per pixel
    px_of_pm = uniq_pm // 16
    _, pm_p_inv = np.unique(px_of_pm, return_inverse=True)
    n_months_px = np.bincount(pm_p_inv, minlength=n_p)
    dof_px = cnt_px - n_months_px

    # Reference CSVs for strict audit assertions
    df_ref_t8 = pd.read_csv(REF_TEST2020_CSV)
    df_ref_pop = pd.read_csv(REF_OFFLINE_POP_CSV)
    df_ref_bloca = pd.read_csv(REF_BLOCA_PIX_CSV)

    pooled_results = {}
    pixel_results = {}
    summary_rows = []

    for disp_name, (model_key, star_arr) in series_3.items():
        anom_star = anom_raw if disp_name == "NoCDF" else center_anomalies_by_pixel_month(pm_inv, star_arr)
        pmet = compute_pooled_metrics(ol3, star_arr, anom_raw, anom_star)
        pxmet = compute_pixel_metrics(p_inv, n_p, cnt_px, ol3, star_arr, anom_raw, anom_star, min_obs)
        pooled_results[disp_name] = pmet
        pixel_results[disp_name] = pxmet

        # 1. Assert pooled reproduction vs Table 8 (phase3_test2020_metrics.csv & phase5_offline_populations.csv)
        ref_t8 = df_ref_t8[
            (df_ref_t8["evaluation_population"] == "Common_Assimilable")
            & (df_ref_t8["model"] == model_key)
        ].iloc[0]
        ref_p5 = df_ref_pop[
            (df_ref_pop["year"] == 2020)
            & (df_ref_pop["population"] == "Pop3_Common7_Dec15")
            & (df_ref_pop["model"] == model_key)
        ].iloc[0]
        assert pmet["n_obs"] == int(ref_t8["n_assimilable"]) == int(ref_p5["n_obs"])
        for mk, rcol in [
            ("bias", "bias"),
            ("rmse", "rmse"),
            ("ubrmse", "ubrmse"),
            ("r_ol", "r_smapstar_vs_ol"),
            ("r_anom", "r_anom_with_smap_raw"),
        ]:
            assert abs(pmet[mk] - float(ref_t8[rcol])) < tol, f"Mismatch vs phase3_test2020 ({disp_name} {mk})"
            assert abs(pmet[mk] - float(ref_p5[rcol])) < tol, f"Mismatch vs phase5_offline ({disp_name} {mk})"

        # 2. Assert pixel-wise distribution reproduction vs Phase 6 Bloc A
        ref_ba = df_ref_bloca[
            (df_ref_bloca["year"] == 2020)
            & (df_ref_bloca["season"] == "Annual")
            & (df_ref_bloca["population"] == "Pop3_Common7_Dec15")
            & (df_ref_bloca["model"] == model_key)
        ].iloc[0]
        valid_rmse = pxmet["rmse"][np.isfinite(pxmet["rmse"])]
        valid_ranom = pxmet["r_anom"][np.isfinite(pxmet["r_anom"])]
        assert len(valid_rmse) == int(ref_ba["n_pixels_eval"])
        assert abs(float(np.median(valid_rmse)) - float(ref_ba["rmse_med"])) < tol
        assert abs(float(np.percentile(valid_rmse, 25)) - float(ref_ba["rmse_q25"])) < tol
        assert abs(float(np.percentile(valid_rmse, 75)) - float(ref_ba["rmse_q75"])) < tol
        assert abs(float(np.median(valid_ranom)) - float(ref_ba["r_anom_med"])) < tol
        assert abs(float(np.percentile(valid_ranom, 25)) - float(ref_ba["r_anom_q25"])) < tol
        assert abs(float(np.percentile(valid_ranom, 75)) - float(ref_ba["r_anom_q75"])) < tol

        if disp_name == "NoCDF":
            assert np.allclose(valid_ranom, 1.0, atol=1e-12), "NoCDF r_anom must equal 1 by construction"

        n_valid_px = len(valid_rmse)
        summary_rows.append({
            "method": disp_name,
            "model_key": model_key,
            "evaluation_year": 2020,
            "population": "Pop3_Common7_Dec15",
            "min_obs_per_pixel": min_obs,
            "n_obs_pooled": pmet["n_obs"],
            "n_land_pixels_domain": n_land_total,
            "n_pixels_qc_valid_2020": n_qc_valid_pixels,
            "n_pixels_pop3_any": n_p,
            "n_pixels_valid_ge_min_obs": n_valid_px,
            "n_pixels_valid_r_anom": len(valid_ranom),
            "n_pixels_undef_r_anom_ge_min_obs": pxmet["n_undef_ge_min_obs"],
            "n_pixels_insufficient_1_to_9": int(np.sum(cnt_px < min_obs)),
            "n_pixels_undef_r_anom_1_to_9": pxmet["n_undef_lt_min_obs"],
            "n_pixels_zero_pop3_land": n_land_total - n_p,
            "coverage_pct_of_land_domain": n_valid_px / n_land_total * 100.0,
            "coverage_pct_of_qc_valid_pixels": n_valid_px / n_qc_valid_pixels * 100.0,
            "obs_retained_pct_ge_min_obs": float(cnt_px[cnt_px >= min_obs].sum()) / float(cnt_px.sum()) * 100.0,
            "pooled_bias_m3m3": pmet["bias"],
            "pooled_rmse_m3m3": pmet["rmse"],
            "pooled_ubrmse_m3m3": pmet["ubrmse"],
            "pooled_r_ol": pmet["r_ol"],
            "pooled_r_anom": pmet["r_anom"],
            "pixel_rmse_mean_m3m3": float(np.mean(valid_rmse)),
            "pixel_rmse_median_m3m3": float(np.median(valid_rmse)),
            "pixel_rmse_q25_m3m3": float(np.percentile(valid_rmse, 25)),
            "pixel_rmse_q75_m3m3": float(np.percentile(valid_rmse, 75)),
            "pixel_rmse_p05_m3m3": float(np.percentile(valid_rmse, 5)),
            "pixel_rmse_p95_m3m3": float(np.percentile(valid_rmse, 95)),
            "pixel_r_anom_mean": float(np.mean(valid_ranom)),
            "pixel_r_anom_median": float(np.median(valid_ranom)),
            "pixel_r_anom_q25": float(np.percentile(valid_ranom, 25)),
            "pixel_r_anom_q75": float(np.percentile(valid_ranom, 75)),
            "pixel_r_anom_p05": float(np.percentile(valid_ranom, 5)),
            "pixel_r_anom_p95": float(np.percentile(valid_ranom, 95)),
            "r_anom_by_construction": bool(disp_name == "NoCDF"),
        })

    print(
        f"[ASSERT OK] Exact reproduction (< {tol:.0e}) against Table 8 pooled metrics "
        f"(N = {int(mask_pop3.sum()):,}) and Phase 6 Bloc A pixel quantiles "
        f"(N_px = {int(np.sum(cnt_px >= min_obs)):,}, min_obs = {min_obs}) in {time.time()-t0:.1f}s."
    )

    # Assemble 2D grids (121 x 181) for plotting and NetCDF/CSV export
    grids = {
        "n_obs_pop3": np.zeros((n_rows, n_cols), dtype=np.int32),
        "n_months_pop3": np.zeros((n_rows, n_cols), dtype=np.int32),
        "dof_pop3": np.zeros((n_rows, n_cols), dtype=np.int32),
        "valid_mask": np.zeros((n_rows, n_cols), dtype=np.int8),
    }
    rr_p = uniq_px // n_cols
    cc_p = uniq_px % n_cols
    grids["n_obs_pop3"][rr_p, cc_p] = cnt_px
    grids["n_months_pop3"][rr_p, cc_p] = n_months_px
    grids["dof_pop3"][rr_p, cc_p] = dof_px
    grids["valid_mask"][rr_p, cc_p] = (cnt_px >= min_obs).astype(np.int8)

    key_map = {"NoCDF": "nocdf", "CDF-train": "cdftrain", "SAR-V2": "sarv2"}
    for disp_name, skey in key_map.items():
        for metric_name in ["rmse", "bias", "ubrmse", "r_anom"]:
            g2d = np.full((n_rows, n_cols), np.nan, dtype=np.float64)
            g2d[rr_p, cc_p] = pixel_results[disp_name][metric_name]
            grids[f"{metric_name}_{skey}"] = g2d

    return {
        "lat": lat,
        "lon": lon,
        "landmask": landmask,
        "min_obs": min_obs,
        "grids": grids,
        "summary_df": pd.DataFrame(summary_rows),
        "n_land_total": n_land_total,
        "n_qc_valid_pixels": n_qc_valid_pixels,
        "n_pop3_any": n_p,
        "n_valid_pixels": int(np.sum(cnt_px >= min_obs)),
        "n_obs_pooled": int(mask_pop3.sum()),
    }


# =============================================================================
# Export Datasets (CSV + CF-1.8 NetCDF + Summary CSV)
# =============================================================================
def export_datasets(data):
    os.makedirs(os.path.dirname(OUT_CSV), exist_ok=True)
    lat = data["lat"]
    lon = data["lon"]
    landmask = data["landmask"]
    grids = data["grids"]
    n_rows, n_cols = landmask.shape

    # 1. Summary CSV
    data["summary_df"].to_csv(OUT_SUMMARY_CSV, index=False)
    print(f"[OK] Wrote {OUT_SUMMARY_CSV}")

    # 2. Pixel-wise CSV (all 16,030 LIS land pixels)
    rr_l, cc_l = np.where(landmask == 1)
    pixel_ids_l = rr_l * n_cols + cc_l
    df_px = pd.DataFrame({
        "pixel_id": pixel_ids_l.astype(np.int32),
        "row": rr_l.astype(np.int32),
        "col": cc_l.astype(np.int32),
        "lat": lat[rr_l],
        "lon": lon[cc_l],
        "n_obs_pop3": grids["n_obs_pop3"][rr_l, cc_l],
        "n_months_pop3": grids["n_months_pop3"][rr_l, cc_l],
        "dof_pop3": grids["dof_pop3"][rr_l, cc_l],
        "is_valid_min_obs": grids["valid_mask"][rr_l, cc_l].astype(bool),
        "rmse_nocdf": grids["rmse_nocdf"][rr_l, cc_l],
        "rmse_cdftrain": grids["rmse_cdftrain"][rr_l, cc_l],
        "rmse_sarv2": grids["rmse_sarv2"][rr_l, cc_l],
        "bias_nocdf": grids["bias_nocdf"][rr_l, cc_l],
        "bias_cdftrain": grids["bias_cdftrain"][rr_l, cc_l],
        "bias_sarv2": grids["bias_sarv2"][rr_l, cc_l],
        "ubrmse_nocdf": grids["ubrmse_nocdf"][rr_l, cc_l],
        "ubrmse_cdftrain": grids["ubrmse_cdftrain"][rr_l, cc_l],
        "ubrmse_sarv2": grids["ubrmse_sarv2"][rr_l, cc_l],
        "r_anom_nocdf": grids["r_anom_nocdf"][rr_l, cc_l],
        "r_anom_cdftrain": grids["r_anom_cdftrain"][rr_l, cc_l],
        "r_anom_sarv2": grids["r_anom_sarv2"][rr_l, cc_l],
    })
    df_px.to_csv(OUT_CSV, index=False)
    print(f"[OK] Wrote {OUT_CSV} ({len(df_px):,} land pixels; {int(df_px['is_valid_min_obs'].sum()):,} valid)")

    # 3. CF-compliant NetCDF4 (121 x 181 2D grids)
    with nc.Dataset(OUT_NC, "w", format="NETCDF4") as ds:
        ds.title = "P3 Discussion Note: 2020 Pixel-Wise Spatial Trade-Off Metrics (NoCDF, CDF-train, SAR-V2)"
        ds.Conventions = "CF-1.8"
        ds.evaluation_year = 2020
        ds.evaluation_population = "Pop3_Common7_Dec15 (Table 8 common 7-method assimilable intersection)"
        ds.n_obs_pooled = int(data["n_obs_pooled"])
        ds.min_obs_per_pixel = int(data["min_obs"])
        ds.n_land_pixels_domain = int(data["n_land_total"])
        ds.n_valid_pixels = int(data["n_valid_pixels"])
        ds.spatial_coverage_pct_land = float(data["n_valid_pixels"] / data["n_land_total"] * 100.0)
        ds.anomaly_definition = "Monthly pixel-mean removal within Pop3_Common7_Dec15 (2020)"
        ds.nocdf_r_anom_note = "r_anom_nocdf equals 1.0 by construction on all valid pixels."
        ds.cdf_fitting_period = "2016-01-01 to 2019-01-01 (B2-train LDT monthly 100-bin CDF)"
        ds.sar_v2_model = "Saved LightGBM model trained on 2016-2018 (exact TreeSHAP removable + context_representation)"
        ds.grid_projection = "Equidistant Cylindrical (0.05 deg)"

        ds.createDimension("lat", n_rows)
        ds.createDimension("lon", n_cols)

        v_lat = ds.createVariable("lat", "f8", ("lat",))
        v_lat.units = "degrees_north"
        v_lat.standard_name = "latitude"
        v_lat[:] = lat

        v_lon = ds.createVariable("lon", "f8", ("lon",))
        v_lon.units = "degrees_east"
        v_lon.standard_name = "longitude"
        v_lon[:] = lon

        v_lm = ds.createVariable("landmask", "i1", ("lat", "lon"), zlib=True)
        v_lm.long_name = "Noah-MP LIS land mask (1 = land, 0 = ocean)"
        v_lm[:] = landmask.astype(np.int8)

        v_n = ds.createVariable("n_obs_pop3", "i4", ("lat", "lon"), zlib=True)
        v_n.long_name = "Number of common-sample (Pop3_Common7_Dec15) observations in 2020"
        v_n.units = "1"
        v_n[:] = grids["n_obs_pop3"]

        v_m = ds.createVariable("n_months_pop3", "i4", ("lat", "lon"), zlib=True)
        v_m.long_name = "Number of distinct calendar months sampled in 2020 Pop3_Common7_Dec15"
        v_m.units = "1"
        v_m[:] = grids["n_months_pop3"]

        v_vm = ds.createVariable("valid_mask", "i1", ("lat", "lon"), zlib=True)
        v_vm.long_name = f"Pixel sampling mask (1 = land pixel with n_obs_pop3 >= {data['min_obs']}, 0 = masked)"
        v_vm[:] = grids["valid_mask"]

        var_specs = [
            ("rmse_nocdf", "Pixel-wise RMSE of NoCDF (raw SMAP) vs Noah-MP open-loop SSM", "m3 m-3"),
            ("rmse_cdftrain", "Pixel-wise RMSE of CDF-train (2016-2018 CDF) vs Noah-MP open-loop SSM", "m3 m-3"),
            ("rmse_sarv2", "Pixel-wise RMSE of SAR-V2 vs Noah-MP open-loop SSM", "m3 m-3"),
            ("bias_nocdf", "Pixel-wise mean bias of NoCDF minus Noah-MP open-loop SSM", "m3 m-3"),
            ("bias_cdftrain", "Pixel-wise mean bias of CDF-train minus Noah-MP open-loop SSM", "m3 m-3"),
            ("bias_sarv2", "Pixel-wise mean bias of SAR-V2 minus Noah-MP open-loop SSM", "m3 m-3"),
            ("ubrmse_nocdf", "Pixel-wise unbiased RMSE of NoCDF vs Noah-MP open-loop SSM", "m3 m-3"),
            ("ubrmse_cdftrain", "Pixel-wise unbiased RMSE of CDF-train vs Noah-MP open-loop SSM", "m3 m-3"),
            ("ubrmse_sarv2", "Pixel-wise unbiased RMSE of SAR-V2 vs Noah-MP open-loop SSM", "m3 m-3"),
            ("r_anom_nocdf", "Pixel-wise temporal anomaly correlation of NoCDF with raw SMAP (1.0 by construction)", "1"),
            ("r_anom_cdftrain", "Pixel-wise temporal anomaly correlation of CDF-train with raw SMAP", "1"),
            ("r_anom_sarv2", "Pixel-wise temporal anomaly correlation of SAR-V2 with raw SMAP", "1"),
        ]
        for vname, lname, units in var_specs:
            v = ds.createVariable(vname, "f4", ("lat", "lon"), zlib=True, fill_value=np.float32(np.nan))
            v.long_name = lname
            v.units = units
            v[:] = grids[vname].astype(np.float32)

    print(f"[OK] Wrote {OUT_NC}")


# =============================================================================
# Publication-Quality 2 x 3 Spatial Figure
# =============================================================================
def format_lon(x, _pos):
    if x < 0:
        return f"{abs(int(round(x)))}°W"
    if x > 0:
        return f"{int(round(x))}°E"
    return "0°"


def format_lat(y, _pos):
    if y > 0:
        return f"{int(round(y))}°N"
    if y < 0:
        return f"{abs(int(round(y)))}°S"
    return "0°"


def plot_spatial_tradeoff_figure(data):
    os.makedirs(OUT_FIG_DIR, exist_ok=True)

    lat = data["lat"]
    lon = data["lon"]
    landmask = data["landmask"]
    grids = data["grids"]

    # Cell edges for exact 0.05 deg pcolormesh alignment
    dlat = float(lat[1] - lat[0])
    dlon = float(lon[1] - lon[0])
    lat_edges = np.concatenate([lat - 0.5 * dlat, [lat[-1] + 0.5 * dlat]])
    lon_edges = np.concatenate([lon - 0.5 * dlon, [lon[-1] + 0.5 * dlon]])
    lon_min, lon_max = float(lon_edges[0]), float(lon_edges[-1])
    lat_min, lat_max = float(lat_edges[0]), float(lat_edges[-1])
    geo_aspect = 1.0 / np.cos(np.deg2rad(0.5 * (lat_min + lat_max)))

    # Masked land backdrop (landmask == 1 painted neutral gray; ocean = pale blue facecolor)
    land_backdrop = np.where(landmask == 1, 1.0, np.nan)
    cmap_land_bg = mcolors.ListedColormap(["#d9d9d9"])

    # Discrete perceptually ordered colormaps
    # Row 1: RMSE vs Noah-MP OL [0.00, 0.10] m^3/m^3 in 10 discrete steps of 0.01 (extend='max')
    rmse_bounds = np.linspace(0.00, 0.10, 11)
    base_rmse = plt.get_cmap("YlOrRd")
    rmse_colors = [base_rmse(x) for x in np.linspace(0.06, 0.90, len(rmse_bounds) - 1)]
    cmap_rmse = mcolors.ListedColormap(rmse_colors)
    cmap_rmse.set_over(base_rmse(0.99))
    cmap_rmse.set_bad((0, 0, 0, 0))  # transparent so masked land / ocean shows cleanly
    norm_rmse = mcolors.BoundaryNorm(rmse_bounds, ncolors=cmap_rmse.N, clip=False)

    # Row 2: Temporal anomaly correlation r_anom [0.50, 1.00] in 10 discrete steps of 0.05 (extend='min')
    ranom_bounds = np.linspace(0.50, 1.00, 11)
    base_ranom = plt.get_cmap("YlGnBu")
    ranom_colors = [base_ranom(x) for x in np.linspace(0.14, 0.96, len(ranom_bounds) - 1)]
    cmap_ranom = mcolors.ListedColormap(ranom_colors)
    cmap_ranom.set_under("#ffffe5")
    cmap_ranom.set_bad((0, 0, 0, 0))
    norm_ranom = mcolors.BoundaryNorm(ranom_bounds, ncolors=cmap_ranom.N, clip=False)

    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
        "font.size": 8.0,
        "axes.labelsize": 8.2,
        "axes.titlesize": 9.2,
        "xtick.labelsize": 7.5,
        "ytick.labelsize": 7.5,
        "axes.edgecolor": "#333333",
        "axes.linewidth": 0.65,
        "xtick.major.width": 0.6,
        "ytick.major.width": 0.6,
        "xtick.major.size": 2.6,
        "ytick.major.size": 2.6,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "savefig.facecolor": "white",
        "figure.facecolor": "white",
    })

    # Compact full-width figure suited for a 3-page scientific concept note
    fig, axes = plt.subplots(
        nrows=2,
        ncols=3,
        figsize=(7.4, 3.98),
        gridspec_kw={
            "wspace": 0.055,
            "hspace": 0.065,
            "left": 0.078,
            "right": 0.865,
            "top": 0.930,
            "bottom": 0.105,
        },
    )

    col_titles = ["NoCDF", "CDF-train", "SAR-V2"]
    col_keys = ["nocdf", "cdftrain", "sarv2"]
    panel_labels = [["(a)", "(b)", "(c)"], ["(d)", "(e)", "(f)"]]
    lon_ticks = [-8, -6, -4, -2]
    lat_ticks = [30, 32, 34, 36]

    im_row = [None, None]

    for r_i, (metric_prefix, cmap, norm) in enumerate([
        ("rmse", cmap_rmse, norm_rmse),
        ("r_anom", cmap_ranom, norm_ranom),
    ]):
        for c_i, skey in enumerate(col_keys):
            ax = axes[r_i, c_i]
            ax.set_facecolor("#e8f1f8")

            # Draw masked land cells in light neutral gray
            ax.pcolormesh(
                lon_edges, lat_edges, land_backdrop,
                cmap=cmap_land_bg, vmin=0.0, vmax=2.0,
                shading="flat", rasterized=False, zorder=1,
            )

            # Draw valid pixel-wise metric
            arr_2d = grids[f"{metric_prefix}_{skey}"]
            im = ax.pcolormesh(
                lon_edges, lat_edges, arr_2d,
                cmap=cmap, norm=norm,
                shading="flat", rasterized=False, zorder=2,
            )
            im_row[r_i] = im

            # Crisp land-sea boundary contour
            ax.contour(
                lon, lat, landmask, levels=[0.5],
                colors="#4d4d4d", linewidths=0.40, zorder=3,
            )

            ax.set_xlim(lon_min, lon_max)
            ax.set_ylim(lat_min, lat_max)
            ax.set_aspect(geo_aspect)

            ax.xaxis.set_major_locator(FixedLocator(lon_ticks))
            ax.yaxis.set_major_locator(FixedLocator(lat_ticks))
            ax.xaxis.set_major_formatter(FuncFormatter(format_lon))
            ax.yaxis.set_major_formatter(FuncFormatter(format_lat))
            ax.grid(True, linestyle=":", linewidth=0.4, color="#555555", alpha=0.30, zorder=4)

            if r_i == 0:
                ax.set_title(col_titles[c_i], fontsize=9.2, fontweight="bold", pad=5.0)
                ax.tick_params(axis="x", labelbottom=False)
            else:
                ax.set_xlabel("Longitude", fontsize=8.0, labelpad=3.0)

            if c_i == 0:
                ax.set_ylabel("Latitude", fontsize=8.0, labelpad=3.0)
            else:
                ax.tick_params(axis="y", labelleft=False)

            # Panel label in clean open-ocean NW corner
            ax.text(
                0.032, 0.948, panel_labels[r_i][c_i],
                transform=ax.transAxes, ha="left", va="top",
                fontsize=8.6, fontweight="bold", color="#111111", zorder=6,
            )

            # Explicitly identify NoCDF r_anom = 1 as obtained by construction
            # Placed cleanly inside the NW Atlantic Ocean sector (no overlap with land)
            if r_i == 1 and c_i == 0:
                ax.text(
                    0.032, 0.835,
                    r"$r_{\mathrm{anom}} = 1$" + "\n(by\nconstruction)",
                    transform=ax.transAxes, ha="left", va="top",
                    fontsize=6.4, fontstyle="italic", color="#1f1f1f",
                    linespacing=1.12, zorder=6,
                )

    # Render once so aspect-adjusted axes positions are finalized, then align
    # each row's shared colorbar to the exact height of its map panels
    fig.canvas.draw()
    cb_specs = [
        (0, im_row[0], "max", rmse_bounds[::2], r"RMSE vs. OL (m$^3$ m$^{-3}$)"),
        (1, im_row[1], "min", ranom_bounds[::2], r"Anomaly correlation $r_{\mathrm{anom}}$ (–)"),
    ]
    for r_i, im_obj, ext, ticks, label in cb_specs:
        pos = axes[r_i, 2].get_position()
        cax = fig.add_axes([pos.x1 + 0.015, pos.y0, 0.016, pos.height])
        cb = fig.colorbar(
            im_obj, cax=cax, orientation="vertical",
            extend=ext, ticks=ticks, spacing="uniform", drawedges=True,
        )
        cb.ax.set_yticklabels([f"{v:.2f}" for v in ticks])
        cb.ax.tick_params(labelsize=7.4, length=2.4, width=0.6)
        cb.outline.set_linewidth(0.6)
        cb.dividers.set_linewidth(0.35)
        cb.dividers.set_color("#444444")
        cb.set_label(label, fontsize=8.0, labelpad=5.0)

    fig.savefig(OUT_PNG, dpi=600)
    fig.savefig(OUT_PDF)
    plt.close(fig)
    print(f"[OK] Saved 600-dpi PNG : {OUT_PNG}")
    print(f"[OK] Saved vector PDF  : {OUT_PDF}")


def main():
    data = compute_all_2020_metrics()
    export_datasets(data)
    plot_spatial_tradeoff_figure(data)

    print("\n=== Summary Table (2020 Pop3_Common7_Dec15) ===")
    cols_show = [
        "method", "n_obs_pooled", "n_pixels_valid_ge_min_obs",
        "coverage_pct_of_land_domain", "pooled_rmse_m3m3",
        "pixel_rmse_mean_m3m3", "pixel_rmse_median_m3m3",
        "pooled_r_anom", "pixel_r_anom_mean", "pixel_r_anom_median",
    ]
    print(data["summary_df"][cols_show].to_string(index=False))


if __name__ == "__main__":
    main()
