#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/27_phase4_closure_diagnostics.py

Bloc 2 (pré-enregistré dans docs/decisions.md, commit a3fe4a8 — post hoc, non décisionnel) :
Origine du résidu de fermeture de bilan de ENS_OL_2019 (+69.466 mm/an, +4.209 mm en janv. 2019) :
- 2a : Documentation exacte des fichiers de perturbations (noahmp_sm_pertattribs.txt,
       forcing_pertattribs.txt, noahmp_sm_attribs.txt) et du code Fortran LIS appliquant
       les perturbations d'état et le QC/clamping/recentrage (chemins et numéros de lignes).
- 2b : Test LIS 1 mois ENS_OL_nostpert_201901 (janvier 2019, perturbations d'état désactivées,
       State perturbation algorithm: "none") : calcul de R = ΔS + ET + Q - P selon la méthode
       exacte du script 20 et comparaison à R(ENS_OL_2019) janv. 2019 (+4.209 mm) et R(OL_p1) janv. 2019.
- 2c : Fermeture mensuelle et annuelle 2019 de l'Open Loop déterministe P1 (OL_p1,
       OPL_noirr_2016_2020) selon la définition exacte du script 20 (restarts instantanés
       2019-01-01 à 2020-01-01), avec assertion (< 1e-9) contre phase4_budget_components_2019.csv.
- 2d : Audit de la formule utilisée dans NoahMP_Morocco/paper1/REPORT_A6b.md pour estimer
       l'eau appliquée (applied_increment_mm dans step_a6_interannual_variability.py).

