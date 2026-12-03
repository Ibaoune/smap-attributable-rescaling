#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/35_phase6_blocE_filter_calibration.py

Phase 6 — Bloc E: EnKF filter calibration diagnostics from existing 2019 innovation files.
Post hoc, non-decisional. Decision 16 verdict unchanged.
Reproduces seasonal and annual Innov_norm_std (< 1e-6) against committed Decision 16 CSVs
before producing implied observation error sigma_obs_impl = sqrt(var(innov) - mean(forecast_var))
over the land domain and the 3 Bouregreg basins, and pixel-level undefined counts.
"""

import os
import glob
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


def read_prescribed_sigma_obs(pert_path):
    """Parse prescribed observation std from NoahMP_Morocco/data/pert_package/smap_pertattribs.txt."""
    with open(pert_path, "r", encoding="utf-8") as f:
        lines = [ln.strip() for ln in f if ln.strip() and not ln.strip().startswith("#")]
    for idx, ln in enumerate(lines):
        if "SMAP" in ln and idx + 1 < len(lines):
            parts = lines[idx + 1].split()
            return float(parts[1])
    raise ValueError(f"Could not parse SMAP sigma_obs from {pert_path}")


def main():
    with open(CFG_PATH, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    out_dir = os.path.join(WORKSPACE, cfg["paths"]["reports_phase6"])
    os.makedirs(out_dir, exist_ok=True)

    scripts_dir = os.path.join(WORKSPACE, "scripts")
    ed16 = load_module("evaluate_decision16", os.path.join(scripts_dir, "12_evaluate_decision16.py"))
    bw22 = load_module("applied_water_bouregreg", os.path.join(scripts_dir, "22_applied_water_bouregreg_and_components.py"))

    p1_dir = cfg["paths"]["p1_dir"]
    domain_file = os.path.join(p1_dir, cfg["paths"]["lis_input_nc"])
    pert_file = os.path.join(p1_dir, cfg["paths"]["smap_pertattribs_txt"])
    sigma_obs_prescribed = read_prescribed_sigma_obs(pert_file)
    print(f"[INFO] Prescribed sigma_obs read from {pert_file}: {sigma_obs_prescribed}")

    be = cfg["blocE"]
    da_runs = list(be["da_runs"])
    stations = list(be["stations"])
    tol = float(cfg["assertions"]["default_atol"])
    undef_thr = float(cfg["constants"]["undef_threshold"])
    min_px_n = int(be["min_obs_pixel_var"])

    season_map = {}
    for sname, mlist in cfg["seasons"].items():
        for m in mlist:
            season_map[int(m)] = sname
    seasons_order = list(cfg["seasons"].keys())
    periods_order = seasons_order + ["Annuel_2019"]

    ref_ann_csv = os.path.join(WORKSPACE, be["ref_innov_annual_csv"])
    ref_sea_csv = os.path.join(WORKSPACE, be["ref_innov_seasonal_csv"])
    df_ref_ann = pd.read_csv(ref_ann_csv)
    df_ref_sea = pd.read_csv(ref_sea_csv)

    land_mask = ed16.load_domain_mask(domain_file)
    n_land = int(land_mask.sum())
    zone_weights = bw22.load_zone_weights_on_land(land_mask)
    basin_bool = {sid: (zone_weights[sid] > 0.0) for sid in stations}
    zones_all = ["Domain"] + stations

    exp_dirs = {
        "DA_nocdf": os.path.join(WORKSPACE, "experiments/da_v2/DA_nocdf_2019"),
        "DA_cdftrain": os.path.join(WORKSPACE, "experiments/da_v2/DA_cdftrain_2019"),
        "DA_v2": os.path.join(WORKSPACE, "experiments/da_v2/DA_v2_2019"),
    }

    repro_rows = []
    cal_rows = []
    px_rows = []
    all_repro_pass = True

    for run_name in da_runs:
        edir = exp_dirs[run_name]
        pattern = os.path.join(edir, "output/**/EnKF/**/*_innov*.nc")
        innov_files = sorted(glob.glob(pattern, recursive=True))
        assert len(innov_files) > 0, f"No *_innov*.nc files found in {edir}"
        print(f"[INFO] {run_name}: processing {len(innov_files)} innovation files...")

        # Per-pixel accumulators by period (seasons + Annuel_2019)
        px_n = {p: np.zeros(n_land, dtype=np.int64) for p in periods_order}
        px_sum_inv = {p: np.zeros(n_land, dtype=np.float64) for p in periods_order}
        px_sum2_inv = {p: np.zeros(n_land, dtype=np.float64) for p in periods_order}
        px_sum_fvar = {p: np.zeros(n_land, dtype=np.float64) for p in periods_order}
        px_sum_ninv = {p: np.zeros(n_land, dtype=np.float64) for p in periods_order}
        px_sum2_ninv = {p: np.zeros(n_land, dtype=np.float64) for p in periods_order}

        # Exact pooled arrays for domain (and basins) to match np.std(..., ddof=1) without catastrophic cancellation
        dom_inv = {p: [] for p in periods_order}
        dom_ninv = {p: [] for p in periods_order}
        dom_fvar = {p: [] for p in periods_order}

        bas_inv = {(sid, p): [] for sid in stations for p in periods_order}
        bas_ninv = {(sid, p): [] for sid in stations for p in periods_order}
        bas_fvar = {(sid, p): [] for sid in stations for p in periods_order}
        bas_w = {(sid, p): [] for sid in stations for p in periods_order}

        for fpath in innov_files:
            dt = ed16.parse_cycle_datetime(fpath)
            sea = season_map[dt.month]
            with nc.Dataset(fpath, "r") as ds:
                arr_inv = ds.variables["innov_01"][:]
                arr_ninv = ds.variables["ninnov_01"][:]
                arr_fvar = ds.variables["forecast_sigma_01"][:]
                if arr_inv.ndim == 3:
                    arr_inv = arr_inv[0]
                if arr_ninv.ndim == 3:
                    arr_ninv = arr_ninv[0]
                if arr_fvar.ndim == 3:
                    arr_fvar = arr_fvar[0]

                v_inv = np.asarray(arr_inv[land_mask], dtype=np.float64)
                v_ninv = np.asarray(arr_ninv[land_mask], dtype=np.float64)
                v_fvar = np.asarray(arr_fvar[land_mask], dtype=np.float64)

            val = (v_inv > undef_thr) & (v_ninv > undef_thr) & (v_fvar > undef_thr)
            if not np.any(val):
                continue

            vi = v_inv[val]
            vn = v_ninv[val]
            vf = v_fvar[val]

            for p in (sea, "Annuel_2019"):
                px_n[p][val] += 1
                px_sum_inv[p][val] += vi
                px_sum2_inv[p][val] += vi * vi
                px_sum_fvar[p][val] += vf
                px_sum_ninv[p][val] += vn
                px_sum2_ninv[p][val] += vn * vn

                dom_inv[p].append(vi)
                dom_ninv[p].append(vn)
                dom_fvar[p].append(vf)

                for sid in stations:
                    mb = val & basin_bool[sid]
                    if np.any(mb):
                        bas_inv[(sid, p)].append(v_inv[mb])
                        bas_ninv[(sid, p)].append(v_ninv[mb])
                        bas_fvar[(sid, p)].append(v_fvar[mb])
                        bas_w[(sid, p)].append(zone_weights[sid][mb])

        # Check assertions against phase4_decision16_fig_f15_innovations.csv and phase4_decision16_innovations.csv
        for p in periods_order:
            arr_i = np.concatenate(dom_inv[p]) if dom_inv[p] else np.array([], dtype=np.float64)
            arr_n = np.concatenate(dom_ninv[p]) if dom_ninv[p] else np.array([], dtype=np.float64)
            arr_f = np.concatenate(dom_fvar[p]) if dom_fvar[p] else np.array([], dtype=np.float64)

            mean_i = float(np.mean(arr_i))
            var_i = float(np.var(arr_i, ddof=1))
            std_i = float(np.std(arr_i, ddof=1))
            std_n = float(np.std(arr_n, ddof=1))
            mean_fvar = float(np.mean(arr_f))

            # Assert against seasonal/annual F15 table
            ref_s = df_ref_sea[(df_ref_sea["Experiment"] == run_name) & (df_ref_sea["Period"] == p)].iloc[0]
            for mname, calc_v, ref_col in [
                ("Innov_mean", mean_i, "Innov_mean"),
                ("Innov_norm_std", std_n, "Innov_norm_std"),
            ]:
                ref_v = float(ref_s[ref_col])
                diff = abs(calc_v - ref_v)
                ok = diff < tol
                all_repro_pass = all_repro_pass and ok
                repro_rows.append({
                    "reference_csv": be["ref_innov_seasonal_csv"],
                    "run": run_name,
                    "period": p,
                    "metric": mname,
                    "recalculated": calc_v,
                    "reference": ref_v,
                    "abs_diff": diff,
                    "tolerance": tol,
                    "passed": ok,
                })

            if p == "Annuel_2019":
                ref_a = df_ref_ann[df_ref_ann["Experiment"] == run_name].iloc[0]
                for mname, calc_v, ref_col in [
                    ("Innov_mean", mean_i, "Innov_mean"),
                    ("Innov_std", std_i, "Innov_std"),
                    ("Innov_norm_std", std_n, "Innov_norm_std"),
                ]:
                    ref_v = float(ref_a[ref_col])
                    diff = abs(calc_v - ref_v)
                    ok = diff < tol
                    all_repro_pass = all_repro_pass and ok
                    repro_rows.append({
                        "reference_csv": be["ref_innov_annual_csv"],
                        "run": run_name,
                        "period": p,
                        "metric": mname,
                        "recalculated": calc_v,
                        "reference": ref_v,
                        "abs_diff": diff,
                        "tolerance": tol,
                        "passed": ok,
                    })

            var_diff = var_i - mean_fvar
            sig_impl = float(np.sqrt(var_diff)) if var_diff >= 0.0 else np.nan
            cal_rows.append({
                "run": run_name,
                "zone": "Domain",
                "aggregation": "pooled_unweighted",
                "period": p,
                "n_obs": int(len(arr_i)),
                "n_pixels_with_obs": int(np.sum(px_n[p] > 0)),
                "innov_mean": mean_i,
                "innov_var": var_i,
                "innov_std": std_i,
                "mean_forecast_var": mean_fvar,
                "mean_forecast_std_equiv": float(np.sqrt(mean_fvar)) if mean_fvar >= 0.0 else np.nan,
                "ninnov_std": std_n,
                "var_innov_minus_mean_fvar": var_diff,
                "sigma_obs_impl": sig_impl,
                "sigma_obs_prescribed": sigma_obs_prescribed,
                "ratio_impl_to_prescribed": (sig_impl / sigma_obs_prescribed) if np.isfinite(sig_impl) else np.nan,
                "is_sigma_impl_defined": bool(var_diff >= 0.0),
            })

            # Basins (both pooled unweighted on basin pixels and basin-weight weighted)
            for sid in stations:
                bi = np.concatenate(bas_inv[(sid, p)]) if bas_inv[(sid, p)] else np.array([], dtype=np.float64)
                bn = np.concatenate(bas_ninv[(sid, p)]) if bas_ninv[(sid, p)] else np.array([], dtype=np.float64)
                bf = np.concatenate(bas_fvar[(sid, p)]) if bas_fvar[(sid, p)] else np.array([], dtype=np.float64)
                bw = np.concatenate(bas_w[(sid, p)]) if bas_w[(sid, p)] else np.array([], dtype=np.float64)

                # Unweighted pooled over basin pixels (weight > 0)
                n_b = len(bi)
                n_px_b = int(np.sum((px_n[p] > 0) & basin_bool[sid]))
                if n_b >= min_px_n:
                    mi_b = float(np.mean(bi))
                    vi_b = float(np.var(bi, ddof=1))
                    si_b = float(np.std(bi, ddof=1))
                    sn_b = float(np.std(bn, ddof=1))
                    mf_b = float(np.mean(bf))
                    vd_b = vi_b - mf_b
                    sig_b = float(np.sqrt(vd_b)) if vd_b >= 0.0 else np.nan
                else:
                    mi_b = vi_b = si_b = sn_b = mf_b = vd_b = sig_b = np.nan

                cal_rows.append({
                    "run": run_name,
                    "zone": sid,
                    "aggregation": "pooled_unweighted",
                    "period": p,
                    "n_obs": int(n_b),
                    "n_pixels_with_obs": n_px_b,
                    "innov_mean": mi_b,
                    "innov_var": vi_b,
                    "innov_std": si_b,
                    "mean_forecast_var": mf_b,
                    "mean_forecast_std_equiv": float(np.sqrt(mf_b)) if np.isfinite(mf_b) and mf_b >= 0.0 else np.nan,
                    "ninnov_std": sn_b,
                    "var_innov_minus_mean_fvar": vd_b,
                    "sigma_obs_impl": sig_b,
                    "sigma_obs_prescribed": sigma_obs_prescribed,
                    "ratio_impl_to_prescribed": (sig_b / sigma_obs_prescribed) if np.isfinite(sig_b) else np.nan,
                    "is_sigma_impl_defined": bool(np.isfinite(vd_b) and vd_b >= 0.0),
                })

                # Weighted by weight_lis_grarea
                if n_b >= min_px_n and float(np.sum(bw)) > 0.0:
                    w_norm = bw / np.sum(bw)
                    mi_w = float(np.sum(w_norm * bi))
                    # Reliability-weighted unbiased variance: sum(w*(x-mu)^2) / (1 - sum(w^2))
                    denom_w = 1.0 - float(np.sum(w_norm * w_norm))
                    vi_w = float(np.sum(w_norm * (bi - mi_w) ** 2) / denom_w) if denom_w > 0.0 else np.nan
                    si_w = float(np.sqrt(vi_w)) if np.isfinite(vi_w) and vi_w >= 0.0 else np.nan
                    mn_w = float(np.sum(w_norm * bn))
                    vn_w = float(np.sum(w_norm * (bn - mn_w) ** 2) / denom_w) if denom_w > 0.0 else np.nan
                    sn_w = float(np.sqrt(vn_w)) if np.isfinite(vn_w) and vn_w >= 0.0 else np.nan
                    mf_w = float(np.sum(w_norm * bf))
                    vd_w = vi_w - mf_w
                    sig_w = float(np.sqrt(vd_w)) if np.isfinite(vd_w) and vd_w >= 0.0 else np.nan
                else:
                    mi_w = vi_w = si_w = sn_w = mf_w = vd_w = sig_w = np.nan

                cal_rows.append({
                    "run": run_name,
                    "zone": sid,
                    "aggregation": "weighted_lis_grarea",
                    "period": p,
                    "n_obs": int(n_b),
                    "n_pixels_with_obs": n_px_b,
                    "innov_mean": mi_w,
                    "innov_var": vi_w,
                    "innov_std": si_w,
                    "mean_forecast_var": mf_w,
                    "mean_forecast_std_equiv": float(np.sqrt(mf_w)) if np.isfinite(mf_w) and mf_w >= 0.0 else np.nan,
                    "ninnov_std": sn_w,
                    "var_innov_minus_mean_fvar": vd_w,
                    "sigma_obs_impl": sig_w,
                    "sigma_obs_prescribed": sigma_obs_prescribed,
                    "ratio_impl_to_prescribed": (sig_w / sigma_obs_prescribed) if np.isfinite(sig_w) else np.nan,
                    "is_sigma_impl_defined": bool(np.isfinite(vd_w) and vd_w >= 0.0),
                })

            # Pixel-wise variance vs mean forecast variance (undefined sigma_obs_impl audit)
            n_arr = px_n[p]
            eval_px = n_arr >= min_px_n
            mean_i_px = np.full(n_land, np.nan, dtype=np.float64)
            var_i_px = np.full(n_land, np.nan, dtype=np.float64)
            mean_f_px = np.full(n_land, np.nan, dtype=np.float64)

            n_e = n_arr[eval_px].astype(np.float64)
            s1 = px_sum_inv[p][eval_px]
            s2 = px_sum2_inv[p][eval_px]
            # Unbiased sample variance (guarded against -1e-18 rounding only for constant series)
            ss = np.maximum(s2 - (s1 * s1) / n_e, 0.0)
            var_i_px[eval_px] = ss / (n_e - 1.0)
            mean_i_px[eval_px] = s1 / n_e
            mean_f_px[eval_px] = px_sum_fvar[p][eval_px] / n_e

            for zname in zones_all:
                zmask = np.ones(n_land, dtype=bool) if zname == "Domain" else basin_bool[zname]
                n_tot_z = int(np.sum(zmask))
                n_obs_ge1 = int(np.sum(zmask & (n_arr >= 1)))
                m_ev = zmask & eval_px
                n_ev = int(np.sum(m_ev))
                if n_ev > 0:
                    diff_px = var_i_px[m_ev] - mean_f_px[m_ev]
                    undef_m = diff_px < 0.0
                    def_m = ~undef_m
                    n_undef = int(np.sum(undef_m))
                    n_def = int(np.sum(def_m))
                    pct_undef = float(n_undef / n_ev * 100.0)
                    if n_def > 0:
                        sig_def = np.sqrt(diff_px[def_m])
                        sig_med = float(np.median(sig_def))
                        sig_q25 = float(np.percentile(sig_def, 25))
                        sig_q75 = float(np.percentile(sig_def, 75))
                        sig_mean = float(np.mean(sig_def))
                    else:
                        sig_med = sig_q25 = sig_q75 = sig_mean = np.nan
                    med_var_i = float(np.median(var_i_px[m_ev]))
                    med_fvar = float(np.median(mean_f_px[m_ev]))
                    med_n_obs = float(np.median(n_arr[m_ev]))
                else:
                    n_undef = n_def = 0
                    pct_undef = sig_med = sig_q25 = sig_q75 = sig_mean = med_var_i = med_fvar = med_n_obs = np.nan

                px_rows.append({
                    "run": run_name,
                    "zone": zname,
                    "period": p,
                    "n_pixels_zone": n_tot_z,
                    "n_pixels_with_ge1_obs": n_obs_ge1,
                    "n_pixels_eval_ge2_obs": n_ev,
                    "n_pixels_defined": n_def,
                    "n_pixels_undefined_var_lt_fvar": n_undef,
                    "pct_pixels_undefined": pct_undef,
                    "median_n_obs_per_pixel": med_n_obs,
                    "median_var_innov_pixel": med_var_i,
                    "median_mean_fvar_pixel": med_fvar,
                    "sigma_obs_impl_defined_median": sig_med,
                    "sigma_obs_impl_defined_q25": sig_q25,
                    "sigma_obs_impl_defined_q75": sig_q75,
                    "sigma_obs_impl_defined_mean": sig_mean,
                    "sigma_obs_prescribed": sigma_obs_prescribed,
                })

    df_repro = pd.DataFrame(repro_rows)
    df_repro.to_csv(os.path.join(out_dir, "blocE_reproduction_check.csv"), index=False)
    max_diff = float(df_repro["abs_diff"].max())
    assert all_repro_pass, f"[ASSERT FAIL] Bloc E reproduction failed (max_diff={max_diff:.3e})"
    print(f"[ASSERT OK] Bloc E reproduction passed (< {tol:.0e}): max_diff={max_diff:.3e} across {len(df_repro)} checks.")

    pd.DataFrame(cal_rows).to_csv(os.path.join(out_dir, "blocE_filter_calibration_domain_basins.csv"), index=False)
    pd.DataFrame(px_rows).to_csv(os.path.join(out_dir, "blocE_pixel_undefined_sigma_summary.csv"), index=False)
    print(f"[DONE] Phase 6 Bloc E completed cleanly. Outputs in {out_dir}")


if __name__ == "__main__":
    main()
