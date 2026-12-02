#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/25b_phase4_gleam_native_2019.py

Bloc 3b (pré-enregistré dans docs/decisions.md, commit a3fe4a8 — post hoc, non décisionnel ;
ne remplace pas les fichiers de la Décision 16) :
Évaluation GLEAM v4.3a sur sa grille native 0.1° (62×92 sur la boîte NorthMor, vérifiée
bit-à-bit contre E_2019_GLEAM_v4.3a.nc), avec agrégation conservatrice pondérée par aire
sphérique de Evap_tavg Noah-MP (0.05°) vers les mailles GLEAM natives (0.1°) et appariement
explicite par date YYYY-MM-DD, pour OL_p1, ENS_OL_2019, DA_nocdf, DA_cdftrain et DA_v2,
par saison (DJF, MAM, JJA, SON) et annuel (Annuel_2019) : r, r_anom, biais, RMSE.

Note sur Bloc 3a (ASCAT) : arrêté conformément aux Règles 7 et 8 après l'échec de l'assertion
sur DA_nocdf MAM (0.678805 vs 0.626767 dans reports/phase4_ascat_check.csv, job 8475003).
L'audit des fichiers bruts ASCAT produit par 8475003 (reports/phase4_ascat_raw_audit_2019.csv)
est conservé et documenté dans reports/phase4_corrected_satellites_report.md.

