#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/21_build_bouregreg_masks.py

Délimitation des bassins amont des 3 stations du Bouregreg (b_l_chafia, b_s_jabeur, b_a_loudah)
en important directement get_catchment_cells depuis :
  NoahMP_Morocco/experiments/NorthMor/routing/scripts/diagnostic_lalla_chafia_flux.py
(sans le modifier).

Écrit les masques HyMAP (120x180) et les poids/masques correspondants sur la grille LIS (121x181)
dans : data/interim/bouregreg_upstream_masks.nc
Écrit la table de contrôle des surfaces dans : reports/phase4_bouregreg_masks_summary.csv
"""

import os
import sys
import importlib.util

import numpy as np
import pandas as pd
import netCDF4 as nc

WORKSPACE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
P1_DIR = "/home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/NoahMP_Morocco"
DIAG_FLUX_PATH = os.path.join(P1_DIR, "experiments/NorthMor/routing/scripts/diagnostic_lalla_chafia_flux.py")
LDT_HYMAP_NC = os.path.join(P1_DIR, "experiments/NorthMor/routing/ldt_hymap/lis_input_corrigee.d01.nc")
LIS_DOMAIN_NC = os.path.join(P1_DIR, "data/lis_input/lis_input_NorthMor_5km.nc")
STATIONS_CSV = os.path.join(P1_DIR, "experiments/NorthMor/routing/stations/hymap_stations_pairing.csv")

OUT_NC = os.path.join(WORKSPACE, "data/interim/bouregreg_upstream_masks.nc")
OUT_CSV = os.path.join(WORKSPACE, "reports/phase4_bouregreg_masks_summary.csv")
TARGET_STATIONS = ["b_l_chafia", "b_s_jabeur", "b_a_loudah"]
R_EARTH_M = 6371000.0


def load_get_catchment_cells():
    spec = importlib.util.spec_from_file_location("diagnostic_lalla_chafia_flux", DIAG_FLUX_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.get_catchment_cells


def compute_spherical_cell_area_m2(lat_2d, dlat=0.05, dlon=0.05):
    """Aire géodésique sphérique (R = 6371 km) de chaque maille (dlat x dlon)."""
    phi1 = np.deg2rad(lat_2d - 0.5 * dlat)
    phi2 = np.deg2rad(lat_2d + 0.5 * dlat)
    dlon_rad = np.deg2rad(dlon)
    return (R_EARTH_M ** 2) * dlon_rad * (np.sin(phi2) - np.sin(phi1))


def main():
    os.makedirs(os.path.dirname(OUT_NC), exist_ok=True)
    os.makedirs(os.path.dirname(OUT_CSV), exist_ok=True)

    get_catchment_cells = load_get_catchment_cells()
    df_st = pd.read_csv(STATIONS_CSV)

    with nc.Dataset(LDT_HYMAP_NC, "r") as ds_h:
        lat_h = np.asarray(ds_h["lat"][:], dtype=np.float64)        # (120, 180)
        lon_h = np.asarray(ds_h["lon"][:], dtype=np.float64)        # (120, 180)
        grarea_h = np.asarray(ds_h["HYMAP_grid_area"][:].filled(0.0), dtype=np.float64)
        drain_h = np.asarray(ds_h["HYMAP_drain_area"][:].filled(0.0), dtype=np.float64)

    with nc.Dataset(LIS_DOMAIN_NC, "r") as ds_l:
        lat_l = np.asarray(ds_l["lat"][:], dtype=np.float64)        # (121, 181)
        lon_l = np.asarray(ds_l["lon"][:], dtype=np.float64)        # (121, 181)
        landmask_l = (np.asarray(ds_l["LANDMASK"][:]) == 1)

    assert lat_h.shape == (120, 180), f"Forme grille HyMAP inattendue : {lat_h.shape}"
    assert lat_l.shape == (121, 181), f"Forme grille LIS inattendue : {lat_l.shape}"

    # Vérification de l'alignement géométrique exact : centre HyMAP(r,c) = moyenne des 4 nœuds LIS
    max_lat_err = float(np.max(np.abs(lat_h - 0.25 * (lat_l[:-1, :-1] + lat_l[:-1, 1:] + lat_l[1:, :-1] + lat_l[1:, 1:]))))
    max_lon_err = float(np.max(np.abs(lon_h - 0.25 * (lon_l[:-1, :-1] + lon_l[:-1, 1:] + lon_l[1:, :-1] + lon_l[1:, 1:]))))
    print(f"[CHECK] Alignement 4 coins LIS -> centre HyMAP : max_lat_err={max_lat_err:.3e} deg, max_lon_err={max_lon_err:.3e} deg")

    sph_area_h = compute_spherical_cell_area_m2(lat_h, 0.05, 0.05)
    sph_area_l = compute_spherical_cell_area_m2(lat_l, 0.05, 0.05)

    masks_hymap = {}
    weights_lis_sph = {}
    weights_lis_grarea = {}
    corner_counts_lis = {}
    summary_rows = []

    for sid in TARGET_STATIONS:
        row = df_st[df_st["station_id"] == sid].iloc[0]
        out_r = int(row["row_hymap"])
        out_c = int(row["col_hymap"])
        aire_off = float(row["aire_off_km2"]) if pd.notnull(row["aire_off_km2"]) else np.nan
        aire_hymap_csv = float(row["aire_hymap_km2"])

        cat, cat_rows, cat_cols, cat_areas, tot_area_grarea_m2 = get_catchment_cells(
            LDT_HYMAP_NC, outlet_row=out_r, outlet_col=out_c
        )

        m_h = np.zeros((120, 180), dtype=np.int8)
        m_h[cat_rows, cat_cols] = 1
        masks_hymap[sid] = m_h

        area_grarea_km2 = tot_area_grarea_m2 / 1e6
        area_sph_km2 = float(np.sum(sph_area_h[cat_rows, cat_cols])) / 1e6
        area_drain_ldt_km2 = float(drain_h[out_r, out_c]) / 1e6

        # Adjoint exact du stencil bilinéaire à 4 coins utilisé dans remap_runoff et diagnostic_lalla_chafia_flux :
        # X_HyMAP[r, c] = 0.25 * (X_LIS[r, c] + X_LIS[r, c+1] + X_LIS[r+1, c] + X_LIS[r+1, c+1])
        # Pondération par surface sphérique des mailles HyMAP (et variante grarea stockée aussi)
        w_sph = np.zeros((121, 181), dtype=np.float64)
        w_gr = np.zeros((121, 181), dtype=np.float64)
        cnt = np.zeros((121, 181), dtype=np.int8)

        for r, c in cat:
            a_s = sph_area_h[r, c]
            a_g = grarea_h[r, c]
            for dr in (0, 1):
                for dc in (0, 1):
                    w_sph[r + dr, c + dc] += 0.25 * a_s
                    w_gr[r + dr, c + dc] += 0.25 * a_g
                    cnt[r + dr, c + dc] += 1

        # Vérifier que tous les nœuds touchés sont sur LANDMASK == 1
        n_non_land = int(np.sum((cnt > 0) & (~landmask_l)))
        assert n_non_land == 0, f"{sid}: {n_non_land} nœuds LIS hors LANDMASK==1"

        w_sph_norm = w_sph / np.sum(w_sph)
        w_gr_norm = w_gr / np.sum(w_gr)
        weights_lis_sph[sid] = w_sph_norm
        weights_lis_grarea[sid] = w_gr_norm
        corner_counts_lis[sid] = cnt

        n_lis_touch = int(np.sum(cnt > 0))
        n_lis_ge2 = int(np.sum(cnt >= 2))
        n_lis_eq4 = int(np.sum(cnt == 4))
        area_lis_eff_sph_km2 = float(np.sum(w_sph)) / 1e6
        area_lis_ge2_sph_km2 = float(np.sum(sph_area_l[cnt >= 2])) / 1e6

        summary_rows.append({
            "station_id": sid,
            "outlet_row_hymap": out_r,
            "outlet_col_hymap": out_c,
            "n_cells_hymap": len(cat),
            "area_hymap_sph_km2": area_sph_km2,
            "area_hymap_grarea_km2": area_grarea_km2,
            "area_hymap_drain_area_km2": area_drain_ldt_km2,
            "aire_hymap_pairing_csv_km2": aire_hymap_csv,
            "aire_officielle_p1_km2": aire_off,
            "n_nodes_lis_touch_gt0": n_lis_touch,
            "n_nodes_lis_ge2_corners": n_lis_ge2,
            "n_nodes_lis_interior_4_corners": n_lis_eq4,
            "n_nodes_lis_non_land": n_non_land,
            "area_lis_adjoint_sph_km2": area_lis_eff_sph_km2,
            "area_lis_binary_ge2_sph_km2": area_lis_ge2_sph_km2,
        })
        print(
            f"[OK] {sid}: {len(cat)} mailles HyMAP | A_sph={area_sph_km2:.2f} km2 | "
            f"A_grarea={area_grarea_km2:.2f} km2 | HYMAP_drain_area={area_drain_ldt_km2:.2f} km2 | "
            f"nœuds LIS touchés={n_lis_touch} (non_land={n_non_land})"
        )

    # Sauvegarde NetCDF data/interim/bouregreg_upstream_masks.nc
    with nc.Dataset(OUT_NC, "w", format="NETCDF4") as ds:
        ds.title = "Bouregreg upstream catchment masks (HyMAP 120x180 and LIS 121x181 4-corner bilinear adjoint weights)"
        ds.source_method = "NoahMP_Morocco/experiments/NorthMor/routing/scripts/diagnostic_lalla_chafia_flux.py:get_catchment_cells"
        ds.source_ldt = LDT_HYMAP_NC
        ds.source_lis_domain = LIS_DOMAIN_NC
        ds.max_grid_alignment_lat_err_deg = max_lat_err
        ds.max_grid_alignment_lon_err_deg = max_lon_err

        ds.createDimension("north_south_hymap", 120)
        ds.createDimension("east_west_hymap", 180)
        ds.createDimension("north_south_lis", 121)
        ds.createDimension("east_west_lis", 181)

        v = ds.createVariable("lat_hymap", "f8", ("north_south_hymap", "east_west_hymap"))
        v.units = "degrees_north"
        v[:] = lat_h
        v = ds.createVariable("lon_hymap", "f8", ("north_south_hymap", "east_west_hymap"))
        v.units = "degrees_east"
        v[:] = lon_h
        v = ds.createVariable("area_sph_hymap_m2", "f8", ("north_south_hymap", "east_west_hymap"))
        v.units = "m2"
        v[:] = sph_area_h
        v = ds.createVariable("area_grarea_hymap_m2", "f8", ("north_south_hymap", "east_west_hymap"))
        v.units = "m2"
        v[:] = grarea_h

        v = ds.createVariable("lat_lis", "f8", ("north_south_lis", "east_west_lis"))
        v.units = "degrees_north"
        v[:] = lat_l
        v = ds.createVariable("lon_lis", "f8", ("north_south_lis", "east_west_lis"))
        v.units = "degrees_east"
        v[:] = lon_l

        for sid in TARGET_STATIONS:
            vm = ds.createVariable(f"mask_hymap_{sid}", "i1", ("north_south_hymap", "east_west_hymap"))
            vm.long_name = f"HyMAP 120x180 binary upstream mask for {sid}"
            vm[:] = masks_hymap[sid]

            vw = ds.createVariable(f"weight_lis_sph_{sid}", "f8", ("north_south_lis", "east_west_lis"))
            vw.long_name = f"LIS 121x181 normalized 4-corner bilinear adjoint weights (spherical area) for {sid}"
            vw[:] = weights_lis_sph[sid]

            vwg = ds.createVariable(f"weight_lis_grarea_{sid}", "f8", ("north_south_lis", "east_west_lis"))
            vwg.long_name = f"LIS 121x181 normalized 4-corner bilinear adjoint weights (HYMAP_grid_area) for {sid}"
            vwg[:] = weights_lis_grarea[sid]

            vc = ds.createVariable(f"corner_count_lis_{sid}", "i1", ("north_south_lis", "east_west_lis"))
            vc.long_name = f"Number of adjacent HyMAP upstream cells (0..4) sharing each LIS node for {sid}"
            vc[:] = corner_counts_lis[sid]

    pd.DataFrame(summary_rows).to_csv(OUT_CSV, index=False)
    print(f"[OK] Écrit : {OUT_NC}")
    print(f"[OK] Écrit : {OUT_CSV}")


if __name__ == "__main__":
    main()
