#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/34_phase6_blocB_bouregreg_increments.py

Phase 6 — Bloc B: Origin of positive increments on the 3 Bouregreg catchments (2019).
Post hoc, non-decisional. Decision 16 verdict unchanged.
Cautious framing:
  - Positive increments do not prove a wet SMAP error.
  - W_app = R_DA - R_ENS_OL is an indirect estimate assuming identical non-closure across runs.
  - MSWEP is not an independent ground truth.

All thresholds, dates, tolerances, and paths are read from configs/phase6_closure.yaml
and existing repository/P1 files. Figure axis limits are computed dynamically from data.
"""

import os
import glob
import math
import calendar
import importlib.util

import yaml
import numpy as np
import pandas as pd
import netCDF4 as nc
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

WORKSPACE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CFG_PATH = os.path.join(WORKSPACE, "configs", "phase6_closure.yaml")

# SMAP SPL3SMP_E surface_flag bit definitions (standard NASA ATBD / HDF5 metadata)
SURFACE_FLAG_BITS = {
    0: "static_water",
    1: "radar_water",
    2: "coastal_proximity",
    3: "urban_area",
    4: "precipitation",
    5: "snow_or_ice",
    6: "permanent_snow_or_ice",
    7: "frozen_ground_model",
    8: "frozen_ground_radar",
    9: "mountainous_terrain",
    10: "dense_vegetation",
    11: "nadir_or_rfi_reserved",
}


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def haversine_km(lat1, lon1, lat2, lon2):
    r_earth = 6371.0
    p1 = np.radians(lat1)
    p2 = np.radians(lat2)
    dp = np.radians(lat2 - lat1)
    dl = np.radians(lon2 - lon1)
    a = np.sin(dp / 2.0) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2.0) ** 2
    return 2.0 * r_earth * np.arcsin(np.sqrt(np.clip(a, 0.0, 1.0)))


def weighted_mean(vals, weights):
    ok = np.isfinite(vals) & np.isfinite(weights) & (weights > 0)
    if not np.any(ok):
        return np.nan
    w = weights[ok]
    return float(np.sum(w * vals[ok]) / np.sum(w))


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


def build_figures(df_budget_delta, df_budget_raw, df_sm, df_enkf, df_precip, st_meta, fig_dir, pad_frac, dpi):
    os.makedirs(fig_dir, exist_ok=True)
    stations = ["b_l_chafia", "b_s_jabeur", "b_a_loudah"]
    run_labels = {
        "OL_p1": "OL (P1)",
        "ENS_OL_2019": "ENS_OL",
        "DA_nocdf": "DA-NoCDF",
        "DA_cdftrain": "DA-CDF-tr",
        "DA_v2": "DA-V2",
    }
    runs_order = ["OL_p1", "ENS_OL_2019", "DA_nocdf", "DA_cdftrain", "DA_v2"]

    # ------------------------------------------------------------------
    # Figure B1: Annual water budget stacked by component (top: absolute; bottom: delta vs ENS_OL)
    # ------------------------------------------------------------------
    fig, axes = plt.subplots(2, 3, figsize=(15.5, 9.2), sharex=True)
    comp_cols = [
        ("ET_mm", "ET", "#2b83ba"),
        ("Qs_mm", "Surface runoff (Qs)", "#abdda4"),
        ("Qsb_mm", "Subsurface runoff (Qsb)", "#1a9641"),
        ("dS_L1_mm", "dS Layer 1 (0-10 cm)", "#fdae61"),
        ("dS_L2_mm", "dS Layer 2 (10-40 cm)", "#f46d43"),
        ("dS_L3_mm", "dS Layer 3 (40-100 cm)", "#d7191c"),
        ("dS_L4_mm", "dS Layer 4 (100-200 cm)", "#8c510a"),
        ("dS_wa_mm", "dS Aquifer (WA)", "#7570b3"),
    ]
    x = np.arange(len(runs_order))
    width = 0.62

    # Compute dynamic shared y-limits per row
    top_min, top_max = np.inf, -np.inf
    bot_min, bot_max = np.inf, -np.inf

    for col_i, sid in enumerate(stations):
        st_name = str(st_meta.loc[sid, "nom"])
        sub_abs = df_budget_raw[df_budget_raw["zone"] == sid].set_index("run")
        sub_del = df_budget_delta[df_budget_delta["zone"] == sid].set_index("run")

        # Top row: absolute budget components
        ax_t = axes[0, col_i]
        pos_bot = np.zeros(len(runs_order))
        neg_bot = np.zeros(len(runs_order))
        for cname, clabel, ccolor in comp_cols:
            vals = np.array([float(sub_abs.loc[r, cname]) for r in runs_order])
            v_pos = np.maximum(vals, 0.0)
            v_neg = np.minimum(vals, 0.0)
            ax_t.bar(x, v_pos, width, bottom=pos_bot, color=ccolor, edgecolor="white", linewidth=0.4,
                     label=clabel if col_i == 0 else None)
            ax_t.bar(x, v_neg, width, bottom=neg_bot, color=ccolor, edgecolor="white", linewidth=0.4)
            pos_bot += v_pos
            neg_bot += v_neg

        p_vals = np.array([float(sub_abs.loc[r, "P_mm"]) for r in runs_order])
        r_vals = np.array([float(sub_abs.loc[r, "R_mm"]) for r in runs_order])
        ax_t.axhline(float(sub_abs.loc["ENS_OL_2019", "P_mm"]), color="black", ls="--", lw=1.2,
                     label="Precipitation P (ENS_OL)" if col_i == 0 else None)
        ax_t.plot(x, r_vals, color="black", marker="D", ms=5.5, ls="none", zorder=6,
                  label="Budget residual R = dS+ET+Q-P" if col_i == 0 else None)
        ax_t.axhline(0.0, color="#555555", lw=0.7)
        ax_t.set_title(f"{st_name} ({sid})", fontsize=11, fontweight="bold")
        if col_i == 0:
            ax_t.set_ylabel("Annual water budget (mm/yr)", fontsize=10)
        ax_t.grid(axis="y", ls=":", alpha=0.5)
        ax_t.spines["top"].set_visible(False)
        ax_t.spines["right"].set_visible(False)

        top_min = min(top_min, float(np.min(neg_bot)), float(np.min(r_vals)))
        top_max = max(top_max, float(np.max(pos_bot)), float(np.max(p_vals)), float(np.max(r_vals)))

        # Bottom row: difference vs ENS_OL_2019
        ax_b = axes[1, col_i]
        pos_b = np.zeros(len(runs_order))
        neg_b = np.zeros(len(runs_order))
        for cname, clabel, ccolor in comp_cols:
            dcol = f"delta_vs_ENS_OL_{cname}"
            vals = np.array([float(sub_del.loc[r, dcol]) for r in runs_order])
            v_pos = np.maximum(vals, 0.0)
            v_neg = np.minimum(vals, 0.0)
            ax_b.bar(x, v_pos, width, bottom=pos_b, color=ccolor, edgecolor="white", linewidth=0.4)
            ax_b.bar(x, v_neg, width, bottom=neg_b, color=ccolor, edgecolor="white", linewidth=0.4)
            pos_b += v_pos
            neg_b += v_neg

        dr_vals = np.array([float(sub_del.loc[r, "delta_vs_ENS_OL_R_mm"]) for r in runs_order])
        ax_b.plot(x, dr_vals, color="black", marker="o", ms=5.5, ls="none", zorder=6,
                  label="W_app = R_run - R_ENS_OL" if col_i == 0 else None)
        ax_b.axhline(0.0, color="#333333", lw=0.9)
        ax_b.set_xticks(x)
        ax_b.set_xticklabels([run_labels[r] for r in runs_order], rotation=22, ha="right", fontsize=9)
        if col_i == 0:
            ax_b.set_ylabel("Difference vs ENS_OL_2019 (mm/yr)", fontsize=10)
        ax_b.grid(axis="y", ls=":", alpha=0.5)
        ax_b.spines["top"].set_visible(False)
        ax_b.spines["right"].set_visible(False)

        bot_min = min(bot_min, float(np.min(neg_b)), float(np.min(dr_vals)))
        bot_max = max(bot_max, float(np.max(pos_b)), float(np.max(dr_vals)))

    top_span = top_max - top_min
    bot_span = bot_max - bot_min
    for col_i in range(3):
        axes[0, col_i].set_ylim(top_min - pad_frac * top_span, top_max + pad_frac * top_span)
        axes[1, col_i].set_ylim(bot_min - pad_frac * bot_span, bot_max + pad_frac * bot_span)

    h0, l0 = axes[0, 0].get_legend_handles_labels()
    h1, l1 = axes[1, 0].get_legend_handles_labels()
    fig.legend(h0 + h1, l0 + l1, loc="upper center", ncol=4, fontsize=8.8, frameon=True,
               bbox_to_anchor=(0.5, 0.995))
    fig.suptitle("Annual Water Budget Components and Differences Relative to ENS_OL_2019 (Bouregreg Catchments, 2019)",
                 fontsize=12.5, fontweight="bold", y=0.915)
    fig.tight_layout(rect=[0.0, 0.0, 1.0, 0.89])
    fig_b1 = os.path.join(fig_dir, "F_phase6_B1_bouregreg_annual_budget_stacked_en.png")
    fig.savefig(fig_b1, dpi=dpi)
    plt.close(fig)

    # ------------------------------------------------------------------
    # Figure B2: Monthly diagnostic time series per basin
    # Row 0: Surface soil moisture (SMAP raw, SMAP-V2, SMAP-CDF-train, OL_p1, ENS_OL_2019)
    # Row 1: Monthly proposed increments (W_prop_net and DA-V2 W_prop_pos)
    # Row 2: Monthly precipitation (IMERG forcing vs MSWEP, non-independent)
    # ------------------------------------------------------------------
    fig, axes = plt.subplots(3, 3, figsize=(15.5, 10.6), sharex=True)
    months_num = np.arange(1, 13)
    month_lbls = [calendar.month_abbr[m] for m in months_num]

    sm_min, sm_max = np.inf, -np.inf
    inc_min, inc_max = np.inf, -np.inf
    pr_max = 0.0

    sub_sm_matched = df_sm[(df_sm["period_type"] == "month") & (df_sm["support"] == "matched_Pop1_all_finite")]
    sub_enkf_m = df_enkf[df_enkf["period_type"] == "month"]
    sub_pr_m = df_precip[df_precip["period_type"] == "month"]

    for col_i, sid in enumerate(stations):
        st_name = str(st_meta.loc[sid, "nom"])
        # Row 0: Soil moisture
        ax0 = axes[0, col_i]
        s_b = sub_sm_matched[sub_sm_matched["basin"] == sid].sort_values("period")
        m_x = np.array([int(p.split("-")[1]) for p in s_b["period"]])
        curves = [
            ("smap_raw_mean", "SMAP raw", "#1b9e77", "--", "o"),
            ("smap_cdftrain_mean", "SMAP-CDF-train", "#7570b3", "-.", "s"),
            ("smap_v2_mean", "SMAP-V2", "#d95f02", "-", "^"),
            ("ol_p1_mean", "OL (P1)", "#444444", ":", "None"),
            ("ens_ol_mean", "ENS_OL_2019", "#000000", "-", "None"),
        ]
        for ccol, clbl, cclr, cls, cmk in curves:
            yv = s_b[ccol].to_numpy(dtype=float)
            ax0.plot(m_x, yv, color=cclr, ls=cls, lw=1.6, marker=None if cmk == "None" else cmk, ms=4.2,
                     label=clbl if col_i == 0 else None)
            if np.any(np.isfinite(yv)):
                sm_min = min(sm_min, float(np.nanmin(yv)))
                sm_max = max(sm_max, float(np.nanmax(yv)))
        ax0.set_title(f"{st_name} ({sid})", fontsize=11, fontweight="bold")
        if col_i == 0:
            ax0.set_ylabel("Surface SM (m$^3$/m$^3$)\n[matched support]", fontsize=9.5)
        ax0.grid(True, ls=":", alpha=0.5)
        ax0.spines["top"].set_visible(False)
        ax0.spines["right"].set_visible(False)

        # Row 1: EnKF proposed increments
        ax1 = axes[1, col_i]
        e_b = sub_enkf_m[sub_enkf_m["basin"] == sid]
        da_styles = [
            ("DA_nocdf", "DA-NoCDF W_prop,net", "#66a61e", "--", "o"),
            ("DA_cdftrain", "DA-CDF-train W_prop,net", "#7570b3", "-.", "s"),
            ("DA_v2", "DA-V2 W_prop,net", "#d95f02", "-", "^"),
        ]
        for rname, rlbl, rclr, rls, rmk in da_styles:
            er = e_b[e_b["run"] == rname].sort_values("period")
            mx = np.array([int(p.split("-")[1]) for p in er["period"]])
            yv = er["W_prop_net_mm"].to_numpy(dtype=float)
            ax1.plot(mx, yv, color=rclr, ls=rls, lw=1.6, marker=rmk, ms=4.2,
                     label=rlbl if col_i == 0 else None)
            inc_min = min(inc_min, float(np.nanmin(yv)))
            inc_max = max(inc_max, float(np.nanmax(yv)))
        er_v2 = e_b[e_b["run"] == "DA_v2"].sort_values("period")
        mx_v2 = np.array([int(p.split("-")[1]) for p in er_v2["period"]])
        yv_pos = er_v2["W_prop_pos_mm"].to_numpy(dtype=float)
        ax1.bar(mx_v2, yv_pos, width=0.45, color="#d95f02", alpha=0.22,
                label="DA-V2 W_prop,+ (positive part)" if col_i == 0 else None)
        inc_max = max(inc_max, float(np.nanmax(yv_pos)))
        ax1.axhline(0.0, color="#444444", lw=0.8)
        if col_i == 0:
            ax1.set_ylabel("Proposed increment\n(mm/month)", fontsize=9.5)
        ax1.grid(True, ls=":", alpha=0.5)
        ax1.spines["top"].set_visible(False)
        ax1.spines["right"].set_visible(False)

        # Row 2: Rainfall IMERG vs MSWEP
        ax2 = axes[2, col_i]
        p_b = sub_pr_m[sub_pr_m["basin"] == sid].sort_values("period")
        mx_p = np.array([int(p.split("-")[1]) for p in p_b["period"]])
        imerg_v = p_b["P_IMERG_ENS_OL_mm"].to_numpy(dtype=float)
        mswep_v = p_b["P_MSWEP_mm"].to_numpy(dtype=float)
        ax2.bar(mx_p - 0.18, imerg_v, width=0.35, color="#377eb8", alpha=0.85,
                label="IMERG (LIS forcing)" if col_i == 0 else None)
        ax2.bar(mx_p + 0.18, mswep_v, width=0.35, color="#984ea3", alpha=0.70,
                label="MSWEP (non-independent)" if col_i == 0 else None)
        pr_max = max(pr_max, float(np.nanmax(imerg_v)), float(np.nanmax(mswep_v)))
        ax2.set_xticks(months_num)
        ax2.set_xticklabels(month_lbls, fontsize=9)
        ax2.set_xlabel("Month (2019)", fontsize=9.5)
        if col_i == 0:
            ax2.set_ylabel("Precipitation\n(mm/month)", fontsize=9.5)
        ax2.grid(axis="y", ls=":", alpha=0.5)
        ax2.spines["top"].set_visible(False)
        ax2.spines["right"].set_visible(False)

    sm_span = sm_max - sm_min
    inc_span = inc_max - inc_min
    for col_i in range(3):
        axes[0, col_i].set_ylim(max(0.0, sm_min - pad_frac * sm_span), sm_max + pad_frac * sm_span)
        axes[1, col_i].set_ylim(inc_min - pad_frac * inc_span, inc_max + pad_frac * inc_span)
        axes[2, col_i].set_ylim(0.0, pr_max * (1.0 + pad_frac))

    handles, labels = [], []
    for r_i in range(3):
        h, l = axes[r_i, 0].get_legend_handles_labels()
        handles.extend(h)
        labels.extend(l)
    fig.legend(handles, labels, loc="upper center", ncol=4, fontsize=8.5, frameon=True,
               bbox_to_anchor=(0.5, 0.995))
    fig.suptitle("Diagnostic Monthly Time Series on Bouregreg Catchments (2019): Soil Moisture, EnKF Increments, and Precipitation",
                 fontsize=12.0, fontweight="bold", y=0.915)
    fig.tight_layout(rect=[0.0, 0.0, 1.0, 0.89])
    fig_b2 = os.path.join(fig_dir, "F_phase6_B2_bouregreg_diagnostic_timeseries_en.png")
    fig.savefig(fig_b2, dpi=dpi)
    plt.close(fig)
    print(f"[OK] Saved figures: {fig_b1} and {fig_b2}")


def main():
    with open(CFG_PATH, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    out_dir = os.path.join(WORKSPACE, cfg["paths"]["reports_phase6"])
    fig_dir = os.path.join(WORKSPACE, cfg["paths"]["figures_phase6_en"])
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(fig_dir, exist_ok=True)

    scripts_dir = os.path.join(WORKSPACE, "scripts")
    ed16 = load_module("evaluate_decision16", os.path.join(scripts_dir, "12_evaluate_decision16.py"))
    ev19 = load_module("evaluate_ens_ol_2019", os.path.join(scripts_dir, "19_evaluate_ens_ol_2019.py"))
    bw22 = load_module("applied_water_bouregreg", os.path.join(scripts_dir, "22_applied_water_bouregreg_and_components.py"))
    bm23 = load_module("offline_benchmark", os.path.join(scripts_dir, "23_phase5_offline_benchmark.py"))

    p1_dir = cfg["paths"]["p1_dir"]
    domain_file = os.path.join(p1_dir, cfg["paths"]["lis_input_nc"])
    soilparm_path = os.path.join(p1_dir, cfg["paths"]["soilparm_tbl"])
    mswep_2019_nc = os.path.join(WORKSPACE, cfg["paths"]["mswep_2019_nc"])
    static_file = os.path.join(WORKSPACE, cfg["paths"]["static_predictors_nc"])

    bb = cfg["blocB"]
    stations = list(bb["stations"])
    da_runs = list(bb["da_runs"])
    all_runs = list(bb["all_runs"])
    tol = float(cfg["assertions"]["default_atol"])
    sec_per_day = float(cfg["constants"]["seconds_per_day"])
    mm_per_m = float(cfg["constants"]["mm_per_m"])
    thicknesses = [float(x) for x in cfg["constants"]["soil_layer_thicknesses_m"]]
    undef_thr = float(cfg["constants"]["undef_threshold"])
    n_ensem = int(cfg["constants"]["n_ensem_da"])
    wilt_off = float(cfg["constants"]["wilting_qc_offset_m3m3"])
    sm_min_v = float(cfg["constants"]["smap_valid_min_m3m3"])
    sm_max_v = float(cfg["constants"]["smap_valid_max_m3m3"])
    pilot_year = int(cfg["dates"]["pilot_year"])
    top_n_events = int(bb["top_events_count"])
    pad_frac = float(bb["figure_pad_frac"])
    dpi = int(bb["figure_dpi"])

    season_map = {}
    for sname, mlist in cfg["seasons"].items():
        for m in mlist:
            season_map[int(m)] = sname
    seasons_order = list(cfg["seasons"].keys())

    ref_aw_csv = os.path.join(WORKSPACE, bb["ref_applied_water_csv"])
    ref_bc_csv = os.path.join(WORKSPACE, bb["ref_budget_components_csv"])
    df_ref_aw = pd.read_csv(ref_aw_csv)
    df_ref_bc = pd.read_csv(ref_bc_csv)
    df_stations = pd.read_csv(ev19.STATIONS_CSV).set_index("station_id")

    land_mask = ed16.load_domain_mask(domain_file)
    n_land = int(land_mask.sum())
    zone_weights = bw22.load_zone_weights_on_land(land_mask)
    with nc.Dataset(domain_file, "r") as ds:
        lat_2d = np.asarray(ds.variables["lat"][:], dtype=np.float64)
        lon_2d = np.asarray(ds.variables["lon"][:], dtype=np.float64)
    n_rows, n_cols = lat_2d.shape

    # Map (r, c) -> land_idx (0..n_land-1)
    land_idx_grid = np.full((n_rows, n_cols), -1, dtype=np.int32)
    land_r, land_c = np.where(land_mask)
    land_idx_grid[land_r, land_c] = np.arange(n_land, dtype=np.int32)

    # ------------------------------------------------------------------
    # 0. Mandatory reproduction assertion: annual W_app and W_prop against phase4_applied_water_bouregreg_2019.csv
    # ------------------------------------------------------------------
    print("[INFO] Recomputing Bouregreg W_app and W_prop for reproduction assertion...")
    fluxes = {}
    restarts = {}
    for rname in ["ENS_OL_2019"] + da_runs:
        fluxes[rname] = bw22.collect_daily_fluxes_by_zone(rname, land_mask, zone_weights)
        restarts[rname] = {
            f"{pilot_year}-01-01": bw22.read_restart_components_by_zone(bw22.INIT_RST_ENS, thicknesses, n_land, n_ensem, zone_weights),
            f"{pilot_year+1}-01-01": bw22.read_restart_components_by_zone(
                os.path.join(bw22.ENS_RUNS[rname], f"output/{pilot_year}-12/SURFACEMODEL/{pilot_year+1}01/LIS_RST_NOAHMP401_{pilot_year+1}01010000.d01.nc"),
                thicknesses, n_land, n_ensem, zone_weights,
            ),
        }

    # Also compute EnKF innovations + increments (monthly, seasonal, daily, cycle) in one pass!
    exp_dirs = {r: bw22.ENS_RUNS[r] for r in da_runs}
    enkf_monthly = {(r, sid, m): {
        "n_cycles": 0, "W_net": 0.0, "W_pos": 0.0, "W_neg": 0.0, "W_abs": 0.0,
        "inc_l1_sum": 0.0, "inc_l2_sum": 0.0, "inc_l3_sum": 0.0, "inc_l4_sum": 0.0,
    } for r in da_runs for sid in stations for m in range(1, 13)}
    dav2_daily = {(sid, d): {"n_cycles": 0, "W_net": 0.0, "W_pos": 0.0, "W_neg": 0.0, "W_abs": 0.0}
                  for sid in stations for d in pd.date_range(cfg["dates"]["full_2019_start"], cfg["dates"]["full_2019_end"]).strftime("%Y-%m-%d")}

    for rname in da_runs:
        incr_files = sorted(glob.glob(os.path.join(exp_dirs[rname], "output/**/EnKF/**/*_incr*.nc"), recursive=True))
        for fpath in incr_files:
            dt = ed16.parse_cycle_datetime(fpath)
            m = dt.month
            dstr = dt.strftime("%Y-%m-%d")
            with nc.Dataset(fpath, "r") as ds:
                layers = []
                w_col = np.zeros(n_land, dtype=np.float64)
                for l_idx in range(1, 5):
                    arr = ds.variables[f"anlys_incr_Soil Moisture Layer {l_idx}_01"][:]
                    if arr.ndim == 3:
                        arr = arr[0]
                    lv = np.asarray(arr[land_mask], dtype=np.float64)
                    layers.append(lv)
                    w_col += lv * thicknesses[l_idx - 1] * mm_per_m
            w_pos = np.maximum(w_col, 0.0)
            w_neg = np.minimum(w_col, 0.0)
            w_abs = np.abs(w_col)
            for sid in stations:
                w = zone_weights[sid]
                wn = float(np.dot(w, w_col))
                wp = float(np.dot(w, w_pos))
                wng = float(np.dot(w, w_neg))
                wa = float(np.dot(w, w_abs))
                rec = enkf_monthly[(rname, sid, m)]
                rec["n_cycles"] += 1
                rec["W_net"] += wn
                rec["W_pos"] += wp
                rec["W_neg"] += wng
                rec["W_abs"] += wa
                rec["inc_l1_sum"] += float(np.dot(w, layers[0]))
                rec["inc_l2_sum"] += float(np.dot(w, layers[1]))
                rec["inc_l3_sum"] += float(np.dot(w, layers[2]))
                rec["inc_l4_sum"] += float(np.dot(w, layers[3]))
                if rname == "DA_v2":
                    drec = dav2_daily[(sid, dstr)]
                    drec["n_cycles"] += 1
                    drec["W_net"] += wn
                    drec["W_pos"] += wp
                    drec["W_neg"] += wng
                    drec["W_abs"] += wa

    repro_rows = []
    all_repro_pass = True
    for sid in stations:
        # Annual R_ENS_OL
        fl_e = fluxes["ENS_OL_2019"][sid]
        s0_e = restarts["ENS_OL_2019"][f"{pilot_year}-01-01"][sid]["S_total"]
        s1_e = restarts["ENS_OL_2019"][f"{pilot_year+1}-01-01"][sid]["S_total"]
        r_ens = (s1_e - s0_e) + sum(fl_e[m]["ET"] + fl_e[m]["Qs"] + fl_e[m]["Qsb"] - fl_e[m]["P"] for m in range(1, 13))

        for rname in da_runs:
            fl_d = fluxes[rname][sid]
            s0_d = restarts[rname][f"{pilot_year}-01-01"][sid]["S_total"]
            s1_d = restarts[rname][f"{pilot_year+1}-01-01"][sid]["S_total"]
            r_da = (s1_d - s0_d) + sum(fl_d[m]["ET"] + fl_d[m]["Qs"] + fl_d[m]["Qsb"] - fl_d[m]["P"] for m in range(1, 13))
            w_app = r_da - r_ens

            w_net = sum(enkf_monthly[(rname, sid, m)]["W_net"] for m in range(1, 13))
            w_pos = sum(enkf_monthly[(rname, sid, m)]["W_pos"] for m in range(1, 13))
            w_neg = sum(enkf_monthly[(rname, sid, m)]["W_neg"] for m in range(1, 13))
            w_abs = sum(enkf_monthly[(rname, sid, m)]["W_abs"] for m in range(1, 13))

            ref_r = df_ref_aw[(df_ref_aw["zone"] == sid) & (df_ref_aw["period"] == f"{pilot_year}-Annual") & (df_ref_aw["run"] == rname)].iloc[0]
            for metric_col, calc_v in [
                ("W_app_mm", w_app),
                ("W_prop_net_mm", w_net),
                ("W_prop_pos_mm", w_pos),
                ("W_prop_neg_mm", w_neg),
                ("W_prop_abs_mm", w_abs),
            ]:
                ref_v = float(ref_r[metric_col])
                diff = abs(calc_v - ref_v)
                ok = diff < tol
                all_repro_pass = all_repro_pass and ok
                repro_rows.append({
                    "reference_csv": bb["ref_applied_water_csv"],
                    "basin": sid,
                    "run": rname,
                    "period": f"{pilot_year}-Annual",
                    "metric": metric_col,
                    "recalculated": calc_v,
                    "reference": ref_v,
                    "abs_diff": diff,
                    "tolerance": tol,
                    "passed": ok,
                })

    df_repro = pd.DataFrame(repro_rows)
    df_repro.to_csv(os.path.join(out_dir, "blocB_reproduction_check.csv"), index=False)
    assert all_repro_pass, f"[ASSERT FAIL] Bloc B reproduction failed (max_diff={df_repro['abs_diff'].max():.3e})"
    print(f"[ASSERT OK] Bloc B reproduction passed (< {tol:.0e}): max_diff={df_repro['abs_diff'].max():.3e}")

    # ------------------------------------------------------------------
    # 2. EnKF innovations + proposed increments monthly/seasonal/annual per basin
    # ------------------------------------------------------------------
    print("[INFO] Computing basin-level EnKF innovations by month and season...")
    innov_acc = {(r, sid, m): {"w_sum": 0.0, "inv_wsum": 0.0, "ninv_wsum": 0.0, "n_obs": 0, "n_pos": 0}
                 for r in da_runs for sid in stations for m in range(1, 13)}
    for rname in da_runs:
        innov_files = sorted(glob.glob(os.path.join(exp_dirs[rname], "output/**/EnKF/**/*_innov*.nc"), recursive=True))
        for fpath in innov_files:
            dt = ed16.parse_cycle_datetime(fpath)
            m = dt.month
            with nc.Dataset(fpath, "r") as ds:
                inv = ds.variables["innov_01"][:]
                ninv = ds.variables["ninnov_01"][:]
                if inv.ndim == 3:
                    inv = inv[0]
                if ninv.ndim == 3:
                    ninv = ninv[0]
                vi = np.asarray(inv[land_mask], dtype=np.float64)
                vn = np.asarray(ninv[land_mask], dtype=np.float64)
            val = (vi > undef_thr) & (vn > undef_thr)
            if not np.any(val):
                continue
            for sid in stations:
                w = zone_weights[sid]
                mb = val & (w > 0.0)
                if not np.any(mb):
                    continue
                wb = w[mb]
                rec = innov_acc[(rname, sid, m)]
                rec["w_sum"] += float(np.sum(wb))
                rec["inv_wsum"] += float(np.sum(wb * vi[mb]))
                rec["ninv_wsum"] += float(np.sum(wb * vn[mb]))
                rec["n_obs"] += int(np.sum(mb))
                rec["n_pos"] += int(np.sum(vi[mb] > 0.0))

    enkf_rows = []
    for rname in da_runs:
        for sid in stations:
            # Monthly
            for m in range(1, 13):
                inc = enkf_monthly[(rname, sid, m)]
                inn = innov_acc[(rname, sid, m)]
                ref_m = df_ref_aw[(df_ref_aw["zone"] == sid) & (df_ref_aw["period"] == f"{pilot_year}-{m:02d}") & (df_ref_aw["run"] == rname)].iloc[0]
                enkf_rows.append({
                    "run": rname, "basin": sid, "period_type": "month", "period": f"{pilot_year}-{m:02d}",
                    "n_cycles": inc["n_cycles"], "n_innov_obs": inn["n_obs"],
                    "innov_wmean_m3m3": (inn["inv_wsum"] / inn["w_sum"]) if inn["w_sum"] > 0 else np.nan,
                    "ninnov_wmean": (inn["ninv_wsum"] / inn["w_sum"]) if inn["w_sum"] > 0 else np.nan,
                    "pct_innov_pos": (inn["n_pos"] / inn["n_obs"] * 100.0) if inn["n_obs"] > 0 else np.nan,
                    "inc_L1_mean_per_cycle_m3m3": inc["inc_l1_sum"] / inc["n_cycles"] if inc["n_cycles"] > 0 else np.nan,
                    "inc_L2_mean_per_cycle_m3m3": inc["inc_l2_sum"] / inc["n_cycles"] if inc["n_cycles"] > 0 else np.nan,
                    "inc_L3_mean_per_cycle_m3m3": inc["inc_l3_sum"] / inc["n_cycles"] if inc["n_cycles"] > 0 else np.nan,
                    "inc_L4_mean_per_cycle_m3m3": inc["inc_l4_sum"] / inc["n_cycles"] if inc["n_cycles"] > 0 else np.nan,
                    "W_prop_net_mm": inc["W_net"], "W_prop_pos_mm": inc["W_pos"],
                    "W_prop_neg_mm": inc["W_neg"], "W_prop_abs_mm": inc["W_abs"],
                    "W_app_mm": float(ref_m["W_app_mm"]),
                    "W_prop_minus_W_app_mm": inc["W_net"] - float(ref_m["W_app_mm"]),
                })
            # Seasonal & Annual
            for ptype, pname, mlist in (
                [("season", s, cfg["seasons"][s]) for s in seasons_order]
                + [("annual", f"Annuel_{pilot_year}", list(range(1, 13)))]
            ):
                ncyc = sum(enkf_monthly[(rname, sid, m)]["n_cycles"] for m in mlist)
                nobs = sum(innov_acc[(rname, sid, m)]["n_obs"] for m in mlist)
                npos = sum(innov_acc[(rname, sid, m)]["n_pos"] for m in mlist)
                wsum = sum(innov_acc[(rname, sid, m)]["w_sum"] for m in mlist)
                iw = sum(innov_acc[(rname, sid, m)]["inv_wsum"] for m in mlist)
                nw = sum(innov_acc[(rname, sid, m)]["ninv_wsum"] for m in mlist)
                wnet = sum(enkf_monthly[(rname, sid, m)]["W_net"] for m in mlist)
                wpos = sum(enkf_monthly[(rname, sid, m)]["W_pos"] for m in mlist)
                wneg = sum(enkf_monthly[(rname, sid, m)]["W_neg"] for m in mlist)
                wabs = sum(enkf_monthly[(rname, sid, m)]["W_abs"] for m in mlist)
                wapp_s = sum(
                    float(df_ref_aw[(df_ref_aw["zone"] == sid) & (df_ref_aw["period"] == f"{pilot_year}-{m:02d}") & (df_ref_aw["run"] == rname)]["W_app_mm"].iloc[0])
                    for m in mlist
                )
                enkf_rows.append({
                    "run": rname, "basin": sid, "period_type": ptype, "period": pname,
                    "n_cycles": ncyc, "n_innov_obs": nobs,
                    "innov_wmean_m3m3": (iw / wsum) if wsum > 0 else np.nan,
                    "ninnov_wmean": (nw / wsum) if wsum > 0 else np.nan,
                    "pct_innov_pos": (npos / nobs * 100.0) if nobs > 0 else np.nan,
                    "inc_L1_mean_per_cycle_m3m3": sum(enkf_monthly[(rname, sid, m)]["inc_l1_sum"] for m in mlist) / ncyc if ncyc > 0 else np.nan,
                    "inc_L2_mean_per_cycle_m3m3": sum(enkf_monthly[(rname, sid, m)]["inc_l2_sum"] for m in mlist) / ncyc if ncyc > 0 else np.nan,
                    "inc_L3_mean_per_cycle_m3m3": sum(enkf_monthly[(rname, sid, m)]["inc_l3_sum"] for m in mlist) / ncyc if ncyc > 0 else np.nan,
                    "inc_L4_mean_per_cycle_m3m3": sum(enkf_monthly[(rname, sid, m)]["inc_l4_sum"] for m in mlist) / ncyc if ncyc > 0 else np.nan,
                    "W_prop_net_mm": wnet, "W_prop_pos_mm": wpos,
                    "W_prop_neg_mm": wneg, "W_prop_abs_mm": wabs,
                    "W_app_mm": wapp_s,
                    "W_prop_minus_W_app_mm": wnet - wapp_s,
                })
    df_enkf = pd.DataFrame(enkf_rows)
    df_enkf.to_csv(os.path.join(out_dir, "blocB_enkf_innov_incr_monthly.csv"), index=False)

    # ------------------------------------------------------------------
    # 1 & 4. Soil moisture series on comparable supports + basin factors + SHAP context_rep
    # ------------------------------------------------------------------
    print("[INFO] Reading daily Layer-1 SoilMoist_tavg for OL_p1 and ENS_OL_2019...")
    dates_idx = pd.date_range(cfg["dates"]["full_2019_start"], cfg["dates"]["full_2019_end"], freq="D")
    dates_str = dates_idx.strftime("%Y-%m-%d").tolist()
    date_to_day = {d: i for i, d in enumerate(dates_str)}
    n_days = len(dates_str)

    # Store daily L1 SM on Bouregreg union pixels only (very small in RAM: 365 x ~350 pixels!)
    union_land = np.zeros(n_land, dtype=bool)
    for sid in stations:
        union_land |= (zone_weights[sid] > 0.0)
    union_land_idx = np.where(union_land)[0]
    land_to_union = np.full(n_land, -1, dtype=np.int32)
    land_to_union[union_land_idx] = np.arange(len(union_land_idx), dtype=np.int32)

    sm_l1_daily = {
        "OL_p1": np.full((n_days, len(union_land_idx)), np.nan, dtype=np.float64),
        "ENS_OL_2019": np.full((n_days, len(union_land_idx)), np.nan, dtype=np.float64),
    }
    p_imerg_daily = {
        "OL_p1": {sid: np.zeros(n_days, dtype=np.float64) for sid in stations},
        "ENS_OL_2019": {sid: np.zeros(n_days, dtype=np.float64) for sid in stations},
    }
    for rname in ["OL_p1", "ENS_OL_2019"]:
        for dt_str, fpath in bw22.collect_hist_files_2019(rname):
            if dt_str not in date_to_day:
                continue
            di = date_to_day[dt_str]
            with nc.Dataset(fpath, "r") as ds:
                sm = ds.variables["SoilMoist_tavg"][:]
                if sm.ndim == 4:
                    sm1 = sm[0, 0]
                elif sm.ndim == 3:
                    sm1 = sm[0]
                else:
                    raise ValueError(f"Unexpected SoilMoist_tavg shape {sm.shape} in {fpath}")
                sm1_land = np.asarray(sm1[land_mask], dtype=np.float64)
                sm_l1_daily[rname][di] = sm1_land[union_land_idx]

                rf = ds.variables["Rainf_tavg"][:]
                sf = ds.variables["Snowf_tavg"][:]
                if rf.ndim == 3:
                    rf = rf[0]
                if sf.ndim == 3:
                    sf = sf[0]
                p_land = np.asarray(rf[land_mask], dtype=np.float64) + np.asarray(sf[land_mask], dtype=np.float64)
                for sid in stations:
                    p_imerg_daily[rname][sid][di] = float(np.dot(zone_weights[sid], p_land)) * sec_per_day

    # 3. MSWEP 2019 rainfall on Bouregreg basins
    print("[INFO] Reading MSWEP 2019 precipitation on Bouregreg basins...")
    with nc.Dataset(mswep_2019_nc, "r") as ds_m:
        pm = np.asarray(ds_m.variables["precip_mswep"][:], dtype=np.float64)  # (time, 121, 181)
        assert pm.shape[0] == n_days, f"MSWEP time dim {pm.shape[0]} != {n_days}"
    p_mswep_daily = {}
    for sid in stations:
        w = zone_weights[sid]
        p_mswep_daily[sid] = np.array([float(np.dot(w, pm[di][land_mask])) for di in range(n_days)], dtype=np.float64)

    precip_rows = []
    months_arr = dates_idx.month.values
    for sid in stations:
        for m in range(1, 13):
            mmask = months_arr == m
            p_ol = float(np.sum(p_imerg_daily["OL_p1"][sid][mmask]))
            p_en = float(np.sum(p_imerg_daily["ENS_OL_2019"][sid][mmask]))
            p_ms = float(np.sum(p_mswep_daily[sid][mmask]))
            precip_rows.append({
                "basin": sid, "period_type": "month", "period": f"{pilot_year}-{m:02d}",
                "P_IMERG_OL_p1_mm": p_ol, "P_IMERG_ENS_OL_mm": p_en, "P_MSWEP_mm": p_ms,
                "Diff_IMERG_ENS_minus_MSWEP_mm": p_en - p_ms,
                "Ratio_IMERG_to_MSWEP": (p_en / p_ms) if p_ms > 0 else np.nan,
                "note": "MSWEP_not_independent_truth",
            })
        for ptype, pname, mlist in (
            [("season", s, cfg["seasons"][s]) for s in seasons_order]
            + [("annual", f"Annuel_{pilot_year}", list(range(1, 13)))]
        ):
            mmask = np.isin(months_arr, mlist)
            p_ol = float(np.sum(p_imerg_daily["OL_p1"][sid][mmask]))
            p_en = float(np.sum(p_imerg_daily["ENS_OL_2019"][sid][mmask]))
            p_ms = float(np.sum(p_mswep_daily[sid][mmask]))
            precip_rows.append({
                "basin": sid, "period_type": ptype, "period": pname,
                "P_IMERG_OL_p1_mm": p_ol, "P_IMERG_ENS_OL_mm": p_en, "P_MSWEP_mm": p_ms,
                "Diff_IMERG_ENS_minus_MSWEP_mm": p_en - p_ms,
                "Ratio_IMERG_to_MSWEP": (p_en / p_ms) if p_ms > 0 else np.nan,
                "note": "MSWEP_not_independent_truth",
            })
    df_precip = pd.DataFrame(precip_rows)
    df_precip.to_csv(os.path.join(out_dir, "blocB_precip_imerg_mswep_monthly.csv"), index=False)

    # Load 2019 modeling table + saved SHAP + LUT for B2-train
    print("[INFO] Loading 2019 modeling table and TreeSHAP contributions for Bouregreg cells...")
    pq_2019 = os.path.join(WORKSPACE, f"data/processed/modeling_table/sar_modeling_table_{pilot_year}.parquet")
    meta_cols = [
        "date", "pixel_id", "month", "season", "pass",
        "smap_sm", "ssm_ol_daily", "target_d",
        "static_water_body_fraction", "surface_flag", "landcover_frac_17",
        "qc_lis_rain", "qc_lis_frozen", "qc_lis_forest", "qc_lis_snow",
        "qc_lis_high_veg", "qc_lis_sat_limit", "qc_lis_vwc_gt_5",
    ]
    df_raw = pd.read_parquet(pq_2019, columns=meta_cols)
    qc_nw = (
        (df_raw["qc_lis_rain"] == 0) & (df_raw["qc_lis_frozen"] == 0) &
        (df_raw["qc_lis_forest"] == 0) & (df_raw["qc_lis_snow"] == 0) &
        (df_raw["qc_lis_high_veg"] == 0) & (df_raw["qc_lis_sat_limit"] == 0) &
        (df_raw["qc_lis_vwc_gt_5"] == 0) & (~df_raw["target_d"].isna()) & (~df_raw["smap_sm"].isna())
    )
    df_qc = df_raw.loc[qc_nw].reset_index(drop=True)
    n_qc = len(df_qc)

    contrib_path = os.path.join(WORKSPACE, f"data/interim/lgb_contrib_{pilot_year}.npy")
    contrib_mm = np.load(contrib_path, mmap_mode="r")
    assert contrib_mm.shape[0] == n_qc, f"SHAP rows {contrib_mm.shape[0]} != {n_qc}"

    r_all = df_qc["pixel_id"].values // n_cols
    c_all = df_qc["pixel_id"].values % n_cols
    l_idx_all = land_idx_grid[r_all, c_all]
    u_idx_all = np.where(l_idx_all >= 0, land_to_union[l_idx_all], -1)
    in_union = u_idx_all >= 0

    df_b = df_qc.loc[in_union].copy().reset_index(drop=True)
    contrib_b = np.asarray(contrib_mm[in_union], dtype=np.float64)
    l_idx_b = l_idx_all[in_union]
    u_idx_b = u_idx_all[in_union]
    day_idx_b = np.array([date_to_day[d] for d in df_b["date"].values], dtype=np.int32)

    # Reconstruct SMAP-CDF-train and SMAP-V2 using exact bm23 definitions
    _, soil_wlt, tile_map, _, _, lut_b2_train, obs_x_tr, _, _, _ = bm23.load_static_and_luts()
    rb = df_b["pixel_id"].values // n_cols
    cb = df_b["pixel_id"].values % n_cols
    tiles_b = tile_map[rb, cb]
    wlt_thr_b = soil_wlt[rb, cb] + wilt_off

    df_b["smap_cdftrain"] = bm23.apply_lut(lut_b2_train, obs_x_tr, df_b["month"].values, tiles_b, df_b["smap_sm"].values)
    idx_rem = [bm23.FEATURE_COLS.index(c) for c in bm23.COLS_REMOVABLE]
    idx_ret = [bm23.FEATURE_COLS.index(c) for c in bm23.COLS_RETAINED]
    idx_crep = [bm23.FEATURE_COLS.index(c) for c in bm23.COLS_CONTEXT_REP]
    idx_cproc = [bm23.FEATURE_COLS.index(c) for c in bm23.COLS_CONTEXT_PROC]
    phi0_b = contrib_b[:, -1]
    phi_rem = contrib_b[:, idx_rem].sum(axis=1)
    phi_ret = contrib_b[:, idx_ret].sum(axis=1)
    phi_crep = contrib_b[:, idx_crep].sum(axis=1)
    phi_cproc = contrib_b[:, idx_cproc].sum(axis=1)

    df_b["smap_v2"] = df_b["smap_sm"].values - (phi0_b + phi_rem + phi_crep)
    df_b["ssm_ens_ol"] = sm_l1_daily["ENS_OL_2019"][day_idx_b, u_idx_b]
    df_b["ssm_ol_check"] = sm_l1_daily["OL_p1"][day_idx_b, u_idx_b]
    ol_match_err = float(np.nanmax(np.abs(df_b["ssm_ol_daily"].values - df_b["ssm_ol_check"].values)))
    print(f"[INFO] Modeling table ssm_ol_daily vs OL_p1 LIS_HIST max_abs_diff on Bouregreg = {ol_match_err:.3e}")

    # Store individual context_rep SHAP columns
    df_b["phi0"] = phi0_b
    df_b["phi_removable"] = phi_rem
    df_b["phi_retained"] = phi_ret
    df_b["phi_context_rep"] = phi_crep
    df_b["phi_context_proc"] = phi_cproc
    for cname in bm23.COLS_CONTEXT_REP:
        df_b[f"phi_{cname}"] = contrib_b[:, bm23.FEATURE_COLS.index(cname)]

    def is_assim(arr):
        return np.isfinite(arr) & (arr >= wlt_thr_b) & (arr >= sm_min_v) & (arr <= sm_max_v)

    m_pop1_all = (
        np.isfinite(df_b["smap_sm"].values) & np.isfinite(df_b["smap_cdftrain"].values) &
        np.isfinite(df_b["smap_v2"].values) & np.isfinite(df_b["ssm_ol_daily"].values) &
        np.isfinite(df_b["ssm_ens_ol"].values)
    )
    m_pop2_v2 = is_assim(df_b["smap_v2"].values)
    m_pop4 = m_pop2_v2 & is_assim(df_b["smap_cdftrain"].values)

    # Monthly & seasonal soil moisture series on comparable supports + full daily calendar
    sm_rows = []
    for sid in stations:
        w_row = zone_weights[sid][l_idx_b]
        in_bas = w_row > 0.0
        for supp_name, supp_mask in [
            ("matched_Pop1_all_finite", in_bas & m_pop1_all),
            ("matched_Pop4_V2_B2train_assim", in_bas & m_pop4),
        ]:
            for ptype, pname, mlist in (
                [("month", f"{pilot_year}-{m:02d}", [m]) for m in range(1, 13)]
                + [("season", s, cfg["seasons"][s]) for s in seasons_order]
                + [("annual", f"Annuel_{pilot_year}", list(range(1, 13)))]
            ):
                ms = supp_mask & np.isin(df_b["month"].values, mlist)
                ws = w_row[ms]
                n_obs = int(np.sum(ms))
                if n_obs > 0:
                    s_raw = weighted_mean(df_b["smap_sm"].values[ms], ws)
                    s_cdf = weighted_mean(df_b["smap_cdftrain"].values[ms], ws)
                    s_v2 = weighted_mean(df_b["smap_v2"].values[ms], ws)
                    s_ol = weighted_mean(df_b["ssm_ol_daily"].values[ms], ws)
                    s_en = weighted_mean(df_b["ssm_ens_ol"].values[ms], ws)
                    sm_rows.append({
                        "basin": sid, "support": supp_name, "period_type": ptype, "period": pname,
                        "n_obs": n_obs,
                        "smap_raw_mean": s_raw, "smap_cdftrain_mean": s_cdf, "smap_v2_mean": s_v2,
                        "ol_p1_mean": s_ol, "ens_ol_mean": s_en,
                        "d_raw_minus_ol": s_raw - s_ol,
                        "d_cdftrain_minus_ol": s_cdf - s_ol,
                        "d_v2_minus_ol": s_v2 - s_ol,
                        "d_raw_minus_ensol": s_raw - s_en,
                        "d_cdftrain_minus_ensol": s_cdf - s_en,
                        "d_v2_minus_ensol": s_v2 - s_en,
                    })

        # Full daily calendar OL_p1 and ENS_OL_2019
        w_u = zone_weights[sid][union_land_idx]
        for ptype, pname, mlist in (
            [("month", f"{pilot_year}-{m:02d}", [m]) for m in range(1, 13)]
            + [("season", s, cfg["seasons"][s]) for s in seasons_order]
            + [("annual", f"Annuel_{pilot_year}", list(range(1, 13)))]
        ):
            dmask = np.isin(months_arr, mlist)
            s_ol_d = float(np.mean(sm_l1_daily["OL_p1"][dmask] @ w_u))
            s_en_d = float(np.mean(sm_l1_daily["ENS_OL_2019"][dmask] @ w_u))
            sm_rows.append({
                "basin": sid, "support": "full_daily_calendar_OL_ENSOL", "period_type": ptype, "period": pname,
                "n_obs": int(np.sum(dmask)),
                "smap_raw_mean": np.nan, "smap_cdftrain_mean": np.nan, "smap_v2_mean": np.nan,
                "ol_p1_mean": s_ol_d, "ens_ol_mean": s_en_d,
                "d_raw_minus_ol": np.nan, "d_cdftrain_minus_ol": np.nan, "d_v2_minus_ol": np.nan,
                "d_raw_minus_ensol": np.nan, "d_cdftrain_minus_ensol": np.nan, "d_v2_minus_ensol": np.nan,
            })
    df_sm = pd.DataFrame(sm_rows)
    df_sm.to_csv(os.path.join(out_dir, "blocB_sm_series_monthly_seasonal.csv"), index=False)

    # 4a. Basin static factors, open water, surface_flag bits, texture, and SMBA limitation
    soil_names = parse_soilparm_names(soilparm_path)
    with nc.Dataset(static_file, "r") as ds_st:
        wlt_2d = np.asarray(ds_st.variables["soil_wlt"][:], dtype=np.float64)
        sat_2d = np.asarray(ds_st.variables["soil_sat"][:], dtype=np.float64)
        lc17_2d = np.asarray(ds_st.variables["landcover_frac_17"][:], dtype=np.float64) if "landcover_frac_17" in ds_st.variables else np.zeros((n_rows, n_cols))
        tex_fracs = {}
        for k in range(1, 17):
            vk = f"texture_frac_{k}"
            if vk in ds_st.variables:
                tex_fracs[k] = np.asarray(ds_st.variables[vk][:], dtype=np.float64)

    factor_rows = []
    for sid in stations:
        w = zone_weights[sid]
        m_cell = w > 0.0
        lat_st = float(df_stations.loc[sid, "lat_obs"])
        lon_st = float(df_stations.loc[sid, "lon_obs"])
        dists_outlet = haversine_km(lat_2d[land_mask][m_cell], lon_2d[land_mask][m_cell], lat_st, lon_st)
        w_cell = w[m_cell]

        w_row = zone_weights[sid][l_idx_b]
        mb = w_row > 0.0
        sf_vals = df_b["surface_flag"].values[mb].astype(np.int64)
        swf_vals = df_b["static_water_body_fraction"].values[mb].astype(np.float64)
        wb_obs = w_row[mb]

        tex_wmeans = {k: float(np.dot(w, arr[land_mask])) for k, arr in tex_fracs.items()}
        top_tex = sorted(tex_wmeans.items(), key=lambda kv: kv[1], reverse=True)[:4]
        top_tex_str = "; ".join(f"class_{k}({soil_names.get(k, str(k))})={v:.4f}" for k, v in top_tex if v > 0)

        row_f = {
            "basin": sid,
            "station_name": str(df_stations.loc[sid, "nom"]),
            "n_lis_cells_weight_gt0": int(np.sum(m_cell)),
            "n_obs_pop1_2019": int(np.sum(mb)),
            "static_water_body_frac_wmean": weighted_mean(swf_vals, wb_obs),
            "static_water_body_frac_max": float(np.nanmax(swf_vals)) if len(swf_vals) else np.nan,
            "pct_obs_static_water_gt0": float(np.mean(swf_vals > 0.0) * 100.0) if len(swf_vals) else np.nan,
            "landcover_frac_17_water_wmean": float(np.dot(w, lc17_2d[land_mask])),
            "pct_obs_surface_flag_nonzero": float(np.mean(sf_vals != 0) * 100.0) if len(sf_vals) else np.nan,
            "soil_wlt_wmean": float(np.dot(w, wlt_2d[land_mask])),
            "soil_sat_wmean": float(np.dot(w, sat_2d[land_mask])),
            "top_soil_textures_weighted": top_tex_str,
            "smba_dam_coords_in_repo_or_p1": "not_found",
            "dist_to_outlet_station_wmean_km": float(np.sum(w_cell * dists_outlet) / np.sum(w_cell)),
            "dist_to_outlet_station_min_km": float(np.min(dists_outlet)),
            "dist_to_outlet_station_max_km": float(np.max(dists_outlet)),
        }
        for bit_i, bit_name in SURFACE_FLAG_BITS.items():
            row_f[f"pct_sf_bit{bit_i}_{bit_name}"] = float(np.mean(((sf_vals >> bit_i) & 1) == 1) * 100.0) if len(sf_vals) else np.nan
        factor_rows.append(row_f)
    pd.DataFrame(factor_rows).to_csv(os.path.join(out_dir, "blocB_basin_factors_static_flags.csv"), index=False)

    # 4b. Basin SHAP contributions of context_representation (and all groups) by month/season/annual
    shap_rows = []
    shap_cols = ["phi0", "phi_removable", "phi_retained", "phi_context_rep", "phi_context_proc",
                 "phi_ssm_lag1", "phi_ssm_rel_wilt_ref_lag1", "phi_doy_sin", "phi_doy_cos"]
    for sid in stations:
        w_row = zone_weights[sid][l_idx_b]
        in_bas = w_row > 0.0
        for pop_tag, pmask in [("Pop1_PreWilting_QC", in_bas), ("Pop2_V2_Assimilable", in_bas & m_pop2_v2)]:
            for ptype, pname, mlist in (
                [("month", f"{pilot_year}-{m:02d}", [m]) for m in range(1, 13)]
                + [("season", s, cfg["seasons"][s]) for s in seasons_order]
                + [("annual", f"Annuel_{pilot_year}", list(range(1, 13)))]
            ):
                ms = pmask & np.isin(df_b["month"].values, mlist)
                ws = w_row[ms]
                n_obs = int(np.sum(ms))
                rec = {"basin": sid, "population": pop_tag, "period_type": ptype, "period": pname, "n_obs": n_obs}
                for sc in shap_cols:
                    vals = df_b[sc].values[ms]
                    rec[f"{sc}_wmean"] = weighted_mean(vals, ws)
                    rec[f"{sc}_wmean_abs"] = weighted_mean(np.abs(vals), ws)
                # Note: V2 correction subtracted from SMAP is +(phi0 + phi_rem + phi_crep); so SMAP_V2 - SMAP_raw = -(phi0 + phi_rem + phi_crep)
                corr_v2 = df_b["smap_v2"].values[ms] - df_b["smap_sm"].values[ms]
                rec["smap_v2_minus_raw_wmean"] = weighted_mean(corr_v2, ws)
                shap_rows.append(rec)
    pd.DataFrame(shap_rows).to_csv(os.path.join(out_dir, "blocB_basin_shap_context_rep.csv"), index=False)

    # 5. Ranking of months and daily events carrying DA_v2 positive increments
    rank_m_rows = []
    rank_e_rows = []
    for sid in stations:
        # Monthly ranking by W_prop_pos descending
        m_items = []
        for m in range(1, 13):
            rec = enkf_monthly[("DA_v2", sid, m)]
            m_items.append((f"{pilot_year}-{m:02d}", rec["W_pos"], rec["W_net"], rec["W_neg"], rec["n_cycles"]))
        tot_pos = sum(x[1] for x in m_items)
        tot_net = sum(x[2] for x in m_items)
        m_sorted = sorted(m_items, key=lambda x: x[1], reverse=True)
        cum_pos = 0.0
        cum_net = 0.0
        for rank_i, (ym, wp, wn, wng, ncyc) in enumerate(m_sorted, start=1):
            cum_pos += wp
            cum_net += wn
            rank_m_rows.append({
                "basin": sid, "rank_by_W_pos": rank_i, "month": ym, "n_cycles": ncyc,
                "W_prop_pos_mm": wp, "share_W_pos_pct": (wp / tot_pos * 100.0) if tot_pos > 0 else np.nan,
                "cum_share_W_pos_pct": (cum_pos / tot_pos * 100.0) if tot_pos > 0 else np.nan,
                "W_prop_net_mm": wn, "share_W_net_pct": (wn / tot_net * 100.0) if abs(tot_net) > 0 else np.nan,
                "cum_share_W_net_pct": (cum_net / tot_net * 100.0) if abs(tot_net) > 0 else np.nan,
                "W_prop_neg_mm": wng,
            })

        # Daily event ranking by W_prop_pos descending (top N + cumulative shares)
        d_items = []
        for di, dstr in enumerate(dates_str):
            drec = dav2_daily[(sid, dstr)]
            if drec["W_pos"] > 0.0 or drec["n_cycles"] > 0:
                p_im = float(p_imerg_daily["ENS_OL_2019"][sid][di])
                p_ms = float(p_mswep_daily[sid][di])
                d_items.append((dstr, drec["W_pos"], drec["W_net"], drec["W_neg"], drec["n_cycles"], p_im, p_ms))
        d_sorted = sorted(d_items, key=lambda x: x[1], reverse=True)
        cum_dp = 0.0
        cum_dn = 0.0
        for rank_i, (dstr, wp, wn, wng, ncyc, p_im, p_ms) in enumerate(d_sorted[:top_n_events], start=1):
            cum_dp += wp
            cum_dn += wn
            rank_e_rows.append({
                "basin": sid, "rank_by_W_pos": rank_i, "date": dstr, "n_cycles": ncyc,
                "W_prop_pos_mm": wp, "share_annual_W_pos_pct": (wp / tot_pos * 100.0) if tot_pos > 0 else np.nan,
                "cum_share_annual_W_pos_pct": (cum_dp / tot_pos * 100.0) if tot_pos > 0 else np.nan,
                "W_prop_net_mm": wn, "cum_share_annual_W_net_pct": (cum_dn / tot_net * 100.0) if abs(tot_net) > 0 else np.nan,
                "W_prop_neg_mm": wng, "P_IMERG_day_mm": p_im, "P_MSWEP_day_mm": p_ms,
            })
    pd.DataFrame(rank_m_rows).to_csv(os.path.join(out_dir, "blocB_dav2_pos_incr_ranking_monthly.csv"), index=False)
    pd.DataFrame(rank_e_rows).to_csv(os.path.join(out_dir, "blocB_dav2_pos_incr_ranking_events.csv"), index=False)

    # 6. Decomposition of annual differences relative to ENS_OL_2019 (from reports/phase4_budget_components_2019.csv)
    delta_cols = [
        "P_mm", "ET_mm", "Qs_mm", "Qsb_mm", "Q_mm",
        "dS_L1_mm", "dS_L2_mm", "dS_L3_mm", "dS_L4_mm", "dS_soil_mm", "dS_wa_mm", "dS_total_mm", "R_mm",
    ]
    bdelta_rows = []
    for zone in ["Domain"] + stations:
        sub_z = df_ref_bc[df_ref_bc["zone"] == zone].set_index("run")
        ref_e = sub_z.loc["ENS_OL_2019"]
        for rname in all_runs:
            rr = sub_z.loc[rname]
            rec = {"zone": zone, "run": rname, "period": rr["period"]}
            for dc in delta_cols:
                rec[dc] = float(rr[dc])
                rec[f"delta_vs_ENS_OL_{dc}"] = float(rr[dc]) - float(ref_e[dc])
            rec["W_app_mm"] = float(rr["W_app_mm"]) if pd.notna(rr["W_app_mm"]) else (float(rr["R_mm"]) - float(ref_e["R_mm"]))
            bdelta_rows.append(rec)
    df_bdelta = pd.DataFrame(bdelta_rows)
    df_bdelta.to_csv(os.path.join(out_dir, "blocB_budget_delta_vs_ensol.csv"), index=False)

    # 7. Two English figures
    build_figures(df_bdelta, df_ref_bc, df_sm, df_enkf, df_precip, df_stations, fig_dir, pad_frac, dpi)
    print(f"[DONE] Phase 6 Bloc B completed cleanly. Outputs in {out_dir} and {fig_dir}")


if __name__ == "__main__":
    main()
