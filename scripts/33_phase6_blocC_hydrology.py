#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/33_phase6_blocC_hydrology.py

Phase 6 — Bloc C: Complementary hydrological diagnostics (2019, Bouregreg).
Post hoc, non-decisional. Decision 16 (C3) verdict unchanged.
All thresholds, dates, tolerances, and paths are loaded from configs/phase6_closure.yaml
and existing repository/P1 files (no hardcoded numbers).
"""

import os
import re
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


def parse_f19_log_padding(script28_path):
    """Read log_pad_low and log_pad_high directly from scripts/28_phase5_publication_figures.py."""
    with open(script28_path, "r", encoding="utf-8") as f:
        txt = f.read()
    m_low = re.search(r"log_pad_low\s*=\s*([0-9.eE+-]+)", txt)
    m_high = re.search(r"log_pad_high\s*=\s*([0-9.eE+-]+)", txt)
    assert m_low and m_high, f"Could not parse log_pad_low/high from {script28_path}"
    return float(m_low.group(1)), float(m_high.group(1))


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


def basic_metrics_h7(obs, sim, area_km2, sec_per_day, ed16):
    """Aligned with rev_h6_h7.py:97-126 and calc_metrics_p1."""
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
    nse = float(1.0 - np.sum((s - o) ** 2) / denom) if denom > 0.0 else np.nan
    rmse = float(np.sqrt(np.mean((s - o) ** 2)))
    mae = float(np.mean(np.abs(s - o)))
    v_obs = float(np.sum(o) * sec_per_day / 1.0e6)
    v_sim = float(np.sum(s) * sec_per_day / 1.0e6)
    vbias_mm3 = v_sim - v_obs
    vbias_mm = float(vbias_mm3 / area_km2 * 1000.0)
    pbias = float((v_sim - v_obs) / v_obs * 100.0) if v_obs > 0.0 else np.nan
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


def bn_slope_h7(q_arr, p_arr, pr):
    """Verbatim Brutsaert-Nieber slope from rev_h6_h7.py:539-546."""
    dq = q_arr[:-1] - q_arr[1:]
    qbar = 0.5 * (q_arr[:-1] + q_arr[1:])
    ok = (
        np.isfinite(dq)
        & np.isfinite(qbar)
        & (dq > float(pr["bn_dq_min"]))
        & (qbar > float(pr["bn_qbar_min"]))
        & (p_arr[1:] < float(pr["recession_p_max_mmd"]))
    )
    n_pts = int(np.sum(ok))
    if n_pts < int(pr["bn_min_points"]):
        return np.nan, np.nan, n_pts
    b, loga = np.polyfit(np.log(qbar[ok]), np.log(dq[ok]), 1)
    return float(b), float(np.exp(loga)), n_pts


def load_daily_basin_precip_ol_p1(dates_str, stations, domain_file, budget_ref_csv, sec_per_day, tol_p, ed16, bw22):
    land_mask = ed16.load_domain_mask(domain_file)
    zone_weights = bw22.load_zone_weights_on_land(land_mask)
    hist_list = bw22.collect_hist_files_2019("OL_p1")
    date_to_idx = {d: i for i, d in enumerate(dates_str)}
    p_daily = {sid: np.full(len(dates_str), np.nan, dtype=np.float64) for sid in stations}

    for dt_str, fpath in hist_list:
        if dt_str not in date_to_idx:
            continue
        idx = date_to_idx[dt_str]
        with nc.Dataset(fpath, "r") as ds:
            rainf = ds.variables["Rainf_tavg"][:]
            snowf = ds.variables["Snowf_tavg"][:]
            if rainf.ndim == 3:
                rainf = rainf[0]
            if snowf.ndim == 3:
                snowf = snowf[0]
            p_land = np.asarray(rainf[land_mask], dtype=np.float64) + np.asarray(snowf[land_mask], dtype=np.float64)
        for sid in stations:
            p_daily[sid][idx] = float(np.dot(zone_weights[sid], p_land)) * sec_per_day

    df_b = pd.read_csv(budget_ref_csv)
    for sid in stations:
        assert np.all(np.isfinite(p_daily[sid])), f"Non-finite P_day for {sid}"
        p_sum = float(np.sum(p_daily[sid]))
        p_ref = float(df_b[(df_b["zone"] == sid) & (df_b["run"] == "OL_p1")]["P_mm"].iloc[0])
        diff = abs(p_sum - p_ref)
        assert diff < tol_p, f"P_OL_p1 mismatch on {sid}: {p_sum} vs {p_ref} (diff={diff})"
    print(f"[ASSERT OK] OL_p1 daily basin precipitation verified against {os.path.basename(budget_ref_csv)} (< {tol_p:.0e}).")
    return p_daily


def main():
    with open(CFG_PATH, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    out_dir = os.path.join(WORKSPACE, cfg["paths"]["reports_phase6"])
    os.makedirs(out_dir, exist_ok=True)

    scripts_dir = os.path.join(WORKSPACE, "scripts")
    ed16 = load_module("evaluate_decision16", os.path.join(scripts_dir, "12_evaluate_decision16.py"))
    ev19 = load_module("evaluate_ens_ol_2019", os.path.join(scripts_dir, "19_evaluate_ens_ol_2019.py"))
    bw22 = load_module("applied_water_bouregreg", os.path.join(scripts_dir, "22_applied_water_bouregreg_and_components.py"))

    bc = cfg["blocC"]
    pr = bc["p1_regime"]
    tol_repro = float(cfg["assertions"]["blocC_streamflow_atol"])
    tol_default = float(cfg["assertions"]["default_atol"])
    sec_per_day = float(cfg["constants"]["seconds_per_day"])
    c3_margin = float(bc["c3_kge_margin"])

    stations_all = list(bc["stations_all"])
    stations_no_al = list(bc["stations_no_ain_loudah"])
    runs = list(bc["runs"])

    start_2019 = cfg["dates"]["full_2019_start"]
    end_2019 = cfg["dates"]["full_2019_end"]
    feb_start = cfg["dates"]["feb_dec_2019_start"]
    feb_end = cfg["dates"]["feb_dec_2019_end"]

    ref_d16_csv = os.path.join(WORKSPACE, bc["ref_d16_kge_csv"])
    ref_ens_csv = os.path.join(WORKSPACE, bc["ref_ensol_csv"])
    ref_miss_csv = os.path.join(WORKSPACE, bc["ref_missing_days_csv"])
    ref_f19_csv = os.path.join(WORKSPACE, bc["ref_fig19_csv"])
    ref_budget_csv = os.path.join(WORKSPACE, bc["ref_budget_csv"])
    masks_summary_csv = os.path.join(WORKSPACE, cfg["paths"]["bouregreg_masks_summary_csv"])
    script28_path = os.path.join(scripts_dir, "28_phase5_publication_figures.py")
    log_pad_low, log_pad_high = parse_f19_log_padding(script28_path)

    df_stations = pd.read_csv(ev19.STATIONS_CSV)
    st_meta = df_stations.set_index("station_id")
    df_masks = pd.read_csv(masks_summary_csv).set_index("station_id")
    df_ref_d16 = pd.read_csv(ref_d16_csv)
    df_ref_ens = pd.read_csv(ref_ens_csv)
    df_missing_ref = pd.read_csv(ref_miss_csv)
    df_fig19 = pd.read_csv(ref_f19_csv)

    dates_idx = pd.date_range(start_2019, end_2019, freq="D")
    dates_str = dates_idx.strftime("%Y-%m-%d").tolist()
    n_cal = len(dates_str)
    months = dates_idx.month.values

    df_obs_d = pd.read_csv(ev19.OBS_DAILY_CSV)
    df_obs_2019 = df_obs_d[(df_obs_d["date"] >= start_2019) & (df_obs_d["date"] <= end_2019)].copy()

    df_opl = pd.read_csv(ev19.OPL_CSV)
    df_opl_2019 = df_opl[(df_opl["date"] >= start_2019) & (df_opl["date"] <= end_2019)].copy()

    exp_dir_map = {
        "ENS_OL_2019": "ENS_OL_2019",
        "DA_nocdf": "DA_nocdf_2019",
        "DA_cdftrain": "DA_cdftrain_2019",
        "DA_v2": "DA_v2_2019",
    }
    sim_raw = {
        "OL_p1": {
            sid: dict(zip(df_opl_2019["date"], df_opl_2019[sid].astype(float)))
            for sid in stations_all
        }
    }
    for rname, hdir in exp_dir_map.items():
        sim_raw[rname] = ev19.read_hymap_series_for_experiment(ev19.HYMAP_DIR, hdir, df_stations)[0]

    obs_arrays = {}
    sim_arrays = {r: {} for r in runs}
    for sid in stations_all:
        sub_o = df_obs_2019[df_obs_2019["station_id"] == sid]
        o_map = dict(zip(sub_o["date"], sub_o["q_m3s"].astype(float)))
        obs_arrays[sid] = np.array([o_map.get(d, np.nan) for d in dates_str], dtype=np.float64)
        for rname in runs:
            sim_arrays[rname][sid] = np.array([sim_raw[rname][sid].get(d, np.nan) for d in dates_str], dtype=np.float64)

    # 1. Mandatory reproduction assertion (< 1e-9)
    repro_rows = []
    max_diff_d16 = 0.0
    max_diff_ens = 0.0
    annual_metrics = {}
    all_passed = True

    for sid in stations_all:
        o_arr = obs_arrays[sid]
        common_mask = np.isfinite(o_arr)
        for rname in runs:
            common_mask = common_mask & np.isfinite(sim_arrays[rname][sid])

        row_d16 = df_ref_d16[df_ref_d16["Station_ID"] == sid].iloc[0]
        row_ens = df_ref_ens[df_ref_ens["Station_ID"] == sid].iloc[0]

        for rname in runs:
            m = ed16.calc_metrics_p1(o_arr[common_mask], sim_arrays[rname][sid][common_mask])
            annual_metrics[(sid, rname)] = m
            for mk in ["KGE", "r", "alpha", "beta", "PBIAS"]:
                val_new = float(m[mk])
                col_key = f"{mk}_{rname}"

                val_ref_ens = float(row_ens[col_key])
                diff_ens = abs(val_new - val_ref_ens)
                max_diff_ens = max(max_diff_ens, diff_ens)
                ok_ens = diff_ens < tol_repro
                all_passed = all_passed and ok_ens
                repro_rows.append({
                    "reference_csv": bc["ref_ensol_csv"],
                    "station_id": sid,
                    "run": rname,
                    "metric": mk,
                    "recalculated": val_new,
                    "reference": val_ref_ens,
                    "abs_diff": diff_ens,
                    "tolerance": tol_repro,
                    "passed": ok_ens,
                })

                if rname != "ENS_OL_2019":
                    val_ref_d16 = float(row_d16[col_key])
                    diff_d16 = abs(val_new - val_ref_d16)
                    max_diff_d16 = max(max_diff_d16, diff_d16)
                    ok_d16 = diff_d16 < tol_repro
                    all_passed = all_passed and ok_d16
                    repro_rows.append({
                        "reference_csv": bc["ref_d16_kge_csv"],
                        "station_id": sid,
                        "run": rname,
                        "metric": mk,
                        "recalculated": val_new,
                        "reference": val_ref_d16,
                        "abs_diff": diff_d16,
                        "tolerance": tol_repro,
                        "passed": ok_d16,
                    })

        delta_new = float(annual_metrics[(sid, "DA_v2")]["KGE"] - annual_metrics[(sid, "DA_cdftrain")]["KGE"])
        delta_ref = float(row_d16["Delta_KGE_v2_vs_cdftrain"])
        diff_delta = abs(delta_new - delta_ref)
        max_diff_d16 = max(max_diff_d16, diff_delta)
        ok_delta = diff_delta < tol_repro
        all_passed = all_passed and ok_delta
        repro_rows.append({
            "reference_csv": bc["ref_d16_kge_csv"],
            "station_id": sid,
            "run": "DA_v2_minus_DA_cdftrain",
            "metric": "Delta_KGE",
            "recalculated": delta_new,
            "reference": delta_ref,
            "abs_diff": diff_delta,
            "tolerance": tol_repro,
            "passed": ok_delta,
        })

    df_repro = pd.DataFrame(repro_rows)
    out_repro = os.path.join(out_dir, "blocC_reproduction_check.csv")
    df_repro.to_csv(out_repro, index=False)
    assert all_passed, f"[ASSERT FAIL] Bloc C reproduction failed (max_diff_d16={max_diff_d16:.3e}, max_diff_ens={max_diff_ens:.3e})"
    print(f"[ASSERT OK] Bloc C reproduction passed (< {tol_repro:.0e}): max_diff_d16={max_diff_d16:.3e}, max_diff_ens={max_diff_ens:.3e}")

    # 2. Sensitivity without Ain Loudah
    sens_rows = []
    for sid in stations_all:
        st_name = str(st_meta.loc[sid, "nom"])
        for rname in runs:
            m = annual_metrics[(sid, rname)]
            sens_rows.append({
                "scope": "Station",
                "station_set": sid,
                "label": st_name,
                "run": rname,
                "n_stations": 1,
                "KGE": float(m["KGE"]),
                "r": float(m["r"]),
                "alpha": float(m["alpha"]),
                "beta": float(m["beta"]),
                "PBIAS_pct": float(m["PBIAS"]),
                "delta_KGE_v2_minus_cdftrain": np.nan,
                "c3_threshold_cdftrain_minus_margin": np.nan,
                "c3_margin": c3_margin,
                "c3_rule_diagnostic_pass": "",
            })

    for set_id, set_label, sids in [
        ("Mean_3_stations_all", "Mean 3 stations (b_l_chafia, b_s_jabeur, b_a_loudah)", stations_all),
        ("Mean_2_stations_no_AL", "Mean 2 stations without Ain Loudah (b_l_chafia, b_s_jabeur)", stations_no_al),
    ]:
        kge_cd_mean = float(np.mean([annual_metrics[(s, "DA_cdftrain")]["KGE"] for s in sids]))
        kge_v2_mean = float(np.mean([annual_metrics[(s, "DA_v2")]["KGE"] for s in sids]))
        thr = kge_cd_mean - c3_margin
        delta_m = kge_v2_mean - kge_cd_mean
        c3_pass = bool(kge_v2_mean >= thr)

        for rname in runs:
            sens_rows.append({
                "scope": "Aggregate",
                "station_set": set_id,
                "label": set_label,
                "run": rname,
                "n_stations": len(sids),
                "KGE": float(np.mean([annual_metrics[(s, rname)]["KGE"] for s in sids])),
                "r": float(np.mean([annual_metrics[(s, rname)]["r"] for s in sids])),
                "alpha": float(np.mean([annual_metrics[(s, rname)]["alpha"] for s in sids])),
                "beta": float(np.mean([annual_metrics[(s, rname)]["beta"] for s in sids])),
                "PBIAS_pct": float(np.mean([annual_metrics[(s, rname)]["PBIAS"] for s in sids])),
                "delta_KGE_v2_minus_cdftrain": delta_m if rname == "DA_v2" else np.nan,
                "c3_threshold_cdftrain_minus_margin": thr if rname == "DA_v2" else np.nan,
                "c3_margin": c3_margin,
                "c3_rule_diagnostic_pass": ("PASS" if c3_pass else "FAIL") if rname == "DA_v2" else "",
            })

    df_sens = pd.DataFrame(sens_rows)
    df_sens.to_csv(os.path.join(out_dir, "blocC_sensitivity_no_ain_loudah.csv"), index=False)

    # 3. Full year vs Feb-Dec 2019
    feb_dec_mask = (dates_idx >= pd.Timestamp(feb_start)) & (dates_idx <= pd.Timestamp(feb_end))
    period_rows = []
    period_cache = {}
    for ptag, pmask in [("Annual_2019", np.ones(n_cal, dtype=bool)), ("Feb_Dec_2019", feb_dec_mask)]:
        for sid in stations_all:
            st_name = str(st_meta.loc[sid, "nom"])
            o_arr = obs_arrays[sid]
            valid = pmask & np.isfinite(o_arr)
            for rname in runs:
                valid = valid & np.isfinite(sim_arrays[rname][sid])

            for rname in runs:
                o_sub = o_arr[valid]
                s_sub = sim_arrays[rname][sid][valid]
                m = ed16.calc_metrics_p1(o_sub, s_sub)
                period_cache[(ptag, sid, rname)] = m
                period_rows.append({
                    "period": ptag,
                    "station_id": sid,
                    "station_name": st_name,
                    "run": rname,
                    "N_days": int(np.sum(valid)),
                    "Qobs_mean_m3s": float(np.mean(o_sub)),
                    "Qsim_mean_m3s": float(np.mean(s_sub)),
                    "KGE": float(m["KGE"]),
                    "r": float(m["r"]),
                    "alpha": float(m["alpha"]),
                    "beta": float(m["beta"]),
                    "PBIAS_pct": float(m["PBIAS"]),
                    "delta_KGE_FebDec_minus_Annual": (
                        float(m["KGE"] - period_cache[("Annual_2019", sid, rname)]["KGE"])
                        if ptag == "Feb_Dec_2019" else 0.0
                    ),
                    "delta_r_FebDec_minus_Annual": (
                        float(m["r"] - period_cache[("Annual_2019", sid, rname)]["r"])
                        if ptag == "Feb_Dec_2019" else 0.0
                    ),
                    "delta_alpha_FebDec_minus_Annual": (
                        float(m["alpha"] - period_cache[("Annual_2019", sid, rname)]["alpha"])
                        if ptag == "Feb_Dec_2019" else 0.0
                    ),
                    "delta_beta_FebDec_minus_Annual": (
                        float(m["beta"] - period_cache[("Annual_2019", sid, rname)]["beta"])
                        if ptag == "Feb_Dec_2019" else 0.0
                    ),
                })

        for set_id, set_name, sids in [
            ("Mean_3_stations", "Mean 3 stations", stations_all),
            ("Mean_2_stations_no_AL", "Mean 2 stations without Ain Loudah", stations_no_al),
        ]:
            for rname in runs:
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
                    "period": ptag,
                    "station_id": set_id,
                    "station_name": set_name,
                    "run": rname,
                    "N_days": int(np.sum(pmask)),
                    "Qobs_mean_m3s": np.nan,
                    "Qsim_mean_m3s": np.nan,
                    "KGE": kge_m,
                    "r": r_m,
                    "alpha": a_m,
                    "beta": b_m,
                    "PBIAS_pct": pb_m,
                    "delta_KGE_FebDec_minus_Annual": (kge_m - kge_ann) if ptag == "Feb_Dec_2019" else 0.0,
                    "delta_r_FebDec_minus_Annual": (r_m - r_ann) if ptag == "Feb_Dec_2019" else 0.0,
                    "delta_alpha_FebDec_minus_Annual": (a_m - a_ann) if ptag == "Feb_Dec_2019" else 0.0,
                    "delta_beta_FebDec_minus_Annual": (b_m - b_ann) if ptag == "Feb_Dec_2019" else 0.0,
                })

    pd.DataFrame(period_rows).to_csv(os.path.join(out_dir, "blocC_annual_vs_feb_dec_2019.csv"), index=False)

    # 4. Regime metrics (verbatim P1 H7/H8.1 definitions from rev_h6_h7.py and h8_1_analysis.py)
    wet_mask = np.isin(months, pr["wet_months"])
    jjas_mask = np.isin(months, pr["jjas_months"])
    jja_mask = np.isin(months, pr["jja_months"])
    high_qs = list(pr["high_quantiles"])
    low_exc_p = float(pr["low_exc_percentile"])
    dry_thrs = [float(x) for x in pr["dry_thresholds_m3s"]]

    high_rows = []
    low_rows = []
    for sid in stations_all:
        st_name = str(st_meta.loc[sid, "nom"])
        area_km2 = float(df_masks.loc[sid, "area_hymap_grarea_km2"])
        obs = obs_arrays[sid]
        vobs = np.isfinite(obs)

        q95_ann_obs = float(np.nanpercentile(obs[vobs], low_exc_p))
        regimes_high = [
            ("Annual", np.ones(n_cal, dtype=bool), np.nan),
            ("Wet_ONDJFMAM", wet_mask, np.nan),
        ]
        for qv in high_qs:
            q_thr = float(np.nanpercentile(obs[vobs], qv))
            regimes_high.append((f"HighFlow_gt_P{int(qv)}", vobs & (obs > q_thr), q_thr))

        idx_pk_o = int(np.nanargmax(obs))
        pk_obs_val = float(obs[idx_pk_o])
        pk_obs_dt = dates_idx[idx_pk_o]

        for rname in runs:
            sim = sim_arrays[rname][sid]
            idx_pk_s = int(np.nanargmax(sim))
            pk_sim_val = float(sim[idx_pk_s])
            pk_sim_dt = dates_idx[idx_pk_s]
            pk_bias = pk_sim_val - pk_obs_val
            pk_rel = float(pk_bias / pk_obs_val * 100.0) if pk_obs_val > 0.0 else np.nan
            pk_lag = int((pk_sim_dt - pk_obs_dt).days)

            for rtag, rmask, thr_val in regimes_high:
                m = basic_metrics_h7(obs[rmask], sim[rmask], area_km2, sec_per_day, ed16)
                high_rows.append({
                    "station_id": sid,
                    "station_name": st_name,
                    "area_grarea_km2": area_km2,
                    "regime": rtag,
                    "run": rname,
                    "threshold_obs_m3s": thr_val,
                    **m,
                    "peak_obs_m3s": pk_obs_val if rtag == "Annual" else np.nan,
                    "peak_obs_date": pk_obs_dt.strftime("%Y-%m-%d") if rtag == "Annual" else "",
                    "peak_sim_m3s": pk_sim_val if rtag == "Annual" else np.nan,
                    "peak_sim_date": pk_sim_dt.strftime("%Y-%m-%d") if rtag == "Annual" else "",
                    "peak_bias_m3s": pk_bias if rtag == "Annual" else np.nan,
                    "peak_rel_err_pct": pk_rel if rtag == "Annual" else np.nan,
                    "peak_timing_days": pk_lag if rtag == "Annual" else np.nan,
                })

            q95_ann_sim = float(np.nanpercentile(sim[vobs], low_exc_p))
            for ptag, pmask in [("Annual", np.ones(n_cal, dtype=bool)), ("JJAS", jjas_mask), ("JJA", jja_mask)]:
                m_d = vobs & pmask & np.isfinite(sim)
                oo = obs[m_d]
                so = sim[m_d]
                v_o = float(np.sum(oo) * sec_per_day / 1.0e6)
                v_s = float(np.sum(so) * sec_per_day / 1.0e6)
                vbias_mm3 = v_s - v_o
                vbias_mm = float(vbias_mm3 / area_km2 * 1000.0)
                pb_d = float(vbias_mm3 / v_o * 100.0) if v_o > 0.0 else np.nan
                q95_p_o = float(np.percentile(oo, low_exc_p))
                q95_p_s = float(np.percentile(so, low_exc_p))
                row_l = {
                    "station_id": sid,
                    "station_name": st_name,
                    "area_grarea_km2": area_km2,
                    "period": ptag,
                    "run": rname,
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
                }
                for thr in dry_thrs:
                    tag = "eq0" if thr == 0.0 else f"le{str(thr).replace('.', 'p')}"
                    if thr == 0.0:
                        bo, bs = (oo == 0.0), (so == 0.0)
                    else:
                        bo, bs = (oo <= thr), (so <= thr)
                    row_l[f"days_{tag}_obs"] = int(np.sum(bo))
                    row_l[f"days_{tag}_sim"] = int(np.sum(bs))
                    if thr <= dry_thrs[1]:
                        row_l[f"max_dur_{tag}_obs"] = max_consecutive_true(bo)
                        row_l[f"max_dur_{tag}_sim"] = max_consecutive_true(bs)
                low_rows.append(row_l)

    pd.DataFrame(high_rows).to_csv(os.path.join(out_dir, "blocC_regime_highflow_2019.csv"), index=False)
    pd.DataFrame(low_rows).to_csv(os.path.join(out_dir, "blocC_regime_lowflow_2019.csv"), index=False)

    # 5. Strictly paired recessions (verbatim rev_h6_h7.py:539-680)
    p_daily_by_st = load_daily_basin_precip_ol_p1(
        dates_str, stations_all, ev19.DOMAIN_FILE, ref_budget_csv, sec_per_day, tol_default, ed16, bw22
    )
    q_min_rec = float(pr["recession_q_min_m3s"])
    p_max_rec = float(pr["recession_p_max_mmd"])
    min_days_rec = int(pr["recession_min_days"])
    r2_obs_min = float(pr["recession_r2_obs_min"])
    alpha_obs_min = float(pr["recession_alpha_obs_min"])
    r2_sim_min = float(pr["recession_r2_sim_min"])
    tau_vlong = float(pr["recession_tau_very_long_d"])

    rec_seg_rows = []
    rec_sum_rows = []
    for sid in stations_all:
        st_name = str(st_meta.loc[sid, "nom"])
        obs = obs_arrays[sid]
        p_day = p_daily_by_st[sid]

        segs = []
        i = 0
        while i < n_cal - 1:
            if np.isfinite(obs[i]) and obs[i] > q_min_rec and np.isfinite(obs[i + 1]) and obs[i + 1] < obs[i]:
                j = i + 1
                while (
                    j < n_cal - 1
                    and np.isfinite(obs[j + 1])
                    and obs[j + 1] <= obs[j]
                    and obs[j + 1] > q_min_rec
                    and p_day[j + 1] < p_max_rec
                ):
                    j += 1
                i_start = i + 1
                length = j - i_start + 1
                if length >= min_days_rec:
                    t_arr = np.arange(length, dtype=np.float64)
                    y_obs = np.log(obs[i_start:j + 1])
                    sl_o, in_o = np.polyfit(t_arr, y_obs, 1)
                    yh_o = in_o + sl_o * t_arr
                    sst_o = float(np.sum((y_obs - np.mean(y_obs)) ** 2))
                    r2_o = float(1.0 - np.sum((y_obs - yh_o) ** 2) / sst_o) if sst_o > 0.0 else 0.0
                    alpha_o = float(-sl_o)
                    if alpha_o > alpha_obs_min and r2_o >= r2_obs_min:
                        regime = "slow (>15d)" if length > int(pr["bn_min_points"]) else "fast (5-15d)"
                        segs.append((i_start, j, length, regime, alpha_o, 1.0 / alpha_o, r2_o))
                i = j
            else:
                i += 1

        b_obs, _, n_bn_obs = bn_slope_h7(obs, p_day, pr)
        for rname in runs:
            sim = sim_arrays[rname][sid]
            b_sim, _, n_bn_sim = bn_slope_h7(sim, p_day, pr)

            pair_all_obs, pair_all_sim, pair_all_rel, pair_all_logr = [], [], [], []
            pair_q70_obs, pair_q70_sim, pair_q70_rel, pair_q70_logr = [], [], [], []
            r2_all_list, r2_q70_list = [], []
            cnt_good = cnt_vlong = cnt_poor = cnt_rising = cnt_invalid = 0

            for seg_idx, (i0, i1, length, regime, alpha_o, tau_o, r2_o) in enumerate(segs):
                s_seg = sim[i0:i1 + 1]
                t_arr = np.arange(length, dtype=np.float64)
                if np.all(np.isfinite(s_seg)) and np.all(s_seg > alpha_obs_min):
                    ys = np.log(s_seg)
                    sl_s, in_s = np.polyfit(t_arr, ys, 1)
                    yh_s = in_s + sl_s * t_arr
                    sst_s = float(np.sum((ys - np.mean(ys)) ** 2))
                    r2_s = float(1.0 - np.sum((ys - yh_s) ** 2) / sst_s) if sst_s > 0.0 else 0.0
                    alpha_s = float(-sl_s)
                    r2_all_list.append(r2_s)
                    if alpha_s <= tol_default:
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
                        if r2_s < r2_sim_min:
                            status = "poor_fit_R2_lt_0.70" + ("_and_very_long_tau" if tau_s > tau_vlong else "")
                            cnt_poor += 1
                        else:
                            pair_q70_obs.append(tau_o)
                            pair_q70_sim.append(tau_s)
                            pair_q70_rel.append(rel_err)
                            pair_q70_logr.append(log10_r)
                            r2_q70_list.append(r2_s)
                            if tau_s > tau_vlong:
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
                    "station_id": sid,
                    "station_name": st_name,
                    "seg_id": seg_idx + 1,
                    "start_date": dates_str[i0],
                    "end_date": dates_str[i1],
                    "length_days": length,
                    "regime": regime,
                    "run": rname,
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
                "station_id": sid,
                "station_name": st_name,
                "run": rname,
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

    pd.DataFrame(rec_seg_rows).to_csv(os.path.join(out_dir, "blocC_regime_recession_segments_2019.csv"), index=False)
    pd.DataFrame(rec_sum_rows).to_csv(os.path.join(out_dir, "blocC_regime_recession_summary_2019.csv"), index=False)

    # 6. Figure controls (common dates, missing days, Q_obs == 0 counts, F19 log zero handling)
    run_to_f19 = {r: f"Q_{r}" for r in runs}
    ctrl_rows = []
    for sid in stations_all:
        st_name = str(st_meta.loc[sid, "nom"])
        obs = obs_arrays[sid]
        common_mask = np.isfinite(obs)
        for rname in runs:
            common_mask = common_mask & np.isfinite(sim_arrays[rname][sid])
        common_dates = [dates_str[i] for i in range(n_cal) if common_mask[i]]

        mrow = df_missing_ref[df_missing_ref["Station"] == sid].iloc[0]
        p4_miss_sum = int(mrow["OL P1"]) + int(mrow["DA-NoCDF"]) + int(mrow["DA-CDF-train"]) + int(mrow["DA-V2"])

        sub_f19 = df_fig19[df_fig19["Station_ID"] == sid].sort_values("Date").reset_index(drop=True)
        assert list(sub_f19["Date"]) == dates_str, f"F19 dates misaligned on {sid}"
        max_f19_diff = float(np.nanmax(np.abs(sub_f19["Q_obs"].to_numpy() - obs)))
        for rname, col_f19 in run_to_f19.items():
            d_r = float(np.nanmax(np.abs(sub_f19[col_f19].to_numpy() - sim_arrays[rname][sid])))
            max_f19_diff = max(max_f19_diff, d_r)
        assert max_f19_diff < tol_repro, f"F19 CSV diff on {sid}: {max_f19_diff}"

        all_series = [obs] + [sim_arrays[r][sid] for r in runs]
        pos_lists = [arr[arr > 0] for arr in all_series if np.any(arr > 0)]
        min_pos = float(np.nanmin([np.nanmin(arr) for arr in pos_lists]))
        max_pos = float(np.nanmax([np.nanmax(arr) for arr in pos_lists]))
        ymin_log = min_pos * log_pad_low
        ymax_log = max_pos * log_pad_high

        qobs_valid = obs[np.isfinite(obs)]
        qobs_pos = qobs_valid[qobs_valid > 0]
        n_qobs_eq0 = int(np.sum(qobs_valid == 0.0))

        ctrl_rows.append({
            "station_id": sid,
            "station_name": st_name,
            "N_calendar_days_2019": n_cal,
            "date_min_common": common_dates[0],
            "date_max_common": common_dates[-1],
            "N_common_valid_days": len(common_dates),
            "N_obs_valid_days": int(np.sum(np.isfinite(obs))),
            "N_obs_missing_days": int(np.sum(~np.isfinite(obs))),
            "N_sim_missing_OL_p1": int(np.sum(~np.isfinite(sim_arrays["OL_p1"][sid]))),
            "N_sim_missing_ENS_OL_2019": int(np.sum(~np.isfinite(sim_arrays["ENS_OL_2019"][sid]))),
            "N_sim_missing_DA_nocdf": int(np.sum(~np.isfinite(sim_arrays["DA_nocdf"][sid]))),
            "N_sim_missing_DA_cdftrain": int(np.sum(~np.isfinite(sim_arrays["DA_cdftrain"][sid]))),
            "N_sim_missing_DA_v2": int(np.sum(~np.isfinite(sim_arrays["DA_v2"][sid]))),
            "phase4_missing_csv_sum": p4_miss_sum,
            "N_days_Qobs_eq_0": n_qobs_eq0,
            "N_days_Qobs_le_0p01": int(np.sum(qobs_valid <= dry_thrs[1])),
            "Qobs_min_m3s": float(np.min(qobs_valid)),
            "Qobs_min_pos_m3s": float(np.min(qobs_pos)) if len(qobs_pos) > 0 else np.nan,
            "Qobs_max_m3s": float(np.max(qobs_valid)),
            "N_days_Qsim_eq0_OL_p1": int(np.sum(sim_arrays["OL_p1"][sid] == 0.0)),
            "N_days_Qsim_eq0_ENS_OL_2019": int(np.sum(sim_arrays["ENS_OL_2019"][sid] == 0.0)),
            "N_days_Qsim_eq0_DA_nocdf": int(np.sum(sim_arrays["DA_nocdf"][sid] == 0.0)),
            "N_days_Qsim_eq0_DA_cdftrain": int(np.sum(sim_arrays["DA_cdftrain"][sid] == 0.0)),
            "N_days_Qsim_eq0_DA_v2": int(np.sum(sim_arrays["DA_v2"][sid] == 0.0)),
            "Qsim_min_all_runs_m3s": float(min(np.nanmin(sim_arrays[r][sid]) for r in runs)),
            "F19_csv_max_abs_diff": max_f19_diff,
            "F19_log_offset_used": "none",
            "F19_zero_handling": "matplotlib_log_masks_le_0_gaps_in_curve_and_ymin_uses_strictly_positive",
            "F19_obs_days_masked_on_log": n_qobs_eq0,
            "F19_ymin_log_m3s": ymin_log,
            "F19_ymax_log_m3s": ymax_log,
        })

    pd.DataFrame(ctrl_rows).to_csv(os.path.join(out_dir, "blocC_figure_controls_2019.csv"), index=False)
    print(f"[DONE] Phase 6 Bloc C completed cleanly. Outputs in {out_dir}")


if __name__ == "__main__":
    main()