Sorties :
- reports/phase4_closure_diagnostics_2019.csv
- reports/phase4_closure_diagnostics_report.md
"""

import os
import glob
import calendar
import difflib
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

INIT_RST_ENS = os.path.join(
    BASE_EXP,
    "ENS_OL_2018Q4/output/2018Q4/SURFACEMODEL/201901/LIS_RST_NOAHMP401_201901010000.d01.nc",
)
NOSTPERT_DIR = os.path.join(BASE_EXP, "ENS_OL_nostpert_201901")
ENS_OL_DIR = os.path.join(BASE_EXP, "ENS_OL_2019")
OL_P1_DIR = os.path.join(P1_DIR, "experiments/NorthMor/matrix_2016_2020/OPL_noirr_2016_2020")
INIT_RST_OL = os.path.join(
    OL_P1_DIR,
    "output/2018-12/SURFACEMODEL/201901/LIS_RST_NOAHMP401_201901010000.d01.nc",
)

CFG_ENS_JAN = os.path.join(ENS_OL_DIR, "generated/configs/lis_ENS_OL_2019_2019-01.config")
CFG_NOSTPERT_JAN = os.path.join(NOSTPERT_DIR, "generated/configs/lis_ENS_OL_nostpert_201901.config")

E2A_CSV = os.path.join(REPORTS_DIR, "phase4_applied_water_2019.csv")
COMP_CSV = os.path.join(REPORTS_DIR, "phase4_budget_components_2019.csv")

SECONDS_PER_DAY = 86400.0
MM_PER_M = 1000.0
THICKNESSES = [0.1, 0.3, 0.6, 1.0]


def read_rst_domain_mean(rst_path, n_land, n_ensem):
    with nc.Dataset(rst_path, "r") as ds:
        ntiles = len(ds.dimensions["ntiles"])
        assert ntiles == n_land * n_ensem, f"ntiles={ntiles} != {n_land * n_ensem} ({rst_path})"
        smc = np.asarray(ds.variables["SMC"][:], dtype=np.float64)
        canwat = np.asarray(ds.variables["CANWAT"][:], dtype=np.float64)
        sneqv = np.asarray(ds.variables["SNEQV"][:], dtype=np.float64)
        wa = np.asarray(ds.variables["WA"][:], dtype=np.float64)
        wslake = np.asarray(ds.variables["WSLAKE"][:], dtype=np.float64)

    def _m(v):
        return float(v.mean()) if n_ensem == 1 else float(v.reshape(n_land, n_ensem).mean(axis=1).mean())

    s_l = [_m(smc[l]) * THICKNESSES[l] * MM_PER_M for l in range(4)]
    s_soil = sum(s_l)
    s_can = _m(canwat)
    s_swe = _m(sneqv)
    s_wa = _m(wa)
    s_lake = _m(wslake)
    return {
        "S_L1": s_l[0], "S_L2": s_l[1], "S_L3": s_l[2], "S_L4": s_l[3],
        "S_soil": s_soil, "S_canwat": s_can, "S_sneqv": s_swe, "S_wa": s_wa, "S_wslake": s_lake,
        "S_total": s_soil + s_can + s_swe + s_wa + s_lake,
    }


def accumulate_fluxes(hist_files, land_mask, expected_year_month=None):
    by_month = {}
    daily_p = {}
    for f in hist_files:
        with nc.Dataset(f, "r") as ds:
            dt_str = ed16.parse_hymap_date_from_dataset(ds)
            if not dt_str.startswith("2019-"):
                continue
            ym = dt_str[:7]
            if expected_year_month is not None and ym != expected_year_month:
                continue

            def _r(vname):
                arr = ds.variables[vname][:]
                if arr.ndim == 3:
                    arr = arr[0]
                return np.asarray(arr[land_mask], dtype=np.float64)

            ev = _r("Evap_tavg")
            qs = _r("Qs_tavg")
            qsb = _r("Qsb_tavg")
            p_rs = _r("Rainf_tavg") + _r("Snowf_tavg")

        rec = by_month.setdefault(ym, {"n_days": 0, "ET": 0.0, "Qs": 0.0, "Qsb": 0.0, "P": 0.0})
        rec["n_days"] += 1
        rec["ET"] += float(np.mean(ev)) * SECONDS_PER_DAY
        rec["Qs"] += float(np.mean(qs)) * SECONDS_PER_DAY
        rec["Qsb"] += float(np.mean(qsb)) * SECONDS_PER_DAY
        rec["P"] += float(np.mean(p_rs)) * SECONDS_PER_DAY
        daily_p[dt_str] = p_rs
    return by_month, daily_p


def main():
    os.makedirs(REPORTS_DIR, exist_ok=True)
    land_mask = ed16.load_domain_mask(DOMAIN_FILE)
    n_land = int(land_mask.sum())

    rows = []

    # --- 1. ENS_OL_nostpert_201901 (Bloc 2b, janvier 2019) ---
    nost_hist = sorted(glob.glob(os.path.join(NOSTPERT_DIR, "output/2019-01/SURFACEMODEL/**/LIS_HIST_*.d01.nc"), recursive=True))
    assert len(nost_hist) == 31, f"ENS_OL_nostpert_201901: {len(nost_hist)} fichiers LIS_HIST (attendu 31)"
    nost_fl, nost_daily_p = accumulate_fluxes(nost_hist, land_mask, expected_year_month="2019-01")
    assert nost_fl["2019-01"]["n_days"] == 31

    nost_rst0 = read_rst_domain_mean(INIT_RST_ENS, n_land, 20)
    nost_rst1 = read_rst_domain_mean(
        os.path.join(NOSTPERT_DIR, "output/2019-01/SURFACEMODEL/201902/LIS_RST_NOAHMP401_201902010000.d01.nc"),
        n_land, 20,
    )
    fl_ns = nost_fl["2019-01"]
    dS_ns = nost_rst1["S_total"] - nost_rst0["S_total"]
    Q_ns = fl_ns["Qs"] + fl_ns["Qsb"]
    R_ns = dS_ns + fl_ns["ET"] + Q_ns - fl_ns["P"]

    rows.append({
        "run": "ENS_OL_nostpert_201901",
        "period": "2019-01",
        "n_ensem": 20,
        "state_pert": "none",
        "forcing_pert": "GMAO scheme",
        "n_days": fl_ns["n_days"],
        "P_mm": fl_ns["P"],
        "ET_mm": fl_ns["ET"],
        "Qs_mm": fl_ns["Qs"],
        "Qsb_mm": fl_ns["Qsb"],
        "Q_mm": Q_ns,
        "dS_L1_mm": nost_rst1["S_L1"] - nost_rst0["S_L1"],
        "dS_L2_mm": nost_rst1["S_L2"] - nost_rst0["S_L2"],
        "dS_L3_mm": nost_rst1["S_L3"] - nost_rst0["S_L3"],
        "dS_L4_mm": nost_rst1["S_L4"] - nost_rst0["S_L4"],
        "dS_soil_mm": nost_rst1["S_soil"] - nost_rst0["S_soil"],
        "dS_wa_mm": nost_rst1["S_wa"] - nost_rst0["S_wa"],
        "dS_canwat_mm": nost_rst1["S_canwat"] - nost_rst0["S_canwat"],
        "dS_sneqv_mm": nost_rst1["S_sneqv"] - nost_rst0["S_sneqv"],
        "dS_wslake_mm": nost_rst1["S_wslake"] - nost_rst0["S_wslake"],
        "dS_total_mm": dS_ns,
        "R_mm": R_ns,
    })

    # Contrôle précipitation ENS_OL_nostpert_201901 vs ENS_OL_2019 (janvier)
    ens_jan_hist = sorted(glob.glob(os.path.join(ENS_OL_DIR, "output/2019-01/SURFACEMODEL/**/LIS_HIST_*.d01.nc"), recursive=True))
    ens_fl, ens_daily_p = accumulate_fluxes(ens_jan_hist, land_mask, expected_year_month="2019-01")
    max_p_diff_jan = max(float(np.max(np.abs(nost_daily_p[d] - ens_daily_p[d]))) for d in nost_daily_p)
    delta_p_jan_mm = fl_ns["P"] - ens_fl["2019-01"]["P"]
    print(f"[CHECK PRECIP JAN] nostpert vs ENS_OL: max_pixel_diff={max_p_diff_jan:.3e} kg/m2/s, dP_jan={delta_p_jan_mm:+.6f} mm")

    # Référence ENS_OL_2019 janvier et annuel (assertion < 1e-9 contre E2a)
    df_e2a = pd.read_csv(E2A_CSV)
    ens_jan_ref = df_e2a[(df_e2a["Periode"] == "2019-01") & (df_e2a["Run"] == "ENS_OL_2019")].iloc[0]
    ens_ann_ref = df_e2a[(df_e2a["Periode"] == "Annuel_2019") & (df_e2a["Run"] == "ENS_OL_2019")].iloc[0]

    ens_rst1 = read_rst_domain_mean(
        os.path.join(ENS_OL_DIR, "output/2019-01/SURFACEMODEL/201902/LIS_RST_NOAHMP401_201902010000.d01.nc"),
        n_land, 20,
    )
    ens_dS_jan = ens_rst1["S_total"] - nost_rst0["S_total"]
    ens_Q_jan = ens_fl["2019-01"]["Qs"] + ens_fl["2019-01"]["Qsb"]
    ens_R_jan = ens_dS_jan + ens_fl["2019-01"]["ET"] + ens_Q_jan - ens_fl["2019-01"]["P"]
    assert abs(ens_R_jan - float(ens_jan_ref["R_mm"])) < 1e-9, f"ENS_OL jan R mismatch: {ens_R_jan} vs {ens_jan_ref['R_mm']}"
    print(f"[ASSERT ENS_OL JAN OK] R(ENS_OL_2019 jan) = {ens_R_jan:+.6f} mm | R(ENS_OL_nostpert jan) = {R_ns:+.6f} mm")

    rows.append({
        "run": "ENS_OL_2019",
        "period": "2019-01",
        "n_ensem": 20,
        "state_pert": "GMAO scheme",
        "forcing_pert": "GMAO scheme",
        "n_days": 31,
        "P_mm": ens_fl["2019-01"]["P"],
        "ET_mm": ens_fl["2019-01"]["ET"],
        "Qs_mm": ens_fl["2019-01"]["Qs"],
        "Qsb_mm": ens_fl["2019-01"]["Qsb"],
        "Q_mm": ens_Q_jan,
        "dS_L1_mm": ens_rst1["S_L1"] - nost_rst0["S_L1"],
        "dS_L2_mm": ens_rst1["S_L2"] - nost_rst0["S_L2"],
        "dS_L3_mm": ens_rst1["S_L3"] - nost_rst0["S_L3"],
        "dS_L4_mm": ens_rst1["S_L4"] - nost_rst0["S_L4"],
        "dS_soil_mm": ens_rst1["S_soil"] - nost_rst0["S_soil"],
        "dS_wa_mm": ens_rst1["S_wa"] - nost_rst0["S_wa"],
        "dS_canwat_mm": ens_rst1["S_canwat"] - nost_rst0["S_canwat"],
        "dS_sneqv_mm": ens_rst1["S_sneqv"] - nost_rst0["S_sneqv"],
        "dS_wslake_mm": ens_rst1["S_wslake"] - nost_rst0["S_wslake"],
        "dS_total_mm": ens_dS_jan,
        "R_mm": ens_R_jan,
    })

    # --- 2. OL_p1 déterministe 2019 (Bloc 2c, mensuel + annuel) ---
    ol_hist = []
    for m in range(1, 13):
        ol_hist.extend(sorted(glob.glob(os.path.join(OL_P1_DIR, f"output/2019-{m:02d}/SURFACEMODEL/**/LIS_HIST_*.d01.nc"), recursive=True)))
    ol_fl, _ = accumulate_fluxes(ol_hist, land_mask)

    ol_rsts = {0: read_rst_domain_mean(INIT_RST_OL, n_land, 1)}
    for m in range(1, 13):
        next_ym = f"2019{m + 1:02d}" if m < 12 else "202001"
        p_rst = os.path.join(OL_P1_DIR, f"output/2019-{m:02d}/SURFACEMODEL/{next_ym}/LIS_RST_NOAHMP401_{next_ym}010000.d01.nc")
        ol_rsts[m] = read_rst_domain_mean(p_rst, n_land, 1)

    for m in range(1, 13):
        ym = f"2019-{m:02d}"
        fl = ol_fl[ym]
        assert fl["n_days"] == calendar.monthrange(2019, m)[1]
        s0, s1 = ol_rsts[m - 1], ol_rsts[m]
        dS_tot = s1["S_total"] - s0["S_total"]
        Q_m = fl["Qs"] + fl["Qsb"]
        R_m = dS_tot + fl["ET"] + Q_m - fl["P"]
        rows.append({
            "run": "OL_p1",
            "period": ym,
            "n_ensem": 1,
            "state_pert": "none",
            "forcing_pert": "none",
            "n_days": fl["n_days"],
            "P_mm": fl["P"],
            "ET_mm": fl["ET"],
            "Qs_mm": fl["Qs"],
            "Qsb_mm": fl["Qsb"],
            "Q_mm": Q_m,
            "dS_L1_mm": s1["S_L1"] - s0["S_L1"],
            "dS_L2_mm": s1["S_L2"] - s0["S_L2"],
            "dS_L3_mm": s1["S_L3"] - s0["S_L3"],
            "dS_L4_mm": s1["S_L4"] - s0["S_L4"],
            "dS_soil_mm": s1["S_soil"] - s0["S_soil"],
            "dS_wa_mm": s1["S_wa"] - s0["S_wa"],
            "dS_canwat_mm": s1["S_canwat"] - s0["S_canwat"],
            "dS_sneqv_mm": s1["S_sneqv"] - s0["S_sneqv"],
            "dS_wslake_mm": s1["S_wslake"] - s0["S_wslake"],
            "dS_total_mm": dS_tot,
            "R_mm": R_m,
        })

    # Cumul annuel OL_p1 + assertion contre phase4_budget_components_2019.csv
    s0, s1 = ol_rsts[0], ol_rsts[12]
    P_yr = sum(ol_fl[f"2019-{m:02d}"]["P"] for m in range(1, 13))
    ET_yr = sum(ol_fl[f"2019-{m:02d}"]["ET"] for m in range(1, 13))
    Qs_yr = sum(ol_fl[f"2019-{m:02d}"]["Qs"] for m in range(1, 13))
    Qsb_yr = sum(ol_fl[f"2019-{m:02d}"]["Qsb"] for m in range(1, 13))
    Q_yr = Qs_yr + Qsb_yr
    dS_yr = s1["S_total"] - s0["S_total"]
    R_yr = dS_yr + ET_yr + Q_yr - P_yr

    df_comp = pd.read_csv(COMP_CSV)
    ol_ref = df_comp[(df_comp["zone"] == "Domain") & (df_comp["run"] == "OL_p1")].iloc[0]
    for col, val in [("P_mm", P_yr), ("ET_mm", ET_yr), ("Q_mm", Q_yr), ("dS_total_mm", dS_yr), ("R_mm", R_yr)]:
        assert abs(val - float(ol_ref[col])) < 1e-9, f"OL_p1 {col} mismatch: {val} vs {ol_ref[col]}"
    print(f"[ASSERT OL_p1 ANNUAL OK] R(OL_p1 2019) = {R_yr:+.6f} mm/an (vs ENS_OL_2019 {float(ens_ann_ref['R_mm']):+.6f} mm/an)")

    rows.append({
        "run": "OL_p1",
        "period": "Annuel_2019",
        "n_ensem": 1,
        "state_pert": "none",
        "forcing_pert": "none",
        "n_days": 365,
        "P_mm": P_yr,
        "ET_mm": ET_yr,
        "Qs_mm": Qs_yr,
        "Qsb_mm": Qsb_yr,
        "Q_mm": Q_yr,
        "dS_L1_mm": s1["S_L1"] - s0["S_L1"],
        "dS_L2_mm": s1["S_L2"] - s0["S_L2"],
        "dS_L3_mm": s1["S_L3"] - s0["S_L3"],
        "dS_L4_mm": s1["S_L4"] - s0["S_L4"],
        "dS_soil_mm": s1["S_soil"] - s0["S_soil"],
        "dS_wa_mm": s1["S_wa"] - s0["S_wa"],
        "dS_canwat_mm": s1["S_canwat"] - s0["S_canwat"],
        "dS_sneqv_mm": s1["S_sneqv"] - s0["S_sneqv"],
        "dS_wslake_mm": s1["S_wslake"] - s0["S_wslake"],
        "dS_total_mm": dS_yr,
        "R_mm": R_yr,
    })

    # Ajouter aussi ENS_OL_2019 Annuel_2019 pour lecture directe
    ens_comp = df_comp[(df_comp["zone"] == "Domain") & (df_comp["run"] == "ENS_OL_2019")].iloc[0]
    rows.append({
        "run": "ENS_OL_2019",
        "period": "Annuel_2019",
        "n_ensem": 20,
        "state_pert": "GMAO scheme",
        "forcing_pert": "GMAO scheme",
        "n_days": 365,
        "P_mm": float(ens_comp["P_mm"]),
        "ET_mm": float(ens_comp["ET_mm"]),
        "Qs_mm": float(ens_comp["Qs_mm"]),
        "Qsb_mm": float(ens_comp["Qsb_mm"]),
        "Q_mm": float(ens_comp["Q_mm"]),
        "dS_L1_mm": float(ens_comp["dS_L1_mm"]),
        "dS_L2_mm": float(ens_comp["dS_L2_mm"]),
        "dS_L3_mm": float(ens_comp["dS_L3_mm"]),
        "dS_L4_mm": float(ens_comp["dS_L4_mm"]),
        "dS_soil_mm": float(ens_comp["dS_soil_mm"]),
        "dS_wa_mm": float(ens_comp["dS_wa_mm"]),
        "dS_canwat_mm": float(ens_comp["dS_canwat_mm"]),
        "dS_sneqv_mm": float(ens_comp["dS_sneqv_mm"]),
        "dS_wslake_mm": float(ens_comp["dS_wslake_mm"]),
        "dS_total_mm": float(ens_comp["dS_total_mm"]),
        "R_mm": float(ens_comp["R_mm"]),
    })

    df_out = pd.DataFrame(rows)
    out_csv = os.path.join(REPORTS_DIR, "phase4_closure_diagnostics_2019.csv")
    df_out.to_csv(out_csv, index=False)
    print(f"[OK] Écrit : {out_csv} ({len(df_out)} lignes)")

    # Diff exact de configuration 2b
    with open(CFG_ENS_JAN, "r") as f1, open(CFG_NOSTPERT_JAN, "r") as f2:
        cfg_diff = "".join(difflib.unified_diff(
            f1.readlines(), f2.readlines(),
            fromfile=os.path.relpath(CFG_ENS_JAN, WORKSPACE),
            tofile=os.path.relpath(CFG_NOSTPERT_JAN, WORKSPACE),
        ))

    # Lecture verbatim des fichiers de perturbations pour 2a
    def _read_txt(p):
        with open(p, "r") as f:
            return f.read().strip()

    sm_pert_txt = _read_txt(os.path.join(P1_DIR, "data/pert_package/noahmp_sm_pertattribs.txt"))
    forc_pert_txt = _read_txt(os.path.join(P1_DIR, "data/pert_package/forcing_pertattribs.txt"))
    sm_attr_txt = _read_txt(os.path.join(P1_DIR, "data/pert_package/noahmp_sm_attribs.txt"))

    out_md = os.path.join(REPORTS_DIR, "phase4_closure_diagnostics_report.md")
    lines = [
        "# Bloc 2 — Diagnostics de fermeture du bilan d'eau (`ENS_OL_2019`, `ENS_OL_nostpert_201901`, `OL_p1`, `REPORT_A6b`)",
        "",
        "- Statut : diagnostic post hoc, non décisionnel.",
        "- Pré-enregistrement : `docs/decisions.md` (commit `a3fe4a8`).",
        "- Table numérique complète : `reports/phase4_closure_diagnostics_2019.csv`.",
        "",
        "## 2a. Configuration des perturbations et code Fortran LIS (chemins et lignes)",
        "",
        "### Fichier `data/pert_package/noahmp_sm_pertattribs.txt`",
        "```text",
        sm_pert_txt,
        "```",
        "",
        "### Fichier `data/pert_package/forcing_pertattribs.txt`",
        "```text",
        forc_pert_txt,
        "```",
        "",
        "### Fichier `data/pert_package/noahmp_sm_attribs.txt`",
        "```text",
        sm_attr_txt,
        "```",
        "",
        "### Chaîne d'appels Fortran dans `NoahMP_Morocco/src/lisf/lis/`",
        "- `core/LIS_readConfig.F90:793` : `LIS_rc%pert_bias_corr = 1` est forcé en dur (les lignes 794–798 lisant `Apply perturbation bias correction:` sont commentées).",
        "- `core/LIS_lsmMod.F90:703-775` (`LIS_lsm_perturb_states`) : déclenché toutes les 3 h (`State perturbation frequency: \"3hr\"`) lorsque `LIS_rc%perturb_state(k) /= \"none\"` (l. 746–748) :",
        "  1. `l. 752` : `call perturbmethod(\"GMAO scheme\", 2, n, k, LIS_LSM_State, LIS_LSM_Pert_State)` ;",
        "  2. `l. 760` : `call lsmdagetstatevar(...)` (`surfacemodels/land/noahmp.4.0.1/da_soilm/noahmp401_getsoilm.F90`) ;",
        "  3. `l. 762` : `call applyLSMPert(...)` (`core/LIS_lsmMod.F90:1181-1231`) : si `LIS_rc%pert_bias_corr == 1` (l. 1189, 1210), le dernier membre (`m = nxx`) reste non perturbé et les `nxx - 1` membres perturbés sont recentrés autour de ce membre non perturbé (l. 1214–1228) ;",
        "  4. `l. 766` : `call lsmdaqcstate(...)` → `surfacemodels/land/noahmp.4.0.1/da_soilm/noahmp401_qcsoilm.F90:65-77` : écrêtage (`clamping`) de la couche 1 uniquement (`soilm1`) aux bornes `[smmin1, smmax1] = [0.01, 0.55]` issues de `noahmp_sm_attribs.txt` (couches 2–4 commentées) ;",
        "  5. `l. 768` : `call lsmdasetstatevar(...)` → `surfacemodels/land/noahmp.4.0.1/da_soilm/noahmp401_setsoilm.F90:66,137-209,332-470` : bornes `MIN_THRESHOLD = 0.02` (l. 66) et `sm_threshold = SMCMAX_TABLE(SOILTYP) - 0.02` (l. 139), règle des 50 % des membres (l. 205), remplacement des membres hors bornes par `(MaxEnsSM + MinEnsSM)/2` (l. 340–354), ou branche `pert_bias_corr == 1` (l. 361–470) réajustant les 19 membres perturbés vers le membre 20 non perturbé.",
        "",
        "## 2b. Test LIS 1 mois sans perturbations d'état (`ENS_OL_nostpert_201901`, janvier 2019)",
        "",
        f"- Différence de précipitation janvier 2019 (`ENS_OL_nostpert_201901` − `ENS_OL_2019`) : écart maximal pixel×jour = `{max_p_diff_jan:.3e}` kg/m²/s, `ΔP = {delta_p_jan_mm:+.6f}` mm.",
        "",
        "### Différence exacte de configuration LIS (`diff -u`)",
        "```diff",
        cfg_diff.strip(),
        "```",
        "",
        "### Comparaison janvier 2019 (`reports/phase4_closure_diagnostics_2019.csv`)",
        "",
        "| Run | Membres | Pert. état | Pert. forçage | P (mm) | ET (mm) | Qs (mm) | Qsb (mm) | ΔS_soil (mm) | ΔS_WA (mm) | ΔS_tot (mm) | R (mm) |",
        "|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for _, r in df_out[df_out["period"] == "2019-01"].iterrows():
        lines.append(
            f"| {r['run']} | {int(r['n_ensem'])} | {r['state_pert']} | {r['forcing_pert']} | "
            f"{r['P_mm']:.3f} | {r['ET_mm']:.3f} | {r['Qs_mm']:.3f} | {r['Qsb_mm']:.3f} | "
            f"{r['dS_soil_mm']:+.3f} | {r['dS_wa_mm']:+.3f} | {r['dS_total_mm']:+.3f} | {r['R_mm']:+.3f} |"
        )

    lines.extend([
        "",
        "## 2c. Fermeture mensuelle et annuelle 2019 de `OL_p1` déterministe (`reports/phase4_closure_diagnostics_2019.csv`)",
        "",
        "| Run | Période | P (mm) | ET (mm) | Qs (mm) | Qsb (mm) | ΔS_soil (mm) | ΔS_WA (mm) | ΔS_tot (mm) | R (mm) |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for _, r in df_out[(df_out["run"] == "OL_p1") | (df_out["period"] == "Annuel_2019")].iterrows():
        lines.append(
            f"| {r['run']} | {r['period']} | {r['P_mm']:.3f} | {r['ET_mm']:.3f} | {r['Qs_mm']:.3f} | "
            f"{r['Qsb_mm']:.3f} | {r['dS_soil_mm']:+.3f} | {r['dS_wa_mm']:+.3f} | {r['dS_total_mm']:+.3f} | {r['R_mm']:+.3f} |"
        )

    lines.extend([
        "",
        "## 2d. Formule utilisée dans P1 (`REPORT_A6b.md`) pour l'eau appliquée",
        "",
        "- Rapport P1 : `NoahMP_Morocco/paper1/REPORT_A6b.md` (table section 3.2, l. 47 : `DA_nocdf 2019 Domaine complet`, `written_incr_total_net_mm = -68.747`, `applied_increment_mm = 19.37`, `diff_written_minus_applied_mm = -88.117`).",
        "- Script d'assemblage : `NoahMP_Morocco/paper1/scripts/step_a6b_corrections_increments_and_wapor.py:46,195` lit `applied_increment_mm` dans `NoahMP_Morocco/paper1/tables/A6_annual_budget.csv`.",
        "- Script producteur de `A6_annual_budget.csv` : `NoahMP_Morocco/paper1/scripts/step_a6_interannual_variability.py:429-433` :",
        "```python",
        "residu = val_p - val_et - val_qs - val_qsb - val_d_tot",
        "if r in [\"DA_nocdf\", \"DA_cdf\"]:",
        "    applied_incr = -residu",
        "else:",
        "    applied_incr = \"absent\"",
        "```",
        "- Soustraction d'un ensemble non assimilé (`ENS_OL`) : **non** (`applied_increment_mm` est calculé directement comme `-residu = ΔS + ET + Q - P`, soit `R_DA`, sans soustraction de `R_ENS_OL`). De plus, `val_p` utilise `Rainf_f_tavg` (l. 376) et `d_tot` n'inclut pas `WSLAKE` (l. 409–413).",
    ])

    with open(out_md, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"[OK] Écrit : {out_md}")


if __name__ == "__main__":
    main()
