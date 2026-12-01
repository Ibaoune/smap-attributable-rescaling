#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/17_check_ascat_diagnostics.py

Vérification (diagnostic seulement) de compute_ascat_swi_diagnostics (script 12).
Aucune modification du script 12 ni des résultats committés.

Sortie : reports/phase4_ascat_check.csv (format long : section, run, period, item, value)

Sections :
  - mask / ascat_cache : masques et métadonnées du cache ASCAT
  - repro            : reproduction de compute_ascat_swi_diagnostics et écart au CSV committé
                       reports/phase4_decision16_fig_f16_correlations.csv
  - period_stats     : par run et par période : nombre de pixels utilisés, médiane du nombre
                       de jours ASCAT valides par pixel, médiane de r (calcul du script 12),
                       et médiane de r calculée sur les seuls jours appariés (diagnostic,
                       non utilisé par le script 12)
  - model_field      : valeurs non finies ou de remplissage dans le champ modèle (masque d'évaluation)
  - ascat_monthly    : médiane mensuelle du nombre de jours ASCAT valides par pixel (masque d'évaluation)
  - ascat_source     : attributs de SWI_020 dans un fichier brut
  - date_check       : pour des indices tirés au hasard, date ASCAT identifiée par comparaison
                       avec les fichiers bruts (J-1, J, J+1) et date LIS lue dans le fichier
  - method           : description factuelle du calcul (masques, remplissage, alignement)
"""

import os
import glob
import zipfile
import argparse
import datetime
import importlib.util

import numpy as np
import pandas as pd
import netCDF4 as nc
from scipy.interpolate import RegularGridInterpolator

WORKSPACE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCRIPT12_PATH = os.path.join(WORKSPACE, "scripts/12_evaluate_decision16.py")
spec = importlib.util.spec_from_file_location("evaluate_decision16", SCRIPT12_PATH)
ed16 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ed16)

P1_DIR = ed16.P1_DIR
DOMAIN_FILE = os.path.join(P1_DIR, "data/lis_input/lis_input_NorthMor_5km.nc")
ASCAT_NC = os.path.join(WORKSPACE, "data/interim/ascat_swi_t20_2019_northmor.nc")
ASCAT_RAW_DIR = os.path.join(P1_DIR, "data/validation/soil_moisture/ASCAT/raw")
F16_CSV = os.path.join(WORKSPACE, "reports/phase4_decision16_fig_f16_correlations.csv")
OUT_CSV = os.path.join(WORKSPACE, "reports/phase4_ascat_check.csv")
BASE_EXP = os.path.join(WORKSPACE, "experiments/da_v2")
EXPS = {
    "DA_nocdf": os.path.join(BASE_EXP, "DA_nocdf_2019"),
    "DA_cdftrain": os.path.join(BASE_EXP, "DA_cdftrain_2019"),
    "DA_v2": os.path.join(BASE_EXP, "DA_v2_2019"),
}
PERIODS = {
    "DJF": [12, 1, 2],
    "MAM": [3, 4, 5],
    "JJA": [6, 7, 8],
    "SON": [9, 10, 11],
    "Annuel_2019": list(range(1, 13)),
}
TOL = 1e-6

records = []


def add(section, run, period, item, value):
    records.append({"section": section, "run": run, "period": period, "item": item, "value": value})


def load_ascat_as_script12():
    """Lecture identique au script 12."""
    with nc.Dataset(ASCAT_NC, "r") as ds:
        asc = ds.variables["swi_020"][:]
        t = np.asarray(ds.variables["time"][:])
        t_units = getattr(ds.variables["time"], "units", "")
        fill = getattr(ds.variables["swi_020"], "_FillValue", None)
    asc = np.where(asc < 0, np.nan, asc)
    return asc, t, t_units, fill


def load_model_as_script12(exp_dir):
    """Lecture identique au script 12 (couches 2-3 pondérées, 365 premiers fichiers triés)."""
    hist_files = sorted(glob.glob(os.path.join(exp_dir, "output/**/SURFACEMODEL/**/LIS_HIST_*.d01.nc"), recursive=True))
    sims, dates = [], []
    for f in hist_files[:365]:
        with nc.Dataset(f, "r") as ds:
            sm = ds.variables["SoilMoist_tavg"][:]
            sims.append((0.3 * sm[1] + 0.6 * sm[2]) / 0.9)
            dates.append(datetime.datetime.strptime(ed16.parse_hymap_date_from_dataset(ds), "%Y-%m-%d"))
    return np.stack(sims, axis=0), dates, hist_files[:365]


def r_map_script12(m_mod, m_obs):
    """Formule exacte du script 12 (moyennes et écarts-types calculés séparément)."""
    cov = np.nanmean((m_mod - np.nanmean(m_mod, axis=0)) * (m_obs - np.nanmean(m_obs, axis=0)), axis=0)
    std_m = np.nanstd(m_mod, axis=0)
    std_o = np.nanstd(m_obs, axis=0)
    denom = std_m * std_o
    return np.where(denom > 0, cov / denom, np.nan)


def r_map_paired(m_mod, m_obs):
    """Diagnostic : même formule, modèle restreint aux jours où ASCAT est valide."""
    m_mod_p = np.where(np.isfinite(m_obs), m_mod, np.nan)
    return r_map_script12(m_mod_p, m_obs)


def regrid_raw_ascat(date, tgt_lat, tgt_lon, sub):
    """Réplique de la construction du cache ASCAT (commande de session du 2026-11-29, non committée)."""
    d_str = date.strftime("%Y%m%d")
    files = glob.glob(os.path.join(ASCAT_RAW_DIR, f"c_gls_SWI_{d_str}1200_GLOBE_ASCAT_V4.0.1_nc"))
    if not files:
        files = glob.glob(os.path.join(ASCAT_RAW_DIR, f"c_gls_SWI_{d_str}1200_GLOBE_ASCAT_V3.1.1_nc"))
    if not files:
        return None, ""
    lat_idx, lon_idx, sub_lat, sub_lon = sub
    with zipfile.ZipFile(files[0]) as zf:
        with nc.Dataset("day", memory=zf.read(zf.namelist()[0])) as ds:
            swi_raw = ds["SWI_020"][0, lat_idx, lon_idx].astype(np.float32)
            scale = getattr(ds["SWI_020"], "scale_factor", 1.0)
            swi_clean = np.where(swi_raw <= 200, swi_raw * scale, np.nan)
    if sub_lat[0] > sub_lat[-1]:
        s_lat, s_swi = sub_lat[::-1], swi_clean[::-1, :]
    else:
        s_lat, s_swi = sub_lat, swi_clean
    interp = RegularGridInterpolator((s_lat, sub_lon), s_swi, bounds_error=False, fill_value=np.nan)
    glat, glon = np.meshgrid(tgt_lat, tgt_lon, indexing="ij")
    pts = np.stack([glat.ravel(), glon.ravel()], axis=-1)
    return interp(pts).reshape((len(tgt_lat), len(tgt_lon))).astype(np.float32), os.path.basename(files[0])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=42, help="Graine du tirage des jours de contrôle des dates.")
    parser.add_argument("--n-days", type=int, default=3, help="Nombre de jours tirés pour le contrôle des dates.")
    args = parser.parse_args()

    land_mask = ed16.load_domain_mask(DOMAIN_FILE)
    gmia_mask = ed16.load_gmia_mask()
    mask_eval = land_mask & gmia_mask
    add("mask", "all", "all", "n_pixels_land", int(land_mask.sum()))
    add("mask", "all", "all", "n_pixels_land_and_gmia0", int(mask_eval.sum()))

    asc, t_asc, t_units, fill = load_ascat_as_script12()
    add("ascat_cache", "all", "all", "path", os.path.relpath(ASCAT_NC, WORKSPACE))
    add("ascat_cache", "all", "all", "time_units_attribute", t_units if t_units else "(absent)")
    add("ascat_cache", "all", "all", "time_first_last", f"{int(t_asc[0])};{int(t_asc[-1])}")
    add("ascat_cache", "all", "all", "swi_020_FillValue", fill)
    add("ascat_cache", "all", "all", "n_days_all_nan_in_mask_eval",
        int(np.sum(~np.any(np.isfinite(asc[:, mask_eval]), axis=1))))
    asc_eval_all = asc[:, mask_eval]
    add("ascat_cache", "all", "all", "asc_eval_min", float(np.nanmin(asc_eval_all)))
    add("ascat_cache", "all", "all", "asc_eval_median", float(np.nanmedian(asc_eval_all)))
    add("ascat_cache", "all", "all", "asc_eval_max", float(np.nanmax(asc_eval_all)))
    add("ascat_cache", "all", "all", "asc_eval_n_gt_100", int(np.sum(asc_eval_all > 100.0)))

    df_f16 = pd.read_csv(F16_CSV)
    valid_obs = np.isfinite(asc)

    month_of_index = np.array([(datetime.date(2019, 1, 1) + datetime.timedelta(days=int(i))).month for i in t_asc])
    for m in range(1, 13):
        sel = month_of_index == m
        nvd = valid_obs[sel].sum(axis=0)[mask_eval]
        sub_asc = asc[sel][:, mask_eval]
        add("ascat_monthly", "all", f"{m:02d}", "n_days_in_month", int(sel.sum()))
        add("ascat_monthly", "all", f"{m:02d}", "median_valid_days_per_pixel", float(np.median(nvd)))
        add("ascat_monthly", "all", f"{m:02d}", "median_ascat_value", float(np.nanmedian(sub_asc)) if np.any(np.isfinite(sub_asc)) else np.nan)
        add("ascat_monthly", "all", f"{m:02d}", "min_ascat_value", float(np.nanmin(sub_asc)) if np.any(np.isfinite(sub_asc)) else np.nan)
        add("ascat_monthly", "all", f"{m:02d}", "max_ascat_value", float(np.nanmax(sub_asc)) if np.any(np.isfinite(sub_asc)) else np.nan)

    lis_files_ref = None
    for run, exp_dir in EXPS.items():
        sim_sm, dates, hist_files = load_model_as_script12(exp_dir)
        if lis_files_ref is None:
            lis_files_ref = (hist_files, dates)
        months = np.array([d.month for d in dates])

        sim_eval = np.asarray(sim_sm)[:, mask_eval]
        add("model_field", run, "Annuel_2019", "type_after_np.stack", type(sim_sm).__name__)
        add("model_field", run, "Annuel_2019", "n_nonfinite_in_mask_eval", int(np.sum(~np.isfinite(sim_eval))))
        add("model_field", run, "Annuel_2019", "n_le_minus9998_in_mask_eval", int(np.sum(sim_eval <= -9998)))
        add("model_field", run, "Annuel_2019", "n_lis_files_used", len(hist_files))
        add("model_field", run, "Annuel_2019", "first_last_lis_date",
            f"{dates[0]:%Y-%m-%d};{dates[-1]:%Y-%m-%d}")
        add("model_field", run, "Annuel_2019", "n_index_where_lis_date_eq_2019-01-01_plus_index",
            int(sum(d.date() == datetime.date(2019, 1, 1) + datetime.timedelta(days=i) for i, d in enumerate(dates))))

        res12 = ed16.compute_ascat_swi_diagnostics(exp_dir, land_mask, gmia_mask)
        row_csv = df_f16[(df_f16["Diagnostic"] == "ASCAT_SWI_T20") & (df_f16["Experiment"] == run)].iloc[0]

        for pname, mlist in PERIODS.items():
            idx = np.isin(months, mlist)
            m_mod = sim_sm[idx]
            m_obs = asc[idx]
            rmap = r_map_script12(m_mod, m_obs)
            rmap_p = r_map_paired(m_mod, m_obs)
            nvd = np.isfinite(m_obs).sum(axis=0)
            r_eval = rmap[mask_eval]
            used = np.isfinite(r_eval)
            med_r = float(np.nanmedian(r_eval))

            assert abs(med_r - res12[pname]) < TOL, f"{run} {pname}: réplique {med_r} vs script 12 {res12[pname]}"
            diff_csv = abs(res12[pname] - float(row_csv[pname]))
            assert diff_csv < 1e-4, f"{run} {pname}: script 12 {res12[pname]} vs CSV {row_csv[pname]}"

            add("repro", run, pname, "median_r_script12_function", res12[pname])
            add("repro", run, pname, "median_r_committed_csv", float(row_csv[pname]))
            add("repro", run, pname, "abs_diff", diff_csv)

            add("period_stats", run, pname, "n_days_in_period", int(idx.sum()))
            add("period_stats", run, pname, "n_pixels_used", int(used.sum()))
            add("period_stats", run, pname, "median_valid_ascat_days_per_pixel_mask_eval", float(np.median(nvd[mask_eval])))
            add("period_stats", run, pname, "median_valid_ascat_days_per_pixel_used", float(np.median(nvd[mask_eval][used])))
            add("period_stats", run, pname, "median_r_script12", med_r)
            add("period_stats", run, pname, "median_r_paired_days_diagnostic", float(np.nanmedian(rmap_p[mask_eval])))
            add("period_stats", run, pname, "median_sim_sm_mask_eval", float(np.nanmedian(m_mod[:, mask_eval])))
            add("period_stats", run, pname, "median_ascat_swi_mask_eval", float(np.nanmedian(m_obs[:, mask_eval])))
        print(f"[OK] {run} traité", flush=True)

    sample_f = sorted(glob.glob(os.path.join(ASCAT_RAW_DIR, "c_gls_SWI_20190101*V4.0.1_nc")))[0]
    with zipfile.ZipFile(sample_f) as zf:
        with nc.Dataset("sample", memory=zf.read(zf.namelist()[0])) as ds:
            v = ds["SWI_020"]
            add("ascat_source", "all", "all", "sample_file", os.path.basename(sample_f))
            add("ascat_source", "all", "all", "SWI_020_dtype", str(v.dtype))
            add("ascat_source", "all", "all", "SWI_020_scale_factor", getattr(v, "scale_factor", "(absent)"))
            add("ascat_source", "all", "all", "SWI_020_FillValue", getattr(v, "_FillValue", "(absent)"))
            add("ascat_source", "all", "all", "netCDF4_auto_scale_active", bool(v.scale))
            src_lat = ds["lat"][:]
            src_lon = ds["lon"][:]
    lat_idx = np.where((src_lat >= 29.5) & (src_lat <= 36.5))[0]
    lon_idx = np.where((src_lon >= -10.5) & (src_lon <= -0.5))[0]
    sub = (lat_idx, lon_idx, src_lat[lat_idx], src_lon[lon_idx])
    with nc.Dataset(DOMAIN_FILE) as ds_grid:
        tgt_lat = ds_grid["lat"][:, 0]
        tgt_lon = ds_grid["lon"][0, :]

    hist_files, dates = lis_files_ref
    rng = np.random.default_rng(args.seed)
    picks = sorted(rng.choice(len(t_asc), size=args.n_days, replace=False).tolist())
    add("date_check", "all", "all", "seed", args.seed)
    for i in picks:
        nominal = datetime.date(2019, 1, 1) + datetime.timedelta(days=int(t_asc[i]))
        cache_field = asc[i]
        best = None
        for off in (-1, 0, 1):
            cand = nominal + datetime.timedelta(days=off)
            fld, fname = regrid_raw_ascat(cand, tgt_lat, tgt_lon, sub)
            if fld is None:
                add("date_check", "all", f"index_{i}", f"candidate_{cand}", "fichier brut absent")
                continue
            both = np.isfinite(fld) & np.isfinite(cache_field)
            maxdiff = float(np.max(np.abs(fld[both] - cache_field[both]))) if both.any() else np.nan
            add("date_check", "all", f"index_{i}", f"candidate_{cand}_file", fname)
            add("date_check", "all", f"index_{i}", f"candidate_{cand}_max_abs_diff_vs_cache", maxdiff)
            if np.isfinite(maxdiff) and (best is None or maxdiff < best[1]):
                best = (cand, maxdiff)
        with nc.Dataset(hist_files[i]) as ds:
            lis_date = ed16.parse_hymap_date_from_dataset(ds)
        add("date_check", "all", f"index_{i}", "ascat_time_var_value", int(t_asc[i]))
        add("date_check", "all", f"index_{i}", "ascat_date_nominal_from_time_index", str(nominal))
        add("date_check", "all", f"index_{i}", "ascat_date_identified_from_raw", str(best[0]) if best else "")
        add("date_check", "all", f"index_{i}", "lis_file", os.path.relpath(hist_files[i], WORKSPACE))
        add("date_check", "all", f"index_{i}", "lis_date_parse_hymap_date_from_dataset", lis_date)
        add("date_check", "all", f"index_{i}", "dates_equal", bool(best is not None and str(best[0]) == lis_date))

    pd.DataFrame(records).to_csv(OUT_CSV, index=False)
    print(f"[OK] Écrit : {OUT_CSV} ({len(records)} lignes)")


if __name__ == "__main__":
    main()
