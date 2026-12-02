#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/26_phase5_shap_group_definitions.py

Bloc 6 (pré-enregistré dans docs/decisions.md, commit a3fe4a8 — post hoc, non décisionnel ;
2020 n'est plus scellé) :
Comparaison des deux définitions de l'importance par groupe SHAP :
  - I1(G) = sum_{j in G} E[|phi_j|]     (somme des importances individuelles, définition script 10)
  - I2(G) = E[|sum_{j in G} phi_j|]     (importance de la contribution agrégée du groupe)

Calculée :
1. Sur chaque pli de la validation croisée spatiale 5 plis (exacte reproduction des modèles
   et de l'échantillon SHAP <= 25 000 obs/pli du script 10), avec assertion (< 1e-6) contre
   reports/phase2c_lgb_group_stability.csv.
2. Sur le modèle complet 2016–2018 appliqué à 2019 et 2020 (à partir des fichiers
   data/interim/lgb_contrib_{year}.npy), sur les 4 populations du Bloc 4 :
   Pop1_PreWilting_QC, Pop2_Specific_Assimilable_V2, Pop3_Common7_Dec15, Pop4_Common2_V2_B2train.

Sorties :
- reports/phase5_shap_group_definitions.csv
- reports/phase5_shap_group_definitions_report.md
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
REF_GROUP_STAB_CSV = os.path.join(REPORTS_DIR, "phase2c_lgb_group_stability.csv")

SCRIPT23_PATH = os.path.join(BASE_DIR, "scripts", "23_phase5_offline_benchmark.py")
spec23 = importlib.util.spec_from_file_location("offline_bench", SCRIPT23_PATH)
ob = importlib.util.module_from_spec(spec23)
spec23.loader.exec_module(ob)

FEATURE_COLS = list(ob.FEATURE_COLS)
GROUP_DICT = {
    "removable": [FEATURE_COLS.index(c) for c in ob.COLS_REMOVABLE],
    "retained": [FEATURE_COLS.index(c) for c in ob.COLS_RETAINED],
    "context_representation": [FEATURE_COLS.index(c) for c in ob.COLS_CONTEXT_REP],
    "context_process": [FEATURE_COLS.index(c) for c in ob.COLS_CONTEXT_PROC],
}
GROUPS = list(GROUP_DICT.keys())


def get_n_jobs():
    sc = os.environ.get("SLURM_CPUS_PER_TASK")
    return int(sc) if sc else (os.cpu_count() or 8)


def load_script10_training_sample():
    """Exacte reproduction de load_training_data de scripts/10_train_phase2c_lightgbm.py."""
    meta_cols = [
        "pixel_id", "month", "target_d", "spatial_block_id", "spatial_fold",
        "qc_lis_rain", "qc_lis_frozen", "qc_lis_forest", "qc_lis_snow",
        "qc_lis_high_veg", "qc_lis_sat_limit", "qc_lis_vwc_gt_5", "smap_sm",
    ]
    load_cols = list(set(FEATURE_COLS + meta_cols))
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
        dfs.append(df_y.loc[qc_nw, ["pixel_id", "target_d", "spatial_block_id", "spatial_fold"] + FEATURE_COLS].copy())
    full_df = pd.concat(dfs, ignore_index=True)
    full_df["rand_sort"] = np.random.RandomState(42).rand(len(full_df))
    return (
        full_df.sort_values(["pixel_id", "rand_sort"])
        .groupby("pixel_id")
        .head(100)
        .drop(columns=["rand_sort"])
        .sample(frac=1.0, random_state=42)
        .reset_index(drop=True)
    )


def eval_i1_i2(shap_vals):
    mean_abs = np.mean(np.abs(shap_vals), axis=0)
    i1 = {g: float(np.sum(mean_abs[idxs])) for g, idxs in GROUP_DICT.items()}
    i2 = {g: float(np.mean(np.abs(np.sum(shap_vals[:, idxs], axis=1)))) for g, idxs in GROUP_DICT.items()}
    ord1 = sorted(GROUPS, key=lambda k: -i1[k])
    ord2 = sorted(GROUPS, key=lambda k: -i2[k])
    return i1, i2, ord1, ord2


def main():
    t0 = time.time()
    os.makedirs(REPORTS_DIR, exist_ok=True)
    n_jobs = get_n_jobs()
    rows = []

    # 1. 5 plis CV (reproduction exacte du script 10)
    print(f"[INFO] Bloc 6 — 5 plis CV LightGBM (n_jobs={n_jobs})")
    train_df = load_script10_training_sample()

    cv_i1_by_grp = {g: [] for g in GROUPS}
    cv_i2_by_grp = {g: [] for g in GROUPS}
    cv_ranks_i1 = {g: [] for g in GROUPS}

    for fold in range(5):
        tf = time.time()
        tr = train_df[train_df["spatial_fold"] != fold]
        va = train_df[train_df["spatial_fold"] == fold]
        X_tr = tr[FEATURE_COLS].values.astype(np.float32)
        y_tr = tr["target_d"].values.astype(np.float32)
        X_va = va[FEATURE_COLS].values.astype(np.float32)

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

        n_sh = min(len(va), 25000)
        np.random.seed(42 + fold)
        sh_idx = np.random.choice(len(va), n_sh, replace=False)
        contrib_v = model_f.booster_.predict(X_va[sh_idx], pred_contrib=True, num_threads=n_jobs)
        i1, i2, ord1, ord2 = eval_i1_i2(contrib_v[:, :-1])

        for g in GROUPS:
            cv_i1_by_grp[g].append(i1[g])
            cv_i2_by_grp[g].append(i2[g])
            cv_ranks_i1[g].append(ord1.index(g) + 1)
            rows.append({
                "scope": f"CV_fold_{fold}",
                "year": "2016-2018",
                "population": "CV_val_sample_25k",
                "n_obs": n_sh,
                "group": g,
                "n_vars": len(GROUP_DICT[g]),
                "I1_sum_mean_abs": i1[g],
                "rank_I1": ord1.index(g) + 1,
                "I2_mean_abs_sum": i2[g],
                "rank_I2": ord2.index(g) + 1,
                "ratio_I2_over_I1": i2[g] / i1[g],
                "order_I1": " > ".join(ord1),
                "order_I2": " > ".join(ord2),
            })
        print(f"  Fold {fold} ({time.time()-tf:.1f}s): I1={' > '.join(ord1)} | I2={' > '.join(ord2)}")

    # Assertion stricte contre reports/phase2c_lgb_group_stability.csv
    df_ref = pd.read_csv(REF_GROUP_STAB_CSV)
    for _, rref in df_ref.iterrows():
        g = rref["group"]
        mean_i1 = float(np.mean(cv_i1_by_grp[g]))
        err = abs(mean_i1 - float(rref["mean_importance"]))
        assert err < 1e-6, f"Assertion CV I1 échouée pour {g}: {mean_i1} vs {rref['mean_importance']} (err={err:.3e})"
        for f in range(5):
            assert cv_ranks_i1[g][f] == int(rref[f"fold_{f}_rank"]), (
                f"Assertion rang CV I1 échouée pour {g} fold {f}: {cv_ranks_i1[g][f]} != {rref[f'fold_{f}_rank']}"
            )
    print("[ASSERT CV I1 OK] Reproduction exacte (< 1e-6) de reports/phase2c_lgb_group_stability.csv")

    # Moyenne CV
    mean_i1_d = {g: float(np.mean(cv_i1_by_grp[g])) for g in GROUPS}
    mean_i2_d = {g: float(np.mean(cv_i2_by_grp[g])) for g in GROUPS}
    ord1_m = sorted(GROUPS, key=lambda k: -mean_i1_d[k])
    ord2_m = sorted(GROUPS, key=lambda k: -mean_i2_d[k])
    for g in GROUPS:
        rows.append({
            "scope": "CV_mean_5folds",
            "year": "2016-2018",
            "population": "CV_val_sample_25k",
            "n_obs": 25000,
            "group": g,
            "n_vars": len(GROUP_DICT[g]),
            "I1_sum_mean_abs": mean_i1_d[g],
            "rank_I1": ord1_m.index(g) + 1,
            "I2_mean_abs_sum": mean_i2_d[g],
            "rank_I2": ord2_m.index(g) + 1,
            "ratio_I2_over_I1": mean_i2_d[g] / mean_i1_d[g],
            "order_I1": " > ".join(ord1_m),
            "order_I2": " > ".join(ord2_m),
        })

    # 2. Modèle complet sur 2019 et 2020 (sur les 4 populations du Bloc 4)
    landmask, soil_wlt, tile_map, lut_b2, obs_x_b2, lut_b2_train, obs_x_tr, b1_clim, b1_pix, global_fallback = ob.load_static_and_luts()
    idx_rem = GROUP_DICT["removable"]
    idx_crep = GROUP_DICT["context_representation"]
    idx_cproc = GROUP_DICT["context_process"]

    for year in [2019, 2020]:
        pq = os.path.join(TABLE_DIR, f"sar_modeling_table_{year}.parquet")
        meta_cols = [
            "pixel_id", "month", "smap_sm", "ssm_ol_daily", "target_d",
            "qc_lis_rain", "qc_lis_frozen", "qc_lis_forest", "qc_lis_snow",
            "qc_lis_high_veg", "qc_lis_sat_limit", "qc_lis_vwc_gt_5",
        ]
        df_raw = pd.read_parquet(pq, columns=meta_cols)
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
        n_qc = len(df)
        contrib = np.load(os.path.join(INTERIM_DIR, f"lgb_contrib_{year}.npy"))
        assert contrib.shape[0] == n_qc
        phi_0 = float(contrib[0, -1])
        shap_vals = contrib[:, :-1]

        r_idx = df["pixel_id"].values // 181
        c_idx = df["pixel_id"].values % 181
        wlt_thresh = soil_wlt[r_idx, c_idx] + 0.02
        tiles = tile_map[r_idx, c_idx]
        months = df["month"].values
        smap_vals = df["smap_sm"].values

        def _assim(star):
            return (star >= wlt_thresh) & (star >= 0.01) & (star <= 1.0) & (~np.isnan(star))

        df_m = df[["pixel_id", "month"]].merge(b1_clim, on=["pixel_id", "month"], how="left").merge(b1_pix, on="pixel_id", how="left")
        c_hat = df_m["b1_bias"].fillna(df_m["b1_pixel_fallback"]).fillna(global_fallback).values.astype(np.float32)

        s_b0 = smap_vals
        s_b1 = smap_vals - c_hat
        s_b2 = ob.apply_lut(lut_b2, obs_x_b2, months, tiles, smap_vals)
        s_b2tr = ob.apply_lut(lut_b2_train, obs_x_tr, months, tiles, smap_vals)
        p_rem = shap_vals[:, idx_rem].sum(axis=1)
        p_crep = shap_vals[:, idx_crep].sum(axis=1)
        p_cproc = shap_vals[:, idx_cproc].sum(axis=1)
        s_v1 = smap_vals - (phi_0 + p_rem)
        s_v2 = smap_vals - (phi_0 + p_rem + p_crep)
        s_v3 = smap_vals - (phi_0 + p_rem + p_crep + p_cproc)

        a_v2 = _assim(s_v2)
        a_b2tr = _assim(s_b2tr)
        pop_c7 = _assim(s_b0) & _assim(s_b1) & _assim(s_b2) & a_b2tr & _assim(s_v1) & a_v2 & _assim(s_v3)
        pop_c2 = a_v2 & a_b2tr

        for pop_name, mask in [
            ("Pop1_PreWilting_QC", np.ones(n_qc, dtype=bool)),
            ("Pop2_Specific_Assimilable_V2", a_v2),
            ("Pop3_Common7_Dec15", pop_c7),
            ("Pop4_Common2_V2_B2train", pop_c2),
        ]:
            sh_sub = shap_vals[mask]
            i1, i2, ord1, ord2 = eval_i1_i2(sh_sub)
            for g in GROUPS:
                rows.append({
                    "scope": f"Full_model_{year}",
                    "year": str(year),
                    "population": pop_name,
                    "n_obs": int(mask.sum()),
                    "group": g,
                    "n_vars": len(GROUP_DICT[g]),
                    "I1_sum_mean_abs": i1[g],
                    "rank_I1": ord1.index(g) + 1,
                    "I2_mean_abs_sum": i2[g],
                    "rank_I2": ord2.index(g) + 1,
                    "ratio_I2_over_I1": i2[g] / i1[g],
                    "order_I1": " > ".join(ord1),
                    "order_I2": " > ".join(ord2),
                })
            print(f"  Full {year} {pop_name} (n={int(mask.sum()):,}): I1={' > '.join(ord1)} | I2={' > '.join(ord2)}")

    df_out = pd.DataFrame(rows)
    out_csv = os.path.join(REPORTS_DIR, "phase5_shap_group_definitions.csv")
    df_out.to_csv(out_csv, index=False)
    print(f"[OK] Écrit : {out_csv} ({len(df_out)} lignes) en {time.time()-t0:.1f}s")

    # Rapport Markdown factuel
    out_md = os.path.join(REPORTS_DIR, "phase5_shap_group_definitions_report.md")
    lines = [
        "# Bloc 6 — Définitions de l'importance SHAP par groupe (`I1` vs `I2`)",
        "",
        "- Statut : diagnostic post hoc, non décisionnel ; 2020 n'est plus scellé.",
        "- Pré-enregistrement : `docs/decisions.md` (commit `a3fe4a8`).",
        "- Définitions : `I1(G) = Σ_{j∈G} E[|φ_j|]` et `I2(G) = E[|Σ_{j∈G} φ_j|]`.",
        "- Assertion CV 5 plis (`I1`) contre `reports/phase2c_lgb_group_stability.csv` : validée (< `1e-6`, rangs identiques sur les 5 plis).",
        "",
        "## Résultats complets (`reports/phase5_shap_group_definitions.csv`)",
        "",
        "| Portée | Population | N | Groupe | N_vars | I1 | Rang I1 | I2 | Rang I2 | I2/I1 |",
        "|---|---|---:|---|---:|---:|---:|---:|---:|---:|",
    ]
    for _, r in df_out.iterrows():
        lines.append(
            f"| {r['scope']} | {r['population']} | {int(r['n_obs']):,} | {r['group']} | {int(r['n_vars'])} | "
            f"{r['I1_sum_mean_abs']:.5f} | {int(r['rank_I1'])} | {r['I2_mean_abs_sum']:.5f} | {int(r['rank_I2'])} | {r['ratio_I2_over_I1']:.4f} |"
        )

    with open(out_md, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"[OK] Écrit : {out_md}")


if __name__ == "__main__":
    main()
