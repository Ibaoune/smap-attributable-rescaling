#!/usr/bin/env python3
"""
Read-only factual audit script for P3 final manuscript verification (Sections A-E).
No simulation, no routing, no ML retraining, no modification of historical files.
Outputs JSON + text summary to reports/phase6/p3_final_audit_dump.{json,txt}.
"""
import os
import sys
import json
import glob
import hashlib
import subprocess
import datetime
import numpy as np
import pandas as pd
import netCDF4 as nc
import h5py
import lightgbm as lgb

SAR_ROOT = "/home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling"
P1_ROOT = "/home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/NoahMP_Morocco"
XAI_ROOT = "/home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-xai-audit"
OUT_JSON = os.path.join(SAR_ROOT, "reports", "phase6", "p3_final_audit_dump.json")
OUT_TXT = os.path.join(SAR_ROOT, "reports", "phase6", "p3_final_audit_dump.txt")

os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)


def run_ncdump_h(path):
    try:
        res = subprocess.run(["ncdump", "-h", path], capture_output=True, text=True, timeout=30)
        if res.returncode == 0:
            return res.stdout
        return f"ncdump failed (rc={res.returncode}): {res.stderr}"
    except Exception as e:
        return f"ncdump unavailable: {e}"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def inspect_nc_summary(path):
    info = {"path": path, "exists": os.path.exists(path)}
    if not info["exists"]:
        return info
    with nc.Dataset(path, "r") as ds:
        info["file_format"] = ds.file_format
        info["dimensions"] = {k: len(v) for k, v in ds.dimensions.items()}
        info["global_attrs"] = {k: str(getattr(ds, k)) for k in ds.ncattrs()}
        info["variables"] = {}
        for vn, v in ds.variables.items():
            info["variables"][vn] = {
                "dtype": str(v.dtype),
                "dimensions": list(v.dimensions),
                "shape": list(v.shape),
                "attrs": {k: str(getattr(v, k)) for k in v.ncattrs()},
            }
    return info


