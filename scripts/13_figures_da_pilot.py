#!/usr/bin/env python3
"""
scripts/13_figures_da_pilot.py

Génération des figures de publication F12 à F16 pour le pilote DA 2019 (Décision 16) :
- F12 : Hydrogrammes journaliers 2019 aux 3 stations du Bouregreg
- F13 : Cartes de l'incrément moyen de couche 1 et de l'eau cumulée ajoutée
- F14 : Série mensuelle de l'eau cumulée ajoutée (moyenne domaine)
- F15 : Statistiques d'innovation par saison (moyenne et écart-type normalisé)
- F16 : Corrélations médianes saisonnières avec GLEAM (ET) et ASCAT SWI (humidité racinaire)

Règles :
- Figures en anglais
- Aucun chiffre en dur dans les titres
- Destination : figures/da_pilot/en/
"""

import os
import sys
import glob
import re
import datetime
import types
import numpy as np
import pandas as pd
import netCDF4 as nc
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import matplotlib.colors as mcolors
from scipy.interpolate import RegularGridInterpolator

# Constantes et chemins
WORKSPACE = "/home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling"
P1_DIR = "/home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/NoahMP_Morocco"
BASE_EXP = os.path.join(WORKSPACE, "experiments/da_v2")
OUT_DIR = os.path.join(WORKSPACE, "figures/da_pilot/en")
os.makedirs(OUT_DIR, exist_ok=True)

THICKNESSES = [0.1, 0.3, 0.6, 1.0]  # mètres
MM_PER_M = 1000.0
SECONDS_PER_DAY = 86400.0

# Couleurs de la charte graphique
C_OBS = "#111111"       # Noir / Gris très sombre
C_OPL = "#7f7f7f"       # Gris moyen
C_NOCDF = "#d95f02"     # Orange / Rouille
C_CDFTRAIN = "#7570b3"  # Violet
C_V2 = "#1b9e77"        # Vert émeraude

plt.rcParams.update({
    "font.sans-serif": ["DejaVu Sans", "Helvetica", "Arial"],
    "font.family": "sans-serif",
    "axes.edgecolor": "#333333",
    "axes.linewidth": 0.8,
    "grid.color": "#e0e0e0",
    "grid.linestyle": ":",
    "grid.linewidth": 0.6,
})


def parse_cycle_datetime(filepath):
    """Extrait le datetime d'un cycle à partir du nom de fichier."""
    base = os.path.basename(filepath)
    m = re.search(r"(\d{8})(\d{4})", base)
    if m:
        return datetime.datetime.strptime(m.group(1) + m.group(2), "%Y%m%d%H%M")
    m2 = re.search(r"(\d{8})", base)
    if m2:
        return datetime.datetime.strptime(m2.group(1), "%Y%m%d")
    raise ValueError(f"Impossible de parser la date depuis {filepath}")


def parse_hymap_date_from_dataset(ds):
    """Convention de date P1 : file_dt - datetime.timedelta(days=1)."""
    if "time" in ds.variables and len(ds.variables["time"]) > 0:
        t_val = ds.variables["time"][0]
        units = ds.variables["time"].units
        if "since" in units:
            base_str = units.split("since")[-1].strip()
            base_dt = datetime.datetime.strptime(base_str[:19], "%Y-%m-%d %H:%M:%S")
            file_dt = base_dt + datetime.timedelta(days=float(t_val))
            real_dt = file_dt - datetime.timedelta(days=1)
            return real_dt.strftime("%Y-%m-%d")
    return None


