#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/generate_p3_discussion_note_spatial_tradeoff_2020.py

Generates publication-quality 2x3 spatial figures (three CVD-friendly discrete
colormap variants) for the P3 scientific discussion note, comparing NoCDF
(raw SMAP), CDF-train (2016-2018 LDT CDF), and SAR-V2 (saved LightGBM TreeSHAP
V2 = removable + context_representation) over northern Morocco during the
independent test year 2020.

Evaluation protocol (strictly read-only on saved outputs; no retraining):
  - Evaluation year: 2020 (independent test year).
  - Common evaluation sample: Pop3_Common7_Dec15 (Table 8 of the manuscript;
    exact intersection of the seven Decision 15 methods passing base LIS QC
    and post-rescaling wilting-point/validity thresholds; N = 1,555,724
    pixel-day-overpass records), guaranteeing identical temporal support
    across methods at every pixel.
  - Anomaly definition: monthly pixel-mean removal within the common sample,
    i.e., a(p, t) = x(p, t) - mean_{t' in month(t)} x(p, t'), following
    scripts/11_test_2020_sealed.py, scripts/23_phase5_offline_benchmark.py,
    and scripts/37_phase6_blocA_summer_weakness.py.
  - Minimum sampling criterion: N_min = 10 valid common-sample observations
    per pixel (matching configs/phase6_closure.yaml:blocA.min_obs_pixel_corr).
    Pixels with N < 10 or zero anomaly variance (undefined correlation) are
    explicitly masked.

Deliverables (figures/discussion_note/ and reports/discussion_note/):
  - Three alternative colormap versions (600 dpi PNG + vector-text PDF):
      1. F_note_spatial_tradeoff_2020_v1_rocket_mako.{png,pdf}
      2. F_note_spatial_tradeoff_2020_v2_inferno_viridis.{png,pdf}
      3. F_note_spatial_tradeoff_2020_v3_ylorbr_ylgnbu.{png,pdf}
  - Canonical recommended copy:
      F_note_spatial_tradeoff_2020.{png,pdf}
  - Underlying pixel-wise metrics:
      p3_note_spatial_tradeoff_2020_pixel_metrics.{csv,nc}
      p3_note_spatial_tradeoff_2020_summary.csv