def audit_section_a():
    print("=== SECTION A: Runoff aggregation before HyMAP2 ===")
    exps = {
        "OL_p1": {
            "surf_glob": os.path.join(P1_ROOT, "experiments/NorthMor/matrix_2016_2020/OPL_noirr_2016_2020/output/**/SURFACEMODEL/**/LIS_HIST_*.d01.nc"),
            "surf_sample": os.path.join(P1_ROOT, "experiments/NorthMor/matrix_2016_2020/OPL_noirr_2016_2020/output/2019-01/SURFACEMODEL/LIS_HIST_201901020000.d01.nc"),
            "remap_dir": os.path.join(P1_ROOT, "experiments/NorthMor/routing/runoff_remap_180x120/OPL_noirr_2016_2020/SURFACEMODEL"),
            "routing_dir": os.path.join(P1_ROOT, "experiments/NorthMor/routing/output/OPL_2016_2020_corrigee/ROUTING"),
            "lis_cfg_glob": os.path.join(P1_ROOT, "experiments/NorthMor/matrix_2016_2020/OPL_noirr_2016_2020/generated/lis_*2019*.config"),
            "term_a": "202101/LIS_HIST_202101010000.d01.nc",
            "term_b": "202101/LIS_HIST_202101020000.d01.nc",
        },
        "ENS_OL_2019": {
            "surf_glob": os.path.join(SAR_ROOT, "experiments/da_v2/ENS_OL_2019/output/**/SURFACEMODEL/**/LIS_HIST_*.d01.nc"),
            "surf_sample": os.path.join(SAR_ROOT, "experiments/da_v2/ENS_OL_2019/output/2019-01/SURFACEMODEL/201901/LIS_HIST_201901020000.d01.nc"),
            "remap_dir": os.path.join(P1_ROOT, "experiments/NorthMor/routing/runoff_remap_180x120/ENS_OL_2019/SURFACEMODEL"),
            "routing_dir": os.path.join(P1_ROOT, "experiments/NorthMor/routing/output/P3_2019/ENS_OL_2019/ROUTING"),
            "lis_cfg_glob": os.path.join(SAR_ROOT, "experiments/da_v2/ENS_OL_2019/generated/*.config"),
            "term_a": "202001/LIS_HIST_202001010000.d01.nc",
            "term_b": "202001/LIS_HIST_202001020000.d01.nc",
        },
        "DA_nocdf_2019": {
            "surf_glob": os.path.join(SAR_ROOT, "experiments/da_v2/DA_nocdf_2019/output/**/SURFACEMODEL/**/LIS_HIST_*.d01.nc"),
            "surf_sample": os.path.join(SAR_ROOT, "experiments/da_v2/DA_nocdf_2019/output/2019-01/SURFACEMODEL/201901/LIS_HIST_201901020000.d01.nc"),
            "remap_dir": os.path.join(P1_ROOT, "experiments/NorthMor/routing/runoff_remap_180x120/DA_nocdf_2019/SURFACEMODEL"),
            "routing_dir": os.path.join(P1_ROOT, "experiments/NorthMor/routing/output/P3_2019/DA_nocdf_2019/ROUTING"),
            "lis_cfg_glob": os.path.join(SAR_ROOT, "experiments/da_v2/DA_nocdf_2019/generated/*.config"),
            "term_a": "202001/LIS_HIST_202001010000.d01.nc",
            "term_b": "202001/LIS_HIST_202001020000.d01.nc",
        },
        "DA_cdftrain_2019": {
            "surf_glob": os.path.join(SAR_ROOT, "experiments/da_v2/DA_cdftrain_2019/output/**/SURFACEMODEL/**/LIS_HIST_*.d01.nc"),
            "surf_sample": os.path.join(SAR_ROOT, "experiments/da_v2/DA_cdftrain_2019/output/2019-01/SURFACEMODEL/201901/LIS_HIST_201901020000.d01.nc"),
            "remap_dir": os.path.join(P1_ROOT, "experiments/NorthMor/routing/runoff_remap_180x120/DA_cdftrain_2019/SURFACEMODEL"),
            "routing_dir": os.path.join(P1_ROOT, "experiments/NorthMor/routing/output/P3_2019/DA_cdftrain_2019/ROUTING"),
            "lis_cfg_glob": os.path.join(SAR_ROOT, "experiments/da_v2/DA_cdftrain_2019/generated/*.config"),
            "term_a": "202001/LIS_HIST_202001010000.d01.nc",
            "term_b": "202001/LIS_HIST_202001020000.d01.nc",
        },
        "DA_v2_2019": {
            "surf_glob": os.path.join(SAR_ROOT, "experiments/da_v2/DA_v2_2019/output/**/SURFACEMODEL/**/LIS_HIST_*.d01.nc"),
            "surf_sample": os.path.join(SAR_ROOT, "experiments/da_v2/DA_v2_2019/output/2019-01/SURFACEMODEL/201901/LIS_HIST_201901020000.d01.nc"),
            "remap_dir": os.path.join(P1_ROOT, "experiments/NorthMor/routing/runoff_remap_180x120/DA_v2_2019/SURFACEMODEL"),
            "routing_dir": os.path.join(P1_ROOT, "experiments/NorthMor/routing/output/P3_2019/DA_v2_2019/ROUTING"),
            "lis_cfg_glob": os.path.join(SAR_ROOT, "experiments/da_v2/DA_v2_2019/generated/*.config"),
            "term_a": "202001/LIS_HIST_202001010000.d01.nc",
            "term_b": "202001/LIS_HIST_202001020000.d01.nc",
        },
    }

    res = {}
    sample_dates = ["201901020000", "201903150000", "201907150000", "201911150000", "202001010000"]
    for name, cfg in exps.items():
        print(f"  Inspecting {name}...")
        surf_files = sorted(glob.glob(cfg["surf_glob"], recursive=True))
        if not os.path.exists(cfg["surf_sample"]) and surf_files:
            # Find 201901020000
            m = [f for f in surf_files if "201901020000" in f]
            surf_sample = m[0] if m else surf_files[0]
        else:
            surf_sample = cfg["surf_sample"]

        remap_files = sorted(glob.glob(os.path.join(cfg["remap_dir"], "**", "LIS_HIST_*.d01.nc"), recursive=True))
        routing_files = sorted(glob.glob(os.path.join(cfg["routing_dir"], "**", "LIS_HIST_*.d01.nc"), recursive=True))
        remap_sample = os.path.join(cfg["remap_dir"], "201901", "LIS_HIST_201901020000.d01.nc")
        routing_sample = [f for f in routing_files if "201901020000" in f]
        routing_sample = routing_sample[0] if routing_sample else (routing_files[0] if routing_files else "")

        # LIS config lines
        lis_cfgs = sorted(glob.glob(cfg["lis_cfg_glob"]))
        lis_cfg_excerpt = {}
        if lis_cfgs:
            keys = [
                "Number of ensembles per tile", "Output methodology", "Output data format",
                "Output naming style", "Output ensemble", "Surface model output interval",
                "IMERG", "MERRA2", "SMAP", "Data assimilation scaling strategy",
                "Output directory", "Start mode", "Starting year", "Ending year"
            ]
            with open(lis_cfgs[0], "r", errors="ignore") as f:
                for ln in f:
                    for k in keys:
                        if k.lower() in ln.lower() and not ln.strip().startswith("#"):
                            lis_cfg_excerpt.setdefault(k, []).append(ln.strip())

        # Check all 2019 surf files for dims & negative/NaN values on land
        surf_2019 = [f for f in surf_files if any(f"LIS_HIST_2019" in os.path.basename(f) or "LIS_HIST_202001010000" in os.path.basename(f) for _ in [0])]
        dims_seen = set()
        n_neg_qs_land = 0
        n_neg_qsb_land = 0
        n_nan_qs_land = 0
        n_nan_qsb_land = 0
        min_qs_valid = np.inf
        min_qsb_valid = np.inf
        max_qs_valid = -np.inf
        max_qsb_valid = -np.inf
        n_masked_qs_sample = None

        # Check every 15th day + sample_dates across 2019 (fast + thorough)
        # Actually 365 files of ~2MB is < 2 seconds! Let's check ALL surf_2019!
        for idx_f, fp in enumerate(surf_2019):
            with nc.Dataset(fp, "r") as ds:
                qs_v = ds.variables["Qs_tavg"]
                qsb_v = ds.variables["Qsb_tavg"]
                dims_seen.add((tuple(qs_v.dimensions), tuple(qs_v.shape), tuple(qsb_v.dimensions), tuple(qsb_v.shape)))
                qs = qs_v[:]
                qsb = qsb_v[:]
                if idx_f == 0:
                    n_masked_qs_sample = int(np.ma.count_masked(qs)) if np.ma.isMaskedArray(qs) else 0
                qs_comp = qs.compressed() if np.ma.isMaskedArray(qs) else qs.ravel()
                qsb_comp = qsb.compressed() if np.ma.isMaskedArray(qsb) else qsb.ravel()
                n_nan_qs_land += int(np.isnan(qs_comp).sum())
                n_nan_qsb_land += int(np.isnan(qsb_comp).sum())
                qs_fin = qs_comp[~np.isnan(qs_comp)]
                qsb_fin = qsb_comp[~np.isnan(qsb_comp)]
                if len(qs_fin):
                    n_neg_qs_land += int((qs_fin < 0).sum())
                    min_qs_valid = min(min_qs_valid, float(qs_fin.min()))
                    max_qs_valid = max(max_qs_valid, float(qs_fin.max()))
                if len(qsb_fin):
                    n_neg_qsb_land += int((qsb_fin < 0).sum())
                    min_qsb_valid = min(min_qsb_valid, float(qsb_fin.min()))
                    max_qsb_valid = max(max_qsb_valid, float(qsb_fin.max()))

        # Verify numerical reproduction against remapped files for sample_dates
        remap_checks = []
        for sd in sample_dates:
            sf_list = [f for f in surf_files if f"LIS_HIST_{sd}.d01.nc" in os.path.basename(f)]
            rf_list = [f for f in remap_files if f"LIS_HIST_{sd}.d01.nc" in os.path.basename(f)]
            if sf_list and rf_list:
                with nc.Dataset(sf_list[0], "r") as ds_s, nc.Dataset(rf_list[0], "r") as ds_r:
                    qs_s = ds_s["Qs_tavg"][:]
                    qsb_s = ds_s["Qsb_tavg"][:]
                    qs_r = ds_r["Qs_tavg"][:]
                    qsb_r = ds_r["Qsb_tavg"][:]
                    t_s = float(ds_s["time"][0]) if "time" in ds_s.variables else None
                    t_s_u = getattr(ds_s["time"], "units", None) if "time" in ds_s.variables else None
                    t_r = float(ds_r["time"][0]) if "time" in ds_r.variables else None
                    t_r_u = getattr(ds_r["time"], "units", None) if "time" in ds_r.variables else None

                    # Method 1: script logic (mean if ndim==3 & shape[0]>1 else [0], then np.where on MaskedArray!)
                    def _reduce_mean(a):
                        if a.ndim == 3:
                            return np.mean(a, axis=0) if a.shape[0] > 1 else a[0]
                        elif a.ndim == 4:
                            return np.mean(a, axis=(0, 1))
                        return a

                    def _reduce_idx0(a):
                        if a.ndim == 3:
                            return a[0]
                        elif a.ndim == 4:
                            return a[0, 0]
                        return a

                    # Check BOTH masked-array np.where (exact script code) AND filled-with-0
                    qs_m = _reduce_mean(qs_s)
                    qsb_m = _reduce_mean(qsb_s)
                    qs_i0 = _reduce_idx0(qs_s)
                    qsb_i0 = _reduce_idx0(qsb_s)

                    # Exact script expression: np.where((x < 0) | np.isnan(x), 0.0, x).astype(np.float64)
                    # Note: on MaskedArray, np.where returns MaskedArray unless filled! When assigned to nc var, masked cells might become _FillValue or 0!
                    def _stencil_script(x):
                        xc = np.where((x < 0) | np.isnan(x), 0.0, x).astype(np.float64)
                        return (0.25 * (xc[:-1, :-1] + xc[:-1, 1:] + xc[1:, :-1] + xc[1:, 1:])).astype(np.float32)

                    def _stencil_filled0(x):
                        xf = np.ma.filled(x, 0.0) if np.ma.isMaskedArray(x) else x
                        xc = np.where((xf < 0) | np.isnan(xf), 0.0, xf).astype(np.float64)
                        return (0.25 * (xc[:-1, :-1] + xc[:-1, 1:] + xc[1:, :-1] + xc[1:, 1:])).astype(np.float32)

                    qs_r_arr = np.ma.filled(qs_r, -9999.0) if np.ma.isMaskedArray(qs_r) else np.asarray(qs_r)
                    qsb_r_arr = np.ma.filled(qsb_r, -9999.0) if np.ma.isMaskedArray(qsb_r) else np.asarray(qsb_r)
                    qs_r_masked_cnt = int(np.ma.count_masked(qs_r)) if np.ma.isMaskedArray(qs_r) else 0
                    qsb_r_masked_cnt = int(np.ma.count_masked(qsb_r)) if np.ma.isMaskedArray(qsb_r) else 0

                    # Compare with raw unmasked nc read (set_auto_mask(False))
                    ds_r.set_auto_mask(False)
                    qs_r_raw = ds_r["Qs_tavg"][:]
                    qsb_r_raw = ds_r["Qsb_tavg"][:]

                    ds_s.set_auto_mask(False)
                    qs_s_raw = ds_s["Qs_tavg"][:]
                    qsb_s_raw = ds_s["Qsb_tavg"][:]
                    qs_m_raw = _reduce_mean(qs_s_raw)
                    qsb_m_raw = _reduce_mean(qsb_s_raw)
                    qs_i0_raw = _reduce_idx0(qs_s_raw)
                    qsb_i0_raw = _reduce_idx0(qsb_s_raw)

                    st_m_filled0 = _stencil_filled0(qs_m)
                    st_i0_filled0 = _stencil_filled0(qs_i0)
                    st_qsb_m_filled0 = _stencil_filled0(qsb_m)
                    st_qsb_i0_filled0 = _stencil_filled0(qsb_i0)

                    # Also simulate exact netCDF4 write of MaskedArray: masked -> fill_value (-9999.0)
                    st_m_script = _stencil_script(qs_m)
                    st_m_script_raw = np.ma.filled(st_m_script, -9999.0) if np.ma.isMaskedArray(st_m_script) else st_m_script
                    st_qsb_m_script = _stencil_script(qsb_m)
                    st_qsb_m_script_raw = np.ma.filled(st_qsb_m_script, -9999.0) if np.ma.isMaskedArray(st_qsb_m_script) else st_qsb_m_script

                    remap_checks.append({
                        "date": sd,
                        "surf_shape_qs": list(qs_s.shape),
                        "remap_shape_qs": list(qs_r.shape),
                        "surf_time": [t_s, t_s_u],
                        "remap_time": [t_r, t_r_u],
                        "remap_qs_masked_cnt": qs_r_masked_cnt,
                        "remap_qsb_masked_cnt": qsb_r_masked_cnt,
                        "remap_qs_eq_m9999": int((qs_r_raw == -9999.0).sum()),
                        "remap_qsb_eq_m9999": int((qsb_r_raw == -9999.0).sum()),
                        "remap_qs_lt0_excl_fill": int(((qs_r_raw < 0) & (qs_r_raw != -9999.0)).sum()),
                        "remap_qsb_lt0_excl_fill": int(((qsb_r_raw < 0) & (qsb_r_raw != -9999.0)).sum()),
                        "remap_qs_nan": int(np.isnan(qs_r_raw).sum()),
                        "remap_qsb_nan": int(np.isnan(qsb_r_raw).sum()),
                        "max_diff_qs_vs_mean_filled0": float(np.max(np.abs(qs_r_raw - st_m_filled0))),
                        "max_diff_qs_vs_idx0_filled0": float(np.max(np.abs(qs_r_raw - st_i0_filled0))),
                        "max_diff_qs_vs_mean_script_masked": float(np.max(np.abs(qs_r_raw - st_m_script_raw))),
                        "max_diff_qsb_vs_mean_filled0": float(np.max(np.abs(qsb_r_raw - st_qsb_m_filled0))),
                        "max_diff_qsb_vs_idx0_filled0": float(np.max(np.abs(qsb_r_raw - st_qsb_i0_filled0))),
                        "max_diff_qsb_vs_mean_script_masked": float(np.max(np.abs(qsb_r_raw - st_qsb_m_script_raw))),
                        "diff_mean_vs_idx0_surf_qs": float(np.max(np.abs(np.ma.filled(qs_m, 0.0) - np.ma.filled(qs_i0, 0.0)))),
                        "diff_mean_vs_idx0_surf_qsb": float(np.max(np.abs(np.ma.filled(qsb_m, 0.0) - np.ma.filled(qsb_i0, 0.0)))),
                    })

        # Terminal boundary file check
        ta = os.path.join(cfg["remap_dir"], cfg["term_a"])
        tb = os.path.join(cfg["remap_dir"], cfg["term_b"])
        term_info = {
            "term_a_path": ta,
            "term_a_exists": os.path.exists(ta),
            "term_b_path": tb,
            "term_b_exists": os.path.exists(tb),
            "identical_sha256": (sha256_file(ta) == sha256_file(tb)) if (os.path.exists(ta) and os.path.exists(tb)) else None,
        }

        res[name] = {
            "n_surf_files_total": len(surf_files),
            "n_surf_files_2019": len(surf_2019),
            "surf_first": os.path.basename(surf_files[0]) if surf_files else None,
            "surf_last": os.path.basename(surf_files[-1]) if surf_files else None,
            "n_remap_files": len(remap_files),
            "remap_first": os.path.basename(remap_files[0]) if remap_files else None,
            "remap_last": os.path.basename(remap_files[-1]) if remap_files else None,
            "n_routing_files": len(routing_files),
            "routing_first": os.path.basename(routing_files[0]) if routing_files else None,
            "routing_last": os.path.basename(routing_files[-1]) if routing_files else None,
            "surf_dims_seen_2019": [list(map(list, d)) for d in sorted(dims_seen)],
            "surf_2019_stats": {
                "n_masked_qs_sample": n_masked_qs_sample,
                "n_neg_qs_land": n_neg_qs_land,
                "n_neg_qsb_land": n_neg_qsb_land,
                "n_nan_qs_land": n_nan_qs_land,
                "n_nan_qsb_land": n_nan_qsb_land,
                "min_qs_valid": min_qs_valid,
                "max_qs_valid": max_qs_valid,
                "min_qsb_valid": min_qsb_valid,
                "max_qsb_valid": max_qsb_valid,
            },
            "lis_cfg_path": lis_cfgs[0] if lis_cfgs else None,
            "lis_cfg_excerpt": lis_cfg_excerpt,
            "surf_sample_path": surf_sample,
            "surf_sample_ncdump_h": run_ncdump_h(surf_sample),
            "remap_sample_path": remap_sample,
            "remap_sample_ncdump_h": run_ncdump_h(remap_sample),
            "routing_sample_path": routing_sample,
            "routing_sample_ncdump_h": run_ncdump_h(routing_sample) if routing_sample else None,
            "remap_checks": remap_checks,
            "terminal_file": term_info,
        }
    return res


