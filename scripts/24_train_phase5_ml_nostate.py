#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/24_train_phase5_ml_nostate.py

Bloc 5 (pré-enregistré dans docs/decisions.md, commit a3fe4a8 — post hoc, non décisionnel ;
2020 n'est plus scellé) :
Ré-entraînement de LightGBM (ML_noState) avec hyperparamètres, données 2016–2018, tirage
stratifié rand_sort (<= 100 obs/pixel, seed 42) et 5 plis spatiaux identiques au script 10,
en retirant ssm_lag1, ssm_rel_wilt_ref_lag1 et les 8 variables de context_process
(56 variables conservées : 47 removable + 7 retained + doy_sin + doy_cos).

Calculs :
1. Validation croisée spatiale 5 plis : RMSE, r, biais (ŷ - d) sur d, et TreeSHAP exact sur
   <= 25 000 obs/pli (seed 42 + fold), ordre des 3 groupes restants (I1 et I2).
2. Modèle complet 2016–2018 (seed 42), TreeSHAP exact sur 2019 et 2020.
3. Variante V2_MLnoState = SMAP - (phi_0 + Phi_removable + Phi_doy).
4. Évaluation sur 2019 et 2020 sur les 4 mêmes populations que le Bloc 4 :
   - Pop1_PreWilting_QC
   - Pop2_Specific_Assimilable (assimilable propre à V2_MLnoState)
   - Pop3_Common7_Dec15 (intersection des 7 méthodes initiales de la Décision 15)
   - Pop4_Common2_V2_B2train (intersection V2 et B2-train)
   (+ Pop5_Common2_MLnoState_B2train à titre informatif).
5. Performances prédictives de ML_noState sur d en 2019 et 2020 (saisons + annuel).

Sorties :
- data/interim/lgb_model_ml_nostate_2016_2018.txt
- data/interim/lgb_contrib_ml_nostate_2019.npy
- data/interim/lgb_contrib_ml_nostate_2020.npy
- reports/phase5_ml_nostate_cv.csv
- reports/phase5_ml_nostate_group_ranks.csv
- reports/phase5_ml_nostate_pred_d_metrics.csv
- reports/phase5_ml_nostate_metrics.csv
- reports/phase5_ml_nostate_report.md
"""

import os
import time
import importlib.util
import numpy as np
import pandas as pd
import lightgbm as lgb

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TABLE_DIR = os.path.join(BASE_DIR, "data", "processed", "modeling_table")
INTERIM_DIR = os.path.join(BASE_DIR, "data", "interim")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")

# Import des utilitaires communs du Bloc 4 (populations identiques)
SCRIPT23_PATH = os.path.join(BASE_DIR, "scripts", "23_phase5_offline_benchmark.py")
spec23 = importlib.util.spec_from_file_location("offline_bench", SCRIPT23_PATH)
ob = importlib.util.module_from_spec(spec23)
spec23.loader.exec_module(ob)

COLS_REMOVABLE = list(ob.COLS_REMOVABLE)
COLS_RETAINED = list(ob.COLS_RETAINED)
COLS_DOY = ["doy_sin", "doy_cos"]
NOSTATE_FEATURES = COLS_REMOVABLE + COLS_RETAINED + COLS_DOY
assert len(NOSTATE_FEATURES) == 56, f"Attendu 56 variables, trouvé {len(NOSTATE_FEATURES)}"

GROUP_INDICES = {
    "removable": [NOSTATE_FEATURES.index(c) for c in COLS_REMOVABLE],
    "retained": [NOSTATE_FEATURES.index(c) for c in COLS_RETAINED],
    "seasonality_doy": [NOSTATE_FEATURES.index(c) for c in COLS_DOY],
}


def get_n_jobs():
    sc = os.environ.get("SLURM_CPUS_PER_TASK")
    return int(sc) if sc else (os.cpu_count() or 8)


def load_training_data_script10_exact():
    """Tirage stratifié <= 100 obs/pixel exactement identique à scripts/10_train_phase2c_lightgbm.py."""
    t0 = time.time()
    meta_cols = [
        "pixel_id", "month", "target_d", "spatial_block_id", "spatial_fold",
        "qc_lis_rain", "qc_lis_frozen", "qc_lis_forest", "qc_lis_snow",
        "qc_lis_high_veg", "qc_lis_sat_limit", "qc_lis_vwc_gt_5", "smap_sm",
    ]
    load_cols = list(set(NOSTATE_FEATURES + meta_cols))

    dfs = []
    for year in [2016, 2017, 2018]:
        pq = os.path.join(TABLE_DIR, f"sar_modeling_table_{year}.parquet")
        df_y = pd.read_parquet(pq, columns=load_cols)
        qc_nw = (
            (df_y["qc_lis_rain"] == 0) &
            (df_y["qc_lis_frozen"] == 0) &
            (df_y["qc_lis_forest"] == 0) &
            (df_y["qc_lis_snow"] == 0) &
            (df_y["qc_lis_high_veg"] == 0) &
            (df_y["qc_lis_sat_limit"] == 0) &
            (df_y["qc_lis_vwc_gt_5"] == 0) &
            (~df_y["target_d"].isna()) &
            (~df_y["smap_sm"].isna())
        )
        dfs.append(df_y.loc[qc_nw, ["pixel_id", "target_d", "spatial_block_id", "spatial_fold"] + NOSTATE_FEATURES].copy())

    full_df = pd.concat(dfs, ignore_index=True)
    full_df["rand_sort"] = np.random.RandomState(42).rand(len(full_df))
    train_sampled = (
        full_df.sort_values(["pixel_id", "rand_sort"])
        .groupby("pixel_id")
        .head(100)
        .drop(columns=["rand_sort"])
        .sample(frac=1.0, random_state=42)
        .reset_index(drop=True)
    )
    print(f"[INFO] Échantillon d'entraînement prêt : {len(train_sampled):,} lignes ({train_sampled['pixel_id'].nunique():,} pixels) en {time.time()-t0:.1f}s")
    return train_sampled


def compute_group_i1_i2(shap_vals):
    """Calcule I1 = sum_j E|phi_j| et I2 = E|sum_{j in G} phi_j| pour les 3 groupes."""
    mean_abs = np.mean(np.abs(shap_vals), axis=0)
    i1 = {}
    i2 = {}
    for gname, idxs in GROUP_INDICES.items():
        i1[gname] = float(np.sum(mean_abs[idxs]))
        i2[gname] = float(np.mean(np.abs(np.sum(shap_vals[:, idxs], axis=1))))
    order_i1 = sorted(GROUP_INDICES.keys(), key=lambda k: -i1[k])
    order_i2 = sorted(GROUP_INDICES.keys(), key=lambda k: -i2[k])
    return i1, i2, order_i1, order_i2


def main():
    t0 = time.time()
    os.makedirs(REPORTS_DIR, exist_ok=True)
    n_jobs = get_n_jobs()
    print(f"[INFO] Bloc 5 ML_noState | n_jobs={n_jobs} | n_features={len(NOSTATE_FEATURES)}")

    train_df = load_training_data_script10_exact()

    # 1. Validation croisée spatiale 5 plis
    cv_rows = []
    grp_rows = []
    for fold in range(5):
        tf = time.time()
        tr = train_df[train_df["spatial_fold"] != fold]
        va = train_df[train_df["spatial_fold"] == fold]
        X_tr = tr[NOSTATE_FEATURES].values.astype(np.float32)
        y_tr = tr["target_d"].values.astype(np.float32)
        X_va = va[NOSTATE_FEATURES].values.astype(np.float32)
        y_va = va["target_d"].values.astype(np.float32)

        model_f = lgb.LGBMRegressor(
            objective="regression",
            metric="rmse",
            boosting_type="gbdt",
            n_estimators=300,
            learning_rate=0.05,
            num_leaves=63,
            max_depth=-1,
            subsample=0.8,
            colsample_bytree=0.8,
            random_state=42 + fold,
            n_jobs=n_jobs,
            verbose=-1,
        )
        model_f.fit(X_tr, y_tr)
        y_pred = model_f.predict(X_va)
        rmse_v = float(np.sqrt(np.mean((y_va - y_pred) ** 2)))
        bias_v = float(np.mean(y_pred - y_va))
        r_v = float(np.corrcoef(y_va, y_pred)[0, 1])

        cv_rows.append({
            "fold": fold,
            "n_train": len(tr),
            "n_val": len(va),
            "rmse": rmse_v,
            "pearson_r": r_v,
            "bias": bias_v,
        })

        n_sh = min(len(va), 25000)
        np.random.seed(42 + fold)
        sh_idx = np.random.choice(len(va), n_sh, replace=False)
        contrib_v = model_f.booster_.predict(X_va[sh_idx], pred_contrib=True, num_threads=n_jobs)
        i1, i2, ord_i1, ord_i2 = compute_group_i1_i2(contrib_v[:, :-1])
        for gname in GROUP_INDICES:
            grp_rows.append({
                "scope": f"CV_fold_{fold}",
                "n_obs": n_sh,
                "group": gname,
                "I1_sum_mean_abs": i1[gname],
                "rank_I1": ord_i1.index(gname) + 1,
                "I2_mean_abs_sum": i2[gname],
                "rank_I2": ord_i2.index(gname) + 1,
                "order_I1": " > ".join(ord_i1),
                "order_I2": " > ".join(ord_i2),
            })
        print(f"  Fold {fold}: RMSE={rmse_v:.5f}, r={r_v:.5f}, Bias={bias_v:+.5f} | I1: {' > '.join(ord_i1)} | I2: {' > '.join(ord_i2)} ({time.time()-tf:.1f}s)")

    df_cv = pd.DataFrame(cv_rows)
    out_cv = os.path.join(REPORTS_DIR, "phase5_ml_nostate_cv.csv")
    df_cv.to_csv(out_cv, index=False)

    # 2. Modèle complet 2016-2018
    t_full = time.time()
    X_all = train_df[NOSTATE_FEATURES].values.astype(np.float32)
    y_all = train_df["target_d"].values.astype(np.float32)
    model_full = lgb.LGBMRegressor(
        objective="regression",
        metric="rmse",
        boosting_type="gbdt",
        n_estimators=300,
        learning_rate=0.05,
        num_leaves=63,
        max_depth=-1,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=42,
        n_jobs=n_jobs,
        verbose=-1,
    )
    model_full.fit(X_all, y_all)
    model_path = os.path.join(INTERIM_DIR, "lgb_model_ml_nostate_2016_2018.txt")
    model_full.booster_.save_model(model_path)
    print(f"[OK] Modèle complet ML_noState entraîné et sauvegardé ({model_path}) en {time.time()-t_full:.1f}s")

    # 3. Évaluation sur 2019 et 2020 (mêmes 4 populations que Bloc 4)
    landmask, soil_wlt, tile_map, lut_b2, obs_x_b2, lut_b2_train, obs_x_tr, b1_clim, b1_pix, global_fallback = ob.load_static_and_luts()
    idx_rem_orig = [ob.FEATURE_COLS.index(c) for c in ob.COLS_REMOVABLE]
    idx_ctx_rep_orig = [ob.FEATURE_COLS.index(c) for c in ob.COLS_CONTEXT_REP]
    idx_ctx_proc_orig = [ob.FEATURE_COLS.index(c) for c in ob.COLS_CONTEXT_PROC]

    idx_rem_ns = GROUP_INDICES["removable"]
    idx_doy_ns = GROUP_INDICES["seasonality_doy"]

    pred_d_rows = []
    metric_rows = []

    for year in [2019, 2020]:
        ty = time.time()
        pq = os.path.join(TABLE_DIR, f"sar_modeling_table_{year}.parquet")
        meta_cols = [
            "pixel_id", "month", "season", "spatial_block_id",
            "smap_sm", "ssm_ol_daily", "target_d",
            "qc_lis_rain", "qc_lis_frozen", "qc_lis_forest", "qc_lis_snow",
            "qc_lis_high_veg", "qc_lis_sat_limit", "qc_lis_vwc_gt_5",
        ]
        df_raw = pd.read_parquet(pq, columns=list(set(meta_cols + NOSTATE_FEATURES)))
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
        X_eval = df[NOSTATE_FEATURES].values.astype(np.float32)

        contrib_path = os.path.join(INTERIM_DIR, f"lgb_contrib_ml_nostate_{year}.npy")
        if os.path.exists(contrib_path):
            print(f"[INFO] Chargement TreeSHAP ML_noState en cache ({contrib_path})...")
            contrib_ns = np.load(contrib_path).astype(np.float64)
            assert contrib_ns.shape == (n_base_qc, len(NOSTATE_FEATURES) + 1)
        else:
            print(f"[INFO] Calcul TreeSHAP exact ML_noState pour {year} ({n_base_qc:,} lignes, {n_jobs} threads)...")
            contrib_ns = model_full.booster_.predict(X_eval, pred_contrib=True, num_threads=n_jobs)
            np.save(contrib_path, contrib_ns.astype(np.float32))

        # Vérification additivité Lundberg
        y_pred_chk = model_full.booster_.predict(X_eval[:2000], num_threads=n_jobs)
        y_hat_ns = contrib_ns.sum(axis=1)
        add_err = float(np.max(np.abs(y_hat_ns[:2000] - y_pred_chk)))
        assert add_err < 1e-5, f"Additivité ML_noState échouée ({year}): {add_err:.3e}"
        print(f"[ASSERT Lundberg ML_noState OK] {year}: max_err={add_err:.3e} ({time.time()-ty:.1f}s)")

        # Importance des 3 groupes sur tout year
        i1, i2, ord_i1, ord_i2 = compute_group_i1_i2(contrib_ns[:, :-1])
        for gname in GROUP_INDICES:
            grp_rows.append({
                "scope": f"Full_model_{year}",
                "n_obs": n_base_qc,
                "group": gname,
                "I1_sum_mean_abs": i1[gname],
                "rank_I1": ord_i1.index(gname) + 1,
                "I2_mean_abs_sum": i2[gname],
                "rank_I2": ord_i2.index(gname) + 1,
                "order_I1": " > ".join(ord_i1),
                "order_I2": " > ".join(ord_i2),
            })

        # Performances prédictives sur d (saisons + annuel)
        y_true = df["target_d"].values.astype(np.float64)
        yp_all = y_hat_ns.astype(np.float64)
        for s in ["DJF", "MAM", "JJA", "SON", "Annual"]:
            ms = np.ones(n_base_qc, dtype=bool) if s == "Annual" else (df["season"].values == s)
            yt = y_true[ms]
            yp = yp_all[ms]
            pred_d_rows.append({
                "year": year,
                "season": s,
                "n_obs": int(ms.sum()),
                "rmse_d": float(np.sqrt(np.mean((yp - yt) ** 2))),
                "pearson_r_d": float(np.corrcoef(yt, yp)[0, 1]),
                "bias_pred_minus_d": float(np.mean(yp - yt)),
            })

        # Reconstruction des masques de population identiques au Bloc 4
        r_idx = df["pixel_id"].values // 181
        c_idx = df["pixel_id"].values % 181
        wlt_thresh = soil_wlt[r_idx, c_idx] + 0.02
        tiles = tile_map[r_idx, c_idx]
        months = df["month"].values
        smap_vals = df["smap_sm"].values

        def _assim(star):
            return (star >= wlt_thresh) & (star >= 0.01) & (star <= 1.0) & (~np.isnan(star))

        # Original 7 methods for Pop3_Common7_Dec15 & Pop4_Common2_V2_B2train
        df_m = df[["pixel_id", "month"]].merge(b1_clim, on=["pixel_id", "month"], how="left").merge(b1_pix, on="pixel_id", how="left")
        c_hat = df_m["b1_bias"].fillna(df_m["b1_pixel_fallback"]).fillna(global_fallback).values.astype(np.float32)

        s_b0 = smap_vals
        s_b1 = smap_vals - c_hat
        s_b2 = ob.apply_lut(lut_b2, obs_x_b2, months, tiles, smap_vals)
        s_b2tr = ob.apply_lut(lut_b2_train, obs_x_tr, months, tiles, smap_vals)

        contrib_orig = np.load(os.path.join(INTERIM_DIR, f"lgb_contrib_{year}.npy"))
        phi0_orig = float(contrib_orig[0, -1])
        sh_orig = contrib_orig[:, :-1]
        p_rem_o = sh_orig[:, idx_rem_orig].sum(axis=1)
        p_crep_o = sh_orig[:, idx_ctx_rep_orig].sum(axis=1)
        p_cproc_o = sh_orig[:, idx_ctx_proc_orig].sum(axis=1)
        s_v1 = smap_vals - (phi0_orig + p_rem_o)
        s_v2 = smap_vals - (phi0_orig + p_rem_o + p_crep_o)
        s_v3 = smap_vals - (phi0_orig + p_rem_o + p_crep_o + p_cproc_o)

        pop_common7 = _assim(s_b0) & _assim(s_b1) & _assim(s_b2) & _assim(s_b2tr) & _assim(s_v1) & _assim(s_v2) & _assim(s_v3)
        pop_common2_v2_b2tr = _assim(s_v2) & _assim(s_b2tr)

        # Assertion sur n_obs de Pop3_Common7_Dec15 et Pop4_Common2_V2_B2train
        df_ref = pd.read_csv(ob.REF_METRICS_FILES[year])
        ref_n_c7 = int(df_ref[(df_ref["evaluation_population"] == "Common_Assimilable") & (df_ref["model"] == "LGB_V2_Rem_ContextRep")]["n_assimilable"].iloc[0])
        assert int(pop_common7.sum()) == ref_n_c7, f"Pop3_Common7 mismatch ({year}): {int(pop_common7.sum())} != {ref_n_c7}"
        df_b4 = pd.read_csv(os.path.join(REPORTS_DIR, "phase5_offline_populations.csv"))
        ref_n_c2 = int(df_b4[(df_b4["year"] == year) & (df_b4["population"] == "Pop4_Common2_V2_B2train") & (df_b4["model"] == "LGB_V2_Rem_ContextRep")]["n_obs"].iloc[0])
        assert int(pop_common2_v2_b2tr.sum()) == ref_n_c2, f"Pop4_Common2 mismatch ({year}): {int(pop_common2_v2_b2tr.sum())} != {ref_n_c2}"
        print(f"[ASSERT Pop3_Common7 & Pop4_Common2 OK] {year}: c7={ref_n_c7:,}, c2={ref_n_c2:,}")

        # V2_MLnoState = SMAP - (phi_0 + Phi_removable + Phi_doy)
        phi0_ns = float(contrib_ns[0, -1])
        sh_ns = contrib_ns[:, :-1]
        phi_rem_ns = sh_ns[:, idx_rem_ns].sum(axis=1)
        phi_doy_ns = sh_ns[:, idx_doy_ns].sum(axis=1)

        s_mlns_v2 = smap_vals - (phi0_ns + phi_rem_ns + phi_doy_ns)
        s_mlns_full = smap_vals - y_hat_ns

        df["smap_star_v2_mlnostate"] = s_mlns_v2
        df["d_res_v2_mlnostate"] = s_mlns_v2 - df["ssm_ol_daily"].values
        df["under_wlt_v2_mlnostate"] = (s_mlns_v2 < wlt_thresh).astype(int)
        df["assimilable_v2_mlnostate"] = _assim(s_mlns_v2)

        df["smap_star_mlnostate_full"] = s_mlns_full
        df["d_res_mlnostate_full"] = s_mlns_full - df["ssm_ol_daily"].values
        df["under_wlt_mlnostate_full"] = (s_mlns_full < wlt_thresh).astype(int)
        df["assimilable_mlnostate_full"] = _assim(s_mlns_full)

        pop_common2_ns_b2tr = df["assimilable_v2_mlnostate"].values & _assim(s_b2tr)

        for m_label, m_key in [("V2_MLnoState", "v2_mlnostate"), ("MLnoState_Full", "mlnostate_full")]:
            n_assim_m = int(df[f"assimilable_{m_key}"].sum())
            for pop_name, mask in [
                ("Pop1_PreWilting_QC", np.ones(n_base_qc, dtype=bool)),
                ("Pop2_Specific_Assimilable", df[f"assimilable_{m_key}"].values),
                ("Pop3_Common7_Dec15", pop_common7),
                ("Pop4_Common2_V2_B2train", pop_common2_v2_b2tr),
                ("Pop5_Common2_MLnoState_B2train", pop_common2_ns_b2tr),
            ]:
                sub = df.loc[mask]
                met = ob.compute_metrics_on_subset(sub, f"d_res_{m_key}", f"smap_star_{m_key}")
                n_wlt = int(df[f"under_wlt_{m_key}"].sum()) if pop_name in ("Pop1_PreWilting_QC", "Pop2_Specific_Assimilable") else int(sub[f"under_wlt_{m_key}"].sum())
                metric_rows.append({
                    "year": year,
                    "population": pop_name,
                    "model": m_label,
                    "n_base_qc": n_base_qc,
                    "n_obs": met["n_obs"],
                    "obs_pct_of_qc": met["n_obs"] / n_base_qc * 100.0,
                    "method_assimilable_pct": n_assim_m / n_base_qc * 100.0,
                    "wilt_rejections": n_wlt,
                    "wilt_rejection_pct": n_wlt / n_base_qc * 100.0,
                    "bias": met["bias"],
                    "rmse": met["rmse"],
                    "ubrmse": met["ubrmse"],
                    "r_smapstar_vs_ol": met["r_ol"],
                    "r_anom_with_smap_raw": met["r_anom"],
                })

    df_grp = pd.DataFrame(grp_rows)
    out_grp = os.path.join(REPORTS_DIR, "phase5_ml_nostate_group_ranks.csv")
    df_grp.to_csv(out_grp, index=False)

    df_pd = pd.DataFrame(pred_d_rows)
    out_pd = os.path.join(REPORTS_DIR, "phase5_ml_nostate_pred_d_metrics.csv")
    df_pd.to_csv(out_pd, index=False)

    df_met = pd.DataFrame(metric_rows)
    out_met = os.path.join(REPORTS_DIR, "phase5_ml_nostate_metrics.csv")
    df_met.to_csv(out_met, index=False)

    print(f"[OK] Écrit : {out_cv}, {out_grp}, {out_pd}, {out_met} en {time.time()-t0:.1f}s")

    # Rapport Markdown strictement factuel
    out_md = os.path.join(REPORTS_DIR, "phase5_ml_nostate_report.md")
    lines = [
        "# Bloc 5 — Modèle LightGBM sans variable d'état modèle (`ML_noState`, 56 variables)",
        "",
        "- Statut : **post hoc ; 2020 n'est plus scellé** (diagnostic non décisionnel ; les verdicts des Décisions 15 et 16 ne changent pas).",
        "- Pré-enregistrement : `docs/decisions.md` (commit `a3fe4a8`).",
        f"- Variables conservées : {len(NOSTATE_FEATURES)} (`{len(COLS_REMOVABLE)}` removable, `{len(COLS_RETAINED)}` retained, `{len(COLS_DOY)}` saisonnalité `doy_sin`/`doy_cos`).",
        f"- Variables retirées : `ssm_lag1`, `ssm_rel_wilt_ref_lag1` et les 8 variables de `context_process`.",
        "",
        "## 1. Validation croisée spatiale 5 plis (`reports/phase5_ml_nostate_cv.csv`)",
        "",
        "| Pli | N_train | N_val | RMSE (m³/m³) | r | Biais (ŷ - d) |",
        "|---:|---:|---:|---:|---:|---:|",
    ]
    for _, r in df_cv.iterrows():
        lines.append(
            f"| {int(r['fold'])} | {int(r['n_train']):,} | {int(r['n_val']):,} | {r['rmse']:.5f} | {r['pearson_r']:.5f} | {r['bias']:+.5f} |"
        )
    lines.append(
        f"| Moyenne ± écart-type | — | — | {df_cv['rmse'].mean():.5f} ± {df_cv['rmse'].std(ddof=1):.5f} | "
        f"{df_cv['pearson_r'].mean():.5f} ± {df_cv['pearson_r'].std(ddof=1):.5f} | {df_cv['bias'].mean():+.5f} ± {df_cv['bias'].std(ddof=1):.5f} |"
    )

    lines.extend([
        "",
        "## 2. Ordre des 3 groupes restants (`reports/phase5_ml_nostate_group_ranks.csv`)",
        "",
        "| Portée | Groupe | I1 (Σ E|φ_j|) | Rang I1 | I2 (E|Σ φ_j|) | Rang I2 |",
        "|---|---|---:|---:|---:|---:|",
    ])
    for _, r in df_grp.iterrows():
        lines.append(
            f"| {r['scope']} | {r['group']} | {r['I1_sum_mean_abs']:.5f} | {int(r['rank_I1'])} | {r['I2_mean_abs_sum']:.5f} | {int(r['rank_I2'])} |"
        )

    lines.extend([
        "",
        "## 3. Performances prédictives sur d en 2019 et 2020 (`reports/phase5_ml_nostate_pred_d_metrics.csv`)",
        "",
        "| Année | Saison | N | RMSE (m³/m³) | r | Biais (ŷ - d) |",
        "|---:|---|---:|---:|---:|---:|",
    ])
    for _, r in df_pd.iterrows():
        lines.append(
            f"| {int(r['year'])} | {r['season']} | {int(r['n_obs']):,} | {r['rmse_d']:.5f} | {r['pearson_r_d']:.5f} | {r['bias_pred_minus_d']:+.5f} |"
        )

    lines.extend([
        "",
        "## 4. Évaluation de `V2_MLnoState` et `MLnoState_Full` sur les populations hors ligne (`reports/phase5_ml_nostate_metrics.csv`)",
        "",
        "| Année | Population | Méthode | N | Assimilable (%) | Biais | RMSE | ubRMSE | r_vs_OL | r_anom |",
        "|---:|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for _, r in df_met.iterrows():
        lines.append(
            f"| {int(r['year'])} | {r['population']} | {r['model']} | {int(r['n_obs']):,} | "
            f"{r['method_assimilable_pct']:.2f} | {r['bias']:+.5f} | {r['rmse']:.5f} | {r['ubrmse']:.5f} | "
            f"{r['r_smapstar_vs_ol']:.5f} | {r['r_anom_with_smap_raw']:.5f} |"
        )

    with open(out_md, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"[OK] Écrit : {out_md}")


if __name__ == "__main__":
    main()
