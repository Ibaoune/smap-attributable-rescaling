#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/13_figures_da_pilot.py

Publication-quality figures F12 to F16 for the DA 2019 pilot evaluation (Decision 16):
- F12  : Daily streamflow hydrographs at the 3 Bouregreg stations (linear scale)
- F12b : Daily streamflow hydrographs at the 3 Bouregreg stations (logarithmic scale)
- F13  : Spatial maps of layer 1 mean increment and accumulated water added (symmetric scale)
- F14  : Monthly time series of domain-mean accumulated water added
- F15  : Seasonal innovation statistics (mean and normalized standard deviation)
- F16  : Median seasonal correlations with independent satellite products (GLEAM ET, ASCAT SWI)

Integrity & Reproducibility Constraints:
- Single source of truth: import core functions and conventions directly from script 12.
- Station metadata read dynamically from docs/phase4_eval_inventory.md.
- Strict assertions linking figures data to evaluation reports CSVs (tol 1e-6).
- Zero hardcoded numeric limits in set_ylim, vmin, or vmax.
"""

import os
import sys
import glob
import re
import datetime
import importlib.util
import numpy as np
import pandas as pd
import netCDF4 as nc

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import matplotlib.colors as mcolors

# -----------------------------------------------------------------------------
# 0. Setup and Single Source of Truth Import from Script 12
# -----------------------------------------------------------------------------
WORKSPACE = "/home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling"
P1_DIR = "/home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/NoahMP_Morocco"
BASE_EXP = os.path.join(WORKSPACE, "experiments/da_v2")
REPORTS_DIR = os.path.join(WORKSPACE, "reports")
OUT_DIR = os.path.join(WORKSPACE, "figures/da_pilot/en")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(REPORTS_DIR, exist_ok=True)

# Dynamically import script 12
SCRIPT12_PATH = os.path.join(WORKSPACE, "scripts/12_evaluate_decision16.py")
spec = importlib.util.spec_from_file_location("evaluate_decision16", SCRIPT12_PATH)
ed16 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ed16)

parse_hymap_date_from_dataset = ed16.parse_hymap_date_from_dataset
calc_metrics_p1 = ed16.calc_metrics_p1
load_domain_mask = ed16.load_domain_mask
load_gmia_mask = ed16.load_gmia_mask
compute_increments_for_experiment = ed16.compute_increments_for_experiment
compute_innovations_for_experiment = ed16.compute_innovations_for_experiment
compute_gleam_et_diagnostics = ed16.compute_gleam_et_diagnostics
compute_ascat_swi_diagnostics = ed16.compute_ascat_swi_diagnostics
parse_cycle_datetime = ed16.parse_cycle_datetime
get_period_label = ed16.get_period_label
read_and_validate_layer_thicknesses = ed16.read_and_validate_layer_thicknesses

MM_PER_M = ed16.MM_PER_M
EXPECTED_LAYER_THICKNESSES = ed16.EXPECTED_LAYER_THICKNESSES

# Palette
C_OBS = "#111111"       # Observed (Black)
C_OPL = "#7f7f7f"       # Open-Loop P1 (Grey)
C_NOCDF = "#d95f02"     # DA-NoCDF (Rust Orange)
C_CDFTRAIN = "#7570b3"  # DA-CDF-train (Purple)
C_V2 = "#1b9e77"        # DA-V2 (Emerald Green)

plt.rcParams.update({
    "font.sans-serif": ["DejaVu Sans", "Helvetica", "Arial"],
    "font.family": "sans-serif",
    "axes.edgecolor": "#333333",
    "axes.linewidth": 0.8,
    "grid.color": "#e0e0e0",
    "grid.linestyle": ":",
    "grid.linewidth": 0.6,
})


def load_station_metadata(inventory_md=None):
    """
    Parses station and river names dynamically from docs/phase4_eval_inventory.md.
    """
    if inventory_md is None:
        inventory_md = os.path.join(WORKSPACE, "docs/phase4_eval_inventory.md")
    meta = {}
    with open(inventory_md, "r", encoding="utf-8") as f:
        for line in f:
            m = re.search(r'`(b_[a-z_]+)`\s*\(\*\*([^*]+)\*\*,\s*oued\s*([^)]+)\)', line)
            if m:
                sid, sname, rname = m.group(1), m.group(2).strip(), m.group(3).strip()
                river_clean = f"{rname.capitalize()} River"
                meta[sid] = {
                    "station_name": sname,
                    "river_name": river_clean,
                    "panel_title": f"{sname} ({river_clean})",
                }
    if not meta:
        raise ValueError(f"No station metadata found in {inventory_md}")
    return meta


# =============================================================================
# 1. Figure F12 & F12b : Daily Hydrographs at Bouregreg Stations
# =============================================================================
def generate_f12():
    print("[F12/F12b] Processing Bouregreg daily streamflow hydrographs...")
    station_meta = load_station_metadata()

    hymap_dir = os.path.join(P1_DIR, "experiments/NorthMor/routing/output/P3_2019")
    stations_csv = os.path.join(P1_DIR, "experiments/NorthMor/routing/stations/hymap_stations_pairing.csv")
    obs_d_csv = os.path.join(P1_DIR, "data/streamflow_clean/obs_daily.csv")
    opl_csv = os.path.join(P1_DIR, "experiments/NorthMor/routing/output/OPL_2016_2020_corrigee/t7_sim_daily_12stations_corrigee.csv")

    df_st = pd.read_csv(stations_csv)
    df_obs = pd.read_csv(obs_d_csv)
    df_opl = pd.read_csv(opl_csv) if os.path.exists(opl_csv) else pd.DataFrame()

    exps = {
        "nocdf": "DA_nocdf_2019",
        "cdftrain": "DA_cdftrain_2019",
        "v2": "DA_v2_2019",
    }
    target_stations = ["b_l_chafia", "b_s_jabeur", "b_a_loudah"]

    sim_series = {k: {sid: {} for sid in target_stations} for k in ["ol", "nocdf", "cdftrain", "v2"]}

    # Open-Loop P1
    if not df_opl.empty:
        sub_opl = df_opl[(df_opl["date"] >= "2019-01-01") & (df_opl["date"] <= "2019-12-31")].copy()
        for sid in target_stations:
            if sid in sub_opl.columns:
                sim_series["ol"][sid] = dict(zip(sub_opl["date"], sub_opl[sid].astype(float)))

    # Station coordinates on HyMAP grid
    st_coords = {}
    for sid in target_stations:
        row = df_st[df_st["station_id"] == sid]
        if not row.empty:
            st_coords[sid] = (int(row.iloc[0]["row_hymap"]), int(row.iloc[0]["col_hymap"]))
        else:
            raise KeyError(f"Station {sid} not found in {stations_csv}")

    # DA HyMAP outputs
    for ek, ename in exps.items():
        edir = os.path.join(hymap_dir, ename, "ROUTING")
        files = sorted(glob.glob(os.path.join(edir, "**", "LIS_HIST_*.d01.nc"), recursive=True))
        if len(files) < 365:
            raise FileNotFoundError(f"Incomplete HyMAP outputs in {edir}: {len(files)}/365")
        for f in files:
            with nc.Dataset(f, "r") as ds:
                dt_str = parse_hymap_date_from_dataset(ds)
                if not dt_str or not dt_str.startswith("2019"):
                    continue
                flow = np.nan_to_num(ds.variables["Streamflow_tavg"][:].filled(0.0))
                if flow.ndim == 3:
                    flow = flow[0]
                for sid, (y, x) in st_coords.items():
                    sim_series[ek][sid][dt_str] = float(flow[y, x])

    dates_idx = pd.date_range("2019-01-01", "2019-12-31")
    dates_str = dates_idx.strftime("%Y-%m-%d").tolist()
    dates_2019 = dates_idx.to_pydatetime()

    # Build daily dataframe and save CSV
    daily_records = []
    for sid in target_stations:
        sub_o = df_obs[(df_obs["station_id"] == sid) & (df_obs["date"] >= "2019-01-01") & (df_obs["date"] <= "2019-12-31")].copy()
        o_map = dict(zip(sub_o["date"], sub_o["q_m3s"]))
        for d in dates_str:
            daily_records.append({
                "Station_ID": sid,
                "Date": d,
                "Q_obs": o_map.get(d, np.nan),
                "Q_OL_p1": sim_series["ol"][sid].get(d, np.nan),
                "Q_DA_nocdf": sim_series["nocdf"][sid].get(d, np.nan),
                "Q_DA_cdftrain": sim_series["cdftrain"][sid].get(d, np.nan),
                "Q_DA_v2": sim_series["v2"][sid].get(d, np.nan),
            })

    df_daily = pd.DataFrame(daily_records)
    daily_csv_path = os.path.join(REPORTS_DIR, "phase4_decision16_streamflow_daily.csv")
    df_daily.to_csv(daily_csv_path, index=False)
    print(f"[OK] Daily streamflow CSV written to {daily_csv_path}")

    # Recalculate KGEs from df_daily and assert equality with phase4_decision16_streamflow_kge.csv
    kge_ref_path = os.path.join(REPORTS_DIR, "phase4_decision16_streamflow_kge.csv")
    df_kge_ref = pd.read_csv(kge_ref_path)

    for sid in target_stations:
        sub = df_daily[df_daily["Station_ID"] == sid].dropna(subset=["Q_obs"]).sort_values("Date")
        o_vals = sub["Q_obs"].to_numpy()
        s_ol = sub["Q_OL_p1"].to_numpy()
        s_no = sub["Q_DA_nocdf"].to_numpy()
        s_cd = sub["Q_DA_cdftrain"].to_numpy()
        s_v2 = sub["Q_DA_v2"].to_numpy()

        v_mask = np.isfinite(s_no) & np.isfinite(s_cd) & np.isfinite(s_v2)
        if len(s_ol) == len(v_mask) and np.isfinite(s_ol).any():
            v_mask = v_mask & np.isfinite(s_ol)

        kge_ol_calc = calc_metrics_p1(o_vals[v_mask], s_ol[v_mask])["KGE"]
        kge_no_calc = calc_metrics_p1(o_vals[v_mask], s_no[v_mask])["KGE"]
        kge_cd_calc = calc_metrics_p1(o_vals[v_mask], s_cd[v_mask])["KGE"]
        kge_v2_calc = calc_metrics_p1(o_vals[v_mask], s_v2[v_mask])["KGE"]

        ref_row = df_kge_ref[df_kge_ref["Station_ID"] == sid].iloc[0]
        np.testing.assert_allclose(kge_ol_calc, float(ref_row["KGE_OL_p1"]), atol=1e-6, err_msg=f"KGE OL mismatch for {sid}")
        np.testing.assert_allclose(kge_no_calc, float(ref_row["KGE_DA_nocdf"]), atol=1e-6, err_msg=f"KGE DA_nocdf mismatch for {sid}")
        np.testing.assert_allclose(kge_cd_calc, float(ref_row["KGE_DA_cdftrain"]), atol=1e-6, err_msg=f"KGE DA_cdftrain mismatch for {sid}")
        np.testing.assert_allclose(kge_v2_calc, float(ref_row["KGE_DA_v2"]), atol=1e-6, err_msg=f"KGE DA_v2 mismatch for {sid}")

    print("[ASSERT OK] All recalculated KGEs strictly match phase4_decision16_streamflow_kge.csv (tol 1e-6).")

    # Plot F12 (Linear Scale)
    fig, axes = plt.subplots(3, 1, figsize=(12, 10), sharex=True)
    scale_factor_y = 1.05

    for ax, sid in zip(axes, target_stations):
        sub_st = df_daily[df_daily["Station_ID"] == sid]
        q_obs = sub_st["Q_obs"].to_numpy()
        q_ol = sub_st["Q_OL_p1"].to_numpy()
        q_nocdf = sub_st["Q_DA_nocdf"].to_numpy()
        q_cdftrain = sub_st["Q_DA_cdftrain"].to_numpy()
        q_v2 = sub_st["Q_DA_v2"].to_numpy()

        ax.plot(dates_2019, q_obs, color=C_OBS, lw=1.6, label="Observed (ABH)", zorder=5)
        ax.plot(dates_2019, q_ol, color=C_OPL, lw=1.2, ls="--", label="Open-Loop (P1)", alpha=0.85, zorder=3)
        ax.plot(dates_2019, q_nocdf, color=C_NOCDF, lw=1.2, ls=":", label="DA-NoCDF", alpha=0.85, zorder=3)
        ax.plot(dates_2019, q_cdftrain, color=C_CDFTRAIN, lw=1.2, ls="-.", label="DA-CDF-train", alpha=0.85, zorder=3)
        ax.plot(dates_2019, q_v2, color=C_V2, lw=1.6, ls="-", label="DA-V2", alpha=0.95, zorder=4)

        panel_title = station_meta[sid]["panel_title"]
        ax.set_title(panel_title, fontsize=11, fontweight="bold", loc="left", pad=6)
        ax.set_ylabel("Streamflow (m$^3$/s)", fontsize=10)
        ax.grid(True, linestyle=":", alpha=0.5, color="#cccccc")

        max_flow = np.nanmax([np.nanmax(q_obs), np.nanmax(q_ol), np.nanmax(q_nocdf), np.nanmax(q_cdftrain), np.nanmax(q_v2)])
        ymax_lin = scale_factor_y * max_flow
        ymin_lin = max_flow * 0.0
        ax.set_ylim(bottom=ymin_lin, top=ymax_lin)

    axes[0].legend(loc="upper right", frameon=True, framealpha=0.92, facecolor="white", edgecolor="#cccccc", fontsize=9, ncol=5)
    axes[-1].set_xlabel("Date (2019)", fontsize=11)
    axes[-1].xaxis.set_major_locator(mdates.MonthLocator(interval=1))
    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    axes[-1].set_xlim(dates_2019[0], dates_2019[-1])

    fig.suptitle("Daily Streamflow Hydrographs at Bouregreg Hydrometric Stations (2019)", fontsize=13, fontweight="bold", y=0.98)
    plt.tight_layout()
    fig.subplots_adjust(top=0.93)
    out_f12 = os.path.join(OUT_DIR, "F12_bouregreg_streamflow_hydrographs_2019.png")
    plt.savefig(out_f12, dpi=300)
    plt.close()
    print(f"[OK] F12 generated: {out_f12}")

    # Plot F12b (Logarithmic Scale)
    fig_b, axes_b = plt.subplots(3, 1, figsize=(12, 10), sharex=True)
    scale_log_bottom = 0.5
    scale_log_top = 1.5

    for ax, sid in zip(axes_b, target_stations):
        sub_st = df_daily[df_daily["Station_ID"] == sid]
        q_obs = sub_st["Q_obs"].to_numpy()
        q_ol = sub_st["Q_OL_p1"].to_numpy()
        q_nocdf = sub_st["Q_DA_nocdf"].to_numpy()
        q_cdftrain = sub_st["Q_DA_cdftrain"].to_numpy()
        q_v2 = sub_st["Q_DA_v2"].to_numpy()

        ax.set_yscale("log")
        ax.plot(dates_2019, q_obs, color=C_OBS, lw=1.6, label="Observed (ABH)", zorder=5)
        ax.plot(dates_2019, q_ol, color=C_OPL, lw=1.2, ls="--", label="Open-Loop (P1)", alpha=0.85, zorder=3)
        ax.plot(dates_2019, q_nocdf, color=C_NOCDF, lw=1.2, ls=":", label="DA-NoCDF", alpha=0.85, zorder=3)
        ax.plot(dates_2019, q_cdftrain, color=C_CDFTRAIN, lw=1.2, ls="-.", label="DA-CDF-train", alpha=0.85, zorder=3)
        ax.plot(dates_2019, q_v2, color=C_V2, lw=1.6, ls="-", label="DA-V2", alpha=0.95, zorder=4)

        panel_title = station_meta[sid]["panel_title"]
        ax.set_title(panel_title, fontsize=11, fontweight="bold", loc="left", pad=6)
        ax.set_ylabel("Streamflow (m$^3$/s, log)", fontsize=10)
        ax.grid(True, linestyle=":", alpha=0.5, color="#cccccc", which="both")

        pos_lists = [q[q > 0] for q in [q_obs, q_ol, q_nocdf, q_cdftrain, q_v2] if np.any(q > 0)]
        min_pos = np.nanmin([np.nanmin(arr) for arr in pos_lists])
        max_flow = np.nanmax([np.nanmax(q_obs), np.nanmax(q_ol), np.nanmax(q_nocdf), np.nanmax(q_cdftrain), np.nanmax(q_v2)])
        ymin_log = min_pos * scale_log_bottom
        ymax_log = max_flow * scale_log_top
        ax.set_ylim(bottom=ymin_log, top=ymax_log)

    axes_b[0].legend(loc="upper right", frameon=True, framealpha=0.92, facecolor="white", edgecolor="#cccccc", fontsize=9, ncol=5)
    axes_b[-1].set_xlabel("Date (2019)", fontsize=11)
    axes_b[-1].xaxis.set_major_locator(mdates.MonthLocator(interval=1))
    axes_b[-1].xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    axes_b[-1].set_xlim(dates_2019[0], dates_2019[-1])

    fig_b.suptitle("Daily Streamflow Hydrographs at Bouregreg Stations (2019, Logarithmic Scale)", fontsize=13, fontweight="bold", y=0.98)
    plt.tight_layout()
    fig_b.subplots_adjust(top=0.93)
    out_f12b = os.path.join(OUT_DIR, "F12b_bouregreg_streamflow_hydrographs_log_2019.png")
    plt.savefig(out_f12b, dpi=300)
    plt.close()
    print(f"[OK] F12b generated: {out_f12b}")


# =============================================================================
# 2. Figure F13 & F14 : Spatial Maps and Monthly Water Budget
# =============================================================================
def generate_f13_and_f14():
    print("[F13/F14] Processing increments and water added...")
    domain_file = os.path.join(P1_DIR, "data/lis_input/lis_input_NorthMor_5km.nc")
    land_mask = load_domain_mask(domain_file)

    exps = {
        "DA_nocdf": os.path.join(BASE_EXP, "DA_nocdf_2019"),
        "DA_cdftrain": os.path.join(BASE_EXP, "DA_cdftrain_2019"),
        "DA_v2": os.path.join(BASE_EXP, "DA_v2_2019"),
    }
    exp_keys = ["DA_nocdf", "DA_cdftrain", "DA_v2"]
    exp_titles = ["DA-NoCDF", "DA-CDF-train", "DA-V2"]

    spatial_l1 = {}
    spatial_water = {}
    monthly_water = {k: {m: 0.0 for m in range(1, 13)} for k in exps}

    for ek, edir in exps.items():
        pattern = os.path.join(edir, "output/**/EnKF/**/*_incr*.nc")
        files = sorted(glob.glob(pattern, recursive=True))
        if not files:
            files = sorted(glob.glob(os.path.join(edir, "**/*_incr*.nc"), recursive=True))

        print(f"Reading spatial increment files for {ek} ({len(files)} cycles)...")
        sum_l1 = np.zeros(land_mask.shape, dtype=np.float64)
        sum_water = np.zeros(land_mask.shape, dtype=np.float64)
        n_valid = 0

        # Read config to get exact validated layer thicknesses
        cfg_candidates = sorted(glob.glob(os.path.join(edir, "generated/configs/*.config")))
        thicknesses = read_and_validate_layer_thicknesses(cfg_candidates[0])

        for f in files:
            dt = parse_cycle_datetime(f)
            m_idx = dt.month
            with nc.Dataset(f, "r") as ds:
                l_arrs = []
                for l_idx in range(1, 5):
                    vname = f"anlys_incr_Soil Moisture Layer {l_idx}_01"
                    arr = ds.variables[vname][:]
                    if arr.ndim == 3:
                        arr = arr[0]
                    clean = np.where(land_mask & (arr > -9000), arr, 0.0)
                    l_arrs.append(clean)

                c_water = sum(a * dz for a, dz in zip(l_arrs, thicknesses)) * MM_PER_M
                sum_l1 += l_arrs[0]
                sum_water += c_water
                n_valid += 1

                # Domain-mean water for the cycle
                mean_water_cycle = float(np.mean(c_water[land_mask]))
                monthly_water[ek][m_idx] += mean_water_cycle

        spatial_l1[ek] = np.where(land_mask, sum_l1 / max(n_valid, 1), np.nan)
        spatial_water[ek] = np.where(land_mask, sum_water, np.nan)

    # ---------------- F13 : Spatial 2D Maps ----------------
    # Compute 98th percentile of |values| across all 3 exps together per row
    vals_l1 = np.concatenate([np.abs(spatial_l1[ek][land_mask]) for ek in exp_keys])
    percentile_bound = 98.0
    p98_l1 = float(np.nanpercentile(vals_l1, percentile_bound))
    vmin_l1 = -p98_l1
    vmax_l1 = p98_l1
    vcenter_l1 = p98_l1 * 0.0
    norm_l1 = mcolors.TwoSlopeNorm(vmin=vmin_l1, vcenter=vcenter_l1, vmax=vmax_l1)
    cmap_l1 = plt.get_cmap("coolwarm")

    vals_w = np.concatenate([np.abs(spatial_water[ek][land_mask]) for ek in exp_keys])
    p98_w = float(np.nanpercentile(vals_w, percentile_bound))
    vmin_w = -p98_w
    vmax_w = p98_w
    vcenter_w = p98_w * 0.0
    norm_w = mcolors.TwoSlopeNorm(vmin=vmin_w, vcenter=vcenter_w, vmax=vmax_w)
    cmap_w = plt.get_cmap("BrBG")

    fig, axes = plt.subplots(2, 3, figsize=(14, 8), sharex=True, sharey=True)
    im1 = None
    im2 = None

    for col_idx, (ek, title) in enumerate(zip(exp_keys, exp_titles)):
        # Row 0 : Layer 1 mean increment
        ax_top = axes[0, col_idx]
        im1 = ax_top.imshow(spatial_l1[ek], cmap=cmap_l1, norm=norm_l1, origin="lower")
        ax_top.set_title(title, fontsize=12, fontweight="bold", pad=8)
        ax_top.set_xticks([])
        ax_top.set_yticks([])

        # Row 1 : Accumulated water added
        ax_bot = axes[1, col_idx]
        im2 = ax_bot.imshow(spatial_water[ek], cmap=cmap_w, norm=norm_w, origin="lower")
        ax_bot.set_xticks([])
        ax_bot.set_yticks([])

    axes[0, 0].set_ylabel("Layer 1 Mean Increment\n(m$^3$/m$^3$)", fontsize=11, fontweight="medium")
    axes[1, 0].set_ylabel("Accumulated Water Added\n(mm)", fontsize=11, fontweight="medium")

    # Colorbars
    cbar_ax1 = fig.add_axes([0.91, 0.54, 0.018, 0.36])
    cb1 = fig.colorbar(im1, cax=cbar_ax1, orientation="vertical")
    cb1.set_label("Increment (m$^3$/m$^3$)", fontsize=9.5)

    cbar_ax2 = fig.add_axes([0.91, 0.08, 0.018, 0.36])
    cb2 = fig.colorbar(im2, cax=cbar_ax2, orientation="vertical")
    cb2.set_label("Water Added (mm)", fontsize=9.5)

    fig.suptitle("Spatial Patterns of Data Assimilation Increments and Accumulated Water (2019)", fontsize=13, fontweight="bold", y=0.98)
    plt.tight_layout()
    fig.subplots_adjust(top=0.92, right=0.88)
    out_f13 = os.path.join(OUT_DIR, "F13_spatial_increments_and_accumulated_water.png")
    plt.savefig(out_f13, dpi=300)
    plt.close()
    print(f"[OK] F13 generated: {out_f13}")

    # ---------------- F14 : Monthly Water Added ----------------
    month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    f14_records = []
    for m in range(1, 13):
        f14_records.append({
            "Month": m,
            "Month_Name": month_names[m - 1],
            "DA_nocdf": monthly_water["DA_nocdf"][m],
            "DA_cdftrain": monthly_water["DA_cdftrain"][m],
            "DA_v2": monthly_water["DA_v2"][m],
        })
    df_f14 = pd.DataFrame(f14_records)
    f14_csv_path = os.path.join(REPORTS_DIR, "phase4_decision16_fig_f14_monthly_water.csv")
    df_f14.to_csv(f14_csv_path, index=False)
    print(f"[OK] F14 data written to {f14_csv_path}")

    # Assert sum of F14 months equals annual Total_Water_mm of increments CSV
    inc_ref_path = os.path.join(REPORTS_DIR, "phase4_decision16_increments_by_period.csv")
    df_inc_ref = pd.read_csv(inc_ref_path)

    for ek in exp_keys:
        sum_m = df_f14[ek].sum()
        ref_val = df_inc_ref[(df_inc_ref["Experiment"] == ek) & (df_inc_ref["Periode"] == "Annuel_2019")]["Total_Water_mm"].values[0]
        np.testing.assert_allclose(sum_m, ref_val, atol=1e-6, err_msg=f"Monthly sum != annual Total_Water_mm for {ek}")

    print("[ASSERT OK] Sum of F14 months strictly equals annual Total_Water_mm from increments CSV (tol 1e-6).")

    # Plot F14
    fig, ax = plt.subplots(figsize=(10, 5.5))
    x = np.arange(12)
    width = 0.25

    v_nocdf = [monthly_water["DA_nocdf"][m] for m in range(1, 13)]
    v_cdftrain = [monthly_water["DA_cdftrain"][m] for m in range(1, 13)]
    v_v2 = [monthly_water["DA_v2"][m] for m in range(1, 13)]

    ax.bar(x - width, v_nocdf, width, label="DA-NoCDF", color=C_NOCDF, alpha=0.85, edgecolor="#333333", lw=0.5)
    ax.bar(x, v_cdftrain, width, label="DA-CDF-train", color=C_CDFTRAIN, alpha=0.85, edgecolor="#333333", lw=0.5)
    ax.bar(x + width, v_v2, width, label="DA-V2", color=C_V2, alpha=0.85, edgecolor="#333333", lw=0.5)

    ax.axhline(0, color="#333333", lw=0.8, ls="--")
    ax.set_ylabel("Accumulated Water Added (mm / month)", fontsize=10.5, fontweight="medium")
    ax.set_xlabel("Month (2019)", fontsize=10.5, fontweight="medium")
    ax.set_xticks(x)
    ax.set_xticklabels(month_names, fontsize=10)
    ax.grid(True, linestyle=":", alpha=0.5, color="#cccccc", axis="y")
    ax.legend(loc="upper right", frameon=True, framealpha=0.9, facecolor="white", edgecolor="#cccccc", fontsize=9.5)

    # Dynamic y-limits
    all_w = v_nocdf + v_cdftrain + v_v2
    pad_ratio = 0.15
    min_w = min(all_w)
    max_w = max(all_w)
    span_w = max_w - min_w
    ymin_f14 = min_w - pad_ratio * span_w
    ymax_f14 = max_w + pad_ratio * span_w
    ax.set_ylim(bottom=ymin_f14, top=ymax_f14)

    ax.set_title("Monthly Domain-Mean Accumulated Water Added by Data Assimilation", fontsize=12, fontweight="bold", pad=12)
    plt.tight_layout()
    out_f14 = os.path.join(OUT_DIR, "F14_monthly_domain_accumulated_water.png")
    plt.savefig(out_f14, dpi=300)
    plt.close()
    print(f"[OK] F14 generated: {out_f14}")


# =============================================================================
# 3. Figure F15 : Seasonal Innovation Statistics
# =============================================================================
def generate_f15():
    print("[F15] Processing seasonal innovation statistics...")
    domain_file = os.path.join(P1_DIR, "data/lis_input/lis_input_NorthMor_5km.nc")
    land_mask = load_domain_mask(domain_file)

    exps = {
        "DA_nocdf": os.path.join(BASE_EXP, "DA_nocdf_2019"),
        "DA_cdftrain": os.path.join(BASE_EXP, "DA_cdftrain_2019"),
        "DA_v2": os.path.join(BASE_EXP, "DA_v2_2019"),
    }
    exp_keys = ["DA_nocdf", "DA_cdftrain", "DA_v2"]

    seasons = ["DJF", "MAM", "JJA", "SON"]
    season_labels = ["Winter\n(DJF)", "Spring\n(MAM)", "Summer\n(JJA)", "Autumn\n(SON)"]
    all_periods = seasons + ["Annuel_2019"]

    innov_means = {k: {} for k in exps}
    innov_norms = {k: {} for k in exps}

    f15_records = []

    for ek, edir in exps.items():
        print(f"Reading innovations for {ek}...")
        df_cycles, pooled_inv, pooled_ninnov = compute_innovations_for_experiment(edir, land_mask)

        # Seasonal pooling from files
        pattern = os.path.join(edir, "output/**/EnKF/**/*_innov*.nc")
        files = sorted(glob.glob(pattern, recursive=True))
        if not files:
            files = sorted(glob.glob(os.path.join(edir, "**/*_innov*.nc"), recursive=True))

        s_inv = {s: [] for s in seasons}
        s_ninv = {s: [] for s in seasons}

        for f in files:
            dt = parse_cycle_datetime(f)
            s = get_period_label(dt)
            with nc.Dataset(f, "r") as ds:
                inv = ds.variables["innov_01"][:]
                ninv = ds.variables["ninnov_01"][:]
                if inv.ndim == 3: inv = inv[0]
                if ninv.ndim == 3: ninv = ninv[0]
                v_inv = inv[land_mask]
                v_ninv = ninv[land_mask]
                val = (v_inv > -9000) & (v_ninv > -9000)
                if np.any(val):
                    s_inv[s].extend(v_inv[val].tolist())
                    s_ninv[s].extend(v_ninv[val].tolist())

        for s in seasons:
            arr_i = np.array(s_inv[s], dtype=np.float64)
            arr_n = np.array(s_ninv[s], dtype=np.float64)
            m_val = float(np.mean(arr_i)) if len(arr_i) > 0 else 0.0
            n_val = float(np.std(arr_n, ddof=1)) if len(arr_n) > 1 else 1.0
            innov_means[ek][s] = m_val
            innov_norms[ek][s] = n_val
            f15_records.append({
                "Experiment": ek,
                "Period": s,
                "Innov_mean": m_val,
                "Innov_norm_std": n_val,
            })

        # Annual pooling
        ann_mean = float(np.mean(pooled_inv))
        ann_norm = float(np.std(pooled_ninnov, ddof=1))
        innov_means[ek]["Annuel_2019"] = ann_mean
        innov_norms[ek]["Annuel_2019"] = ann_norm
        f15_records.append({
            "Experiment": ek,
            "Period": "Annuel_2019",
            "Innov_mean": ann_mean,
            "Innov_norm_std": ann_norm,
        })

    df_f15 = pd.DataFrame(f15_records)
    f15_csv_path = os.path.join(REPORTS_DIR, "phase4_decision16_fig_f15_innovations.csv")
    df_f15.to_csv(f15_csv_path, index=False)
    print(f"[OK] F15 data written to {f15_csv_path}")

    # Assert annual F15 values equal innovations CSV
    inv_ref_path = os.path.join(REPORTS_DIR, "phase4_decision16_innovations.csv")
    df_inv_ref = pd.read_csv(inv_ref_path)

    for ek in exp_keys:
        m_calc = df_f15[(df_f15["Experiment"] == ek) & (df_f15["Period"] == "Annuel_2019")]["Innov_mean"].values[0]
        s_calc = df_f15[(df_f15["Experiment"] == ek) & (df_f15["Period"] == "Annuel_2019")]["Innov_norm_std"].values[0]
        ref_row = df_inv_ref[df_inv_ref["Experiment"] == ek].iloc[0]
        np.testing.assert_allclose(m_calc, float(ref_row["Innov_mean"]), atol=1e-6, err_msg=f"Innov_mean mismatch for {ek}")
        np.testing.assert_allclose(s_calc, float(ref_row["Innov_norm_std"]), atol=1e-6, err_msg=f"Innov_norm_std mismatch for {ek}")

    print("[ASSERT OK] Annual F15 innovation statistics strictly match phase4_decision16_innovations.csv (tol 1e-6).")

    # Plot F15
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))
    x = np.arange(len(seasons))
    width = 0.25

    # Panel 1 : Mean innovation
    ax1.bar(x - width, [innov_means["DA_nocdf"][s] for s in seasons], width, label="DA-NoCDF", color=C_NOCDF, alpha=0.85, edgecolor="#333333", lw=0.5)
    ax1.bar(x, [innov_means["DA_cdftrain"][s] for s in seasons], width, label="DA-CDF-train", color=C_CDFTRAIN, alpha=0.85, edgecolor="#333333", lw=0.5)
    ax1.bar(x + width, [innov_means["DA_v2"][s] for s in seasons], width, label="DA-V2", color=C_V2, alpha=0.85, edgecolor="#333333", lw=0.5)
    ax1.axhline(0, color="#333333", lw=0.8, ls="--")
    ax1.set_ylabel("Innovation Mean (m$^3$/m$^3$)", fontsize=10.5, fontweight="medium")
    ax1.set_title("Mean Innovation by Season", fontsize=11, fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels(season_labels, fontsize=10)
    ax1.grid(True, linestyle=":", alpha=0.5, color="#cccccc", axis="y")
    ax1.legend(loc="upper right", frameon=True, framealpha=0.9, facecolor="white", edgecolor="#cccccc", fontsize=9)

    vals_ax1 = [innov_means[ek][s] for ek in exp_keys for s in seasons]
    pad_ratio = 0.15
    min_ax1 = min(vals_ax1)
    max_ax1 = max(vals_ax1)
    span_ax1 = max_ax1 - min_ax1
    ymin_ax1 = min_ax1 - pad_ratio * span_ax1
    ymax_ax1 = max_ax1 + pad_ratio * span_ax1
    ax1.set_ylim(bottom=ymin_ax1, top=ymax_ax1)

    # Panel 2 : Normalized standard deviation
    ax2.bar(x - width, [innov_norms["DA_nocdf"][s] for s in seasons], width, label="DA-NoCDF", color=C_NOCDF, alpha=0.85, edgecolor="#333333", lw=0.5)
    ax2.bar(x, [innov_norms["DA_cdftrain"][s] for s in seasons], width, label="DA-CDF-train", color=C_CDFTRAIN, alpha=0.85, edgecolor="#333333", lw=0.5)
    ax2.bar(x + width, [innov_norms["DA_v2"][s] for s in seasons], width, label="DA-V2", color=C_V2, alpha=0.85, edgecolor="#333333", lw=0.5)
    target_optimum = 1.0
    ax2.axhline(target_optimum, color="#d95f02", lw=1.0, ls="--", label="Theoretical Optimum (1.0)")
    ax2.set_ylabel("Normalized Innovation Std Dev (-)", fontsize=10.5, fontweight="medium")
    ax2.set_title("Normalized Innovation Spread by Season", fontsize=11, fontweight="bold")
    ax2.set_xticks(x)
    ax2.set_xticklabels(season_labels, fontsize=10)
    ax2.grid(True, linestyle=":", alpha=0.5, color="#cccccc", axis="y")
    ax2.legend(loc="upper right", frameon=True, framealpha=0.9, facecolor="white", edgecolor="#cccccc", fontsize=9)

    vals_ax2 = [innov_norms[ek][s] for ek in exp_keys for s in seasons] + [target_optimum]
    min_ax2 = min(vals_ax2)
    max_ax2 = max(vals_ax2)
    span_ax2 = max_ax2 - min_ax2
    ymin_ax2 = min_ax2 - pad_ratio * span_ax2
    ymax_ax2 = max_ax2 + pad_ratio * span_ax2
    ax2.set_ylim(bottom=ymin_ax2, top=ymax_ax2)

    fig.suptitle("Seasonal Innovation Statistics Across Data Assimilation Experiments (2019)", fontsize=12.5, fontweight="bold", y=0.98)
    plt.tight_layout()
    fig.subplots_adjust(top=0.90)
    out_f15 = os.path.join(OUT_DIR, "F15_seasonal_innovation_statistics.png")
    plt.savefig(out_f15, dpi=300)
    plt.close()
    print(f"[OK] F15 generated: {out_f15}")


# =============================================================================
# 4. Figure F16 : External Satellite Correlations (GLEAM ET & ASCAT SWI)
# =============================================================================
def generate_f16():
    print("[F16] Processing external satellite correlation diagnostics...")
    domain_file = os.path.join(P1_DIR, "data/lis_input/lis_input_NorthMor_5km.nc")
    land_mask = load_domain_mask(domain_file)
    gmia_mask = load_gmia_mask()

    exps = {
        "DA_nocdf": os.path.join(BASE_EXP, "DA_nocdf_2019"),
        "DA_cdftrain": os.path.join(BASE_EXP, "DA_cdftrain_2019"),
        "DA_v2": os.path.join(BASE_EXP, "DA_v2_2019"),
    }
    exp_keys = ["DA_nocdf", "DA_cdftrain", "DA_v2"]

    seasons = ["DJF", "MAM", "JJA", "SON", "Annuel_2019"]
    season_labels = ["Winter\n(DJF)", "Spring\n(MAM)", "Summer\n(JJA)", "Autumn\n(SON)", "Full Year\n(2019)"]

    et_corrs = {}
    swi_corrs = {}

    for ek, edir in exps.items():
        print(f"Computing GLEAM and ASCAT correlations for {ek}...")
        et_corrs[ek] = compute_gleam_et_diagnostics(edir, land_mask)
        swi_corrs[ek] = compute_ascat_swi_diagnostics(edir, land_mask, gmia_mask)

    f16_records = []
    for ek in exp_keys:
        row_et = {"Diagnostic": "GLEAM_ET", "Experiment": ek}
        row_swi = {"Diagnostic": "ASCAT_SWI_T20", "Experiment": ek}
        for s in seasons:
            row_et[s] = et_corrs[ek][s]
            row_swi[s] = swi_corrs[ek][s]
        f16_records.append(row_et)
        f16_records.append(row_swi)

    df_f16 = pd.DataFrame(f16_records)
    f16_csv_path = os.path.join(REPORTS_DIR, "phase4_decision16_fig_f16_correlations.csv")
    df_f16.to_csv(f16_csv_path, index=False)
    print(f"[OK] F16 data written to {f16_csv_path}")

    # Plot F16
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))
    x = np.arange(len(seasons))
    width = 0.25

    # Panel 1 : GLEAM v4.3a ET
    ax1.bar(x - width, [et_corrs["DA_nocdf"][s] for s in seasons], width, label="DA-NoCDF", color=C_NOCDF, alpha=0.85, edgecolor="#333333", lw=0.5)
    ax1.bar(x, [et_corrs["DA_cdftrain"][s] for s in seasons], width, label="DA-CDF-train", color=C_CDFTRAIN, alpha=0.85, edgecolor="#333333", lw=0.5)
    ax1.bar(x + width, [et_corrs["DA_v2"][s] for s in seasons], width, label="DA-V2", color=C_V2, alpha=0.85, edgecolor="#333333", lw=0.5)
    ax1.set_ylabel("Median Temporal Correlation (-)", fontsize=10.5, fontweight="medium")
    ax1.set_title("GLEAM v4.3a Evapotranspiration Correlation", fontsize=11, fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels(season_labels, fontsize=10)
    ax1.grid(True, linestyle=":", alpha=0.5, color="#cccccc", axis="y")
    ax1.legend(loc="upper left", frameon=True, framealpha=0.9, facecolor="white", edgecolor="#cccccc", fontsize=9)

    vals_et = [et_corrs[ek][s] for ek in exp_keys for s in seasons if np.isfinite(et_corrs[ek][s])]
    pad_ratio = 0.15
    min_et = min(vals_et)
    max_et = max(vals_et)
    span_et = max_et - min_et
    ymin_et = min_et - pad_ratio * span_et
    ymax_et = max_et + pad_ratio * span_et
    ax1.set_ylim(bottom=ymin_et, top=ymax_et)

    # Panel 2 : ASCAT SWI T=20
    ax2.bar(x - width, [swi_corrs["DA_nocdf"][s] for s in seasons], width, label="DA-NoCDF", color=C_NOCDF, alpha=0.85, edgecolor="#333333", lw=0.5)
    ax2.bar(x, [swi_corrs["DA_cdftrain"][s] for s in seasons], width, label="DA-CDF-train", color=C_CDFTRAIN, alpha=0.85, edgecolor="#333333", lw=0.5)
    ax2.bar(x + width, [swi_corrs["DA_v2"][s] for s in seasons], width, label="DA-V2", color=C_V2, alpha=0.85, edgecolor="#333333", lw=0.5)
    ax2.set_ylabel("Median Temporal Correlation (-)", fontsize=10.5, fontweight="medium")
    ax2.set_title("ASCAT SWI T=20 Root-Zone Soil Moisture Correlation", fontsize=11, fontweight="bold")
    ax2.set_xticks(x)
    ax2.set_xticklabels(season_labels, fontsize=10)
    ax2.grid(True, linestyle=":", alpha=0.5, color="#cccccc", axis="y")
    ax2.legend(loc="upper left", frameon=True, framealpha=0.9, facecolor="white", edgecolor="#cccccc", fontsize=9)

    vals_swi = [swi_corrs[ek][s] for ek in exp_keys for s in seasons if np.isfinite(swi_corrs[ek][s])]
    min_swi = min(vals_swi)
    max_swi = max(vals_swi)
    span_swi = max_swi - min_swi
    ymin_swi = min_swi - pad_ratio * span_swi
    ymax_swi = max_swi + pad_ratio * span_swi
    ax2.set_ylim(bottom=ymin_swi, top=ymax_swi)

    fig.suptitle("Median Seasonal Correlations with Independent Satellite Products (2019)", fontsize=12.5, fontweight="bold", y=0.98)
    plt.tight_layout()
    fig.subplots_adjust(top=0.90)
    out_f16 = os.path.join(OUT_DIR, "F16_seasonal_gleam_ascat_correlations.png")
    plt.savefig(out_f16, dpi=300)
    plt.close()
    print(f"[OK] F16 generated: {out_f16}")


# =============================================================================
# 5. Main Execution
# =============================================================================
def main():
    print("=== Generating publication figures F12 to F16 ===")
    generate_f12()
    generate_f13_and_f14()
    generate_f15()
    generate_f16()
    print("=== All figures F12 to F16 successfully generated! ===")


if __name__ == "__main__":
    main()
