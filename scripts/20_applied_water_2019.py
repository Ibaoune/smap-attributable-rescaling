#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/20_applied_water_2019.py

Diagnostic post hoc non décisionnel (Décision 16, commit 4a90f6f) :
1. Contrôle des précipitations (TotalPrecip_tavg et Rainf_tavg + Snowf_tavg)
   entre chaque run DA et ENS_OL_2019 : écart maximal journalier pixel par pixel
   et ΔP annuel en moyenne sur le domaine terre.
2. Fermeture du bilan d'eau et estimation de l'eau réellement appliquée W_app(DA)
   mois par mois (2019-01 à 2019-12) et en cumul annuel 2019 :
     R = ΔS + ET + Q - P
     W_app(DA) = R_DA - R_ENS_OL
   - ΔS calculé à partir des restarts instantanés de début et fin de mois
     (LIS_RST_NOAHMP401_YYYYMM010000.d01.nc), moyenne des 20 membres de :
     SMC * Δz * 1000 + CANWAT + SNEQV + WA + WSLAKE (Δz = [0.1, 0.3, 0.6, 1.0] m).
   - ET = Evap_tavg, Q = Qs_tavg + Qsb_tavg, P = Rainf_tavg + Snowf_tavg.
   - Incréments proposés (anlys_incr) : net (W_prop), positif (W+), négatif (W-),
     absolu (W_abs), et écart proposé - appliqué.

Sorties :
  - reports/phase4_precip_check_2019.csv
  - reports/phase4_applied_water_2019.csv
  - reports/phase4_applied_water_2019_report.md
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
BASE_EXP = os.path.join(WORKSPACE, "experiments/da_v2")
REPORTS_DIR = os.path.join(WORKSPACE, "reports")

INIT_RST = os.path.join(
    BASE_EXP,
    "ENS_OL_2018Q4/output/2018Q4/SURFACEMODEL/201901/LIS_RST_NOAHMP401_201901010000.d01.nc",
)

RUNS = {
    "ENS_OL_2019": os.path.join(BASE_EXP, "ENS_OL_2019"),
    "DA_nocdf": os.path.join(BASE_EXP, "DA_nocdf_2019"),
    "DA_cdftrain": os.path.join(BASE_EXP, "DA_cdftrain_2019"),
    "DA_v2": os.path.join(BASE_EXP, "DA_v2_2019"),
}
DA_RUNS = ["DA_nocdf", "DA_cdftrain", "DA_v2"]

SECONDS_PER_DAY = 86400.0
MM_PER_M = 1000.0
N_ENSEM = 20


def get_monthly_restart_path(exp_dir, month_idx):
    """Chemin du restart instantané à 00:00 le 1er du mois suivant month_idx (1..12)."""
    if month_idx == 0:
        return INIT_RST
    if month_idx < 12:
        next_ym = f"2019{month_idx + 1:02d}"
    else:
        next_ym = "202001"
    path = os.path.join(
        exp_dir,
        f"output/2019-{month_idx:02d}/SURFACEMODEL/{next_ym}/LIS_RST_NOAHMP401_{next_ym}010000.d01.nc",
    )
    if not os.path.exists(path):
        raise FileNotFoundError(f"Restart instantané introuvable : {path}")
    return path