# =============================================================================
# 1. Figure F12 : Hydrogrammes Journaliers 2019 (Bouregreg)
# =============================================================================
def generate_f12():
    print("[F12] Extraction des hydrogrammes journaliers du Bouregreg...")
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

    sim_series = {k: {} for k in exps}
    sim_series["ol"] = {}

    target_stations = ["b_l_chafia", "b_s_jabeur", "b_a_loudah"]

    # Open-Loop P1
    if not df_opl.empty:
        sub_opl = df_opl[(df_opl["date"] >= "2019-01-01") & (df_opl["date"] <= "2019-12-31")].copy()
        for sid in target_stations:
            if sid in sub_opl.columns:
                sim_series["ol"][sid] = dict(zip(sub_opl["date"], sub_opl[sid].astype(float)))

    # HyMAP simulations DA
    for ek, ename in exps.items():
        edir = os.path.join(hymap_dir, ename, "ROUTING")
        files = sorted(glob.glob(os.path.join(edir, "**", "LIS_HIST_*.d01.nc"), recursive=True))
        for sid in target_stations:
            sim_series[ek][sid] = {}

        st_coords = {}
        for sid in target_stations:
            row = df_st[df_st["station_id"] == sid]
            if not row.empty:
                st_coords[sid] = (int(row.iloc[0]["row_hymap"]), int(row.iloc[0]["col_hymap"]))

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

    fig, axes = plt.subplots(3, 1, figsize=(12, 10), sharex=True)
    stations_meta = [
        ("b_l_chafia", "Lalla Chafia (Grou River)", 240),
        ("b_s_jabeur", "Sidi Jabeur (Bouregreg River)", 50),
        ("b_a_loudah", "Ain Loudah (Korifla River)", 85),
    ]

    dates_idx = pd.date_range("2019-01-01", "2019-12-31")
    dates_str = dates_idx.strftime("%Y-%m-%d").tolist()
    dates_2019 = dates_idx.to_pydatetime()

    for ax, (sid, sname, ymax) in zip(axes, stations_meta):
        sub_o = df_obs[(df_obs["station_id"] == sid) & (df_obs["date"] >= "2019-01-01") & (df_obs["date"] <= "2019-12-31")].copy()
        o_map = dict(zip(sub_o["date"], sub_o["q_m3s"]))

        q_obs = np.array([o_map.get(d, np.nan) for d in dates_str])
        q_ol = np.array([sim_series["ol"].get(sid, {}).get(d, np.nan) for d in dates_str])
        q_nocdf = np.array([sim_series["nocdf"].get(sid, {}).get(d, np.nan) for d in dates_str])
        q_cdftrain = np.array([sim_series["cdftrain"].get(sid, {}).get(d, np.nan) for d in dates_str])
        q_v2 = np.array([sim_series["v2"].get(sid, {}).get(d, np.nan) for d in dates_str])

        ax.plot(dates_2019, q_obs, color=C_OBS, lw=1.6, label="Observed (ABH)", zorder=5)
        ax.plot(dates_2019, q_ol, color=C_OPL, lw=1.2, ls="--", label="Open-Loop (P1)", alpha=0.85, zorder=3)
        ax.plot(dates_2019, q_nocdf, color=C_NOCDF, lw=1.2, ls=":", label="DA-NoCDF", alpha=0.85, zorder=3)
        ax.plot(dates_2019, q_cdftrain, color=C_CDFTRAIN, lw=1.2, ls="-.", label="DA-CDF-train", alpha=0.85, zorder=3)
        ax.plot(dates_2019, q_v2, color=C_V2, lw=1.6, ls="-", label="DA-V2", alpha=0.95, zorder=4)

        ax.set_title(sname, fontsize=11, fontweight="bold", loc="left", pad=6)
        ax.set_ylabel("Streamflow (m$^3$/s)", fontsize=10)
        ax.grid(True, linestyle=":", alpha=0.5, color="#cccccc")
        ax.set_ylim(-1.0, ymax)

    axes[0].legend(loc="upper right", frameon=True, framealpha=0.92, facecolor="white", edgecolor="#cccccc", fontsize=9, ncol=5)
    axes[-1].set_xlabel("Date (2019)", fontsize=11)
    axes[-1].xaxis.set_major_locator(mdates.MonthLocator(interval=1))
    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    axes[-1].set_xlim(dates_2019[0], dates_2019[-1])

    fig.suptitle("Daily Streamflow Hydrographs at Bouregreg Hydrometric Stations (2019)", fontsize=13, fontweight="bold", y=0.98)
    plt.tight_layout()
    fig.subplots_adjust(top=0.93)
    out_path = os.path.join(OUT_DIR, "F12_bouregreg_streamflow_hydrographs_2019.png")
    plt.savefig(out_path, dpi=300)
    plt.close()
    print(f"[OK] F12 générée dans {out_path}")


