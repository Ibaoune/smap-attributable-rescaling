#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/37_phase6_blocA_summer_weakness.py

Phase 6 — Bloc A: Summer weakness and anomaly preservation (2019 & post hoc 2020, no retraining).
All 2020 outputs are explicitly tagged post_hoc_unsealed_2020. Decision 15 verdict unchanged.
Uses saved modeling tables, saved TreeSHAP contributions, B1 climatology tables, and CDF LUTs.

Assertion (< 1e-6): reproduces 2020 Pop3_Common7_Dec15 and Pop4_Common2_V2_B2train metrics
from reports/phase5_offline_populations.csv (and V2_MLnoState from reports/phase5_ml_nostate_metrics.csv).

Priority 1:
  1. 4 Populations (Pop1_PreWilting_QC, Pop2_Specific_Assimilable, Pop3_Common7_Dec15,
     Pop4_Common2_V2_B2train) x 9 methods x 2 years x (DJF, MAM, JJA, SON, Annual).
  2. Role of wilting-QC selection in V2 summer (JJA) weakness: before QC vs kept vs rejected.
  3. Pooled r_anom AND std_anom_ratio = std(anom_star) / std(anom_raw).
  4. Temporal per-pixel metric distributions (median, Q25, Q75, n_pixels).
  5. Separate AM and PM orbital passes.
  6. Effect of the 2019-06-20..2019-07-22 SMAP outage gap on JJA metrics (2019 vs 2020 full vs 2020 masked).
Priority 2:
  7. Seasonal SHAP contributions of ssm_lag1, ssm_rel_wilt_ref_lag1, doy_sin, doy_cos.
  8. Stratification by distance to wilting point (ssm_ol_daily - soil_wlt) and dominant soil texture.
