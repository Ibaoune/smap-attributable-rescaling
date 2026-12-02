#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/30_bouregreg_gleam_et_and_obs_balance_2019.py

Diagnostic post hoc, non décisionnel, pré-enregistré dans docs/decisions.md
(commit dbcf277) :
  « ET de GLEAM et bilan observé sur les bassins du Bouregreg »

1. Calcule l'ET de GLEAM v4.3a sur sa grille native 0,1° (même fichier et même
   méthode d'intersection d'aires sphériques que scripts/25b_phase4_gleam_native_2019.py)
   en moyenne mensuelle et annuelle 2019 sur b_l_chafia, b_s_jabeur et b_a_loudah,
   pondérée par l'aire d'intersection de chaque maille GLEAM avec le masque HyMAP
   du bassin issu de data/interim/bouregreg_upstream_masks.nc, et rapporte la
   couverture en surface par bassin.
2. Compare avec l'ET mensuelle et annuelle de OL_p1, ENS_OL_2019, DA_nocdf,
   DA_cdftrain et DA_v2 sur les mêmes bassins (assertion obligatoire <= 1e-6
   contre reports/phase4_budget_components_2019.csv et contre
   reports/phase4_applied_water_bouregreg_2019.csv).
3. Convertit le débit journalier observé 2019 (obs_daily.csv utilisé par le script 12)
   en lame d'eau mensuelle et annuelle (mm) sur A_grarea
   (reports/phase4_bouregreg_masks_summary.csv), calcule P - Q_obs et compare
   avec ET_GLEAM et l'ET de chaque run.

Sorties :
  - reports/phase4_bouregreg_et_check_2019.csv
  - reports/phase4_bouregreg_et_check_2019_report.md