def audit_section_b():
    print("=== SECTION B: MSWEP, SMAP, IMERG, GLEAM metadata ===")
    out = {}

    # 1. MSWEP
    mswep_src = "/srv/lustre01/project/climat-um6p-st-iwri-7ksifkvwkuy/shared/TEAM/data/mswep/all_Mor/mswep_1979_2020.nc"
    mswep_dir = "/srv/lustre01/project/climat-um6p-st-iwri-7ksifkvwkuy/shared/TEAM/data/mswep"
    mswep_siblings = sorted(glob.glob(os.path.join(mswep_dir, "**", "*"), recursive=True))[:50]
    m_info = inspect_nc_summary(mswep_src)
    m_info["ncdump_h"] = run_ncdump_h(mswep_src)
    m_info["siblings"] = mswep_siblings
    if os.path.exists(mswep_src):
        with nc.Dataset(mswep_src, "r") as ds:
            lat = ds["lat"][:]
            lon = ds["lon"][:]
            t = ds["time"][:]
            t_units = getattr(ds["time"], "units", "")
            t_cal = getattr(ds["time"], "calendar", "standard")
            try:
                dates = nc.num2date(t[:5], units=t_units, calendar=t_cal)
                dates_end = nc.num2date(t[-5:], units=t_units, calendar=t_cal)
                first_dates = [str(d) for d in dates]
                last_dates = [str(d) for d in dates_end]
            except Exception as e:
                first_dates = [str(e)]
                last_dates = []
            dt = np.diff(t)
            m_info["spatial_check"] = {
                "lat_min": float(np.min(lat)), "lat_max": float(np.max(lat)), "lat_len": int(len(lat)),
                "dlat_unique": [float(x) for x in np.unique(np.round(np.diff(lat), 6))],
                "lon_min": float(np.min(lon)), "lon_max": float(np.max(lon)), "lon_len": int(len(lon)),
                "dlon_unique": [float(x) for x in np.unique(np.round(np.diff(lon), 6))],
                "time_len": int(len(t)),
                "time_first5": [float(x) for x in t[:5]],
                "time_last5": [float(x) for x in t[-5:]],
                "first_dates": first_dates,
                "last_dates": last_dates,
                "dt_unique": [float(x) for x in np.unique(dt)],
            }
    out["MSWEP_source"] = m_info
    mswep_regrid = os.path.join(SAR_ROOT, "data/interim/mswep/mswep_northmor_2019.nc")
    out["MSWEP_regridded_2019"] = {
        "summary": inspect_nc_summary(mswep_regrid),
        "ncdump_h": run_ncdump_h(mswep_regrid),
    }

    # 2. SMAP raw HDF5
    smap_dir = os.path.join(P1_ROOT, "data/observations/SMAP_SPL3SMP_E/raw")
    smap_files = sorted(glob.glob(os.path.join(smap_dir, "SMAP_L3_SM_P_E_*.h5")))
    smap_meta = {
        "raw_dir": smap_dir,
        "n_files": len(smap_files),
        "first_file": os.path.basename(smap_files[0]) if smap_files else None,
        "last_file": os.path.basename(smap_files[-1]) if smap_files else None,
        "unique_crids": sorted(set("_".join(os.path.basename(f).split("_")[6:]) for f in smap_files)),
        "samples": {},
    }
    for y_tag in ["20160101", "20190715", "20201231"]:
        cand = [f for f in smap_files if y_tag in os.path.basename(f)]
        if cand:
            fp = cand[0]
            s_d = {"path": fp, "root_attrs": {}, "metadata_groups": {}, "var_attrs_am": {}}
            with h5py.File(fp, "r") as hf:
                s_d["root_attrs"] = {k: str(v) for k, v in hf.attrs.items()}
                if "Metadata" in hf:
                    for gk in hf["Metadata"].keys():
                        g = hf["Metadata"][gk]
                        if isinstance(g, h5py.Group):
                            s_d["metadata_groups"][gk] = {k: str(v) for k, v in g.attrs.items()}
                if "Soil_Moisture_Retrieval_Data_AM" in hf:
                    g_am = hf["Soil_Moisture_Retrieval_Data_AM"]
                    for vn in ["soil_moisture", "vegetation_opacity", "vegetation_water_content",
                               "roughness_coefficient", "static_water_body_fraction",
                               "surface_temperature", "surface_flag", "retrieval_qual_flag"]:
                        if vn in g_am:
                            ds_v = g_am[vn]
                            s_d["var_attrs_am"][vn] = {
                                "shape": list(ds_v.shape),
                                "dtype": str(ds_v.dtype),
                                "attrs": {k: str(v) for k, v in ds_v.attrs.items()},
                            }
            smap_meta["samples"][y_tag] = s_d
    out["SMAP_raw"] = smap_meta
    smap_interim = os.path.join(SAR_ROOT, "data/interim/smap/smap_northmor_2019.nc")
    out["SMAP_interim_2019_ncdump_h"] = run_ncdump_h(smap_interim)

    # 3. IMERG raw HDF5 + daily interim
    imerg_dir = os.path.join(P1_ROOT, "data/forcing/IMERG/raw")
    imerg_samples = sorted(glob.glob(os.path.join(imerg_dir, "201901", "3B-HHR*.HDF5")))[:2]
    imerg_2016 = sorted(glob.glob(os.path.join(imerg_dir, "201601", "3B-HHR*.HDF5")))[:1]
    imerg_2020 = sorted(glob.glob(os.path.join(imerg_dir, "202012", "3B-HHR*.HDF5")))[-1:]
    imerg_info = {"raw_dir": imerg_dir, "samples": []}
    for fp in imerg_2016 + imerg_samples + imerg_2020:
        d = {"path": fp, "root_attrs": {}, "grid_attrs": {}, "precip_attrs": {}}
        with h5py.File(fp, "r") as hf:
            d["root_attrs"] = {k: str(v) for k, v in hf.attrs.items()}
            if "Grid" in hf:
                g = hf["Grid"]
                d["grid_attrs"] = {k: str(v) for k, v in g.attrs.items()}
                for vn in ["precipitation", "lat", "lon", "time"]:
                    if vn in g:
                        v = g[vn]
                        d["precip_attrs"][vn] = {
                            "shape": list(v.shape), "dtype": str(v.dtype),
                            "attrs": {k: str(val) for k, val in v.attrs.items()},
                        }
                        if vn in ("lat", "lon"):
                            arr = v[:]
                            d["precip_attrs"][vn]["d_unique"] = [float(x) for x in np.unique(np.round(np.diff(arr), 6))]
        imerg_info["samples"].append(d)
    out["IMERG_raw"] = imerg_info
    imerg_daily = os.path.join(SAR_ROOT, "data/interim/noahmp/forcing/precipitation/precipitation_2019.nc")
    out["IMERG_interim_2019_ncdump_h"] = run_ncdump_h(imerg_daily)

    # 4. GLEAM raw + reference
    gleam_raw_dir = os.path.join(P1_ROOT, "data/validation/evapotranspiration/GLEAM/raw")
    gleam_raw_files = sorted(glob.glob(os.path.join(gleam_raw_dir, "*")))
    gleam_2019 = [f for f in gleam_raw_files if "2019" in os.path.basename(f) and os.path.basename(f).startswith("E_")]
    gleam_ref_dir = os.path.join(XAI_ROOT, "data/processed/value/gleam/reference")
    gleam_ref_files = sorted(glob.glob(os.path.join(gleam_ref_dir, "*")))
    out["GLEAM"] = {
        "raw_dir": gleam_raw_dir,
        "raw_files": [os.path.basename(f) for f in gleam_raw_files],
        "raw_2019_sample": gleam_2019[0] if gleam_2019 else None,
        "raw_2019_ncdump_h": run_ncdump_h(gleam_2019[0]) if gleam_2019 else None,
        "raw_2019_summary": inspect_nc_summary(gleam_2019[0]) if gleam_2019 else None,
        "ref_dir": gleam_ref_dir,
        "ref_files": [os.path.basename(f) for f in gleam_ref_files],
        "ref_2019_ncdump_h": run_ncdump_h(gleam_ref_files[0]) if gleam_ref_files else None,
    }
    if gleam_2019:
        with nc.Dataset(gleam_2019[0], "r") as ds:
            lat = ds["lat"][:]
            lon = ds["lon"][:]
            t = ds["time"][:]
            out["GLEAM"]["raw_2019_grid"] = {
                "lat_len": int(len(lat)), "dlat": [float(x) for x in np.unique(np.round(np.diff(lat), 6))],
                "lon_len": int(len(lon)), "dlon": [float(x) for x in np.unique(np.round(np.diff(lon), 6))],
                "time_len": int(len(t)), "dt": [float(x) for x in np.unique(np.diff(t))],
            }

    # 5. Also inspect static & OL interim NetCDFs for Section D exact units/attrs
    extra_nc = {
        "elevation": os.path.join(SAR_ROOT, "data/raw_copied/elevation.nc"),
        "soil_texture": os.path.join(SAR_ROOT, "data/raw_copied/soil_texture_fraction.nc"),
        "land_cover": os.path.join(SAR_ROOT, "data/raw_copied/land_cover_fraction.nc"),
        "lis_input": os.path.join(P1_ROOT, "data/lis_input/lis_input_NorthMor_5km.nc"),
        "static_predictors": os.path.join(SAR_ROOT, "data/interim/static/static_predictors.nc"),
        "et_2019": os.path.join(SAR_ROOT, "data/interim/noahmp/opl/et/et_2019.nc"),
        "surface_runoff_2019": os.path.join(SAR_ROOT, "data/interim/noahmp/opl/surface_runoff/surface_runoff_2019.nc"),
        "baseflow_2019": os.path.join(SAR_ROOT, "data/interim/noahmp/opl/baseflow/baseflow_2019.nc"),
        "ssm_2019": os.path.join(SAR_ROOT, "data/interim/noahmp/opl/ssm/ssm_2019.nc"),
        "rzsm_2019": os.path.join(SAR_ROOT, "data/interim/noahmp/opl/rzsm/rzsm_2019.nc"),
        "lai_2019": os.path.join(SAR_ROOT, "data/interim/noahmp/opl/lai/lai_2019.nc"),
    }
    out["AUX_NC_HEADERS"] = {k: run_ncdump_h(p) for k, p in extra_nc.items() if os.path.exists(p)}
    gmia_asc = os.path.join(P1_ROOT, "data/land_params/GMIA/gmia_v5_aei_pct.asc")
    if os.path.exists(gmia_asc):
        with open(gmia_asc, "r") as f:
            out["GMIA_header"] = [f.readline().strip() for _ in range(6)]

    return out


