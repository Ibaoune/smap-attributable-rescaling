#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/32_phase5_blocC_hydrology_diagnostics_2019.py

Bloc C — Diagnostics hydrologiques complémentaires (post hoc, non décisionnel,
pré-enregistré dans docs/decisions.md avant exécution).
Le verdict de C3 (Décision 16) ne change pas.

Sorties :
  - reports/phase5_blocC_reproduction_check.csv
  - reports/phase5_blocC_sensitivity_no_ain_loudah.csv
  - reports/phase5_blocC_annual_vs_feb_dec_2019.csv
  - reports/phase5_blocC_regime_highflow_2019.csv
  - reports/phase5_blocC_regime_lowflow_2019.csv
  - reports/phase5_blocC_regime_recession_summary_2019.csv
  - reports/phase5_blocC_regime_recession_segments_2019.csv
  - reports/phase5_blocC_figure_controls_2019.csv
  - reports/phase5_blocC_report.md
"""

import os
import datetime
import importlib.util

import numpy as np
import pandas as pd
import netCDF4 as nc

WORKSPACE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCRIPTS_DIR = os.path.join(WORKSPACE, "scripts")
REPORTS_DIR = os.path.join(WORKSPACE, "reports")
MASKS_NC = os.path.join(WORKSPACE, "data/interim/bouregreg_upstream_masks.nc")
MASKS_SUMMARY_CSV = os.path.join(REPORTS_DIR, "phase4_bouregreg_masks_summary.csv")
BUDGET_REF_CSV = os.path.join(REPORTS_DIR, "phase4_budget_components_2019.csv")
REF_D16_CSV = os.path.join(REPORTS_DIR, "phase4_decision16_streamflow_kge.csv")
REF_ENSOL_CSV = os.path.join(REPORTS_DIR, "phase4_ens_ol_2019_streamflow.csv")
MISSING_REF_CSV = os.path.join(REPORTS_DIR, "phase4_missing_streamflow_days_2019.csv")
FIG19_CSV = os.path.join(REPORTS_DIR, "phase5_fig_9c_hydrographs_2019.csv")


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ed16 = load_module("evaluate_decision16", os.path.join(SCRIPTS_DIR, "12_evaluate_decision16.py"))
ev19 = load_module("evaluate_ens_ol_2019", os.path.join(SCRIPTS_DIR, "19_evaluate_ens_ol_2019.py"))
bw22 = load_module("applied_water_bouregreg", os.path.join(SCRIPTS_DIR, "22_applied_water_bouregreg_and_components.py"))

P1_DIR = ed16.P1_DIR
DOMAIN_FILE = ev19.DOMAIN_FILE
HYMAP_DIR = ev19.HYMAP_DIR
STATIONS_CSV = ev19.STATIONS_CSV
OBS_DAILY_CSV = ev19.OBS_DAILY_CSV
OPL_CSV = ev19.OPL_CSV

TARGET_STATIONS = ["b_l_chafia", "b_s_jabeur", "b_a_loudah"]
STATIONS_NO_LOUDAH = ["b_l_chafia", "b_s_jabeur"]
RUN_ORDER = ["OL_p1", "ENS_OL_2019", "DA_nocdf", "DA_cdftrain", "DA_v2"]
RUN_TO_FIG19_COL = {
    "OL_p1": "Q_OL_p1",
    "ENS_OL_2019": "Q_ENS_OL_2019",
    "DA_nocdf": "Q_DA_nocdf",
    "DA_cdftrain": "Q_DA_cdftrain",
    "DA_v2": "Q_DA_v2",
}
C3_MARGIN = 0.05
TOL_REPRO = 1e-9
TOL_P_BASIN = 1e-6
SECONDS_PER_DAY = 86400.0


def max_consecutive_true(arr_bool):
    """Verbatim from NoahMP_Morocco rev_h6_h7.py:129-138."""
    best = 0
    cur = 0
    for v in arr_bool:
        if v:
            cur += 1
            if cur > best:
                best = cur
        else:
            cur = 0
    return int(best)


def basic_metrics_h7(obs, sim, area_km2):
    """
    Metriques generales et volumiques alignees sur rev_h6_h7.py:97-126 et calc_metrics_p1.
    """
    ok = np.isfinite(obs) & np.isfinite(sim)
    n = int(np.sum(ok))
    if n < 2:
        return {
            "N_days": n,
            "Qobs_mean_m3s": np.nan,
            "Qsim_mean_m3s": np.nan,
            "Vobs_Mm3": np.nan,
            "Vsim_Mm3": np.nan,
            "VBIAS_Mm3": np.nan,
            "VBIAS_mm": np.nan,
            "KGE": np.nan,
            "r": np.nan,
            "alpha": np.nan,
            "beta": np.nan,
            "NSE": np.nan,
            "RMSE_m3s": np.nan,
            "MAE_m3s": np.nan,
            "PBIAS_pct": np.nan,
        }
    o = obs[ok].astype(np.float64)
    s = sim[ok].astype(np.float64)
    m_p1 = ed16.calc_metrics_p1(o, s)
    denom = float(np.sum((o - np.mean(o)) ** 2))
    nse = float(1.0 - np.sum((s - o) ** 2) / denom) if denom > 1e-12 else np.nan
    rmse = float(np.sqrt(np.mean((s - o) ** 2)))
    mae = float(np.mean(np.abs(s - o)))
    v_obs = float(np.sum(o) * SECONDS_PER_DAY / 1e6)
    v_sim = float(np.sum(s) * SECONDS_PER_DAY / 1e6)
    vbias_mm3 = v_sim - v_obs
    vbias_mm = float(vbias_mm3 * 1e6 / (area_km2 * 1e6) * 1000.0)
    pbias = float((v_sim - v_obs) / v_obs * 100.0) if v_obs > 1e-12 else np.nan
    return {
        "N_days": n,
        "Qobs_mean_m3s": float(np.mean(o)),
        "Qsim_mean_m3s": float(np.mean(s)),
        "Vobs_Mm3": v_obs,
        "Vsim_Mm3": v_sim,
        "VBIAS_Mm3": vbias_mm3,
        "VBIAS_mm": vbias_mm,
        "KGE": float(m_p1["KGE"]),
        "r": float(m_p1["r"]),
        "alpha": float(m_p1["alpha"]),
        "beta": float(m_p1["beta"]),
        "NSE": nse,
        "RMSE_m3s": rmse,
        "MAE_m3s": mae,
        "PBIAS_pct": pbias,
    }


def bn_slope_h7(q_arr, p_arr):
    """Verbatim Brutsaert-Nieber slope from rev_h6_h7.py:539-546."""
    dq = q_arr[:-1] - q_arr[1:]
    qbar = 0.5 * (q_arr[:-1] + q_arr[1:])
    ok = np.isfinite(dq) & np.isfinite(qbar) & (dq > 1e-4) & (qbar > 0.1) & (p_arr[1:] < 1.0)
    n_pts = int(np.sum(ok))
    if n_pts < 15:
        return np.nan, np.nan, n_pts
    b, loga = np.polyfit(np.log(qbar[ok]), np.log(dq[ok]), 1)
    return float(b), float(np.exp(loga)), n_pts


def load_daily_basin_precip_ol_p1(dates_str):
    """
    Extrait la precipitation journaliere 2019 (Rainf_tavg + Snowf_tavg, mm/j)
    de OL_p1 sur chaque bassin amont du Bouregreg (poids weight_lis_grarea_{sid}).
    Assertion stricte contre P_mm de reports/phase4_budget_components_2019.csv (< 1e-6).
    """
    land_mask = ed16.load_domain_mask(DOMAIN_FILE)
    zone_weights = bw22.load_zone_weights_on_land(land_mask)
    hist_list = bw22.collect_hist_files_2019("OL_p1")
    date_to_idx = {d: i for i, d in enumerate(dates_str)}
    p_daily = {sid: np.full(len(dates_str), np.nan, dtype=np.float64) for sid in TARGET_STATIONS}

    for dt_str, fpath in hist_list:
        idx = date_to_idx[dt_str]
        with nc.Dataset(fpath, "r") as ds:
            rainf = ds.variables["Rainf_tavg"][:]
            snowf = ds.variables["Snowf_tavg"][:]
            if rainf.ndim == 3:
                rainf = rainf[0]
            if snowf.ndim == 3:
                snowf = snowf[0]
            p_land = np.asarray(rainf[land_mask], dtype=np.float64) + np.asarray(snowf[land_mask], dtype=np.float64)
        for sid in TARGET_STATIONS:
            p_daily[sid][idx] = float(np.dot(zone_weights[sid], p_land)) * SECONDS_PER_DAY

    df_b = pd.read_csv(BUDGET_REF_CSV)
    for sid in TARGET_STATIONS:
        assert np.all(np.isfinite(p_daily[sid])), f"P_day non fini pour {sid}"
        p_sum = float(np.sum(p_daily[sid]))
        p_ref = float(df_b[(df_b["zone"] == sid) & (df_b["run"] == "OL_p1")]["P_mm"].iloc[0])
        diff = abs(p_sum - p_ref)
        assert diff < TOL_P_BASIN, f"Ecart P_OL_p1 sur {sid}: {p_sum} vs {p_ref} (diff={diff})"
    print("[ASSERT OK] Precipitation journaliere bassin OL_p1 verifiee contre phase4_budget_components_2019.csv (< 1e-6).")
    return p_daily


def main():
    os.makedirs(REPORTS_DIR, exist_ok=True)
    df_stations = pd.read_csv(STATIONS_CSV)
    st_meta = df_stations.set_index("station_id")
    df_masks = pd.read_csv(MASKS_SUMMARY_CSV).set_index("station_id")
    df_ref_d16 = pd.read_csv(REF_D16_CSV)
    df_ref_ens = pd.read_csv(REF_ENSOL_CSV)
    df_missing_ref = pd.read_csv(MISSING_REF_CSV)
    df_fig19 = pd.read_csv(FIG19_CSV)

    # 1. Lecture brute des observations et des 5 simulations HyMAP-2 pour 2019
    dates_idx = pd.date_range("2019-01-01", "2019-12-31", freq="D")
    dates_str = dates_idx.strftime("%Y-%m-%d").tolist()
    n_cal = len(dates_str)
    months = dates_idx.month.values

    df_obs_d = pd.read_csv(OBS_DAILY_CSV)
    df_obs_2019 = df_obs_d[(df_obs_d["date"] >= "2019-01-01") & (df_obs_d["date"] <= "2019-12-31")].copy()

    df_opl = pd.read_csv(OPL_CSV)
    df_opl_2019 = df_opl[(df_opl["date"] >= "2019-01-01") & (df_opl["date"] <= "2019-12-31")].copy()
    sim_raw = {
        "OL_p1": {
            sid: dict(zip(df_opl_2019["date"], df_opl_2019[sid].astype(float)))
            for sid in TARGET_STATIONS
        },
        "ENS_OL_2019": ev19.read_hymap_series_for_experiment(HYMAP_DIR, "ENS_OL_2019", df_stations)[0],
        "DA_nocdf": ev19.read_hymap_series_for_experiment(HYMAP_DIR, "DA_nocdf_2019", df_stations)[0],
        "DA_cdftrain": ev19.read_hymap_series_for_experiment(HYMAP_DIR, "DA_cdftrain_2019", df_stations)[0],
        "DA_v2": ev19.read_hymap_series_for_experiment(HYMAP_DIR, "DA_v2_2019", df_stations)[0],
    }

    obs_arrays = {}
    sim_arrays = {r: {} for r in RUN_ORDER}
    for sid in TARGET_STATIONS:
        sub_o = df_obs_2019[df_obs_2019["station_id"] == sid]
        o_map = dict(zip(sub_o["date"], sub_o["q_m3s"].astype(float)))
        obs_arrays[sid] = np.array([o_map.get(d, np.nan) for d in dates_str], dtype=np.float64)
        for rname in RUN_ORDER:
            sim_arrays[rname][sid] = np.array([sim_raw[rname][sid].get(d, np.nan) for d in dates_str], dtype=np.float64)

    # 2. Point 5 — Assertion de reproduction stricte (< 1e-9) avant toute sortie analytique
    repro_rows = []
    max_diff_d16 = 0.0
    max_diff_ens = 0.0
    annual_metrics = {}  # (sid, run) -> dict

    for sid in TARGET_STATIONS:
        o_arr = obs_arrays[sid]
        common_mask = np.isfinite(o_arr)
        for rname in RUN_ORDER:
            common_mask = common_mask & np.isfinite(sim_arrays[rname][sid])

        row_d16 = df_ref_d16[df_ref_d16["Station_ID"] == sid].iloc[0]
        row_ens = df_ref_ens[df_ref_ens["Station_ID"] == sid].iloc[0]

        for rname in RUN_ORDER:
            m = ed16.calc_metrics_p1(o_arr[common_mask], sim_arrays[rname][sid][common_mask])
            annual_metrics[(sid, rname)] = m
            for mk in ["KGE", "r", "alpha", "beta", "PBIAS"]:
                val_new = float(m[mk])
                col_key = f"{mk}_{rname}"
                # Reference ENS_OL CSV
                val_ref_ens = float(row_ens[col_key])
                diff_ens = abs(val_new - val_ref_ens)
                max_diff_ens = max(max_diff_ens, diff_ens)
                repro_rows.append({
                    "Reference_CSV": "phase4_ens_ol_2019_streamflow.csv",
                    "Station_ID": sid,
                    "Run": rname,
                    "Metric": mk,
                    "Recalculated": val_new,
                    "Reference": val_ref_ens,
                    "Abs_Diff": diff_ens,
                    "Pass_lt_1e-9": diff_ens < TOL_REPRO,
                })
                assert diff_ens < TOL_REPRO, (
                    f"[FAIL REPRO ENS_OL] {sid} {rname} {mk}: new={val_new} vs ref={val_ref_ens} (diff={diff_ens})"
                )

                # Reference Decision 16 CSV (OL_p1 and 3 DA runs)
                if rname != "ENS_OL_2019":
                    val_ref_d16 = float(row_d16[col_key])
                    diff_d16 = abs(val_new - val_ref_d16)
                    max_diff_d16 = max(max_diff_d16, diff_d16)
                    repro_rows.append({
                        "Reference_CSV": "phase4_decision16_streamflow_kge.csv",
                        "Station_ID": sid,
                        "Run": rname,
                        "Metric": mk,
                        "Recalculated": val_new,
                        "Reference": val_ref_d16,
                        "Abs_Diff": diff_d16,
                        "Pass_lt_1e-9": diff_d16 < TOL_REPRO,
                    })
                    assert diff_d16 < TOL_REPRO, (
                        f"[FAIL REPRO D16] {sid} {rname} {mk}: new={val_new} vs ref={val_ref_d16} (diff={diff_d16})"
                    )

        # Delta_KGE_v2_vs_cdftrain check
        delta_new = float(annual_metrics[(sid, "DA_v2")]["KGE"] - annual_metrics[(sid, "DA_cdftrain")]["KGE"])
        delta_ref = float(row_d16["Delta_KGE_v2_vs_cdftrain"])
        diff_delta = abs(delta_new - delta_ref)
        max_diff_d16 = max(max_diff_d16, diff_delta)
        repro_rows.append({
            "Reference_CSV": "phase4_decision16_streamflow_kge.csv",
            "Station_ID": sid,
            "Run": "DA_v2_minus_DA_cdftrain",
            "Metric": "Delta_KGE",
            "Recalculated": delta_new,
            "Reference": delta_ref,
            "Abs_Diff": diff_delta,
            "Pass_lt_1e-9": diff_delta < TOL_REPRO,
        })
        assert diff_delta < TOL_REPRO, f"[FAIL REPRO DELTA] {sid}: diff={diff_delta}"

    df_repro = pd.DataFrame(repro_rows)
    out_repro = os.path.join(REPORTS_DIR, "phase5_blocC_reproduction_check.csv")
    df_repro.to_csv(out_repro, index=False)
    print(
        f"[ASSERT OK] Reproduction verifiee (< {TOL_REPRO:.0e}) : "
        f"max_diff_d16={max_diff_d16:.3e}, max_diff_ens={max_diff_ens:.3e}"
    )

    # 3. Point 2 — Sensibilite sans Ain Loudah (moyenne KGE sur 2 stations vs 3 stations + composantes par station)
    sens_rows = []
    for sid in TARGET_STATIONS:
        st_name = str(st_meta.loc[sid, "nom"])
        for rname in RUN_ORDER:
            m = annual_metrics[(sid, rname)]
            sens_rows.append({
                "Scope": "Station",
                "Station_Set": sid,
                "Label": st_name,
                "Run": rname,
                "N_stations": 1,
                "KGE": float(m["KGE"]),
                "r": float(m["r"]),
                "alpha": float(m["alpha"]),
                "beta": float(m["beta"]),
                "PBIAS_pct": float(m["PBIAS"]),
                "Delta_KGE_v2_minus_cdftrain": np.nan,
                "C3_Threshold_cdftrain_minus_0p05": np.nan,
                "C3_Rule_Diagnostic_Pass": "",
            })

    for set_id, set_label, sids in [
        ("Mean_3_stations_all", "Moyenne 3 stations (LC, SJ, AL — C3 officiel)", TARGET_STATIONS),
        ("Mean_2_stations_no_AL", "Moyenne 2 stations sans Ain Loudah (LC, SJ)", STATIONS_NO_LOUDAH),
    ]:
        kge_cd_mean = float(np.mean([annual_metrics[(s, "DA_cdftrain")]["KGE"] for s in sids]))
        kge_v2_mean = float(np.mean([annual_metrics[(s, "DA_v2")]["KGE"] for s in sids]))
        thr = kge_cd_mean - C3_MARGIN
        delta_m = kge_v2_mean - kge_cd_mean
        c3_pass = bool(kge_v2_mean >= thr)

        for rname in RUN_ORDER:
            sens_rows.append({
                "Scope": "Aggregate",
                "Station_Set": set_id,
                "Label": set_label,
                "Run": rname,
                "N_stations": len(sids),
                "KGE": float(np.mean([annual_metrics[(s, rname)]["KGE"] for s in sids])),
                "r": float(np.mean([annual_metrics[(s, rname)]["r"] for s in sids])),
                "alpha": float(np.mean([annual_metrics[(s, rname)]["alpha"] for s in sids])),
                "beta": float(np.mean([annual_metrics[(s, rname)]["beta"] for s in sids])),
                "PBIAS_pct": float(np.mean([annual_metrics[(s, rname)]["PBIAS"] for s in sids])),
                "Delta_KGE_v2_minus_cdftrain": delta_m if rname == "DA_v2" else np.nan,
                "C3_Threshold_cdftrain_minus_0p05": thr if rname == "DA_v2" else np.nan,
                "C3_Rule_Diagnostic_Pass": ("PASS" if c3_pass else "FAIL") if rname == "DA_v2" else "",
            })

    df_sens = pd.DataFrame(sens_rows)
    out_sens = os.path.join(REPORTS_DIR, "phase5_blocC_sensitivity_no_ain_loudah.csv")
    df_sens.to_csv(out_sens, index=False)
    print(f"[OK] Ecrit : {out_sens} ({len(df_sens)} lignes)")

    # 4. Point 3 — Annee entiere (Jan-Dec 2019) vs Fevrier-Decembre 2019
    feb_dec_mask = months >= 2
    period_rows = []
    period_cache = {}  # (period_tag, sid, rname) -> metrics dict

    for ptag, pmask in [("Annual_2019", np.ones(n_cal, dtype=bool)), ("Feb_Dec_2019", feb_dec_mask)]:
        for sid in TARGET_STATIONS:
            st_name = str(st_meta.loc[sid, "nom"])
            o_arr = obs_arrays[sid]
            valid = pmask & np.isfinite(o_arr)
            for rname in RUN_ORDER:
                valid = valid & np.isfinite(sim_arrays[rname][sid])

            for rname in RUN_ORDER:
                o_sub = o_arr[valid]
                s_sub = sim_arrays[rname][sid][valid]
                m = ed16.calc_metrics_p1(o_sub, s_sub)
                period_cache[(ptag, sid, rname)] = m
                period_rows.append({
                    "Period": ptag,
                    "Station_ID": sid,
                    "Station_Name": st_name,
                    "Run": rname,
                    "N_days": int(np.sum(valid)),
                    "Qobs_mean_m3s": float(np.mean(o_sub)),
                    "Qsim_mean_m3s": float(np.mean(s_sub)),
                    "KGE": float(m["KGE"]),
                    "r": float(m["r"]),
                    "alpha": float(m["alpha"]),
                    "beta": float(m["beta"]),
                    "PBIAS_pct": float(m["PBIAS"]),
                    "Delta_KGE_FebDec_minus_Annual": (
                        float(m["KGE"] - period_cache[("Annual_2019", sid, rname)]["KGE"])
                        if ptag == "Feb_Dec_2019" else 0.0
                    ),
                    "Delta_r_FebDec_minus_Annual": (
                        float(m["r"] - period_cache[("Annual_2019", sid, rname)]["r"])
                        if ptag == "Feb_Dec_2019" else 0.0
                    ),
                    "Delta_alpha_FebDec_minus_Annual": (
                        float(m["alpha"] - period_cache[("Annual_2019", sid, rname)]["alpha"])
                        if ptag == "Feb_Dec_2019" else 0.0
                    ),
                    "Delta_beta_FebDec_minus_Annual": (
                        float(m["beta"] - period_cache[("Annual_2019", sid, rname)]["beta"])
                        if ptag == "Feb_Dec_2019" else 0.0
                    ),
                })

        # Moyennes 3 stations et 2 stations par periode
        for set_id, set_name, sids in [
            ("Mean_3_stations", "Moyenne 3 stations", TARGET_STATIONS),
            ("Mean_2_stations_no_AL", "Moyenne 2 stations sans Ain Loudah", STATIONS_NO_LOUDAH),
        ]:
            for rname in RUN_ORDER:
                kge_m = float(np.mean([period_cache[(ptag, s, rname)]["KGE"] for s in sids]))
                r_m = float(np.mean([period_cache[(ptag, s, rname)]["r"] for s in sids]))
                a_m = float(np.mean([period_cache[(ptag, s, rname)]["alpha"] for s in sids]))
                b_m = float(np.mean([period_cache[(ptag, s, rname)]["beta"] for s in sids]))
                pb_m = float(np.mean([period_cache[(ptag, s, rname)]["PBIAS"] for s in sids]))
                kge_ann = float(np.mean([period_cache[("Annual_2019", s, rname)]["KGE"] for s in sids]))
                r_ann = float(np.mean([period_cache[("Annual_2019", s, rname)]["r"] for s in sids]))
                a_ann = float(np.mean([period_cache[("Annual_2019", s, rname)]["alpha"] for s in sids]))
                b_ann = float(np.mean([period_cache[("Annual_2019", s, rname)]["beta"] for s in sids]))
                period_rows.append({
                    "Period": ptag,
                    "Station_ID": set_id,
                    "Station_Name": set_name,
                    "Run": rname,
                    "N_days": int(np.sum(pmask)),
                    "Qobs_mean_m3s": np.nan,
                    "Qsim_mean_m3s": np.nan,
                    "KGE": kge_m,
                    "r": r_m,
                    "alpha": a_m,
                    "beta": b_m,
                    "PBIAS_pct": pb_m,
                    "Delta_KGE_FebDec_minus_Annual": (kge_m - kge_ann) if ptag == "Feb_Dec_2019" else 0.0,
                    "Delta_r_FebDec_minus_Annual": (r_m - r_ann) if ptag == "Feb_Dec_2019" else 0.0,
                    "Delta_alpha_FebDec_minus_Annual": (a_m - a_ann) if ptag == "Feb_Dec_2019" else 0.0,
                    "Delta_beta_FebDec_minus_Annual": (b_m - b_ann) if ptag == "Feb_Dec_2019" else 0.0,
                })

    df_period = pd.DataFrame(period_rows)
    out_period = os.path.join(REPORTS_DIR, "phase5_blocC_annual_vs_feb_dec_2019.csv")
    df_period.to_csv(out_period, index=False)
    print(f"[OK] Ecrit : {out_period} ({len(df_period)} lignes)")

    # 5. Point 1 — Metriques par regime (definitions figées P1 rev_h6_h7.py / h8_1_analysis.py)
    wet_mask = np.isin(months, [10, 11, 12, 1, 2, 3, 4, 5])
    jjas_mask = np.isin(months, [6, 7, 8, 9])
    jja_mask = np.isin(months, [6, 7, 8])

    high_rows = []
    low_rows = []
    for sid in TARGET_STATIONS:
        st_name = str(st_meta.loc[sid, "nom"])
        area_km2 = float(df_masks.loc[sid, "area_hymap_grarea_km2"])
        obs = obs_arrays[sid]
        vobs = np.isfinite(obs)

        p75 = float(np.nanpercentile(obs[vobs], 75))
        p90 = float(np.nanpercentile(obs[vobs], 90))
        p95 = float(np.nanpercentile(obs[vobs], 95))
        q95_ann_obs = float(np.nanpercentile(obs[vobs], 5))

        regimes_high = [
            ("Annual", np.ones(n_cal, dtype=bool), np.nan),
            ("Wet_ONDJFMAM", wet_mask, np.nan),
            ("HighFlow_gt_P75", vobs & (obs > p75), p75),
            ("HighFlow_gt_P90", vobs & (obs > p90), p90),
            ("HighFlow_gt_P95", vobs & (obs > p95), p95),
        ]

        # Pic annuel observe (c1_evaluate_streamflow.py:278-291)
        idx_pk_o = int(np.nanargmax(obs))
        pk_obs_val = float(obs[idx_pk_o])
        pk_obs_dt = dates_idx[idx_pk_o]

        for rname in RUN_ORDER:
            sim = sim_arrays[rname][sid]
            idx_pk_s = int(np.nanargmax(sim))
            pk_sim_val = float(sim[idx_pk_s])
            pk_sim_dt = dates_idx[idx_pk_s]
            pk_bias = pk_sim_val - pk_obs_val
            pk_rel = float(pk_bias / pk_obs_val * 100.0) if pk_obs_val > 1e-12 else np.nan
            pk_lag = int((pk_sim_dt - pk_obs_dt).days)

            for rtag, rmask, thr_val in regimes_high:
                m = basic_metrics_h7(obs[rmask], sim[rmask], area_km2)
                row = {
                    "Station_ID": sid,
                    "Station_Name": st_name,
                    "Area_grarea_km2": area_km2,
                    "Regime": rtag,
                    "Run": rname,
                    "Threshold_obs_m3s": thr_val,
                    **m,
                    "peak_obs_m3s": pk_obs_val if rtag == "Annual" else np.nan,
                    "peak_obs_date": pk_obs_dt.strftime("%Y-%m-%d") if rtag == "Annual" else "",
                    "peak_sim_m3s": pk_sim_val if rtag == "Annual" else np.nan,
                    "peak_sim_date": pk_sim_dt.strftime("%Y-%m-%d") if rtag == "Annual" else "",
                    "peak_bias_m3s": pk_bias if rtag == "Annual" else np.nan,
                    "peak_rel_err_pct": pk_rel if rtag == "Annual" else np.nan,
                    "peak_timing_days": pk_lag if rtag == "Annual" else np.nan,
                }
                high_rows.append(row)

            # Low-flows (rev_h6_h7.py:453-497)
            q95_ann_sim = float(np.nanpercentile(sim[vobs], 5))
            for ptag, pmask in [("Annual", np.ones(n_cal, dtype=bool)), ("JJAS", jjas_mask), ("JJA", jja_mask)]:
                m_d = vobs & pmask & np.isfinite(sim)
                oo = obs[m_d]
                so = sim[m_d]
                v_o = float(np.sum(oo) * SECONDS_PER_DAY / 1e6)
                v_s = float(np.sum(so) * SECONDS_PER_DAY / 1e6)
                vbias_mm3 = v_s - v_o
                vbias_mm = float(vbias_mm3 * 1e6 / (area_km2 * 1e6) * 1000.0)
                pb_d = float(vbias_mm3 / v_o * 100.0) if v_o > 1e-6 else np.nan
                q95_p_o = float(np.percentile(oo, 5))
                q95_p_s = float(np.percentile(so, 5))
                low_rows.append({
                    "Station_ID": sid,
                    "Station_Name": st_name,
                    "Area_grarea_km2": area_km2,
                    "Period": ptag,
                    "Run": rname,
                    "N_days": int(np.sum(m_d)),
                    "Qobs_mean_m3s": float(np.mean(oo)),
                    "Qsim_mean_m3s": float(np.mean(so)),
                    "Qobs_med_m3s": float(np.median(oo)),
                    "Qsim_med_m3s": float(np.median(so)),
                    "MAE_m3s": float(np.mean(np.abs(so - oo))),
                    "Vobs_Mm3": v_o,
                    "Vsim_Mm3": v_s,
                    "VBIAS_Mm3": vbias_mm3,
                    "VBIAS_mm": vbias_mm,
                    "PBIAS_pct": pb_d,
                    "Q95exc_annual_obs_m3s": q95_ann_obs,
                    "Q95exc_annual_sim_m3s": q95_ann_sim,
                    "dQ95exc_annual_m3s": q95_ann_sim - q95_ann_obs,
                    "Q95exc_period_obs_m3s": q95_p_o,
                    "Q95exc_period_sim_m3s": q95_p_s,
                    "dQ95exc_period_m3s": q95_p_s - q95_p_o,
                    "days_eq0_obs": int(np.sum(oo == 0.0)),
                    "days_eq0_sim": int(np.sum(so == 0.0)),
                    "max_dur_eq0_obs": max_consecutive_true(oo == 0.0),
                    "max_dur_eq0_sim": max_consecutive_true(so == 0.0),
                    "days_le001_obs": int(np.sum(oo <= 0.01)),
                    "days_le001_sim": int(np.sum(so <= 0.01)),
                    "max_dur_le001_obs": max_consecutive_true(oo <= 0.01),
                    "max_dur_le001_sim": max_consecutive_true(so <= 0.01),
                    "days_le010_obs": int(np.sum(oo <= 0.10)),
                    "days_le010_sim": int(np.sum(so <= 0.10)),
                    "days_le050_obs": int(np.sum(oo <= 0.50)),
                    "days_le050_sim": int(np.sum(so <= 0.50)),
                    "days_le100_obs": int(np.sum(oo <= 1.00)),
                    "days_le100_sim": int(np.sum(so <= 1.00)),
                })

    df_high = pd.DataFrame(high_rows)
    df_low = pd.DataFrame(low_rows)
    out_high = os.path.join(REPORTS_DIR, "phase5_blocC_regime_highflow_2019.csv")
    out_low = os.path.join(REPORTS_DIR, "phase5_blocC_regime_lowflow_2019.csv")
    df_high.to_csv(out_high, index=False)
    df_low.to_csv(out_low, index=False)
    print(f"[OK] Ecrit : {out_high} ({len(df_high)} lignes)")
    print(f"[OK] Ecrit : {out_low} ({len(df_low)} lignes)")

    # 5b. Recessions strictement appariees (rev_h6_h7.py:539-680)
    p_daily_by_st = load_daily_basin_precip_ol_p1(dates_str)
    rec_seg_rows = []
    rec_sum_rows = []

    for sid in TARGET_STATIONS:
        st_name = str(st_meta.loc[sid, "nom"])
        obs = obs_arrays[sid]
        p_day = p_daily_by_st[sid]

        segs = []
        i = 0
        while i < n_cal - 1:
            if np.isfinite(obs[i]) and obs[i] > 0.1 and np.isfinite(obs[i + 1]) and obs[i + 1] < obs[i]:
                j = i + 1
                while (
                    j < n_cal - 1
                    and np.isfinite(obs[j + 1])
                    and obs[j + 1] <= obs[j]
                    and obs[j + 1] > 0.1
                    and p_day[j + 1] < 1.0
                ):
                    j += 1
                i_start = i + 1
                length = j - i_start + 1
                if length >= 5:
                    t_arr = np.arange(length, dtype=np.float64)
                    y_obs = np.log(obs[i_start:j + 1])
                    sl_o, in_o = np.polyfit(t_arr, y_obs, 1)
                    yh_o = in_o + sl_o * t_arr
                    sst_o = float(np.sum((y_obs - np.mean(y_obs)) ** 2))
                    r2_o = float(1.0 - np.sum((y_obs - yh_o) ** 2) / sst_o) if sst_o > 1e-12 else 0.0
                    alpha_o = float(-sl_o)
                    if alpha_o > 1e-4 and r2_o >= 0.80:
                        regime = "slow (>15d)" if length > 15 else "fast (5-15d)"
                        segs.append((i_start, j, length, regime, alpha_o, 1.0 / alpha_o, r2_o))
                i = j
            else:
                i += 1

        b_obs, a_obs_bn, n_bn_obs = bn_slope_h7(obs, p_day)

        for rname in RUN_ORDER:
            sim = sim_arrays[rname][sid]
            b_sim, a_sim_bn, n_bn_sim = bn_slope_h7(sim, p_day)

            pair_all_obs, pair_all_sim, pair_all_rel, pair_all_logr = [], [], [], []
            pair_q70_obs, pair_q70_sim, pair_q70_rel, pair_q70_logr = [], [], [], []
            r2_all_list, r2_q70_list = [], []
            cnt_good = cnt_vlong = cnt_poor = cnt_rising = cnt_invalid = 0

            for seg_idx, (i0, i1, length, regime, alpha_o, tau_o, r2_o) in enumerate(segs):
                s_seg = sim[i0:i1 + 1]
                t_arr = np.arange(length, dtype=np.float64)
                if np.all(np.isfinite(s_seg)) and np.all(s_seg > 1e-4):
                    ys = np.log(s_seg)
                    sl_s, in_s = np.polyfit(t_arr, ys, 1)
                    yh_s = in_s + sl_s * t_arr
                    sst_s = float(np.sum((ys - np.mean(ys)) ** 2))
                    r2_s = float(1.0 - np.sum((ys - yh_s) ** 2) / sst_s) if sst_s > 1e-12 else 0.0
                    alpha_s = float(-sl_s)
                    r2_all_list.append(r2_s)
                    if alpha_s <= 1e-6:
                        tau_s = rel_err = log10_r = np.nan
                        status = "non_receding_or_rising"
                        cnt_rising += 1
                    else:
                        tau_s = float(1.0 / alpha_s)
                        rel_err = float((tau_s - tau_o) / tau_o * 100.0)
                        log10_r = float(np.log10(tau_s / tau_o))
                        pair_all_obs.append(tau_o)
                        pair_all_sim.append(tau_s)
                        pair_all_rel.append(rel_err)
                        pair_all_logr.append(log10_r)
                        if r2_s < 0.70:
                            status = "poor_fit_R2_lt_0.70" + ("_and_very_long_tau" if tau_s > 200.0 else "")
                            cnt_poor += 1
                        else:
                            pair_q70_obs.append(tau_o)
                            pair_q70_sim.append(tau_s)
                            pair_q70_rel.append(rel_err)
                            pair_q70_logr.append(log10_r)
                            r2_q70_list.append(r2_s)
                            if tau_s > 200.0:
                                status = "valid_very_long_tau_gt_200d"
                                cnt_vlong += 1
                            else:
                                status = "valid_good_fit"
                                cnt_good += 1
                else:
                    alpha_s = tau_s = r2_s = rel_err = log10_r = np.nan
                    status = "zero_or_invalid_sim"
                    cnt_invalid += 1

                rec_seg_rows.append({
                    "Station_ID": sid,
                    "Station_Name": st_name,
                    "seg_id": seg_idx + 1,
                    "start_date": dates_str[i0],
                    "end_date": dates_str[i1],
                    "length_days": length,
                    "regime": regime,
                    "Run": rname,
                    "alpha_obs_d-1": alpha_o,
                    "tau_obs_days": tau_o,
                    "R2_obs": r2_o,
                    "alpha_sim_d-1": alpha_s,
                    "tau_sim_days": tau_s,
                    "R2_sim": r2_s,
                    "paired_dtau_days": (tau_s - tau_o) if np.isfinite(tau_s) else np.nan,
                    "paired_rel_err_pct": rel_err,
                    "paired_log10_tau_ratio": log10_r,
                    "fit_status": status,
                })

            n_obs_segs = len(segs)
            n_pos = len(pair_all_sim)
            n_q70 = len(pair_q70_sim)
            rec_sum_rows.append({
                "Station_ID": sid,
                "Station_Name": st_name,
                "Run": rname,
                "N_obs_segs": n_obs_segs,
                "N_pos_receding": n_pos,
                "N_valid_R2ge070": n_q70,
                "N_valid_good_tau_le200": cnt_good,
                "N_valid_very_long_tau_gt200": cnt_vlong,
                "N_poor_fit_R2lt070": cnt_poor,
                "N_non_receding_rising": cnt_rising,
                "N_zero_or_invalid": cnt_invalid,
                "valid_recession_rate_R2ge070_pct": float(n_q70 / n_obs_segs * 100.0) if n_obs_segs > 0 else np.nan,
                "tau_obs_med_paired_R2ge070_d": float(np.median(pair_q70_obs)) if n_q70 else np.nan,
                "tau_sim_med_paired_R2ge070_d": float(np.median(pair_q70_sim)) if n_q70 else np.nan,
                "med_paired_rel_err_R2ge070_pct": float(np.median(pair_q70_rel)) if n_q70 else np.nan,
                "med_log10_tau_ratio_R2ge070": float(np.median(pair_q70_logr)) if n_q70 else np.nan,
                "R2_sim_med_R2ge070": float(np.median(r2_q70_list)) if r2_q70_list else np.nan,
                "tau_obs_med_paired_allpos_d": float(np.median(pair_all_obs)) if n_pos else np.nan,
                "tau_sim_med_paired_allpos_d": float(np.median(pair_all_sim)) if n_pos else np.nan,
                "med_paired_rel_err_allpos_pct": float(np.median(pair_all_rel)) if n_pos else np.nan,
                "med_log10_tau_ratio_allpos": float(np.median(pair_all_logr)) if n_pos else np.nan,
                "R2_sim_med_all_segs": float(np.median(r2_all_list)) if r2_all_list else np.nan,
                "bn_slope_obs": b_obs,
                "bn_npts_obs": n_bn_obs,
                "bn_slope_sim": b_sim,
                "bn_npts_sim": n_bn_sim,
            })

    df_rec_seg = pd.DataFrame(rec_seg_rows)
    df_rec_sum = pd.DataFrame(rec_sum_rows)
    out_rec_seg = os.path.join(REPORTS_DIR, "phase5_blocC_regime_recession_segments_2019.csv")
    out_rec_sum = os.path.join(REPORTS_DIR, "phase5_blocC_regime_recession_summary_2019.csv")
    df_rec_seg.to_csv(out_rec_seg, index=False)
    df_rec_sum.to_csv(out_rec_sum, index=False)
    print(f"[OK] Ecrit : {out_rec_sum} ({len(df_rec_sum)} lignes) et {out_rec_seg} ({len(df_rec_seg)} lignes)")

    # 6. Point 4 — Controles des figures (dates communes, jours manquants, zeros et traitement F19)
    ctrl_rows = []
    for sid in TARGET_STATIONS:
        st_name = str(st_meta.loc[sid, "nom"])
        obs = obs_arrays[sid]
        common_mask = np.isfinite(obs)
        for rname in RUN_ORDER:
            common_mask = common_mask & np.isfinite(sim_arrays[rname][sid])
        common_dates = [dates_str[i] for i in range(n_cal) if common_mask[i]]

        # Verif contre phase4_missing_streamflow_days_2019.csv
        mrow = df_missing_ref[df_missing_ref["Station"] == sid].iloc[0]
        p4_miss_sum = int(mrow["OL P1"]) + int(mrow["DA-NoCDF"]) + int(mrow["DA-CDF-train"]) + int(mrow["DA-V2"])

        # Verif exacte contre phase5_fig_9c_hydrographs_2019.csv
        sub_f19 = df_fig19[df_fig19["Station_ID"] == sid].sort_values("Date").reset_index(drop=True)
        assert list(sub_f19["Date"]) == dates_str, f"Dates F19 non alignees sur {sid}"
        max_f19_diff = float(np.nanmax(np.abs(sub_f19["Q_obs"].to_numpy() - obs)))
        for rname, col_f19 in RUN_TO_FIG19_COL.items():
            d_r = float(np.nanmax(np.abs(sub_f19[col_f19].to_numpy() - sim_arrays[rname][sid])))
            max_f19_diff = max(max_f19_diff, d_r)
        assert max_f19_diff < TOL_REPRO, f"Ecart F19 CSV sur {sid}: {max_f19_diff}"

        # Exact F19 log-scale limits & zero handling (scripts/28_phase5_publication_figures.py:544-572)
        all_series = [obs] + [sim_arrays[r][sid] for r in RUN_ORDER]
        pos_lists = [arr[arr > 0] for arr in all_series if np.any(arr > 0)]
        min_pos = float(np.nanmin([np.nanmin(arr) for arr in pos_lists]))
        max_pos = float(np.nanmax([np.nanmax(arr) for arr in pos_lists]))
        ymin_log = min_pos * 0.5
        ymax_log = max_pos * 1.6

        qobs_valid = obs[np.isfinite(obs)]
        qobs_pos = qobs_valid[qobs_valid > 0]
        n_qobs_eq0 = int(np.sum(qobs_valid == 0.0))

        ctrl_rows.append({
            "Station_ID": sid,
            "Station_Name": st_name,
            "N_calendar_days_2019": n_cal,
            "Date_min_common": common_dates[0],
            "Date_max_common": common_dates[-1],
            "N_common_valid_days": len(common_dates),
            "N_obs_valid_days": int(np.sum(np.isfinite(obs))),
            "N_obs_missing_days": int(np.sum(~np.isfinite(obs))),
            "N_sim_missing_OL_p1": int(np.sum(~np.isfinite(sim_arrays["OL_p1"][sid]))),
            "N_sim_missing_ENS_OL_2019": int(np.sum(~np.isfinite(sim_arrays["ENS_OL_2019"][sid]))),
            "N_sim_missing_DA_nocdf": int(np.sum(~np.isfinite(sim_arrays["DA_nocdf"][sid]))),
            "N_sim_missing_DA_cdftrain": int(np.sum(~np.isfinite(sim_arrays["DA_cdftrain"][sid]))),
            "N_sim_missing_DA_v2": int(np.sum(~np.isfinite(sim_arrays["DA_v2"][sid]))),
            "Phase4_missing_csv_sum": p4_miss_sum,
            "N_days_Qobs_eq_0": n_qobs_eq0,
            "N_days_Qobs_lt_0p001": int(np.sum(qobs_valid < 0.001)),
            "N_days_Qobs_le_0p01": int(np.sum(qobs_valid <= 0.01)),
            "Qobs_min_m3s": float(np.min(qobs_valid)),
            "Qobs_min_pos_m3s": float(np.min(qobs_pos)) if len(qobs_pos) > 0 else np.nan,
            "Qobs_max_m3s": float(np.max(qobs_valid)),
            "N_days_Qsim_eq0_OL_p1": int(np.sum(sim_arrays["OL_p1"][sid] == 0.0)),
            "N_days_Qsim_eq0_ENS_OL_2019": int(np.sum(sim_arrays["ENS_OL_2019"][sid] == 0.0)),
            "N_days_Qsim_eq0_DA_nocdf": int(np.sum(sim_arrays["DA_nocdf"][sid] == 0.0)),
            "N_days_Qsim_eq0_DA_cdftrain": int(np.sum(sim_arrays["DA_cdftrain"][sid] == 0.0)),
            "N_days_Qsim_eq0_DA_v2": int(np.sum(sim_arrays["DA_v2"][sid] == 0.0)),
            "Qsim_min_all_runs_m3s": float(min(np.nanmin(sim_arrays[r][sid]) for r in RUN_ORDER)),
            "F19_csv_max_abs_diff": max_f19_diff,
            "F19_log_offset_used": "none",
            "F19_zero_handling": "matplotlib_log_masks_le_0_gaps_in_curve_and_ymin_uses_strictly_positive",
            "F19_obs_days_masked_on_log": n_qobs_eq0,
            "F19_ymin_log_m3s": ymin_log,
            "F19_ymax_log_m3s": ymax_log,
        })

    df_ctrl = pd.DataFrame(ctrl_rows)
    out_ctrl = os.path.join(REPORTS_DIR, "phase5_blocC_figure_controls_2019.csv")
    df_ctrl.to_csv(out_ctrl, index=False)
    print(f"[OK] Ecrit : {out_ctrl} ({len(df_ctrl)} lignes)")

    # 7. Generation du rapport Markdown factuel (zero chiffre en dur, zero phrase interpretative)
    md = [
        "# Bloc C — Diagnostics hydrologiques complémentaires (2019, Bouregreg)\n",
        f"- **Date de génération :** {datetime.date.today().isoformat()}",
        "- **Statut :** Analyse post hoc, strictement non décisionnelle (pré-enregistrée dans `docs/decisions.md`). Le verdict de C3 (Décision 16) reste inchangé.",
        "- **Stations :** `b_l_chafia` (Lalla Chafia), `b_s_jabeur` (Sidi Jabeur), `b_a_loudah` (Ain Loudah).",
        "- **Runs évalués :** `OL_p1`, `ENS_OL_2019`, `DA_nocdf`, `DA_cdftrain`, `DA_v2`.\n",
        "## 1. Assertion de reproduction (Point 5)\n",
        f"- Écart absolu maximal contre `reports/phase4_decision16_streamflow_kge.csv` : `{max_diff_d16:.3e}` (seuil `{TOL_REPRO:.0e}`).",
        f"- Écart absolu maximal contre `reports/phase4_ens_ol_2019_streamflow.csv` : `{max_diff_ens:.3e}` (seuil `{TOL_REPRO:.0e}`).",
        f"- Nombre total de contrôles validés : `{int(df_repro['Pass_lt_1e-9'].sum())} / {len(df_repro)}` (`reports/phase5_blocC_reproduction_check.csv`).\n",
        "## 2. Sensibilité sans Ain Loudah (Point 2)\n",
        "- Règle C3 appliquée à titre diagnostique uniquement : `KGE_moy(DA_v2) >= KGE_moy(DA_cdftrain) - 0.05`.",
        "- Fichier source : `reports/phase5_blocC_sensitivity_no_ain_loudah.csv`.\n",
    ]

    agg_md = df_sens[df_sens["Scope"] == "Aggregate"][
        ["Station_Set", "Run", "N_stations", "KGE", "r", "alpha", "beta", "PBIAS_pct",
         "Delta_KGE_v2_minus_cdftrain", "C3_Threshold_cdftrain_minus_0p05", "C3_Rule_Diagnostic_Pass"]
    ].copy()
    for c in ["KGE", "r", "alpha", "beta", "Delta_KGE_v2_minus_cdftrain", "C3_Threshold_cdftrain_minus_0p05"]:
        agg_md[c] = agg_md[c].map(lambda x: f"{x:.4f}" if pd.notna(x) else "")
    agg_md["PBIAS_pct"] = agg_md["PBIAS_pct"].map(lambda x: f"{x:.2f}" if pd.notna(x) else "")
    md.append(ed16.df_to_markdown(agg_md))
    md.append("\n")

    st_md = df_sens[df_sens["Scope"] == "Station"][
        ["Station_Set", "Label", "Run", "KGE", "r", "alpha", "beta", "PBIAS_pct"]
    ].copy()
    for c in ["KGE", "r", "alpha", "beta"]:
        st_md[c] = st_md[c].map(lambda x: f"{x:.4f}")
    st_md["PBIAS_pct"] = st_md["PBIAS_pct"].map(lambda x: f"{x:.2f}")
    md.append(ed16.df_to_markdown(st_md))
    md.append("\n")

    md.append("## 3. Année entière vs Février–Décembre 2019 (Point 3)\n")
    md.append("- Fichier source : `reports/phase5_blocC_annual_vs_feb_dec_2019.csv`.\n")
    per_md = df_period[
        ["Period", "Station_ID", "Run", "N_days", "KGE", "r", "alpha", "beta", "PBIAS_pct", "Delta_KGE_FebDec_minus_Annual"]
    ].copy()
    for c in ["KGE", "r", "alpha", "beta", "Delta_KGE_FebDec_minus_Annual"]:
        per_md[c] = per_md[c].map(lambda x: f"{x:.4f}")
    per_md["PBIAS_pct"] = per_md["PBIAS_pct"].map(lambda x: f"{x:.2f}")
    md.append(ed16.df_to_markdown(per_md))
    md.append("\n")

    md.append("## 4. Métriques par régime — définitions P1 figées (Point 1)\n")
    md.append(
        "- Sources P1 appliquées telles quelles : "
        "`NoahMP_Morocco/experiments/NorthMor/h4_h7_evaluation/revision/scripts/rev_h6_h7.py` "
        "(l. 97–138, 349–359, 407–415, 453–497, 539–680), "
        "`NoahMP_Morocco/experiments/NorthMor/h8_1_floodplain/scripts/h8_1_analysis.py` "
        "(l. 194–203, 658–670, 715–730, 785–823, 854–950) et pic annuel "
        "`NoahMP_Morocco/paper1/scripts/c1_evaluate_streamflow.py` (l. 278–291)."
    )
    md.append(
        "- Limitation documentée : les 5 fenêtres événementielles de crue `FLOOD_EVENTS` "
        "(`rev_h6_h7.py:332-338`) sont spécifiques aux dates de 2018 et ne sont pas réinventées pour 2019.\n"
    )

    md.append("### 4.1 Hauts débits, volumes et pic annuel (`reports/phase5_blocC_regime_highflow_2019.csv`)\n")
    hi_md = df_high[
        ["Station_ID", "Regime", "Run", "N_days", "Threshold_obs_m3s", "KGE", "r", "alpha", "beta",
         "Vobs_Mm3", "Vsim_Mm3", "VBIAS_mm", "PBIAS_pct", "peak_obs_m3s", "peak_sim_m3s", "peak_timing_days"]
    ].copy()
    for c in ["Threshold_obs_m3s", "Vobs_Mm3", "Vsim_Mm3", "VBIAS_mm", "peak_obs_m3s", "peak_sim_m3s"]:
        hi_md[c] = hi_md[c].map(lambda x: f"{x:.3f}" if pd.notna(x) else "")
    for c in ["KGE", "r", "alpha", "beta"]:
        hi_md[c] = hi_md[c].map(lambda x: f"{x:.4f}" if pd.notna(x) else "")
    hi_md["PBIAS_pct"] = hi_md["PBIAS_pct"].map(lambda x: f"{x:.2f}" if pd.notna(x) else "")
    hi_md["peak_timing_days"] = hi_md["peak_timing_days"].map(lambda x: f"{int(x)}" if pd.notna(x) else "")
    md.append(ed16.df_to_markdown(hi_md))
    md.append("\n")

    md.append("### 4.2 Bas débits / étiages et seuils d'assec symétriques (`reports/phase5_blocC_regime_lowflow_2019.csv`)\n")
    lo_md = df_low[
        ["Station_ID", "Period", "Run", "N_days", "Qobs_mean_m3s", "Qsim_mean_m3s", "MAE_m3s",
         "Vobs_Mm3", "Vsim_Mm3", "VBIAS_mm", "PBIAS_pct",
         "Q95exc_period_obs_m3s", "Q95exc_period_sim_m3s",
         "days_eq0_obs", "days_eq0_sim", "days_le001_obs", "days_le001_sim", "days_le100_obs", "days_le100_sim"]
    ].copy()
    for c in ["Qobs_mean_m3s", "Qsim_mean_m3s", "MAE_m3s", "Vobs_Mm3", "Vsim_Mm3", "VBIAS_mm",
              "Q95exc_period_obs_m3s", "Q95exc_period_sim_m3s"]:
        lo_md[c] = lo_md[c].map(lambda x: f"{x:.3f}" if pd.notna(x) else "")
    lo_md["PBIAS_pct"] = lo_md["PBIAS_pct"].map(lambda x: f"{x:.2f}" if pd.notna(x) else "")
    md.append(ed16.df_to_markdown(lo_md))
    md.append("\n")

    md.append("### 4.3 Récessions strictement appariées et pente Brutsaert-Nieber (`reports/phase5_blocC_regime_recession_summary_2019.csv`)\n")
    rec_md = df_rec_sum[
        ["Station_ID", "Run", "N_obs_segs", "N_pos_receding", "N_valid_R2ge070",
         "N_valid_good_tau_le200", "N_valid_very_long_tau_gt200", "N_poor_fit_R2lt070",
         "N_non_receding_rising", "N_zero_or_invalid",
         "tau_obs_med_paired_R2ge070_d", "tau_sim_med_paired_R2ge070_d",
         "med_log10_tau_ratio_R2ge070", "bn_slope_obs", "bn_slope_sim"]
    ].copy()
    for c in ["tau_obs_med_paired_R2ge070_d", "tau_sim_med_paired_R2ge070_d"]:
        rec_md[c] = rec_md[c].map(lambda x: f"{x:.2f}" if pd.notna(x) else "")
    for c in ["med_log10_tau_ratio_R2ge070", "bn_slope_obs", "bn_slope_sim"]:
        rec_md[c] = rec_md[c].map(lambda x: f"{x:.3f}" if pd.notna(x) else "")
    md.append(ed16.df_to_markdown(rec_md))
    md.append("\n")

    md.append("## 5. Contrôles des figures et traitement des zéros dans F19 (Point 4)\n")
    md.append(
        "- Code inspecté pour F19 : `scripts/28_phase5_publication_figures.py:544-572` "
        "(`ax.set_yscale('log')`, tracé direct sans offset, `ymin_log = 0.5 * min_pos` sur valeurs strictement positives)."
    )
    md.append("- Fichier source : `reports/phase5_blocC_figure_controls_2019.csv`.\n")
    ctrl_md = df_ctrl[
        ["Station_ID", "Date_min_common", "Date_max_common", "N_common_valid_days",
         "N_obs_missing_days", "Phase4_missing_csv_sum",
         "N_days_Qobs_eq_0", "N_days_Qobs_lt_0p001", "Qobs_min_pos_m3s",
         "N_days_Qsim_eq0_OL_p1", "N_days_Qsim_eq0_ENS_OL_2019",
         "F19_log_offset_used", "F19_obs_days_masked_on_log", "F19_ymin_log_m3s", "F19_ymax_log_m3s"]
    ].copy()
    for c in ["Qobs_min_pos_m3s", "F19_ymin_log_m3s", "F19_ymax_log_m3s"]:
        ctrl_md[c] = ctrl_md[c].map(lambda x: f"{x:.4f}" if pd.notna(x) else "")
    md.append(ed16.df_to_markdown(ctrl_md))
    md.append("")

    out_md = os.path.join(REPORTS_DIR, "phase5_blocC_report.md")
    with open(out_md, "w", encoding="utf-8") as f:
        f.write("\n".join(md))
    print(f"[OK] Ecrit : {out_md}")


if __name__ == "__main__":
    main()