def read_restart_storage_domain_mean(rst_path, thicknesses, n_land):
    """
    Lit le stock d'eau instantané moyen (mm) sur les n_land pixels terre (moyenne des 20 membres) :
    S = sum(SMC_l * dz_l * 1000) + CANWAT + SNEQV + WA + WSLAKE.
    """
    with nc.Dataset(rst_path, "r") as ds:
        ntiles = len(ds.dimensions["ntiles"])
        assert ntiles == n_land * N_ENSEM, (
            f"ntiles={ntiles} != n_land*20 ({n_land * N_ENSEM}) dans {rst_path}"
        )
        smc = np.asarray(ds.variables["SMC"][:], dtype=np.float64)       # (4, ntiles)
        canwat = np.asarray(ds.variables["CANWAT"][:], dtype=np.float64) # (ntiles,)
        sneqv = np.asarray(ds.variables["SNEQV"][:], dtype=np.float64)   # (ntiles,)
        wa = np.asarray(ds.variables["WA"][:], dtype=np.float64)         # (ntiles,)
        wslake = np.asarray(ds.variables["WSLAKE"][:], dtype=np.float64) # (ntiles,)

    assert smc.shape == (4, ntiles), f"Forme SMC inattendue : {smc.shape}"
    for name, arr in [("SMC", smc), ("CANWAT", canwat), ("SNEQV", sneqv), ("WA", wa), ("WSLAKE", wslake)]:
        assert np.all(np.isfinite(arr)) and np.all(arr > -9000.0), f"Valeurs invalides dans {name} ({rst_path})"

    s_soil_tiles = sum(smc[l] * thicknesses[l] * MM_PER_M for l in range(4))
    # Moyenne des 20 membres par pixel puis moyenne sur les n_land pixels
    s_soil = float(s_soil_tiles.reshape(n_land, N_ENSEM).mean(axis=1).mean())
    s_can = float(canwat.reshape(n_land, N_ENSEM).mean(axis=1).mean())
    s_swe = float(sneqv.reshape(n_land, N_ENSEM).mean(axis=1).mean())
    s_wa = float(wa.reshape(n_land, N_ENSEM).mean(axis=1).mean())
    s_lake = float(wslake.reshape(n_land, N_ENSEM).mean(axis=1).mean())
    s_tot = s_soil + s_can + s_swe + s_wa + s_lake
    return {
        "S_total": s_tot,
        "S_soil": s_soil,
        "S_canwat": s_can,
        "S_sneqv": s_swe,
        "S_wa": s_wa,
        "S_wslake": s_lake,
    }


def collect_daily_fluxes_and_precip(exp_dir, land_mask):
    """
    Lit les 365 fichiers LIS_HIST de 2019 pour un run.
    Retourne les bilans mensuels (ET, Qs, Qsb, P, TotalPrecip) en mm et les champs journaliers
    de précipitations sur land_mask pour le contrôle pixel par pixel.
    """
    hist_files = sorted(
        glob.glob(os.path.join(exp_dir, "output/**/SURFACEMODEL/**/LIS_HIST_*.d01.nc"), recursive=True)
    )
    assert len(hist_files) == 365, f"{exp_dir}: {len(hist_files)} fichiers LIS_HIST trouvés (attendu 365)"

    monthly = {
        m: {"n_days": 0, "ET": 0.0, "Qs": 0.0, "Qsb": 0.0, "P": 0.0, "TotalPrecip": 0.0}
        for m in range(1, 13)
    }
    daily_totp = {}
    daily_rs = {}

    for f in hist_files:
        with nc.Dataset(f, "r") as ds:
            dt_str = ed16.parse_hymap_date_from_dataset(ds)
            dt = datetime.datetime.strptime(dt_str, "%Y-%m-%d").date()
            assert dt.year == 2019, f"Date hors 2019 : {dt_str} ({f})"
            m = dt.month

            def _read2d(vname):
                arr = ds.variables[vname][:]
                if arr.ndim == 3:
                    arr = arr[0]
                return np.asarray(arr[land_mask], dtype=np.float64)

            evap = _read2d("Evap_tavg")
            qs = _read2d("Qs_tavg")
            qsb = _read2d("Qsb_tavg")
            rainf = _read2d("Rainf_tavg")
            snowf = _read2d("Snowf_tavg")
            totp = _read2d("TotalPrecip_tavg")

        rs = rainf + snowf
        monthly[m]["n_days"] += 1
        monthly[m]["ET"] += float(np.mean(evap)) * SECONDS_PER_DAY
        monthly[m]["Qs"] += float(np.mean(qs)) * SECONDS_PER_DAY
        monthly[m]["Qsb"] += float(np.mean(qsb)) * SECONDS_PER_DAY
        monthly[m]["P"] += float(np.mean(rs)) * SECONDS_PER_DAY
        monthly[m]["TotalPrecip"] += float(np.mean(totp)) * SECONDS_PER_DAY

        daily_totp[dt_str] = totp
        daily_rs[dt_str] = rs

    for m in range(1, 13):
        exp_days = calendar.monthrange(2019, m)[1]
        assert monthly[m]["n_days"] == exp_days, f"{exp_dir} mois {m}: {monthly[m]['n_days']} != {exp_days}"

    return monthly, daily_totp, daily_rs