def audit_section_c():
    print("=== SECTION C: Wilting diagnostic denominators (F5) ===")
    static_file = os.path.join(SAR_ROOT, "data/interim/static/static_predictors.nc")
    with nc.Dataset(static_file, "r") as ds:
        soil_wlt = ds["soil_wlt"][:]
        landmask = ds["landmask"][:]
    n_lon = soil_wlt.shape[1]

    dfs = []
    for y in [2016, 2017, 2018, 2019, 2020]:
        pq = os.path.join(SAR_ROOT, f"data/processed/modeling_table/sar_modeling_table_{y}.parquet")
        df_y = pd.read_parquet(pq, columns=[
            "date", "year", "month", "pass", "pixel_id", "split",
            "qc_lis_combined", "qc_lis_wilt_limit", "smap_sm", "ssm_ol_daily"
        ])
        dfs.append(df_y)
    df_all = pd.concat(dfs, ignore_index=True)

    r_idx = df_all["pixel_id"].values // n_lon
    c_idx = df_all["pixel_id"].values % n_lon
    wlt_thresh = soil_wlt[r_idx, c_idx] + 0.02

    df_all["ol_under_wlt"] = (df_all["ssm_ol_daily"].values < wlt_thresh).astype(int)
    df_all["smap_under_wlt"] = (df_all["smap_sm"].values < wlt_thresh).astype(int)

    # Check July exact values vs F5_wilt_diagnostic_monthly.csv
    df_f5 = pd.read_csv(os.path.join(SAR_ROOT, "figures/descriptive/F5_wilt_diagnostic_monthly.csv"))
    f5_jul = df_f5[df_f5["month"] == 7].iloc[0]

    jul = df_all[df_all["month"] == 7]
    ol_jul_pct = float(jul["ol_under_wlt"].mean() * 100.0)
    smap_jul_pct = float(jul["smap_under_wlt"].mean() * 100.0)
    diff_ol = abs(ol_jul_pct - float(f5_jul["ol_pct_under_wlt"]))
    diff_smap = abs(smap_jul_pct - float(f5_jul["smap_pct_under_wlt"]))

    # Also compute alternative denominators for contrast (mean of pixel spatial fractions, unique pixel-days, etc.)
    px_frac_ol = float(jul.groupby("pixel_id")["ol_under_wlt"].mean().mean() * 100.0)
    px_frac_smap = float(jul.groupby("pixel_id")["smap_under_wlt"].mean().mean() * 100.0)
    day_frac_ol = float(jul.groupby("date")["ol_under_wlt"].mean().mean() * 100.0)
    day_frac_smap = float(jul.groupby("date")["smap_under_wlt"].mean().mean() * 100.0)

    n_unique_pix_day_jul = int(jul.groupby(["date", "pixel_id"]).ngroups)
    n_am_jul = int((jul["pass"] == "AM").sum())
    n_pm_jul = int((jul["pass"] == "PM").sum())
    per_year_jul = {}
    for y, g in jul.groupby("year"):
        per_year_jul[int(y)] = {
            "n_rows": int(len(g)),
            "n_am": int((g["pass"] == "AM").sum()),
            "n_pm": int((g["pass"] == "PM").sum()),
            "n_ol_under": int(g["ol_under_wlt"].sum()),
            "n_smap_under": int(g["smap_under_wlt"].sum()),
            "ol_pct": float(g["ol_under_wlt"].mean() * 100.0),
            "smap_pct": float(g["smap_under_wlt"].mean() * 100.0),
            "n_unique_dates": int(g["date"].nunique()),
            "n_unique_pixels": int(g["pixel_id"].nunique()),
        }

    # Check if qc_lis_wilt_limit == smap_under_wlt
    qc_wilt_diff = int((jul["qc_lis_wilt_limit"].astype(int) != jul["smap_under_wlt"]).sum())
    # Check AM vs PM separate rates in July
    am_jul = jul[jul["pass"] == "AM"]
    pm_jul = jul[jul["pass"] == "PM"]
    # Check warmup rows in all months (Jan 1-7 2016)
    n_warmup_all = int((df_all["split"] == "warmup").sum())
    n_warmup_jul = int((jul["split"] == "warmup").sum())

    # Full monthly counts
    monthly_summary = []
    for m, g in df_all.groupby("month"):
        monthly_summary.append({
            "month": int(m),
            "n_rows": int(len(g)),
            "n_am": int((g["pass"] == "AM").sum()),
            "n_pm": int((g["pass"] == "PM").sum()),
            "n_ol_under": int(g["ol_under_wlt"].sum()),
            "n_smap_under": int(g["smap_under_wlt"].sum()),
            "ol_pct": float(g["ol_under_wlt"].mean() * 100.0),
            "smap_pct": float(g["smap_under_wlt"].mean() * 100.0),
        })

    return {
        "total_rows_2016_2020": int(len(df_all)),
        "n_land_pixels_domain": int((landmask == 1).sum()),
        "n_warmup_rows_in_df_all": n_warmup_all,
        "july": {
            "csv_ol_pct": float(f5_jul["ol_pct_under_wlt"]),
            "recomputed_ol_pct": ol_jul_pct,
            "abs_diff_ol": diff_ol,
            "csv_smap_pct": float(f5_jul["smap_pct_under_wlt"]),
            "recomputed_smap_pct": smap_jul_pct,
            "abs_diff_smap": diff_smap,
            "denominator_n_rows_pixel_day_pass": int(len(jul)),
            "numerator_ol_under_wlt": int(jul["ol_under_wlt"].sum()),
            "numerator_smap_under_wlt": int(jul["smap_under_wlt"].sum()),
            "n_am_rows": n_am_jul,
            "n_pm_rows": n_pm_jul,
            "n_unique_pixel_day_pairs": n_unique_pix_day_jul,
            "n_unique_pixels": int(jul["pixel_id"].nunique()),
            "n_unique_dates": int(jul["date"].nunique()),
            "n_possible_land_pixel_days_5x31": int((landmask == 1).sum()) * 31 * 5,
            "n_nan_smap_sm": int(jul["smap_sm"].isna().sum()),
            "n_nan_ssm_ol_daily": int(jul["ssm_ol_daily"].isna().sum()),
            "n_qc_lis_combined_true_in_jul": int(jul["qc_lis_combined"].sum()),
            "n_qc_wilt_limit_diff_from_smap_under": qc_wilt_diff,
            "n_warmup_in_jul": n_warmup_jul,
            "ol_pct_am_only": float(am_jul["ol_under_wlt"].mean() * 100.0),
            "ol_pct_pm_only": float(pm_jul["ol_under_wlt"].mean() * 100.0),
            "smap_pct_am_only": float(am_jul["smap_under_wlt"].mean() * 100.0),
            "smap_pct_pm_only": float(pm_jul["smap_under_wlt"].mean() * 100.0),
            "contrast_mean_of_pixel_fractions_ol": px_frac_ol,
            "contrast_mean_of_pixel_fractions_smap": px_frac_smap,
            "contrast_mean_of_daily_spatial_fractions_ol": day_frac_ol,
            "contrast_mean_of_daily_spatial_fractions_smap": day_frac_smap,
            "per_year": per_year_jul,
        },
        "monthly_summary": monthly_summary,
    }


