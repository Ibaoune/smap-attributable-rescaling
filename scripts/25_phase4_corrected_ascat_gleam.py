#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/25_phase4_corrected_ascat_gleam.py

Bloc 3 (pré-enregistré dans docs/decisions.md, commit a3fe4a8 — post hoc, non décisionnel ;
ne modifie pas les verdicts ni les fichiers committés de la Décision 16) :

- 3a : ASCAT SWI T=20 sur jours strictement appariés (par date explicite YYYY-MM-DD),
       pour OL_p1, ENS_OL_2019, DA_nocdf, DA_cdftrain et DA_v2, par saison (DJF, MAM, JJA, SON)
       et en annuel (Annuel_2019), sur le masque naturel non irrigué (land_mask & GMIA == 0).
       Assertion (< 1e-6) contre reports/phase4_ascat_check.csv (median_r_paired_days_diagnostic).
       Audit complet des fichiers bruts ASCAT (V4.0.1 / V3.1.1 : SWI_020, QFLAG_020, SSF,
       valeurs de remplissage, couverture brute vs cache rééchantillonné).

- 3b : GLEAM sur sa grille native 0.1° (GLEAM v4.3a, vérifié bit-à-bit contre E_2019_GLEAM_v4.3a.nc).
       Agrégation conservatrice pondérée par aire sphérique de Evap_tavg Noah-MP (0.05°)
       vers les mailles GLEAM natives (0.1°), appariement par date explicite YYYY-MM-DD,
       pour OL_p1, ENS_OL_2019, DA_nocdf, DA_cdftrain et DA_v2, par saison et annuel :
       r, r_anom, biais (mm/j), RMSE (mm/j).