# =============================================================================
# 2. Figure F13 & F14 : Cartes Spatiales & Eau Mensuelle Ajoutée
# =============================================================================
def generate_f13_and_f14():
    print("[F13/F14] Traitement spatial des incréments et bilans d'eau...")
    domain_file = os.path.join(P1_DIR, "data/lis_input/lis_input_NorthMor_5km.nc")
    with nc.Dataset(domain_file, "r") as ds:
        lm = ds.variables["LANDMASK"][:]
        if lm.ndim == 3:
            lm = lm[0]
        land_mask = (lm == 1)

    exps = {
        "DA_nocdf": os.path.join(BASE_EXP, "DA_nocdf_2019"),
        "DA_cdftrain": os.path.join(BASE_EXP, "DA_cdftrain_2019"),
        "DA_v2": os.path.join(BASE_EXP, "DA_v2_2019"),
    }

    spatial_l1 = {}
    spatial_water = {}
    monthly_water = {k: {m: 0.0 for m in range(1, 13)} for k in exps}

    for ek, edir in exps.items():
        pattern = os.path.join(edir, "output/**/EnKF/**/*_incr*.nc")
        files = sorted(glob.glob(pattern, recursive=True))
        if not files:
            files = sorted(glob.glob(os.path.join(edir, "**/*_incr*.nc"), recursive=True))

        print(f"Calcul des cartes 2D pour {ek} ({len(files)} cycles)...")
        sum_l1 = np.zeros(land_mask.shape, dtype=np.float64)
        sum_water = np.zeros(land_mask.shape, dtype=np.float64)
        n_valid = 0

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

                c_water = sum(a * dz for a, dz in zip(l_arrs, THICKNESSES)) * MM_PER_M
                sum_l1 += l_arrs[0]
                sum_water += c_water
                n_valid += 1

                # Moyenne domaine terre pour le cycle
                mean_water_cycle = float(np.mean(c_water[land_mask]))
                monthly_water[ek][m_idx] += mean_water_cycle

        spatial_l1[ek] = np.where(land_mask, sum_l1 / max(n_valid, 1), np.nan)
        spatial_water[ek] = np.where(land_mask, sum_water, np.nan)

    # ---------------- F13 : Cartes 2D ----------------
    fig, axes = plt.subplots(2, 3, figsize=(14, 8), sharex=True, sharey=True)

    norm_l1 = mcolors.TwoSlopeNorm(vmin=-0.0015, vcenter=0.0, vmax=0.0015)
    cmap_l1 = plt.get_cmap("coolwarm")

    norm_w = mcolors.TwoSlopeNorm(vmin=-40.0, vcenter=0.0, vmax=120.0)
    cmap_w = plt.get_cmap("BrBG")

    exp_titles = ["DA-NoCDF", "DA-CDF-train", "DA-V2"]
    exp_keys = ["DA_nocdf", "DA_cdftrain", "DA_v2"]

    im1 = None
    im2 = None

    for col_idx, (ek, title) in enumerate(zip(exp_keys, exp_titles)):
        # Ligne 1 : Incrément moyen Layer 1
        ax_top = axes[0, col_idx]
        im1 = ax_top.imshow(spatial_l1[ek], cmap=cmap_l1, norm=norm_l1, origin="lower")
        ax_top.set_title(title, fontsize=12, fontweight="bold", pad=8)
        ax_top.set_xticks([])
        ax_top.set_yticks([])

        # Ligne 2 : Eau cumulée ajoutée (mm)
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
    f13_out = os.path.join(OUT_DIR, "F13_spatial_increments_and_accumulated_water.png")
    plt.savefig(f13_out, dpi=300)
    plt.close()
    print(f"[OK] F13 générée dans {f13_out}")

    # ---------------- F14 : Série Mensuelle de l'Eau Cumulée ----------------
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
    month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    ax.set_xticklabels(month_names, fontsize=10)
    ax.grid(True, linestyle=":", alpha=0.5, color="#cccccc", axis="y")
    ax.legend(loc="upper right", frameon=True, framealpha=0.9, facecolor="white", edgecolor="#cccccc", fontsize=9.5)

    ax.set_title("Monthly Domain-Mean Accumulated Water Added by Data Assimilation", fontsize=12, fontweight="bold", pad=12)
    plt.tight_layout()
    f14_out = os.path.join(OUT_DIR, "F14_monthly_domain_accumulated_water.png")
    plt.savefig(f14_out, dpi=300)
    plt.close()
    print(f"[OK] F14 générée dans {f14_out}")