def audit_section_d():
    print("=== SECTION D: Exact 66 predictors verification against LightGBM booster ===")
    cols_removable = [
        'elevation', 'slope_deg', 'slopetype',
        'texture_frac_1', 'texture_frac_2', 'texture_frac_3', 'texture_frac_4',
        'texture_frac_5', 'texture_frac_6', 'texture_frac_7', 'texture_frac_8',
        'texture_frac_9', 'texture_frac_10', 'texture_frac_11', 'texture_frac_12',
        'texture_frac_13', 'texture_frac_14', 'texture_frac_15', 'texture_frac_16',
        'landcover_frac_1', 'landcover_frac_2', 'landcover_frac_3', 'landcover_frac_4',
        'landcover_frac_5', 'landcover_frac_6', 'landcover_frac_7', 'landcover_frac_8',
        'landcover_frac_9', 'landcover_frac_10', 'landcover_frac_11', 'landcover_frac_12',
        'landcover_frac_13', 'landcover_frac_14', 'landcover_frac_15', 'landcover_frac_16',
        'landcover_frac_17', 'landcover_frac_18', 'landcover_frac_19', 'landcover_frac_20',
        'static_water_body_fraction', 'surface_flag',
        'surface_temperature', 'roughness_coefficient', 'roughness_is_nan',
        'vegetation_opacity', 'vegetation_water_content', 'pass_is_pm'
    ]
    cols_retained = [
        'irrigfrac_gmia', 'delta_precip_imerg_mswep', 'precip_mswep',
        'precip_1d_sum', 'precip_3d_sum', 'precip_7d_sum', 'days_since_rain_gt_1mm'
    ]
    cols_context_rep = [
        'doy_sin', 'doy_cos', 'ssm_lag1', 'ssm_rel_wilt_ref_lag1'
    ]
    cols_context_proc = [
        'sm_layer2_lag1', 'sm_layer3_lag1', 'sm_layer4_lag1',
        'rzsm_lag1', 'et_lag1', 'surface_runoff_lag1', 'baseflow_lag1', 'lai_lag1'
    ]
    feature_cols = cols_removable + cols_retained + cols_context_rep + cols_context_proc
    nostate_cols = cols_removable + cols_retained + ['doy_sin', 'doy_cos']

    model_path = os.path.join(SAR_ROOT, "data/interim/lgb_model_2016_2018.txt")
    model_ns_path = os.path.join(SAR_ROOT, "data/interim/lgb_model_ml_nostate_2016_2018.txt")
    bst = lgb.Booster(model_file=model_path)
    bst_ns = lgb.Booster(model_file=model_ns_path)

    # Parse feature_infos line from booster txt
    feat_infos_raw = []
    with open(model_path, "r") as f:
        for ln in f:
            if ln.startswith("feature_infos="):
                feat_infos_raw = ln.strip().split("=", 1)[1].split(" ")
                break

    split_imp = bst.feature_importance(importance_type="split")
    gain_imp = bst.feature_importance(importance_type="gain")

    # Reconstruct exact training matrix from scripts/10_train_phase2c_lightgbm.py
    meta_cols = ['pixel_id', 'month', 'target_d', 'spatial_block_id', 'spatial_fold',
                 'qc_lis_rain', 'qc_lis_frozen', 'qc_lis_forest', 'qc_lis_snow',
                 'qc_lis_high_veg', 'qc_lis_sat_limit', 'qc_lis_vwc_gt_5', 'smap_sm']
    load_cols = list(set(feature_cols + meta_cols))
    dfs = []
    nan_all_years = {c: 0 for c in feature_cols}
    total_rows_all_years = 0
    for year in [2016, 2017, 2018, 2019, 2020]:
        pq = os.path.join(SAR_ROOT, f"data/processed/modeling_table/sar_modeling_table_{year}.parquet")
        df_y = pd.read_parquet(pq, columns=load_cols)
        total_rows_all_years += len(df_y)
        for c in feature_cols:
            nan_all_years[c] += int(df_y[c].isna().sum())
        if year in [2016, 2017, 2018]:
            qc_nw = (
                (df_y['qc_lis_rain'] == 0) &
                (df_y['qc_lis_frozen'] == 0) &
                (df_y['qc_lis_forest'] == 0) &
                (df_y['qc_lis_snow'] == 0) &
                (df_y['qc_lis_high_veg'] == 0) &
                (df_y['qc_lis_sat_limit'] == 0) &
                (df_y['qc_lis_vwc_gt_5'] == 0) &
                (~df_y['target_d'].isna()) &
                (~df_y['smap_sm'].isna())
            )
            dfs.append(df_y.loc[qc_nw, ['pixel_id', 'target_d'] + feature_cols].copy())

    full_train = pd.concat(dfs, ignore_index=True)
    full_train['rand_sort'] = np.random.RandomState(42).rand(len(full_train))
    train_sampled = (
        full_train.sort_values(['pixel_id', 'rand_sort'])
        .groupby('pixel_id')
        .head(100)
        .drop(columns=['rand_sort'])
        .sample(frac=1.0, random_state=42)
        .reset_index(drop=True)
    )
    X_tr = train_sampled[feature_cols].values.astype(np.float32)

    features_audit = []
    all_ranges_match = True
    for j, col in enumerate(feature_cols):
        vals = X_tr[:, j]
        n_nan_tr = int(np.isnan(vals).sum())
        fin = vals[~np.isnan(vals)]
        vmin = float(fin.min()) if len(fin) else None
        vmax = float(fin.max()) if len(fin) else None
        fi_str = feat_infos_raw[j] if j < len(feat_infos_raw) else ""
        if fi_str == "none":
            # Constant feature (vmin == vmax)
            match = (vmin == vmax)
        else:
            p_lo, p_hi = fi_str.strip("[]").split(":")
            match = (abs(float(p_lo) - vmin) <= 1e-5 * max(1.0, abs(vmin))) and (abs(float(p_hi) - vmax) <= 1e-5 * max(1.0, abs(vmax)))
        if not match:
            all_ranges_match = False

        grp = (
            "removable" if col in cols_removable else
            "retained" if col in cols_retained else
            "context_representation" if col in cols_context_rep else
            "context_process"
        )
        features_audit.append({
            "booster_idx": j,
            "booster_name": bst.feature_name()[j],
            "feature_name": col,
            "group": grp,
            "in_v2_correction": grp in ("removable", "context_representation"),
            "in_ml_nostate": col in nostate_cols,
            "booster_feature_info": fi_str,
            "train_min": vmin,
            "train_max": vmax,
            "range_matches_booster": match,
            "train_nan_count": n_nan_tr,
            "all_2016_2020_nan_count": nan_all_years[col],
            "booster_splits": int(split_imp[j]),
            "booster_gain": float(gain_imp[j]),
        })

    return {
        "n_features_main": int(bst.num_feature()),
        "n_trees_main": int(bst.num_trees()),
        "n_features_ml_nostate": int(bst_ns.num_feature()),
        "n_trees_ml_nostate": int(bst_ns.num_trees()),
        "n_train_rows_reconstructed": int(len(train_sampled)),
        "all_66_feature_ranges_match_booster": all_ranges_match,
        "total_rows_2016_2020": total_rows_all_years,
        "features": features_audit,
    }


