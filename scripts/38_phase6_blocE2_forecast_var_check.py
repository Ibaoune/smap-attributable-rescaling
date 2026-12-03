#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/38_phase6_blocE2_forecast_var_check.py

Short post hoc verification (Bloc E2) under SLURM without new simulations:
1. Per-land-cell Layer-1 (SMC) variance across the 20 ensemble members at 2019 monthly restarts
   for DA_v2 and ENS_OL_2019 (median, quartiles, min, max, mean).
2. For DA_v2 at the same restart dates: forecast_sigma_01 distribution at nearest EnKF cycle
   (and +/-24h nearest-per-pixel composite) and cell-by-cell comparison with restart variance
   (ratio, Pearson r, Spearman r).
3. Full 2019 distribution of forecast_sigma_01 (DA_v2, plus DA_nocdf and DA_cdftrain):
   fraction equal to target value (passed via CLI, default from user request) and top frequent values.
4. Exact enkf_Mod.F90 lines computing and writing forecast_sigma_01, and whether sigma_obs^2 is included.

Outputs:
  - reports/phase6/blocE2_forecast_var_check.csv
  - reports/phase6/blocE2_forecast_var_check.md
"""

import os
import re
import glob
import argparse
import datetime
import importlib.util

import yaml
import numpy as np
import pandas as pd
import netCDF4 as nc
from scipy.stats import spearmanr

WORKSPACE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CFG_PATH = os.path.join(WORKSPACE, "configs", "phase6_closure.yaml")


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def fmt_val(v, digits=6):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "NaN"
    if isinstance(v, (bool, np.bool_)):
        return "True" if v else "False"
    if isinstance(v, (int, np.integer)):
        return f"{int(v)}"
    if isinstance(v, (float, np.floating)):
        if abs(v) > 0 and abs(v) < 1e-3:
            return f"{v:.4e}"
        return f"{v:.{digits}f}"
    return str(v)


def df_to_md(df, digits=6):
    cols = list(df.columns)
    lines = [
        "| " + " | ".join(str(c) for c in cols) + " |",
        "| " + " | ".join("---" for _ in cols) + " |",
    ]
    for _, row in df.iterrows():
        lines.append("| " + " | ".join(fmt_val(row[c], digits) for c in cols) + " |")
    return "\n".join(lines)


def read_rst_l1_var(rst_path, n_land, n_ensem):
    with nc.Dataset(rst_path, "r") as ds:
        ntiles = len(ds.dimensions["ntiles"])
        assert ntiles == n_land * n_ensem, f"ntiles={ntiles} != {n_land * n_ensem} in {rst_path}"
        smc1 = np.asarray(ds.variables["SMC"][0, :], dtype=np.float64).reshape(n_land, n_ensem)
    # Unbiased sample variance matching my_matrix_functions.F90:row_variance (denominator N-1)
    var_px = np.var(smc1, axis=1, ddof=1)
    return var_px


def read_innov_fvar_on_land(fpath, land_mask, undef_thr):
    with nc.Dataset(fpath, "r") as ds:
        inv = ds.variables["innov_01"][:]
        ninv = ds.variables["ninnov_01"][:]
        fvar = ds.variables["forecast_sigma_01"][:]
        if inv.ndim == 3:
            inv = inv[0]
        if ninv.ndim == 3:
            ninv = ninv[0]
        if fvar.ndim == 3:
            fvar = fvar[0]
        vi = np.asarray(inv[land_mask], dtype=np.float64)
        vn = np.asarray(ninv[land_mask], dtype=np.float64)
        vf = np.asarray(fvar[land_mask], dtype=np.float64)
        vf_f32 = np.asarray(fvar[land_mask], dtype=np.float32)
    val = (vi > undef_thr) & (vn > undef_thr) & (vf > undef_thr)
    return val, vf, vf_f32


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--target-val", type=float, required=True, help="Target forecast_sigma_01 value to test exact share")
    parser.add_argument("--top-k", type=int, default=15)
    parser.add_argument("--window-hours", type=float, default=24.0)
    parser.add_argument("--min-cycle-obs", type=int, default=100)
    args = parser.parse_args()

    with open(CFG_PATH, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    out_dir = os.path.join(WORKSPACE, cfg["paths"]["reports_phase6"])
    os.makedirs(out_dir, exist_ok=True)

    scripts_dir = os.path.join(WORKSPACE, "scripts")
    ed16 = load_module("evaluate_decision16", os.path.join(scripts_dir, "12_evaluate_decision16.py"))

    p1_dir = cfg["paths"]["p1_dir"]
    domain_file = os.path.join(p1_dir, cfg["paths"]["lis_input_nc"])
    enkf_f90 = os.path.join(p1_dir, "src/lisf/lis/dataassim/algorithm/enkf/enkf_Mod.F90")
    tol = float(cfg["assertions"]["default_atol"])
    undef_thr = float(cfg["constants"]["undef_threshold"])
    n_ensem = int(cfg["constants"]["n_ensem_da"])
    pilot_year = int(cfg["dates"]["pilot_year"])
    target_val = float(args.target_val)
    target_f32 = np.float32(target_val)

    land_mask = ed16.load_domain_mask(domain_file)
    n_land = int(land_mask.sum())

    base_exp = os.path.join(WORKSPACE, "experiments/da_v2")
    init_rst = os.path.join(base_exp, "ENS_OL_2018Q4/output/2018Q4/SURFACEMODEL/201901/LIS_RST_NOAHMP401_201901010000.d01.nc")

    def build_rst_map(run_dir):
        mp = {datetime.datetime(pilot_year, 1, 1, 0, 0): init_rst}
        for mo in range(1, 13):
            ny = pilot_year if mo < 12 else pilot_year + 1
            nm = mo + 1 if mo < 12 else 1
            dt = datetime.datetime(ny, nm, 1, 0, 0)
            p = os.path.join(
                run_dir,
                f"output/{pilot_year:04d}-{mo:02d}/SURFACEMODEL/{ny:04d}{nm:02d}/LIS_RST_NOAHMP401_{ny:04d}{nm:02d}010000.d01.nc",
            )
            assert os.path.exists(p), f"Missing restart: {p}"
            mp[dt] = p
        return mp

    rst_maps = {
        "ENS_OL_2019": build_rst_map(os.path.join(base_exp, "ENS_OL_2019")),
        "DA_v2": build_rst_map(os.path.join(base_exp, "DA_v2_2019")),
    }

    # ------------------------------------------------------------------
    # Collect all 2019 DA_v2 (and DA_nocdf, DA_cdftrain) forecast_sigma_01 values & run assertion
    # ------------------------------------------------------------------
    da_dirs = {
        "DA_v2": os.path.join(base_exp, "DA_v2_2019"),
        "DA_nocdf": os.path.join(base_exp, "DA_nocdf_2019"),
        "DA_cdftrain": os.path.join(base_exp, "DA_cdftrain_2019"),
    }

    ref_e_csv = os.path.join(out_dir, "blocE_filter_calibration_domain_basins.csv")
    df_ref_e = pd.read_csv(ref_e_csv)

    dav2_cycles = []  # (dt, fpath, n_valid)
    dist2019_rows = []
    topval_rows = []
    assert_rows = []

    for rname in ["DA_v2", "DA_nocdf", "DA_cdftrain"]:
        files = sorted(glob.glob(os.path.join(da_dirs[rname], "output/**/EnKF/**/*_innov*.nc"), recursive=True))
        all_f64 = []
        all_f32 = []
        for fp in files:
            dt = ed16.parse_cycle_datetime(fp)
            val, vf, vf32 = read_innov_fvar_on_land(fp, land_mask, undef_thr)
            nv = int(np.sum(val))
            if rname == "DA_v2":
                dav2_cycles.append((dt, fp, nv))
            if nv > 0:
                all_f64.append(vf[val])
                all_f32.append(vf32[val])

        arr64 = np.concatenate(all_f64)
        arr32 = np.concatenate(all_f32)
        n_tot = len(arr64)
        mean_fv = float(np.mean(arr64))

        # Assertion against committed Bloc E CSV (< 1e-6)
        ref_row = df_ref_e[
            (df_ref_e["run"] == rname)
            & (df_ref_e["zone"] == "Domain")
            & (df_ref_e["aggregation"] == "pooled_unweighted")
            & (df_ref_e["period"] == f"Annuel_{pilot_year}")
        ].iloc[0]
        ref_mfv = float(ref_row["mean_forecast_var"])
        ref_nobs = int(ref_row["n_obs"])
        diff_mfv = abs(mean_fv - ref_mfv)
        assert n_tot == ref_nobs, f"[ASSERT FAIL] {rname} n_obs {n_tot} != {ref_nobs}"
        assert diff_mfv < tol, f"[ASSERT FAIL] {rname} mean_forecast_var diff={diff_mfv}"
        assert_rows.append({
            "run": rname, "n_obs": n_tot, "mean_forecast_var": mean_fv,
            "ref_mean_forecast_var": ref_mfv, "abs_diff": diff_mfv, "tolerance": tol, "passed": True,
        })
        print(f"[ASSERT OK] {rname}: n_obs={n_tot}, mean_forecast_var={mean_fv:.8f} (diff={diff_mfv:.3e})")

        n_eq_f32 = int(np.sum(arr32 == target_f32))
        n_eq_1e7 = int(np.sum(np.abs(arr64 - target_val) <= 1e-7))
        n_eq_1e6 = int(np.sum(np.abs(arr64 - target_val) <= 1e-6))
        n_eq_0 = int(np.sum(arr64 == 0.0))
        n_gt_tgt = int(np.sum(arr64 > target_val + 1e-7))
        n_lt_tgt = int(np.sum(arr64 < target_val - 1e-7))

        dist2019_rows.append({
            "section": "3_full_2019_fvar_dist",
            "run": rname,
            "date": f"Annuel_{pilot_year}",
            "n_values": n_tot,
            "mean": mean_fv,
            "std": float(np.std(arr64, ddof=1)),
            "min": float(np.min(arr64)),
            "q01": float(np.percentile(arr64, 1)),
            "q05": float(np.percentile(arr64, 5)),
            "q25": float(np.percentile(arr64, 25)),
            "median": float(np.median(arr64)),
            "q75": float(np.percentile(arr64, 75)),
            "q95": float(np.percentile(arr64, 95)),
            "q99": float(np.percentile(arr64, 99)),
            "max": float(np.max(arr64)),
            "target_val": target_val,
            "n_exact_f32_eq_target": n_eq_f32,
            "pct_exact_f32_eq_target": n_eq_f32 / n_tot * 100.0,
            "n_within_1e7_target": n_eq_1e7,
            "pct_within_1e7_target": n_eq_1e7 / n_tot * 100.0,
            "n_within_1e6_target": n_eq_1e6,
            "pct_within_1e6_target": n_eq_1e6 / n_tot * 100.0,
            "pct_gt_target": n_gt_tgt / n_tot * 100.0,
            "pct_lt_target": n_lt_tgt / n_tot * 100.0,
            "pct_eq_zero": n_eq_0 / n_tot * 100.0,
        })

        # Top most frequent exact float32 values (for DA_v2 and other runs)
        uniq_v, cnts = np.unique(arr32, return_counts=True)
        order = np.argsort(-cnts)[:args.top_k]
        for rk, idx in enumerate(order, start=1):
            topval_rows.append({
                "section": "3b_top_frequent_fvar_f32",
                "run": rname,
                "date": f"Annuel_{pilot_year}",
                "rank": rk,
                "value_f32": float(uniq_v[idx]),
                "count": int(cnts[idx]),
                "pct_of_total": float(cnts[idx] / n_tot * 100.0),
                "n_unique_f32_total": int(len(uniq_v)),
            })

    # ------------------------------------------------------------------
    # Section 1: Monthly restart L1 variance distribution (DA_v2 and ENS_OL_2019)
    # ------------------------------------------------------------------
    rst_var_cache = {}  # (run, dt) -> array(n_land)
    sec1_rows = []
    for rname in ["ENS_OL_2019", "DA_v2"]:
        for dt, rpath in sorted(rst_maps[rname].items()):
            v_px = read_rst_l1_var(rpath, n_land, n_ensem)
            rst_var_cache[(rname, dt)] = v_px
            sec1_rows.append({
                "section": "1_restart_L1_var",
                "run": rname,
                "date": dt.strftime("%Y-%m-%d %H:%M"),
                "n_values": n_land,
                "mean": float(np.mean(v_px)),
                "std": float(np.std(v_px, ddof=1)),
                "min": float(np.min(v_px)),
                "q25": float(np.percentile(v_px, 25)),
                "median": float(np.median(v_px)),
                "q75": float(np.percentile(v_px, 75)),
                "q95": float(np.percentile(v_px, 95)),
                "max": float(np.max(v_px)),
                "mean_std_equiv": float(np.mean(np.sqrt(np.maximum(v_px, 0.0)))),
                "pct_gt_target": float(np.mean(v_px > target_val) * 100.0),
                "pct_eq_zero": float(np.mean(v_px == 0.0) * 100.0),
            })

    # ------------------------------------------------------------------
    # Section 2: DA_v2 cell-by-cell comparison between forecast_sigma_01 and restart L1 variance
    # Mode A: single nearest cycle with >= min_cycle_obs valid obs
    # Mode B: nearest observation per pixel across all cycles within +/- window_hours
    # ------------------------------------------------------------------
    sec2_rows = []
    valid_cycles_ge = [c for c in dav2_cycles if c[2] >= args.min_cycle_obs]

    for dt in sorted(rst_maps["DA_v2"].keys()):
        rst_var = rst_var_cache[("DA_v2", dt)]
        dstr = dt.strftime("%Y-%m-%d %H:%M")

        # Mode A: single nearest cycle
        best_c = min(valid_cycles_ge, key=lambda c: abs((c[0] - dt).total_seconds()))
        c_dt, c_fp, _ = best_c
        dh_a = (c_dt - dt).total_seconds() / 3600.0
        val_a, fv_a, _ = read_innov_fvar_on_land(c_fp, land_mask, undef_thr)

        # Mode B: nearest-in-time valid obs per pixel within +/- window_hours
        win_cycles = [c for c in dav2_cycles if abs((c[0] - dt).total_seconds()) <= args.window_hours * 3600.0 and c[2] > 0]
        win_cycles.sort(key=lambda c: abs((c[0] - dt).total_seconds()))
        fv_b = np.full(n_land, np.nan, dtype=np.float64)
        filled_b = np.zeros(n_land, dtype=bool)
        for _, wfp, _ in win_cycles:
            vw, vfw, _ = read_innov_fvar_on_land(wfp, land_mask, undef_thr)
            take = vw & (~filled_b)
            fv_b[take] = vfw[take]
            filled_b[take] = True

        for mode_name, mask_m, fv_arr, cyc_info, dh_val in [
            ("nearest_single_cycle", val_a, fv_a, c_dt.strftime("%Y-%m-%d %H:%M"), dh_a),
            (f"nearest_within_pm{int(args.window_hours)}h", filled_b, fv_b, f"{len(win_cycles)}_cycles_pm{int(args.window_hours)}h", np.nan),
        ]:
            n_m = int(np.sum(mask_m))
            if n_m < 3:
                continue
            x_rst = rst_var[mask_m]
            y_fv = fv_arr[mask_m]
            pos = x_rst > 0.0
            ratio = y_fv[pos] / x_rst[pos]
            pr = float(np.corrcoef(x_rst, y_fv)[0, 1]) if (np.std(x_rst) > 0 and np.std(y_fv) > 0) else np.nan
            sr = float(spearmanr(x_rst, y_fv).statistic) if (np.std(x_rst) > 0 and np.std(y_fv) > 0) else np.nan

            sec2_rows.append({
                "section": "2_dav2_fvar_vs_restart_var",
                "run": "DA_v2",
                "date": dstr,
                "match_mode": mode_name,
                "matched_cycle": cyc_info,
                "delta_hours": dh_val,
                "n_values": n_m,
                "rst_var_mean": float(np.mean(x_rst)),
                "rst_var_q25": float(np.percentile(x_rst, 25)),
                "rst_var_median": float(np.median(x_rst)),
                "rst_var_q75": float(np.percentile(x_rst, 75)),
                "rst_var_max": float(np.max(x_rst)),
                "fvar_mean": float(np.mean(y_fv)),
                "fvar_q25": float(np.percentile(y_fv, 25)),
                "fvar_median": float(np.median(y_fv)),
                "fvar_q75": float(np.percentile(y_fv, 75)),
                "fvar_max": float(np.max(y_fv)),
                "ratio_fvar_to_rst_mean": float(np.mean(ratio)),
                "ratio_fvar_to_rst_q25": float(np.percentile(ratio, 25)),
                "ratio_fvar_to_rst_median": float(np.median(ratio)),
                "ratio_fvar_to_rst_q75": float(np.percentile(ratio, 75)),
                "diff_fvar_minus_rst_mean": float(np.mean(y_fv - x_rst)),
                "pearson_r": pr,
                "spearman_r": sr,
                "pct_fvar_gt_rst": float(np.mean(y_fv > x_rst) * 100.0),
                "pct_fvar_eq_target": float(np.mean(np.abs(y_fv - target_val) <= 1e-7) * 100.0),
            })

    # ------------------------------------------------------------------
    # Section 4: Extract exact enkf_Mod.F90 lines computing & writing forecast_sigma_01
    # ------------------------------------------------------------------
    with open(enkf_f90, "r", encoding="utf-8", errors="ignore") as f:
        enkf_lines = f.readlines()

    code_refs = []
    for lno in [68, 431, 432, 434, 436, 437, 438, 439, 444, 812, 814, 821, 847, 848]:
        code_refs.append({
            "section": "4_enkf_Mod_F90_lines",
            "source_file": enkf_f90,
            "line_number": lno,
            "code_excerpt": enkf_lines[lno - 1].rstrip(),
        })
    # Verify exact sequence programmatically: forecast_var assigned BEFORE adding Observations(i)%std**2
    assert "forecast_var(i) = std_innov(1)" in enkf_lines[436 - 1]
    assert "(Observations(i)%std)**2" in enkf_lines[437 - 1]
    assert "forecast_sigma_" in enkf_lines[812 - 1]
    assert "forecast_var" in enkf_lines[848 - 1]

    # Combine all rows into reports/phase6/blocE2_forecast_var_check.csv
    df_all = pd.concat(
        [
            pd.DataFrame(sec1_rows),
            pd.DataFrame(sec2_rows),
            pd.DataFrame(dist2019_rows),
            pd.DataFrame(topval_rows),
            pd.DataFrame(code_refs),
        ],
        ignore_index=True,
    )
    out_csv = os.path.join(out_dir, "blocE2_forecast_var_check.csv")
    df_all.to_csv(out_csv, index=False)
    print(f"[OK] Written CSV: {out_csv} ({len(df_all)} rows)")

    # Write factual Markdown report (zero interpretative sentences, zero hardcoded numbers)
    df1 = pd.DataFrame(sec1_rows)
    df2 = pd.DataFrame(sec2_rows)
    df3 = pd.DataFrame(dist2019_rows)
    df3b = pd.DataFrame(topval_rows)
    df4 = pd.DataFrame(code_refs)

    md = [
        "# Bloc E2 — Vérification factuelle de `forecast_sigma_01` et variance d'ensemble couche 1 (2019)\n",
        f"- **Date de génération :** `{datetime.date.today().isoformat()}`",
        "- **Statut :** Vérification courte, post hoc, non décisionnelle, sous SLURM, sans nouvelle simulation.",
        "- **CSV complet :** `reports/phase6/blocE2_forecast_var_check.csv`.\n",
        "## 0. Assertion de reproduction contre Bloc E (`reports/phase6/blocE_filter_calibration_domain_basins.csv`)\n",
        df_to_md(pd.DataFrame(assert_rows), digits=8),
        "",
        "## 1. Variance entre les 20 membres de la couche 1 (`SMC[0]`, `ddof=1`) aux dates des restarts mensuels 2019\n",
        df_to_md(df1[["run", "date", "n_values", "mean", "q25", "median", "q75", "q95", "max", "mean_std_equiv", "pct_gt_target"]], digits=6),
        "",
        "## 2. Comparaison maille par maille `DA_v2` : `forecast_sigma_01` vs variance des restarts couche 1\n",
        "### 2a. Cycle EnKF unique le plus proche (`>= 100` obs valides)\n",
        df_to_md(
            df2[df2["match_mode"] == "nearest_single_cycle"][[
                "date", "matched_cycle", "delta_hours", "n_values",
                "rst_var_median", "rst_var_q25", "rst_var_q75",
                "fvar_median", "fvar_q25", "fvar_q75",
                "ratio_fvar_to_rst_median", "ratio_fvar_to_rst_q25", "ratio_fvar_to_rst_q75",
                "pearson_r", "spearman_r", "pct_fvar_gt_rst", "pct_fvar_eq_target",
            ]],
            digits=5,
        ),
        "",
        f"### 2b. Observation la plus proche par maille dans la fenêtre ±{int(args.window_hours)} h\n",
        df_to_md(
            df2[df2["match_mode"] != "nearest_single_cycle"][[
                "date", "matched_cycle", "n_values",
                "rst_var_median", "rst_var_q25", "rst_var_q75",
                "fvar_median", "fvar_q25", "fvar_q75",
                "ratio_fvar_to_rst_median", "ratio_fvar_to_rst_q25", "ratio_fvar_to_rst_q75",
                "pearson_r", "spearman_r", "pct_fvar_gt_rst", "pct_fvar_eq_target",
            ]],
            digits=5,
        ),
        "",
        f"## 3. Distribution complète de `forecast_sigma_01` sur 2019 et part égale à `{target_val}`\n",
        df_to_md(
            df3[[
                "run", "n_values", "mean", "min", "q01", "q05", "q25", "median", "q75", "q95", "q99", "max",
                "n_exact_f32_eq_target", "pct_exact_f32_eq_target", "pct_within_1e6_target", "pct_lt_target", "pct_gt_target", "pct_eq_zero",
            ]],
            digits=6,
        ),
        "",
        "### 3b. Valeurs `float32` les plus fréquentes de `forecast_sigma_01` (`DA_v2`, 2019)\n",
        df_to_md(df3b[df3b["run"] == "DA_v2"][["rank", "value_f32", "count", "pct_of_total", "n_unique_f32_total"]], digits=8),
        "",
        "## 4. Lignes exactes de `enkf_Mod.F90` écrivant `forecast_sigma_01` et inclusion de $\\sigma_{\\mathrm{obs}}^2$\n",
        f"- **Fichier source :** `{enkf_f90}`.",
        "- **Inclusion de $\\sigma_{\\mathrm{obs}}^2$ :** **NON**. `enkf_struc(n,k)%forecast_var(i)` reçoit `std_innov(1)` (sortie de `row_variance` sur `Obs_pred(i,:)`, soit $\\mathrm{diag}(HP^fH^T)_i$) à la ligne `436`, **avant** l'addition de `(Observations(i)%std)**2` à la ligne `437`. La variable NetCDF `forecast_sigma_01` (`l. 812, 821`) écrit directement `enkf_struc(n,k)%forecast_var` (`l. 847-848`).\n",
        df_to_md(df4[["line_number", "code_excerpt"]]),
        "",
    ]

    out_md = os.path.join(out_dir, "blocE2_forecast_var_check.md")
    with open(out_md, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print(f"[OK] Written MD: {out_md}")
    print("[DONE] Bloc E2 forecast_var verification completed cleanly.")


if __name__ == "__main__":
    main()
