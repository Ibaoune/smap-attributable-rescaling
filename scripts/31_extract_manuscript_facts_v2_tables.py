#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/31_extract_manuscript_facts_v2_tables.py

Extraction factuelle sous SLURM pour docs/manuscript_facts_v2.md (Bloc D) :
1. Effectifs de pixels et d'observations par année (2016-2020) à chaque étape
   de préparation (fichiers SMAP bruts, NetCDF remaillés, table parquet,
   QC de base hors flétrissement, QC complet / flétrissement, échantillon
   d'entraînement stratifié 100 obs/pixel 2016-2018).
   -> reports/phase5_facts_v2_prep_counts_2016_2020.csv
2. Synthèse des CDF B2-train (experiments/ldt_b2_train/OUTPUT_{obs,model}/ et
   data/interim/lut_cdf_b2_train.npy) : mailles valides/manquantes par mois.
   -> reports/phase5_facts_v2_b2train_cdf_summary.csv
3. Hyperparamètres complets effectifs (explicites + défauts) de LightGBM
   (scripts/10 et scripts/24, inspectés dans les boosters sauvegardés) et de
   XGBoost (scripts/14, inspecté dans models/xgb_model_fold_0.json).
   -> reports/phase5_facts_v2_hyperparams.csv
"""

import os
import glob
import json
import calendar
import numpy as np
import pandas as pd
import netCDF4 as nc
import lightgbm as lgb
import xgboost as xgb

WORKSPACE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
P1_DIR = "/home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/NoahMP_Morocco"
REPORTS_DIR = os.path.join(WORKSPACE, "reports")
TABLE_DIR = os.path.join(WORKSPACE, "data/processed/modeling_table")
SMAP_INTERIM_DIR = os.path.join(WORKSPACE, "data/interim/smap")
STATIC_NC = os.path.join(WORKSPACE, "data/interim/static/static_predictors.nc")
SMAP_RAW_DIR = os.path.join(P1_DIR, "data/observations/SMAP_SPL3SMP_E")

LGB_MODEL_FULL = os.path.join(WORKSPACE, "data/interim/lgb_model_2016_2018.txt")
LGB_MODEL_NOSTATE = os.path.join(WORKSPACE, "data/interim/lgb_model_ml_nostate_2016_2018.txt")
XGB_MODEL_FOLD0 = os.path.join(WORKSPACE, "models/xgb_model_fold_0.json")

B2TR_MOD_NC = os.path.join(WORKSPACE, "experiments/ldt_b2_train/OUTPUT_model/noahmp_model_cdf_NorthMor.nc")
B2TR_OBS_NC = os.path.join(WORKSPACE, "experiments/ldt_b2_train/OUTPUT_obs/smap_obs_cdf_NorthMor.nc")
LUT_B2TR_NPY = os.path.join(WORKSPACE, "data/interim/lut_cdf_b2_train.npy")

YEARS = [2016, 2017, 2018, 2019, 2020]


def extract_prep_counts():
    with nc.Dataset(STATIC_NC, "r") as ds_s:
        landmask = np.asarray(ds_s["landmask"][:], dtype=np.int32) == 1
    n_land = int(landmask.sum())

    rows = []
    train_nonwilt_parts = []

    for y in YEARS:
        n_cal_days = 366 if calendar.isleap(y) else 365
        h5_files = sorted(glob.glob(os.path.join(SMAP_RAW_DIR, f"{y}.*.*", f"SMAP_L3_SM_P_E_{y}*.h5")))
        n_h5 = len(h5_files)

        # Stage 1: Regridded SMAP NetCDF on landmask == 1
        smap_nc = os.path.join(SMAP_INTERIM_DIR, f"smap_northmor_{y}.nc")
        with nc.Dataset(smap_nc, "r") as ds_sm:
            sm_am = np.asarray(ds_sm["soil_moisture_am"][:].filled(np.nan), dtype=np.float32)
            sm_pm = np.asarray(ds_sm["soil_moisture_pm"][:].filled(np.nan), dtype=np.float32)
            qa_am = np.asarray(ds_sm["retrieval_qual_flag_am"][:].filled(65535), dtype=np.uint16)
            qa_pm = np.asarray(ds_sm["retrieval_qual_flag_pm"][:].filled(65535), dtype=np.uint16)

        lm3 = landmask[None, :, :]
        fin_am = (~np.isnan(sm_am)) & lm3
        fin_pm = (~np.isnan(sm_pm)) & lm3
        n_smap_fin_obs = int(fin_am.sum() + fin_pm.sum())
        n_smap_fin_px = int((np.any(fin_am, axis=0) | np.any(fin_pm, axis=0)).sum())

        q0_am = fin_am & ((qa_am & 1) == 0)
        q0_pm = fin_pm & ((qa_pm & 1) == 0)
        n_smap_q0_am = int(q0_am.sum())
        n_smap_q0_pm = int(q0_pm.sum())
        n_smap_q0_obs = n_smap_q0_am + n_smap_q0_pm
        n_smap_q0_px = int((np.any(q0_am, axis=0) | np.any(q0_pm, axis=0)).sum())

        # Stage 2: Modeling table parquet
        pq_path = os.path.join(TABLE_DIR, f"sar_modeling_table_{y}.parquet")
        cols = [
            "year", "split", "pass", "pixel_id", "target_d", "smap_sm",
            "qc_lis_rain", "qc_lis_frozen", "qc_lis_forest", "qc_lis_snow",
            "qc_lis_high_veg", "qc_lis_sat_limit", "qc_lis_wilt_limit",
            "qc_lis_vwc_gt_5", "qc_lis_combined",
        ]
        df = pd.read_parquet(pq_path, columns=cols)
        n_pq_total = len(df)
        n_pq_am = int((df["pass"] == "AM").sum())
        n_pq_pm = int((df["pass"] == "PM").sum())
        n_pq_px = int(df["pixel_id"].nunique())
        n_warmup = int((df["split"] == "warmup").sum())

        qc_base = (
            (df["qc_lis_rain"] == 0) &
            (df["qc_lis_frozen"] == 0) &
            (df["qc_lis_forest"] == 0) &
            (df["qc_lis_snow"] == 0) &
            (df["qc_lis_high_veg"] == 0) &
            (df["qc_lis_sat_limit"] == 0) &
            (df["qc_lis_vwc_gt_5"] == 0) &
            (~df["target_d"].isna()) &
            (~df["smap_sm"].isna())
        )
        n_base_qc_all = int(qc_base.sum())
        n_base_qc_px_all = int(df.loc[qc_base, "pixel_id"].nunique())

        qc_base_nowarm = qc_base & (df["split"] != "warmup")
        n_base_qc_nowarm = int(qc_base_nowarm.sum())

        qc_full_raw = qc_base & (df["qc_lis_wilt_limit"] == 0)
        n_full_qc_raw = int(qc_full_raw.sum())
        n_full_qc_raw_px = int(df.loc[qc_full_raw, "pixel_id"].nunique())
        n_wilt_rej_raw = int((qc_base & (df["qc_lis_wilt_limit"] == 1)).sum())

        if y in (2016, 2017, 2018):
            train_nonwilt_parts.append(df.loc[qc_base, ["year", "pixel_id"]].copy())

        rows.append({
            "year": y,
            "n_land_pixels_domain": n_land,
            "calendar_days": n_cal_days,
            "smap_h5_files": n_h5,
            "smap_regrid_finite_obs_am_pm": n_smap_fin_obs,
            "smap_regrid_finite_pixels": n_smap_fin_px,
            "smap_regrid_bit0_valid_am": n_smap_q0_am,
            "smap_regrid_bit0_valid_pm": n_smap_q0_pm,
            "smap_regrid_bit0_valid_obs": n_smap_q0_obs,
            "smap_regrid_bit0_valid_pixels": n_smap_q0_px,
            "parquet_total_obs": n_pq_total,
            "parquet_am_obs": n_pq_am,
            "parquet_pm_obs": n_pq_pm,
            "parquet_unique_pixels": n_pq_px,
            "parquet_warmup_obs": n_warmup,
            "base_qc_nonwilt_obs_all": n_base_qc_all,
            "base_qc_nonwilt_pixels_all": n_base_qc_px_all,
            "base_qc_nonwilt_obs_excl_warmup": n_base_qc_nowarm,
            "raw_smap_wilt_rejected_from_base_qc": n_wilt_rej_raw,
            "raw_smap_full_qc_assimilable_obs": n_full_qc_raw,
            "raw_smap_full_qc_assimilable_pixels": n_full_qc_raw_px,
            "train_strat100_obs": 0,
            "train_strat100_pixels": 0,
        })

    # Replicate exact stratified 100 obs/pixel sampling from scripts/10, 14, 24
    full_tr = pd.concat(train_nonwilt_parts, ignore_index=True)
    full_tr["rand_sort"] = np.random.RandomState(42).rand(len(full_tr))
    tr_s = (
        full_tr.sort_values(["pixel_id", "rand_sort"])
        .groupby("pixel_id")
        .head(100)
        .drop(columns=["rand_sort"])
    )
    for rec in rows:
        y = rec["year"]
        if y in (2016, 2017, 2018):
            sub_y = tr_s[tr_s["year"] == y]
            rec["train_strat100_obs"] = int(len(sub_y))
            rec["train_strat100_pixels"] = int(sub_y["pixel_id"].nunique())

    df_out = pd.DataFrame(rows)
    # Add Total 2016-2020 row (with unique pixels where applicable)
    tot = {"year": "Total_2016_2020", "n_land_pixels_domain": n_land}
    sum_cols = [
        "calendar_days", "smap_h5_files", "smap_regrid_finite_obs_am_pm",
        "smap_regrid_bit0_valid_am", "smap_regrid_bit0_valid_pm", "smap_regrid_bit0_valid_obs",
        "parquet_total_obs", "parquet_am_obs", "parquet_pm_obs", "parquet_warmup_obs",
        "base_qc_nonwilt_obs_all", "base_qc_nonwilt_obs_excl_warmup",
        "raw_smap_wilt_rejected_from_base_qc", "raw_smap_full_qc_assimilable_obs",
        "train_strat100_obs",
    ]
    for c in sum_cols:
        tot[c] = int(df_out[c].sum())
    tot["smap_regrid_finite_pixels"] = np.nan
    tot["smap_regrid_bit0_valid_pixels"] = np.nan
    tot["parquet_unique_pixels"] = np.nan
    tot["base_qc_nonwilt_pixels_all"] = int(full_tr["pixel_id"].nunique())
    tot["raw_smap_full_qc_assimilable_pixels"] = np.nan
    tot["train_strat100_pixels"] = int(tr_s["pixel_id"].nunique())
    df_out = pd.concat([df_out, pd.DataFrame([tot])], ignore_index=True)

    out_csv = os.path.join(REPORTS_DIR, "phase5_facts_v2_prep_counts_2016_2020.csv")
    df_out.to_csv(out_csv, index=False)
    print(f"[OK] Wrote {out_csv}")
    print(df_out[["year", "smap_h5_files", "parquet_total_obs", "base_qc_nonwilt_obs_all", "raw_smap_full_qc_assimilable_obs", "train_strat100_obs"]].to_string(index=False))


def extract_b2train_cdf_summary():
    with nc.Dataset(B2TR_OBS_NC, "r") as ds_o:
        obs_x = np.asarray(ds_o.variables["SoilMoist_xrange"][:, 0, :, :], dtype=np.float64)
        obs_c = np.asarray(ds_o.variables["SoilMoist_CDF"][:, 0, :, :], dtype=np.float64)
        obs_n = np.asarray(ds_o.variables["SoilMoist_N"][0, :, :], dtype=np.float64) if "SoilMoist_N" in ds_o.variables else None
        obs_attrs = {k: str(getattr(ds_o, k)) for k in ds_o.ncattrs()}
    with nc.Dataset(B2TR_MOD_NC, "r") as ds_m:
        mod_x = np.asarray(ds_m.variables["SoilMoist_xrange"][:, 0, :, :], dtype=np.float64)
        mod_c = np.asarray(ds_m.variables["SoilMoist_CDF"][:, 0, :, :], dtype=np.float64)
        mod_attrs = {k: str(getattr(ds_m, k)) for k in ds_m.ncattrs()}

    lut = np.load(LUT_B2TR_NPY)  # (100, 12, 16030)
    nbins, ntimes, ngp = obs_x.shape

    rows = []
    for m in range(ntimes):
        ox_d = obs_x[1, m, :] - obs_x[0, m, :]
        mx_d = mod_x[1, m, :] - mod_x[0, m, :]
        obs_valid = ox_d > 0.0
        mod_valid = mx_d > 0.0
        lut_any_valid = np.any(np.isfinite(lut[:, m, :]), axis=0)
        lut_all_valid = np.all(np.isfinite(lut[:, m, :]), axis=0)
        rows.append({
            "month": m + 1,
            "n_land_pixels": ngp,
            "obs_cdf_valid_pixels": int(obs_valid.sum()),
            "obs_cdf_missing_pixels": int((~obs_valid).sum()),
            "mod_cdf_valid_pixels": int(mod_valid.sum()),
            "mod_cdf_missing_pixels": int((~mod_valid).sum()),
            "lut_b2train_any_bin_valid_pixels": int(lut_any_valid.sum()),
            "lut_b2train_all_bins_nan_pixels": int((~lut_any_valid).sum()),
            "lut_b2train_all_bins_valid_pixels": int(lut_all_valid.sum()),
            "obs_N_min_valid": float(np.nanmin(obs_n[m, obs_valid])) if obs_n is not None and obs_valid.any() else np.nan,
            "obs_N_max": float(np.nanmax(obs_n[m, :])) if obs_n is not None else np.nan,
        })
    df_cdf = pd.DataFrame(rows)
    out_csv = os.path.join(REPORTS_DIR, "phase5_facts_v2_b2train_cdf_summary.csv")
    df_cdf.to_csv(out_csv, index=False)
    print(f"[OK] Wrote {out_csv}")
    print("[INFO] B2-train OBS attrs:", obs_attrs)
    print("[INFO] B2-train MOD attrs:", mod_attrs)


def extract_hyperparams():
    rows = []

    # 1. LightGBM (scripts 10 & 24 identical estimator config)
    est_lgb = lgb.LGBMRegressor(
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
        n_jobs=8,
        verbose=-1,
    )
    explicit_lgb = {
        "objective", "metric", "boosting_type", "n_estimators", "learning_rate",
        "num_leaves", "max_depth", "subsample", "colsample_bytree", "random_state",
        "n_jobs", "verbose",
    }
    for k, v in sorted(est_lgb.get_params().items()):
        rows.append({
            "library": f"lightgbm {lgb.__version__}",
            "scope": "LGBMRegressor sklearn API (scripts/10 & scripts/24)",
            "parameter": k,
            "value": repr(v),
            "source": "explicit" if k in explicit_lgb else "default",
        })

    # Inspect actual saved LightGBM model files for C++ booster parameters (e.g. max_bin, min_data_in_leaf, etc.)
    for label, path in [("lgb_model_2016_2018.txt", LGB_MODEL_FULL), ("lgb_model_ml_nostate_2016_2018.txt", LGB_MODEL_NOSTATE)]:
        with open(path, "r") as f:
            lines = f.readlines()
        in_params = False
        for ln in lines:
            s = ln.strip()
            if s == "parameters:":
                in_params = True
                continue
            if in_params:
                if s.startswith("end of parameters") or s == "":
                    break
                if s.startswith("[") and ":" in s:
                    k = s.split(":", 1)[0].strip("[] ")
                    v = s.split(":", 1)[1].strip("[] ")
                    rows.append({
                        "library": f"lightgbm {lgb.__version__}",
                        "scope": f"saved booster ({label})",
                        "parameter": k,
                        "value": v,
                        "source": "saved_model_header",
                    })

    # 2. XGBoost (scripts/14 & saved models/xgb_model_fold_0.json)
    bst = xgb.Booster()
    bst.load_model(XGB_MODEL_FOLD0)
    cfg = json.loads(bst.save_config())
    explicit_xgb = {
        "objective", "eval_metric", "tree_method", "learning_rate", "eta",
        "max_depth", "subsample", "colsample_bytree", "random_state", "seed", "nthread",
    }

    def flatten_dict(d, prefix=""):
        for k, v in sorted(d.items()):
            key = f"{prefix}.{k}" if prefix else k
            if isinstance(v, dict):
                flatten_dict(v, key)
            else:
                base_k = k
                rows.append({
                    "library": f"xgboost {xgb.__version__}",
                    "scope": "saved Booster config (models/xgb_model_fold_0.json)",
                    "parameter": key,
                    "value": str(v),
                    "source": "explicit" if base_k in explicit_xgb else "default",
                })

    flatten_dict(cfg)
    df_hp = pd.DataFrame(rows)
    out_csv = os.path.join(REPORTS_DIR, "phase5_facts_v2_hyperparams.csv")
    df_hp.to_csv(out_csv, index=False)
    print(f"[OK] Wrote {out_csv} ({len(df_hp)} rows)")


def main():
    os.makedirs(REPORTS_DIR, exist_ok=True)
    extract_prep_counts()
    extract_b2train_cdf_summary()
    extract_hyperparams()
    print("[DONE] Bloc D factual extraction completed.")


if __name__ == "__main__":
    main()