def audit_section_e():
    print("=== SECTION E: Hydrometric data audit ===")
    clean_dir = os.path.join(P1_ROOT, "data/streamflow_clean")
    st = pd.read_csv(os.path.join(clean_dir, "stations.csv"))
    daily = pd.read_csv(os.path.join(clean_dir, "obs_daily.csv"))
    monthly = pd.read_csv(os.path.join(clean_dir, "obs_monthly.csv"))

    daily_stats = {}
    for sid, g in daily.groupby("station_id"):
        g_valid = g.dropna(subset=["q_m3s"])
        g2019 = g[g["date"].str.startswith("2019")]
        daily_stats[sid] = {
            "n_rows": int(len(g)),
            "n_valid": int(len(g_valid)),
            "date_min": str(g["date"].min()),
            "date_max": str(g["date"].max()),
            "n_2019_valid": int(g2019["q_m3s"].notna().sum()),
            "n_2019_zero": int((g2019["q_m3s"] == 0).sum()),
            "q_min": float(g_valid["q_m3s"].min()) if len(g_valid) else None,
            "q_max": float(g_valid["q_m3s"].max()) if len(g_valid) else None,
        }

    monthly_stats = {}
    for sid, g in monthly.groupby("station_id"):
        g_valid = g.dropna(subset=["q_m3s"])
        g2019 = g[g["annee"] == 2019]
        ym = g["annee"].astype(str) + "-" + g["mois"].astype(int).astype(str).str.zfill(2)
        monthly_stats[sid] = {
            "n_rows": int(len(g)),
            "n_valid": int(len(g_valid)),
            "ym_min": str(ym.min()),
            "ym_max": str(ym.max()),
            "n_2019_valid": int(g2019["q_m3s"].notna().sum()),
        }

    # Check raw Excel files properties if openpyxl/xlrd installed
    raw_dir = os.path.join(P1_ROOT, "data/streamflow_data")
    raw_files = sorted(glob.glob(os.path.join(raw_dir, "*")))
    raw_headers = {}
    for fp in raw_files:
        bn = os.path.basename(fp)
        if bn.endswith(".xlsx"):
            try:
                import openpyxl
                wb = openpyxl.load_workbook(fp, read_only=True, data_only=True)
                props = {
                    "creator": str(wb.properties.creator),
                    "title": str(wb.properties.title),
                    "subject": str(wb.properties.subject),
                    "description": str(wb.properties.description),
                    "sheets": wb.sheetnames,
                }
                wb.close()
                raw_headers[bn] = props
            except Exception as e:
                raw_headers[bn] = {"error": str(e)}
        elif bn.endswith(".xls"):
            try:
                import xlrd
                wb = xlrd.open_workbook(fp)
                sh = wb.sheet_by_index(0)
                top_rows = [sh.row_values(r)[:8] for r in range(min(8, sh.nrows))]
                raw_headers[bn] = {"sheets": wb.sheet_names(), "top_rows": top_rows}
            except Exception as e:
                raw_headers[bn] = {"error": str(e)}

    return {
        "stations_columns": list(st.columns),
        "obs_daily_columns": list(daily.columns),
        "obs_monthly_columns": list(monthly.columns),
        "daily_stats": daily_stats,
        "monthly_stats": monthly_stats,
        "raw_files": [os.path.basename(f) for f in raw_files],
        "raw_excel_meta": raw_headers,
    }