# =============================================================================
# 3. Figure F15 : Statistiques d'Innovation par Saison
# =============================================================================
def generate_f15():
    print("[F15] Calcul des statistiques d'innovation par saison...")
    domain_file = os.path.join(P1_DIR, "data/lis_input/lis_input_NorthMor_5km.nc")
    with nc.Dataset(domain_file, "r") as ds:
        lm = ds.variables["LANDMASK"][:]
        if lm.ndim == 3:
            lm = lm[0]
        land_mask = (lm == 1)

    exps = {
        "DA_nocdf": os.path.join(BASE_EXP, "DA_nocdf_2019"),
        "DA_cdftrain": os.path.join(BASE_EXP, "DA_cdftrain_2019"),
        "DA_v2": os.path.join(BASE_EXP, "DA_v2_2019"),
    }

    seasons = ["DJF", "MAM", "JJA", "SON", "Annuel_2019"]
    season_labels = ["Winter\n(DJF)", "Spring\n(MAM)", "Summer\n(JJA)", "Autumn\n(SON)", "Full Year\n(2019)"]

    innov_means = {k: {} for k in exps}
    innov_norms = {k: {} for k in exps}

    for ek, edir in exps.items():
        pattern = os.path.join(edir, "output/**/EnKF/**/*_innov*.nc")
        files = sorted(glob.glob(pattern, recursive=True))
        if not files:
            files = sorted(glob.glob(os.path.join(edir, "**/*_innov*.nc"), recursive=True))

        pooled_inv = {s: [] for s in ["DJF", "MAM", "JJA", "SON"]}
        pooled_ninv = {s: [] for s in ["DJF", "MAM", "JJA", "SON"]}

        print(f"Extraction des innovations pour {ek} ({len(files)} cycles)...")
        for f in files:
            dt = parse_cycle_datetime(f)
            m = dt.month
            s = "DJF" if m in [12, 1, 2] else ("MAM" if m in [3, 4, 5] else ("JJA" if m in [6, 7, 8] else "SON"))
            with nc.Dataset(f, "r") as ds:
                inv = ds.variables["innov_01"][:]
                ninv = ds.variables["ninnov_01"][:]
                if inv.ndim == 3:
                    inv = inv[0]
                if ninv.ndim == 3:
                    ninv = ninv[0]

                v_inv = inv[land_mask]
                v_ninv = ninv[land_mask]
                valid = (v_inv > -9000) & (v_ninv > -9000)
                if np.any(valid):
                    pooled_inv[s].extend(v_inv[valid].tolist())
                    pooled_ninv[s].extend(v_ninv[valid].tolist())

        # Agrégation par saison et annuelle
        all_inv = []
        all_ninv = []
        for s in ["DJF", "MAM", "JJA", "SON"]:
            arr_i = np.array(pooled_inv[s], dtype=np.float64)
            arr_n = np.array(pooled_ninv[s], dtype=np.float64)
            innov_means[ek][s] = float(np.mean(arr_i)) if len(arr_i) > 0 else 0.0
            innov_norms[ek][s] = float(np.std(arr_n, ddof=1)) if len(arr_n) > 1 else 1.0
            all_inv.extend(pooled_inv[s])
            all_ninv.extend(pooled_ninv[s])

        all_inv = np.array(all_inv, dtype=np.float64)
        all_ninv = np.array(all_ninv, dtype=np.float64)
        innov_means[ek]["Annuel_2019"] = float(np.mean(all_inv)) if len(all_inv) > 0 else 0.0
        innov_norms[ek]["Annuel_2019"] = float(np.std(all_ninv, ddof=1)) if len(all_ninv) > 1 else 1.0

    # Tracer F15 (2 sous-figures côte à côte)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))
    x = np.arange(len(seasons))
    width = 0.25

    # Panneau Gauche : Moyenne des Innovations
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

    # Panneau Droit : Écart-type normalisé (idéal = 1.0)
    ax2.bar(x - width, [innov_norms["DA_nocdf"][s] for s in seasons], width, label="DA-NoCDF", color=C_NOCDF, alpha=0.85, edgecolor="#333333", lw=0.5)
    ax2.bar(x, [innov_norms["DA_cdftrain"][s] for s in seasons], width, label="DA-CDF-train", color=C_CDFTRAIN, alpha=0.85, edgecolor="#333333", lw=0.5)
    ax2.bar(x + width, [innov_norms["DA_v2"][s] for s in seasons], width, label="DA-V2", color=C_V2, alpha=0.85, edgecolor="#333333", lw=0.5)
    ax2.axhline(1.0, color="#d95f02", lw=1.0, ls="--", label="Theoretical Optimum (1.0)")
    ax2.set_ylabel("Normalized Innovation Std Dev (-)", fontsize=10.5, fontweight="medium")
    ax2.set_title("Normalized Innovation Spread by Season", fontsize=11, fontweight="bold")
    ax2.set_xticks(x)
    ax2.set_xticklabels(season_labels, fontsize=10)
    ax2.grid(True, linestyle=":", alpha=0.5, color="#cccccc", axis="y")
    ax2.legend(loc="upper right", frameon=True, framealpha=0.9, facecolor="white", edgecolor="#cccccc", fontsize=9)

    fig.suptitle("Seasonal Innovation Statistics Across Data Assimilation Experiments (2019)", fontsize=12.5, fontweight="bold", y=0.98)
    plt.tight_layout()
    fig.subplots_adjust(top=0.90)
    f15_out = os.path.join(OUT_DIR, "F15_seasonal_innovation_statistics.png")
    plt.savefig(f15_out, dpi=300)
    plt.close()
    print(f"[OK] F15 générée dans {f15_out}")