"""

import argparse
import importlib.util
import json
import os
import shutil
import time

import netCDF4 as nc
import numpy as np
import pandas as pd
from scipy.ndimage import label as cc_label

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns  # registers CIELAB-uniform 'rocket' and 'mako' colormaps


# =============================================================================
# Paths & Constants
# =============================================================================
WORKSPACE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
P1_DIR = "/home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/NoahMP_Morocco"

TABLE_2020_PQ = os.path.join(
    WORKSPACE, "data", "processed", "modeling_table", "sar_modeling_table_2020.parquet"
)
CONTRIB_2020_NPY = os.path.join(WORKSPACE, "data", "interim", "lgb_contrib_2020.npy")
STATIC_NC = os.path.join(WORKSPACE, "data", "interim", "static", "static_predictors.nc")
MOROCCO_BORDER_GEOJSON = os.path.join(P1_DIR, "domain", "sebou", "morocco_map.geojson")

REF_PHASE3_CSV = os.path.join(WORKSPACE, "reports", "phase3_test2020_metrics.csv")
REF_PHASE5_CSV = os.path.join(WORKSPACE, "reports", "phase5_offline_populations.csv")
REF_PHASE6_PX_CSV = os.path.join(
    WORKSPACE, "reports", "phase6", "blocA_pixel_temporal_distribution.csv"
)

OUT_FIG_DIR = os.path.join(WORKSPACE, "figures", "discussion_note")
OUT_REP_DIR = os.path.join(WORKSPACE, "reports", "discussion_note")

OUT_CSV = os.path.join(OUT_REP_DIR, "p3_note_spatial_tradeoff_2020_pixel_metrics.csv")
OUT_NC = os.path.join(OUT_REP_DIR, "p3_note_spatial_tradeoff_2020_pixel_metrics.nc")
OUT_SUMMARY_CSV = os.path.join(OUT_REP_DIR, "p3_note_spatial_tradeoff_2020_summary.csv")

N_ROWS = 121
N_COLS = 181
MIN_OBS_PER_PIXEL = 10  # matches configs/phase6_closure.yaml:blocA.min_obs_pixel_corr
VAR_EPS = 1e-12
ASSERT_ATOL = 1e-6

WILT_OFFSET = 0.02
SMAP_VALID_MIN = 0.01
SMAP_VALID_MAX = 1.0

COMMON7_KEYS = [
    "B0_Raw",
    "B1_Climatology",
    "B2_CDF_Legacy",
    "B2_train_CDF",
    "LGB_V1_Removable",
    "LGB_V2_Rem_ContextRep",
    "LGB_V3_Rem_AllContext",
]

PLOT_METHODS = [
    ("nocdf", "B0_Raw", "NoCDF"),
    ("cdftrain", "B2_train_CDF", "CDF-train"),
    ("sar_v2", "LGB_V2_Rem_ContextRep", "SAR-V2"),
]

# Three scientifically appropriate, perceptually uniform / CVD-friendly variants
PALETTE_VARIANTS = {
    "v1_rocket_mako": {
        "rmse_cmap": "rocket_r",
        "rmse_range": (0.06, 0.88),
        "rmse_over": "#180b20",
        "ranom_cmap": "mako_r",
        "ranom_range": (0.08, 0.85),
        "ranom_under": "#f2eed6",
    },
    "v2_inferno_viridis": {
        "rmse_cmap": "inferno_r",
        "rmse_range": (0.06, 0.89),
        "rmse_over": "#110820",
        "ranom_cmap": "viridis_r",
        "ranom_range": (0.05, 0.92),
        "ranom_under": "#f6f0c6",
    },
    "v3_ylorbr_ylgnbu": {
        "rmse_cmap": "YlOrBr",
        "rmse_range": (0.08, 0.94),
        "rmse_over": "#3b1704",
        "ranom_cmap": "YlGnBu",
        "ranom_range": (0.14, 0.95),
        "ranom_under": "#f5e7c4",
    },
}

RECOMMENDED_VARIANT = "v2_inferno_viridis"


# =============================================================================
# Helpers
# =============================================================================
def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def fast_group_anomalies(keys_int, raw_vals, star_vals):
    """Exact (pixel_id, month) anomaly centering within the evaluation subset."""
    n_keys = int(keys_int.max()) + 1
    cnt = np.bincount(keys_int, minlength=n_keys)
    denom = np.maximum(cnt, 1)
    mean_raw = np.bincount(keys_int, weights=raw_vals, minlength=n_keys) / denom
    mean_star = np.bincount(keys_int, weights=star_vals, minlength=n_keys) / denom
    return raw_vals - mean_raw[keys_int], star_vals - mean_star[keys_int]


def compute_pooled_metrics(px_ids, months, raw_v, ol_v, star_v):
    """Compute pooled metrics identically to scripts/11, 23, and 37."""
    d = star_v - ol_v
    bias = float(np.mean(d))
    rmse = float(np.sqrt(np.mean(d * d)))
    ubrmse = float(np.sqrt(np.var(d)))
    r_ol = float(np.corrcoef(star_v, ol_v)[0, 1])

    _, pm_inv = np.unique(
        px_ids.astype(np.int64) * 16 + months.astype(np.int64), return_inverse=True
    )
    ar, a_s = fast_group_anomalies(pm_inv, raw_v, star_v)
    r_anom = float(np.corrcoef(ar, a_s)[0, 1])
    return dict(
        n_obs=int(len(d)),
        bias=bias,
        rmse=rmse,
        ubrmse=ubrmse,
        r_smapstar_vs_ol=r_ol,
        r_anom_with_smap_raw=r_anom,
    )


def compute_pixelwise_metrics(px_ids, months, raw_v, ol_v, star_v, min_obs):
    """
    Compute per-pixel RMSE, bias, ubRMSE, and temporal anomaly correlation
    with raw SMAP on identical temporal support.
    """
    uniq_px, p_inv = np.unique(px_ids, return_inverse=True)
    n_p = len(uniq_px)
    cnt = np.bincount(p_inv, minlength=n_p).astype(np.int64)
    cnt_f = cnt.astype(np.float64)

    pm_pairs = np.unique(px_ids.astype(np.int64) * 16 + months.astype(np.int64))
    pm_px = pm_pairs // 16
    n_months = np.bincount(
        np.searchsorted(uniq_px, pm_px), minlength=n_p
    ).astype(np.int32)

    d = star_v - ol_v
    sd = np.bincount(p_inv, weights=d, minlength=n_p)
    sd2 = np.bincount(p_inv, weights=d * d, minlength=n_p)
    bias_all = sd / cnt_f
    rmse_all = np.sqrt(np.maximum(sd2 / cnt_f, 0.0))
    ubrmse_all = np.sqrt(np.maximum(sd2 / cnt_f - bias_all * bias_all, 0.0))

    _, pm_inv = np.unique(
        px_ids.astype(np.int64) * 16 + months.astype(np.int64), return_inverse=True
    )
    ar, a_s = fast_group_anomalies(pm_inv, raw_v, star_v)

    sar = np.bincount(p_inv, weights=ar, minlength=n_p)
    sas = np.bincount(p_inv, weights=a_s, minlength=n_p)
    sar2 = np.bincount(p_inv, weights=ar * ar, minlength=n_p)
    sas2 = np.bincount(p_inv, weights=a_s * a_s, minlength=n_p)
    saras = np.bincount(p_inv, weights=ar * a_s, minlength=n_p)

    var_ar = np.maximum(sar2 - sar * sar / cnt_f, 0.0)
    var_as = np.maximum(sas2 - sas * sas / cnt_f, 0.0)
    denom = np.sqrt(var_ar * var_as)

    corr_defined = (var_ar > VAR_EPS) & (var_as > VAR_EPS) & (denom > VAR_EPS)
    r_raw = np.full(n_p, np.nan, dtype=np.float64)
    r_raw[corr_defined] = (
        saras[corr_defined] - sar[corr_defined] * sas[corr_defined] / cnt_f[corr_defined]
    ) / denom[corr_defined]
    r_raw[corr_defined] = np.clip(r_raw[corr_defined], -1.0, 1.0)

    enough_obs = cnt >= min_obs
    rmse_masked = np.where(enough_obs, rmse_all, np.nan)
    bias_masked = np.where(enough_obs, bias_all, np.nan)
    ubrmse_masked = np.where(enough_obs, ubrmse_all, np.nan)
    r_masked = np.where(enough_obs & corr_defined, r_raw, np.nan)

    n_undef_above_min = int(np.sum(enough_obs & (~corr_defined)))
    return dict(
        uniq_px=uniq_px,
        cnt=cnt,
        n_months=n_months,
        enough_obs=enough_obs,
        corr_defined=corr_defined,
        n_undef_above_min=n_undef_above_min,
        rmse=rmse_masked,
        bias=bias_masked,
        ubrmse=ubrmse_masked,
        r_anom=r_masked,
    )


def extract_ocean_mask(landmask_bool):
    """
    Separate exterior ocean (connected water cells touching the domain boundary)
    from isolated inland water/reservoir cells (landmask == 0 surrounded by land).
    """
    water = ~landmask_bool
    labeled, _ = cc_label(water)
    border_labels = set(np.unique(labeled[0, :])) | set(np.unique(labeled[-1, :]))
    border_labels |= set(np.unique(labeled[:, 0])) | set(np.unique(labeled[:, -1]))
    border_labels.discard(0)
    ocean_mask = np.isin(labeled, list(border_labels))
    inland_water_mask = water & (~ocean_mask)
    return ocean_mask, inland_water_mask


def load_inland_border_segments(lat_1d, lon_1d, ocean_mask):
    """
    Extract inland national boundary polyline segments (Morocco-Algeria border)
    within the NorthMor map extent from morocco_map.geojson, excluding coastal
    segments already represented by the LIS ocean coastline.
    """
    if not os.path.exists(MOROCCO_BORDER_GEOJSON):
        return []

    with open(MOROCCO_BORDER_GEOJSON, "r", encoding="utf-8") as f:
        gj = json.load(f)

    ring = np.asarray(gj["geometries"][0]["coordinates"][0], dtype=np.float64)
    lon_min, lon_max = float(lon_1d[0]), float(lon_1d[-1])
    lat_min, lat_max = float(lat_1d[0]), float(lat_1d[-1])

    keep = np.zeros(len(ring), dtype=bool)
    for i, (x, y) in enumerate(ring):
        if not (lon_min <= x <= lon_max and lat_min <= y <= lat_max):
            continue
        ri = int(np.argmin(np.abs(lat_1d - y)))
        ci = int(np.argmin(np.abs(lon_1d - x)))
        r0, r1 = max(0, ri - 2), min(N_ROWS, ri + 3)
        c0, c1 = max(0, ci - 2), min(N_COLS, ci + 3)
        # Keep inland border vertices (not adjacent to ocean)
        if not np.any(ocean_mask[r0:r1, c0:c1]):
            keep[i] = True

    segments = []
    cur = []
    for i, flag in enumerate(keep):
        if flag:
            if cur and np.hypot(ring[i, 0] - cur[-1][0], ring[i, 1] - cur[-1][1]) > 0.35:
                if len(cur) >= 2:
                    segments.append(np.asarray(cur))
                cur = [ring[i]]
            else:
                cur.append(ring[i])
        else:
            if len(cur) >= 2:
                segments.append(np.asarray(cur))
            cur = []
    if len(cur) >= 2:
        segments.append(np.asarray(cur))
    return segments


# =============================================================================
# Data Loading, Computation, Verification, and Export
# =============================================================================
def compute_and_export():
    t0 = time.time()
    os.makedirs(OUT_FIG_DIR, exist_ok=True)
    os.makedirs(OUT_REP_DIR, exist_ok=True)

    bm23 = load_module(
        "offline_benchmark",
        os.path.join(WORKSPACE, "scripts", "23_phase5_offline_benchmark.py"),
    )

    with nc.Dataset(STATIC_NC, "r") as ds_s:
        lat_1d = np.asarray(ds_s.variables["lat"][:], dtype=np.float64)
        lon_1d = np.asarray(ds_s.variables["lon"][:], dtype=np.float64)

    (
        landmask,
        soil_wlt,
        tile_map,
        lut_b2,
        obs_x_b2,
        lut_b2_train,
        obs_x_tr,
        b1_clim,
        b1_pix,
        global_fb,
    ) = bm23.load_static_and_luts()
    landmask_bool = np.asarray(landmask, dtype=np.int32) == 1
    n_land_total = int(np.sum(landmask_bool))

    idx_rem = [bm23.FEATURE_COLS.index(c) for c in bm23.COLS_REMOVABLE]
    idx_crep = [bm23.FEATURE_COLS.index(c) for c in bm23.COLS_CONTEXT_REP]
    idx_cproc = [bm23.FEATURE_COLS.index(c) for c in bm23.COLS_CONTEXT_PROC]

    cols_load = [
        "pixel_id",
        "month",
        "smap_sm",
        "ssm_ol_daily",
        "target_d",
        "qc_lis_rain",
        "qc_lis_frozen",
        "qc_lis_forest",
        "qc_lis_snow",
        "qc_lis_high_veg",
        "qc_lis_sat_limit",
        "qc_lis_vwc_gt_5",
    ]
    df_raw = pd.read_parquet(TABLE_2020_PQ, columns=cols_load)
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
    n_px_base_qc = int(df["pixel_id"].nunique())
    del df_raw

    df = df.merge(b1_clim, on=["pixel_id", "month"], how="left")
    df = df.merge(b1_pix, on="pixel_id", how="left")
    b1_bias = (
        df["b1_bias"]
        .fillna(df["b1_pixel_fallback"])
        .fillna(global_fb)
        .values.astype(np.float64)
    )

    px_ids = df["pixel_id"].values.astype(np.int32)
    months = df["month"].values.astype(np.int16)
    raw_v = df["smap_sm"].values.astype(np.float64)
    ol_v = df["ssm_ol_daily"].values.astype(np.float64)

    r_idx = px_ids // N_COLS
    c_idx = px_ids % N_COLS
    tiles = tile_map[r_idx, c_idx]
    wlt_thr = soil_wlt[r_idx, c_idx].astype(np.float64) + WILT_OFFSET

    contrib = np.load(CONTRIB_2020_NPY)
    assert contrib.shape == (n_base_qc, len(bm23.FEATURE_COLS) + 1)
    phi0 = contrib[:, -1].astype(np.float64)
    phi_rem = contrib[:, idx_rem].sum(axis=1, dtype=np.float64)
    phi_crep = contrib[:, idx_crep].sum(axis=1, dtype=np.float64)
    phi_cproc = contrib[:, idx_cproc].sum(axis=1, dtype=np.float64)
    del contrib

    stars = {
        "B0_Raw": raw_v,
        "B1_Climatology": raw_v - b1_bias,
        "B2_CDF_Legacy": bm23.apply_lut(
            lut_b2, obs_x_b2, months, tiles, raw_v
        ).astype(np.float64),
        "B2_train_CDF": bm23.apply_lut(
            lut_b2_train, obs_x_tr, months, tiles, raw_v
        ).astype(np.float64),
        "LGB_V1_Removable": raw_v - (phi0 + phi_rem),
        "LGB_V2_Rem_ContextRep": raw_v - (phi0 + phi_rem + phi_crep),
        "LGB_V3_Rem_AllContext": raw_v - (phi0 + phi_rem + phi_crep + phi_cproc),
    }

    mask_pop3 = np.ones(n_base_qc, dtype=bool)
    for m_key in COMMON7_KEYS:
        arr = stars[m_key]
        mask_pop3 &= (
            np.isfinite(arr)
            & (arr >= wlt_thr)
            & (arr >= SMAP_VALID_MIN)
            & (arr <= SMAP_VALID_MAX)
        )

    n_pop3 = int(np.sum(mask_pop3))
    print(f"[INFO] 2020 base QC: {n_base_qc:,} rows ({n_px_base_qc:,} pixels)")
    print(f"[INFO] 2020 Pop3_Common7_Dec15 (Table 8): {n_pop3:,} rows")

    px3 = px_ids[mask_pop3]
    mo3 = months[mask_pop3]
    raw3 = raw_v[mask_pop3]
    ol3 = ol_v[mask_pop3]

    df_ref3 = pd.read_csv(REF_PHASE3_CSV)
    df_ref5 = pd.read_csv(REF_PHASE5_CSV)
    df_ref6 = pd.read_csv(REF_PHASE6_PX_CSV)

    pooled_results = {}
    px_results = {}

    for short_key, model_key, _ in PLOT_METHODS:
        st3 = stars[model_key][mask_pop3]

        p_met = compute_pooled_metrics(px3, mo3, raw3, ol3, st3)
        pooled_results[short_key] = p_met

        r3 = df_ref3[
            (df_ref3["evaluation_population"] == "Common_Assimilable")
            & (df_ref3["model"] == model_key)
        ].iloc[0]
        r5 = df_ref5[
            (df_ref5["year"] == 2020)
            & (df_ref5["population"] == "Pop3_Common7_Dec15")
            & (df_ref5["model"] == model_key)
        ].iloc[0]

        assert p_met["n_obs"] == int(r3["n_assimilable"]) == int(r5["n_obs"])
        for col in ["bias", "rmse", "ubrmse", "r_smapstar_vs_ol", "r_anom_with_smap_raw"]:
            err3 = abs(p_met[col] - float(r3[col]))
            err5 = abs(p_met[col] - float(r5[col]))
            assert err3 < ASSERT_ATOL, f"Phase 3 mismatch {model_key}.{col}: {err3}"
            assert err5 < ASSERT_ATOL, f"Phase 5 mismatch {model_key}.{col}: {err5}"

        px_met = compute_pixelwise_metrics(px3, mo3, raw3, ol3, st3, MIN_OBS_PER_PIXEL)
        if short_key == "nocdf":
            fin_r = px_met["r_anom"][np.isfinite(px_met["r_anom"])]
            assert np.max(np.abs(fin_r - 1.0)) < 1e-12
            px_met["r_anom"] = np.where(np.isfinite(px_met["r_anom"]), 1.0, np.nan)
        px_results[short_key] = px_met

        r6 = df_ref6[
            (df_ref6["year"] == 2020)
            & (df_ref6["season"] == "Annual")
            & (df_ref6["population"] == "Pop3_Common7_Dec15")
            & (df_ref6["model"] == model_key)
        ].iloc[0]

        valid_rmse = px_met["rmse"][np.isfinite(px_met["rmse"])]
        valid_ranom = px_met["r_anom"][np.isfinite(px_met["r_anom"])]
        assert int(np.sum(px_met["enough_obs"])) == int(r6["n_pixels_eval"])
        assert abs(float(np.median(valid_rmse)) - float(r6["rmse_med"])) < ASSERT_ATOL
        assert abs(float(np.percentile(valid_rmse, 25)) - float(r6["rmse_q25"])) < ASSERT_ATOL
        assert abs(float(np.percentile(valid_rmse, 75)) - float(r6["rmse_q75"])) < ASSERT_ATOL
        assert abs(float(np.median(valid_ranom)) - float(r6["r_anom_med"])) < ASSERT_ATOL
        assert abs(float(np.percentile(valid_ranom, 25)) - float(r6["r_anom_q25"])) < ASSERT_ATOL
        assert abs(float(np.percentile(valid_ranom, 75)) - float(r6["r_anom_q75"])) < ASSERT_ATOL

    print(
        "[ASSERT OK] All pooled metrics match Phase 3/5 (Table 8) and all pixel-wise "
        f"distributions match Phase 6 Bloc A (< {ASSERT_ATOL:.0e})."
    )

    uniq_px = px_results["nocdf"]["uniq_px"]
    cnt_px = px_results["nocdf"]["cnt"]
    n_months_px = px_results["nocdf"]["n_months"]

    valid_all_methods = px_results["nocdf"]["enough_obs"].copy()
    for short_key, _, _ in PLOT_METHODS:
        valid_all_methods &= px_results[short_key]["corr_defined"]

    n_px_pop3_any = int(len(uniq_px))
    n_px_lt_min = int(np.sum(cnt_px < MIN_OBS_PER_PIXEL))
    n_px_undef_corr = int(np.sum((cnt_px >= MIN_OBS_PER_PIXEL) & (~valid_all_methods)))
    n_px_valid = int(np.sum(valid_all_methods))

    print(
        f"[COVERAGE] Land domain: {n_land_total:,} px | Base QC: {n_px_base_qc:,} px | "
        f"Pop3 (>=1 obs): {n_px_pop3_any:,} px | Insufficient (1..{MIN_OBS_PER_PIXEL-1} obs): {n_px_lt_min:,} px | "
        f"Undefined r_anom (N>={MIN_OBS_PER_PIXEL}): {n_px_undef_corr:,} px | "
        f"Valid mapped: {n_px_valid:,} px ({100.0 * n_px_valid / n_land_total:.2f}% of land, "
        f"{100.0 * n_px_valid / n_px_base_qc:.2f}% of base-QC SMAP pixels)"
    )

    grid_n_obs = np.zeros((N_ROWS, N_COLS), dtype=np.int32)
    grid_n_months = np.zeros((N_ROWS, N_COLS), dtype=np.int32)
    grid_valid = np.zeros((N_ROWS, N_COLS), dtype=bool)
    grids = {}
    for short_key, _, _ in PLOT_METHODS:
        for var in ("rmse", "bias", "ubrmse", "r_anom"):
            grids[f"{var}_{short_key}"] = np.full((N_ROWS, N_COLS), np.nan, dtype=np.float64)

    rr_u = uniq_px // N_COLS
    cc_u = uniq_px % N_COLS
    grid_n_obs[rr_u, cc_u] = cnt_px
    grid_n_months[rr_u, cc_u] = n_months_px
    grid_valid[rr_u, cc_u] = valid_all_methods

    for short_key, _, _ in PLOT_METHODS:
        mres = px_results[short_key]
        for var in ("rmse", "bias", "ubrmse", "r_anom"):
            arr_v = np.where(valid_all_methods, mres[var], np.nan)
            grids[f"{var}_{short_key}"][rr_u, cc_u] = arr_v

    land_rr, land_cc = np.where(landmask_bool)
    land_px_ids = land_rr * N_COLS + land_cc
    n_obs_land = grid_n_obs[land_rr, land_cc]
    n_mo_land = grid_n_months[land_rr, land_cc]
    valid_land = grid_valid[land_rr, land_cc]

    mask_reason = np.full(len(land_px_ids), "valid", dtype=object)
    mask_reason[n_obs_land == 0] = "no_common7_obs"
    mask_reason[(n_obs_land > 0) & (n_obs_land < MIN_OBS_PER_PIXEL)] = (
        f"insufficient_obs_lt_{MIN_OBS_PER_PIXEL}"
    )
    mask_reason[(n_obs_land >= MIN_OBS_PER_PIXEL) & (~valid_land)] = (
        "undefined_anomaly_correlation"
    )

    csv_dict = {
        "pixel_id": land_px_ids.astype(np.int32),
        "row": land_rr.astype(np.int32),
        "col": land_cc.astype(np.int32),
        "lat": lat_1d[land_rr],
        "lon": lon_1d[land_cc],
        "n_obs_common7": n_obs_land,
        "n_months_common7": n_mo_land,
        "is_valid_pixel": valid_land,
        "mask_reason": mask_reason,
    }
    for short_key, _, _ in PLOT_METHODS:
        for var in ("rmse", "bias", "ubrmse", "r_anom"):
            csv_dict[f"{var}_{short_key}"] = grids[f"{var}_{short_key}"][land_rr, land_cc]

    df_px_out = pd.DataFrame(csv_dict)
    df_px_out.to_csv(OUT_CSV, index=False, float_format="%.6f")
    print(f"[OK] Saved pixel CSV: {OUT_CSV} ({len(df_px_out):,} land pixels)")

    with nc.Dataset(OUT_NC, "w", format="NETCDF4") as ds:
        ds.title = "P3 Discussion Note (2020) — Pixel-wise RMSE and Temporal Anomaly Correlation (Pop3_Common7_Dec15)"
        ds.year = 2020
        ds.evaluation_population = "Pop3_Common7_Dec15 (Table 8 common 7-method assimilable intersection)"
        ds.n_obs_pooled_common7 = n_pop3
        ds.n_land_pixels = n_land_total
        ds.n_base_qc_pixels = n_px_base_qc
        ds.n_pop3_any_pixels = n_px_pop3_any
        ds.min_obs_per_pixel = MIN_OBS_PER_PIXEL
        ds.n_valid_pixels = n_px_valid
        ds.spatial_coverage_pct_of_land = round(100.0 * n_px_valid / n_land_total, 4)
        ds.spatial_coverage_pct_of_base_qc = round(100.0 * n_px_valid / n_px_base_qc, 4)
        ds.anomaly_definition = "Monthly pixel-mean removal within Pop3_Common7_Dec15"
        ds.nocdf_r_anom_note = "Identically 1.0 by construction (raw SMAP anomalies correlated with themselves)"
        ds.map_projection = "Equidistant Cylindrical (WGS84 lat/lon, 0.05 deg LIS NorthMor grid)"

        ds.createDimension("lat", N_ROWS)
        ds.createDimension("lon", N_COLS)

        v_lat = ds.createVariable("lat", "f8", ("lat",))
        v_lat.units = "degrees_north"
        v_lat.long_name = "latitude"
        v_lat[:] = lat_1d

        v_lon = ds.createVariable("lon", "f8", ("lon",))
        v_lon.units = "degrees_east"
        v_lon.long_name = "longitude"
        v_lon[:] = lon_1d

        v_lm = ds.createVariable("landmask", "i1", ("lat", "lon"), zlib=True)
        v_lm.long_name = "Noah-MP LIS land mask (1 = land, 0 = ocean/inland water)"
        v_lm[:] = landmask_bool.astype(np.int8)

        v_nobs = ds.createVariable("n_obs_common7", "i4", ("lat", "lon"), zlib=True)
        v_nobs.long_name = "Number of valid 2020 Pop3_Common7_Dec15 observations per pixel"
        v_nobs[:] = grid_n_obs

        v_nmo = ds.createVariable("n_months_common7", "i4", ("lat", "lon"), zlib=True)
        v_nmo.long_name = "Number of distinct calendar months sampled per pixel in 2020 Pop3_Common7_Dec15"
        v_nmo[:] = grid_n_months

        v_val = ds.createVariable("valid_pixel_mask", "i1", ("lat", "lon"), zlib=True)
        v_val.long_name = f"1 = valid pixel (N >= {MIN_OBS_PER_PIXEL} and defined correlation across all 3 methods)"
        v_val[:] = grid_valid.astype(np.int8)

        var_meta = {
            "rmse": ("m3 m-3", "Pixel-wise RMSE against Noah-MP open-loop surface soil moisture"),
            "bias": ("m3 m-3", "Pixel-wise mean bias (SMAP* - Noah-MP OL)"),
            "ubrmse": ("m3 m-3", "Pixel-wise unbiased RMSE against Noah-MP open-loop"),
            "r_anom": ("1", "Pixel-wise temporal anomaly correlation with raw SMAP"),
        }
        for short_key, _, display_name in PLOT_METHODS:
            for var, (units, desc) in var_meta.items():
                vname = f"{var}_{short_key}"
                v = ds.createVariable(
                    vname, "f4", ("lat", "lon"), zlib=True, fill_value=np.float32(np.nan)
                )
                v.units = units
                v.long_name = f"{display_name}: {desc}"
                if var == "r_anom" and short_key == "nocdf":
                    v.note = "Equals 1.0 by construction"
                v[:] = grids[vname].astype(np.float32)

    print(f"[OK] Saved pixel NetCDF: {OUT_NC}")

    summary_rows = []
    for short_key, model_key, display_name in PLOT_METHODS:
        pm = pooled_results[short_key]
        rm_v = grids[f"rmse_{short_key}"][grid_valid]
        ra_v = grids[f"r_anom_{short_key}"][grid_valid]
        bi_v = grids[f"bias_{short_key}"][grid_valid]
        summary_rows.append(
            {
                "method_short": short_key,
                "model_key": model_key,
                "display_label": display_name,
                "year": 2020,
                "population": "Pop3_Common7_Dec15",
                "n_obs_pooled": pm["n_obs"],
                "min_obs_per_pixel": MIN_OBS_PER_PIXEL,
                "n_land_pixels": n_land_total,
                "n_base_qc_pixels": n_px_base_qc,
                "n_pop3_any_pixels": n_px_pop3_any,
                "n_valid_pixels": n_px_valid,
                "coverage_pct_land": 100.0 * n_px_valid / n_land_total,
                "coverage_pct_base_qc": 100.0 * n_px_valid / n_px_base_qc,
                "n_undef_corr_ge_min_obs": px_results[short_key]["n_undef_above_min"],
                "pooled_bias_m3m3": pm["bias"],
                "pooled_rmse_m3m3": pm["rmse"],
                "pooled_ubrmse_m3m3": pm["ubrmse"],
                "pooled_r_anom": pm["r_anom_with_smap_raw"],
                "pixel_rmse_mean_m3m3": float(np.mean(rm_v)),
                "pixel_rmse_median_m3m3": float(np.median(rm_v)),
                "pixel_rmse_q25_m3m3": float(np.percentile(rm_v, 25)),
                "pixel_rmse_q75_m3m3": float(np.percentile(rm_v, 75)),
                "pixel_bias_median_m3m3": float(np.median(bi_v)),
                "pixel_r_anom_mean": float(np.mean(ra_v)),
                "pixel_r_anom_median": float(np.median(ra_v)),
                "pixel_r_anom_q25": float(np.percentile(ra_v, 25)),
                "pixel_r_anom_q75": float(np.percentile(ra_v, 75)),
            }
        )

    df_sum = pd.DataFrame(summary_rows)
    df_sum.to_csv(OUT_SUMMARY_CSV, index=False, float_format="%.6f")
    print(f"[OK] Saved summary CSV: {OUT_SUMMARY_CSV} (elapsed {time.time() - t0:.1f}s)")

    return lat_1d, lon_1d, landmask_bool, grid_valid, grids, df_sum


def load_from_netcdf():
    with nc.Dataset(OUT_NC, "r") as ds:
        lat_1d = np.asarray(ds.variables["lat"][:], dtype=np.float64)
        lon_1d = np.asarray(ds.variables["lon"][:], dtype=np.float64)
        landmask_bool = np.asarray(ds.variables["landmask"][:], dtype=np.int8) == 1
        grid_valid = np.asarray(ds.variables["valid_pixel_mask"][:], dtype=np.int8) == 1
        grids = {}
        for short_key, _, _ in PLOT_METHODS:
            for var in ("rmse", "r_anom"):
                vname = f"{var}_{short_key}"
                arr = np.ma.filled(ds.variables[vname][:], np.nan).astype(np.float64)
                grids[vname] = arr
    df_sum = pd.read_csv(OUT_SUMMARY_CSV)
    return lat_1d, lon_1d, landmask_bool, grid_valid, grids, df_sum


# =============================================================================
# Publication-Quality Q1 Journal Plotting
# =============================================================================
def format_lon(x, _pos):
    if abs(x) < 1e-6:
        return "0°"
    return f"{abs(x):.0f}°W" if x < 0 else f"{x:.0f}°E"


def format_lat(y, _pos):
    return f"{y:.0f}°N" if y >= 0 else f"{abs(y):.0f}°S"


def build_discrete_cmap(name, lo, hi, n_bins, over=None, under=None):
    base = plt.get_cmap(name)
    colors = [base(x) for x in np.linspace(lo, hi, n_bins)]
    cmap = mcolors.ListedColormap(colors)
    if over is not None:
        cmap.set_over(over)
    if under is not None:
        cmap.set_under(under)
    cmap.set_bad(alpha=0.0)
    return cmap


def render_variant(
    variant_name,
    palette_cfg,
    lat_1d,
    lon_1d,
    landmask_bool,
    grids,
    df_sum,
    ocean_mask,
    inland_water_mask,
    border_segments,
):
    os.makedirs(OUT_FIG_DIR, exist_ok=True)
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
            "font.size": 8.0,
            "axes.linewidth": 0.55,
            "axes.edgecolor": "#404040",
            "xtick.major.size": 2.2,
            "ytick.major.size": 2.2,
            "xtick.major.width": 0.50,
            "ytick.major.width": 0.50,
            "xtick.color": "#505050",
            "ytick.color": "#505050",
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "savefig.facecolor": "white",
            "figure.facecolor": "white",
        }
    )

    # Map lookup for verified pooled common-sample metrics (zero hardcoded numbers)
    sum_by_key = df_sum.set_index("method_short")

    # Exact cell edges for the 0.05 deg LIS grid (no smoothing/interpolation)
    dlat = float(lat_1d[1] - lat_1d[0])
    dlon = float(lon_1d[1] - lon_1d[0])
    lat_edges = np.concatenate(([lat_1d[0] - 0.5 * dlat], lat_1d + 0.5 * dlat))
    lon_edges = np.concatenate(([lon_1d[0] - 0.5 * dlon], lon_1d + 0.5 * dlon))

    lon_min, lon_max = float(lon_1d[0]), float(lon_1d[-1])
    lat_min, lat_max = float(lat_1d[0]), float(lat_1d[-1])
    mean_lat = 0.5 * (lat_min + lat_max)
    geo_aspect = 1.0 / np.cos(np.deg2rad(mean_lat))

    # Distinct cartographic background layers:
    #   0: Water bodies (ocean + 8 isolated inland open-water cells) -> unified very light blue
    #   1: Masked land pixels (QC / LDT water proximity / N < 10) -> neutral light gray
    water_color = "#f2f7fb"
    masked_land_color = "#dcdcdc"

    bg_code = np.where(landmask_bool, 1, 0).astype(np.int8)
    cmap_bg = mcolors.ListedColormap([water_color, masked_land_color])
    norm_bg = mcolors.BoundaryNorm([-0.5, 0.5, 1.5], ncolors=2)

    # Row 1: Discrete sequential RMSE colormap (10 equal 0.01 bins, extend='max' > 0.10)
    rmse_bounds = np.linspace(0.00, 0.10, 11)
    cmap_rmse = build_discrete_cmap(
        palette_cfg["rmse_cmap"],
        palette_cfg["rmse_range"][0],
        palette_cfg["rmse_range"][1],
        n_bins=len(rmse_bounds) - 1,
        over=palette_cfg["rmse_over"],
    )
    norm_rmse = mcolors.BoundaryNorm(rmse_bounds, ncolors=cmap_rmse.N, clip=False)

    # Row 2: Discrete sequential r_anom colormap with enhanced discrimination in [0.80, 1.00]
    # 9 discrete classes: 4 classes in [0.50, 0.80] + 5 equal 0.04 classes in [0.80, 1.00]
    # extend='min' explicitly flags values < 0.50 (including 8 negative SAR-V2 pixels)
    ranom_bounds = np.array([0.50, 0.60, 0.70, 0.75, 0.80, 0.84, 0.88, 0.92, 0.96, 1.00])
    cmap_ranom = build_discrete_cmap(
        palette_cfg["ranom_cmap"],
        palette_cfg["ranom_range"][0],
        palette_cfg["ranom_range"][1],
        n_bins=len(ranom_bounds) - 1,
        under=palette_cfg["ranom_under"],
    )
    norm_ranom = mcolors.BoundaryNorm(ranom_bounds, ncolors=cmap_ranom.N, clip=False)

    # Full A4 text width (~178 mm = 7.05 in), compact vertical spacing matched to map aspect
    fig, axes = plt.subplots(
        2,
        3,
        figsize=(7.15, 3.86),
        gridspec_kw=dict(
            left=0.068,
            right=0.862,
            bottom=0.120,
            top=0.926,
            wspace=0.055,
            hspace=0.045,
        ),
    )

    panel_labels = [["(a)", "(b)", "(c)"], ["(d)", "(e)", "(f)"]]
    col_headers = ["NoCDF (raw SMAP)", "CDF-train", "SAR-V2"]

    lon_ticks = [-8, -6, -4, -2]
    lat_ticks = [30, 32, 34, 36]

    im_row1 = None
    im_row2 = None

    for r in range(2):
        for c in range(3):
            ax = axes[r, c]
            ax.set_facecolor(water_color)

            # Background layer (unified water bodies vs. masked land)
            ax.pcolormesh(
                lon_edges,
                lat_edges,
                bg_code,
                cmap=cmap_bg,
                norm=norm_bg,
                shading="flat",
                rasterized=True,
                zorder=1,
            )

            short_key = PLOT_METHODS[c][0]
            if r == 0:
                field = grids[f"rmse_{short_key}"]
                im = ax.pcolormesh(
                    lon_edges,
                    lat_edges,
                    field,
                    cmap=cmap_rmse,
                    norm=norm_rmse,
                    shading="flat",
                    rasterized=True,
                    zorder=2,
                )
                im_row1 = im
                ax.set_title(
                    col_headers[c],
                    fontsize=8.6,
                    fontweight="normal",
                    color="#1f1f1f",
                    pad=5.0,
                )
            else:
                field = grids[f"r_anom_{short_key}"]
                im = ax.pcolormesh(
                    lon_edges,
                    lat_edges,
                    field,
                    cmap=cmap_ranom,
                    norm=norm_ranom,
                    shading="flat",
                    rasterized=True,
                    zorder=2,
                )
                im_row2 = im

            # Thin vector coastline strictly along exterior Atlantic/Mediterranean ocean mask
            ax.contour(
                lon_1d,
                lat_1d,
                ocean_mask.astype(float),
                levels=[0.5],
                colors=["#4d4d4d"],
                linewidths=0.42,
                zorder=3,
            )

            # Thin vector inland national border (Morocco-Algeria)
            for seg in border_segments:
                ax.plot(
                    seg[:, 0],
                    seg[:, 1],
                    color="#4f4f4f",
                    linewidth=0.42,
                    linestyle=(0, (3.0, 2.0)),
                    alpha=0.72,
                    zorder=3.5,
                )

            # Subtle geographical gridlines and understated coordinate labels
            ax.set_xlim(lon_min, lon_max)
            ax.set_ylim(lat_min, lat_max)
            ax.set_aspect(geo_aspect)
            ax.set_xticks(lon_ticks)
            ax.set_yticks(lat_ticks)
            ax.xaxis.set_major_formatter(mticker.FuncFormatter(format_lon))
            ax.yaxis.set_major_formatter(mticker.FuncFormatter(format_lat))
            ax.grid(
                True,
                linestyle=":",
                linewidth=0.32,
                color="#8c8c8c",
                alpha=0.35,
                zorder=4,
            )

            if r == 0:
                ax.tick_params(axis="x", labelbottom=False)
            else:
                ax.tick_params(axis="x", labelsize=6.8, labelcolor="#4f4f4f", pad=2.0)
            if c > 0:
                ax.tick_params(axis="y", labelleft=False)
            else:
                ax.tick_params(axis="y", labelsize=6.8, labelcolor="#4f4f4f", pad=2.0)

            # Understated panel label (a-f) in the northwest Atlantic Ocean corner
            ax.text(
                0.030,
                0.950,
                panel_labels[r][c],
                transform=ax.transAxes,
                ha="left",
                va="top",
                fontsize=7.6,
                fontweight="bold",
                color="#222222",
                zorder=6,
            )

            # Discreet pooled common-sample metric value (pooled nature explained in caption)
            if r == 0:
                pooled_rmse = float(sum_by_key.loc[short_key, "pooled_rmse_m3m3"])
                stat_txt = f"{pooled_rmse:.3f} m$^3$ m$^{{-3}}$"
                stat_fs = 5.95
            else:
                pooled_ra = float(sum_by_key.loc[short_key, "pooled_r_anom"])
                if short_key == "nocdf":
                    stat_txt = f"{pooled_ra:.2f}\n(by construction)"
                    stat_fs = 5.55
                else:
                    stat_txt = f"{pooled_ra:.2f}"
                    stat_fs = 5.95

            ax.text(
                0.030,
                0.852,
                stat_txt,
                transform=ax.transAxes,
                ha="left",
                va="top",
                fontsize=stat_fs,
                color="#2b2b2b",
                linespacing=1.15,
                zorder=6,
            )

            # Discreet ocean/sea labels on panel (a) only for geographical orientation
            if r == 0 and c == 0:
                ax.text(
                    -9.05,
                    33.75,
                    "Atlantic\nOcean",
                    ha="center",
                    va="center",
                    fontsize=5.1,
                    fontstyle="italic",
                    color="#627e96",
                    linespacing=1.10,
                    zorder=5,
                )
                ax.text(
                    -3.20,
                    35.62,
                    "Mediterranean Sea",
                    ha="center",
                    va="center",
                    fontsize=4.9,
                    fontstyle="italic",
                    color="#627e96",
                    zorder=5,
                )

    # Pixel-exact alignment of compact shared colorbars to map row bounds
    fig.canvas.draw()
    pos_l1 = axes[1, 0].get_position()
    pos_r0 = axes[0, 2].get_position()
    pos_r1 = axes[1, 2].get_position()

    cbar_gap = 0.015
    cbar_w = 0.015

    cax1 = fig.add_axes([pos_r0.x1 + cbar_gap, pos_r0.y0, cbar_w, pos_r0.height])
    cb1 = fig.colorbar(
        im_row1,
        cax=cax1,
        extend="max",
        extendfrac=0.055,
        ticks=[0.00, 0.02, 0.04, 0.06, 0.08, 0.10],
        spacing="uniform",
    )
    cb1.ax.yaxis.set_major_formatter(mticker.FormatStrFormatter("%.2f"))
    cb1.ax.tick_params(labelsize=6.8, labelcolor="#3a3a3a", width=0.5, length=2.0, pad=2.0)
    cb1.outline.set_linewidth(0.55)
    cb1.outline.set_edgecolor("#404040")
    cb1.set_label(
        r"RMSE against OL (m$^3$ m$^{-3}$)",
        fontsize=7.3,
        color="#1f1f1f",
        labelpad=4.5,
    )

    cax2 = fig.add_axes([pos_r1.x1 + cbar_gap, pos_r1.y0, cbar_w, pos_r1.height])
    cb2 = fig.colorbar(
        im_row2,
        cax=cax2,
        extend="min",
        extendfrac=0.055,
        ticks=ranom_bounds,
        spacing="uniform",
    )
    cb2.ax.yaxis.set_major_formatter(mticker.FormatStrFormatter("%.2f"))
    cb2.ax.tick_params(labelsize=6.5, labelcolor="#3a3a3a", width=0.5, length=2.0, pad=2.0)
    cb2.outline.set_linewidth(0.55)
    cb2.outline.set_edgecolor("#404040")
    cb2.set_label(
        "Anomaly correlation\nwith raw SMAP",
        fontsize=7.2,
        color="#1f1f1f",
        labelpad=4.5,
        linespacing=1.12,
    )

    # Minimal two-category borderless cartographic key along bottom margin
    key_handles = [
        mpatches.Patch(
            facecolor=masked_land_color,
            edgecolor="#8a8a8a",
            linewidth=0.45,
            label="Masked land",
        ),
        mpatches.Patch(
            facecolor=water_color,
            edgecolor="#9ab4c8",
            linewidth=0.45,
            label="Water bodies",
        ),
    ]
    fig.legend(
        handles=key_handles,
        loc="lower center",
        bbox_to_anchor=(0.5 * (pos_l1.x0 + pos_r1.x1), 0.008),
        ncol=2,
        frameon=False,
        fontsize=6.8,
        handlelength=1.4,
        handletextpad=0.45,
        columnspacing=1.8,
        labelcolor="#3a3a3a",
    )

    out_png = os.path.join(OUT_FIG_DIR, f"F_note_spatial_tradeoff_2020_{variant_name}.png")
    out_pdf = os.path.join(OUT_FIG_DIR, f"F_note_spatial_tradeoff_2020_{variant_name}.pdf")
    fig.savefig(out_png, dpi=600, bbox_inches="tight", pad_inches=0.05)
    fig.savefig(out_pdf, bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)
    print(f"[OK] Rendered {variant_name}: {out_png} & {out_pdf}")
    return out_png, out_pdf


def main():
    parser = argparse.ArgumentParser(
        description="Generate Q1-journal 2x3 spatial trade-off figure variants and pixel-wise metrics."
    )
    parser.add_argument(
        "--plot-only",
        action="store_true",
        help="Re-render PNG/PDF variants directly from the already verified NetCDF & summary CSV.",
    )
    args = parser.parse_args()

    if args.plot_only and os.path.exists(OUT_NC) and os.path.exists(OUT_SUMMARY_CSV):
        lat_1d, lon_1d, landmask_bool, _, grids, df_sum = load_from_netcdf()
    else:
        lat_1d, lon_1d, landmask_bool, _, grids, df_sum = compute_and_export()

    ocean_mask, inland_water_mask = extract_ocean_mask(landmask_bool)
    border_segments = load_inland_border_segments(lat_1d, lon_1d, ocean_mask)
    print(
        f"[CARTO] Ocean cells: {int(ocean_mask.sum()):,} | "
        f"Inland water cells: {int(inland_water_mask.sum())} | "
        f"Inland border segments: {len(border_segments)}"
    )

    rendered = {}
    for vname, pcfg in PALETTE_VARIANTS.items():
        rendered[vname] = render_variant(
            vname,
            pcfg,
            lat_1d,
            lon_1d,
            landmask_bool,
            grids,
            df_sum,
            ocean_mask,
            inland_water_mask,
            border_segments,
        )

    # Copy recommended variant to canonical filename
    rec_png, rec_pdf = rendered[RECOMMENDED_VARIANT]
    shutil.copy2(rec_png, os.path.join(OUT_FIG_DIR, "F_note_spatial_tradeoff_2020.png"))
    shutil.copy2(rec_pdf, os.path.join(OUT_FIG_DIR, "F_note_spatial_tradeoff_2020.pdf"))
    print(f"[OK] Canonical figure updated from recommended variant: {RECOMMENDED_VARIANT}")


if __name__ == "__main__":
    main()
