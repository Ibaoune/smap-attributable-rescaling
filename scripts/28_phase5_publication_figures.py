#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/28_phase5_publication_figures.py

Generates the 4 English publication figures (300 dpi) for Phase 5 (Bloc 9)
and writes each figure's underlying dataset to a dedicated CSV in reports/.

Figures generated in figures/phase5/en/:
  9a. F17_offline_tradeoff_2020.png
      Offline RMSE vs OL (x) and anomaly correlation r_anom with raw SMAP (y)
      in 2020 for all Bloc 4 methods + V2_MLnoState on Pop3 (iii) and Pop4 (iv),
      with 95% spatial block-bootstrap error bars for V2 and B2-train.
      Data CSV: reports/phase5_fig_9a_tradeoff_2020.csv

  9b. F18_monthly_water_budget_2019.png
      Monthly domain water budget in 2019: gross proposed increments (W+, W-),
      net proposed increments (W_prop_net), actual applied water (W_app),
      and ENS_OL closure residual R(ENS_OL).
      Data CSV: reports/phase5_fig_9b_monthly_budget_2019.csv

  9c. F19_bouregreg_hydrographs_log_ensol_2019.png
      Daily log-scale hydrographs at the 3 Bouregreg stations (2019) for
      Obs, OL_p1, ENS_OL_2019, DA-NoCDF, DA-CDF-train, DA-V2.
      Imports readers and metrics from scripts/12_evaluate_decision16.py and
      scripts/19_evaluate_ens_ol_2019.py without modifying them, and asserts
      KGE reproduction to <= 1e-9 against reports/phase4_ens_ol_2019_streamflow.csv.
      Data CSV: reports/phase5_fig_9c_hydrographs_2019.csv

  9d. F20_domain_map_basins_gmia.png
      Two-panel NorthMor study-domain map: (a) elevation relief, Bouregreg
      and Upper Sebou catchment outlines (Bloc 1 masks / HyMAP delineation),
      and hydrometric stations (hymap_stations_pairing.csv); (b) FAO GMIA
      irrigated area fraction with catchment outlines and stations.
      Data CSVs: reports/phase5_fig_9d_domain_stations.csv,
                 reports/phase5_fig_9d_basins_summary.csv

Rules:
  - Zero hardcoded numeric axis limits (set_ylim, set_xlim, vmin, vmax).
  - Zero hardcoded scientific metrics; all numbers read from committed files.