"""

import os
import time
import datetime
import importlib.util

import numpy as np
import pandas as pd
import netCDF4 as nc

WORKSPACE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
REPORTS_DIR = os.path.join(WORKSPACE, "reports")

SCRIPT22_PATH = os.path.join(WORKSPACE, "scripts", "22_applied_water_bouregreg_and_components.py")
SCRIPT25_PATH = os.path.join(WORKSPACE, "scripts", "25_phase4_corrected_ascat_gleam.py")

MASKS_NC = os.path.join(WORKSPACE, "data/interim/bouregreg_upstream_masks.nc")
MASKS_SUMMARY_CSV = os.path.join(REPORTS_DIR, "phase4_bouregreg_masks_summary.csv")
BUDGET_COMP_CSV = os.path.join(REPORTS_DIR, "phase4_budget_components_2019.csv")
APPLIED_BOUREG_CSV = os.path.join(REPORTS_DIR, "phase4_applied_water_bouregreg_2019.csv")

OUT_CSV = os.path.join(REPORTS_DIR, "phase4_bouregreg_et_check_2019.csv")
OUT_MD = os.path.join(REPORTS_DIR, "phase4_bouregreg_et_check_2019_report.md")

BASINS = ["b_l_chafia", "b_s_jabeur", "b_a_loudah"]
ALL_RUNS = ["OL_p1", "ENS_OL_2019", "DA_nocdf", "DA_cdftrain", "DA_v2"]
ENS_RUNS = ["ENS_OL_2019", "DA_nocdf", "DA_cdftrain", "DA_v2"]
TOL = 1e-6


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def build_gleam_basin_weights(g_lat, g_lon, h_lat_2d, h_lon_2d, basin_mask_h, area_sph_h_m2, r_earth_m):
    """
    Pour un masque HyMAP binaire (120, 180) à résolution 0.05°, calcule l'aire
    sphérique exacte d'intersection a_ij entre chaque maille GLEAM 0.1° (gi, gj)
    et l'union des mailles HyMAP du bassin.

    Retourne :
      - list of (gi, gj, inter_area_m2, frac_of_gleam_cell)
      - total_basin_sph_area_m2
    """
    h_lat_1d = h_lat_2d[:, 0]
    h_lon_1d = h_lon_2d[0, :]
    assert float(np.max(np.abs(h_lat_2d - h_lat_1d[:, None]))) < 1e-5
    assert float(np.max(np.abs(h_lon_2d - h_lon_1d[None, :]))) < 1e-5

    d_h_med = float(np.median(np.abs(np.diff(h_lat_1d))))
    d_g_med = float(np.median(np.abs(np.diff(g_lat))))
    assert abs(d_h_med - 0.05) < 1e-4, f"d_h inattendu : {d_h_med}"
    assert abs(d_g_med - 0.10) < 1e-4, f"d_g inattendu : {d_g_med}"

    # Pas nominal exact 0.05° utilisé pour area_sph_hymap_m2 dans scripts/21_build_bouregreg_masks.py
    d_h = 0.05
    h_lat_s = h_lat_1d - 0.5 * d_h
    h_lat_n = h_lat_1d + 0.5 * d_h
    h_lon_w = h_lon_1d - 0.5 * d_h
    h_lon_e = h_lon_1d + 0.5 * d_h

    # Bords contigus exacts des mailles GLEAM (partition sans trou ni recouvrement)
    def _contiguous_edges(centers):
        e = np.empty(len(centers) + 1, dtype=np.float64)
        e[1:-1] = 0.5 * (centers[:-1] + centers[1:])
        e[0] = centers[0] - 0.5 * (centers[1] - centers[0])
        e[-1] = centers[-1] + 0.5 * (centers[-1] - centers[-2])
        return e

    g_lat_edges = _contiguous_edges(g_lat)
    g_lon_edges = _contiguous_edges(g_lon)

    basin_bool = (basin_mask_h == 1)
    total_basin_sph_m2 = float(np.sum(area_sph_h_m2[basin_bool]))

    entries = []
    for gi in range(len(g_lat)):
        glat_s = min(g_lat_edges[gi], g_lat_edges[gi + 1])
        glat_n = max(g_lat_edges[gi], g_lat_edges[gi + 1])

        ov_lat_s = np.maximum(h_lat_s, glat_s)
        ov_lat_n = np.minimum(h_lat_n, glat_n)
        r_cand = np.where(ov_lat_n > ov_lat_s + 1e-12)[0]
        if len(r_cand) == 0:
            continue

        for gj in range(len(g_lon)):
            glon_w = min(g_lon_edges[gj], g_lon_edges[gj + 1])
            glon_e = max(g_lon_edges[gj], g_lon_edges[gj + 1])
            g_area = (r_earth_m ** 2) * np.deg2rad(glon_e - glon_w) * (
                np.sin(np.deg2rad(glat_n)) - np.sin(np.deg2rad(glat_s))
            )

            ov_lon_w = np.maximum(h_lon_w, glon_w)
            ov_lon_e = np.minimum(h_lon_e, glon_e)
            c_cand = np.where(ov_lon_e > ov_lon_w + 1e-12)[0]
            if len(c_cand) == 0:
                continue

            inter_a = 0.0
            for r in r_cand:
                dsin = np.sin(np.deg2rad(ov_lat_n[r])) - np.sin(np.deg2rad(ov_lat_s[r]))
                for c in c_cand:
                    if not basin_bool[r, c]:
                        continue
                    dlon_r = np.deg2rad(ov_lon_e[c] - ov_lon_w[c])
                    a = (r_earth_m ** 2) * dlon_r * dsin
                    if a > 0.0:
                        inter_a += a
            if inter_a > 0.0:
                entries.append((gi, gj, inter_a, inter_a / g_area))

    sum_inter = sum(e[2] for e in entries)
    rel_err = abs(sum_inter - total_basin_sph_m2) / total_basin_sph_m2
    assert rel_err < 1e-9, f"Conservation d'aire d'intersection non vérifiée : rel_err={rel_err:.3e}"
    return entries, total_basin_sph_m2


def df_to_md(df):
    cols = list(df.columns)
    lines = [
        "| " + " | ".join(cols) + " |",
        "| " + " | ".join(["---"] * len(cols)) + " |",
    ]
    for _, row in df.iterrows():
        lines.append("| " + " | ".join(str(row[c]) for c in cols) + " |")
    return "\n".join(lines)


def main():
    t0 = time.time()
    os.makedirs(REPORTS_DIR, exist_ok=True)

    s22 = load_module("s22_budget", SCRIPT22_PATH)
    s25 = load_module("s25_sat", SCRIPT25_PATH)
    obs_daily_csv = os.path.join(s22.P1_DIR, "data/streamflow_clean/obs_daily.csv")

    # 1. Lecture GLEAM v4.3a grille native 0.1° + vérification bit-à-bit (identique à scripts/25b)
    with nc.Dataset(s25.GLEAM_CROP_NC, "r") as ds_g:
        g_et = np.asarray(ds_g.variables["et_reference"][:].filled(np.nan), dtype=np.float64)
        g_lat = np.asarray(ds_g.variables["lat"][:], dtype=np.float64)
        g_lon = np.asarray(ds_g.variables["lon"][:], dtype=np.float64)
        g_time = np.asarray(ds_g.variables["time"][:], dtype=int)
        g_time_units = ds_g.variables["time"].units
    g_dates = [(datetime.date(2019, 1, 1) + datetime.timedelta(days=int(i))).strftime("%Y-%m-%d") for i in g_time]
    assert len(g_dates) == 365 and g_dates[0] == "2019-01-01" and g_dates[-1] == "2019-12-31"
    g_months = np.array([int(d[5:7]) for d in g_dates])

    with nc.Dataset(s25.GLEAM_RAW_V43A_NC, "r") as ds_raw:
        gleam_version = str(getattr(ds_raw, "Version", "unknown"))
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
    assert max_gleam_diff == 0.0, f"GLEAM diff={max_gleam_diff}"
    print(f"[CHECK GLEAM] Version={gleam_version}, shape={g_et.shape}, max_diff_vs_raw={max_gleam_diff:.1e}")

    # 2. Intersection GLEAM 0.1° x masques HyMAP des 3 bassins du Bouregreg
    with nc.Dataset(MASKS_NC, "r") as ds_m:
        h_lat = np.asarray(ds_m["lat_hymap"][:], dtype=np.float64)
        h_lon = np.asarray(ds_m["lon_hymap"][:], dtype=np.float64)
        area_sph_h = np.asarray(ds_m["area_sph_hymap_m2"][:], dtype=np.float64)
        basin_masks_h = {sid: np.asarray(ds_m[f"mask_hymap_{sid}"][:], dtype=np.int8) for sid in BASINS}

    gleam_basin = {}
    gleam_cov_meta = {}
    for sid in BASINS:
        entries, a_tot_sph = build_gleam_basin_weights(
            g_lat, g_lon, h_lat, h_lon, basin_masks_h[sid], area_sph_h, s25.R_EARTH_M
        )
        gis = np.array([e[0] for e in entries], dtype=int)
        gjs = np.array([e[1] for e in entries], dtype=int)
        areas = np.array([e[2] for e in entries], dtype=np.float64)
        fracs = np.array([e[3] for e in entries], dtype=np.float64)

        # (365, n_cells)
        vals = g_et[:, gis, gjs]
        valid = np.isfinite(vals)
        w_valid = np.where(valid, areas[None, :], 0.0)
        w_sum = w_valid.sum(axis=1)
        assert np.all(w_sum > 0.0), f"{sid}: jours sans aucune maille GLEAM valide"

        daily_et_area = np.nansum(np.where(valid, vals, 0.0) * areas[None, :], axis=1) / w_sum
        daily_cov = w_sum / a_tot_sph

        # Contrôle de sensibilité : pondération par fraction seule f_ij vs aire a_ij = f_ij * A_g
        f_valid = np.where(valid, fracs[None, :], 0.0)
        daily_et_frac = np.nansum(np.where(valid, vals, 0.0) * fracs[None, :], axis=1) / f_valid.sum(axis=1)
        diff_area_vs_frac_ann = float(daily_et_area.sum() - daily_et_frac.sum())

        n_cells_int = len(entries)
        n_cells_always_valid = int(np.all(valid, axis=0).sum())
        n_cells_any_valid = int(np.any(valid, axis=0).sum())
        print(
            f"[GLEAM {sid}] cells_intersect={n_cells_int}, always_valid={n_cells_always_valid}, "
            f"cov_min={daily_cov.min():.6f}, cov_mean={daily_cov.mean():.6f}, "
            f"ET_ann_area={daily_et_area.sum():.3f} mm, diff(area-frac)={diff_area_vs_frac_ann:+.4f} mm"
        )

        gleam_cov_meta[sid] = {
            "n_gleam_cells_intersect": n_cells_int,
            "n_gleam_cells_valid_all_days": n_cells_always_valid,
            "n_gleam_cells_valid_any_day": n_cells_any_valid,
            "basin_sph_area_km2": a_tot_sph / 1e6,
            "annual_diff_area_vs_frac_mm": diff_area_vs_frac_ann,
        }
        gleam_basin[sid] = {"daily_et": daily_et_area, "daily_cov": daily_cov}

    # 3. Flux mensuels et annuels des 5 runs LIS sur les 3 bassins (méthode exacte de scripts/22)
    land_mask = s22.ed16.load_domain_mask(s22.DOMAIN_FILE)
    zone_weights = s22.load_zone_weights_on_land(land_mask)
    # Restreindre aux 3 bassins du Bouregreg pour ne pas calculer Domain inutilement
    basin_weights = {sid: zone_weights[sid] for sid in BASINS}

    fluxes = {}
    for run_name in ALL_RUNS:
        print(f"[INFO] Lecture flux LIS_HIST 2019 : {run_name}")
        fluxes[run_name] = s22.collect_daily_fluxes_by_zone(run_name, land_mask, basin_weights)

    # 4. Assertions obligatoires à 1e-6 contre phase4_budget_components_2019.csv et phase4_applied_water_bouregreg_2019.csv
    df_comp_ref = pd.read_csv(BUDGET_COMP_CSV)
    df_app_ref = pd.read_csv(APPLIED_BOUREG_CSV)

    max_err_comp = 0.0
    for sid in BASINS:
        for run_name in ALL_RUNS:
            et_ann = sum(fluxes[run_name][sid][m]["ET"] for m in range(1, 13))
            p_ann = sum(fluxes[run_name][sid][m]["P"] for m in range(1, 13))
            ref_row = df_comp_ref[
                (df_comp_ref["zone"] == sid)
                & (df_comp_ref["period"] == "2019-Annual")
                & (df_comp_ref["run"] == run_name)
            ].iloc[0]
            e_et = abs(et_ann - float(ref_row["ET_mm"]))
            e_p = abs(p_ann - float(ref_row["P_mm"]))
            max_err_comp = max(max_err_comp, e_et, e_p)
            assert e_et <= TOL, f"ET mismatch vs budget_components {sid}/{run_name}: {et_ann} vs {ref_row['ET_mm']}"
            assert e_p <= TOL, f"P mismatch vs budget_components {sid}/{run_name}: {p_ann} vs {ref_row['P_mm']}"
    print(f"[ASSERT OK] 5 runs x 3 bassins (ET & P annuels) vs {BUDGET_COMP_CSV} : max_err={max_err_comp:.3e} <= {TOL:.0e}")

    max_err_mon = 0.0
    for sid in BASINS:
        for run_name in ENS_RUNS:
            for m in range(1, 13):
                pstr = f"2019-{m:02d}"
                ref_row = df_app_ref[
                    (df_app_ref["zone"] == sid)
                    & (df_app_ref["period"] == pstr)
                    & (df_app_ref["run"] == run_name)
                ].iloc[0]
                e_et = abs(fluxes[run_name][sid][m]["ET"] - float(ref_row["ET_mm"]))
                e_p = abs(fluxes[run_name][sid][m]["P"] - float(ref_row["P_mm"]))
                max_err_mon = max(max_err_mon, e_et, e_p)
                assert e_et <= TOL, f"Monthly ET mismatch {sid}/{run_name}/{pstr}"
                assert e_p <= TOL, f"Monthly P mismatch {sid}/{run_name}/{pstr}"
    print(f"[ASSERT OK] 4 runs d'ensemble x 3 bassins x 12 mois vs {APPLIED_BOUREG_CSV} : max_err={max_err_mon:.3e} <= {TOL:.0e}")

    # 5. Bilan observé : débit observé 2019 (obs_daily.csv) -> lame d'eau sur A_grarea
    df_masks_sum = pd.read_csv(MASKS_SUMMARY_CSV).set_index("station_id")
    df_obs = pd.read_csv(obs_daily_csv)

    obs_by_basin = {}
    for sid in BASINS:
        a_grarea_km2 = float(df_masks_sum.loc[sid, "area_hymap_grarea_km2"])
        sub = df_obs[
            (df_obs["station_id"] == sid)
            & (df_obs["date"] >= "2019-01-01")
            & (df_obs["date"] <= "2019-12-31")
        ].dropna(subset=["q_m3s"]).sort_values("date")
        assert len(sub) == 365, f"{sid}: {len(sub)} jours observés en 2019 (attendu 365)"
        sub["month"] = sub["date"].str.slice(5, 7).astype(int)

        # Conversion : 1 m3/s * 86400 s / (A_km2 * 1e6 m2) * 1000 mm/m = 0.0864 / A_km2 mm/j
        factor = 86400.0 / (a_grarea_km2 * 1e3)
        obs_by_basin[sid] = {"a_grarea_km2": a_grarea_km2, "months": {}}
        sum_q_mm = 0.0
        for m in range(1, 13):
            sm = sub[sub["month"] == m]["q_m3s"].to_numpy(dtype=np.float64)
            q_mm = float(sm.sum() * factor)
            obs_by_basin[sid]["months"][m] = {
                "n_days": len(sm),
                "q_mean_m3s": float(sm.mean()),
                "q_mm": q_mm,
            }
            sum_q_mm += q_mm

        q_ann_arr = sub["q_m3s"].to_numpy(dtype=np.float64)
        q_ann_mm = float(q_ann_arr.mean() * len(q_ann_arr) * factor)
        assert abs(q_ann_mm - sum_q_mm) < 1e-12
        obs_by_basin[sid]["annual"] = {
            "n_days": len(q_ann_arr),
            "q_mean_m3s": float(q_ann_arr.mean()),
            "q_mm": q_ann_mm,
        }
        print(f"[OBS {sid}] A_grarea={a_grarea_km2:.2f} km2 | Q_mean={q_ann_arr.mean():.4f} m3/s | Q_obs={q_ann_mm:.3f} mm/an")

    # 6. Assemblage CSV complet (3 bassins x 13 périodes = 39 lignes)
    rows = []
    for sid in BASINS:
        a_grarea_km2 = obs_by_basin[sid]["a_grarea_km2"]
        meta_g = gleam_cov_meta[sid]

        for m in list(range(1, 13)) + [0]:
            if m > 0:
                pstr = f"2019-{m:02d}"
                sel_m = (g_months == m)
                n_days = int(sel_m.sum())
                et_g = float(gleam_basin[sid]["daily_et"][sel_m].sum())
                cov_g = float(gleam_basin[sid]["daily_cov"][sel_m].mean())
                cov_g_min = float(gleam_basin[sid]["daily_cov"][sel_m].min())
                et_runs = {r: float(fluxes[r][sid][m]["ET"]) for r in ALL_RUNS}
                p_ol = float(fluxes["OL_p1"][sid][m]["P"])
                p_ens = float(fluxes["ENS_OL_2019"][sid][m]["P"])
                q_m3s = obs_by_basin[sid]["months"][m]["q_mean_m3s"]
                q_mm = obs_by_basin[sid]["months"][m]["q_mm"]
            else:
                pstr = "2019-Annual"
                n_days = 365
                et_g = float(gleam_basin[sid]["daily_et"].sum())
                cov_g = float(gleam_basin[sid]["daily_cov"].mean())
                cov_g_min = float(gleam_basin[sid]["daily_cov"].min())
                et_runs = {r: float(sum(fluxes[r][sid][mm]["ET"] for mm in range(1, 13))) for r in ALL_RUNS}
                p_ol = float(sum(fluxes["OL_p1"][sid][mm]["P"] for mm in range(1, 13)))
                p_ens = float(sum(fluxes["ENS_OL_2019"][sid][mm]["P"] for mm in range(1, 13)))
                q_m3s = obs_by_basin[sid]["annual"]["q_mean_m3s"]
                q_mm = obs_by_basin[sid]["annual"]["q_mm"]

            p_minus_q_ol = p_ol - q_mm
            p_minus_q_ens = p_ens - q_mm

            rec = {
                "basin": sid,
                "period": pstr,
                "n_days": n_days,
                "A_grarea_km2": a_grarea_km2,
                "A_sph_km2": meta_g["basin_sph_area_km2"],
                "gleam_version": gleam_version,
                "n_gleam_cells_intersect": meta_g["n_gleam_cells_intersect"],
                "n_gleam_cells_valid_all_days": meta_g["n_gleam_cells_valid_all_days"],
                "gleam_area_cov_mean_frac": cov_g,
                "gleam_area_cov_min_frac": cov_g_min,
                "P_OL_p1_mm": p_ol,
                "P_ENS_OL_mm": p_ens,
                "Q_obs_mean_m3s": q_m3s,
                "Q_obs_mm": q_mm,
                "P_minus_Qobs_OL_p1_mm": p_minus_q_ol,
                "P_minus_Qobs_ENS_OL_mm": p_minus_q_ens,
                "ET_GLEAM_mm": et_g,
                "ET_OL_p1_mm": et_runs["OL_p1"],
                "ET_ENS_OL_2019_mm": et_runs["ENS_OL_2019"],
                "ET_DA_nocdf_mm": et_runs["DA_nocdf"],
                "ET_DA_cdftrain_mm": et_runs["DA_cdftrain"],
                "ET_DA_v2_mm": et_runs["DA_v2"],
                "ET_GLEAM_minus_P_Qobs_OL_mm": et_g - p_minus_q_ol,
                "ET_OL_p1_minus_GLEAM_mm": et_runs["OL_p1"] - et_g,
                "ET_ENS_OL_minus_GLEAM_mm": et_runs["ENS_OL_2019"] - et_g,
                "ET_DA_nocdf_minus_GLEAM_mm": et_runs["DA_nocdf"] - et_g,
                "ET_DA_cdftrain_minus_GLEAM_mm": et_runs["DA_cdftrain"] - et_g,
                "ET_DA_v2_minus_GLEAM_mm": et_runs["DA_v2"] - et_g,
                "ET_OL_p1_minus_P_Qobs_OL_mm": et_runs["OL_p1"] - p_minus_q_ol,
                "ET_ENS_OL_minus_P_Qobs_ENS_mm": et_runs["ENS_OL_2019"] - p_minus_q_ens,
                "ET_DA_nocdf_minus_P_Qobs_ENS_mm": et_runs["DA_nocdf"] - p_minus_q_ens,
                "ET_DA_cdftrain_minus_P_Qobs_ENS_mm": et_runs["DA_cdftrain"] - p_minus_q_ens,
                "ET_DA_v2_minus_P_Qobs_ENS_mm": et_runs["DA_v2"] - p_minus_q_ens,
            }
            rows.append(rec)

    df_out = pd.DataFrame(rows)
    df_out.to_csv(OUT_CSV, index=False)
    print(f"[OK] Écrit : {OUT_CSV} ({len(df_out)} lignes) en {time.time() - t0:.1f}s")

    # 7. Rapport Markdown factuel (aucun chiffre en dur, aucune phrase interprétative)
    ann = df_out[df_out["period"] == "2019-Annual"].copy()
    md = [
        "# ET de GLEAM v4.3a et bilan observé sur les bassins du Bouregreg (2019)\n",
        f"- **Date de génération :** {datetime.date.today().isoformat()}",
        "- **Statut :** Diagnostic post hoc, non décisionnel (pré-enregistré dans `docs/decisions.md`, commit `dbcf277`). Les verdicts des Décisions 15 et 16 restent inchangés.",
        f"- **GLEAM :** version `v{gleam_version}`, grille native `0.10° × 0.10°`, fichier `{s25.GLEAM_CROP_NC}` vérifié bit-à-bit (`max_diff={max_gleam_diff:.1e}`) contre `{s25.GLEAM_RAW_V43A_NC}`.",
        f"- **Assertions de reproduction :** écart maximal annuel (5 runs × 3 bassins, ET et P) vs `reports/phase4_budget_components_2019.csv` = `{max_err_comp:.3e}` (`<= {TOL:.0e}`) ; écart maximal mensuel (4 runs d'ensemble × 3 bassins × 12 mois) vs `reports/phase4_applied_water_bouregreg_2019.csv` = `{max_err_mon:.3e}` (`<= {TOL:.0e}`).",
        "- **Sortie CSV :** `reports/phase4_bouregreg_et_check_2019.csv`\n",
        "## 1. Couverture spatiale GLEAM et surfaces de bassin\n",
    ]

    t_cov = pd.DataFrame({
        "Bassin": ann["basin"],
        "A_grarea (km2)": ann["A_grarea_km2"].map(lambda v: f"{v:.2f}"),
        "A_sph (km2)": ann["A_sph_km2"].map(lambda v: f"{v:.2f}"),
        "Mailles_GLEAM_intersect": ann["n_gleam_cells_intersect"].astype(int),
        "Mailles_GLEAM_valides_365j": ann["n_gleam_cells_valid_all_days"].astype(int),
        "Couverture_moy_frac": ann["gleam_area_cov_mean_frac"].map(lambda v: f"{v:.6f}"),
        "Couverture_min_frac": ann["gleam_area_cov_min_frac"].map(lambda v: f"{v:.6f}"),
    })
    md.append(df_to_md(t_cov))
    md.append("")

    md.append("## 2. Synthèse annuelle 2019 par bassin (mm/an)\n")
    t_ann = pd.DataFrame({
        "Bassin": ann["basin"],
        "P_OL_p1": ann["P_OL_p1_mm"].map(lambda v: f"{v:.2f}"),
        "P_ENS_OL": ann["P_ENS_OL_mm"].map(lambda v: f"{v:.2f}"),
        "Q_obs_moy (m3/s)": ann["Q_obs_mean_m3s"].map(lambda v: f"{v:.4f}"),
        "Q_obs": ann["Q_obs_mm"].map(lambda v: f"{v:.2f}"),
        "P-Q_obs (OL)": ann["P_minus_Qobs_OL_p1_mm"].map(lambda v: f"{v:.2f}"),
        "P-Q_obs (ENS)": ann["P_minus_Qobs_ENS_OL_mm"].map(lambda v: f"{v:.2f}"),
        "ET_GLEAM": ann["ET_GLEAM_mm"].map(lambda v: f"{v:.2f}"),
        "ET_OL_p1": ann["ET_OL_p1_mm"].map(lambda v: f"{v:.2f}"),
        "ET_ENS_OL": ann["ET_ENS_OL_2019_mm"].map(lambda v: f"{v:.2f}"),
        "ET_DA_nocdf": ann["ET_DA_nocdf_mm"].map(lambda v: f"{v:.2f}"),
        "ET_DA_cdftrain": ann["ET_DA_cdftrain_mm"].map(lambda v: f"{v:.2f}"),
        "ET_DA_v2": ann["ET_DA_v2_mm"].map(lambda v: f"{v:.2f}"),
    })
    md.append(df_to_md(t_ann))
    md.append("")

    md.append("## 3. Écarts annuels 2019 par rapport à `ET_GLEAM` et à `P - Q_obs` (mm/an)\n")
    t_diff = pd.DataFrame({
        "Bassin": ann["basin"],
        "ET_GLEAM - (P-Q_obs_OL)": ann["ET_GLEAM_minus_P_Qobs_OL_mm"].map(lambda v: f"{v:+.2f}"),
        "OL_p1 - GLEAM": ann["ET_OL_p1_minus_GLEAM_mm"].map(lambda v: f"{v:+.2f}"),
        "ENS_OL - GLEAM": ann["ET_ENS_OL_minus_GLEAM_mm"].map(lambda v: f"{v:+.2f}"),
        "DA_nocdf - GLEAM": ann["ET_DA_nocdf_minus_GLEAM_mm"].map(lambda v: f"{v:+.2f}"),
        "DA_cdftrain - GLEAM": ann["ET_DA_cdftrain_minus_GLEAM_mm"].map(lambda v: f"{v:+.2f}"),
        "DA_v2 - GLEAM": ann["ET_DA_v2_minus_GLEAM_mm"].map(lambda v: f"{v:+.2f}"),
        "OL_p1 - (P-Q_obs)": ann["ET_OL_p1_minus_P_Qobs_OL_mm"].map(lambda v: f"{v:+.2f}"),
        "ENS_OL - (P-Q_obs)": ann["ET_ENS_OL_minus_P_Qobs_ENS_mm"].map(lambda v: f"{v:+.2f}"),
        "DA_nocdf - (P-Q_obs)": ann["ET_DA_nocdf_minus_P_Qobs_ENS_mm"].map(lambda v: f"{v:+.2f}"),
        "DA_cdftrain - (P-Q_obs)": ann["ET_DA_cdftrain_minus_P_Qobs_ENS_mm"].map(lambda v: f"{v:+.2f}"),
        "DA_v2 - (P-Q_obs)": ann["ET_DA_v2_minus_P_Qobs_ENS_mm"].map(lambda v: f"{v:+.2f}"),
    })
    md.append(df_to_md(t_diff))
    md.append("")

    md.append("## 4. Séries mensuelles 2019 par bassin (mm/mois)\n")
    for sid in BASINS:
        md.append(f"### `{sid}`\n")
        sub = df_out[(df_out["basin"] == sid) & (df_out["period"] != "2019-Annual")].copy()
        t_m = pd.DataFrame({
            "Mois": sub["period"],
            "P_OL": sub["P_OL_p1_mm"].map(lambda v: f"{v:.2f}"),
            "Q_obs": sub["Q_obs_mm"].map(lambda v: f"{v:.2f}"),
            "P-Q_obs (OL)": sub["P_minus_Qobs_OL_p1_mm"].map(lambda v: f"{v:.2f}"),
            "ET_GLEAM": sub["ET_GLEAM_mm"].map(lambda v: f"{v:.2f}"),
            "ET_OL_p1": sub["ET_OL_p1_mm"].map(lambda v: f"{v:.2f}"),
            "ET_ENS_OL": sub["ET_ENS_OL_2019_mm"].map(lambda v: f"{v:.2f}"),
            "ET_DA_nocdf": sub["ET_DA_nocdf_mm"].map(lambda v: f"{v:.2f}"),
            "ET_DA_cdftrain": sub["ET_DA_cdftrain_mm"].map(lambda v: f"{v:.2f}"),
            "ET_DA_v2": sub["ET_DA_v2_mm"].map(lambda v: f"{v:.2f}"),
        })
        md.append(df_to_md(t_m))
        md.append("")

    with open(OUT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(md))
    print(f"[OK] Écrit : {OUT_MD}")


if __name__ == "__main__":
    main()