Sorties :
- reports/phase4_gleam_native_2019.csv
- reports/phase4_corrected_satellites_report.md
"""

import os
import time
import datetime
import importlib.util

import numpy as np
import pandas as pd
import netCDF4 as nc

WORKSPACE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCRIPT25_PATH = os.path.join(WORKSPACE, "scripts", "25_phase4_corrected_ascat_gleam.py")
spec25 = importlib.util.spec_from_file_location("sat25", SCRIPT25_PATH)
s25 = importlib.util.module_from_spec(spec25)
spec25.loader.exec_module(s25)

REPORTS_DIR = s25.REPORTS_DIR


def main():
    t0 = time.time()
    os.makedirs(REPORTS_DIR, exist_ok=True)
    land_mask = s25.ed16.load_domain_mask(s25.DOMAIN_FILE)

    with nc.Dataset(s25.DOMAIN_FILE, "r") as ds_dom:
        lis_lat = np.asarray(ds_dom["lat"][:, 0], dtype=np.float64)
        lis_lon = np.asarray(ds_dom["lon"][0, :], dtype=np.float64)

    # Lecture GLEAM native 0.1° + vérification bit-à-bit contre E_2019_GLEAM_v4.3a.nc
    with nc.Dataset(s25.GLEAM_CROP_NC, "r") as ds_g:
        g_et = np.asarray(ds_g.variables["et_reference"][:].filled(np.nan), dtype=np.float64)
        g_lat = np.asarray(ds_g.variables["lat"][:], dtype=np.float64)
        g_lon = np.asarray(ds_g.variables["lon"][:], dtype=np.float64)
        g_time = np.asarray(ds_g.variables["time"][:], dtype=int)
        g_time_units = ds_g.variables["time"].units
    g_dates = [(datetime.date(2019, 1, 1) + datetime.timedelta(days=int(i))).strftime("%Y-%m-%d") for i in g_time]
    assert len(g_dates) == 365 and g_dates[0] == "2019-01-01" and g_dates[-1] == "2019-12-31"
    g_date_idx = {d: i for i, d in enumerate(g_dates)}

    with nc.Dataset(s25.GLEAM_RAW_V43A_NC, "r") as ds_raw:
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
    assert max_gleam_diff == 0.0
    dlat_g = float(np.median(np.abs(np.diff(g_lat))))
    dlon_g = float(np.median(np.abs(np.diff(g_lon))))
    print(f"[CHECK GLEAM] Version={gleam_version}, grid={g_et.shape}, dlat={dlat_g:.3f}, dlon={dlon_g:.3f}, max_diff={max_gleam_diff:.1e}")

    cell_mappings = s25.build_lis_to_gleam_conservative_weights(lis_lat, lis_lon, land_mask, g_lat, g_lon)

    gleam_rows = []
    for run_name, exp_dir in s25.RUNS:
        print(f"[INFO] Chargement Evap_tavg 2019 : {run_name}")
        hist_list = s25.collect_2019_hist_files(run_name, exp_dir)
        dates = []
        et_list = []
        for dt_str, f in hist_list:
            with nc.Dataset(f, "r") as ds:
                ev = ds.variables["Evap_tavg"][:]
                if ev.ndim == 3:
                    ev = ev[0]
                et_list.append(np.asarray(ev, dtype=np.float64) * s25.SECONDS_PER_DAY)
            dates.append(dt_str)
        et_lis = np.stack(et_list, axis=0)

        idx_g = [g_date_idx[d] for d in dates]
        assert idx_g == list(range(365))
        months = np.array([int(d[5:7]) for d in dates])
        g_aligned = g_et[idx_g]

        et_on_gleam, cov_mask = s25.aggregate_lis_et_to_gleam(et_lis, cell_mappings, len(g_lat), len(g_lon), min_cov=0.5)
        valid_g_space = cov_mask & np.any(np.isfinite(g_aligned), axis=0)

        for pname, mlist in s25.PERIODS.items():
            gmet = s25.compute_gleam_metrics_for_period(et_on_gleam, g_aligned, months, mlist, valid_g_space)
            gmet["run"] = run_name
            gmet["period"] = pname
            gmet["gleam_version"] = gleam_version
            gmet["gleam_dlat_deg"] = dlat_g
            gmet["gleam_dlon_deg"] = dlon_g
            gmet["min_lis_land_cov_frac"] = 0.5
            gleam_rows.append(gmet)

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
    print(f"[OK] Écrit : {out_gleam} ({len(df_gleam)} lignes) en {time.time()-t0:.1f}s")

    df_audit = pd.read_csv(os.path.join(REPORTS_DIR, "phase4_ascat_raw_audit_2019.csv"))

    out_md = os.path.join(REPORTS_DIR, "phase4_corrected_satellites_report.md")
    lines = [
        "# Bloc 3 — Diagnostics satellitaires indépendants complémentaires (ASCAT brut & GLEAM natif 0,1°) — 2019",
        "",
        "- Statut : diagnostic post hoc complémentaire, non décisionnel (ne remplace pas les fichiers de la Décision 16).",
        "- Pré-enregistrement : `docs/decisions.md` (commit `a3fe4a8`).",
        "",
        "## 3a. ASCAT SWI T=20 — Audit des fichiers bruts et statut de l'assertion appariée",
        "",
        "- **Statut calcul apparié 5 runs (`scripts/25_phase4_corrected_ascat_gleam.py`)** : arrêté conformément aux Règles 7 et 8 après 2 échecs (`8473313` : dimension 2D de `SSF` dans ASCAT V4.0.1 ; `8475003` : échec d'assertion sur `DA_nocdf MAM`, `median_r_paired = 0.678805` vs `0.626767` dans `reports/phase4_ascat_check.csv`, écart `5.204e-2`, alors que `DA_nocdf DJF` concordait à `< 1e-6`).",
        "- **Audit des 365 fichiers bruts ASCAT 2019 (`reports/phase4_ascat_raw_audit_2019.csv`, produit par le job `8475003`)** :",
        "",
        "| Période | Jours | V4.0.1 / V3.1.1 | SWI valide (%) | SWI Fill=255 (%) | QFLAG=0 (%) | QFLAG 1–49 (%) | QFLAG ≥50 (%) | SSF Unfrozen=1 (%) | Médiane j valides brut 0,1° | Médiane j valides cache 0,05° |",
        "|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for _, r in df_audit.iterrows():
        lines.append(
            f"| {r['period']} | {int(r['n_days'])} | {int(r['n_files_v401'])}/{int(r['n_files_v311'])} | "
            f"{r['raw_swi_valid_pct']:.2f} | {r['raw_swi_fill255_pct']:.2f} | "
            f"{r['raw_qflag_eq0_pct']:.2f} | {r['raw_qflag_1_to_49_pct']:.2f} | {r['raw_qflag_50_to_200_pct']:.2f} | "
            f"{r['raw_ssf_unfrozen1_pct']:.2f} | {r['median_valid_days_native_0p1']:.1f} | {r['median_valid_days_cache_0p05_eval']:.1f} |"
        )

    lines.extend([
        "",
        "## 3b. GLEAM v4.3a sur grille native 0,1° (`reports/phase4_gleam_native_2019.csv`)",
        "",
        f"- Fichier utilisé : `{s25.GLEAM_CROP_NC}`, vérifié identique bit-à-bit (`max_diff={max_gleam_diff:.1e}`) au fichier brut `{s25.GLEAM_RAW_V43A_NC}`.",
        f"- Version : `GLEAM v{gleam_version}`, grille native `{dlat_g:.2f}° × {dlon_g:.2f}°` (`{g_et.shape[1]} × {g_et.shape[2]}`), axe temps `{g_time_units}`, référence : `{gleam_ref1}`.",
        "- Agrégation : moyenne conservatrice pondérée par aire sphérique de `Evap_tavg` Noah-MP (0,05°) vers les mailles GLEAM natives (0,10°), seuil de recouvrement terre `>= 0.5`, appariement par date explicite `YYYY-MM-DD` (365/365 jours).",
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