def collect_proposed_increments(exp_dir, land_mask, thicknesses):
    """
    Calcule par mois et en annuel les incréments proposés issus de anlys_incr (mm, moyenne domaine terre) :
    - W_prop_net_mm : somme cycle de mean_land(w_col)
    - W_prop_pos_mm : somme cycle de mean_land(max(w_col, 0))
    - W_prop_neg_mm : somme cycle de mean_land(min(w_col, 0))
    - W_prop_abs_mm : somme cycle de mean_land(|w_col|)
    """
    pattern = os.path.join(exp_dir, "output/**/EnKF/**/*_incr*.nc")
    incr_files = sorted(glob.glob(pattern, recursive=True))
    if not incr_files:
        raise FileNotFoundError(f"Aucun fichier d'incréments trouvé dans {exp_dir}")

    monthly = {
        m: {"n_cycles": 0, "W_net": 0.0, "W_pos": 0.0, "W_neg": 0.0, "W_abs": 0.0}
        for m in range(1, 13)
    }

    for f in incr_files:
        dt = ed16.parse_cycle_datetime(f)
        assert dt.year == 2019, f"Cycle hors 2019 : {dt} ({f})"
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

        vals = w_col[valid_mask]
        assert len(vals) > 0, f"Aucune maille valide dans {f}"
        monthly[m]["n_cycles"] += 1
        monthly[m]["W_net"] += float(np.mean(vals))
        monthly[m]["W_pos"] += float(np.mean(np.maximum(vals, 0.0)))
        monthly[m]["W_neg"] += float(np.mean(np.minimum(vals, 0.0)))
        monthly[m]["W_abs"] += float(np.mean(np.abs(vals)))

    for m in range(1, 13):
        rec = monthly[m]
        assert abs((rec["W_pos"] + rec["W_neg"]) - rec["W_net"]) < 1e-9
        assert abs((rec["W_pos"] - rec["W_neg"]) - rec["W_abs"]) < 1e-9

    return monthly