def main():
    t0 = datetime.datetime.now()
    result = {
        "timestamp": t0.isoformat(),
        "section_a": audit_section_a(),
        "section_b": audit_section_b(),
        "section_c": audit_section_c(),
        "section_d": audit_section_d(),
        "section_e": audit_section_e(),
    }
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, default=str)

    # Also write concise human-readable text digest
    lines = [f"P3 Final Audit Raw Digest ({t0.isoformat()})", ""]
    lines.append("=== SECTION A SUMMARY ===")
    for k, v in result["section_a"].items():
        lines.append(f"\n--- {k} ---")
        lines.append(f"  surf files: {v['n_surf_files_total']} (2019: {v['n_surf_files_2019']}), first={v['surf_first']}, last={v['surf_last']}")
        lines.append(f"  surf dims seen 2019: {v['surf_dims_seen_2019']}")
        lines.append(f"  surf 2019 stats: {v['surf_2019_stats']}")
        lines.append(f"  remap files: {v['n_remap_files']}, first={v['remap_first']}, last={v['remap_last']}")
        lines.append(f"  routing files: {v['n_routing_files']}, first={v['routing_first']}, last={v['routing_last']}")
        lines.append(f"  terminal file: {v['terminal_file']}")
        lines.append(f"  remap checks (first 2): {v['remap_checks'][:2]}")
        lines.append(f"  lis cfg excerpt: {v['lis_cfg_excerpt']}")

    lines.append("\n=== SECTION C SUMMARY ===")
    lines.append(json.dumps(result["section_c"]["july"], indent=2))

    lines.append("\n=== SECTION D SUMMARY ===")
    lines.append(f"main: {result['section_d']['n_features_main']} features, {result['section_d']['n_trees_main']} trees")
    lines.append(f"ml_nostate: {result['section_d']['n_features_ml_nostate']} features, {result['section_d']['n_trees_ml_nostate']} trees")
    lines.append(f"all_66_feature_ranges_match_booster: {result['section_d']['all_66_feature_ranges_match_booster']}")
    mismatches = [x for x in result["section_d"]["features"] if not x["range_matches_booster"]]
    lines.append(f"mismatches: {mismatches}")

    with open(OUT_TXT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print(f"Audit complete in {(datetime.datetime.now()-t0).total_seconds():.1f}s -> {OUT_JSON}")


if __name__ == "__main__":
    main()