Sorties :
- reports/phase4_ascat_paired_2019.csv
- reports/phase4_ascat_raw_audit_2019.csv
- reports/phase4_gleam_native_2019.csv
- reports/phase4_corrected_satellites_report.md
"""

import os
import glob
import time
import zipfile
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
ASCAT_CACHE_NC = os.path.join(WORKSPACE, "data/interim/ascat_swi_t20_2019_northmor.nc")
ASCAT_RAW_DIR = os.path.join(P1_DIR, "data/validation/soil_moisture/ASCAT/raw")
ASCAT_CHECK_CSV = os.path.join(WORKSPACE, "reports/phase4_ascat_check.csv")

GLEAM_CROP_NC = "/home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-xai-audit/data/processed/value/gleam/reference/gleam_et_2019.nc"
GLEAM_RAW_V43A_NC = os.path.join(P1_DIR, "data/validation/evapotranspiration/GLEAM/raw/E_2019_GLEAM_v4.3a.nc")

BASE_EXP = os.path.join(WORKSPACE, "experiments/da_v2")
OL_P1_DIR = os.path.join(P1_DIR, "experiments/NorthMor/matrix_2016_2020/OPL_noirr_2016_2020")
REPORTS_DIR = os.path.join(WORKSPACE, "reports")

RUNS = [
    ("OL_p1", OL_P1_DIR),
    ("ENS_OL_2019", os.path.join(BASE_EXP, "ENS_OL_2019")),
    ("DA_nocdf", os.path.join(BASE_EXP, "DA_nocdf_2019")),
    ("DA_cdftrain", os.path.join(BASE_EXP, "DA_cdftrain_2019")),
    ("DA_v2", os.path.join(BASE_EXP, "DA_v2_2019")),
]

PERIODS = {
    "DJF": [12, 1, 2],
    "MAM": [3, 4, 5],
    "JJA": [6, 7, 8],
    "SON": [9, 10, 11],
    "Annuel_2019": list(range(1, 13)),
}
SECONDS_PER_DAY = 86400.0
R_EARTH_M = 6371000.0


def collect_2019_hist_files(run_name, exp_dir):
    if run_name == "OL_p1":
        files = []
        for m in range(1, 13):
            mdir = os.path.join(exp_dir, f"output/2019-{m:02d}/SURFACEMODEL")
            files.extend(sorted(glob.glob(os.path.join(mdir, "**/LIS_HIST_*.d01.nc"), recursive=True)))
    else:
        files = sorted(glob.glob(os.path.join(exp_dir, "output/**/SURFACEMODEL/**/LIS_HIST_*.d01.nc"), recursive=True))

    date_to_file = {}
    for f in files:
        with nc.Dataset(f, "r") as ds:
            dt_str = ed16.parse_hymap_date_from_dataset(ds)
        if dt_str.startswith("2019-"):
            date_to_file[dt_str] = f
    dates_sorted = sorted(date_to_file.keys())
    assert len(dates_sorted) == 365, f"{run_name}: {len(dates_sorted)} jours 2019 trouvés (attendu 365)"
    return [(d, date_to_file[d]) for d in dates_sorted]


def load_run_sm23_and_et(run_name, exp_dir):
    hist_list = collect_2019_hist_files(run_name, exp_dir)
    dates = []
    sm23_list = []
    et_list = []
    for dt_str, f in hist_list:
        with nc.Dataset(f, "r") as ds:
            sm = np.asarray(ds.variables["SoilMoist_tavg"][:], dtype=np.float64)
            sm23 = (0.3 * sm[1] + 0.6 * sm[2]) / 0.9
            ev = ds.variables["Evap_tavg"][:]
            if ev.ndim == 3:
                ev = ev[0]
            ev_mm_d = np.asarray(ev, dtype=np.float64) * SECONDS_PER_DAY
        dates.append(dt_str)
        sm23_list.append(sm23)
        et_list.append(ev_mm_d)
    return dates, np.stack(sm23_list, axis=0), np.stack(et_list, axis=0)


def paired_pearson_r_map(m_mod, m_obs):
    """Corrélation de Pearson par pixel sur jours strictement appariés (m_obs et m_mod finis)."""
    valid = np.isfinite(m_mod) & np.isfinite(m_obs)
    mm = np.where(valid, m_mod, np.nan)
    mo = np.where(valid, m_obs, np.nan)
    n_valid = valid.sum(axis=0)
    mean_m = np.nanmean(mm, axis=0)
    mean_o = np.nanmean(mo, axis=0)
    dm = mm - mean_m
    do = mo - mean_o
    cov = np.nanmean(dm * do, axis=0)
    std_m = np.nanstd(mm, axis=0)
    std_o = np.nanstd(mo, axis=0)
    denom = std_m * std_o
    r_map = np.where((n_valid >= 2) & (denom > 0), cov / denom, np.nan)
    return r_map, n_valid


def audit_raw_ascat_2019(asc_cache, mask_eval):
    """
    Audite les 365 jours bruts ASCAT (V4.0.1 prioritaire, sinon V3.1.1 — même sélection que le cache)
    sur la boîte NorthMor [29.95..36.05 N, -10.05..-0.95 E] pour documenter la rareté saisonnière
    des jours valides (SWI_020, QFLAG_020, SSF, fill values, auto-scaling, propagation NaN bilinéaire).
    """
    print("[INFO] Audit des fichiers bruts ASCAT 2019...")
    start = datetime.date(2019, 1, 1)
    days = [start + datetime.timedelta(days=i) for i in range(365)]

    # Repérer la boîte spatiale sur le 1er fichier
    sample_files = sorted(glob.glob(os.path.join(ASCAT_RAW_DIR, "c_gls_SWI_201901011200_GLOBE_ASCAT_V4.0.1_nc")))
    if not sample_files:
        sample_files = sorted(glob.glob(os.path.join(ASCAT_RAW_DIR, "c_gls_SWI_201901011200_GLOBE_ASCAT_V3.1.1_nc")))
    with zipfile.ZipFile(sample_files[0]) as zf:
        with nc.Dataset("s", memory=zf.read(zf.namelist()[0])) as ds:
            src_lat = np.asarray(ds["lat"][:], dtype=np.float64)
            src_lon = np.asarray(ds["lon"][:], dtype=np.float64)
    lat_idx = np.where((src_lat >= 29.95) & (src_lat <= 36.05))[0]
    lon_idx = np.where((src_lon >= -10.05) & (src_lon <= -0.95))[0]
    n_lat, n_lon = len(lat_idx), len(lon_idx)

    raw_swi_unscaled = np.full((365, n_lat, n_lon), 255, dtype=np.uint8)
    raw_qflag_unscaled = np.full((365, n_lat, n_lon), 255, dtype=np.uint8)
    raw_ssf = np.full((365, n_lat, n_lon), 255, dtype=np.uint8)
    ver_used = []

    for i, d in enumerate(days):
        d_str = d.strftime("%Y%m%d")
        f_v4 = glob.glob(os.path.join(ASCAT_RAW_DIR, f"c_gls_SWI_{d_str}1200_GLOBE_ASCAT_V4.0.1_nc"))
        f_v3 = glob.glob(os.path.join(ASCAT_RAW_DIR, f"c_gls_SWI_{d_str}1200_GLOBE_ASCAT_V3.1.1_nc"))
        fpath = f_v4[0] if f_v4 else (f_v3[0] if f_v3 else None)
        ver_used.append("V4.0.1" if f_v4 else ("V3.1.1" if f_v3 else "MISSING"))
        if fpath is None:
            continue
        with zipfile.ZipFile(fpath) as zf:
            with nc.Dataset("d", memory=zf.read(zf.namelist()[0])) as ds:
                ds.set_auto_maskandscale(False)
                def _read_box(vname):
                    v = ds[vname]
                    if v.ndim == 3:
                        return v[0, lat_idx, :][:, lon_idx]
                    elif v.ndim == 2:
                        return v[lat_idx, :][:, lon_idx]
                    else:
                        raise ValueError(f"ndim inattendue pour {vname}: {v.ndim}")
                raw_swi_unscaled[i] = _read_box("SWI_020")
                raw_qflag_unscaled[i] = _read_box("QFLAG_020")
                raw_ssf[i] = _read_box("SSF")

    # Pixels terre natifs ASCAT 0.1° : pixels où SWI_020 est valide (<= 200) au moins 1 jour en 2019
    ever_valid_native = np.any(raw_swi_unscaled <= 200, axis=0)
    n_native_land = int(ever_valid_native.sum())

    months = np.array([d.month for d in days])
    ver_arr = np.array(ver_used)

    rows = []
    scopes = [(f"2019-{m:02d}", months == m) for m in range(1, 13)] + [
        (pname, np.isin(months, mlist)) for pname, mlist in PERIODS.items()
    ]
    for sname, sel in scopes:
        swi_s = raw_swi_unscaled[sel][:, ever_valid_native]
        qf_s = raw_qflag_unscaled[sel][:, ever_valid_native]
        ssf_s = raw_ssf[sel][:, ever_valid_native]

        total_px_days = swi_s.size
        valid_swi = (swi_s <= 200)
        fill_swi = (swi_s == 255)
        other_invalid = (swi_s > 200) & (swi_s < 255)

        nvd_native = valid_swi.sum(axis=0)
        nvd_cache = np.isfinite(asc_cache[sel][:, mask_eval]).sum(axis=0)

        rows.append({
            "period": sname,
            "n_days": int(sel.sum()),
            "n_files_v401": int(np.sum(ver_arr[sel] == "V4.0.1")),
            "n_files_v311": int(np.sum(ver_arr[sel] == "V3.1.1")),
            "n_files_missing": int(np.sum(ver_arr[sel] == "MISSING")),
            "n_native_0p1_land_pixels": n_native_land,
            "raw_swi_valid_pct": float(valid_swi.sum() / total_px_days * 100.0),
            "raw_swi_fill255_pct": float(fill_swi.sum() / total_px_days * 100.0),
            "raw_swi_gt200_lt255_pct": float(other_invalid.sum() / total_px_days * 100.0),
            "raw_qflag_eq0_pct": float(np.sum(qf_s == 0) / total_px_days * 100.0),
            "raw_qflag_1_to_49_pct": float(np.sum((qf_s >= 1) & (qf_s <= 49)) / total_px_days * 100.0),
            "raw_qflag_50_to_200_pct": float(np.sum((qf_s >= 50) & (qf_s <= 200)) / total_px_days * 100.0),
            "raw_qflag_fill255_pct": float(np.sum(qf_s == 255) / total_px_days * 100.0),
            "raw_ssf_unknown0_pct": float(np.sum(ssf_s == 0) / total_px_days * 100.0),
            "raw_ssf_unfrozen1_pct": float(np.sum(ssf_s == 1) / total_px_days * 100.0),
            "raw_ssf_frozen2_pct": float(np.sum(ssf_s == 2) / total_px_days * 100.0),
            "raw_ssf_melt3_pct": float(np.sum(ssf_s == 3) / total_px_days * 100.0),
            "raw_ssf_missing255_pct": float(np.sum(ssf_s == 255) / total_px_days * 100.0),
            "median_valid_days_native_0p1": float(np.median(nvd_native)),
            "median_valid_days_cache_0p05_eval": float(np.median(nvd_cache)),
            "raw_swi_valid_pct_when_ssf_unfrozen1": float(valid_swi[ssf_s == 1].mean() * 100.0) if np.any(ssf_s == 1) else np.nan,
            "raw_swi_valid_pct_when_qflag_ge50": float(valid_swi[(qf_s >= 50) & (qf_s <= 200)].mean() * 100.0) if np.any((qf_s >= 50) & (qf_s <= 200)) else np.nan,
        })
    return pd.DataFrame(rows)


def build_lis_to_gleam_conservative_weights(lis_lat, lis_lon, land_mask, g_lat, g_lon, d_lis=0.05, d_g=0.10):
    """
    Construit les poids exacts de recouvrement surfacique sphérique entre les mailles terre LIS (0.05°)
    et les mailles GLEAM natives (0.10°).
    Retourne une liste de triplets (gi, gj, lis_r_arr, lis_c_arr, norm_weights_arr, land_cov_frac).
    """
    lis_lat_s = lis_lat - 0.5 * d_lis
    lis_lat_n = lis_lat + 0.5 * d_lis
    lis_lon_w = lis_lon - 0.5 * d_lis
    lis_lon_e = lis_lon + 0.5 * d_lis

    cell_mappings = []
    for gi, glat_c in enumerate(g_lat):
        glat_s = glat_c - 0.5 * d_g
        glat_n = glat_c + 0.5 * d_g
        # Aire sphérique totale de la maille GLEAM
        g_area = (R_EARTH_M ** 2) * np.deg2rad(d_g) * (np.sin(np.deg2rad(glat_n)) - np.sin(np.deg2rad(glat_s)))

        ov_lat_s = np.maximum(lis_lat_s, glat_s)
        ov_lat_n = np.minimum(lis_lat_n, glat_n)
        r_candidates = np.where(ov_lat_n > ov_lat_s + 1e-12)[0]
        if len(r_candidates) == 0:
            continue

        for gj, glon_c in enumerate(g_lon):
            glon_w = glon_c - 0.5 * d_g
            glon_e = glon_c + 0.5 * d_g
            ov_lon_w = np.maximum(lis_lon_w, glon_w)
            ov_lon_e = np.minimum(lis_lon_e, glon_e)
            c_candidates = np.where(ov_lon_e > ov_lon_w + 1e-12)[0]
            if len(c_candidates) == 0:
                continue

            rs, cs, areas = [], [], []
            for r in r_candidates:
                dsin = np.sin(np.deg2rad(ov_lat_n[r])) - np.sin(np.deg2rad(ov_lat_s[r]))
                for c in c_candidates:
                    if not land_mask[r, c]:
                        continue
                    dlon_r = np.deg2rad(ov_lon_e[c] - ov_lon_w[c])
                    a = (R_EARTH_M ** 2) * dlon_r * dsin
                    if a > 0:
                        rs.append(r)
                        cs.append(c)
                        areas.append(a)
            if not areas:
                continue
            areas = np.asarray(areas, dtype=np.float64)
            cov_frac = float(areas.sum() / g_area)
            cell_mappings.append((gi, gj, np.asarray(rs, dtype=int), np.asarray(cs, dtype=int), areas / areas.sum(), cov_frac))
    return cell_mappings


def aggregate_lis_et_to_gleam(et_lis, cell_mappings, n_glat, n_glon, min_cov=0.5):
    """Agrège Evap_tavg LIS (T, 121, 181) sur la grille GLEAM (T, n_glat, n_glon) pondéré par aire."""
    T = et_lis.shape[0]
    out = np.full((T, n_glat, n_glon), np.nan, dtype=np.float64)
    cov_mask = np.zeros((n_glat, n_glon), dtype=bool)
    for gi, gj, rs, cs, w, cov_frac in cell_mappings:
        if cov_frac < min_cov:
            continue
        cov_mask[gi, gj] = True
        # (T, k) @ (k,) -> (T,)
        out[:, gi, gj] = et_lis[:, rs, cs] @ w
    return out, cov_mask


def compute_gleam_metrics_for_period(mod_g, obs_g, months_arr, period_months, valid_space_mask):
    """
    Calcule sur les jours strictement appariés de la période et sur les mailles valides :
    - r : médiane spatiale (et moyenne) de Pearson journalier par maille
    - r_anom : médiane spatiale de Pearson des anomalies (centrées par maille x mois sur jours appariés)
               + r_anom poolé (toutes mailles x jours)
    - bias : médiane et moyenne spatiale du biais moyen (mod - obs, mm/j)
    - rmse : médiane et moyenne spatiale du RMSE par maille (mm/j)
    """
    sel_t = np.isin(months_arr, period_months)
    m_mod = mod_g[sel_t][:, valid_space_mask]  # (Td, Npix)
    m_obs = obs_g[sel_t][:, valid_space_mask]
    m_mon = months_arr[sel_t]

    valid = np.isfinite(m_mod) & np.isfinite(m_obs)
    mm = np.where(valid, m_mod, np.nan)
    mo = np.where(valid, m_obs, np.nan)
    nvd = valid.sum(axis=0)

    # r journalier par maille
    dm = mm - np.nanmean(mm, axis=0)
    do = mo - np.nanmean(mo, axis=0)
    denom = np.nanstd(mm, axis=0) * np.nanstd(mo, axis=0)
    r_pix = np.where((nvd >= 2) & (denom > 0), np.nanmean(dm * do, axis=0) / denom, np.nan)

    # Anomalies centrées par (maille, mois) sur les jours appariés
    anom_m = np.full_like(mm, np.nan)
    anom_o = np.full_like(mo, np.nan)
    for m_val in np.unique(m_mon):
        idx_m = (m_mon == m_val)
        sub_m = mm[idx_m]
        sub_o = mo[idx_m]
        anom_m[idx_m] = sub_m - np.nanmean(sub_m, axis=0)
        anom_o[idx_m] = sub_o - np.nanmean(sub_o, axis=0)

    denom_a = np.nanstd(anom_m, axis=0) * np.nanstd(anom_o, axis=0)
    r_anom_pix = np.where((nvd >= 3) & (denom_a > 0), np.nanmean(anom_m * anom_o, axis=0) / denom_a, np.nan)

    # r_anom poolé (sur toutes les paires finies)
    va = np.isfinite(anom_m) & np.isfinite(anom_o)
    r_anom_pooled = float(np.corrcoef(anom_m[va], anom_o[va])[0, 1]) if va.sum() > 10 else np.nan

    diff = mm - mo
    bias_pix = np.nanmean(diff, axis=0)
    rmse_pix = np.sqrt(np.nanmean(diff ** 2, axis=0))

    used = np.isfinite(r_pix)
    return {
        "n_days_period": int(sel_t.sum()),
        "n_gleam_pixels_used": int(used.sum()),
        "median_paired_days_per_pixel": float(np.median(nvd[used])) if used.any() else 0.0,
        "median_r": float(np.nanmedian(r_pix)),
        "mean_r": float(np.nanmean(r_pix)),
        "median_r_anom": float(np.nanmedian(r_anom_pix)),
        "mean_r_anom": float(np.nanmean(r_anom_pix)),
        "pooled_r_anom": r_anom_pooled,
        "median_bias_mm_d": float(np.nanmedian(bias_pix)),
        "mean_bias_mm_d": float(np.nanmean(bias_pix)),
        "median_rmse_mm_d": float(np.nanmedian(rmse_pix)),
        "mean_rmse_mm_d": float(np.nanmean(rmse_pix)),
    }


def main():
    t0 = time.time()
    os.makedirs(REPORTS_DIR, exist_ok=True)
    land_mask = ed16.load_domain_mask(DOMAIN_FILE)
    gmia_mask = ed16.load_gmia_mask()
    mask_eval = land_mask & gmia_mask

    with nc.Dataset(DOMAIN_FILE, "r") as ds_dom:
        lis_lat = np.asarray(ds_dom["lat"][:, 0], dtype=np.float64)
        lis_lon = np.asarray(ds_dom["lon"][0, :], dtype=np.float64)

    # 1. Lecture cache ASCAT + dates explicites
    with nc.Dataset(ASCAT_CACHE_NC, "r") as ds_a:
        asc_cache = np.asarray(ds_a.variables["swi_020"][:], dtype=np.float64)
        t_asc = np.asarray(ds_a.variables["time"][:], dtype=int)
    asc_cache = np.where(asc_cache < 0, np.nan, asc_cache)
    asc_dates = [(datetime.date(2019, 1, 1) + datetime.timedelta(days=int(i))).strftime("%Y-%m-%d") for i in t_asc]
    assert len(asc_dates) == 365 and asc_dates[0] == "2019-01-01" and asc_dates[-1] == "2019-12-31"
    asc_date_idx = {d: i for i, d in enumerate(asc_dates)}

    # 2. Lecture GLEAM native 0.1° + vérification bit-à-bit contre v4.3a brut
    with nc.Dataset(GLEAM_CROP_NC, "r") as ds_g:
        g_et = np.asarray(ds_g.variables["et_reference"][:].filled(np.nan), dtype=np.float64)
        g_lat = np.asarray(ds_g.variables["lat"][:], dtype=np.float64)
        g_lon = np.asarray(ds_g.variables["lon"][:], dtype=np.float64)
        g_time = np.asarray(ds_g.variables["time"][:], dtype=int)
        g_time_units = ds_g.variables["time"].units
    g_dates = [(datetime.date(2019, 1, 1) + datetime.timedelta(days=int(i))).strftime("%Y-%m-%d") for i in g_time]
    assert len(g_dates) == 365 and g_dates[0] == "2019-01-01" and g_dates[-1] == "2019-12-31"
    g_date_idx = {d: i for i, d in enumerate(g_dates)}

    # Vérification provenance GLEAM v4.3a (sur 5 jours répartis dans l'année)
    with nc.Dataset(GLEAM_RAW_V43A_NC, "r") as ds_raw:
        gleam_version = str(getattr(ds_raw, "Version", "unknown"))
        gleam_ref1 = str(getattr(ds_raw, "Reference1", ""))
        rlat = np.asarray(ds_raw["lat"][:], dtype=np.float64)
        rlon = np.asarray(ds_raw["lon"][:], dtype=np.float64)
        il = [int(np.argmin(np.abs(rlat - x))) for x in g_lat]
        io = [int(np.argmin(np.abs(rlon - x))) for x in g_lon]
        max_gleam_diff = 0.0
        for d_chk in [0, 90, 180, 270, 364]:
            sub_r = np.asarray(ds_raw["E"][d_chk, il, :][:, io].filled(np.nan), dtype=np.float64)
            sub_c = g_et[d_chk]
            vv = np.isfinite(sub_r) & np.isfinite(sub_c)
            max_gleam_diff = max(max_gleam_diff, float(np.max(np.abs(sub_r[vv] - sub_c[vv]))))
    assert max_gleam_diff == 0.0, f"Écart gleam_et_2019.nc vs E_2019_GLEAM_v4.3a.nc: {max_gleam_diff}"
    dlat_g = float(np.median(np.abs(np.diff(g_lat))))
    dlon_g = float(np.median(np.abs(np.diff(g_lon))))
    print(f"[CHECK GLEAM] Version={gleam_version}, grid={g_et.shape}, dlat={dlat_g:.3f}, dlon={dlon_g:.3f}, max_diff_vs_raw={max_gleam_diff:.1e}")

    # Pré-calcul des poids conservateurs LIS 0.05° -> GLEAM 0.10°
    cell_mappings = build_lis_to_gleam_conservative_weights(lis_lat, lis_lon, land_mask, g_lat, g_lon)

    # 3. Audit fichiers bruts ASCAT (3a)
    df_ascat_audit = audit_raw_ascat_2019(asc_cache, mask_eval)
    out_audit = os.path.join(REPORTS_DIR, "phase4_ascat_raw_audit_2019.csv")
    df_ascat_audit.to_csv(out_audit, index=False)
    print(f"[OK] Écrit : {out_audit}")

    # 4. Évaluation des 5 runs sur ASCAT (3a) et GLEAM natif (3b)
    ascat_rows = []
    gleam_rows = []

    df_asc_ref = pd.read_csv(ASCAT_CHECK_CSV)

    for run_name, exp_dir in RUNS:
        print(f"[INFO] Chargement LIS_HIST 2019 : {run_name}")
        dates, sm23, et_lis = load_run_sm23_and_et(run_name, exp_dir)

        # Appariement explicite par date YYYY-MM-DD
        idx_asc = [asc_date_idx[d] for d in dates]
        idx_g = [g_date_idx[d] for d in dates]
        assert idx_asc == list(range(365)) and idx_g == list(range(365))
        months = np.array([int(d[5:7]) for d in dates])

        asc_aligned = asc_cache[idx_asc]
        g_aligned = g_et[idx_g]

        # 3a : ASCAT jours strictement appariés
        for pname, mlist in PERIODS.items():
            sel = np.isin(months, mlist)
            r_map, nvd = paired_pearson_r_map(sm23[sel], asc_aligned[sel])
            r_eval = r_map[mask_eval]
            nvd_eval = nvd[mask_eval]
            used = np.isfinite(r_eval)
            med_r = float(np.nanmedian(r_eval))
            q25_r = float(np.nanpercentile(r_eval[used], 25)) if used.any() else np.nan
            q75_r = float(np.nanpercentile(r_eval[used], 75)) if used.any() else np.nan

            # Assertion contre phase4_ascat_check.csv pour les 3 runs DA
            if run_name in ("DA_nocdf", "DA_cdftrain", "DA_v2"):
                ref_row = df_asc_ref[
                    (df_asc_ref["section"] == "period_stats") &
                    (df_asc_ref["run"] == run_name) &
                    (df_asc_ref["period"] == pname) &
                    (df_asc_ref["item"] == "median_r_paired_days_diagnostic")
                ]
                assert len(ref_row) == 1
                ref_val = float(ref_row["value"].iloc[0])
                err = abs(med_r - ref_val)
                assert err < 1e-6, f"Assertion ASCAT paired échouée ({run_name} {pname}): {med_r} vs {ref_val} (err={err:.3e})"

            ascat_rows.append({
                "run": run_name,
                "period": pname,
                "n_days_in_period": int(sel.sum()),
                "n_pixels_eval": int(mask_eval.sum()),
                "n_pixels_used": int(used.sum()),
                "median_valid_days_eval": float(np.median(nvd_eval)),
                "p25_valid_days_eval": float(np.percentile(nvd_eval, 25)),
                "p75_valid_days_eval": float(np.percentile(nvd_eval, 75)),
                "median_valid_days_used": float(np.median(nvd_eval[used])) if used.any() else 0.0,
                "median_r_paired": med_r,
                "mean_r_paired": float(np.nanmean(r_eval)),
                "iqr_r_paired": q75_r - q25_r,
            })

        # 3b : GLEAM grille native 0.1° (agrégation conservatrice pondérée par aire)
        et_on_gleam, cov_mask = aggregate_lis_et_to_gleam(et_lis, cell_mappings, len(g_lat), len(g_lon), min_cov=0.5)
        gleam_has_data = np.any(np.isfinite(g_aligned), axis=0)
        valid_g_space = cov_mask & gleam_has_data

        for pname, mlist in PERIODS.items():
            gmet = compute_gleam_metrics_for_period(et_on_gleam, g_aligned, months, mlist, valid_g_space)
            gmet["run"] = run_name
            gmet["period"] = pname
            gmet["gleam_version"] = gleam_version
            gmet["gleam_dlat_deg"] = dlat_g
            gmet["gleam_dlon_deg"] = dlon_g
            gmet["min_lis_land_cov_frac"] = 0.5
            gleam_rows.append(gmet)

    df_ascat = pd.DataFrame(ascat_rows)
    out_ascat = os.path.join(REPORTS_DIR, "phase4_ascat_paired_2019.csv")
    df_ascat.to_csv(out_ascat, index=False)

    df_gleam = pd.DataFrame(gleam_rows)
    cols_g = [
        "run", "period", "gleam_version", "gleam_dlat_deg", "gleam_dlon_deg", "min_lis_land_cov_frac",
        "n_days_period", "n_gleam_pixels_used", "median_paired_days_per_pixel",
        "median_r", "mean_r", "median_r_anom", "mean_r_anom", "pooled_r_anom",
        "median_bias_mm_d", "mean_bias_mm_d", "median_rmse_mm_d", "mean_rmse_mm_d",
    ]
    df_gleam = df_gleam[cols_g]
    out_gleam = os.path.join(REPORTS_DIR, "phase4_gleam_native_2019.csv")
    df_gleam.to_csv(out_gleam, index=False)
    print(f"[OK] Écrit : {out_ascat}, {out_gleam} en {time.time()-t0:.1f}s")

    # Rapport Markdown strictement factuel (sans phrase interprétative ni chiffre en dur)
    out_md = os.path.join(REPORTS_DIR, "phase4_corrected_satellites_report.md")
    lines = [
        "# Bloc 3 — Diagnostics satellitaires indépendants corrigés (ASCAT SWI T=20 apparié & GLEAM natif 0,1°) — 2019",
        "",
        "- Statut : diagnostic post hoc complémentaire, non décisionnel (ne remplace pas les fichiers de la Décision 16).",
        "- Pré-enregistrement : `docs/decisions.md` (commit `a3fe4a8`).",
        f"- Assertion ASCAT apparié contre `reports/phase4_ascat_check.csv` (`DA_nocdf`, `DA_cdftrain`, `DA_v2`) : validée (< `1e-6`).",
        f"- Métadonnées GLEAM vérifiées : fichier `{GLEAM_CROP_NC}`, identique bit-à-bit (`max_diff={max_gleam_diff:.1e}`) à `{GLEAM_RAW_V43A_NC}` (version `{gleam_version}`, grille native `{dlat_g:.2f}° × {dlon_g:.2f}°`, `{g_et.shape[1]}×{g_et.shape[2]}`, axe temps `{g_time_units}`, référence : `{gleam_ref1}`).",
        "",
        "## 1. ASCAT SWI T=20 sur jours strictement appariés (`reports/phase4_ascat_paired_2019.csv`)",
        "",
        "| Run | Période | Pixels utilisés | Médiane jours valides (masque éval) | Médiane r apparié | Moyenne r apparié | IQR r |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for _, r in df_ascat.iterrows():
        lines.append(
            f"| {r['run']} | {r['period']} | {int(r['n_pixels_used'])} | {r['median_valid_days_eval']:.1f} | "
            f"{r['median_r_paired']:.4f} | {r['mean_r_paired']:.4f} | {r['iqr_r_paired']:.4f} |"
        )

    lines.extend([
        "",
        "## 2. Audit des fichiers bruts ASCAT 2019 (`reports/phase4_ascat_raw_audit_2019.csv`)",
        "",
        "| Période | Jours | V4.0.1 / V3.1.1 | SWI valide (%) | SWI Fill=255 (%) | QFLAG=0 (%) | QFLAG 1–49 (%) | QFLAG ≥50 (%) | SSF Unfrozen=1 (%) | SSF Unknown=0 (%) | Médiane j valides brut 0,1° | Médiane j valides cache 0,05° |",
        "|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for _, r in df_ascat_audit.iterrows():
        lines.append(
            f"| {r['period']} | {int(r['n_days'])} | {int(r['n_files_v401'])}/{int(r['n_files_v311'])} | "
            f"{r['raw_swi_valid_pct']:.2f} | {r['raw_swi_fill255_pct']:.2f} | "
            f"{r['raw_qflag_eq0_pct']:.2f} | {r['raw_qflag_1_to_49_pct']:.2f} | {r['raw_qflag_50_to_200_pct']:.2f} | "
            f"{r['raw_ssf_unfrozen1_pct']:.2f} | {r['raw_ssf_unknown0_pct']:.2f} | "
            f"{r['median_valid_days_native_0p1']:.1f} | {r['median_valid_days_cache_0p05_eval']:.1f} |"
        )

    lines.extend([
        "",
        "## 3. GLEAM v4.3a sur grille native 0,1° (agrégation pondérée par aire sphérique, `reports/phase4_gleam_native_2019.csv`)",
        "",
        "| Run | Période | Mailles GLEAM | Médiane r | Médiane r_anom | r_anom poolé | Biais médian (mm/j) | Biais moyen (mm/j) | RMSE médian (mm/j) | RMSE moyen (mm/j) |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for _, r in df_gleam.iterrows():
        lines.append(
            f"| {r['run']} | {r['period']} | {int(r['n_gleam_pixels_used'])} | {r['median_r']:.4f} | "
            f"{r['median_r_anom']:.4f} | {r['pooled_r_anom']:.4f} | {r['median_bias_mm_d']:+.4f} | "
            f"{r['mean_bias_mm_d']:+.4f} | {r['median_rmse_mm_d']:.4f} | {r['mean_rmse_mm_d']:.4f} |"
        )

    with open(out_md, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"[OK] Écrit : {out_md}")


if __name__ == "__main__":
    main()
