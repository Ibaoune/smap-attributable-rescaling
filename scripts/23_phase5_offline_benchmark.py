#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/23_phase5_offline_benchmark.py

Bloc 4 (pré-enregistré dans docs/decisions.md, commit a3fe4a8 — post hoc, non décisionnel ;
2020 n'est plus scellé) :
- 4a : Performances prédictives de LightGBM sur d = SMAP - SSM_OL en 2019 et 2020,
       par saison (DJF, MAM, JJA, SON) et en annuel (RMSE, r, biais).
- 4b : Variante ML-Full = SMAP - (phi_0 + somme des 66 contributions SHAP) à partir
       des fichiers data/interim/lgb_contrib_{year}.npy (sans ré-entraînement).
- 4c : Métriques (n_obs, assimilable_pct, wilt_rejections, bias, rmse, ubrmse,
       r_smapstar_vs_ol, r_anom_with_smap_raw) en 2019 et 2020 pour les 9 méthodes :
       B0_Raw, B1_Climatology, B2_CDF_Legacy, B2_train_CDF, LGB_V1_Removable,
       LGB_V2_Rem_ContextRep, LGB_V3_Rem_AllContext, ML_Full, V2_sansEtat
       sur les 4 populations :
         (i)   Pop1_PreWilting_QC (observations QC non-wilt pré-flétrissement, valeurs finies)
         (ii)  Pop2_Specific_Assimilable (assimilable spécifique à la méthode)
         (iii) Pop3_Common7_Dec15 (intersection des 7 méthodes initiales, Décision 15)
         (iv)  Pop4_Common2_V2_B2train (intersection V2 et B2-train)
       Assertion obligatoire (< 1e-6) : reproduction des valeurs committées de la Décision 15
       (reports/phase2c_lgb_metrics.csv et reports/phase3_test2020_metrics.csv) pour les 7 méthodes
       initiales sur (ii) et (iii), et de V2_sansEtat sur (ii).
- 4d : Bootstrap par blocs spatiaux de 1° (B = 1000, seed = 42) sur les différences
       V2 - B2-train de |biais|, RMSE et r_anom sur (iii) et (iv), en 2019 et 2020 (IC 95 %).

Sorties :
- reports/phase5_lgb_pred_d_metrics.csv
- reports/phase5_offline_populations.csv
- reports/phase5_bootstrap.csv
- reports/phase5_offline_benchmark_report.md
"""

import os
import time
import numpy as np
import pandas as pd
import netCDF4 as nc
import lightgbm as lgb

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TABLE_DIR = os.path.join(BASE_DIR, "data", "processed", "modeling_table")
INTERIM_DIR = os.path.join(BASE_DIR, "data", "interim")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")

STATIC_FILE = os.path.join(INTERIM_DIR, "static", "static_predictors.nc")
MODEL_FILE = os.path.join(INTERIM_DIR, "lgb_model_2016_2018.txt")
B1_CLIM_FILE = os.path.join(INTERIM_DIR, "b1_climatology_2016_2018.csv")
B1_PIX_FILE = os.path.join(INTERIM_DIR, "b1_pixel_fallback_2016_2018.csv")
CDF_OBS_FILE = os.path.join(BASE_DIR, "data", "raw_copied", "smap_obs_cdf_NorthMor.nc")
LUT_B2_FILE = os.path.join(INTERIM_DIR, "lut_cdf_rescaling.npy")
CDF_B2_TRAIN_OBS = os.path.join(BASE_DIR, "experiments", "ldt_b2_train", "OUTPUT_obs", "smap_obs_cdf_NorthMor.nc")
LUT_B2_TRAIN_FILE = os.path.join(INTERIM_DIR, "lut_cdf_b2_train.npy")

REF_METRICS_FILES = {
    2019: os.path.join(REPORTS_DIR, "phase2c_lgb_metrics.csv"),
    2020: os.path.join(REPORTS_DIR, "phase3_test2020_metrics.csv"),
}
REF_V2SE_FILES = {
    2019: os.path.join(REPORTS_DIR, "phase3_v2_sans_etat_metrics_2019.csv"),
    2020: os.path.join(REPORTS_DIR, "phase3_v2_sans_etat_metrics_2020.csv"),
}

COLS_REMOVABLE = [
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
COLS_RETAINED = [
    'irrigfrac_gmia', 'delta_precip_imerg_mswep', 'precip_mswep',
    'precip_1d_sum', 'precip_3d_sum', 'precip_7d_sum', 'days_since_rain_gt_1mm'
]
COLS_CONTEXT_REP = ['doy_sin', 'doy_cos', 'ssm_lag1', 'ssm_rel_wilt_ref_lag1']
COLS_CONTEXT_PROC = [
    'sm_layer2_lag1', 'sm_layer3_lag1', 'sm_layer4_lag1',
    'rzsm_lag1', 'et_lag1', 'surface_runoff_lag1', 'baseflow_lag1', 'lai_lag1'
]
FEATURE_COLS = COLS_REMOVABLE + COLS_RETAINED + COLS_CONTEXT_REP + COLS_CONTEXT_PROC


def load_static_and_luts():
    with nc.Dataset(STATIC_FILE, "r") as ds:
        landmask = ds.variables["landmask"][:]
        soil_wlt = ds.variables["soil_wlt"][:]

    tile_map = np.full((121, 181), -1, dtype=int)
    t = 0
    for r in range(121):
        for c in range(181):
            if landmask[r, c] == 1:
                tile_map[r, c] = t
                t += 1

    lut_b2 = np.load(LUT_B2_FILE)
    lut_b2_train = np.load(LUT_B2_TRAIN_FILE)

    with nc.Dataset(CDF_OBS_FILE, "r") as ds_o:
        obs_x_b2 = ds_o.variables["SoilMoist_xrange"][:, 0, :, :]
    with nc.Dataset(CDF_B2_TRAIN_OBS, "r") as ds_ot:
        obs_x_tr = ds_ot.variables["SoilMoist_xrange"][:, 0, :, :]

    b1_clim = pd.read_csv(B1_CLIM_FILE)
    b1_pix = pd.read_csv(B1_PIX_FILE)
    global_fallback = float(b1_pix["b1_pixel_fallback"].mean())
    # Exact global_fallback from script 10/11: check if B1 ever falls back to global
    return landmask, soil_wlt, tile_map, lut_b2, obs_x_b2, lut_b2_train, obs_x_tr, b1_clim, b1_pix, global_fallback


def apply_lut(lut_arr, obs_x, months, tiles, smap_vals):
    obs_delta = obs_x[1, :, :] - obs_x[0, :, :]
    obs_x0 = obs_x[0, :, :]
    m_indices = months - 1
    res = np.full(len(months), np.nan, dtype=np.float32)
    for m in range(12):
        mask_m = (m_indices == m)
        if not np.any(mask_m):
            continue
        sub_tiles = tiles[mask_m]
        sub_smap = smap_vals[mask_m]
        sub_delta = obs_delta[m, sub_tiles]
        sub_x0 = obs_x0[m, sub_tiles]
        valid_sub = (sub_delta > 0) & (sub_tiles >= 0) & (sub_smap >= 0.01) & (sub_smap <= 1.0)
        binvals = np.zeros(len(sub_tiles), dtype=int)
        binvals[valid_sub] = np.floor((sub_smap[valid_sub] - sub_x0[valid_sub]) / sub_delta[valid_sub] + 0.5).astype(int) + 1
        binvals = np.clip(binvals, 1, 100) - 1
        rescaled_m = np.full(len(sub_tiles), np.nan, dtype=np.float32)
        rescaled_m[valid_sub] = lut_arr[binvals[valid_sub], m, sub_tiles[valid_sub]]
        res[mask_m] = rescaled_m
    return res


def compute_metrics_on_subset(sub, d_col, star_col):
    valid = (~sub[star_col].isna()) & (~sub[d_col].isna())
    sv = sub.loc[valid]
    n_obs = len(sv)
    if n_obs < 2:
        return dict(n_obs=n_obs, bias=np.nan, rmse=np.nan, ubrmse=np.nan, r_ol=np.nan, r_anom=np.nan)

    d_vals = sv[d_col].values
    bias = float(np.mean(d_vals))
    rmse = float(np.sqrt(np.mean(d_vals ** 2)))
    ubrmse = float(np.sqrt(np.var(d_vals)))

    r_ol = float(np.corrcoef(sv[star_col].values, sv["ssm_ol_daily"].values)[0, 1])

    # Anomaly correlation with raw SMAP (pixel x month mean subtracted within subset, exact script 10/11 definition)
    g = sv.groupby(["pixel_id", "month"])
    anom_raw = (sv["smap_sm"] - g["smap_sm"].transform("mean")).values
    anom_star = (sv[star_col] - g[star_col].transform("mean")).values
    valid_a = ~(np.isnan(anom_raw) | np.isnan(anom_star))
    r_anom = float(np.corrcoef(anom_raw[valid_a], anom_star[valid_a])[0, 1]) if valid_a.sum() > 10 else np.nan
    return dict(n_obs=n_obs, bias=bias, rmse=rmse, ubrmse=ubrmse, r_ol=r_ol, r_anom=r_anom)


def block_bootstrap_v2_vs_b2train(sub, B=1000, seed=42):
    """
    Bootstrap par blocs spatiaux de 1° (spatial_block_id) sur les différences V2 - B2-train :
      - delta_abs_bias = |bias(V2)| - |bias(B2-train)|
      - delta_rmse = rmse(V2) - rmse(B2-train)
      - delta_r_anom = r_anom(V2) - r_anom(B2-train)
    Utilise les statistiques suffisantes exactes par bloc (invariance des anomalies centrées par
    (pixel_id, month) car chaque pixel appartient à un unique bloc spatial).
    """
    # Anomalies centrées par (pixel_id, month) sur la population
    g = sub.groupby(["pixel_id", "month"])
    anom_raw = (sub["smap_sm"] - g["smap_sm"].transform("mean")).values.astype(np.float64)
    anom_v2 = (sub["smap_star_v2"] - g["smap_star_v2"].transform("mean")).values.astype(np.float64)
    anom_b2 = (sub["smap_star_b2_train"] - g["smap_star_b2_train"].transform("mean")).values.astype(np.float64)

    d_v2 = sub["d_res_v2"].values.astype(np.float64)
    d_b2 = sub["d_res_b2_train"].values.astype(np.float64)
    blocks = sub["spatial_block_id"].values

    # Vérifier qu'un pixel_id n'appartient qu'à un seul spatial_block_id
    px_blk = sub.groupby("pixel_id")["spatial_block_id"].nunique()
    assert int(px_blk.max()) == 1, "Un pixel_id appartient à plusieurs spatial_block_id!"

    uniq_blocks, inv = np.unique(blocks, return_inverse=True)
    nb = len(uniq_blocks)

    # Statistiques suffisantes par bloc
    n_b = np.bincount(inv, minlength=nb).astype(np.float64)
    sum_dv2 = np.bincount(inv, weights=d_v2, minlength=nb)
    sum_dv2_2 = np.bincount(inv, weights=d_v2 * d_v2, minlength=nb)
    sum_db2 = np.bincount(inv, weights=d_b2, minlength=nb)
    sum_db2_2 = np.bincount(inv, weights=d_b2 * d_b2, minlength=nb)

    # Pour r_anom(raw, v2) et r_anom(raw, b2)
    sum_x = np.bincount(inv, weights=anom_raw, minlength=nb)
    sum_x2 = np.bincount(inv, weights=anom_raw * anom_raw, minlength=nb)

    sum_yv2 = np.bincount(inv, weights=anom_v2, minlength=nb)
    sum_yv2_2 = np.bincount(inv, weights=anom_v2 * anom_v2, minlength=nb)
    sum_xyv2 = np.bincount(inv, weights=anom_raw * anom_v2, minlength=nb)

    sum_yb2 = np.bincount(inv, weights=anom_b2, minlength=nb)
    sum_yb2_2 = np.bincount(inv, weights=anom_b2 * anom_b2, minlength=nb)
    sum_xyb2 = np.bincount(inv, weights=anom_raw * anom_b2, minlength=nb)

    def _eval_weights(w):
        N = np.dot(w, n_b)
        b_v2 = np.dot(w, sum_dv2) / N
        b_b2 = np.dot(w, sum_db2) / N
        r_v2 = np.sqrt(np.dot(w, sum_dv2_2) / N)
        r_b2 = np.sqrt(np.dot(w, sum_db2_2) / N)

        sx = np.dot(w, sum_x)
        sx2 = np.dot(w, sum_x2)
        var_x = sx2 - (sx * sx) / N

        sy1 = np.dot(w, sum_yv2)
        sy1_2 = np.dot(w, sum_yv2_2)
        sxy1 = np.dot(w, sum_xyv2)
        cov1 = sxy1 - (sx * sy1) / N
        var_y1 = sy1_2 - (sy1 * sy1) / N
        ra_v2 = cov1 / np.sqrt(var_x * var_y1)

        sy2 = np.dot(w, sum_yb2)
        sy2_2 = np.dot(w, sum_yb2_2)
        sxy2 = np.dot(w, sum_xyb2)
        cov2 = sxy2 - (sx * sy2) / N
        var_y2 = sy2_2 - (sy2 * sy2) / N
        ra_b2 = cov2 / np.sqrt(var_x * var_y2)

        return (
            abs(b_v2) - abs(b_b2),
            r_v2 - r_b2,
            ra_v2 - ra_b2,
            b_v2, b_b2, r_v2, r_b2, ra_v2, ra_b2,
        )

    # Contrôle ponctuel exact (w = 1 partout) contre numpy direct
    pt = _eval_weights(np.ones(nb, dtype=np.float64))
    ref_b_v2 = float(np.mean(d_v2))
    ref_r_v2 = float(np.sqrt(np.mean(d_v2 ** 2)))
    ref_ra_v2 = float(np.corrcoef(anom_raw, anom_v2)[0, 1])
    assert abs(pt[3] - ref_b_v2) < 1e-12
    assert abs(pt[5] - ref_r_v2) < 1e-12
    assert abs(pt[7] - ref_ra_v2) < 1e-12

    rng = np.random.RandomState(seed)
    draws = rng.randint(0, nb, size=(B, nb))

    d_abs_bias = np.empty(B, dtype=np.float64)
    d_rmse = np.empty(B, dtype=np.float64)
    d_ranom = np.empty(B, dtype=np.float64)
    v2_rmse_b = np.empty(B, dtype=np.float64)
    b2_rmse_b = np.empty(B, dtype=np.float64)
    v2_ranom_b = np.empty(B, dtype=np.float64)
    b2_ranom_b = np.empty(B, dtype=np.float64)

    for b in range(B):
        w = np.bincount(draws[b], minlength=nb).astype(np.float64)
        res = _eval_weights(w)
        d_abs_bias[b] = res[0]
        d_rmse[b] = res[1]
        d_ranom[b] = res[2]
        v2_rmse_b[b] = res[5]
        b2_rmse_b[b] = res[6]
        v2_ranom_b[b] = res[7]
        b2_ranom_b[b] = res[8]

    return {
        "n_blocks": nb,
        "n_obs": len(sub),
        "B": B,
        "seed": seed,
        "point_delta_abs_bias": pt[0],
        "ci95_low_delta_abs_bias": float(np.percentile(d_abs_bias, 2.5)),
        "ci95_high_delta_abs_bias": float(np.percentile(d_abs_bias, 97.5)),
        "point_delta_rmse": pt[1],
        "ci95_low_delta_rmse": float(np.percentile(d_rmse, 2.5)),
        "ci95_high_delta_rmse": float(np.percentile(d_rmse, 97.5)),
        "point_delta_r_anom": pt[2],
        "ci95_low_delta_r_anom": float(np.percentile(d_ranom, 2.5)),
        "ci95_high_delta_r_anom": float(np.percentile(d_ranom, 97.5)),
        # Aussi IC 95% individuels de V2 et B2-train pour les barres d'erreur de la Fig 9a
        "v2_rmse": pt[5],
        "v2_rmse_ci95_low": float(np.percentile(v2_rmse_b, 2.5)),
        "v2_rmse_ci95_high": float(np.percentile(v2_rmse_b, 97.5)),
        "b2train_rmse": pt[6],
        "b2train_rmse_ci95_low": float(np.percentile(b2_rmse_b, 2.5)),
        "b2train_rmse_ci95_high": float(np.percentile(b2_rmse_b, 97.5)),
        "v2_r_anom": pt[7],
        "v2_r_anom_ci95_low": float(np.percentile(v2_ranom_b, 2.5)),
        "v2_r_anom_ci95_high": float(np.percentile(v2_ranom_b, 97.5)),
        "b2train_r_anom": pt[8],
        "b2train_r_anom_ci95_low": float(np.percentile(b2_ranom_b, 2.5)),
        "b2train_r_anom_ci95_high": float(np.percentile(b2_ranom_b, 97.5)),
    }


def main():
    t0 = time.time()
    os.makedirs(REPORTS_DIR, exist_ok=True)
    landmask, soil_wlt, tile_map, lut_b2, obs_x_b2, lut_b2_train, obs_x_tr, b1_clim, b1_pix, global_fallback = load_static_and_luts()

    idx_rem = [FEATURE_COLS.index(c) for c in COLS_REMOVABLE]
    idx_ctx_rep = [FEATURE_COLS.index(c) for c in COLS_CONTEXT_REP]
    idx_ctx_proc = [FEATURE_COLS.index(c) for c in COLS_CONTEXT_PROC]
    idx_doy_sin = FEATURE_COLS.index("doy_sin")
    idx_doy_cos = FEATURE_COLS.index("doy_cos")

    booster = lgb.Booster(model_file=MODEL_FILE)

    pred_d_rows = []
    pop_rows = []
    boot_rows = []

    for year in [2019, 2020]:
        print(f"\n=== Traitement année {year} ===")
        pq_path = os.path.join(TABLE_DIR, f"sar_modeling_table_{year}.parquet")
        meta_cols = [
            "pixel_id", "month", "season", "spatial_block_id",
            "smap_sm", "ssm_ol_daily", "target_d",
            "qc_lis_rain", "qc_lis_frozen", "qc_lis_forest", "qc_lis_snow",
            "qc_lis_high_veg", "qc_lis_sat_limit", "qc_lis_vwc_gt_5",
        ]
        df_raw = pd.read_parquet(pq_path, columns=meta_cols)
        qc_nw = (
            (df_raw["qc_lis_rain"] == 0) &
            (df_raw["qc_lis_frozen"] == 0) &
            (df_raw["qc_lis_forest"] == 0) &
            (df_raw["qc_lis_snow"] == 0) &
            (df_raw["qc_lis_high_veg"] == 0) &
            (df_raw["qc_lis_sat_limit"] == 0) &
            (df_raw["qc_lis_vwc_gt_5"] == 0) &
            (~df_raw["target_d"].isna()) &
            (~df_raw["smap_sm"].isna())
        )
        df = df_raw.loc[qc_nw].copy().reset_index(drop=True)
        n_base_qc = len(df)
        print(f"Year {year}: n_base_qc = {n_base_qc:,}")

        r_idx = df["pixel_id"].values // 181
        c_idx = df["pixel_id"].values % 181
        wlt_thresh = soil_wlt[r_idx, c_idx] + 0.02
        tiles = tile_map[r_idx, c_idx]
        df["wlt_thresh"] = wlt_thresh

        # Chargement TreeSHAP en cache (sans ré-entraînement)
        contrib_path = os.path.join(INTERIM_DIR, f"lgb_contrib_{year}.npy")
        contrib = np.load(contrib_path)
        assert contrib.shape == (n_base_qc, len(FEATURE_COLS) + 1), (
            f"Forme contrib {contrib.shape} != ({n_base_qc}, {len(FEATURE_COLS) + 1})"
        )

        # Contrôle additivité de Lundberg sur un échantillon contre booster.predict
        df_feat_chk = pd.read_parquet(pq_path, columns=FEATURE_COLS).loc[qc_nw].iloc[:2000].values.astype(np.float32)
        y_chk = booster.predict(df_feat_chk, num_threads=4)
        y_hat_all = contrib.sum(axis=1)
        add_err = float(np.max(np.abs(y_hat_all[:2000] - y_chk)))
        assert add_err < 1e-5, f"Additivité Lundberg échouée ({year}): max_err={add_err:.3e}"
        print(f"[ASSERT Lundberg OK] {year}: max_err={add_err:.3e}")

        # 4a : Performances prédictives sur d = SMAP - SSM_OL (par saison + annuel)
        y_true = df["target_d"].values.astype(np.float64)
        y_pred = y_hat_all.astype(np.float64)
        for s in ["DJF", "MAM", "JJA", "SON", "Annual"]:
            mask_s = np.ones(n_base_qc, dtype=bool) if s == "Annual" else (df["season"].values == s)
            yt = y_true[mask_s]
            yp = y_pred[mask_s]
            pred_d_rows.append({
                "year": year,
                "season": s,
                "n_obs": int(mask_s.sum()),
                "rmse_d": float(np.sqrt(np.mean((yp - yt) ** 2))),
                "pearson_r_d": float(np.corrcoef(yt, yp)[0, 1]),
                "bias_pred_minus_d": float(np.mean(yp - yt)),
                "mean_target_d": float(np.mean(yt)),
                "mean_pred_d": float(np.mean(yp)),
            })

        # Construction des 9 méthodes
        def _register(key, star_vals):
            df[f"smap_star_{key}"] = star_vals
            df[f"d_res_{key}"] = star_vals - df["ssm_ol_daily"].values
            wlt = (star_vals < wlt_thresh).astype(int)
            df[f"under_wlt_{key}"] = wlt
            df[f"assimilable_{key}"] = (
                (wlt == 0) &
                (star_vals >= 0.01) &
                (star_vals <= 1.0) &
                (~np.isnan(star_vals))
            )

        # B0
        _register("b0", df["smap_sm"].values.copy())

        # B1
        df = df.merge(b1_clim, on=["pixel_id", "month"], how="left")
        df = df.merge(b1_pix, on="pixel_id", how="left")
        c_hat = df["b1_bias"].fillna(df["b1_pixel_fallback"]).fillna(global_fallback).values.astype(np.float32)
        df.drop(columns=["b1_bias", "b1_pixel_fallback"], inplace=True)
        _register("b1", df["smap_sm"].values - c_hat)

        # B2 legacy & B2-train
        months = df["month"].values
        smap_vals = df["smap_sm"].values
        _register("b2", apply_lut(lut_b2, obs_x_b2, months, tiles, smap_vals))
        _register("b2_train", apply_lut(lut_b2_train, obs_x_tr, months, tiles, smap_vals))

        # SHAP variants
        phi_0 = float(contrib[0, -1])
        shap_vals = contrib[:, :-1]
        phi_rem = shap_vals[:, idx_rem].sum(axis=1)
        phi_ctx_rep = shap_vals[:, idx_ctx_rep].sum(axis=1)
        phi_ctx_proc = shap_vals[:, idx_ctx_proc].sum(axis=1)
        phi_doy = shap_vals[:, idx_doy_sin] + shap_vals[:, idx_doy_cos]

        _register("v1", smap_vals - (phi_0 + phi_rem))
        _register("v2", smap_vals - (phi_0 + phi_rem + phi_ctx_rep))
        _register("v3", smap_vals - (phi_0 + phi_rem + phi_ctx_rep + phi_ctx_proc))
        _register("ml_full", smap_vals - y_hat_all)
        _register("v2_sans_etat", smap_vals - (phi_0 + phi_rem + phi_doy))

        # Masques des populations (iii) et (iv)
        df["pop_common7"] = (
            df["assimilable_b0"] & df["assimilable_b1"] & df["assimilable_b2"] &
            df["assimilable_b2_train"] & df["assimilable_v1"] & df["assimilable_v2"] & df["assimilable_v3"]
        )
        df["pop_common2_v2_b2train"] = df["assimilable_v2"] & df["assimilable_b2_train"]

        methods = [
            ("B0_Raw", "b0"),
            ("B1_Climatology", "b1"),
            ("B2_CDF_Legacy", "b2"),
            ("B2_train_CDF", "b2_train"),
            ("LGB_V1_Removable", "v1"),
            ("LGB_V2_Rem_ContextRep", "v2"),
            ("LGB_V3_Rem_AllContext", "v3"),
            ("ML_Full", "ml_full"),
            ("V2_sansEtat", "v2_sans_etat"),
        ]

        # 4c : 4 populations
        pop_specs = [
            ("Pop1_PreWilting_QC", "all"),
            ("Pop2_Specific_Assimilable", "specific"),
            ("Pop3_Common7_Dec15", "pop_common7"),
            ("Pop4_Common2_V2_B2train", "pop_common2_v2_b2train"),
        ]

        computed_lookup = {}
        for pop_name, pop_mode in pop_specs:
            for m_label, m_key in methods:
                if pop_mode == "all":
                    sub = df
                    n_wlt = int(df[f"under_wlt_{m_key}"].sum())
                elif pop_mode == "specific":
                    sub = df[df[f"assimilable_{m_key}"]]
                    n_wlt = int(df[f"under_wlt_{m_key}"].sum())
                else:
                    sub = df[df[pop_mode]]
                    n_wlt = int(sub[f"under_wlt_{m_key}"].sum())

                met = compute_metrics_on_subset(sub, f"d_res_{m_key}", f"smap_star_{m_key}")
                n_assim_method = int(df[f"assimilable_{m_key}"].sum())
                rec = {
                    "year": year,
                    "population": pop_name,
                    "model": m_label,
                    "n_base_qc": n_base_qc,
                    "n_obs": met["n_obs"],
                    "obs_pct_of_qc": met["n_obs"] / n_base_qc * 100.0,
                    "method_assimilable_pct": n_assim_method / n_base_qc * 100.0,
                    "wilt_rejections": n_wlt,
                    "wilt_rejection_pct": n_wlt / n_base_qc * 100.0,
                    "bias": met["bias"],
                    "rmse": met["rmse"],
                    "ubrmse": met["ubrmse"],
                    "r_smapstar_vs_ol": met["r_ol"],
                    "r_anom_with_smap_raw": met["r_anom"],
                }
                pop_rows.append(rec)
                computed_lookup[(pop_name, m_label)] = rec

        # Assertions obligatoires contre Décision 15
        df_ref = pd.read_csv(REF_METRICS_FILES[year])
        pop_map = {
            "Specific_Assimilable": "Pop2_Specific_Assimilable",
            "Common_Assimilable": "Pop3_Common7_Dec15",
        }
        for _, rref in df_ref.iterrows():
            pname = pop_map[rref["evaluation_population"]]
            mname = rref["model"]
            got = computed_lookup[(pname, mname)]
            assert got["n_obs"] == int(rref["n_assimilable"]), (
                f"Assertion n_obs échouée ({year} {pname} {mname}): {got['n_obs']} != {rref['n_assimilable']}"
            )
            for col in ["bias", "rmse", "ubrmse", "r_smapstar_vs_ol", "r_anom_with_smap_raw"]:
                err = abs(got[col] - float(rref[col]))
                assert err < 1e-6, (
                    f"Assertion Dec15 échouée ({year} {pname} {mname} {col}): {got[col]} vs {rref[col]} (err={err:.3e})"
                )
        print(f"[ASSERT Dec15 OK] {year}: 7 méthodes x 2 populations (Specific & Common7) reproduites < 1e-6")

        # Assertion contre V2_sansEtat committé (Specific_Assimilable)
        df_v2se_ref = pd.read_csv(REF_V2SE_FILES[year])
        r_v2se = df_v2se_ref[
            (df_v2se_ref["evaluation_population"] == "Specific_Assimilable") &
            (df_v2se_ref["model"] == "V2_sansEtat")
        ].iloc[0]
        got_v2se = computed_lookup[("Pop2_Specific_Assimilable", "V2_sansEtat")]
        assert got_v2se["n_obs"] == int(r_v2se["n_assimilable"])
        for col in ["bias", "rmse", "ubrmse", "r_smapstar_vs_ol", "r_anom_with_smap_raw"]:
            err = abs(got_v2se[col] - float(r_v2se[col]))
            assert err < 1e-6, f"Assertion V2_sansEtat échouée ({year} {col}): err={err:.3e}"
        print(f"[ASSERT V2_sansEtat OK] {year}: reproduit < 1e-6")

        # 4d : Bootstrap par blocs 1° (B=1000, seed=42) sur V2 - B2-train sur Pop3 et Pop4
        for pop_name, pop_col in [
            ("Pop3_Common7_Dec15", "pop_common7"),
            ("Pop4_Common2_V2_B2train", "pop_common2_v2_b2train"),
        ]:
            sub_b = df[df[pop_col]]
            bres = block_bootstrap_v2_vs_b2train(sub_b, B=1000, seed=42)
            bres["year"] = year
            bres["population"] = pop_name
            boot_rows.append(bres)
            print(
                f"[BOOT {year} {pop_name}] nb={bres['n_blocks']} | "
                f"d|bias|={bres['point_delta_abs_bias']:+.5f} [{bres['ci95_low_delta_abs_bias']:+.5f}, {bres['ci95_high_delta_abs_bias']:+.5f}] | "
                f"dRMSE={bres['point_delta_rmse']:+.5f} [{bres['ci95_low_delta_rmse']:+.5f}, {bres['ci95_high_delta_rmse']:+.5f}] | "
                f"dr_anom={bres['point_delta_r_anom']:+.5f} [{bres['ci95_low_delta_r_anom']:+.5f}, {bres['ci95_high_delta_r_anom']:+.5f}]"
            )

    # Sauvegarde des CSV
    df_pred_d = pd.DataFrame(pred_d_rows)
    out_pred_d = os.path.join(REPORTS_DIR, "phase5_lgb_pred_d_metrics.csv")
    df_pred_d.to_csv(out_pred_d, index=False)

    df_pop = pd.DataFrame(pop_rows)
    out_pop = os.path.join(REPORTS_DIR, "phase5_offline_populations.csv")
    df_pop.to_csv(out_pop, index=False)

    df_boot = pd.DataFrame(boot_rows)
    out_boot = os.path.join(REPORTS_DIR, "phase5_bootstrap.csv")
    df_boot.to_csv(out_boot, index=False)

    print(f"[OK] Écrit : {out_pred_d}, {out_pop}, {out_boot} en {time.time()-t0:.1f}s")

    # Rapport Markdown factuel sans chiffre en dur ni phrase interprétative
    out_md = os.path.join(REPORTS_DIR, "phase5_offline_benchmark_report.md")
    lines = [
        "# Bloc 4 — Banc hors ligne complet (ML-Full, 4 populations, bootstrap 1°) — 2019 et 2020",
        "",
        "- Statut : diagnostic post hoc, non décisionnel ; 2020 n'est plus scellé.",
        "- Pré-enregistrement : `docs/decisions.md` (commit `a3fe4a8`).",
        "- Assertions Décision 15 (`reports/phase2c_lgb_metrics.csv`, `reports/phase3_test2020_metrics.csv`) et `V2_sansEtat` (`reports/phase3_v2_sans_etat_metrics_2019.csv`, `reports/phase3_v2_sans_etat_metrics_2020.csv`) : toutes validées (< `1e-6`).",
        "",
        "## 1. Performances prédictives LightGBM sur d = SMAP - SSM_OL (`reports/phase5_lgb_pred_d_metrics.csv`)",
        "",
        "| Année | Saison | N | RMSE (m³/m³) | r | Biais (ŷ - d) |",
        "|---:|---|---:|---:|---:|---:|",
    ]
    for _, r in df_pred_d.iterrows():
        lines.append(
            f"| {int(r['year'])} | {r['season']} | {int(r['n_obs']):,} | {r['rmse_d']:.5f} | {r['pearson_r_d']:.5f} | {r['bias_pred_minus_d']:+.5f} |"
        )

    lines.extend([
        "",
        "## 2. Comparaison sur les 4 populations (`reports/phase5_offline_populations.csv`)",
        "",
        "| Année | Population | Méthode | N | Assimilable (%) | Biais | RMSE | ubRMSE | r_vs_OL | r_anom |",
        "|---:|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for _, r in df_pop.iterrows():
        lines.append(
            f"| {int(r['year'])} | {r['population']} | {r['model']} | {int(r['n_obs']):,} | "
            f"{r['method_assimilable_pct']:.2f} | {r['bias']:+.5f} | {r['rmse']:.5f} | {r['ubrmse']:.5f} | "
            f"{r['r_smapstar_vs_ol']:.5f} | {r['r_anom_with_smap_raw']:.5f} |"
        )

    lines.extend([
        "",
        "## 3. Bootstrap par blocs spatiaux de 1° (B = 1000, seed = 42) sur V2 − B2-train (`reports/phase5_bootstrap.csv`)",
        "",
        "| Année | Population | Blocs | Δ|biais| [IC 95%] | ΔRMSE [IC 95%] | Δr_anom [IC 95%] |",
        "|---:|---|---:|---|---|---|",
    ])
    for _, r in df_boot.iterrows():
        lines.append(
            f"| {int(r['year'])} | {r['population']} | {int(r['n_blocks'])} | "
            f"{r['point_delta_abs_bias']:+.5f} [{r['ci95_low_delta_abs_bias']:+.5f}, {r['ci95_high_delta_abs_bias']:+.5f}] | "
            f"{r['point_delta_rmse']:+.5f} [{r['ci95_low_delta_rmse']:+.5f}, {r['ci95_high_delta_rmse']:+.5f}] | "
            f"{r['point_delta_r_anom']:+.5f} [{r['ci95_low_delta_r_anom']:+.5f}, {r['ci95_high_delta_r_anom']:+.5f}] |"
        )

    with open(out_md, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"[OK] Écrit : {out_md}")


if __name__ == "__main__":
    main()
