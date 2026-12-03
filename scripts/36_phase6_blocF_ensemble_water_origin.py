#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/36_phase6_blocF_ensemble_water_origin.py

Phase 6 — Bloc F: Origin of ensemble-created water in ENS_OL_2019 (existing outputs only).
Post hoc, non-decisional. Decision 16 verdict unchanged.
1. Assertion: reproduce annual R of OL_p1 and ENS_OL_2019, and January R of ENS_OL_nostpert_201901
   and ENS_OL_2019 against reports/phase4_closure_diagnostics_2019.csv (< 1e-6).
2. Monthly layer-by-layer comparison of ENS_OL_2019 vs OL_p1 (S, dS, ET, Qs, Qsb, P, R) and
   January comparison of ENS_OL_2019 vs ENS_OL_nostpert_201901.
3. Restart bounds audit across all available restarts: fraction of member values equal or near
   state perturbation bounds (read from noahmp_sm_attribs.txt) and Noah-MP bounds
   (MIN_THRESHOLD and SMCMAX - margin, read from noahmp401_setsoilm.F90 and SOILPARM.TBL).
4. Fortran code operation order table verified directly against source files in NoahMP_Morocco.
"""

import os
import re
import glob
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


def parse_sm_pert_bounds(sm_attribs_path):
    """Parse varmin and varmax for Soil Moisture Layer 1..4 from noahmp_sm_attribs.txt."""
    with open(sm_attribs_path, "r", encoding="utf-8") as f:
        lines = [ln.strip() for ln in f if ln.strip() and not ln.strip().startswith("#")]
    bounds = {}
    for idx, ln in enumerate(lines):
        m = re.match(r"Soil Moisture Layer\s+(\d+)", ln)
        if m and idx + 1 < len(lines):
            layer = int(m.group(1))
            parts = lines[idx + 1].split()
            bounds[layer] = (float(parts[0]), float(parts[1]))
    assert len(bounds) == 4, f"Expected 4 soil layers in {sm_attribs_path}, got {bounds}"
    return bounds


def parse_setsoilm_bounds(setsoilm_path):
    """Parse MIN_THRESHOLD and SMCMAX margin directly from noahmp401_setsoilm.F90."""
    with open(setsoilm_path, "r", encoding="utf-8") as f:
        txt = f.read()
    m_min = re.search(r"MIN_THRESHOLD\s*=\s*([0-9.eE+-]+)", txt)
    m_mar = re.search(r"sm_threshold\s*=\s*SMCMAX_TABLE\(SOILTYP\)\s*-\s*([0-9.eE+-]+)", txt)
    assert m_min and m_mar, f"Could not parse bounds from {setsoilm_path}"
    return float(m_min.group(1)), float(m_mar.group(1))


def parse_soilparm_stas_smcmax(soilparm_path):
    """Parse MAXSMC (column index 4 in STAS table) from SOILPARM.TBL."""
    smcmax_by_type = {}
    in_stas = False
    with open(soilparm_path, "r", encoding="utf-8") as f:
        for ln in f:
            s = ln.strip()
            if s == "STAS":
                in_stas = True
                continue
            if in_stas and s.startswith("Soil Parameters"):
                break
            if in_stas:
                m = re.match(r"^(\d+)\s*,", s)
                if m and "'" in s and "BB" not in s:
                    parts = [p.strip() for p in s.split(",")]
                    st_id = int(parts[0])
                    smcmax_by_type[st_id] = float(parts[4])
    assert len(smcmax_by_type) >= 16, f"Incomplete STAS table in {soilparm_path}"
    return smcmax_by_type


def load_pixel_smcmax_on_land(domain_file, soilparm_path, static_file, land_mask):
    """Build pixel-level SMCMAX on LANDMASK==1 from SOILPARM.TBL + LIS SOILTYPE/TEXTURE, verified against static_predictors.nc."""
    smcmax_tbl = parse_soilparm_stas_smcmax(soilparm_path)
    with nc.Dataset(domain_file, "r") as ds:
        if "TEXTURE" in ds.variables:
            tex = ds.variables["TEXTURE"][:]  # (16, 121, 181)
            dom_type = np.argmax(tex, axis=0) + 1
        elif "SOILTYPE" in ds.variables:
            dom_type = np.asarray(ds.variables["SOILTYPE"][:], dtype=int)
        else:
            raise KeyError(f"Neither TEXTURE nor SOILTYPE in {domain_file}")
    dom_land = dom_type[land_mask]
    smcmax_land = np.array([smcmax_tbl[int(t)] for t in dom_land], dtype=np.float64)

    with nc.Dataset(static_file, "r") as ds_s:
        if "soil_sat" in ds_s.variables:
            sat_static = np.asarray(ds_s.variables["soil_sat"][:][land_mask], dtype=np.float64)
            max_diff = float(np.nanmax(np.abs(smcmax_land - sat_static)))
            print(f"[INFO] SMCMAX vs static_predictors.nc soil_sat max_abs_diff = {max_diff:.3e}")
    return smcmax_land


def read_rst_storage_means(rst_path, n_land, n_ensem, thicknesses, mm_per_m):
    with nc.Dataset(rst_path, "r") as ds:
        ntiles = len(ds.dimensions["ntiles"])
        assert ntiles == n_land * n_ensem, f"ntiles={ntiles} != {n_land * n_ensem} in {rst_path}"
        smc = np.asarray(ds.variables["SMC"][:], dtype=np.float64)
        canwat = np.asarray(ds.variables["CANWAT"][:], dtype=np.float64)
        sneqv = np.asarray(ds.variables["SNEQV"][:], dtype=np.float64)
        wa = np.asarray(ds.variables["WA"][:], dtype=np.float64)
        wslake = np.asarray(ds.variables["WSLAKE"][:], dtype=np.float64)

    def _m(v):
        return float(v.mean()) if n_ensem == 1 else float(v.reshape(n_land, n_ensem).mean(axis=1).mean())

    s_l = [_m(smc[l]) * thicknesses[l] * mm_per_m for l in range(4)]
    s_soil = sum(s_l)
    s_can = _m(canwat)
    s_swe = _m(sneqv)
    s_wa = _m(wa)
    s_lake = _m(wslake)
    return {
        "S_L1_mm": s_l[0], "S_L2_mm": s_l[1], "S_L3_mm": s_l[2], "S_L4_mm": s_l[3],
        "S_soil_mm": s_soil, "S_canwat_mm": s_can, "S_sneqv_mm": s_swe,
        "S_wa_mm": s_wa, "S_wslake_mm": s_lake,
        "S_total_mm": s_soil + s_can + s_swe + s_wa + s_lake,
    }


def accumulate_monthly_fluxes(hist_files, land_mask, sec_per_day, ed16, pilot_year):
    by_month = {}
    prefix = f"{pilot_year}-"
    for f in hist_files:
        with nc.Dataset(f, "r") as ds:
            dt_str = ed16.parse_hymap_date_from_dataset(ds)
            if not dt_str.startswith(prefix):
                continue
            ym = dt_str[:7]

            def _r(vname):
                arr = ds.variables[vname][:]
                if arr.ndim == 3:
                    arr = arr[0]
                return np.asarray(arr[land_mask], dtype=np.float64)

            ev = _r("Evap_tavg")
            qs = _r("Qs_tavg")
            qsb = _r("Qsb_tavg")
            p_rs = _r("Rainf_tavg") + _r("Snowf_tavg")

        rec = by_month.setdefault(ym, {"n_days": 0, "ET_mm": 0.0, "Qs_mm": 0.0, "Qsb_mm": 0.0, "P_mm": 0.0})
        rec["n_days"] += 1
        rec["ET_mm"] += float(np.mean(ev)) * sec_per_day
        rec["Qs_mm"] += float(np.mean(qs)) * sec_per_day
        rec["Qsb_mm"] += float(np.mean(qsb)) * sec_per_day
        rec["P_mm"] += float(np.mean(p_rs)) * sec_per_day
    return by_month


def audit_restart_bounds(rst_path, run_label, date_tag, n_land, n_ensem, pert_bounds, noahmp_min, smcmax_land, sm_margin, eps_exact, eps_near):
    rows = []
    with nc.Dataset(rst_path, "r") as ds:
        ntiles = len(ds.dimensions["ntiles"])
        assert ntiles == n_land * n_ensem, f"ntiles={ntiles} != {n_land * n_ensem} in {rst_path}"
        smc = np.asarray(ds.variables["SMC"][:], dtype=np.float64)  # (4, ntiles)

    sm_thr_land = smcmax_land - sm_margin

    for layer_idx in range(4):
        layer_num = layer_idx + 1
        pmin, pmax = pert_bounds[layer_num]
        vals = smc[layer_idx].reshape(n_land, n_ensem)

        if n_ensem > 1:
            subsets = [
                ("all_members", vals, smcmax_land[:, None], sm_thr_land[:, None]),
                ("perturbed_1_19", vals[:, :-1], smcmax_land[:, None], sm_thr_land[:, None]),
                ("unperturbed_20", vals[:, -1:], smcmax_land[:, None], sm_thr_land[:, None]),
            ]
            mean_diff_19_vs_20 = float(np.mean(vals[:, :-1].mean(axis=1) - vals[:, -1]))
            mean_ens_std = float(np.mean(np.std(vals, axis=1, ddof=1)))
        else:
            subsets = [("det_1", vals, smcmax_land[:, None], sm_thr_land[:, None])]
            mean_diff_19_vs_20 = np.nan
            mean_ens_std = 0.0

        for sub_name, arr, smax_b, sthr_b in subsets:
            n_tot = arr.size
            rows.append({
                "run": run_label,
                "restart_date": date_tag,
                "layer": f"L{layer_num}",
                "member_group": sub_name,
                "n_values": int(n_tot),
                "mean_smc": float(np.mean(arr)),
                "min_smc": float(np.min(arr)),
                "max_smc": float(np.max(arr)),
                "mean_ens_std": mean_ens_std if sub_name == "all_members" else np.nan,
                "mean_m1_19_minus_m20": mean_diff_19_vs_20 if sub_name == "all_members" else np.nan,
                "pert_min_bound": pmin,
                "pert_max_bound": pmax,
                "noahmp_min_bound": noahmp_min,
                "noahmp_max_margin": sm_margin,
                "frac_le_pert_min_exact": float(np.sum(arr <= pmin + eps_exact) / n_tot),
                "frac_le_pert_min_near": float(np.sum(arr <= pmin + eps_near) / n_tot),
                "frac_ge_pert_max_exact": float(np.sum(arr >= pmax - eps_exact) / n_tot),
                "frac_ge_pert_max_near": float(np.sum(arr >= pmax - eps_near) / n_tot),
                "frac_lt_noahmp_min": float(np.sum(arr < noahmp_min) / n_tot),
                "frac_le_noahmp_min_exact": float(np.sum(arr <= noahmp_min + eps_exact) / n_tot),
                "frac_le_noahmp_min_near": float(np.sum(arr <= noahmp_min + eps_near) / n_tot),
                "frac_ge_sm_thr_exact": float(np.sum(arr >= sthr_b - eps_exact) / n_tot),
                "frac_ge_sm_thr_near": float(np.sum(arr >= sthr_b - eps_near) / n_tot),
                "frac_gt_sm_thr": float(np.sum(arr > sthr_b) / n_tot),
                "frac_ge_smcmax_near": float(np.sum(arr >= smax_b - eps_near) / n_tot),
                "restart_file": os.path.relpath(rst_path, WORKSPACE) if rst_path.startswith(WORKSPACE) else rst_path,
            })
    return rows


def find_line_number(filepath, pattern):
    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
        for idx, line in enumerate(f, start=1):
            if re.search(pattern, line):
                return idx, line.strip()
    return -1, ""


def build_fortran_order_table(p1_dir, paths_cfg):
    f_readcfg = os.path.join(p1_dir, paths_cfg["lis_readconfig_f90"])
    f_lsmmod = os.path.join(p1_dir, paths_cfg["lis_lsmmod_f90"])
    f_qc = os.path.join(p1_dir, paths_cfg["qcsoilm_f90"])
    f_set = os.path.join(p1_dir, paths_cfg["setsoilm_f90"])

    steps = [
        (0, "Config initialization (hardcoded pert_bias_corr)", f_readcfg, r"LIS_rc%pert_bias_corr\s*=\s*1"),
        (1, "Generate state perturbations (perturbmethod)", f_lsmmod, r"call perturbmethod\("),
        (2, "Read prognostic soil moisture state (lsmdagetstatevar)", f_lsmmod, r"call lsmdagetstatevar\("),
        (3, "Apply perturbations to members 1..N-1 & keep member N unperturbed (applyLSMPert)", f_lsmmod, r"if\(LIS_rc%pert_bias_corr\.eq\.1\)"),
        (4, "Recenter members 1..N-1 around member N (applyLSMPert, Ryu et al. 2009)", f_lsmmod, r"stvar\(j,t\)\s*=\s*stvar\(j,t\)\s*-\s*delta\(j\)"),
        (5, "Clamp Layer 1 only to [smmin1, smmax1] from noahmp_sm_attribs.txt (NoahMP401_qcsoilm)", f_qc, r"if\(soilm1\(t\)\.lt\.smmin1\)"),
        (6, "Check Noah-MP bounds [MIN_THRESHOLD, SMCMAX-0.02] & T>273.15K per tile (NoahMP401_setsoilm)", f_set, r"MIN_THRESHOLD\s*=\s*0\.02"),
        (7, "Evaluate 50% ensemble validity rule (NoahMP401_setsoilm)", f_set, r"pcount\.lt\.LIS_rc%nensem\(n\)\*0\.5"),
        (8, "If >=50% valid: update valid members, replace invalid members by midpoint (Max+Min)/2", f_set, r"smc_tmp\s*=\s*\(MaxEnsSM1\s*-\s*MinEnsSM1\)/2"),
        (9, "If <50% valid & pert_bias_corr==1: iterative recentering against member N + clamping to [MIN_THRESHOLD, sm_threshold]", f_set, r"do while\(bounds_violation\)"),
    ]
    rows = []
    for order, desc, fpath, pat in steps:
        ln, snippet = find_line_number(fpath, pat)
        assert ln > 0, f"Pattern {pat} not found in {fpath}"
        rows.append({
            "step_order": order,
            "operation": desc,
            "source_file": fpath,
            "line_number": ln,
            "code_excerpt": snippet,
        })
    return pd.DataFrame(rows)


def main():
    with open(CFG_PATH, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    out_dir = os.path.join(WORKSPACE, cfg["paths"]["reports_phase6"])
    os.makedirs(out_dir, exist_ok=True)

    scripts_dir = os.path.join(WORKSPACE, "scripts")
    ed16 = load_module("evaluate_decision16", os.path.join(scripts_dir, "12_evaluate_decision16.py"))

    p1_dir = cfg["paths"]["p1_dir"]
    domain_file = os.path.join(p1_dir, cfg["paths"]["lis_input_nc"])
    soilparm_path = os.path.join(p1_dir, cfg["paths"]["soilparm_tbl"])
    sm_attribs_path = os.path.join(p1_dir, cfg["paths"]["sm_attribs_txt"])
    setsoilm_path = os.path.join(p1_dir, cfg["paths"]["setsoilm_f90"])
    static_file = os.path.join(WORKSPACE, cfg["paths"]["static_predictors_nc"])

    tol = float(cfg["assertions"]["default_atol"])
    sec_per_day = float(cfg["constants"]["seconds_per_day"])
    mm_per_m = float(cfg["constants"]["mm_per_m"])
    thicknesses = [float(x) for x in cfg["constants"]["soil_layer_thicknesses_m"]]
    n_ensem = int(cfg["constants"]["n_ensem_da"])
    pilot_year = int(cfg["dates"]["pilot_year"])

    bf = cfg["blocF"]
    eps_exact = float(bf["bound_eps_exact"])
    eps_near = float(bf["bound_eps_near"])

    pert_bounds = parse_sm_pert_bounds(sm_attribs_path)
    noahmp_min, sm_margin = parse_setsoilm_bounds(setsoilm_path)
    print(f"[INFO] Parsed pert bounds from {sm_attribs_path}: {pert_bounds}")
    print(f"[INFO] Parsed Noah-MP setsoilm bounds: MIN_THRESHOLD={noahmp_min}, margin={sm_margin}")

    land_mask = ed16.load_domain_mask(domain_file)
    n_land = int(land_mask.sum())
    smcmax_land = load_pixel_smcmax_on_land(domain_file, soilparm_path, static_file, land_mask)

    # Paths to existing runs
    base_exp = os.path.join(WORKSPACE, "experiments/da_v2")
    ol_p1_dir = os.path.join(p1_dir, "experiments/NorthMor/matrix_2016_2020/OPL_noirr_2016_2020")
    ens_ol_dir = os.path.join(base_exp, "ENS_OL_2019")
    nost_dir = os.path.join(base_exp, "ENS_OL_nostpert_201901")

    init_rst_ol = os.path.join(ol_p1_dir, "output/2018-12/SURFACEMODEL/201901/LIS_RST_NOAHMP401_201901010000.d01.nc")
    init_rst_ens = os.path.join(base_exp, "ENS_OL_2018Q4/output/2018Q4/SURFACEMODEL/201901/LIS_RST_NOAHMP401_201901010000.d01.nc")

    def monthly_rst_map(run_dir, init_rst):
        m = {"2019-01-01": init_rst}
        for mo in range(1, 13):
            ny = pilot_year if mo < 12 else pilot_year + 1
            nm = mo + 1 if mo < 12 else 1
            tag = f"{ny:04d}-{nm:02d}-01"
            p = os.path.join(
                run_dir,
                f"output/{pilot_year:04d}-{mo:02d}/SURFACEMODEL/{ny:04d}{nm:02d}/LIS_RST_NOAHMP401_{ny:04d}{nm:02d}010000.d01.nc",
            )
            assert os.path.exists(p), f"Missing restart: {p}"
            m[tag] = p
        return m

    ol_rsts = monthly_rst_map(ol_p1_dir, init_rst_ol)
    ens_rsts = monthly_rst_map(ens_ol_dir, init_rst_ens)
    nost_rst_end = os.path.join(nost_dir, "output/2019-01/SURFACEMODEL/201902/LIS_RST_NOAHMP401_201902010000.d01.nc")

    # Collect monthly budgets
    ol_hist = sorted(glob.glob(os.path.join(ol_p1_dir, f"output/{pilot_year}-*/SURFACEMODEL/**/LIS_HIST_*.d01.nc"), recursive=True))
    ens_hist = sorted(glob.glob(os.path.join(ens_ol_dir, f"output/{pilot_year}-*/SURFACEMODEL/**/LIS_HIST_*.d01.nc"), recursive=True))
    nost_hist = sorted(glob.glob(os.path.join(nost_dir, f"output/{pilot_year}-01/SURFACEMODEL/**/LIS_HIST_*.d01.nc"), recursive=True))

    ol_fl = accumulate_monthly_fluxes(ol_hist, land_mask, sec_per_day, ed16, pilot_year)
    ens_fl = accumulate_monthly_fluxes(ens_hist, land_mask, sec_per_day, ed16, pilot_year)
    nost_fl = accumulate_monthly_fluxes(nost_hist, land_mask, sec_per_day, ed16, pilot_year)

    ol_s = {k: read_rst_storage_means(p, n_land, 1, thicknesses, mm_per_m) for k, p in ol_rsts.items()}
    ens_s = {k: read_rst_storage_means(p, n_land, n_ensem, thicknesses, mm_per_m) for k, p in ens_rsts.items()}
    nost_s_end = read_rst_storage_means(nost_rst_end, n_land, n_ensem, thicknesses, mm_per_m)

    def build_monthly_records(run_name, fl_dict, s_dict, months_list):
        recs = {}
        for mo in months_list:
            ym = f"{pilot_year:04d}-{mo:02d}"
            ny = pilot_year if mo < 12 else pilot_year + 1
            nm = mo + 1 if mo < 12 else 1
            t0 = f"{pilot_year:04d}-{mo:02d}-01"
            t1 = f"{ny:04d}-{nm:02d}-01"
            s0, s1 = s_dict[t0], s_dict[t1]
            fl = fl_dict[ym]
            q_mm = fl["Qs_mm"] + fl["Qsb_mm"]
            ds_tot = s1["S_total_mm"] - s0["S_total_mm"]
            r_mm = ds_tot + fl["ET_mm"] + q_mm - fl["P_mm"]
            recs[ym] = {
                "run": run_name,
                "period": ym,
                "n_days": fl["n_days"],
                "P_mm": fl["P_mm"],
                "ET_mm": fl["ET_mm"],
                "Qs_mm": fl["Qs_mm"],
                "Qsb_mm": fl["Qsb_mm"],
                "Q_mm": q_mm,
                "S_L1_end_mm": s1["S_L1_mm"],
                "S_L2_end_mm": s1["S_L2_mm"],
                "S_L3_end_mm": s1["S_L3_mm"],
                "S_L4_end_mm": s1["S_L4_mm"],
                "S_wa_end_mm": s1["S_wa_mm"],
                "S_total_end_mm": s1["S_total_mm"],
                "dS_L1_mm": s1["S_L1_mm"] - s0["S_L1_mm"],
                "dS_L2_mm": s1["S_L2_mm"] - s0["S_L2_mm"],
                "dS_L3_mm": s1["S_L3_mm"] - s0["S_L3_mm"],
                "dS_L4_mm": s1["S_L4_mm"] - s0["S_L4_mm"],
                "dS_soil_mm": s1["S_soil_mm"] - s0["S_soil_mm"],
                "dS_wa_mm": s1["S_wa_mm"] - s0["S_wa_mm"],
                "dS_total_mm": ds_tot,
                "R_mm": r_mm,
            }
        return recs

    ol_m = build_monthly_records("OL_p1", ol_fl, ol_s, range(1, 13))
    ens_m = build_monthly_records("ENS_OL_2019", ens_fl, ens_s, range(1, 13))
    nost_m = build_monthly_records("ENS_OL_nostpert_201901", nost_fl, {"2019-01-01": ens_s["2019-01-01"], "2019-02-01": nost_s_end}, [1])

    def annual_agg(run_name, m_dict, s_dict):
        ms = [f"{pilot_year:04d}-{mo:02d}" for mo in range(1, 13)]
        s0, s1 = s_dict[f"{pilot_year:04d}-01-01"], s_dict[f"{pilot_year+1:04d}-01-01"]
        et = sum(m_dict[m]["ET_mm"] for m in ms)
        qs = sum(m_dict[m]["Qs_mm"] for m in ms)
        qsb = sum(m_dict[m]["Qsb_mm"] for m in ms)
        p = sum(m_dict[m]["P_mm"] for m in ms)
        q = qs + qsb
        ds_tot = s1["S_total_mm"] - s0["S_total_mm"]
        return {
            "run": run_name,
            "period": f"Annuel_{pilot_year}",
            "n_days": sum(m_dict[m]["n_days"] for m in ms),
            "P_mm": p, "ET_mm": et, "Qs_mm": qs, "Qsb_mm": qsb, "Q_mm": q,
            "S_L1_end_mm": s1["S_L1_mm"], "S_L2_end_mm": s1["S_L2_mm"],
            "S_L3_end_mm": s1["S_L3_mm"], "S_L4_end_mm": s1["S_L4_mm"],
            "S_wa_end_mm": s1["S_wa_mm"], "S_total_end_mm": s1["S_total_mm"],
            "dS_L1_mm": s1["S_L1_mm"] - s0["S_L1_mm"],
            "dS_L2_mm": s1["S_L2_mm"] - s0["S_L2_mm"],
            "dS_L3_mm": s1["S_L3_mm"] - s0["S_L3_mm"],
            "dS_L4_mm": s1["S_L4_mm"] - s0["S_L4_mm"],
            "dS_soil_mm": s1["S_soil_mm"] - s0["S_soil_mm"],
            "dS_wa_mm": s1["S_wa_mm"] - s0["S_wa_mm"],
            "dS_total_mm": ds_tot,
            "R_mm": ds_tot + et + q - p,
        }

    ol_ann = annual_agg("OL_p1", ol_m, ol_s)
    ens_ann = annual_agg("ENS_OL_2019", ens_m, ens_s)

    # Mandatory reproduction assertion against phase4_closure_diagnostics_2019.csv (< 1e-6)
    df_ref_cl = pd.read_csv(os.path.join(WORKSPACE, bf["ref_closure_csv"]))
    repro_checks = [
        ("OL_p1", f"Annuel_{pilot_year}", ol_ann["R_mm"]),
        ("ENS_OL_2019", f"Annuel_{pilot_year}", ens_ann["R_mm"]),
        ("ENS_OL_2019", f"{pilot_year}-01", ens_m[f"{pilot_year}-01"]["R_mm"]),
        ("ENS_OL_nostpert_201901", f"{pilot_year}-01", nost_m[f"{pilot_year}-01"]["R_mm"]),
    ]
    repro_rows = []
    all_ok = True
    for rname, per, calc_v in repro_checks:
        ref_v = float(df_ref_cl[(df_ref_cl["run"] == rname) & (df_ref_cl["period"] == per)]["R_mm"].iloc[0])
        diff = abs(calc_v - ref_v)
        ok = diff < tol
        all_ok = all_ok and ok
        repro_rows.append({
            "reference_csv": bf["ref_closure_csv"],
            "run": rname,
            "period": per,
            "metric": "R_mm",
            "recalculated": calc_v,
            "reference": ref_v,
            "abs_diff": diff,
            "tolerance": tol,
            "passed": ok,
        })
    df_repro = pd.DataFrame(repro_rows)
    df_repro.to_csv(os.path.join(out_dir, "blocF_reproduction_check.csv"), index=False)
    assert all_ok, f"[ASSERT FAIL] Bloc F reproduction failed: {df_repro}"
    print(f"[ASSERT OK] Bloc F reproduction passed (< {tol:.0e}): max_diff={df_repro['abs_diff'].max():.3e}")

    # 1a. Monthly comparison ENS_OL_2019 vs OL_p1
    comp_rows = []
    vars_cmp = [
        "P_mm", "ET_mm", "Qs_mm", "Qsb_mm", "Q_mm",
        "S_L1_end_mm", "S_L2_end_mm", "S_L3_end_mm", "S_L4_end_mm", "S_wa_end_mm", "S_total_end_mm",
        "dS_L1_mm", "dS_L2_mm", "dS_L3_mm", "dS_L4_mm", "dS_soil_mm", "dS_wa_mm", "dS_total_mm", "R_mm",
    ]
    for per in [f"{pilot_year:04d}-{mo:02d}" for mo in range(1, 13)] + [f"Annuel_{pilot_year}"]:
        r_ol = ol_ann if per.startswith("Annuel") else ol_m[per]
        r_en = ens_ann if per.startswith("Annuel") else ens_m[per]
        row = {"period": per, "n_days": r_en["n_days"]}
        for v in vars_cmp:
            row[f"OL_p1_{v}"] = r_ol[v]
            row[f"ENS_OL_{v}"] = r_en[v]
            row[f"Diff_ENS_minus_OL_{v}"] = r_en[v] - r_ol[v]
        comp_rows.append(row)
    pd.DataFrame(comp_rows).to_csv(os.path.join(out_dir, "blocF_monthly_comparison_ensol_vs_olp1.csv"), index=False)

    # 1b. January 2019 comparison ENS_OL_2019 vs ENS_OL_nostpert_201901 vs OL_p1
    jan_tag = f"{pilot_year}-01"
    jan_rows = [ol_m[jan_tag], nost_m[jan_tag], ens_m[jan_tag]]
    # Also add difference row ENS_OL_2019 - ENS_OL_nostpert_201901
    diff_jan = {"run": "Diff_ENS_OL_minus_nostpert", "period": jan_tag, "n_days": ens_m[jan_tag]["n_days"]}
    for v in vars_cmp:
        diff_jan[v] = ens_m[jan_tag][v] - nost_m[jan_tag][v]
    jan_rows.append(diff_jan)
    pd.DataFrame(jan_rows).to_csv(os.path.join(out_dir, "blocF_jan2019_ensol_vs_nostpert.csv"), index=False)

    # 2. Restart bounds audit
    bound_rows = []
    # Initial 2019-01-01 ensemble restart (shared by ENS_OL_2019 and ENS_OL_nostpert_201901)
    bound_rows.extend(audit_restart_bounds(
        init_rst_ens, "ENS_OL_2018Q4_init", f"{pilot_year}-01-01", n_land, n_ensem,
        pert_bounds, noahmp_min, smcmax_land, sm_margin, eps_exact, eps_near
    ))
    # ENS_OL_2019 monthly restarts (02-01..2020-01-01)
    for tag, p in sorted(ens_rsts.items()):
        if tag == f"{pilot_year}-01-01":
            continue
        bound_rows.extend(audit_restart_bounds(
            p, "ENS_OL_2019", tag, n_land, n_ensem,
            pert_bounds, noahmp_min, smcmax_land, sm_margin, eps_exact, eps_near
        ))
    # ENS_OL_nostpert_201901 end restart
    bound_rows.extend(audit_restart_bounds(
        nost_rst_end, "ENS_OL_nostpert_201901", f"{pilot_year}-02-01", n_land, n_ensem,
        pert_bounds, noahmp_min, smcmax_land, sm_margin, eps_exact, eps_near
    ))
    # OL_p1 reference restarts
    for tag, p in sorted(ol_rsts.items()):
        bound_rows.extend(audit_restart_bounds(
            p, "OL_p1", tag, n_land, 1,
            pert_bounds, noahmp_min, smcmax_land, sm_margin, eps_exact, eps_near
        ))
    pd.DataFrame(bound_rows).to_csv(os.path.join(out_dir, "blocF_restart_bounds_hits.csv"), index=False)

    # 3. Fortran operation order verification table
    df_fort = build_fortran_order_table(p1_dir, cfg["paths"])
    df_fort.to_csv(os.path.join(out_dir, "blocF_fortran_operation_order.csv"), index=False)
    print(f"[DONE] Phase 6 Bloc F completed cleanly. Outputs in {out_dir}")


if __name__ == "__main__":
    main()