def main():
    os.makedirs(REPORTS_DIR, exist_ok=True)
    land_mask = ed16.load_domain_mask(DOMAIN_FILE)
    n_land = int(land_mask.sum())

    # Validation des épaisseurs de couches dans les configs LIS
    thicknesses = None
    for run_name, exp_dir in RUNS.items():
        cfg = sorted(glob.glob(os.path.join(exp_dir, "generated/configs/*.config")))[0]
        th = ed16.read_and_validate_layer_thicknesses(cfg)
        thicknesses = th if thicknesses is None else thicknesses
        assert th == thicknesses

    # 1. Lecture flux journaliers, restarts mensuels et incréments proposés
    fluxes_by_run = {}
    daily_totp_by_run = {}
    daily_rs_by_run = {}
    rst_by_run = {}
    incr_by_run = {}

    for run_name, exp_dir in RUNS.items():
        print(f"[INFO] Lecture {run_name}...", flush=True)
        fluxes_by_run[run_name], daily_totp_by_run[run_name], daily_rs_by_run[run_name] = (
            collect_daily_fluxes_and_precip(exp_dir, land_mask)
        )
        rst_by_run[run_name] = {
            m: read_restart_storage_domain_mean(get_monthly_restart_path(exp_dir, m), thicknesses, n_land)
            for m in range(0, 13)
        }
        if run_name in DA_RUNS:
            incr_by_run[run_name] = collect_proposed_increments(exp_dir, land_mask, thicknesses)
        print(f"[OK] {run_name} lu.", flush=True)

    # 2. Contrôle des précipitations (DA vs ENS_OL_2019)
    dates_sorted = sorted(daily_totp_by_run["ENS_OL_2019"].keys())
    assert len(dates_sorted) == 365
    precip_rows = []
    ens_p_ann = sum(fluxes_by_run["ENS_OL_2019"][m]["P"] for m in range(1, 13))
    ens_totp_ann = sum(fluxes_by_run["ENS_OL_2019"][m]["TotalPrecip"] for m in range(1, 13))

    for da in DA_RUNS:
        max_diff_totp_rate = 0.0
        max_diff_rs_rate = 0.0
        max_day_totp = ""
        max_day_rs = ""
        for dt_str in dates_sorted:
            d_totp = float(np.max(np.abs(daily_totp_by_run[da][dt_str] - daily_totp_by_run["ENS_OL_2019"][dt_str])))
            d_rs = float(np.max(np.abs(daily_rs_by_run[da][dt_str] - daily_rs_by_run["ENS_OL_2019"][dt_str])))
            if d_totp > max_diff_totp_rate:
                max_diff_totp_rate = d_totp
                max_day_totp = dt_str
            if d_rs > max_diff_rs_rate:
                max_diff_rs_rate = d_rs
                max_day_rs = dt_str

        da_p_ann = sum(fluxes_by_run[da][m]["P"] for m in range(1, 13))
        da_totp_ann = sum(fluxes_by_run[da][m]["TotalPrecip"] for m in range(1, 13))
        precip_rows.append({
            "Run": da,
            "Reference": "ENS_OL_2019",
            "Max_abs_daily_pixel_diff_TotalPrecip_kg_m2_s": max_diff_totp_rate,
            "Max_abs_daily_pixel_diff_TotalPrecip_mm_d": max_diff_totp_rate * SECONDS_PER_DAY,
            "Date_max_TotalPrecip": max_day_totp if max_day_totp else "none",
            "Max_abs_daily_pixel_diff_Rainf_Snowf_kg_m2_s": max_diff_rs_rate,
            "Max_abs_daily_pixel_diff_Rainf_Snowf_mm_d": max_diff_rs_rate * SECONDS_PER_DAY,
            "Date_max_Rainf_Snowf": max_day_rs if max_day_rs else "none",
            "P_annual_ENS_OL_mm": ens_p_ann,
            "P_annual_DA_mm": da_p_ann,
            "Delta_P_annual_Rainf_Snowf_mm": da_p_ann - ens_p_ann,
            "TotalPrecip_annual_ENS_OL_mm": ens_totp_ann,
            "TotalPrecip_annual_DA_mm": da_totp_ann,
            "Delta_TotalPrecip_annual_mm": da_totp_ann - ens_totp_ann,
        })

    df_precip = pd.DataFrame(precip_rows)
    out_precip_csv = os.path.join(REPORTS_DIR, "phase4_precip_check_2019.csv")
    df_precip.to_csv(out_precip_csv, index=False)
    print(f"[OK] Écrit : {out_precip_csv}")

    # 3. Assemblage du bilan mensuel et annuel (4 runs)
    # Vérifications croisées contre les CSV committés
    df_ref_inc = pd.read_csv(os.path.join(REPORTS_DIR, "phase4_decision16_increments_by_period.csv"))
    df_ref_diag = pd.read_csv(os.path.join(REPORTS_DIR, "phase4_decision16_diagnostics.csv"))
    df_ref_ens = pd.read_csv(os.path.join(REPORTS_DIR, "phase4_ens_ol_2019_runoff.csv"))

    # Calcul des résidus par mois et par run
    raw_records = {}
    for run_name in RUNS.keys():
        raw_records[run_name] = {}
        for m in range(1, 13):
            s0 = rst_by_run[run_name][m - 1]
            s1 = rst_by_run[run_name][m]
            ds_tot = s1["S_total"] - s0["S_total"]
            ds_soil = s1["S_soil"] - s0["S_soil"]
            ds_can = s1["S_canwat"] - s0["S_canwat"]
            ds_swe = s1["S_sneqv"] - s0["S_sneqv"]
            ds_wa = s1["S_wa"] - s0["S_wa"]
            ds_lake = s1["S_wslake"] - s0["S_wslake"]

            fl = fluxes_by_run[run_name][m]
            et = fl["ET"]
            qs = fl["Qs"]
            qsb = fl["Qsb"]
            q = qs + qsb
            p = fl["P"]
            r_val = ds_tot + et + q - p

            inc = incr_by_run[run_name][m] if run_name in DA_RUNS else None
            raw_records[run_name][f"2019-{m:02d}"] = {
                "n_days": fl["n_days"],
                "n_cycles": inc["n_cycles"] if inc else 0,
                "dS_total_mm": ds_tot,
                "dS_soil_mm": ds_soil,
                "dS_canwat_mm": ds_can,
                "dS_sneqv_mm": ds_swe,
                "dS_wa_mm": ds_wa,
                "dS_wslake_mm": ds_lake,
                "ET_mm": et,
                "Qs_mm": qs,
                "Qsb_mm": qsb,
                "Q_mm": q,
                "P_mm": p,
                "R_mm": r_val,
                "W_prop_net_mm": inc["W_net"] if inc else np.nan,
                "W_prop_pos_mm": inc["W_pos"] if inc else np.nan,
                "W_prop_neg_mm": inc["W_neg"] if inc else np.nan,
                "W_prop_abs_mm": inc["W_abs"] if inc else np.nan,
            }

        # Annuel = somme des 12 mois + vérification télescopage exact des restarts
        ann_sum_ds = sum(raw_records[run_name][f"2019-{m:02d}"]["dS_total_mm"] for m in range(1, 13))
        direct_ds = rst_by_run[run_name][12]["S_total"] - rst_by_run[run_name][0]["S_total"]
        assert abs(ann_sum_ds - direct_ds) < 1e-9, f"{run_name}: télescopage dS {ann_sum_ds} vs {direct_ds}"

        ann = {
            "n_days": sum(raw_records[run_name][f"2019-{m:02d}"]["n_days"] for m in range(1, 13)),
            "n_cycles": sum(raw_records[run_name][f"2019-{m:02d}"]["n_cycles"] for m in range(1, 13)),
        }
        for k in [
            "dS_total_mm", "dS_soil_mm", "dS_canwat_mm", "dS_sneqv_mm", "dS_wa_mm", "dS_wslake_mm",
            "ET_mm", "Qs_mm", "Qsb_mm", "Q_mm", "P_mm", "R_mm",
        ]:
            ann[k] = sum(raw_records[run_name][f"2019-{m:02d}"][k] for m in range(1, 13))

        if run_name in DA_RUNS:
            for k in ["W_prop_net_mm", "W_prop_pos_mm", "W_prop_neg_mm", "W_prop_abs_mm"]:
                ann[k] = sum(raw_records[run_name][f"2019-{m:02d}"][k] for m in range(1, 13))
        else:
            for k in ["W_prop_net_mm", "W_prop_pos_mm", "W_prop_neg_mm", "W_prop_abs_mm"]:
                ann[k] = np.nan

        raw_records[run_name]["Annuel_2019"] = ann

    # Contrôles d'intégrité vs CSV committés
    row_diag_q = df_ref_diag[df_ref_diag["Diagnostic"] == "Bilan_Ruissellement_NoahMP"].iloc[0]
    for da in DA_RUNS:
        q_ann = raw_records[da]["Annuel_2019"]["Q_mm"]
        q_ref = float(row_diag_q[da])
        assert abs(q_ann - q_ref) < 1e-5, f"{da}: Q_ann={q_ann} vs ref={q_ref}"

        w_ann = raw_records[da]["Annuel_2019"]["W_prop_net_mm"]
        w_ref = float(
            df_ref_inc[(df_ref_inc["Experiment"] == da) & (df_ref_inc["Periode"] == "Annuel_2019")]["Total_Water_mm"].iloc[0]
        )
        assert abs(w_ann - w_ref) < 1e-6, f"{da}: W_prop_net={w_ann} vs ref={w_ref}"

    q_ens_ann = raw_records["ENS_OL_2019"]["Annuel_2019"]["Q_mm"]
    q_ens_ref = float(df_ref_ens[df_ref_ens["Run"] == "ENS_OL_2019"]["Runoff_Qs_plus_Qsb_mm_an"].iloc[0])
    assert abs(q_ens_ann - q_ens_ref) < 1e-5, f"ENS_OL_2019: Q_ann={q_ens_ann} vs ref={q_ens_ref}"
    print("[ASSERT OK] Reproduction exacte de Q_mm (4 runs) et W_prop_net_mm (3 DA) vérifiée.")

    # Construction table finale (mensuel + annuel)
    periods = [f"2019-{m:02d}" for m in range(1, 13)] + ["Annuel_2019"]
    out_rows = []
    for p_label in periods:
        r_ens = raw_records["ENS_OL_2019"][p_label]["R_mm"]
        for run_name in RUNS.keys():
            rec = raw_records[run_name][p_label]
            if run_name == "ENS_OL_2019":
                w_app = 0.0
                gap = np.nan
            else:
                w_app = rec["R_mm"] - r_ens
                gap = rec["W_prop_net_mm"] - w_app

            out_rows.append({
                "Periode": p_label,
                "Run": run_name,
                "N_jours": rec["n_days"],
                "N_cycles_DA": rec["n_cycles"],
                "dS_total_mm": rec["dS_total_mm"],
                "dS_soil_mm": rec["dS_soil_mm"],
                "dS_canwat_mm": rec["dS_canwat_mm"],
                "dS_sneqv_mm": rec["dS_sneqv_mm"],
                "dS_wa_mm": rec["dS_wa_mm"],
                "dS_wslake_mm": rec["dS_wslake_mm"],
                "ET_mm": rec["ET_mm"],
                "Qs_mm": rec["Qs_mm"],
                "Qsb_mm": rec["Qsb_mm"],
                "Q_mm": rec["Q_mm"],
                "P_mm": rec["P_mm"],
                "R_mm": rec["R_mm"],
                "W_app_mm": w_app,
                "W_prop_net_mm": rec["W_prop_net_mm"],
                "W_prop_pos_mm": rec["W_prop_pos_mm"],
                "W_prop_neg_mm": rec["W_prop_neg_mm"],
                "W_prop_abs_mm": rec["W_prop_abs_mm"],
                "Gap_prop_minus_app_mm": gap,
            })

    df_out = pd.DataFrame(out_rows)
    out_csv = os.path.join(REPORTS_DIR, "phase4_applied_water_2019.csv")
    df_out.to_csv(out_csv, index=False)
    print(f"[OK] Écrit : {out_csv} ({len(df_out)} lignes)")

    # 4. Rapport Markdown sans chiffre en dur ni phrase interprétative
    def fmt(x, dec=4):
        if pd.isna(x):
            return "—"
        return f"{float(x):.{dec}f}"

    md_lines = [
        "# Bilan d'eau et eau réellement appliquée par l'assimilation — Domaine NorthMor 2019 (Décision 16)\n",
        f"- **Date de génération :** {datetime.date.today().isoformat()}",
        "- **Statut :** Diagnostic post hoc non décisionnel (Décision 16). Le verdict de la Décision 16 reste inchangé.",
        f"- **Domaine :** `LANDMASK == 1` (`{n_land}` mailles terre, `N_ensem = {N_ENSEM}` membres)",
        "- **Sorties CSV :** `reports/phase4_precip_check_2019.csv`, `reports/phase4_applied_water_2019.csv`\n",
        "## 1. Contrôle des précipitations (DA vs `ENS_OL_2019`, 365 jours)\n",
    ]

    p_disp = pd.DataFrame([
        {
            "Run": r["Run"],
            "Max_diff_TotalPrecip (mm/j)": f"{r['Max_abs_daily_pixel_diff_TotalPrecip_mm_d']:.3e}",
            "Max_diff_Rainf+Snowf (mm/j)": f"{r['Max_abs_daily_pixel_diff_Rainf_Snowf_mm_d']:.3e}",
            "P_ENS_OL (mm/an)": fmt(r["P_annual_ENS_OL_mm"], 4),
            "P_DA (mm/an)": fmt(r["P_annual_DA_mm"], 4),
            "Delta_P_Rainf+Snowf (mm/an)": f"{r['Delta_P_annual_Rainf_Snowf_mm']:+.6f}",
            "Delta_TotalPrecip (mm/an)": f"{r['Delta_TotalPrecip_annual_mm']:+.6f}",
        }
        for _, r in df_precip.iterrows()
    ])
    md_lines.append(ed16.df_to_markdown(p_disp))
    md_lines.append("\n")

    md_lines.append("## 2. Synthèse annuelle 2019 (mm/an, moyenne domaine terre)\n")
    df_ann = df_out[df_out["Periode"] == "Annuel_2019"].copy()
    ann_disp = pd.DataFrame([
        {
            "Run": r["Run"],
            "dS_total": fmt(r["dS_total_mm"], 3),
            "dS_soil": fmt(r["dS_soil_mm"], 3),
            "dS_wa": fmt(r["dS_wa_mm"], 3),
            "ET": fmt(r["ET_mm"], 3),
            "Q": fmt(r["Q_mm"], 3),
            "P": fmt(r["P_mm"], 3),
            "R": fmt(r["R_mm"], 3),
            "W_app": fmt(r["W_app_mm"], 3),
            "W_prop_net": fmt(r["W_prop_net_mm"], 3),
            "W_prop_pos": fmt(r["W_prop_pos_mm"], 3),
            "W_prop_neg": fmt(r["W_prop_neg_mm"], 3),
            "W_prop_abs": fmt(r["W_prop_abs_mm"], 3),
            "Prop - App": fmt(r["Gap_prop_minus_app_mm"], 3),
        }
        for _, r in df_ann.iterrows()
    ])
    md_lines.append(ed16.df_to_markdown(ann_disp))
    md_lines.append("\n")

    md_lines.append("## 3. Décomposition mensuelle 2019 (mm/mois, moyenne domaine terre)\n")
    df_m = df_out[df_out["Periode"] != "Annuel_2019"].copy()
    m_disp = pd.DataFrame([
        {
            "Mois": r["Periode"],
            "Run": r["Run"],
            "dS": fmt(r["dS_total_mm"], 2),
            "ET": fmt(r["ET_mm"], 2),
            "Q": fmt(r["Q_mm"], 2),
            "P": fmt(r["P_mm"], 2),
            "R": fmt(r["R_mm"], 3),
            "W_app": fmt(r["W_app_mm"], 2),
            "W_prop_net": fmt(r["W_prop_net_mm"], 2),
            "W_prop_pos": fmt(r["W_prop_pos_mm"], 2),
            "W_prop_neg": fmt(r["W_prop_neg_mm"], 2),
            "W_prop_abs": fmt(r["W_prop_abs_mm"], 2),
            "Prop - App": fmt(r["Gap_prop_minus_app_mm"], 2),
        }
        for _, r in df_m.iterrows()
    ])
    md_lines.append(ed16.df_to_markdown(m_disp))
    md_lines.append("")

    out_md = os.path.join(REPORTS_DIR, "phase4_applied_water_2019_report.md")
    with open(out_md, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines))
    print(f"[OK] Écrit : {out_md}")


if __name__ == "__main__":
    main()