"""

import os
import time
import importlib.util

import yaml
import numpy as np
import pandas as pd
import netCDF4 as nc

WORKSPACE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CFG_PATH = os.path.join(WORKSPACE, "configs", "phase6_closure.yaml")


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def parse_soilparm_names(soilparm_path):
    names = {}
    in_stas = False
    with open(soilparm_path, "r", encoding="utf-8") as f:
        for ln in f:
            s = ln.strip()
            if s == "STAS":
                in_stas = True
                continue
            if in_stas and s.startswith("Soil Parameters"):
                break
            if in_stas and "'" in s and "BB" not in s:
                parts = [p.strip() for p in s.split(",")]
                if parts[0].isdigit():
                    names[int(parts[0])] = parts[-1].strip("'\" ")
    return names


def fast_group_anomalies(keys_int, raw_vals, star_vals):
    """
    Exact (pixel_id, month) anomaly centering via np.bincount on contiguous integer keys.
    Identical to pandas groupby(['pixel_id', 'month']).transform('mean'), ~20x faster.
    """
    n_keys = int(keys_int.max()) + 1
    cnt = np.bincount(keys_int, minlength=n_keys)
    mean_raw = np.bincount(keys_int, weights=raw_vals, minlength=n_keys) / np.maximum(cnt, 1)
    mean_star = np.bincount(keys_int, weights=star_vals, minlength=n_keys) / np.maximum(cnt, 1)
    return raw_vals - mean_raw[keys_int], star_vals - mean_star[keys_int]


def pooled_metrics_fast(px_ids, months, raw_v, ol_v, star_v, min_pooled):
    ok = np.isfinite(star_v) & np.isfinite(raw_v) & np.isfinite(ol_v)
    n_obs = int(np.sum(ok))
    if n_obs < 2:
        return dict(
            n_obs=n_obs, bias=np.nan, rmse=np.nan, ubrmse=np.nan,
            r_ol=np.nan, r_anom=np.nan, std_anom_raw=np.nan, std_anom_star=np.nan, std_anom_ratio=np.nan
        )
    r_sub = raw_v[ok].astype(np.float64)
    o_sub = ol_v[ok].astype(np.float64)
    s_sub = star_v[ok].astype(np.float64)
    d_sub = s_sub - o_sub

    bias = float(np.mean(d_sub))
    rmse = float(np.sqrt(np.mean(d_sub * d_sub)))
    ubrmse = float(np.sqrt(np.var(d_sub)))
    r_ol = float(np.corrcoef(s_sub, o_sub)[0, 1]) if (np.std(s_sub) > 0 and np.std(o_sub) > 0) else np.nan

    # (pixel_id, month) composite integer key
    pm_raw = px_ids[ok].astype(np.int64) * 16 + months[ok].astype(np.int64)
    _, keys_inv = np.unique(pm_raw, return_inverse=True)
    anom_raw, anom_star = fast_group_anomalies(keys_inv, r_sub, s_sub)

    std_ar = float(np.std(anom_raw))
    std_as = float(np.std(anom_star))
    ratio_std = (std_as / std_ar) if std_ar > 0.0 else np.nan
    r_anom = float(np.corrcoef(anom_raw, anom_star)[0, 1]) if (n_obs > min_pooled and std_ar > 0.0 and std_as > 0.0) else np.nan

    return dict(
        n_obs=n_obs, bias=bias, rmse=rmse, ubrmse=ubrmse,
        r_ol=r_ol, r_anom=r_anom, std_anom_raw=std_ar, std_anom_star=std_as, std_anom_ratio=ratio_std,
    )


def per_pixel_distribution_fast(px_ids, months, raw_v, ol_v, star_v, min_px_obs):
    """
    Vectorized temporal metrics per pixel_id via np.bincount.
    Anomalies are centered by (pixel_id, month) within the subset before computing per-pixel r_anom & std ratio.
    """
    ok = np.isfinite(star_v) & np.isfinite(raw_v) & np.isfinite(ol_v)
    if int(np.sum(ok)) < min_px_obs:
        return dict(
            n_pixels_eval=0,
            r_anom_med=np.nan, r_anom_q25=np.nan, r_anom_q75=np.nan,
            std_anom_ratio_med=np.nan, std_anom_ratio_q25=np.nan, std_anom_ratio_q75=np.nan,
            r_ol_med=np.nan, r_ol_q25=np.nan, r_ol_q75=np.nan,
            bias_med=np.nan, bias_q25=np.nan, bias_q75=np.nan,
            rmse_med=np.nan, rmse_q25=np.nan, rmse_q75=np.nan,
            ubrmse_med=np.nan, ubrmse_q25=np.nan, ubrmse_q75=np.nan,
        )
    px_sub = px_ids[ok].astype(np.int64)
    mo_sub = months[ok].astype(np.int64)
    r_sub = raw_v[ok].astype(np.float64)
    o_sub = ol_v[ok].astype(np.float64)
    s_sub = star_v[ok].astype(np.float64)
    d_sub = s_sub - o_sub

    # Center anomalies by (pixel_id, month)
    _, pm_inv = np.unique(px_sub * 16 + mo_sub, return_inverse=True)
    ar, a_s = fast_group_anomalies(pm_inv, r_sub, s_sub)

    # Group by pixel_id
    _, p_inv = np.unique(px_sub, return_inverse=True)
    n_p = int(p_inv.max()) + 1
    cnt = np.bincount(p_inv, minlength=n_p).astype(np.float64)
    keep = cnt >= min_px_obs
    n_eval = int(np.sum(keep))
    if n_eval == 0:
        return dict(
            n_pixels_eval=0,
            r_anom_med=np.nan, r_anom_q25=np.nan, r_anom_q75=np.nan,
            std_anom_ratio_med=np.nan, std_anom_ratio_q25=np.nan, std_anom_ratio_q75=np.nan,
            r_ol_med=np.nan, r_ol_q25=np.nan, r_ol_q75=np.nan,
            bias_med=np.nan, bias_q25=np.nan, bias_q75=np.nan,
            rmse_med=np.nan, rmse_q25=np.nan, rmse_q75=np.nan,
            ubrmse_med=np.nan, ubrmse_q25=np.nan, ubrmse_q75=np.nan,
        )

    c_k = cnt[keep]

    # Bias, RMSE, ubRMSE per pixel
    sd = np.bincount(p_inv, weights=d_sub, minlength=n_p)[keep]
    sd2 = np.bincount(p_inv, weights=d_sub * d_sub, minlength=n_p)[keep]
    bias_p = sd / c_k
    rmse_p = np.sqrt(np.maximum(sd2 / c_k, 0.0))
    ubrmse_p = np.sqrt(np.maximum(sd2 / c_k - bias_p * bias_p, 0.0))

    # r_ol per pixel
    ss = np.bincount(p_inv, weights=s_sub, minlength=n_p)[keep]
    so = np.bincount(p_inv, weights=o_sub, minlength=n_p)[keep]
    ss2 = np.bincount(p_inv, weights=s_sub * s_sub, minlength=n_p)[keep]
    so2 = np.bincount(p_inv, weights=o_sub * o_sub, minlength=n_p)[keep]
    sso = np.bincount(p_inv, weights=s_sub * o_sub, minlength=n_p)[keep]
    vs = np.maximum(ss2 - ss * ss / c_k, 0.0)
    vo = np.maximum(so2 - so * so / c_k, 0.0)
    denom_ol = np.sqrt(vs * vo)
    r_ol_p = np.where(denom_ol > 0.0, (sso - ss * so / c_k) / np.where(denom_ol > 0.0, denom_ol, 1.0), np.nan)

    # r_anom and std_anom_ratio per pixel (ar and a_s already have mean ~0 per pixel)
    sar = np.bincount(p_inv, weights=ar, minlength=n_p)[keep]
    sas = np.bincount(p_inv, weights=a_s, minlength=n_p)[keep]
    sar2 = np.bincount(p_inv, weights=ar * ar, minlength=n_p)[keep]
    sas2 = np.bincount(p_inv, weights=a_s * a_s, minlength=n_p)[keep]
    saras = np.bincount(p_inv, weights=ar * a_s, minlength=n_p)[keep]
    var_ar = np.maximum(sar2 - sar * sar / c_k, 0.0)
    var_as = np.maximum(sas2 - sas * sas / c_k, 0.0)
    denom_a = np.sqrt(var_ar * var_as)
    r_anom_p = np.where(denom_a > 0.0, (saras - sar * sas / c_k) / np.where(denom_a > 0.0, denom_a, 1.0), np.nan)
    ratio_p = np.where(var_ar > 0.0, np.sqrt(var_as) / np.where(var_ar > 0.0, np.sqrt(var_ar), 1.0), np.nan)

    def qstats(arr):
        fin = arr[np.isfinite(arr)]
        if len(fin) == 0:
            return np.nan, np.nan, np.nan
        return float(np.median(fin)), float(np.percentile(fin, 25)), float(np.percentile(fin, 75))

    ra_m, ra_25, ra_75 = qstats(r_anom_p)
    sr_m, sr_25, sr_75 = qstats(ratio_p)
    ro_m, ro_25, ro_75 = qstats(r_ol_p)
    bi_m, bi_25, bi_75 = qstats(bias_p)
    rm_m, rm_25, rm_75 = qstats(rmse_p)
    ub_m, ub_25, ub_75 = qstats(ubrmse_p)

    return dict(
        n_pixels_eval=n_eval,
        r_anom_med=ra_m, r_anom_q25=ra_25, r_anom_q75=ra_75,
        std_anom_ratio_med=sr_m, std_anom_ratio_q25=sr_25, std_anom_ratio_q75=sr_75,
        r_ol_med=ro_m, r_ol_q25=ro_25, r_ol_q75=ro_75,
        bias_med=bi_m, bias_q25=bi_25, bias_q75=bi_75,
        rmse_med=rm_m, rmse_q25=rm_25, rmse_q75=rm_75,
        ubrmse_med=ub_m, ubrmse_q25=ub_25, ubrmse_q75=ub_75,
    )


def main():
    t0 = time.time()
    with open(CFG_PATH, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    with open(os.path.join(WORKSPACE, "configs/target.yaml"), "r", encoding="utf-8") as f:
        tcfg = yaml.safe_load(f)

    n_cols = int(tcfg["domain"]["cols_lon"])
    out_dir = os.path.join(WORKSPACE, cfg["paths"]["reports_phase6"])
    os.makedirs(out_dir, exist_ok=True)

    scripts_dir = os.path.join(WORKSPACE, "scripts")
    bm23 = load_module("offline_benchmark", os.path.join(scripts_dir, "23_phase5_offline_benchmark.py"))
    ml24 = load_module("ml_nostate", os.path.join(scripts_dir, "24_train_phase5_ml_nostate.py"))

    ba = cfg["blocA"]
    tol = float(cfg["assertions"]["default_atol"])
    wilt_off = float(cfg["constants"]["wilting_qc_offset_m3m3"])
    sm_min_v = float(cfg["constants"]["smap_valid_min_m3m3"])
    sm_max_v = float(cfg["constants"]["smap_valid_max_m3m3"])
    eval_years = [int(y) for y in cfg["dates"]["eval_years"]]
    posthoc_years = set(int(y) for y in cfg["dates"]["posthoc_years"])
    gap_mmdd_start = cfg["dates"]["smap_gap_calendar_start_mmdd"]
    gap_mmdd_end = cfg["dates"]["smap_gap_calendar_end_mmdd"]

    methods_report = list(ba["methods_report"])
    common7_methods = list(ba["common7_methods"])
    min_px_obs = int(ba["min_obs_pixel_corr"])
    min_pooled = int(ba["min_obs_pooled_corr"])
    dist_bins = [float(x) for x in ba["dist_wilt_bins_m3m3"]]
    dist_labels = list(ba["dist_wilt_labels"])
    seasons_order = list(cfg["seasons"].keys())
    periods_order = seasons_order + ["Annual"]

    df_ref_pop = pd.read_csv(os.path.join(WORKSPACE, ba["ref_offline_pop_csv"]))
    df_ref_ns = pd.read_csv(os.path.join(WORKSPACE, ba["ref_ml_nostate_csv"]))

    p1_dir = cfg["paths"]["p1_dir"]
    soil_names = parse_soilparm_names(os.path.join(p1_dir, cfg["paths"]["soilparm_tbl"]))
    domain_file = os.path.join(p1_dir, cfg["paths"]["lis_input_nc"])

    # Dominant soil texture per (r, c)
    with nc.Dataset(domain_file, "r") as ds_dom:
        tex_3d = ds_dom.variables["TEXTURE"][:]  # (16, 121, 181)
        dom_tex_2d = np.argmax(tex_3d, axis=0) + 1

    _, soil_wlt, tile_map, lut_b2, obs_x_b2, lut_b2_train, obs_x_tr, b1_clim, b1_pix, global_fb = bm23.load_static_and_luts()

    idx_rem = [bm23.FEATURE_COLS.index(c) for c in bm23.COLS_REMOVABLE]
    idx_crep = [bm23.FEATURE_COLS.index(c) for c in bm23.COLS_CONTEXT_REP]
    idx_cproc = [bm23.FEATURE_COLS.index(c) for c in bm23.COLS_CONTEXT_PROC]
    idx_doy = [bm23.FEATURE_COLS.index("doy_sin"), bm23.FEATURE_COLS.index("doy_cos")]

    # ML_noState indices (removable + doy_sin + doy_cos)
    ns_feats = ml24.NOSTATE_FEATURES
    ns_idx_v2 = [ns_feats.index(c) for c in bm23.COLS_REMOVABLE + ["doy_sin", "doy_cos"]]

    repro_rows = []
    seasonal_rows = []
    jja_wilt_rows = []
    pixel_dist_rows = []
    ampm_rows = []
    gap_rows = []
    shap_rows = []
    wilt_dist_rows = []
    tex_strat_rows = []

    all_repro_pass = True

    # Process 2020 first so assertion runs before heavy outputs? Better: load each year, run 2020 assertion FIRST!
    years_exec = [2020, 2019] if 2020 in eval_years else eval_years

    for year in years_exec:
        ty = time.time()
        eval_status = "post_hoc_unsealed_2020" if year in posthoc_years else "validation_2019"
        print(f"\n[INFO] === Processing year {year} ({eval_status}) ===")
        pq = os.path.join(WORKSPACE, f"data/processed/modeling_table/sar_modeling_table_{year}.parquet")
        cols_load = [
            "date", "pixel_id", "month", "season", "pass",
            "smap_sm", "ssm_ol_daily", "target_d",
            "qc_lis_rain", "qc_lis_frozen", "qc_lis_forest", "qc_lis_snow",
            "qc_lis_high_veg", "qc_lis_sat_limit", "qc_lis_vwc_gt_5",
        ]
        df_raw = pd.read_parquet(pq, columns=cols_load)
        qc_nw = (
            (df_raw["qc_lis_rain"] == 0) & (df_raw["qc_lis_frozen"] == 0) &
            (df_raw["qc_lis_forest"] == 0) & (df_raw["qc_lis_snow"] == 0) &
            (df_raw["qc_lis_high_veg"] == 0) & (df_raw["qc_lis_sat_limit"] == 0) &
            (df_raw["qc_lis_vwc_gt_5"] == 0) & (~df_raw["target_d"].isna()) & (~df_raw["smap_sm"].isna())
        )
        df = df_raw.loc[qc_nw].copy().reset_index(drop=True)
        n_base = len(df)
        del df_raw

        # B1 climatology lookup
        df = df.merge(b1_clim, on=["pixel_id", "month"], how="left")
        df = df.merge(b1_pix, on="pixel_id", how="left")
        b1_bias = df["b1_bias"].fillna(df["b1_pixel_fallback"]).fillna(global_fb).values.astype(np.float64)

        px_ids = df["pixel_id"].values.astype(np.int32)
        months = df["month"].values.astype(np.int16)
        seasons = df["season"].values
        passes = df["pass"].values
        dates = df["date"].values
        raw_v = df["smap_sm"].values.astype(np.float64)
        ol_v = df["ssm_ol_daily"].values.astype(np.float64)

        r_idx = px_ids // n_cols
        c_idx = px_ids % n_cols
        tiles = tile_map[r_idx, c_idx]
        wlt_v = soil_wlt[r_idx, c_idx].astype(np.float64)
        wlt_thr = wlt_v + wilt_off
        dom_tex_v = dom_tex_2d[r_idx, c_idx]

        # Saved TreeSHAP contributions (full 66-feature model + 56-feature ML_noState model)
        contrib = np.load(os.path.join(WORKSPACE, f"data/interim/lgb_contrib_{year}.npy"))
        assert contrib.shape == (n_base, len(bm23.FEATURE_COLS) + 1)
        phi0 = contrib[:, -1].astype(np.float64)
        phi_rem = contrib[:, idx_rem].sum(axis=1, dtype=np.float64)
        phi_crep = contrib[:, idx_crep].sum(axis=1, dtype=np.float64)
        phi_cproc = contrib[:, idx_cproc].sum(axis=1, dtype=np.float64)
        phi_doy = contrib[:, idx_doy].sum(axis=1, dtype=np.float64)
        phi_all = contrib[:, :-1].sum(axis=1, dtype=np.float64)

        # Save context_rep individual SHAP for Priority 2 before deleting contrib
        crep_shap = {c: contrib[:, bm23.FEATURE_COLS.index(c)].astype(np.float64) for c in bm23.COLS_CONTEXT_REP}
        del contrib

        contrib_ns = np.load(os.path.join(WORKSPACE, f"data/interim/lgb_contrib_ml_nostate_{year}.npy"))
        assert contrib_ns.shape == (n_base, len(ns_feats) + 1)
        phi0_ns = contrib_ns[:, -1].astype(np.float64)
        phi_v2_ns = contrib_ns[:, ns_idx_v2].sum(axis=1, dtype=np.float64)
        del contrib_ns

        # Build all 10 method series (9 reported + B2_CDF_Legacy for Pop3)
        stars = {
            "B0_Raw": raw_v,
            "B1_Climatology": raw_v - b1_bias,
            "B2_CDF_Legacy": bm23.apply_lut(lut_b2, obs_x_b2, months, tiles, raw_v).astype(np.float64),
            "B2_train_CDF": bm23.apply_lut(lut_b2_train, obs_x_tr, months, tiles, raw_v).astype(np.float64),
            "LGB_V1_Removable": raw_v - (phi0 + phi_rem),
            "LGB_V2_Rem_ContextRep": raw_v - (phi0 + phi_rem + phi_crep),
            "LGB_V3_Rem_AllContext": raw_v - (phi0 + phi_rem + phi_crep + phi_cproc),
            "ML_Full": raw_v - (phi0 + phi_all),
            "V2_sansEtat": raw_v - (phi0 + phi_rem + phi_doy),
            "V2_MLnoState": raw_v - (phi0_ns + phi_v2_ns),
        }

        def assim_mask(arr):
            return np.isfinite(arr) & (arr >= wlt_thr) & (arr >= sm_min_v) & (arr <= sm_max_v)

        assim = {m: assim_mask(arr) for m, arr in stars.items()}

        # 4 Populations
        mask_pop1 = np.ones(n_base, dtype=bool)
        mask_pop3 = np.ones(n_base, dtype=bool)
        for m7 in common7_methods:
            mask_pop3 &= assim[m7]
        mask_pop4 = assim["LGB_V2_Rem_ContextRep"] & assim["B2_train_CDF"]

        # ------------------------------------------------------------------
        # Mandatory Assertion on 2020 Pop3 & Pop4 against reports/phase5_offline_populations.csv
        # (and V2_MLnoState against reports/phase5_ml_nostate_metrics.csv)
        # ------------------------------------------------------------------
        if year == 2020:
            for pop_name, pmask in [("Pop3_Common7_Dec15", mask_pop3), ("Pop4_Common2_V2_B2train", mask_pop4)]:
                for mname in methods_report:
                    if mname == "V2_MLnoState":
                        ref_sub = df_ref_ns[(df_ref_ns["year"] == 2020) & (df_ref_ns["population"] == pop_name)]
                        ref_csv_lbl = ba["ref_ml_nostate_csv"]
                    else:
                        ref_sub = df_ref_pop[(df_ref_pop["year"] == 2020) & (df_ref_pop["population"] == pop_name) & (df_ref_pop["model"] == mname)]
                        ref_csv_lbl = ba["ref_offline_pop_csv"]
                    ref_row = ref_sub.iloc[0]
                    res = pooled_metrics_fast(px_ids[pmask], months[pmask], raw_v[pmask], ol_v[pmask], stars[mname][pmask], min_pooled)
                    for mk, ref_col in [
                        ("bias", "bias"), ("rmse", "rmse"), ("ubrmse", "ubrmse"),
                        ("r_ol", "r_smapstar_vs_ol"), ("r_anom", "r_anom_with_smap_raw"),
                    ]:
                        calc_v = float(res[mk])
                        ref_v = float(ref_row[ref_col])
                        diff = abs(calc_v - ref_v)
                        ok = diff < tol
                        all_repro_pass = all_repro_pass and ok
                        repro_rows.append({
                            "reference_csv": ref_csv_lbl, "year": year, "population": pop_name,
                            "model": mname, "metric": mk, "recalculated": calc_v, "reference": ref_v,
                            "abs_diff": diff, "tolerance": tol, "passed": ok,
                        })

            df_repro = pd.DataFrame(repro_rows)
            df_repro.to_csv(os.path.join(out_dir, "blocA_reproduction_check.csv"), index=False)
            max_diff = float(df_repro["abs_diff"].max())
            assert all_repro_pass, f"[ASSERT FAIL] Bloc A 2020 Pop3/Pop4 reproduction failed (max_diff={max_diff:.3e})"
            print(f"[ASSERT OK] Bloc A 2020 Pop3 & Pop4 reproduction passed (< {tol:.0e}): max_diff={max_diff:.3e} across {len(df_repro)} checks.")

        # ------------------------------------------------------------------
        # Priority 1.1, 1.3, 1.4: Seasonal & Annual pooled + per-pixel distribution (4 pops x 9 methods)
        # ------------------------------------------------------------------
        for per in periods_order:
            s_mask = np.ones(n_base, dtype=bool) if per == "Annual" else (seasons == per)
            n_base_per = int(np.sum(s_mask))

            for pop_name in ["Pop1_PreWilting_QC", "Pop2_Specific_Assimilable", "Pop3_Common7_Dec15", "Pop4_Common2_V2_B2train"]:
                for mname in methods_report:
                    if pop_name == "Pop1_PreWilting_QC":
                        pm = s_mask & np.isfinite(stars[mname])
                    elif pop_name == "Pop2_Specific_Assimilable":
                        pm = s_mask & assim[mname]
                    elif pop_name == "Pop3_Common7_Dec15":
                        pm = s_mask & mask_pop3
                    else:
                        pm = s_mask & mask_pop4

                    m_res = pooled_metrics_fast(px_ids[pm], months[pm], raw_v[pm], ol_v[pm], stars[mname][pm], min_pooled)
                    n_ass_m = int(np.sum(s_mask & assim[mname]))
                    n_fin_m = int(np.sum(s_mask & np.isfinite(stars[mname])))
                    n_wilt_rej = int(np.sum(s_mask & np.isfinite(stars[mname]) & (stars[mname] < wlt_thr)))

                    seasonal_rows.append({
                        "year": year, "eval_status": eval_status, "season": per,
                        "population": pop_name, "model": mname,
                        "n_base_qc": n_base_per, "n_finite_method": n_fin_m,
                        "n_obs": m_res["n_obs"],
                        "method_assimilable_pct": (n_ass_m / n_base_per * 100.0) if n_base_per > 0 else np.nan,
                        "method_wilt_rejection_pct": (n_wilt_rej / n_base_per * 100.0) if n_base_per > 0 else np.nan,
                        "bias": m_res["bias"], "rmse": m_res["rmse"], "ubrmse": m_res["ubrmse"],
                        "r_smapstar_vs_ol": m_res["r_ol"],
                        "r_anom_with_smap_raw": m_res["r_anom"],
                        "std_anom_raw": m_res["std_anom_raw"],
                        "std_anom_star": m_res["std_anom_star"],
                        "std_anom_ratio": m_res["std_anom_ratio"],
                    })

                    p_res = per_pixel_distribution_fast(px_ids[pm], months[pm], raw_v[pm], ol_v[pm], stars[mname][pm], min_px_obs)
                    pixel_dist_rows.append({
                        "year": year, "eval_status": eval_status, "season": per,
                        "population": pop_name, "model": mname, **p_res,
                    })

        # ------------------------------------------------------------------
        # Priority 1.2: JJA wilting-QC selection audit for V2 (and B2-train for context)
        # ------------------------------------------------------------------
        jja_m = seasons == "JJA"
        n_jja = int(np.sum(jja_m))
        v2_s = stars["LGB_V2_Rem_ContextRep"]
        b2t_s = stars["B2_train_CDF"]
        v2_kept = jja_m & assim["LGB_V2_Rem_ContextRep"]
        v2_rej_wilt = jja_m & np.isfinite(v2_s) & (v2_s < wlt_thr)
        v2_pop3 = jja_m & mask_pop3
        v2_pop4 = jja_m & mask_pop4

        for sub_lbl, smask in [
            ("Pop1_PreWilting_QC", jja_m),
            ("Pop2_V2_Kept_Assimilable", v2_kept),
            ("Rejected_by_V2_Wilting_QC", v2_rej_wilt),
            ("Pop3_Common7_Dec15", v2_pop3),
            ("Pop4_Common2_V2_B2train", v2_pop4),
        ]:
            for mname in ["LGB_V2_Rem_ContextRep", "B2_train_CDF", "V2_sansEtat", "V2_MLnoState"]:
                pm_sub = smask & np.isfinite(stars[mname])
                res_s = pooled_metrics_fast(px_ids[pm_sub], months[pm_sub], raw_v[pm_sub], ol_v[pm_sub], stars[mname][pm_sub], min_pooled)
                pres_s = per_pixel_distribution_fast(px_ids[pm_sub], months[pm_sub], raw_v[pm_sub], ol_v[pm_sub], stars[mname][pm_sub], min_px_obs)
                jja_wilt_rows.append({
                    "year": year, "eval_status": eval_status, "season": "JJA",
                    "subset": sub_lbl, "model": mname,
                    "n_obs": res_s["n_obs"],
                    "pct_of_jja_pop1": (res_s["n_obs"] / n_jja * 100.0) if n_jja > 0 else np.nan,
                    "mean_smap_raw": float(np.mean(raw_v[pm_sub])) if res_s["n_obs"] > 0 else np.nan,
                    "mean_smap_star": float(np.mean(stars[mname][pm_sub])) if res_s["n_obs"] > 0 else np.nan,
                    "mean_ol_ssm": float(np.mean(ol_v[pm_sub])) if res_s["n_obs"] > 0 else np.nan,
                    "mean_ol_minus_wlt": float(np.mean(ol_v[pm_sub] - wlt_v[pm_sub])) if res_s["n_obs"] > 0 else np.nan,
                    "r_anom_pooled": res_s["r_anom"],
                    "std_anom_ratio_pooled": res_s["std_anom_ratio"],
                    "r_anom_pixel_med": pres_s["r_anom_med"],
                    "std_anom_ratio_pixel_med": pres_s["std_anom_ratio_med"],
                    "bias": res_s["bias"], "rmse": res_s["rmse"], "r_ol": res_s["r_ol"],
                })

        # ------------------------------------------------------------------
        # Priority 1.5: AM and PM passes separated
        # ------------------------------------------------------------------
        for pass_lbl in ["AM", "PM"]:
            p_pass = passes == pass_lbl
            for per in periods_order:
                s_mask = p_pass if per == "Annual" else (p_pass & (seasons == per))
                n_bp = int(np.sum(s_mask))
                for pop_name in ["Pop1_PreWilting_QC", "Pop2_Specific_Assimilable", "Pop3_Common7_Dec15", "Pop4_Common2_V2_B2train"]:
                    for mname in methods_report:
                        if pop_name == "Pop1_PreWilting_QC":
                            pm = s_mask & np.isfinite(stars[mname])
                        elif pop_name == "Pop2_Specific_Assimilable":
                            pm = s_mask & assim[mname]
                        elif pop_name == "Pop3_Common7_Dec15":
                            pm = s_mask & mask_pop3
                        else:
                            pm = s_mask & mask_pop4
                        res = pooled_metrics_fast(px_ids[pm], months[pm], raw_v[pm], ol_v[pm], stars[mname][pm], min_pooled)
                        n_ass = int(np.sum(s_mask & assim[mname]))
                        ampm_rows.append({
                            "year": year, "eval_status": eval_status, "pass": pass_lbl,
                            "season": per, "population": pop_name, "model": mname,
                            "n_base_qc": n_bp, "n_obs": res["n_obs"],
                            "method_assimilable_pct": (n_ass / n_bp * 100.0) if n_bp > 0 else np.nan,
                            "bias": res["bias"], "rmse": res["rmse"], "ubrmse": res["ubrmse"],
                            "r_smapstar_vs_ol": res["r_ol"],
                            "r_anom_with_smap_raw": res["r_anom"],
                            "std_anom_ratio": res["std_anom_ratio"],
                        })

        # ------------------------------------------------------------------
        # Priority 1.6: SMAP outage gap effect (06-20 to 07-22) on JJA
        # ------------------------------------------------------------------
        mmdd = np.array([d[5:] for d in dates])
        in_gap_win = (mmdd >= gap_mmdd_start) & (mmdd <= gap_mmdd_end)
        scenarios = [("JJA_actual", jja_m)]
        if year == 2020:
            scenarios.append(("JJA_2020_masked_0620_0722", jja_m & (~in_gap_win)))
        else:
            scenarios.append(("JJA_2019_outside_0620_0722", jja_m & (~in_gap_win)))

        for sc_name, sc_mask in scenarios:
            n_days_sc = len(np.unique(dates[sc_mask]))
            n_gap_obs = int(np.sum(jja_m & in_gap_win))
            for pop_name in ["Pop1_PreWilting_QC", "Pop2_Specific_Assimilable", "Pop3_Common7_Dec15", "Pop4_Common2_V2_B2train"]:
                for mname in methods_report:
                    if pop_name == "Pop1_PreWilting_QC":
                        pm = sc_mask & np.isfinite(stars[mname])
                    elif pop_name == "Pop2_Specific_Assimilable":
                        pm = sc_mask & assim[mname]
                    elif pop_name == "Pop3_Common7_Dec15":
                        pm = sc_mask & mask_pop3
                    else:
                        pm = sc_mask & mask_pop4
                    res = pooled_metrics_fast(px_ids[pm], months[pm], raw_v[pm], ol_v[pm], stars[mname][pm], min_pooled)
                    pres = per_pixel_distribution_fast(px_ids[pm], months[pm], raw_v[pm], ol_v[pm], stars[mname][pm], min_px_obs)
                    gap_rows.append({
                        "year": year, "eval_status": eval_status, "scenario": sc_name,
                        "population": pop_name, "model": mname,
                        "n_unique_dates_jja": n_days_sc,
                        "n_obs_in_gap_window_actual": n_gap_obs,
                        "n_obs": res["n_obs"],
                        "bias": res["bias"], "rmse": res["rmse"], "ubrmse": res["ubrmse"],
                        "r_ol": res["r_ol"], "r_anom_pooled": res["r_anom"],
                        "std_anom_ratio_pooled": res["std_anom_ratio"],
                        "r_anom_pixel_med": pres["r_anom_med"],
                        "std_anom_ratio_pixel_med": pres["std_anom_ratio_med"],
                    })

        # ------------------------------------------------------------------
        # Priority 2.7: Seasonal SHAP contributions of context_representation features
        # ------------------------------------------------------------------
        shap_feats = {**crep_shap, "sum_context_representation": phi_crep, "sum_doy_sin_cos": phi_doy,
                      "sum_state_lag1": crep_shap["ssm_lag1"] + crep_shap["ssm_rel_wilt_ref_lag1"]}
        for pop_tag, pmask_base in [("Pop1_PreWilting_QC", mask_pop1), ("Pop2_V2_Assimilable", assim["LGB_V2_Rem_ContextRep"])]:
            for per in periods_order:
                pm = pmask_base if per == "Annual" else (pmask_base & (seasons == per))
                n_s = int(np.sum(pm))
                for fname, farr in shap_feats.items():
                    v = farr[pm]
                    shap_rows.append({
                        "year": year, "eval_status": eval_status, "population": pop_tag,
                        "season": per, "feature": fname, "n_obs": n_s,
                        "mean_shap": float(np.mean(v)),
                        "std_shap": float(np.std(v)),
                        "mean_abs_shap": float(np.mean(np.abs(v))),
                        "median_shap": float(np.median(v)),
                        "q25_shap": float(np.percentile(v, 25)),
                        "q75_shap": float(np.percentile(v, 75)),
                    })

        # ------------------------------------------------------------------
        # Priority 2.8: Stratification by distance to wilting point (OL - wlt) and texture
        # ------------------------------------------------------------------
        dist_wlt = ol_v - wlt_v
        bin_idx = np.digitize(dist_wlt, dist_bins) - 1
        strat_models = ["B0_Raw", "B2_train_CDF", "LGB_V2_Rem_ContextRep", "V2_sansEtat", "V2_MLnoState"]

        for per in ["DJF", "MAM", "JJA", "SON", "Annual"]:
            s_mask = np.ones(n_base, dtype=bool) if per == "Annual" else (seasons == per)
            for bi, blbl in enumerate(dist_labels):
                bm = s_mask & (bin_idx == bi)
                n_bin_base = int(np.sum(bm))
                if n_bin_base < min_pooled:
                    continue
                for pop_name in ["Pop1_PreWilting_QC", "Pop2_Specific_Assimilable", "Pop4_Common2_V2_B2train"]:
                    for mname in strat_models:
                        if pop_name == "Pop1_PreWilting_QC":
                            pm = bm & np.isfinite(stars[mname])
                        elif pop_name == "Pop2_Specific_Assimilable":
                            pm = bm & assim[mname]
                        else:
                            pm = bm & mask_pop4
                        res = pooled_metrics_fast(px_ids[pm], months[pm], raw_v[pm], ol_v[pm], stars[mname][pm], min_pooled)
                        n_rej = int(np.sum(bm & np.isfinite(stars[mname]) & (stars[mname] < wlt_thr)))
                        wilt_dist_rows.append({
                            "year": year, "eval_status": eval_status, "season": per,
                            "dist_wilt_class": blbl, "population": pop_name, "model": mname,
                            "n_base_bin": n_bin_base, "n_obs": res["n_obs"],
                            "wilt_rejection_pct": (n_rej / n_bin_base * 100.0) if n_bin_base > 0 else np.nan,
                            "bias": res["bias"], "rmse": res["rmse"],
                            "r_ol": res["r_ol"], "r_anom": res["r_anom"],
                            "std_anom_ratio": res["std_anom_ratio"],
                        })

            # Texture stratification (dominant STATSGO class)
            uniq_tex = np.unique(dom_tex_v[s_mask])
            for tc in uniq_tex:
                tm = s_mask & (dom_tex_v == tc)
                n_tex_base = int(np.sum(tm))
                if n_tex_base < min_pooled:
                    continue
                tname = soil_names.get(int(tc), f"class_{int(tc)}")
                for pop_name in ["Pop1_PreWilting_QC", "Pop2_Specific_Assimilable", "Pop4_Common2_V2_B2train"]:
                    for mname in strat_models:
                        if pop_name == "Pop1_PreWilting_QC":
                            pm = tm & np.isfinite(stars[mname])
                        elif pop_name == "Pop2_Specific_Assimilable":
                            pm = tm & assim[mname]
                        else:
                            pm = tm & mask_pop4
                        res = pooled_metrics_fast(px_ids[pm], months[pm], raw_v[pm], ol_v[pm], stars[mname][pm], min_pooled)
                        n_rej = int(np.sum(tm & np.isfinite(stars[mname]) & (stars[mname] < wlt_thr)))
                        tex_strat_rows.append({
                            "year": year, "eval_status": eval_status, "season": per,
                            "texture_class_id": int(tc), "texture_name": tname,
                            "population": pop_name, "model": mname,
                            "n_base_tex": n_tex_base, "n_obs": res["n_obs"],
                            "wilt_rejection_pct": (n_rej / n_tex_base * 100.0) if n_tex_base > 0 else np.nan,
                            "bias": res["bias"], "rmse": res["rmse"],
                            "r_ol": res["r_ol"], "r_anom": res["r_anom"],
                            "std_anom_ratio": res["std_anom_ratio"],
                        })

        print(f"[OK] Year {year} completed in {time.time() - ty:.1f}s")

    pd.DataFrame(seasonal_rows).to_csv(os.path.join(out_dir, "blocA_seasonal_metrics_all_methods.csv"), index=False)
    pd.DataFrame(jja_wilt_rows).to_csv(os.path.join(out_dir, "blocA_jja_wilting_selection_v2.csv"), index=False)
    pd.DataFrame(pixel_dist_rows).to_csv(os.path.join(out_dir, "blocA_pixel_temporal_distribution.csv"), index=False)
    pd.DataFrame(ampm_rows).to_csv(os.path.join(out_dir, "blocA_am_pm_seasonal_metrics.csv"), index=False)
    pd.DataFrame(gap_rows).to_csv(os.path.join(out_dir, "blocA_smap_gap_jja_effect.csv"), index=False)
    pd.DataFrame(shap_rows).to_csv(os.path.join(out_dir, "blocA_shap_context_rep_seasonal.csv"), index=False)
    pd.DataFrame(wilt_dist_rows).to_csv(os.path.join(out_dir, "blocA_stratified_wilt_distance.csv"), index=False)
    pd.DataFrame(tex_strat_rows).to_csv(os.path.join(out_dir, "blocA_stratified_texture.csv"), index=False)
    print(f"[DONE] Phase 6 Bloc A completed cleanly in {time.time() - t0:.1f}s. Outputs in {out_dir}")


if __name__ == "__main__":
    main()
