#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/22_applied_water_bouregreg_and_components.py

Blocs 1b et 1c (pré-enregistrés dans docs/decisions.md, commit a3fe4a8 — post hoc, non décisionnels) :
- 1b : Bilan d'eau mensuel et annuel 2019 (R, W_app, incréments proposés W_prop_net/pos/neg/abs,
       écart Prop - App) sur les 3 bassins amont du Bouregreg (b_l_chafia, b_s_jabeur, b_a_loudah)
       avec la règle de transfert HyMAP <-> LIS pondérée par HYMAP_grid_area
       (weight_lis_grarea_{sid} dans data/interim/bouregreg_upstream_masks.nc).
- 1c : Décomposition du bilan d'eau 2019 sur le domaine complet (Domain) et les 3 bassins du Bouregreg
       pour les 5 runs (OL_p1, ENS_OL_2019, DA_nocdf, DA_cdftrain, DA_v2) :
       Qs, Qsb, Q, ET, P, ΔS par couche (L1..L4), ΔS_soil, ΔS_wa, ΔS_canwat, ΔS_sneqv, ΔS_wslake,
       ΔS_total, R, W_app.

Assertions obligatoires :
1. Vérification de l'ordre des tuiles LIS_RST (C-order vs F-order, (n_land, 20) vs (20, n_land))
   par corrélation spatiale (r > 0.995) avec SoilMoist_tavg[0] de LIS_HIST_201901020000.d01.nc.
2. Reproduction exacte (< 1e-9) des cumuls annuels et mensuels sur Domain de
   reports/phase4_applied_water_2019.csv pour ENS_OL_2019, DA_nocdf, DA_cdftrain et DA_v2.
3. Reproduction (< 1e-6) du ruissellement annuel OL_p1 sur Domain de reports/phase4_ol_runoff_2019.csv.