"""

import os
import importlib.util

import numpy as np
import pandas as pd
import netCDF4 as nc
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import matplotlib.patches as mpatches
from matplotlib.lines import Line2D

# =============================================================================
# Paths & Dynamic Imports (read-only on scripts/12 and scripts/19 and P1)
# =============================================================================
WORKSPACE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
P1_DIR = "/home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/NoahMP_Morocco"

REPORTS_DIR = os.path.join(WORKSPACE, "reports")
FIG_DIR = os.path.join(WORKSPACE, "figures", "phase5", "en")

SCRIPT12_PATH = os.path.join(WORKSPACE, "scripts", "12_evaluate_decision16.py")
SCRIPT19_PATH = os.path.join(WORKSPACE, "scripts", "19_evaluate_ens_ol_2019.py")
DIAG_FLUX_PATH = os.path.join(P1_DIR, "experiments/NorthMor/routing/scripts/diagnostic_lalla_chafia_flux.py")

POP_CSV = os.path.join(REPORTS_DIR, "phase5_offline_populations.csv")
BOOT_CSV = os.path.join(REPORTS_DIR, "phase5_bootstrap.csv")
MLNOSTATE_CSV = os.path.join(REPORTS_DIR, "phase5_ml_nostate_metrics.csv")
BUDGET_CSV = os.path.join(REPORTS_DIR, "phase4_applied_water_2019.csv")
ENSOL_SF_CSV = os.path.join(REPORTS_DIR, "phase4_ens_ol_2019_streamflow.csv")

STATIC_NC = os.path.join(WORKSPACE, "data/interim/static/static_predictors.nc")
BOUREGREG_MASKS_NC = os.path.join(WORKSPACE, "data/interim/bouregreg_upstream_masks.nc")
LDT_HYMAP_NC = os.path.join(P1_DIR, "experiments/NorthMor/routing/ldt_hymap/lis_input_corrigee.d01.nc")
STATIONS_CSV = os.path.join(P1_DIR, "experiments/NorthMor/routing/stations/hymap_stations_pairing.csv")
HYMAP_DIR = os.path.join(P1_DIR, "experiments/NorthMor/routing/output/P3_2019")
OBS_DAILY_CSV = os.path.join(P1_DIR, "data/streamflow_clean/obs_daily.csv")
OPL_CSV = os.path.join(P1_DIR, "experiments/NorthMor/routing/output/OPL_2016_2020_corrigee/t7_sim_daily_12stations_corrigee.csv")

TARGET_BOUREGREG = ["b_l_chafia", "b_s_jabeur", "b_a_loudah"]
TOL_STRICT = 1e-9

# Consistent P3 publication palette
C_OBS = "#111111"
C_OPL = "#666666"
C_ENSOL = "#386cb0"
C_NOCDF = "#d95f02"
C_CDFTRAIN = "#7570b3"
C_V2 = "#1b9e77"

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
    "axes.edgecolor": "#333333",
    "axes.linewidth": 0.8,
    "xtick.direction": "out",
    "ytick.direction": "out",
    "savefig.facecolor": "white",
    "figure.facecolor": "white",
})


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# =============================================================================
# 9a. Offline Trade-off (2020): RMSE vs OL vs r_anom (Pop3 & Pop4)
# =============================================================================
def generate_fig_9a():
    print("[9a] Generating F17_offline_tradeoff_2020.png ...")
    df_pop = pd.read_csv(POP_CSV)
    df_boot = pd.read_csv(BOOT_CSV)
    df_mlns = pd.read_csv(MLNOSTATE_CSV)

    target_pops = [
        ("Pop3_Common7_Dec15", "(a) Population (iii): Common 7-Method Assimilable Set"),
        ("Pop4_Common2_V2_B2train", "(b) Population (iv): Common V2 ∩ B2-train Assimilable Set"),
    ]

    method_meta = {
        "B0_Raw":                 {"label": "B0 (Raw SMAP)",  "color": "#4d4d4d", "marker": "x", "size": 65,  "offset": (-8, -14), "ha": "right"},
        "B1_Climatology":         {"label": "B1 (Clim.)",     "color": "#a6761d", "marker": "P", "size": 70,  "offset": (8, -4),   "ha": "left"},
        "B2_CDF_Legacy":          {"label": "B2 (CDF full)",  "color": "#e7298a", "marker": "s", "size": 65,  "offset": (-8, 6),   "ha": "right"},
        "B2_train_CDF":           {"label": "B2-train (CDF)", "color": C_CDFTRAIN,"marker": "D", "size": 85,  "offset": (8, -14),  "ha": "left"},
        "LGB_V1_Removable":       {"label": "V1 (Remov.)",    "color": "#66a61e", "marker": "^", "size": 70,  "offset": (8, 5),    "ha": "left"},
        "V2_sansEtat":            {"label": "V2-noState",     "color": "#e6ab02", "marker": "v", "size": 70,  "offset": (-8, -12), "ha": "right"},
        "V2_MLnoState":           {"label": "V2-MLnoState",   "color": "#386cb0", "marker": "h", "size": 80,  "offset": (8, 4),    "ha": "left"},
        "LGB_V2_Rem_ContextRep":  {"label": "V2 (Proposed)",  "color": C_V2,      "marker": "*", "size": 170, "offset": (9, 8),    "ha": "left"},
        "LGB_V3_Rem_AllContext":  {"label": "V3 (All ctx.)",  "color": "#01665e", "marker": "p", "size": 75,  "offset": (-8, 6),   "ha": "right"},
        "ML_Full":                {"label": "ML-Full",        "color": "#b2182b", "marker": "o", "size": 68,  "offset": (-8, -10), "ha": "right"},
    }
    ordered_models = list(method_meta.keys())

    csv_rows = []
    fig, axes = plt.subplots(1, 2, figsize=(13.8, 5.9), sharey=True)

    all_y_vals = []
    panel_data = {}

    for pop_key, _ in target_pops:
        sub_p = df_pop[(df_pop["year"] == 2020) & (df_pop["population"] == pop_key)].copy()
        sub_m = df_mlns[(df_mlns["year"] == 2020) & (df_mlns["population"] == pop_key) & (df_mlns["model"] == "V2_MLnoState")].copy()
        sub_b = df_boot[(df_boot["year"] == 2020) & (df_boot["population"] == pop_key)].iloc[0]

        assert len(sub_p) == 9, f"Expected 9 Bloc 4 models for 2020 {pop_key}, got {len(sub_p)}"
        assert len(sub_m) == 1, f"Expected 1 V2_MLnoState row for 2020 {pop_key}, got {len(sub_m)}"

        # Assertions verifying exact consistency between offline populations and bootstrap table
        row_v2 = sub_p[sub_p["model"] == "LGB_V2_Rem_ContextRep"].iloc[0]
        row_b2 = sub_p[sub_p["model"] == "B2_train_CDF"].iloc[0]
        row_mlns = sub_m.iloc[0]
        assert int(row_mlns["n_obs"]) == int(row_v2["n_obs"]), (
            f"n_obs mismatch V2_MLnoState ({row_mlns['n_obs']}) vs V2 ({row_v2['n_obs']}) on {pop_key}"
        )
        np.testing.assert_allclose(float(row_v2["rmse"]), float(sub_b["v2_rmse"]), atol=TOL_STRICT)
        np.testing.assert_allclose(float(row_b2["rmse"]), float(sub_b["b2train_rmse"]), atol=TOL_STRICT)
        np.testing.assert_allclose(float(row_v2["r_anom_with_smap_raw"]), float(sub_b["v2_r_anom"]), atol=TOL_STRICT)
        np.testing.assert_allclose(float(row_b2["r_anom_with_smap_raw"]), float(sub_b["b2train_r_anom"]), atol=TOL_STRICT)

        combined = pd.concat([sub_p, sub_m], ignore_index=True)
        panel_rows = []
        for mkey in ordered_models:
            r = combined[combined["model"] == mkey].iloc[0]
            rec = {
                "year": 2020,
                "population": pop_key,
                "model": mkey,
                "display_label": method_meta[mkey]["label"],
                "n_obs": int(r["n_obs"]),
                "bias": float(r["bias"]),
                "rmse": float(r["rmse"]),
                "ubrmse": float(r["ubrmse"]),
                "r_anom_with_smap_raw": float(r["r_anom_with_smap_raw"]),
                "rmse_ci95_low": np.nan,
                "rmse_ci95_high": np.nan,
                "r_anom_ci95_low": np.nan,
                "r_anom_ci95_high": np.nan,
            }
            if mkey == "LGB_V2_Rem_ContextRep":
                rec["rmse_ci95_low"] = float(sub_b["v2_rmse_ci95_low"])
                rec["rmse_ci95_high"] = float(sub_b["v2_rmse_ci95_high"])
                rec["r_anom_ci95_low"] = float(sub_b["v2_r_anom_ci95_low"])
                rec["r_anom_ci95_high"] = float(sub_b["v2_r_anom_ci95_high"])
            elif mkey == "B2_train_CDF":
                rec["rmse_ci95_low"] = float(sub_b["b2train_rmse_ci95_low"])
                rec["rmse_ci95_high"] = float(sub_b["b2train_rmse_ci95_high"])
                rec["r_anom_ci95_low"] = float(sub_b["b2train_r_anom_ci95_low"])
                rec["r_anom_ci95_high"] = float(sub_b["b2train_r_anom_ci95_high"])
            panel_rows.append(rec)
            csv_rows.append(rec)
            all_y_vals.append(rec["r_anom_with_smap_raw"])
            if np.isfinite(rec["r_anom_ci95_low"]):
                all_y_vals.extend([rec["r_anom_ci95_low"], rec["r_anom_ci95_high"]])

        panel_data[pop_key] = pd.DataFrame(panel_rows)

    df_out = pd.DataFrame(csv_rows)
    out_csv = os.path.join(REPORTS_DIR, "phase5_fig_9a_tradeoff_2020.csv")
    df_out.to_csv(out_csv, index=False)
    print(f"[OK] Wrote {out_csv} ({len(df_out)} rows)")

    # Dynamic shared y-limits (zero hardcoded numeric limits)
    y_min_raw = float(np.nanmin(all_y_vals))
    y_max_raw = float(np.nanmax(all_y_vals))
    y_span = y_max_raw - y_min_raw
    pad_y_low = 0.08 * y_span
    pad_y_high = 0.07 * y_span
    ymin_shared = y_min_raw - pad_y_low
    ymax_shared = y_max_raw + pad_y_high

    for ax, (pop_key, panel_title) in zip(axes, target_pops):
        df_p = panel_data[pop_key]
        n_obs_val = int(df_p["n_obs"].iloc[0])

        x_vals_panel = []
        for _, row in df_p.iterrows():
            mkey = row["model"]
            st = method_meta[mkey]
            x = row["rmse"]
            y = row["r_anom_with_smap_raw"]
            x_vals_panel.append(x)

            # Error bars for V2 and B2-train
            if np.isfinite(row["rmse_ci95_low"]):
                xerr = np.array([[x - row["rmse_ci95_low"]], [row["rmse_ci95_high"] - x]])
                yerr = np.array([[y - row["r_anom_ci95_low"]], [row["r_anom_ci95_high"] - y]])
                x_vals_panel.extend([row["rmse_ci95_low"], row["rmse_ci95_high"]])
                ax.errorbar(
                    x, y, xerr=xerr, yerr=yerr,
                    fmt="none", ecolor=st["color"], elinewidth=1.6,
                    capsize=3.5, capthick=1.3, alpha=0.9, zorder=4
                )

            edge = "black" if st["marker"] != "x" else None
            lw = 0.8 if st["marker"] != "x" else 1.8
            ax.scatter(
                x, y, s=st["size"], c=st["color"], marker=st["marker"],
                edgecolors=edge, linewidths=lw, zorder=5, label=st["label"]
            )

            # Per-panel fine offset adjustment so labels never overlap
            dx, dy = st["offset"]
            ha = st["ha"]
            if pop_key == "Pop3_Common7_Dec15":
                if mkey == "B1_Climatology":
                    dx, dy, ha = -8, -4, "right"
                elif mkey == "LGB_V1_Removable":
                    dx, dy, ha = 8, 3, "left"
                elif mkey == "V2_sansEtat":
                    dx, dy, ha = 8, -9, "left"
                elif mkey == "B2_CDF_Legacy":
                    dx, dy, ha = 8, 4, "left"
                elif mkey == "ML_Full":
                    dx, dy, ha = -7, -12, "right"
                elif mkey == "B2_train_CDF":
                    dx, dy, ha = 8, -12, "left"
            else:
                if mkey == "B1_Climatology":
                    dx, dy, ha = -8, -4, "right"
                elif mkey == "LGB_V1_Removable":
                    dx, dy, ha = 8, 4, "left"
                elif mkey == "V2_sansEtat":
                    dx, dy, ha = 8, -8, "left"
                elif mkey == "B2_CDF_Legacy":
                    dx, dy, ha = 0, 11, "center"
                elif mkey == "ML_Full":
                    dx, dy, ha = 0, 11, "center"
                elif mkey == "B2_train_CDF":
                    dx, dy, ha = 8, -12, "left"

            fontw = "bold" if mkey in ("LGB_V2_Rem_ContextRep", "B2_train_CDF", "V2_MLnoState") else "normal"
            ax.annotate(
                st["label"], xy=(x, y), xytext=(dx, dy),
                textcoords="offset points", fontsize=8.5, fontweight=fontw,
                color=st["color"] if fontw == "bold" else "#222222",
                ha=ha, va="center", zorder=6
            )

        x_min_p = float(np.nanmin(x_vals_panel))
        x_max_p = float(np.nanmax(x_vals_panel))
        x_span_p = x_max_p - x_min_p
        xmin_p = x_min_p - 0.14 * x_span_p
        xmax_p = x_max_p + 0.14 * x_span_p

        ax.set_xlim(xmin_p, xmax_p)
        ax.set_ylim(ymin_shared, ymax_shared)
        ax.set_title(f"{panel_title}\n(2020 sealed test; N = {n_obs_val:,})", fontsize=10.5, fontweight="bold", pad=8)
        ax.set_xlabel("RMSE vs Open-Loop (m$^3$/m$^3$)  [lower is better]", fontsize=10)
        ax.grid(True, linestyle=":", alpha=0.55, color="#cccccc")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

    axes[0].set_ylabel("Anomaly correlation $r_{\\mathrm{anom}}$ with raw SMAP (-)  [higher is better]", fontsize=10)

    fig.suptitle(
        "Offline Rescaling Trade-off in 2020: Fidelity to Raw SMAP Anomalies vs Open-Loop Proximity\n"
        "(Error bars: 95% spatial 1° block-bootstrap CI, B = 1,000, on V2 and B2-train)",
        fontsize=12, fontweight="bold", y=0.98
    )
    plt.tight_layout(rect=[0.0, 0.0, 1.0, 0.91])
    out_png = os.path.join(FIG_DIR, "F17_offline_tradeoff_2020.png")
    plt.savefig(out_png, dpi=300)
    plt.close(fig)
    print(f"[OK] Saved {out_png}")


# =============================================================================
# 9b. Monthly Domain Water Budget (2019): Proposed (net, W+, W-) vs Applied & R(ENS_OL)
# =============================================================================
def generate_fig_9b():
    print("[9b] Generating F18_monthly_water_budget_2019.png ...")
    df = pd.read_csv(BUDGET_CSV)
    months = [f"2019-{m:02d}" for m in range(1, 13)]
    month_labels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

    da_runs = [
        ("DA_nocdf", "DA-NoCDF", C_NOCDF),
        ("DA_cdftrain", "DA-CDF-train", C_CDFTRAIN),
        ("DA_v2", "DA-V2", C_V2),
    ]

    # Assert sum of monthly values matches Annuel_2019 to <= 1e-9
    for rkey in ["ENS_OL_2019", "DA_nocdf", "DA_cdftrain", "DA_v2"]:
        sub_m = df[(df["Run"] == rkey) & (df["Periode"].isin(months))]
        row_a = df[(df["Run"] == rkey) & (df["Periode"] == "Annuel_2019")].iloc[0]
        assert len(sub_m) == 12, f"Expected 12 monthly rows for {rkey}"
        np.testing.assert_allclose(float(sub_m["R_mm"].sum()), float(row_a["R_mm"]), atol=TOL_STRICT)
        if rkey != "ENS_OL_2019":
            for col in ["W_app_mm", "W_prop_net_mm", "W_prop_pos_mm", "W_prop_neg_mm"]:
                np.testing.assert_allclose(float(sub_m[col].sum()), float(row_a[col]), atol=TOL_STRICT)

    # Export clean CSV backing Figure 9b
    keep_cols = [
        "Periode", "Run", "N_jours", "N_cycles_DA",
        "R_mm", "W_app_mm", "W_prop_net_mm", "W_prop_pos_mm", "W_prop_neg_mm",
        "W_prop_abs_mm", "Gap_prop_minus_app_mm",
    ]
    df_out = df[keep_cols].copy()
    out_csv = os.path.join(REPORTS_DIR, "phase5_fig_9b_monthly_budget_2019.csv")
    df_out.to_csv(out_csv, index=False)
    print(f"[OK] Wrote {out_csv} ({len(df_out)} rows)")

    x = np.arange(len(months), dtype=float)
    bar_w = 0.25

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12.6, 8.4), sharex=True)

    # Panel (a): Gross proposed increments W+ and W-
    y1_vals = []
    for i, (rkey, rlab, col) in enumerate(da_runs):
        sub_m = df[(df["Run"] == rkey) & (df["Periode"].isin(months))].set_index("Periode").loc[months]
        row_a = df[(df["Run"] == rkey) & (df["Periode"] == "Annuel_2019")].iloc[0]
        w_pos = sub_m["W_prop_pos_mm"].to_numpy()
        w_neg = sub_m["W_prop_neg_mm"].to_numpy()
        y1_vals.extend(w_pos.tolist())
        y1_vals.extend(w_neg.tolist())

        offset = (i - 1) * bar_w
        ann_pos = float(row_a["W_prop_pos_mm"])
        ann_neg = float(row_a["W_prop_neg_mm"])
        ax1.bar(
            x + offset, w_pos, width=bar_w, color=col, alpha=0.85,
            edgecolor="#222222", linewidth=0.5,
            label=f"{rlab}  (annual $W^+$ = +{ann_pos:.1f}, $W^-$ = {ann_neg:.1f} mm)"
        )
        ax1.bar(
            x + offset, w_neg, width=bar_w, color=col, alpha=0.40,
            edgecolor=col, linewidth=0.8, hatch="///"
        )

    ax1.axhline(0.0, color="#222222", linewidth=0.9, zorder=3)
    y1_min = float(np.nanmin(y1_vals))
    y1_max = float(np.nanmax(y1_vals))
    y1_span = y1_max - y1_min
    ymin_1 = y1_min - 0.14 * y1_span
    ymax_1 = y1_max + 0.36 * y1_span
    ax1.set_ylim(ymin_1, ymax_1)
    ax1.set_ylabel("Gross proposed increments\n$W^+$ (solid) and $W^-$ (hatched) [mm/month]", fontsize=10)
    ax1.set_title("(a) Monthly Gross Positive ($W^+$) and Negative ($W^-$) Proposed Analysis Increments (Domain Land Mean)", fontsize=10.5, fontweight="bold", loc="left", pad=6)
    ax1.grid(True, axis="y", linestyle=":", alpha=0.55, color="#cccccc")
    ax1.legend(loc="upper right", fontsize=8.5, frameon=True, framealpha=0.92, facecolor="white", edgecolor="#cccccc")
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Panel (b): Net proposed increments (dashed) vs Applied water W_app (solid) + R(ENS_OL) (bars)
    sub_ens = df[(df["Run"] == "ENS_OL_2019") & (df["Periode"].isin(months))].set_index("Periode").loc[months]
    row_ens_a = df[(df["Run"] == "ENS_OL_2019") & (df["Periode"] == "Annuel_2019")].iloc[0]
    r_ens = sub_ens["R_mm"].to_numpy()
    ann_r_ens = float(row_ens_a["R_mm"])

    y2_vals = r_ens.tolist()
    ax2.bar(
        x, r_ens, width=0.58, color="#bdbdbd", alpha=0.50, edgecolor="#636363", linewidth=0.7,
        label=f"$R$(ENS_OL) closure residual  (annual = +{ann_r_ens:.1f} mm)", zorder=2
    )

    for rkey, rlab, col in da_runs:
        sub_m = df[(df["Run"] == rkey) & (df["Periode"].isin(months))].set_index("Periode").loc[months]
        row_a = df[(df["Run"] == rkey) & (df["Periode"] == "Annuel_2019")].iloc[0]
        w_app = sub_m["W_app_mm"].to_numpy()
        w_net = sub_m["W_prop_net_mm"].to_numpy()
        y2_vals.extend(w_app.tolist())
        y2_vals.extend(w_net.tolist())

        ann_app = float(row_a["W_app_mm"])
        ann_net = float(row_a["W_prop_net_mm"])
        ax2.plot(
            x, w_app, color=col, lw=2.0, ls="-", marker="o", ms=5.5, zorder=5,
            label=f"{rlab} applied $W_{{\\mathrm{{app}}}}$  (annual = {ann_app:+.1f} mm)"
        )
        ax2.plot(
            x, w_net, color=col, lw=1.4, ls="--", marker="^", ms=5.0,
            markerfacecolor="white", markeredgewidth=1.2, zorder=4,
            label=f"{rlab} net proposed $W_{{\\mathrm{{prop,net}}}}$  (annual = {ann_net:+.1f} mm)"
        )

    ax2.axhline(0.0, color="#222222", linewidth=0.9, zorder=3)
    y2_min = float(np.nanmin(y2_vals))
    y2_max = float(np.nanmax(y2_vals))
    y2_span = y2_max - y2_min
    ymin_2 = y2_min - 0.14 * y2_span
    ymax_2 = y2_max + 0.30 * y2_span
    ax2.set_ylim(ymin_2, ymax_2)

    xmin_b = float(x[0] - 0.6)
    xmax_b = float(x[-1] + 0.6)
    ax2.set_xlim(xmin_b, xmax_b)
    ax2.set_xticks(x)
    ax2.set_xticklabels(month_labels, fontsize=10)
    ax2.set_xlabel("Month (2019)", fontsize=10.5)
    ax2.set_ylabel("Net water flux [mm/month]", fontsize=10)
    ax2.set_title("(b) Net Proposed Increments ($W_{\\mathrm{prop,net}}$), Applied Water ($W_{\\mathrm{app}} = R_{\\mathrm{DA}} - R_{\\mathrm{ENS\\_OL}}$), and $R(\\mathrm{ENS\\_OL})$", fontsize=10.5, fontweight="bold", loc="left", pad=6)
    ax2.grid(True, axis="y", linestyle=":", alpha=0.55, color="#cccccc")
    ax2.legend(loc="lower right", ncol=2, fontsize=8.0, frameon=True, framealpha=0.92, facecolor="white", edgecolor="#cccccc")
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.suptitle("Domain-Mean Monthly Water Budget of SMAP Soil Moisture Assimilation (2019)", fontsize=12.5, fontweight="bold", y=0.98)
    plt.tight_layout(rect=[0.0, 0.0, 1.0, 0.94])
    out_png = os.path.join(FIG_DIR, "F18_monthly_water_budget_2019.png")
    plt.savefig(out_png, dpi=300)
    plt.close(fig)
    print(f"[OK] Saved {out_png}")


# =============================================================================
# 9c. Log-Scale Daily Hydrographs at the 3 Bouregreg Stations (with ENS_OL)
# =============================================================================
def generate_fig_9c():
    print("[9c] Generating F19_bouregreg_hydrographs_log_ensol_2019.png ...")
    ed16 = load_module("evaluate_decision16", SCRIPT12_PATH)
    ev19 = load_module("evaluate_ens_ol_2019", SCRIPT19_PATH)

    df_stations = pd.read_csv(STATIONS_CSV)
    df_obs_d = pd.read_csv(OBS_DAILY_CSV)
    df_opl = pd.read_csv(OPL_CSV)
    df_ref = pd.read_csv(ENSOL_SF_CSV)

    df_opl_2019 = df_opl[(df_opl["date"] >= "2019-01-01") & (df_opl["date"] <= "2019-12-31")].copy()
    ol_series = {
        sid: dict(zip(df_opl_2019["date"], df_opl_2019[sid].astype(float)))
        for sid in TARGET_BOUREGREG
    }
    ens_series, _ = ev19.read_hymap_series_for_experiment(HYMAP_DIR, "ENS_OL_2019", df_stations)
    nocdf_series, _ = ev19.read_hymap_series_for_experiment(HYMAP_DIR, "DA_nocdf_2019", df_stations)
    cdf_series, _ = ev19.read_hymap_series_for_experiment(HYMAP_DIR, "DA_cdftrain_2019", df_stations)
    v2_series, _ = ev19.read_hymap_series_for_experiment(HYMAP_DIR, "DA_v2_2019", df_stations)

    dates_idx = pd.date_range("2019-01-01", "2019-12-31")
    dates_str = dates_idx.strftime("%Y-%m-%d").tolist()
    dates_py = dates_idx.to_pydatetime()

    records = []
    for sid in TARGET_BOUREGREG:
        sub_o = df_obs_d[
            (df_obs_d["station_id"] == sid)
            & (df_obs_d["date"] >= "2019-01-01")
            & (df_obs_d["date"] <= "2019-12-31")
        ]
        o_map = dict(zip(sub_o["date"], sub_o["q_m3s"]))
        for d in dates_str:
            records.append({
                "Station_ID": sid,
                "Date": d,
                "Q_obs": o_map.get(d, np.nan),
                "Q_OL_p1": ol_series[sid].get(d, np.nan),
                "Q_ENS_OL_2019": ens_series[sid].get(d, np.nan),
                "Q_DA_nocdf": nocdf_series[sid].get(d, np.nan),
                "Q_DA_cdftrain": cdf_series[sid].get(d, np.nan),
                "Q_DA_v2": v2_series[sid].get(d, np.nan),
            })

    df_daily = pd.DataFrame(records)
    out_csv = os.path.join(REPORTS_DIR, "phase5_fig_9c_hydrographs_2019.csv")
    df_daily.to_csv(out_csv, index=False)
    print(f"[OK] Wrote {out_csv} ({len(df_daily)} rows)")

    # Strict assertion: reproduce KGE, r, alpha, beta, PBIAS in phase4_ens_ol_2019_streamflow.csv <= 1e-9
    run_cols = [
        ("OL_p1", "Q_OL_p1"),
        ("ENS_OL_2019", "Q_ENS_OL_2019"),
        ("DA_nocdf", "Q_DA_nocdf"),
        ("DA_cdftrain", "Q_DA_cdftrain"),
        ("DA_v2", "Q_DA_v2"),
    ]
    max_diff = 0.0
    metrics_cache = {}
    for sid in TARGET_BOUREGREG:
        sub = df_daily[df_daily["Station_ID"] == sid].dropna(subset=["Q_obs"]).sort_values("Date")
        o_vals = sub["Q_obs"].to_numpy()
        ref_row = df_ref[df_ref["Station_ID"] == sid].iloc[0]
        metrics_cache[sid] = {}
        for rk, col in run_cols:
            m = ed16.calc_metrics_p1(o_vals, sub[col].to_numpy())
            metrics_cache[sid][rk] = m
            for mk in ["KGE", "r", "alpha", "beta", "PBIAS"]:
                diff = abs(float(m[mk]) - float(ref_row[f"{mk}_{rk}"]))
                max_diff = max(max_diff, diff)
                assert diff <= TOL_STRICT, f"Metric mismatch {sid}/{rk}/{mk}: {m[mk]} vs {ref_row[f'{mk}_{rk}']}"
    print(f"[ASSERT OK] Fig 9c streamflow metrics match {ENSOL_SF_CSV} (max_diff={max_diff:.3e} <= {TOL_STRICT:.0e})")

    st_lookup = df_stations.set_index("station_id")

    fig, axes = plt.subplots(3, 1, figsize=(12.6, 10.6), sharex=True)
    log_pad_low = 0.5
    log_pad_high = 1.6

    for ax, sid in zip(axes, TARGET_BOUREGREG):
        sub_st = df_daily[df_daily["Station_ID"] == sid]
        q_obs = sub_st["Q_obs"].to_numpy()
        q_ol = sub_st["Q_OL_p1"].to_numpy()
        q_ens = sub_st["Q_ENS_OL_2019"].to_numpy()
        q_no = sub_st["Q_DA_nocdf"].to_numpy()
        q_cd = sub_st["Q_DA_cdftrain"].to_numpy()
        q_v2 = sub_st["Q_DA_v2"].to_numpy()

        ax.set_yscale("log")
        ax.plot(dates_py, q_obs, color=C_OBS, lw=1.7, ls="-", label="Observed (ABH)", zorder=6)
        ax.plot(dates_py, q_ol, color=C_OPL, lw=1.3, ls="--", label="OL (P1 deterministic)", alpha=0.90, zorder=3)
        ax.plot(dates_py, q_ens, color=C_ENSOL, lw=1.5, ls="-", label="ENS_OL (20-member)", alpha=0.90, zorder=4)
        ax.plot(dates_py, q_no, color=C_NOCDF, lw=1.2, ls=":", label="DA-NoCDF", alpha=0.90, zorder=3)
        ax.plot(dates_py, q_cd, color=C_CDFTRAIN, lw=1.2, ls="-.", label="DA-CDF-train", alpha=0.90, zorder=3)
        ax.plot(dates_py, q_v2, color=C_V2, lw=1.6, ls="-", label="DA-V2", alpha=0.95, zorder=5)

        st_row = st_lookup.loc[sid]
        area_km2 = float(st_row["aire_hymap_km2"])
        st_name = str(st_row["nom"])
        m_s = metrics_cache[sid]
        title_str = (
            f"{st_name} ({sid}, Bouregreg, HyMAP area = {area_km2:.0f} km$^2$)  —  "
            f"KGE: OL={m_s['OL_p1']['KGE']:.2f}, ENS_OL={m_s['ENS_OL_2019']['KGE']:.2f}, "
            f"NoCDF={m_s['DA_nocdf']['KGE']:.2f}, CDF-tr={m_s['DA_cdftrain']['KGE']:.2f}, V2={m_s['DA_v2']['KGE']:.2f}"
        )
        ax.set_title(title_str, fontsize=9.8, fontweight="bold", loc="left", pad=6)
        ax.set_ylabel("Streamflow (m$^3$/s, log)", fontsize=10)
        ax.grid(True, which="both", linestyle=":", alpha=0.5, color="#cccccc")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

        pos_lists = [arr[arr > 0] for arr in [q_obs, q_ol, q_ens, q_no, q_cd, q_v2] if np.any(arr > 0)]
        min_pos = float(np.nanmin([np.nanmin(arr) for arr in pos_lists]))
        max_pos = float(np.nanmax([np.nanmax(arr) for arr in pos_lists]))
        ymin_log = min_pos * log_pad_low
        ymax_log = max_pos * log_pad_high
        ax.set_ylim(bottom=ymin_log, top=ymax_log)

    handles_c, labels_c = axes[0].get_legend_handles_labels()
    fig.legend(
        handles_c, labels_c, loc="upper center", ncol=6, fontsize=8.8,
        frameon=True, framealpha=0.95, facecolor="white", edgecolor="#cccccc",
        bbox_to_anchor=(0.5, 0.945)
    )
    axes[-1].set_xlabel("Date (2019)", fontsize=10.5)
    axes[-1].xaxis.set_major_locator(mdates.MonthLocator(interval=1))
    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    x_date_min = dates_py[0]
    x_date_max = dates_py[-1]
    axes[-1].set_xlim(x_date_min, x_date_max)

    fig.suptitle(
        "Daily Streamflow Hydrographs at the Three Bouregreg Stations (2019, Logarithmic Scale)",
        fontsize=12.5, fontweight="bold", y=0.985
    )
    plt.tight_layout(rect=[0.0, 0.0, 1.0, 0.905])
    out_png = os.path.join(FIG_DIR, "F19_bouregreg_hydrographs_log_ensol_2019.png")
    plt.savefig(out_png, dpi=300)
    plt.close(fig)
    print(f"[OK] Saved {out_png}")


# =============================================================================
# 9d. Domain Map: Elevation, Bouregreg & Sebou Catchments, Stations, GMIA
# =============================================================================
def generate_fig_9d():
    print("[9d] Generating F20_domain_map_basins_gmia.png ...")
    diag_mod = load_module("diagnostic_lalla_chafia_flux", DIAG_FLUX_PATH)
    get_catchment_cells = diag_mod.get_catchment_cells

    df_st = pd.read_csv(STATIONS_CSV)

    with nc.Dataset(STATIC_NC, "r") as ds_s:
        lat_l = np.asarray(ds_s["lat"][:], dtype=np.float64)
        lon_l = np.asarray(ds_s["lon"][:], dtype=np.float64)
        elev = np.asarray(ds_s["elevation"][:], dtype=np.float64)
        gmia_frac = np.asarray(ds_s["irrigfrac_gmia"][:], dtype=np.float64)
        landmask = np.asarray(ds_s["landmask"][:], dtype=np.int32) == 1

    with nc.Dataset(BOUREGREG_MASKS_NC, "r") as ds_b:
        lat_h = np.asarray(ds_b["lat_hymap"][:], dtype=np.float64)
        lon_h = np.asarray(ds_b["lon_hymap"][:], dtype=np.float64)
        mask_bouregreg = {}
        for sid in TARGET_BOUREGREG:
            mask_bouregreg[sid] = np.asarray(ds_b[f"mask_hymap_{sid}"][:], dtype=np.int8)

    # Union of the 3 evaluated Bouregreg catchment masks (from Bloc 1)
    mask_bourg_union = np.zeros_like(mask_bouregreg[TARGET_BOUREGREG[0]], dtype=np.int8)
    for sid in TARGET_BOUREGREG:
        mask_bourg_union = np.maximum(mask_bourg_union, mask_bouregreg[sid])

    # Delineate Sebou upstream catchments using the exact same Bloc 1 method (get_catchment_cells)
    sebou_rows = df_st[df_st["bassin"] == "Sebou"].copy()
    mask_sebou_union = np.zeros_like(mask_bourg_union, dtype=np.int8)
    station_extra = []

    for _, row in df_st.iterrows():
        sid = row["station_id"]
        bassin = row["bassin"]
        out_r = int(row["row_hymap"])
        out_c = int(row["col_hymap"])

        if sid in mask_bouregreg:
            m_h = mask_bouregreg[sid]
            n_cells = int(m_h.sum())
            source_mask = "bouregreg_upstream_masks.nc"
        else:
            cat, cat_rows, cat_cols, _, _ = get_catchment_cells(
                LDT_HYMAP_NC, outlet_row=out_r, outlet_col=out_c
            )
            m_h = np.zeros_like(mask_bourg_union, dtype=np.int8)
            m_h[cat_rows, cat_cols] = 1
            n_cells = len(cat)
            source_mask = "get_catchment_cells(lis_input_corrigee.d01.nc)"
            if bassin == "Sebou":
                mask_sebou_union = np.maximum(mask_sebou_union, m_h)

        # Map HyMAP mask to LIS nodes via 4-corner touch for station catchment statistics
        lis_touch = np.zeros(landmask.shape, dtype=bool)
        rr, cc = np.where(m_h == 1)
        for dr in (0, 1):
            for dc in (0, 1):
                lis_touch[rr + dr, cc + dc] = True
        lis_touch &= landmask

        station_extra.append({
            "station_id": sid,
            "name": row["nom"],
            "basin": bassin,
            "step_type": row["type_pas"],
            "level": row["niveau"],
            "evaluated_in_dec16": bool(sid in TARGET_BOUREGREG),
            "lon_obs": float(row["lon_obs"]),
            "lat_obs": float(row["lat_obs"]),
            "row_hymap": out_r,
            "col_hymap": out_c,
            "lon_hymap": float(row["lon_hymap"]),
            "lat_hymap": float(row["lat_hymap"]),
            "aire_hymap_km2": float(row["aire_hymap_km2"]),
            "aire_off_km2": float(row["aire_off_km2"]) if pd.notnull(row["aire_off_km2"]) else np.nan,
            "n_hymap_cells": n_cells,
            "n_lis_nodes_touched": int(lis_touch.sum()),
            "catchment_mean_elev_m": float(np.nanmean(elev[lis_touch])),
            "catchment_mean_gmia_pct": float(100.0 * np.nanmean(gmia_frac[lis_touch])),
            "mask_source": source_mask,
        })

    df_st_out = pd.DataFrame(station_extra)
    out_st_csv = os.path.join(REPORTS_DIR, "phase5_fig_9d_domain_stations.csv")
    df_st_out.to_csv(out_st_csv, index=False)
    print(f"[OK] Wrote {out_st_csv} ({len(df_st_out)} rows)")

    # Domain & basin union summary CSV
    def summarize_region(label, lis_mask_bool, n_hymap_cells):
        m = lis_mask_bool & landmask
        g_pct = 100.0 * gmia_frac[m]
        el = elev[m]
        return {
            "region": label,
            "n_hymap_cells": int(n_hymap_cells),
            "n_lis_land_nodes": int(m.sum()),
            "elev_min_m": float(np.nanmin(el)),
            "elev_mean_m": float(np.nanmean(el)),
            "elev_max_m": float(np.nanmax(el)),
            "gmia_mean_pct": float(np.nanmean(g_pct)),
            "gmia_max_pct": float(np.nanmax(g_pct)),
            "gmia_gt0_pct_nodes": float(100.0 * np.mean(g_pct > 0.0)),
        }

    def hymap_to_lis_touch(m_h):
        lt = np.zeros(landmask.shape, dtype=bool)
        rr, cc = np.where(m_h == 1)
        for dr in (0, 1):
            for dc in (0, 1):
                lt[rr + dr, cc + dc] = True
        return lt

    summary_regions = [
        summarize_region("NorthMor_Land_Domain", landmask, int(landmask[:-1, :-1].sum())),
        summarize_region("Bouregreg_3Stations_Union", hymap_to_lis_touch(mask_bourg_union), int(mask_bourg_union.sum())),
        summarize_region("Upper_Sebou_7Stations_Union", hymap_to_lis_touch(mask_sebou_union), int(mask_sebou_union.sum())),
    ]
    df_sum_out = pd.DataFrame(summary_regions)
    out_sum_csv = os.path.join(REPORTS_DIR, "phase5_fig_9d_basins_summary.csv")
    df_sum_out.to_csv(out_sum_csv, index=False)
    print(f"[OK] Wrote {out_sum_csv} ({len(df_sum_out)} rows)")

    # Prepare masked arrays for plotting
    elev_plot = np.where(landmask, elev, np.nan)
    gmia_pct_plot = np.where(landmask, 100.0 * gmia_frac, np.nan)

    vmin_elev = float(np.nanmin(elev_plot))
    vmax_elev = float(np.nanmax(elev_plot))

    gmia_pos = gmia_pct_plot[np.isfinite(gmia_pct_plot) & (gmia_pct_plot > 0.0)]
    vmin_gmia = float(np.nanmin(gmia_pos))
    vmax_gmia = float(np.nanmax(gmia_pos))

    lon_min_d = float(np.nanmin(lon_l))
    lon_max_d = float(np.nanmax(lon_l))
    lat_min_d = float(np.nanmin(lat_l))
    lat_max_d = float(np.nanmax(lat_l))
    mean_lat = 0.5 * (lat_min_d + lat_max_d)
    geo_aspect = 1.0 / np.cos(np.deg2rad(mean_lat))

    contour_lvl = float(0.5 * (np.min(mask_bourg_union) + np.max(mask_bourg_union)))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.0, 7.0), sharey=True)

    cmap_elev = plt.get_cmap("terrain").copy()
    cmap_elev.set_bad(color="#d8eaf6")

    cmap_gmia = plt.get_cmap("YlGn").copy()
    cmap_gmia.set_under(color="#efefef")
    cmap_gmia.set_bad(color="#d8eaf6")

    # Panel (a): Relief
    im1 = ax1.pcolormesh(
        lon_l, lat_l, elev_plot, cmap=cmap_elev,
        vmin=vmin_elev, vmax=vmax_elev, shading="auto"
    )
    cb1 = fig.colorbar(im1, ax=ax1, fraction=0.044, pad=0.03)
    cb1.set_label("Elevation (m a.s.l.)", fontsize=10)

    # Panel (b): GMIA irrigated area fraction (%)
    im2 = ax2.pcolormesh(
        lon_l, lat_l, gmia_pct_plot, cmap=cmap_gmia,
        vmin=vmin_gmia, vmax=vmax_gmia, shading="auto"
    )
    cb2 = fig.colorbar(im2, ax=ax2, fraction=0.044, pad=0.03, extend="min")
    cb2.set_label("FAO GMIA irrigated area fraction (%)", fontsize=10)

    # Overlay catchment contours & stations on both panels
    c_bourg = "#d7191c"
    c_sebou = "#1f78b4"
    c_ksob = "#ffae00"

    for idx_ax, ax in enumerate([ax1, ax2]):
        # Basin contours (HyMAP 120x180 masks)
        ax.contour(lon_h, lat_h, mask_bourg_union, levels=[contour_lvl], colors=[c_bourg], linewidths=1.8, zorder=4)
        # Sub-basin contours for Bouregreg (thin dashed)
        ax.contour(lon_h, lat_h, mask_bouregreg["b_a_loudah"], levels=[contour_lvl], colors=[c_bourg], linewidths=0.9, linestyles="--", zorder=4)
        ax.contour(lon_h, lat_h, mask_sebou_union, levels=[contour_lvl], colors=[c_sebou], linewidths=1.8, zorder=4)

        # Stations
        st_b_eval = df_st_out[df_st_out["evaluated_in_dec16"]]
        st_b_other = df_st_out[(df_st_out["basin"] == "Bouregreg") & (~df_st_out["evaluated_in_dec16"])]
        st_sebou = df_st_out[df_st_out["basin"] == "Sebou"]
        st_ksob = df_st_out[df_st_out["basin"] == "Ksob"]

        ax.scatter(
            st_b_eval["lon_obs"], st_b_eval["lat_obs"], s=65, marker="^",
            c=c_bourg, edgecolors="white", linewidths=0.8, zorder=6
        )
        ax.scatter(
            st_b_other["lon_obs"], st_b_other["lat_obs"], s=45, marker="D",
            facecolors="none", edgecolors=c_bourg, linewidths=1.2, zorder=6
        )
        ax.scatter(
            st_sebou["lon_obs"], st_sebou["lat_obs"], s=50, marker="o",
            c=c_sebou, edgecolors="white", linewidths=0.7, zorder=6
        )
        ax.scatter(
            st_ksob["lon_obs"], st_ksob["lat_obs"], s=55, marker="s",
            c=c_ksob, edgecolors="black", linewidths=0.8, zorder=6
        )

        # Basin callouts on Panel (a)
        if idx_ax == 0:
            # Compute basin centroids dynamically from masks
            b_lat_c = float(np.mean(lat_h[mask_bourg_union == 1]))
            b_lon_c = float(np.mean(lon_h[mask_bourg_union == 1]))
            s_lat_c = float(np.mean(lat_h[mask_sebou_union == 1]))
            s_lon_c = float(np.mean(lon_h[mask_sebou_union == 1]))

            ax.annotate(
                "Bouregreg\n(3 daily gauges)", xy=(b_lon_c, b_lat_c),
                xytext=(-65, 38), textcoords="offset points",
                fontsize=8.5, fontweight="bold", color=c_bourg,
                bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=c_bourg, alpha=0.88),
                arrowprops=dict(arrowstyle="->", color=c_bourg, lw=1.0), zorder=7
            )
            ax.annotate(
                "Upper Sebou\n(7 monthly gauges)", xy=(s_lon_c, s_lat_c),
                xytext=(-5, 42), textcoords="offset points",
                fontsize=8.5, fontweight="bold", color=c_sebou,
                bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=c_sebou, alpha=0.88),
                arrowprops=dict(arrowstyle="->", color=c_sebou, lw=1.0), zorder=7
            )

        ax.set_xlim(lon_min_d, lon_max_d)
        ax.set_ylim(lat_min_d, lat_max_d)
        ax.set_aspect(geo_aspect)
        ax.set_xlabel("Longitude (°E)", fontsize=10)
        ax.grid(True, linestyle=":", alpha=0.45, color="#555555")

    ax1.set_ylabel("Latitude (°N)", fontsize=10)
    ax1.set_title("(a) Elevation Relief, Gauged Catchments, and Hydrometric Stations", fontsize=10.5, fontweight="bold", pad=8)
    ax2.set_title("(b) FAO GMIA Irrigated Area Fraction (%) with Catchment Outlines", fontsize=10.5, fontweight="bold", pad=8)

    # Shared legend below figure
    legend_handles = [
        Line2D([0], [0], color=c_bourg, lw=2.0, label="Bouregreg gauged catchments (Bloc 1 masks)"),
        Line2D([0], [0], color=c_sebou, lw=2.0, label="Upper Sebou gauged catchments (HyMAP mask)"),
        Line2D([0], [0], marker="^", color="w", markerfacecolor=c_bourg, markeredgecolor="black", ms=8, label="Bouregreg evaluated daily gauges (n = 3)"),
        Line2D([0], [0], marker="D", color="w", markerfacecolor="none", markeredgecolor=c_bourg, ms=6.5, label="Bouregreg duplicate gauge (b_s_cherif, n = 1)"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor=c_sebou, markeredgecolor="black", ms=7, label="Sebou monthly gauges (n = 7)"),
        Line2D([0], [0], marker="s", color="w", markerfacecolor=c_ksob, markeredgecolor="black", ms=7, label="Ksob monthly gauge (adamna, n = 1)"),
        mpatches.Patch(facecolor="#efefef", edgecolor="#aaaaaa", label="Land with GMIA = 0% (Panel b)"),
    ]
    fig.legend(
        handles=legend_handles, loc="lower center", ncol=4, fontsize=8.5,
        frameon=True, facecolor="white", edgecolor="#cccccc", bbox_to_anchor=(0.5, 0.01)
    )

    fig.suptitle(
        "Northern Morocco Study Domain (0.05° LIS / HyMAP Grid): Relief, Gauged Catchments, and Irrigation",
        fontsize=12.5, fontweight="bold", y=0.975
    )
    plt.tight_layout(rect=[0.0, 0.14, 1.0, 0.935])
    out_png = os.path.join(FIG_DIR, "F20_domain_map_basins_gmia.png")
    plt.savefig(out_png, dpi=300)
    plt.close(fig)
    print(f"[OK] Saved {out_png}")


def main():
    os.makedirs(FIG_DIR, exist_ok=True)
    os.makedirs(REPORTS_DIR, exist_ok=True)
    generate_fig_9a()
    generate_fig_9b()
    generate_fig_9c()
    generate_fig_9d()
    print("[DONE] All 4 Phase 5 publication figures and backing CSVs generated successfully.")


if __name__ == "__main__":
    main()