# =============================================================================
# 4. Figure F16 : Corrélations Médianes GLEAM & ASCAT par Saison
# =============================================================================
def generate_f16():
    print("[F16] Calcul des corrélations saisonnières GLEAM et ASCAT...")
    sys.path.insert(0, os.path.join(WORKSPACE, "scripts"))
    ed16 = __import__("12_evaluate_decision16")

    domain_file = os.path.join(P1_DIR, "data/lis_input/lis_input_NorthMor_5km.nc")
    land_mask = ed16.load_domain_mask(domain_file)
    gmia_mask = ed16.load_gmia_mask()

    exps = {
        "DA_nocdf": os.path.join(BASE_EXP, "DA_nocdf_2019"),
        "DA_cdftrain": os.path.join(BASE_EXP, "DA_cdftrain_2019"),
        "DA_v2": os.path.join(BASE_EXP, "DA_v2_2019"),
    }

    seasons = ["DJF", "MAM", "JJA", "SON", "Annuel_2019"]
    season_labels = ["Winter\n(DJF)", "Spring\n(MAM)", "Summer\n(JJA)", "Autumn\n(SON)", "Full Year\n(2019)"]

    et_corrs = {}
    swi_corrs = {}

    for ek, edir in exps.items():
        print(f"Calcul des corrélations GLEAM et ASCAT pour {ek}...")
        et_corrs[ek] = ed16.compute_gleam_et_diagnostics(edir, land_mask)
        swi_corrs[ek] = ed16.compute_ascat_swi_diagnostics(edir, land_mask, gmia_mask)

    # Tracer F16 (2 sous-figures côte à côte)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))
    x = np.arange(len(seasons))
    width = 0.25

    # Panneau Gauche : GLEAM v4.3a ET
    ax1.bar(x - width, [et_corrs["DA_nocdf"][s] for s in seasons], width, label="DA-NoCDF", color=C_NOCDF, alpha=0.85, edgecolor="#333333", lw=0.5)
    ax1.bar(x, [et_corrs["DA_cdftrain"][s] for s in seasons], width, label="DA-CDF-train", color=C_CDFTRAIN, alpha=0.85, edgecolor="#333333", lw=0.5)
    ax1.bar(x + width, [et_corrs["DA_v2"][s] for s in seasons], width, label="DA-V2", color=C_V2, alpha=0.85, edgecolor="#333333", lw=0.5)
    ax1.set_ylabel("Median Temporal Correlation (-)", fontsize=10.5, fontweight="medium")
    ax1.set_title("GLEAM v4.3a Evapotranspiration Correlation", fontsize=11, fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels(season_labels, fontsize=10)
    ax1.grid(True, linestyle=":", alpha=0.5, color="#cccccc", axis="y")
    ax1.set_ylim(0.0, 0.70)
    ax1.legend(loc="upper left", frameon=True, framealpha=0.9, facecolor="white", edgecolor="#cccccc", fontsize=9)

    # Panneau Droit : ASCAT SWI T=20
    ax2.bar(x - width, [swi_corrs["DA_nocdf"][s] for s in seasons], width, label="DA-NoCDF", color=C_NOCDF, alpha=0.85, edgecolor="#333333", lw=0.5)
    ax2.bar(x, [swi_corrs["DA_cdftrain"][s] for s in seasons], width, label="DA-CDF-train", color=C_CDFTRAIN, alpha=0.85, edgecolor="#333333", lw=0.5)
    ax2.bar(x + width, [swi_corrs["DA_v2"][s] for s in seasons], width, label="DA-V2", color=C_V2, alpha=0.85, edgecolor="#333333", lw=0.5)
    ax2.set_ylabel("Median Temporal Correlation (-)", fontsize=10.5, fontweight="medium")
    ax2.set_title("ASCAT SWI T=20 Root-Zone Soil Moisture Correlation", fontsize=11, fontweight="bold")
    ax2.set_xticks(x)
    ax2.set_xticklabels(season_labels, fontsize=10)
    ax2.grid(True, linestyle=":", alpha=0.5, color="#cccccc", axis="y")
    ax2.set_ylim(-0.05, 0.40)
    ax2.legend(loc="upper left", frameon=True, framealpha=0.9, facecolor="white", edgecolor="#cccccc", fontsize=9)

    fig.suptitle("Median Seasonal Correlations with Independent Satellite Products (2019)", fontsize=12.5, fontweight="bold", y=0.98)
    plt.tight_layout()
    fig.subplots_adjust(top=0.90)
    f16_out = os.path.join(OUT_DIR, "F16_seasonal_gleam_ascat_correlations.png")
    plt.savefig(f16_out, dpi=300)
    plt.close()
    print(f"[OK] F16 générée dans {f16_out}")


def main():
    print("=== Démarrage de la génération des figures F12 à F16 ===")
    generate_f12()
    generate_f13_and_f14()
    generate_f15()
    generate_f16()
    print("=== Toutes les figures F12 à F16 ont été générées avec succès ! ===")


if __name__ == "__main__":
    main()