Sorties :
- reports/phase4_applied_water_bouregreg_2019.csv
- reports/phase4_budget_components_2019.csv
- reports/phase4_bouregreg_and_components_report.md
"""

import os
import glob
import calendar
import datetime
import importlib.util

import numpy as np
import pandas as pd
import netCDF4 as nc

WORKSPACE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCRIPT12_PATH = os.path.join(WORKSPACE, "scripts", "12_evaluate_decision16.py")

spec12 = importlib.util.spec_from_file_location("evaluate_decision16", SCRIPT12_PATH)
ed16 = importlib.util.module_from_spec(spec12)
spec12.loader.exec_module(ed16)

P1_DIR = ed16.P1_DIR
DOMAIN_FILE = os.path.join(P1_DIR, "data/lis_input/lis_input_NorthMor_5km.nc")
MASKS_NC = os.path.join(WORKSPACE, "data/interim/bouregreg_upstream_masks.nc")
BASE_EXP = os.path.join(WORKSPACE, "experiments/da_v2")
REPORTS_DIR = os.path.join(WORKSPACE, "reports")

E2A_CSV = os.path.join(REPORTS_DIR, "phase4_applied_water_2019.csv")
OL_RUNOFF_CSV = os.path.join(REPORTS_DIR, "phase4_ol_runoff_2019.csv")

INIT_RST_ENS = os.path.join(
    BASE_EXP,
    "ENS_OL_2018Q4/output/2018Q4/SURFACEMODEL/201901/LIS_RST_NOAHMP401_201901010000.d01.nc",
)
OL_P1_DIR = os.path.join(P1_DIR, "experiments/NorthMor/matrix_2016_2020/OPL_noirr_2016_2020")
INIT_RST_OL = os.path.join(
    OL_P1_DIR,
    "output/2018-12/SURFACEMODEL/201901/LIS_RST_NOAHMP401_201901010000.d01.nc",
)

ENS_RUNS = {
    "ENS_OL_2019": os.path.join(BASE_EXP, "ENS_OL_2019"),
    "DA_nocdf": os.path.join(BASE_EXP, "DA_nocdf_2019"),
    "DA_cdftrain": os.path.join(BASE_EXP, "DA_cdftrain_2019"),
    "DA_v2": os.path.join(BASE_EXP, "DA_v2_2019"),
}
DA_RUNS = ["DA_nocdf", "DA_cdftrain", "DA_v2"]
ALL_RUNS = ["OL_p1", "ENS_OL_2019", "DA_nocdf", "DA_cdftrain", "DA_v2"]
BASINS = ["b_l_chafia", "b_s_jabeur", "b_a_loudah"]
ZONES = ["Domain"] + BASINS

SECONDS_PER_DAY = 86400.0
MM_PER_M = 1000.0
N_ENSEM = 20


def get_monthly_restart_path(run_name, month_idx):
    """Chemin du restart instantané à 00:00 le 1er du mois suivant month_idx (0..12)."""
    if month_idx == 0:
        return INIT_RST_OL if run_name == "OL_p1" else INIT_RST_ENS
    next_ym = f"2019{month_idx + 1:02d}" if month_idx < 12 else "202001"
    exp_dir = OL_P1_DIR if run_name == "OL_p1" else ENS_RUNS[run_name]
    path = os.path.join(
        exp_dir,
        f"output/2019-{month_idx:02d}/SURFACEMODEL/{next_ym}/LIS_RST_NOAHMP401_{next_ym}010000.d01.nc",
    )
    if not os.path.exists(path):
        raise FileNotFoundError(f"Restart instantané introuvable : {path}")
    return path


def verify_tile_ordering(land_mask):
    """
    Vérifie empiriquement l'ordre des tuiles dans LIS_RST (C-order sur land_mask,
    avec 20 membres contigus par pixel pour les runs d'ensemble) par corrélation
    spatiale contre SoilMoist_tavg[0] de LIS_HIST_201901020000.d01.nc.
    """
    n_land = int(land_mask.sum())

    # 1. Test sur OL_p1 (1 membre par pixel)
    hist_ol = os.path.join(OL_P1_DIR, "output/2019-01/SURFACEMODEL/201901/LIS_HIST_201901020000.d01.nc")
    with nc.Dataset(hist_ol, "r") as ds_h:
        sm_h = np.asarray(ds_h.variables["SoilMoist_tavg"][0, :, :], dtype=np.float64)
    with nc.Dataset(INIT_RST_OL, "r") as ds_r:
        smc0_ol = np.asarray(ds_r.variables["SMC"][0, :], dtype=np.float64)
    assert len(smc0_ol) == n_land, f"OL_p1 ntiles={len(smc0_ol)} != {n_land}"

    # C-order: land_mask True indices in row-major order (r, c)
    sm_h_c = sm_h[land_mask]
    r_ol_c = float(np.corrcoef(smc0_ol, sm_h_c)[0, 1])

    # F-order: transpose land_mask (c, r)
    sm_h_f = sm_h.T[land_mask.T]
    r_ol_f = float(np.corrcoef(smc0_ol, sm_h_f)[0, 1])

    print(f"[CHECK TILE ORDER OL_p1] r(C-order)={r_ol_c:.6f} | r(F-order)={r_ol_f:.6f}")
    assert r_ol_c > 0.995 and r_ol_c > r_ol_f + 0.1, (
        f"Ordre C-order non confirmé pour OL_p1 : r_C={r_ol_c}, r_F={r_ol_f}"
    )

    # 2. Test sur ENS_OL_2019 (20 membres par pixel)
    hist_ens = os.path.join(ENS_RUNS["ENS_OL_2019"], "output/2019-01/SURFACEMODEL/201901/LIS_HIST_201901020000.d01.nc")
    with nc.Dataset(hist_ens, "r") as ds_h:
        sm_he = np.asarray(ds_h.variables["SoilMoist_tavg"][0, :, :], dtype=np.float64)
    with nc.Dataset(INIT_RST_ENS, "r") as ds_r:
        smc0_ens = np.asarray(ds_r.variables["SMC"][0, :], dtype=np.float64)
    assert len(smc0_ens) == n_land * N_ENSEM

    sm_he_c = sm_he[land_mask]
    # Layout A: (n_land, 20) — 20 membres contigus par pixel
    mean_a = smc0_ens.reshape(n_land, N_ENSEM).mean(axis=1)
    r_ens_a = float(np.corrcoef(mean_a, sm_he_c)[0, 1])
    # Layout B: (20, n_land) — 20 champs complets successifs
    mean_b = smc0_ens.reshape(N_ENSEM, n_land).mean(axis=0)
    r_ens_b = float(np.corrcoef(mean_b, sm_he_c)[0, 1])

    print(f"[CHECK TILE ORDER ENS_OL] r(n_land,20)={r_ens_a:.6f} | r(20,n_land)={r_ens_b:.6f}")
    assert r_ens_a > 0.995 and r_ens_a > r_ens_b + 0.1, (
        f"Layout (n_land, 20) non confirmé pour ENS_OL : r_A={r_ens_a}, r_B={r_ens_b}"
    )
    return {"r_ol_c": r_ol_c, "r_ol_f": r_ol_f, "r_ens_nland20": r_ens_a, "r_ens_20nland": r_ens_b}


def load_zone_weights_on_land(land_mask):
    """
    Retourne un dict {zone: vecteur de poids normalisés de longueur n_land (somme = 1)}.
    - Domain : poids uniforme 1 / n_land (identique à scripts/20_applied_water_2019.py).
    - Bassins Bouregreg : weight_lis_grarea_{sid} restreint à land_mask (vérifié somme = 1).
    """
    n_land = int(land_mask.sum())
    weights = {"Domain": np.full(n_land, 1.0 / n_land, dtype=np.float64)}
    with nc.Dataset(MASKS_NC, "r") as ds:
        for sid in BASINS:
            w2d = np.asarray(ds.variables[f"weight_lis_grarea_{sid}"][:], dtype=np.float64)
            assert w2d.shape == land_mask.shape
            w_nonland = float(np.sum(w2d[~land_mask]))
            assert w_nonland == 0.0, f"{sid}: poids non nul hors land_mask ({w_nonland})"
            w_land = w2d[land_mask]
            s = float(np.sum(w_land))
            assert abs(s - 1.0) < 1e-12, f"{sid}: somme des poids={s} != 1"
            weights[sid] = w_land
    return weights


def read_restart_components_by_zone(rst_path, thicknesses, n_land, n_ensem, zone_weights):
    """
    Lit le restart instantané et retourne les stocks moyens pondérés (mm) par zone :
    S_L1, S_L2, S_L3, S_L4, S_soil, S_wa, S_canwat, S_sneqv, S_wslake, S_total.
    """
    with nc.Dataset(rst_path, "r") as ds:
        ntiles = len(ds.dimensions["ntiles"])
        assert ntiles == n_land * n_ensem, f"ntiles={ntiles} != {n_land * n_ensem} ({rst_path})"
        smc = np.asarray(ds.variables["SMC"][:], dtype=np.float64)       # (4, ntiles)
        canwat = np.asarray(ds.variables["CANWAT"][:], dtype=np.float64)
        sneqv = np.asarray(ds.variables["SNEQV"][:], dtype=np.float64)
        wa = np.asarray(ds.variables["WA"][:], dtype=np.float64)
        wslake = np.asarray(ds.variables["WSLAKE"][:], dtype=np.float64)

    for name, arr in [("SMC", smc), ("CANWAT", canwat), ("SNEQV", sneqv), ("WA", wa), ("WSLAKE", wslake)]:
        assert np.all(np.isfinite(arr)) and np.all(arr > -9000.0), f"Valeurs invalides dans {name} ({rst_path})"

    def _ens_mean(vec):
        if n_ensem == 1:
            return vec
        return vec.reshape(n_land, n_ensem).mean(axis=1)

    l1 = _ens_mean(smc[0]) * thicknesses[0] * MM_PER_M
    l2 = _ens_mean(smc[1]) * thicknesses[1] * MM_PER_M
    l3 = _ens_mean(smc[2]) * thicknesses[2] * MM_PER_M
    l4 = _ens_mean(smc[3]) * thicknesses[3] * MM_PER_M
    s_soil = l1 + l2 + l3 + l4
    s_can = _ens_mean(canwat)
    s_swe = _ens_mean(sneqv)
    s_wa = _ens_mean(wa)
    s_lake = _ens_mean(wslake)
    s_tot = s_soil + s_can + s_swe + s_wa + s_lake

    out = {}
    for z, w in zone_weights.items():
        out[z] = {
            "S_L1": float(np.dot(w, l1)),
            "S_L2": float(np.dot(w, l2)),
            "S_L3": float(np.dot(w, l3)),
            "S_L4": float(np.dot(w, l4)),
            "S_soil": float(np.dot(w, s_soil)),
            "S_wa": float(np.dot(w, s_wa)),
            "S_canwat": float(np.dot(w, s_can)),
            "S_sneqv": float(np.dot(w, s_swe)),
            "S_wslake": float(np.dot(w, s_lake)),
            "S_total": float(np.dot(w, s_tot)),
        }
    return out


def collect_hist_files_2019(run_name):
    """Collecte exactement les 365 fichiers LIS_HIST correspondant aux jours de 2019."""
    if run_name == "OL_p1":
        # OL_p1 couvre 2016-2020 : sélectionner les mois 2019-01 à 2019-12
        files = []
        for m in range(1, 13):
            mdir = os.path.join(OL_P1_DIR, f"output/2019-{m:02d}/SURFACEMODEL")
            files.extend(sorted(glob.glob(os.path.join(mdir, "**/LIS_HIST_*.d01.nc"), recursive=True)))
        # Filtrer strictement les dates 2019 (comme script 18)
        valid_files = []
        for f in sorted(files):
            with nc.Dataset(f, "r") as ds:
                dt_str = ed16.parse_hymap_date_from_dataset(ds)
                if dt_str.startswith("2019-"):
                    valid_files.append((dt_str, f))
        # Vérifier 365 jours uniques
        valid_files.sort(key=lambda x: x[0])
        assert len(valid_files) == 365, f"OL_p1: {len(valid_files)} jours 2019 trouvés (attendu 365)"
        return valid_files
    else:
        exp_dir = ENS_RUNS[run_name]
        files = sorted(glob.glob(os.path.join(exp_dir, "output/**/SURFACEMODEL/**/LIS_HIST_*.d01.nc"), recursive=True))
        assert len(files) == 365, f"{run_name}: {len(files)} fichiers LIS_HIST trouvés (attendu 365)"
        out = []
        for f in files:
            with nc.Dataset(f, "r") as ds:
                dt_str = ed16.parse_hymap_date_from_dataset(ds)
            assert dt_str.startswith("2019-"), f"{run_name}: date hors 2019 ({dt_str})"
            out.append((dt_str, f))
        out.sort(key=lambda x: x[0])
        return out


def collect_daily_fluxes_by_zone(run_name, land_mask, zone_weights):
    """Accumule ET, Qs, Qsb, P (Rainf + Snowf) par mois (1..12) et par zone en mm."""
    hist_list = collect_hist_files_2019(run_name)
    monthly = {
        z: {m: {"n_days": 0, "ET": 0.0, "Qs": 0.0, "Qsb": 0.0, "P": 0.0} for m in range(1, 13)}
        for z in zone_weights
    }

    for dt_str, f in hist_list:
        m = int(dt_str[5:7])
        with nc.Dataset(f, "r") as ds:
            def _r(vname):
                arr = ds.variables[vname][:]
                if arr.ndim == 3:
                    arr = arr[0]
                return np.asarray(arr[land_mask], dtype=np.float64)

            evap = _r("Evap_tavg")
            qs = _r("Qs_tavg")
            qsb = _r("Qsb_tavg")
            p_rs = _r("Rainf_tavg") + _r("Snowf_tavg")

        for z, w in zone_weights.items():
            rec = monthly[z][m]
            rec["n_days"] += 1
            rec["ET"] += float(np.dot(w, evap)) * SECONDS_PER_DAY
            rec["Qs"] += float(np.dot(w, qs)) * SECONDS_PER_DAY
            rec["Qsb"] += float(np.dot(w, qsb)) * SECONDS_PER_DAY
            rec["P"] += float(np.dot(w, p_rs)) * SECONDS_PER_DAY

    for z in zone_weights:
        for m in range(1, 13):
            exp_d = calendar.monthrange(2019, m)[1]
            assert monthly[z][m]["n_days"] == exp_d, f"{run_name} {z} m={m}: {monthly[z][m]['n_days']} != {exp_d}"
    return monthly


def collect_proposed_increments_by_zone(run_name, land_mask, thicknesses, zone_weights):
    """Calcule W_net, W_pos, W_neg, W_abs (mm) par mois et par zone à partir de anlys_incr."""
    exp_dir = ENS_RUNS[run_name]
    incr_files = sorted(glob.glob(os.path.join(exp_dir, "output/**/EnKF/**/*_incr*.nc"), recursive=True))
    assert len(incr_files) > 0, f"Aucun fichier anlys_incr dans {exp_dir}"

    monthly = {
        z: {m: {"n_cycles": 0, "W_net": 0.0, "W_pos": 0.0, "W_neg": 0.0, "W_abs": 0.0} for m in range(1, 13)}
        for z in zone_weights
    }

    for f in incr_files:
        dt = ed16.parse_cycle_datetime(f)
        assert dt.year == 2019
        m = dt.month
        with nc.Dataset(f, "r") as ds:
            w_col = None
            valid_mask = None
            for l_idx in range(1, 5):
                vname = f"anlys_incr_Soil Moisture Layer {l_idx}_01"
                arr = ds.variables[vname][:]
                if arr.ndim == 3:
                    arr = arr[0]
                lv = np.asarray(arr[land_mask], dtype=np.float64)
                vm = lv > -9000.0
                valid_mask = vm if valid_mask is None else (valid_mask & vm)
                contrib = lv * thicknesses[l_idx - 1] * MM_PER_M
                w_col = contrib if w_col is None else (w_col + contrib)

        assert np.all(valid_mask), f"Pixels terre invalides dans {f}: {(~valid_mask).sum()}"
        w_pos = np.maximum(w_col, 0.0)
        w_neg = np.minimum(w_col, 0.0)
        w_abs = np.abs(w_col)

        for z, w in zone_weights.items():
            rec = monthly[z][m]
            rec["n_cycles"] += 1
            rec["W_net"] += float(np.dot(w, w_col))
            rec["W_pos"] += float(np.dot(w, w_pos))
            rec["W_neg"] += float(np.dot(w, w_neg))
            rec["W_abs"] += float(np.dot(w, w_abs))

    for z in zone_weights:
        for m in range(1, 13):
            rec = monthly[z][m]
            assert abs((rec["W_pos"] + rec["W_neg"]) - rec["W_net"]) < 1e-9
            assert abs((rec["W_pos"] - rec["W_neg"]) - rec["W_abs"]) < 1e-9
    return monthly


def main():
    os.makedirs(REPORTS_DIR, exist_ok=True)
    land_mask = ed16.load_domain_mask(DOMAIN_FILE)
    n_land = int(land_mask.sum())

    # 0. Vérifier ordre des tuiles LIS_RST
    tile_check = verify_tile_ordering(land_mask)

    # Épaisseurs de couches
    cfg0 = sorted(glob.glob(os.path.join(ENS_RUNS["ENS_OL_2019"], "generated/configs/*.config")))[0]
    thicknesses = ed16.read_and_validate_layer_thicknesses(cfg0)
    assert thicknesses == [0.1, 0.3, 0.6, 1.0]

    # Poids par zone sur land_mask
    zone_weights = load_zone_weights_on_land(land_mask)

    # 1. Lecture flux, restarts et incréments
    fluxes = {}
    restarts = {}
    incrs = {}

    for run_name in ALL_RUNS:
        print(f"[INFO] Lecture flux 2019 : {run_name}")
        fluxes[run_name] = collect_daily_fluxes_by_zone(run_name, land_mask, zone_weights)
        n_ens = 1 if run_name == "OL_p1" else N_ENSEM
        print(f"[INFO] Lecture restarts 2019 : {run_name} (n_ensem={n_ens})")
        restarts[run_name] = {
            m: read_restart_components_by_zone(
                get_monthly_restart_path(run_name, m), thicknesses, n_land, n_ens, zone_weights
            )
            for m in range(0, 13)
        }
        if run_name in DA_RUNS:
            print(f"[INFO] Lecture incréments proposés : {run_name}")
            incrs[run_name] = collect_proposed_increments_by_zone(run_name, land_mask, thicknesses, zone_weights)

    # 2. Construction des tables 1b (Bouregreg, mensuel + annuel, 4 runs ensemble)
    #    et 1c (Domain + 3 bassins, annuel 2019, 5 runs incluant OL_p1)
    rows_all = []
    for z in ZONES:
        # Calcul mensuel pour les 5 runs
        monthly_cache = {r: {} for r in ALL_RUNS}
        for m in range(1, 13):
            period = f"2019-{m:02d}"
            # ENS_OL d'abord pour calculer W_app
            for run_name in ALL_RUNS:
                fl = fluxes[run_name][z][m]
                s0 = restarts[run_name][m - 1][z]
                s1 = restarts[run_name][m][z]
                dS_L1 = s1["S_L1"] - s0["S_L1"]
                dS_L2 = s1["S_L2"] - s0["S_L2"]
                dS_L3 = s1["S_L3"] - s0["S_L3"]
                dS_L4 = s1["S_L4"] - s0["S_L4"]
                dS_soil = s1["S_soil"] - s0["S_soil"]
                dS_wa = s1["S_wa"] - s0["S_wa"]
                dS_can = s1["S_canwat"] - s0["S_canwat"]
                dS_swe = s1["S_sneqv"] - s0["S_sneqv"]
                dS_lake = s1["S_wslake"] - s0["S_wslake"]
                dS_tot = s1["S_total"] - s0["S_total"]
                Q_mm = fl["Qs"] + fl["Qsb"]
                R_mm = dS_tot + fl["ET"] + Q_mm - fl["P"]
                monthly_cache[run_name][m] = {
                    "zone": z,
                    "period": period,
                    "run": run_name,
                    "n_days": fl["n_days"],
                    "P_mm": fl["P"],
                    "ET_mm": fl["ET"],
                    "Qs_mm": fl["Qs"],
                    "Qsb_mm": fl["Qsb"],
                    "Q_mm": Q_mm,
                    "dS_L1_mm": dS_L1,
                    "dS_L2_mm": dS_L2,
                    "dS_L3_mm": dS_L3,
                    "dS_L4_mm": dS_L4,
                    "dS_soil_mm": dS_soil,
                    "dS_wa_mm": dS_wa,
                    "dS_canwat_mm": dS_can,
                    "dS_sneqv_mm": dS_swe,
                    "dS_wslake_mm": dS_lake,
                    "dS_total_mm": dS_tot,
                    "R_mm": R_mm,
                }
            r_ens = monthly_cache["ENS_OL_2019"][m]["R_mm"]
            for run_name in ALL_RUNS:
                rec = monthly_cache[run_name][m]
                if run_name in DA_RUNS:
                    w_app = rec["R_mm"] - r_ens
                    inc = incrs[run_name][z][m]
                    rec.update({
                        "W_app_mm": w_app,
                        "n_da_cycles": inc["n_cycles"],
                        "W_prop_net_mm": inc["W_net"],
                        "W_prop_pos_mm": inc["W_pos"],
                        "W_prop_neg_mm": inc["W_neg"],
                        "W_prop_abs_mm": inc["W_abs"],
                        "W_prop_minus_app_mm": inc["W_net"] - w_app,
                    })
                else:
                    rec.update({
                        "W_app_mm": np.nan,
                        "n_da_cycles": 0,
                        "W_prop_net_mm": np.nan,
                        "W_prop_pos_mm": np.nan,
                        "W_prop_neg_mm": np.nan,
                        "W_prop_abs_mm": np.nan,
                        "W_prop_minus_app_mm": np.nan,
                    })
                rows_all.append(rec)

        # Cumul annuel 2019 (recalculé depuis restarts 2019-01-01 et 2020-01-01)
        annual_cache = {}
        for run_name in ALL_RUNS:
            s0 = restarts[run_name][0][z]
            s1 = restarts[run_name][12][z]
            dS_L1 = s1["S_L1"] - s0["S_L1"]
            dS_L2 = s1["S_L2"] - s0["S_L2"]
            dS_L3 = s1["S_L3"] - s0["S_L3"]
            dS_L4 = s1["S_L4"] - s0["S_L4"]
            dS_soil = s1["S_soil"] - s0["S_soil"]
            dS_wa = s1["S_wa"] - s0["S_wa"]
            dS_can = s1["S_canwat"] - s0["S_canwat"]
            dS_swe = s1["S_sneqv"] - s0["S_sneqv"]
            dS_lake = s1["S_wslake"] - s0["S_wslake"]
            dS_tot = s1["S_total"] - s0["S_total"]

            P_yr = sum(fluxes[run_name][z][m]["P"] for m in range(1, 13))
            ET_yr = sum(fluxes[run_name][z][m]["ET"] for m in range(1, 13))
            Qs_yr = sum(fluxes[run_name][z][m]["Qs"] for m in range(1, 13))
            Qsb_yr = sum(fluxes[run_name][z][m]["Qsb"] for m in range(1, 13))
            Q_yr = Qs_yr + Qsb_yr
            R_yr = dS_tot + ET_yr + Q_yr - P_yr

            # Vérifier télescopage somme des R mensuels == R annuel
            R_sum_m = sum(monthly_cache[run_name][m]["R_mm"] for m in range(1, 13))
            assert abs(R_yr - R_sum_m) < 1e-9, f"{z} {run_name}: R_yr={R_yr} != sum(R_m)={R_sum_m}"

            annual_cache[run_name] = {
                "zone": z,
                "period": "2019-Annual",
                "run": run_name,
                "n_days": 365,
                "P_mm": P_yr,
                "ET_mm": ET_yr,
                "Qs_mm": Qs_yr,
                "Qsb_mm": Qsb_yr,
                "Q_mm": Q_yr,
                "dS_L1_mm": dS_L1,
                "dS_L2_mm": dS_L2,
                "dS_L3_mm": dS_L3,
                "dS_L4_mm": dS_L4,
                "dS_soil_mm": dS_soil,
                "dS_wa_mm": dS_wa,
                "dS_canwat_mm": dS_can,
                "dS_sneqv_mm": dS_swe,
                "dS_wslake_mm": dS_lake,
                "dS_total_mm": dS_tot,
                "R_mm": R_yr,
            }

        r_ens_yr = annual_cache["ENS_OL_2019"]["R_mm"]
        for run_name in ALL_RUNS:
            rec = annual_cache[run_name]
            if run_name in DA_RUNS:
                w_app = rec["R_mm"] - r_ens_yr
                w_net = sum(incrs[run_name][z][m]["W_net"] for m in range(1, 13))
                w_pos = sum(incrs[run_name][z][m]["W_pos"] for m in range(1, 13))
                w_neg = sum(incrs[run_name][z][m]["W_neg"] for m in range(1, 13))
                w_abs = sum(incrs[run_name][z][m]["W_abs"] for m in range(1, 13))
                n_cyc = sum(incrs[run_name][z][m]["n_cycles"] for m in range(1, 13))
                rec.update({
                    "W_app_mm": w_app,
                    "n_da_cycles": n_cyc,
                    "W_prop_net_mm": w_net,
                    "W_prop_pos_mm": w_pos,
                    "W_prop_neg_mm": w_neg,
                    "W_prop_abs_mm": w_abs,
                    "W_prop_minus_app_mm": w_net - w_app,
                })
            else:
                rec.update({
                    "W_app_mm": np.nan,
                    "n_da_cycles": 0,
                    "W_prop_net_mm": np.nan,
                    "W_prop_pos_mm": np.nan,
                    "W_prop_neg_mm": np.nan,
                    "W_prop_abs_mm": np.nan,
                    "W_prop_minus_app_mm": np.nan,
                })
            rows_all.append(rec)

    df_all = pd.DataFrame(rows_all)

    # 3. Assertions strictes contre les résultats committés
    df_e2a = pd.read_csv(E2A_CSV)
    df_e2a["period"] = df_e2a["Periode"].replace({"Annuel_2019": "2019-Annual"})
    df_e2a["run"] = df_e2a["Run"]
    df_dom = df_all[(df_all["zone"] == "Domain") & (df_all["run"] != "OL_p1")].copy()
    merged = df_e2a.merge(df_dom, on=["period", "run"], suffixes=("_ref", "_new"))
    assert len(merged) == len(df_e2a), f"Lignes manquantes dans vérification E2a : {len(merged)} != {len(df_e2a)}"
    for col in ["P_mm", "ET_mm", "Q_mm", "dS_total_mm", "R_mm", "W_app_mm", "W_prop_net_mm", "W_prop_pos_mm", "W_prop_neg_mm", "W_prop_abs_mm"]:
        valid = merged[f"{col}_ref"].notna() & merged[f"{col}_new"].notna()
        max_err = float(np.max(np.abs(merged.loc[valid, f"{col}_ref"] - merged.loc[valid, f"{col}_new"])))
        assert max_err < 1e-9, f"Assertion E2a échouée sur {col}: max_err={max_err:.3e}"
        print(f"[ASSERT E2a OK] {col}: max_abs_diff = {max_err:.3e}")

    df_ol_ref = pd.read_csv(OL_RUNOFF_CSV)
    q_ol_ref = float(df_ol_ref.loc[df_ol_ref["Run"] == "OL_p1", "Runoff_Qs_plus_Qsb_mm_an"].iloc[0])
    q_ol_new = float(df_all[(df_all["zone"] == "Domain") & (df_all["period"] == "2019-Annual") & (df_all["run"] == "OL_p1")]["Q_mm"].iloc[0])
    ol_diff = abs(q_ol_new - q_ol_ref)
    assert ol_diff < 1e-6, f"Assertion OL_p1 runoff échouée : {q_ol_new} vs {q_ol_ref} (diff={ol_diff})"
    print(f"[ASSERT OL_p1 OK] Q_mm={q_ol_new:.6f} vs ref={q_ol_ref:.6f} (diff={ol_diff:.3e})")

    # 4. Écriture des CSVs demandés
    # 1b : reports/phase4_applied_water_bouregreg_2019.csv (3 bassins Bouregreg, 13 périodes, 4 runs ensemble)
    cols_1b = [
        "zone", "period", "run", "n_days", "P_mm", "ET_mm", "Qs_mm", "Qsb_mm", "Q_mm",
        "dS_total_mm", "R_mm", "W_app_mm", "n_da_cycles",
        "W_prop_net_mm", "W_prop_pos_mm", "W_prop_neg_mm", "W_prop_abs_mm", "W_prop_minus_app_mm",
    ]
    df_1b = df_all[(df_all["zone"].isin(BASINS)) & (df_all["run"].isin(["ENS_OL_2019"] + DA_RUNS))][cols_1b].copy()
    out_1b = os.path.join(REPORTS_DIR, "phase4_applied_water_bouregreg_2019.csv")
    df_1b.to_csv(out_1b, index=False)
    print(f"[OK] Écrit : {out_1b} ({len(df_1b)} lignes)")

    # 1c : reports/phase4_budget_components_2019.csv (Domain + 3 bassins, annuel 2019, 5 runs)
    cols_1c = [
        "zone", "period", "run", "n_days", "P_mm", "ET_mm", "Qs_mm", "Qsb_mm", "Q_mm",
        "dS_L1_mm", "dS_L2_mm", "dS_L3_mm", "dS_L4_mm", "dS_soil_mm",
        "dS_wa_mm", "dS_canwat_mm", "dS_sneqv_mm", "dS_wslake_mm", "dS_total_mm",
        "R_mm", "W_app_mm",
    ]
    df_1c = df_all[df_all["period"] == "2019-Annual"][cols_1c].copy()
    out_1c = os.path.join(REPORTS_DIR, "phase4_budget_components_2019.csv")
    df_1c.to_csv(out_1c, index=False)
    print(f"[OK] Écrit : {out_1c} ({len(df_1c)} lignes)")

    # 5. Rapport Markdown strictement factuel (sans chiffre en dur ni phrase interprétative)
    out_md = os.path.join(REPORTS_DIR, "phase4_bouregreg_and_components_report.md")
    lines = [
        "# Diagnostic post hoc non décisionnel — Bilan d'eau Bouregreg (1b) et décomposition du bilan (1c) en 2019",
        "",
        "- Pré-enregistrement : `docs/decisions.md` (commit `a3fe4a8`).",
        "- Masques bassins : `data/interim/bouregreg_upstream_masks.nc` (poids `weight_lis_grarea_{sid}`).",
        f"- Contrôle ordre tuiles `LIS_RST` : `r_ol_c={tile_check['r_ol_c']:.6f}`, `r_ol_f={tile_check['r_ol_f']:.6f}`, `r_ens_nland20={tile_check['r_ens_nland20']:.6f}`, `r_ens_20nland={tile_check['r_ens_20nland']:.6f}`.",
        f"- Contrôle reproduction `reports/phase4_applied_water_2019.csv` : écart maximal < `1e-9` sur toutes les colonnes.",
        f"- Contrôle reproduction `reports/phase4_ol_runoff_2019.csv` (`OL_p1`) : écart = `{ol_diff:.3e}` mm/an.",
        "",
        "## 1. Bilan annuel 2019 sur les trois bassins du Bouregreg (`reports/phase4_applied_water_bouregreg_2019.csv`)",
        "",
        "| Bassin | Run | P (mm) | ET (mm) | Qs (mm) | Qsb (mm) | ΔS (mm) | R (mm) | W_app (mm) | W_prop_net (mm) | W_prop_pos (mm) | W_prop_neg (mm) | W_prop_abs (mm) | Prop - App (mm) |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    df_1b_yr = df_1b[df_1b["period"] == "2019-Annual"]
    for _, r in df_1b_yr.iterrows():
        def _f(v):
            return "—" if pd.isna(v) else f"{v:+.3f}"
        lines.append(
            f"| {r['zone']} | {r['run']} | {r['P_mm']:.3f} | {r['ET_mm']:.3f} | {r['Qs_mm']:.3f} | "
            f"{r['Qsb_mm']:.3f} | {r['dS_total_mm']:+.3f} | {r['R_mm']:+.3f} | {_f(r['W_app_mm'])} | "
            f"{_f(r['W_prop_net_mm'])} | {_f(r['W_prop_pos_mm'])} | {_f(r['W_prop_neg_mm'])} | "
            f"{_f(r['W_prop_abs_mm'])} | {_f(r['W_prop_minus_app_mm'])} |"
        )

    lines.extend([
        "",
        "## 2. Décomposition annuelle 2019 par composante (`reports/phase4_budget_components_2019.csv`)",
        "",
        "| Zone | Run | P (mm) | ET (mm) | Qs (mm) | Qsb (mm) | ΔS_L1 (mm) | ΔS_L2 (mm) | ΔS_L3 (mm) | ΔS_L4 (mm) | ΔS_WA (mm) | ΔS_tot (mm) | R (mm) | W_app (mm) |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for _, r in df_1c.iterrows():
        wapp_s = "—" if pd.isna(r["W_app_mm"]) else f"{r['W_app_mm']:+.3f}"
        lines.append(
            f"| {r['zone']} | {r['run']} | {r['P_mm']:.3f} | {r['ET_mm']:.3f} | {r['Qs_mm']:.3f} | "
            f"{r['Qsb_mm']:.3f} | {r['dS_L1_mm']:+.3f} | {r['dS_L2_mm']:+.3f} | {r['dS_L3_mm']:+.3f} | "
            f"{r['dS_L4_mm']:+.3f} | {r['dS_wa_mm']:+.3f} | {r['dS_total_mm']:+.3f} | {r['R_mm']:+.3f} | {wapp_s} |"
        )

    with open(out_md, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"[OK] Écrit : {out_md}")


if __name__ == "__main__":
    main()
