#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script 12: Évaluation du pilote DA-V2 2019 selon la Décision 16
Author: M. El Aabaribaoune (@um6p)

Calcule les critères formels et diagnostics de la Décision 16 :
  - C1 : Incrément superficiel moyen couche 1 (|mean inc L1|, DA-V2 < DA-NoCDF) sur cycle x pixel terre
  - C2 : Bilan volumique d'eau ajoutée par l'assimilation (|W_assim|, DA-V2 < DA-NoCDF, Δz=[0.1, 0.3, 0.6, 1.0] m)
  - C3 : KGE journalier moyen sur b_l_chafia, b_s_jabeur, b_a_loudah (DA-V2 >= DA-CDF-train - 0.05)
  - Diagnostics : Innovations (ninnov_01), Bilan des débits Noah-MP, ET GLEAM v4.3a, RZSM ASCAT SWI T=20 (GMIA=0), Sebou mensuel
  - Garde-fou : Contrôle dynamique de conformité de source des observations (sans aucun 100% en dur)
  - Stratification temporelle : Année 2019, Février-Décembre 2019, Saisons (DJF, MAM, JJA, SON)
"""

import os
import sys
import glob
import re
import argparse
import datetime
import types

# NumPy / EasyBuild compatibility
import numpy as np
if not hasattr(np, 'typeDict'):
    np.typeDict = np.sctypeDict

import pandas as pd
import netCDF4 as nc
from scipy import stats
from scipy.interpolate import RegularGridInterpolator

# Import path for P1 routing and SAR modules
WORKSPACE = "/home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling"
P1_DIR = "/home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/NoahMP_Morocco"
P1_ROUTING_SCRIPTS = os.path.join(P1_DIR, "experiments/NorthMor/routing/scripts")
if P1_ROUTING_SCRIPTS not in sys.path:
    sys.path.insert(0, P1_ROUTING_SCRIPTS)

sys.path.append(os.path.join(WORKSPACE, "src"))
from sar.regrid import latlon_to_ease2_m09, regrid_smap_to_northmor

EXPECTED_LAYER_THICKNESSES = [0.1, 0.3, 0.6, 1.0]
MM_PER_M = 1000.0
SECONDS_PER_DAY = 86400.0


class GuardrailError(RuntimeError):
    """Exception levée en cas d'échec du garde-fou des observations assimilées."""
    pass


# -----------------------------------------------------------------------------
# 0. Import KGE et Convention de Date depuis P1
# -----------------------------------------------------------------------------

def load_p1_calc_metrics():
    """
    Importe la fonction calc_metrics directement depuis evaluate_sebou_bouregreg.py
    (sans duplication de code).
    """
    import evaluate_sebou_bouregreg as ev
    calc_metrics_code = None
    for c in ev.main.__code__.co_consts:
        if isinstance(c, types.CodeType) and c.co_name == "calc_metrics":
            calc_metrics_code = c
            break
    if calc_metrics_code is None:
        raise ImportError("Fonction calc_metrics introuvable dans evaluate_sebou_bouregreg.py")
    return types.FunctionType(calc_metrics_code, ev.__dict__)

calc_metrics_p1 = load_p1_calc_metrics()


def parse_hymap_date_from_dataset(ds):
    """
    Convention de date P1 : file_dt - datetime.timedelta(days=1)
    issue de extract_streamflow.py.
    """
    if "time" not in ds.variables:
        raise KeyError("Variable 'time' absente du fichier NetCDF HyMAP")
    t_units = ds["time"].units
    t_val = ds["time"][0]
    base_str = t_units.replace("minutes since ", "")
    base_dt = datetime.datetime.strptime(base_str, "%Y-%m-%d %H:%M:%S")
    file_dt = base_dt + datetime.timedelta(minutes=float(t_val))
    sim_dt = file_dt - datetime.timedelta(days=1)
    return sim_dt.strftime("%Y-%m-%d")


def validate_p1_bouregreg_2019_kge(routing_dir=None, obs_daily_csv=None):
    """
    Validation obligatoire : retrouve exactement les KGE 2019 de P1 (DA_nocdf, DA_cdf)
    aux 3 stations du Bouregreg (b_l_chafia, b_s_jabeur, b_a_loudah).
    """
    if routing_dir is None:
        routing_dir = os.path.join(P1_DIR, "experiments/NorthMor/routing")
    if obs_daily_csv is None:
        obs_daily_csv = os.path.join(P1_DIR, "data/streamflow_clean/obs_daily.csv")

    if not os.path.exists(obs_daily_csv):
        raise FileNotFoundError(f"Fichier obs introuvable : {obs_daily_csv}")

    df_obs = pd.read_csv(obs_daily_csv)
    df_obs_2019 = df_obs[(df_obs["date"] >= "2019-01-01") & (df_obs["date"] <= "2019-12-31")]

    nocdf_cache = os.path.join(routing_dir, "output/DA_nocdf_2016_2020/t8_sim_daily_12stations_da_nocdf.csv")
    cdf_cache = os.path.join(routing_dir, "output/DA_cdf_2016_2020/t9_sim_daily_12stations_da_cdf.csv")

    if not os.path.exists(nocdf_cache):
        raise FileNotFoundError(f"Cache P1 DA_nocdf introuvable : {nocdf_cache}")
    if not os.path.exists(cdf_cache):
        raise FileNotFoundError(f"Cache P1 DA_cdf introuvable : {cdf_cache}")

    df_nocdf = pd.read_csv(nocdf_cache)
    df_nocdf_2019 = df_nocdf[(df_nocdf["date"] >= "2019-01-01") & (df_nocdf["date"] <= "2019-12-31")]

    df_cdf = pd.read_csv(cdf_cache)
    df_cdf_2019 = df_cdf[(df_cdf["date"] >= "2019-01-01") & (df_cdf["date"] <= "2019-12-31")]

    expected_kge = {
        "b_l_chafia": {"nocdf": -8.9514, "cdf": -3.2503},
        "b_s_jabeur": {"nocdf": -1.8704, "cdf": -0.7888},
        "b_a_loudah": {"nocdf": -18.7378, "cdf": -18.3826},
    }

    max_diff = 0.0
    for sid in ["b_l_chafia", "b_s_jabeur", "b_a_loudah"]:
        sub_o = df_obs_2019[df_obs_2019["station_id"] == sid].dropna(subset=["q_m3s"])
        m_no = pd.merge(sub_o[["date", "q_m3s"]], df_nocdf_2019[["date", sid]], on="date")
        m_cd = pd.merge(sub_o[["date", "q_m3s"]], df_cdf_2019[["date", sid]], on="date")

        kge_no = calc_metrics_p1(m_no["q_m3s"].values, m_no[sid].values)["KGE"]
        kge_cd = calc_metrics_p1(m_cd["q_m3s"].values, m_cd[sid].values)["KGE"]

        d_no = abs(kge_no - expected_kge[sid]["nocdf"])
        d_cd = abs(kge_cd - expected_kge[sid]["cdf"])
        max_diff = max(max_diff, d_no, d_cd)

    if max_diff > 1e-4:
        raise ValueError(f"Échec de validation P1 KGE 2019 ! Écart max = {max_diff:.6f} > 1e-4")
    return max_diff


# -----------------------------------------------------------------------------
# 1. Configuration LIS & Épaisseurs des Couches
# -----------------------------------------------------------------------------

def read_and_validate_layer_thicknesses(config_path):
    """
    Lit les épaisseurs des couches de sol dans la configuration LIS Noah-MP.
    Arrêt immédiat si elles ne valent pas [0.1, 0.3, 0.6, 1.0] m.
    """
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Fichier de configuration LIS introuvable : {config_path}")

    thicknesses = None
    with open(config_path, "r", encoding="utf-8") as f:
        for line in f:
            if "thickness of soil layers:" in line:
                val_part = line.split("thickness of soil layers:")[1].split("#")[0].strip()
                thicknesses = [float(x) for x in val_part.split()]
                break

    if thicknesses is None:
        raise KeyError(f"Paramètre 'thickness of soil layers' introuvable dans {config_path}")

    if thicknesses != EXPECTED_LAYER_THICKNESSES:
        raise ValueError(
            f"Épaisseurs de sol non conformes dans {config_path} : {thicknesses}. "
            f"Attendu obligatoire : {EXPECTED_LAYER_THICKNESSES}. Arrêt immédiat."
        )
    return thicknesses


def load_domain_mask(domain_file):
    """Charge le masque terre depuis le fichier domaine LIS."""
    if not os.path.exists(domain_file):
        raise FileNotFoundError(f"Fichier de domaine introuvable : {domain_file}")
    with nc.Dataset(domain_file, "r") as ds:
        if "LANDMASK" in ds.variables:
            lm = ds.variables["LANDMASK"][:]
            return (lm == 1)
        else:
            raise KeyError(f"Variable LANDMASK absente de {domain_file}")


def load_gmia_mask(static_file=None):
    """Charge le masque d'irrigation GMIA (irrigfrac_gmia == 0)."""
    if static_file is None:
        static_file = os.path.join(WORKSPACE, "data/interim/static/static_predictors.nc")
    if not os.path.exists(static_file):
        raise FileNotFoundError(f"Fichier de prédicteurs statiques introuvable : {static_file}")
    with nc.Dataset(static_file, "r") as ds:
        if "irrigfrac_gmia" not in ds.variables:
            raise KeyError(f"Variable 'irrigfrac_gmia' absente de {static_file}")
        irr = ds.variables["irrigfrac_gmia"][:]
        return (irr == 0.0)


def parse_cycle_datetime(filepath):
    """Extrait la date et l'heure du cycle EnKF depuis le nom de fichier."""
    base = os.path.basename(filepath)
    m = re.search(r'(\d{10,12})', base)
    if m:
        dt_str = m.group(1)
        if len(dt_str) == 12:
            return datetime.datetime.strptime(dt_str, "%Y%m%d%H%M")
        elif len(dt_str) == 10:
            return datetime.datetime.strptime(dt_str, "%Y%m%d%H")
    raise ValueError(f"Impossible d'extraire la date/heure du cycle depuis {filepath}")


def get_period_label(dt):
    """Détermine la saison météorologique pour une date donnée."""
    m = dt.month
    if m in (12, 1, 2):
        return "DJF"
    elif m in (3, 4, 5):
        return "MAM"
    elif m in (6, 7, 8):
        return "JJA"
    else:
        return "SON"


# -----------------------------------------------------------------------------
# 2. Garde-Fou : Contrôle Dynamique de Source des Observations
# -----------------------------------------------------------------------------

def read_daobs_rec1(filepath, n_lat=121, n_lon=181):
    """Lit l'observation brute Record 1 depuis un fichier binaire DAOBS."""
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Fichier DAOBS introuvable : {filepath}")
    with open(filepath, "rb") as f:
        hdr1 = np.fromfile(f, dtype=">u4", count=1)
        if len(hdr1) == 0:
            raise IOError(f"Fichier DAOBS vide : {filepath}")
        data = np.fromfile(f, dtype=">f4", count=n_lat * n_lon)
        if len(data) != n_lat * n_lon:
            raise IOError(f"Données tronquées dans DAOBS : {filepath}")
        return data.reshape((n_lat, n_lon))


def check_obs_source_guardrail(exp_map, obs_csv=None, domain_file=None, raw_dir=None, v2_dir=None, strict=True):
    """
    Garde-fou réel sans valeur en dur :
    Calcule dynamiquement le taux de conformité des observations assimilées (DAOBS).
    Si obs_csv est fourni et correspond aux expériences, lit directement les statuts.
    Sinon, analyse directement les fichiers DAOBS des répertoires d'expériences.
    Lève GuardrailError si le taux est inférieur à 100%.
    """
    compliance_dict = {}
    faulty_cycles_dict = {}

    # Cas 1 : lecture depuis CSV de conformité pré-calculé
    if obs_csv and os.path.exists(obs_csv):
        df_csv = pd.read_csv(obs_csv)
        for exp_label, exp_path in exp_map.items():
            exp_name = os.path.basename(exp_path)
            sub = df_csv[df_csv["experiment"] == exp_name]
            if not sub.empty:
                n_total = len(sub)
                n_correct = len(sub[sub["status"] == "CORRECT"])
                pct = (n_correct / n_total) * 100.0
                compliance_dict[exp_label] = pct
                faulty = sub[sub["status"] == "WRONG_SOURCE"]["cycle"].tolist()
                faulty_cycles_dict[exp_label] = faulty
                continue

    # Cas 2 : analyse directe des fichiers DAOBS (ex: archive_filelist_bug ou CSV manquant)
    if len(compliance_dict) < len(exp_map):
        if domain_file is None:
            domain_file = os.path.join(P1_DIR, "data/lis_input/lis_input_NorthMor_5km.nc")
        if raw_dir is None:
            raw_dir = os.path.join(P1_DIR, "data/observations/SMAP_SPL3SMP_E")
        if v2_dir is None:
            v2_dir = os.path.join(WORKSPACE, "experiments/da_v2/obs")

        with nc.Dataset(domain_file, "r") as ds:
            row_map, col_map = latlon_to_ease2_m09(ds["lat"][:], ds["lon"][:])

        import h5py
        for exp_label, exp_path in exp_map.items():
            if exp_label in compliance_dict:
                continue
            expected = "V2" if "v2" in exp_label.lower() else "RAW"
            daobs_files = sorted(glob.glob(os.path.join(exp_path, "output/**/DAOBS/**/LISDAOBS_*.1gs4r"), recursive=True))
            if not daobs_files:
                daobs_files = sorted(glob.glob(os.path.join(exp_path, "**/LISDAOBS_*.1gs4r"), recursive=True))

            if not daobs_files:
                raise FileNotFoundError(f"Aucun fichier DAOBS trouvé dans {exp_path}")

            n_total = 0
            n_correct = 0
            faulty = []

            for fpath in daobs_files:
                fname = os.path.basename(fpath)
                m = re.search(r"LISDAOBS_(\d{4})(\d{2})(\d{2})(\d{2})(\d{2})", fname)
                if not m:
                    continue
                yyyy, mm, dd, hh, mn = m.groups()
                date_str = f"{yyyy}{mm}{dd}"
                pass_name = "AM" if int(hh) < 12 else "PM"
                cycle_str = f"{yyyy}-{mm}-{dd} {hh}:{mn}"

                rec1 = read_daobs_rec1(fpath)
                val_mask = (rec1 > 0) & (rec1 < 1.0)
                if val_mask.sum() == 0:
                    continue

                n_total += 1
                date_dir = f"{yyyy}.{mm}.{dd}"
                src_dir = raw_dir if expected == "RAW" else v2_dir
                matches = glob.glob(os.path.join(src_dir, date_dir, f"SMAP_L3_SM_P_E_{date_str}_*.h5"))
                if not matches:
                    faulty.append(cycle_str)
                    continue

                with h5py.File(matches[0], "r") as hf:
                    grp = f"Soil_Moisture_Retrieval_Data_{pass_name}"
                    if grp not in hf:
                        faulty.append(cycle_str)
                        continue
                    ds_name = "soil_moisture" if pass_name == "AM" else "soil_moisture_pm"
                    if ds_name not in hf[grp]:
                        faulty.append(cycle_str)
                        continue
                    sm_2d = hf[grp][ds_name][:]
                grid_5km = regrid_smap_to_northmor(sm_2d, row_map, col_map)
                max_diff = float(np.abs(rec1[val_mask] - grid_5km[val_mask]).max())

                if max_diff < 1e-4:
                    n_correct += 1
                else:
                    faulty.append(cycle_str)

            pct = (n_correct / n_total) * 100.0 if n_total > 0 else 0.0
            compliance_dict[exp_label] = pct
            faulty_cycles_dict[exp_label] = faulty

    # Évaluation de la conformité
    is_all_100 = all(pct == 100.0 for pct in compliance_dict.values())
    if strict and not is_all_100:
        err_msg = ["Garde-fou violé : non-conformité de source des observations !"]
        for exp, pct in compliance_dict.items():
            err_msg.append(f"  {exp}: {pct:.2f}% conforme (Cycles fautifs: {len(faulty_cycles_dict[exp])})")
        raise GuardrailError("\n".join(err_msg))

    return compliance_dict, faulty_cycles_dict


# -----------------------------------------------------------------------------
# 3. Calcul des Incréments (C1 & C2) sur Ensemble Cycle x Pixel Terre
# -----------------------------------------------------------------------------

def compute_increments_for_experiment(exp_dir, land_mask, lis_config=None):
    """
    Calcule les incréments EnKF couche par couche sur l'ensemble cycle x pixel terre.
    Valide préalablement les épaisseurs de couches dans la configuration LIS.
    """
    if lis_config is None:
        cfg_candidates = sorted(glob.glob(os.path.join(exp_dir, "generated/configs/*.config")))
        if not cfg_candidates:
            cfg_candidates = sorted(glob.glob(os.path.join(exp_dir, "**/*.config"), recursive=True))
        if not cfg_candidates:
            raise FileNotFoundError(f"Aucune configuration LIS trouvée dans {exp_dir}")
        lis_config = cfg_candidates[0]

    thicknesses = read_and_validate_layer_thicknesses(lis_config)

    pattern = os.path.join(exp_dir, "output/**/EnKF/**/*_incr*.nc")
    incr_files = sorted(glob.glob(pattern, recursive=True))
    if not incr_files:
        pattern2 = os.path.join(exp_dir, "**/*_incr*.nc")
        incr_files = sorted(glob.glob(pattern2, recursive=True))

    if not incr_files:
        raise FileNotFoundError(f"Aucun fichier d'incréments NetCDF trouvé dans {exp_dir}")

    records = []
    pooled_l1_land = []

    for f in incr_files:
        dt = parse_cycle_datetime(f)
        with nc.Dataset(f, "r") as ds:
            layer_means = []
            for l_idx in range(1, 5):
                vname = f"anlys_incr_Soil Moisture Layer {l_idx}_01"
                if vname not in ds.variables:
                    raise KeyError(f"Variable d'incrément '{vname}' absente du fichier {f}")
                arr = ds.variables[vname][:]
                if arr.ndim == 3:
                    arr = arr[0]
                land_vals = arr[land_mask]
                valid_vals = land_vals[land_vals > -9000]
                if len(valid_vals) == 0:
                    raise ValueError(f"Aucune valeur valide sur terre pour {vname} dans {f}")
                layer_means.append(float(np.mean(valid_vals)))
                if l_idx == 1:
                    pooled_l1_land.extend(valid_vals.tolist())

            water_mm = sum(l_m * dz for l_m, dz in zip(layer_means, thicknesses)) * MM_PER_M

            records.append({
                "filepath": f,
                "datetime": dt,
                "date": dt.strftime("%Y-%m-%d"),
                "season": get_period_label(dt),
                "inc_l1": layer_means[0],
                "inc_l2": layer_means[1],
                "inc_l3": layer_means[2],
                "inc_l4": layer_means[3],
                "water_mm": water_mm,
            })

    df = pd.DataFrame(records).sort_values("datetime").reset_index(drop=True)
    return df, np.array(pooled_l1_land, dtype=np.float64)


def aggregate_increments_by_period(df_incr, pooled_l1, exp_name):
    """Agrège les incréments et bilans d'eau par période et saison."""
    if df_incr.empty:
        return pd.DataFrame()

    periods = {
        "Annuel_2019": df_incr,
        "Fevrier_Decembre": df_incr[df_incr["datetime"] >= datetime.datetime(2019, 2, 1)],
        "DJF": df_incr[df_incr["season"] == "DJF"],
        "MAM": df_incr[df_incr["season"] == "MAM"],
        "JJA": df_incr[df_incr["season"] == "JJA"],
        "SON": df_incr[df_incr["season"] == "SON"],
    }

    rows = []
    for p_name, sub in periods.items():
        if sub.empty:
            continue
        n_cycles = len(sub)
        
        # Pour C1 annuel : calcul direct sur l'ensemble cycle x pixel terre
        if p_name == "Annuel_2019":
            m_l1 = float(np.mean(pooled_l1))
        else:
            m_l1 = float(sub["inc_l1"].mean())
            
        m_l2 = float(sub["inc_l2"].mean())
        m_l3 = float(sub["inc_l3"].mean())
        m_l4 = float(sub["inc_l4"].mean())
        tot_water = float(sub["water_mm"].sum())

        rows.append({
            "Experiment": exp_name,
            "Periode": p_name,
            "N_cycles": n_cycles,
            "Inc_L1_mean": m_l1,
            "Abs_Inc_L1_mean": abs(m_l1),
            "Inc_L2_mean": m_l2,
            "Inc_L3_mean": m_l3,
            "Inc_L4_mean": m_l4,
            "Total_Water_mm": tot_water,
            "Abs_Total_Water_mm": abs(tot_water),
        })

    return pd.DataFrame(rows)


# -----------------------------------------------------------------------------
# 4. Innovations EnKF (ninnov_01 sur Ensemble Cycle x Pixel)
# -----------------------------------------------------------------------------

def compute_innovations_for_experiment(exp_dir, land_mask):
    """
    Lit les fichiers d'innovations EnKF (_innov*.nc) et extrait les innovations
    (innov_01) et innovations normalisées (ninnov_01) sur le domaine terre.
    """
    pattern = os.path.join(exp_dir, "output/**/EnKF/**/*_innov*.nc")
    innov_files = sorted(glob.glob(pattern, recursive=True))
    if not innov_files:
        pattern2 = os.path.join(exp_dir, "**/*_innov*.nc")
        innov_files = sorted(glob.glob(pattern2, recursive=True))

    if not innov_files:
        raise FileNotFoundError(f"Aucun fichier d'innovations NetCDF trouvé dans {exp_dir}")

    cycle_records = []
    pooled_innov = []
    pooled_ninnov = []

    for f in innov_files:
        dt = parse_cycle_datetime(f)
        with nc.Dataset(f, "r") as ds:
            if "innov_01" not in ds.variables:
                raise KeyError(f"Variable 'innov_01' absente de {f}")
            if "ninnov_01" not in ds.variables:
                raise KeyError(f"Variable 'ninnov_01' absente de {f}")

            arr_inv = ds.variables["innov_01"][:]
            arr_ninv = ds.variables["ninnov_01"][:]
            if arr_inv.ndim == 3:
                arr_inv = arr_inv[0]
            if arr_ninv.ndim == 3:
                arr_ninv = arr_ninv[0]

            v_inv = arr_inv[land_mask]
            v_ninv = arr_ninv[land_mask]

            val_mask = (v_inv > -9000) & (v_ninv > -9000)
            valid_inv = v_inv[val_mask]
            valid_ninv = v_ninv[val_mask]

            n_obs = len(valid_inv)
            if n_obs > 0:
                cycle_records.append({
                    "datetime": dt,
                    "date": dt.strftime("%Y-%m-%d"),
                    "season": get_period_label(dt),
                    "n_obs": n_obs,
                    "mean_inv": float(np.mean(valid_inv)),
                })
                pooled_innov.extend(valid_inv.tolist())
                pooled_ninnov.extend(valid_ninv.tolist())

    df_cycles = pd.DataFrame(cycle_records)
    return df_cycles, np.array(pooled_innov, dtype=np.float64), np.array(pooled_ninnov, dtype=np.float64)


def aggregate_innovations_by_period(df_cycles, pooled_inv, pooled_ninv, exp_name):
    """
    Agrège les innovations sur l'ensemble cycle x pixel :
    - Moyenne et écart-type des innovations
    - ninnov_01 pour l'écart-type normalisé
    - Autocorrélation lag-1 temporelle
    """
    if df_cycles.empty or len(pooled_inv) == 0:
        return pd.DataFrame()

    periods = {
        "Annuel_2019": (df_cycles, pooled_inv, pooled_ninv),
    }

    rows = []
    for p_name, (sub_c, p_inv, p_ninv) in periods.items():
        m_val = float(np.mean(p_inv))
        std_val = float(np.std(p_inv, ddof=1))
        norm_std_val = float(np.std(p_ninv, ddof=1))

        # Autocorrélation lag-1 sur la série journalière
        daily_ts = sub_c.groupby("date")["mean_inv"].mean()
        if len(daily_ts) > 2:
            lag1 = float(np.corrcoef(daily_ts[:-1], daily_ts[1:])[0, 1])
        else:
            lag1 = np.nan

        rows.append({
            "Experiment": exp_name,
            "Periode": p_name,
            "N_cycles": len(sub_c),
            "N_obs_total": len(p_inv),
            "Innov_mean": m_val,
            "Innov_std": std_val,
            "Innov_norm_std": norm_std_val,
            "Lag1_autocorr": lag1,
        })

    return pd.DataFrame(rows)


# -----------------------------------------------------------------------------
# 5. Diagnostics Évapotranspiration (GLEAM v4.3a) & Humidité Racinaire (ASCAT SWI)
# -----------------------------------------------------------------------------

def compute_gleam_et_diagnostics(exp_dir, land_mask, gleam_file=None):
    """
    Diagnostic GLEAM v4.3a :
    Corrélation temporelle par maille entre ET simulée (Evap_tavg) et GLEAM v4.3a (E),
    médiane spatiale sur le domaine terre, stratifiée par période.
    """
    if gleam_file is None:
        gleam_file = "/home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-xai-audit/data/processed/value/gleam/reference/gleam_et_2019.nc"
    if not os.path.exists(gleam_file):
        raise FileNotFoundError(f"Fichier de référence GLEAM v4.3a introuvable : {gleam_file}")

    with nc.Dataset(gleam_file, "r") as ds_g:
        if "et_reference" not in ds_g.variables:
            raise KeyError(f"Variable 'et_reference' absente de {gleam_file}")
        g_et = ds_g.variables["et_reference"][:]  # (365, 62, 92)
        g_lat = ds_g.variables["lat"][:]
        g_lon = ds_g.variables["lon"][:]

    # Sorties Noah-MP Evap_tavg
    hist_files = sorted(glob.glob(os.path.join(exp_dir, "output/**/SURFACEMODEL/**/LIS_HIST_*.d01.nc"), recursive=True))
    if not hist_files:
        raise FileNotFoundError(f"Aucun fichier LIS_HIST trouvé dans {exp_dir}")

    sim_et_list = []
    dates = []
    for f in hist_files[:365]:
        with nc.Dataset(f, "r") as ds:
            if "Evap_tavg" not in ds.variables:
                raise KeyError(f"Variable 'Evap_tavg' absente de {f}")
            arr = ds.variables["Evap_tavg"][:]
            if arr.ndim == 3:
                arr = arr[0]
            sim_et_list.append(arr * SECONDS_PER_DAY)  # mm/jour
            sim_dt = parse_hymap_date_from_dataset(ds)
            dates.append(datetime.datetime.strptime(sim_dt, "%Y-%m-%d"))

    sim_et = np.stack(sim_et_list, axis=0)  # (365, 121, 181)

    # Rééchantillonnage de GLEAM sur la grille (121, 181)
    domain_file = os.path.join(P1_DIR, "data/lis_input/lis_input_NorthMor_5km.nc")
    with nc.Dataset(domain_file, "r") as ds_dom:
        tgt_lat = ds_dom["lat"][:, 0]
        tgt_lon = ds_dom["lon"][0, :]

    if g_lat[0] > g_lat[-1]:
        s_lat = g_lat[::-1]
        s_et = g_et[:, ::-1, :]
    else:
        s_lat = g_lat
        s_et = g_et

    glat, glon = np.meshgrid(tgt_lat, tgt_lon, indexing="ij")
    pts = np.stack([glat.ravel(), glon.ravel()], axis=-1)

    regrid_g_et = np.zeros_like(sim_et)
    for d_idx in range(len(dates)):
        interp = RegularGridInterpolator((s_lat, g_lon), s_et[d_idx], bounds_error=False, fill_value=np.nan)
        regrid_g_et[d_idx] = interp(pts).reshape((len(tgt_lat), len(tgt_lon)))

    # Calcul de corrélation par maille
    def calc_period_median_corr(idx_mask):
        m_mod = sim_et[idx_mask]
        m_obs = regrid_g_et[idx_mask]
        cov = np.nanmean((m_mod - np.nanmean(m_mod, axis=0)) * (m_obs - np.nanmean(m_obs, axis=0)), axis=0)
        std_m = np.nanstd(m_mod, axis=0)
        std_o = np.nanstd(m_obs, axis=0)
        denom = std_m * std_o
        r_map = np.where(denom > 0, cov / denom, np.nan)
        return float(np.nanmedian(r_map[land_mask]))

    months = np.array([d.month for d in dates])
    results = {
        "Annuel_2019": calc_period_median_corr(np.ones(len(dates), dtype=bool)),
        "Fevrier_Decembre": calc_period_median_corr(months >= 2),
        "DJF": calc_period_median_corr(np.isin(months, [12, 1, 2])),
        "MAM": calc_period_median_corr(np.isin(months, [3, 4, 5])),
        "JJA": calc_period_median_corr(np.isin(months, [6, 7, 8])),
        "SON": calc_period_median_corr(np.isin(months, [9, 10, 11])),
    }
    return results


def compute_ascat_swi_diagnostics(exp_dir, land_mask, gmia_mask, ascat_nc=None):
    """
    Diagnostic ASCAT SWI T=20 :
    Corrélation temporelle par maille entre humidité racinaire (couches 2-3)
    et ASCAT SWI T=20 sur les mailles naturelles non irriguées (GMIA = 0).
    Médiane spatiale par période.
    """
    if ascat_nc is None:
        ascat_nc = os.path.join(WORKSPACE, "data/interim/ascat_swi_t20_2019_northmor.nc")
    if not os.path.exists(ascat_nc):
        raise FileNotFoundError(f"Fichier de référence ASCAT SWI 2019 introuvable : {ascat_nc}")

    with nc.Dataset(ascat_nc, "r") as ds_asc:
        if "swi_020" not in ds_asc.variables:
            raise KeyError(f"Variable 'swi_020' absente de {ascat_nc}")
        asc_swi = ds_asc.variables["swi_020"][:]
        asc_swi = np.where(asc_swi < 0, np.nan, asc_swi)

    hist_files = sorted(glob.glob(os.path.join(exp_dir, "output/**/SURFACEMODEL/**/LIS_HIST_*.d01.nc"), recursive=True))
    if not hist_files:
        raise FileNotFoundError(f"Aucun fichier LIS_HIST trouvé dans {exp_dir}")

    sim_sm_list = []
    dates = []
    for f in hist_files[:365]:
        with nc.Dataset(f, "r") as ds:
            if "SoilMoist_tavg" not in ds.variables:
                raise KeyError(f"Variable 'SoilMoist_tavg' absente de {f}")
            sm = ds.variables["SoilMoist_tavg"][:]
            # Couches 2 et 3 pondérées (0.3m et 0.6m)
            sm23 = (0.3 * sm[1] + 0.6 * sm[2]) / 0.9
            sim_sm_list.append(sm23)
            sim_dt = parse_hymap_date_from_dataset(ds)
            dates.append(datetime.datetime.strptime(sim_dt, "%Y-%m-%d"))

    sim_sm = np.stack(sim_sm_list, axis=0)  # (365, 121, 181)
    mask_eval = land_mask & gmia_mask

    def calc_period_median_corr_sm(idx_mask):
        m_mod = sim_sm[idx_mask]
        m_obs = asc_swi[idx_mask]
        cov = np.nanmean((m_mod - np.nanmean(m_mod, axis=0)) * (m_obs - np.nanmean(m_obs, axis=0)), axis=0)
        std_m = np.nanstd(m_mod, axis=0)
        std_o = np.nanstd(m_obs, axis=0)
        denom = std_m * std_o
        r_map = np.where(denom > 0, cov / denom, np.nan)
        return float(np.nanmedian(r_map[mask_eval]))

    months = np.array([d.month for d in dates])
    results = {
        "Annuel_2019": calc_period_median_corr_sm(np.ones(len(dates), dtype=bool)),
        "Fevrier_Decembre": calc_period_median_corr_sm(months >= 2),
        "DJF": calc_period_median_corr_sm(np.isin(months, [12, 1, 2])),
        "MAM": calc_period_median_corr_sm(np.isin(months, [3, 4, 5])),
        "JJA": calc_period_median_corr_sm(np.isin(months, [6, 7, 8])),
        "SON": calc_period_median_corr_sm(np.isin(months, [9, 10, 11])),
    }
    return results


# -----------------------------------------------------------------------------
# 6. Évaluation Hydrologique HyMAP (C3 & Sebou)
# -----------------------------------------------------------------------------

def evaluate_streamflow_for_experiments(hymap_out_dir, df_stations, obs_daily_csv, obs_monthly_csv, p1_opl_csv=None, skip_hymap=False):
    """
    Extrait les débits simulés HyMAP et calcule le KGE ainsi que ses composantes (r, alpha, beta, PBIAS)
    aux stations hydrométriques.
    Intègre l'Open-Loop de P1 (HyMAP OPL corrigée, 2019) comme référence d'ancrage.
    Calcule le critère C3 retenu : KGE journalier moyen sur b_l_chafia, b_s_jabeur, b_a_loudah.
    """
    target_bouregreg = ["b_l_chafia", "b_s_jabeur", "b_a_loudah"]
    target_sebou = ["ain_timedrine", "azzaba", "dar_el_hamra", "pont_ait_aissa", "ait_khabbach", "pont_de_mdez"]

    if p1_opl_csv is None:
        p1_opl_csv = os.path.join(P1_DIR, "experiments/NorthMor/routing/output/OPL_2016_2020_corrigee/t7_sim_daily_12stations_corrigee.csv")

    if skip_hymap or df_stations.empty or not os.path.exists(hymap_out_dir):
        rows = []
        for sid in target_bouregreg + target_sebou:
            row_dict = {
                "Station_ID": sid,
                "Bassin": "Bouregreg" if sid in target_bouregreg else "Sebou",
                "Pas": "Journalier" if sid in target_bouregreg else "Mensuel",
                "KGE_OL_p1": np.nan,
                "KGE_DA_nocdf": np.nan,
                "KGE_DA_cdftrain": np.nan,
                "KGE_DA_v2": np.nan,
                "Delta_KGE_v2_vs_cdftrain": np.nan,
                "Statut": "Non calculé (--skip-hymap)",
            }
            for m in ["r", "alpha", "beta", "PBIAS"]:
                for exp_k in ["OL_p1", "DA_nocdf", "DA_cdftrain", "DA_v2"]:
                    row_dict[f"{m}_{exp_k}"] = np.nan
            rows.append(row_dict)
        return pd.DataFrame(rows), np.nan, np.nan, np.nan, "Non calculé"

    # Vérification de l'existence des répertoires HyMAP
    exps = {
        "nocdf": "DA_nocdf_2019",
        "cdftrain": "DA_cdftrain_2019",
        "v2": "DA_v2_2019",
    }
    sim_series = {k: {} for k in ["ol", "nocdf", "cdftrain", "v2"]}

    # Chargement de l'Open-Loop de référence P1
    if os.path.exists(p1_opl_csv):
        df_opl = pd.read_csv(p1_opl_csv)
        df_opl_2019 = df_opl[(df_opl["date"] >= "2019-01-01") & (df_opl["date"] <= "2019-12-31")].copy()
        for sid in df_stations["station_id"].unique():
            if sid in df_opl_2019.columns:
                sim_series["ol"][sid] = dict(zip(df_opl_2019["date"], df_opl_2019[sid].astype(float)))

    for exp_k, exp_dir_name in exps.items():
        nc_dir = os.path.join(hymap_out_dir, exp_dir_name, "ROUTING")
        files = sorted(glob.glob(os.path.join(nc_dir, "**", "LIS_HIST_*.d01.nc"), recursive=True))
        if len(files) < 365:
            raise FileNotFoundError(f"Simulation HyMAP incomplète dans {nc_dir} ({len(files)}/365 jours trouvés)")

        for f in files:
            with nc.Dataset(f, "r") as ds:
                dt_str = parse_hymap_date_from_dataset(ds)
                flow = np.nan_to_num(ds.variables["Streamflow_tavg"][:].filled(0.0))
                if flow.ndim == 3:
                    flow = flow[0]

                for _, row in df_stations.iterrows():
                    sid = row["station_id"]
                    r, c = int(row["row_hymap"]), int(row["col_hymap"])
                    if sid not in sim_series[exp_k]:
                        sim_series[exp_k][sid] = {}
                    sim_series[exp_k][sid][dt_str] = float(flow[r, c])

    # Lecture des débits observés
    df_obs_d = pd.read_csv(obs_daily_csv) if os.path.exists(obs_daily_csv) else pd.DataFrame()
    df_obs_m = pd.read_csv(obs_monthly_csv) if os.path.exists(obs_monthly_csv) else pd.DataFrame()
    if not df_obs_m.empty and "annee" in df_obs_m.columns and "mois" in df_obs_m.columns and "year_month" not in df_obs_m.columns:
        df_obs_m["year_month"] = df_obs_m["annee"].astype(str) + "-" + df_obs_m["mois"].astype(str).str.zfill(2)

    rows = []
    kge_c3_nocdf = []
    kge_c3_cdftrain = []
    kge_c3_v2 = []

    for sid in target_bouregreg:
        sub_o = df_obs_d[(df_obs_d["station_id"] == sid) & (df_obs_d["date"] >= "2019-01-01") & (df_obs_d["date"] <= "2019-12-31")].copy()
        sub_o = sub_o.dropna(subset=["q_m3s"]).sort_values("date")

        o_dates = sub_o["date"].tolist()
        o_vals = sub_o["q_m3s"].to_numpy()

        s_ol = np.array([sim_series["ol"].get(sid, {}).get(d, np.nan) for d in o_dates])
        s_no = np.array([sim_series["nocdf"].get(sid, {}).get(d, np.nan) for d in o_dates])
        s_cd = np.array([sim_series["cdftrain"].get(sid, {}).get(d, np.nan) for d in o_dates])
        s_v2 = np.array([sim_series["v2"].get(sid, {}).get(d, np.nan) for d in o_dates])

        v_mask = np.isfinite(s_no) & np.isfinite(s_cd) & np.isfinite(s_v2)
        if len(s_ol) == len(v_mask) and np.isfinite(s_ol).any():
            v_mask = v_mask & np.isfinite(s_ol)

        if v_mask.sum() > 30:
            m_no = calc_metrics_p1(o_vals[v_mask], s_no[v_mask])
            m_cd = calc_metrics_p1(o_vals[v_mask], s_cd[v_mask])
            m_v2 = calc_metrics_p1(o_vals[v_mask], s_v2[v_mask])
            m_ol = calc_metrics_p1(o_vals[v_mask], s_ol[v_mask]) if (len(s_ol) == len(v_mask) and np.isfinite(s_ol[v_mask]).all()) else {}

            k_no = m_no["KGE"]
            k_cd = m_cd["KGE"]
            k_v2 = m_v2["KGE"]
            k_ol = m_ol.get("KGE", np.nan)

            kge_c3_nocdf.append(k_no)
            kge_c3_cdftrain.append(k_cd)
            kge_c3_v2.append(k_v2)
            d_kge = k_v2 - k_cd
            st = "Calculé"
        else:
            m_no, m_cd, m_v2, m_ol = {}, {}, {}, {}
            k_no, k_cd, k_v2, k_ol, d_kge = np.nan, np.nan, np.nan, np.nan, np.nan
            st = "Données insuffisantes"

        row_dict = {
            "Station_ID": sid,
            "Bassin": "Bouregreg",
            "Pas": "Journalier",
            "KGE_OL_p1": k_ol,
            "KGE_DA_nocdf": k_no,
            "KGE_DA_cdftrain": k_cd,
            "KGE_DA_v2": k_v2,
            "Delta_KGE_v2_vs_cdftrain": d_kge,
            "r_OL_p1": m_ol.get("r", np.nan),
            "r_DA_nocdf": m_no.get("r", np.nan),
            "r_DA_cdftrain": m_cd.get("r", np.nan),
            "r_DA_v2": m_v2.get("r", np.nan),
            "alpha_OL_p1": m_ol.get("alpha", np.nan),
            "alpha_DA_nocdf": m_no.get("alpha", np.nan),
            "alpha_DA_cdftrain": m_cd.get("alpha", np.nan),
            "alpha_DA_v2": m_v2.get("alpha", np.nan),
            "beta_OL_p1": m_ol.get("beta", np.nan),
            "beta_DA_nocdf": m_no.get("beta", np.nan),
            "beta_DA_cdftrain": m_cd.get("beta", np.nan),
            "beta_DA_v2": m_v2.get("beta", np.nan),
            "PBIAS_OL_p1": m_ol.get("PBIAS", np.nan),
            "PBIAS_DA_nocdf": m_no.get("PBIAS", np.nan),
            "PBIAS_DA_cdftrain": m_cd.get("PBIAS", np.nan),
            "PBIAS_DA_v2": m_v2.get("PBIAS", np.nan),
            "Statut": st,
        }
        rows.append(row_dict)

    m_kge_nocdf = float(np.mean(kge_c3_nocdf)) if kge_c3_nocdf else np.nan
    m_kge_cdftrain = float(np.mean(kge_c3_cdftrain)) if kge_c3_cdftrain else np.nan
    m_kge_v2 = float(np.mean(kge_c3_v2)) if kge_c3_v2 else np.nan

    if not np.isnan(m_kge_v2) and not np.isnan(m_kge_cdftrain):
        status_c3 = "Validé" if m_kge_v2 >= (m_kge_cdftrain - 0.05) else "Non validé"
    else:
        status_c3 = "Non calculé"

    # Sebou mensuel
    dates_2019 = pd.date_range("2019-01-01", "2019-12-31", freq="D").strftime("%Y-%m-%d").tolist()
    for sid in target_sebou:
        sub_o = df_obs_m[(df_obs_m["station_id"] == sid) & (df_obs_m["year_month"] >= "2019-01") & (df_obs_m["year_month"] <= "2019-12")].copy()
        sub_o = sub_o.dropna(subset=["q_m3s"]).sort_values("year_month")

        df_daily_sid = pd.DataFrame({"date": dates_2019})
        df_daily_sid["year_month"] = df_daily_sid["date"].str[:7]
        for k in ["ol", "nocdf", "cdftrain", "v2"]:
            if k in sim_series and sid in sim_series[k]:
                df_daily_sid[k] = df_daily_sid["date"].map(sim_series[k][sid])
            else:
                df_daily_sid[k] = np.nan
        df_monthly_sim = df_daily_sid.groupby("year_month").mean(numeric_only=True).reset_index()

        m_sub = pd.merge(sub_o, df_monthly_sim, on="year_month", how="inner")
        if len(m_sub) >= 6:
            o_vals_m = m_sub["q_m3s"].to_numpy()
            metrics_m = {}
            for k in ["ol", "nocdf", "cdftrain", "v2"]:
                if k in m_sub.columns and np.isfinite(m_sub[k]).all():
                    metrics_m[k] = calc_metrics_p1(o_vals_m, m_sub[k].to_numpy())
                else:
                    metrics_m[k] = {}

            k_ol = metrics_m["ol"].get("KGE", np.nan)
            k_no = metrics_m["nocdf"].get("KGE", np.nan)
            k_cd = metrics_m["cdftrain"].get("KGE", np.nan)
            k_v2 = metrics_m["v2"].get("KGE", np.nan)
            d_kge = k_v2 - k_cd if not np.isnan(k_v2) and not np.isnan(k_cd) else np.nan
            st = "Calculé (indicatif N<=12)"
        else:
            metrics_m = {"ol": {}, "nocdf": {}, "cdftrain": {}, "v2": {}}
            k_ol, k_no, k_cd, k_v2, d_kge = np.nan, np.nan, np.nan, np.nan, np.nan
            st = "Données insuffisantes"

        row_dict = {
            "Station_ID": sid,
            "Bassin": "Sebou",
            "Pas": "Mensuel",
            "KGE_OL_p1": k_ol,
            "KGE_DA_nocdf": k_no,
            "KGE_DA_cdftrain": k_cd,
            "KGE_DA_v2": k_v2,
            "Delta_KGE_v2_vs_cdftrain": d_kge,
            "r_OL_p1": metrics_m["ol"].get("r", np.nan),
            "r_DA_nocdf": metrics_m["nocdf"].get("r", np.nan),
            "r_DA_cdftrain": metrics_m["cdftrain"].get("r", np.nan),
            "r_DA_v2": metrics_m["v2"].get("r", np.nan),
            "alpha_OL_p1": metrics_m["ol"].get("alpha", np.nan),
            "alpha_DA_nocdf": metrics_m["nocdf"].get("alpha", np.nan),
            "alpha_DA_cdftrain": metrics_m["cdftrain"].get("alpha", np.nan),
            "alpha_DA_v2": metrics_m["v2"].get("alpha", np.nan),
            "beta_OL_p1": metrics_m["ol"].get("beta", np.nan),
            "beta_DA_nocdf": metrics_m["nocdf"].get("beta", np.nan),
            "beta_DA_cdftrain": metrics_m["cdftrain"].get("beta", np.nan),
            "beta_DA_v2": metrics_m["v2"].get("beta", np.nan),
            "PBIAS_OL_p1": metrics_m["ol"].get("PBIAS", np.nan),
            "PBIAS_DA_nocdf": metrics_m["nocdf"].get("PBIAS", np.nan),
            "PBIAS_DA_cdftrain": metrics_m["cdftrain"].get("PBIAS", np.nan),
            "PBIAS_DA_v2": metrics_m["v2"].get("PBIAS", np.nan),
            "Statut": st,
        }
        rows.append(row_dict)

    return pd.DataFrame(rows), m_kge_nocdf, m_kge_cdftrain, m_kge_v2, status_c3


# -----------------------------------------------------------------------------
# 7. Évaluation des Critères Décision 16
# -----------------------------------------------------------------------------

def evaluate_decision16_criteria(df_increments, m_kge_nocdf, m_kge_cdftrain, m_kge_v2, status_c3):
    """Évalue les critères éliminatoires formels C1, C2 et C3 fixés par la Décision 16."""
    c1_nocdf = np.nan
    c1_cdftrain = np.nan
    c1_v2 = np.nan
    status_c1 = "Non calculé"

    c2_nocdf = np.nan
    c2_cdftrain = np.nan
    c2_v2 = np.nan
    status_c2 = "Non calculé"

    if not df_increments.empty:
        ann = df_increments[df_increments["Periode"] == "Annuel_2019"]
        row_nocdf = ann[ann["Experiment"] == "DA_nocdf"]
        row_cdftrain = ann[ann["Experiment"] == "DA_cdftrain"]
        row_v2 = ann[ann["Experiment"] == "DA_v2"]

        if not row_nocdf.empty and not row_v2.empty:
            c1_nocdf = float(row_nocdf["Abs_Inc_L1_mean"].iloc[0])
            c1_v2 = float(row_v2["Abs_Inc_L1_mean"].iloc[0])
            if not row_cdftrain.empty:
                c1_cdftrain = float(row_cdftrain["Abs_Inc_L1_mean"].iloc[0])
            status_c1 = "Validé" if c1_v2 < c1_nocdf else "Non validé"

            c2_nocdf = float(row_nocdf["Abs_Total_Water_mm"].iloc[0])
            c2_v2 = float(row_v2["Abs_Total_Water_mm"].iloc[0])
            if not row_cdftrain.empty:
                c2_cdftrain = float(row_cdftrain["Abs_Total_Water_mm"].iloc[0])
            status_c2 = "Validé" if c2_v2 < c2_nocdf else "Non validé"

    criteria_rows = [
        {
            "Critere": "C1",
            "Description": "Incrément superficiel moyen couche 1 (|mean inc L1|)",
            "Periode": "Annuel_2019",
            "DA_nocdf": c1_nocdf,
            "DA_cdftrain": c1_cdftrain,
            "DA_v2": c1_v2,
            "Condition": "DA-V2 < DA-NoCDF",
            "Statut": status_c1,
        },
        {
            "Critere": "C2",
            "Description": "Bilan volumique d'eau ajoutée (|W_assim| mm)",
            "Periode": "Annuel_2019",
            "DA_nocdf": c2_nocdf,
            "DA_cdftrain": c2_cdftrain,
            "DA_v2": c2_v2,
            "Condition": "DA-V2 < DA-NoCDF",
            "Statut": status_c2,
        },
        {
            "Critere": "C3",
            "Description": "KGE journalier moyen sur b_l_chafia, b_s_jabeur, b_a_loudah",
            "Periode": "Annuel_2019",
            "DA_nocdf": m_kge_nocdf,
            "DA_cdftrain": m_kge_cdftrain,
            "DA_v2": m_kge_v2,
            "Condition": "DA-V2 >= DA-CDF-train - 0.05",
            "Statut": status_c3,
        },
    ]

    df_criteria = pd.DataFrame(criteria_rows)

    if status_c1 == "Validé" and status_c2 == "Validé" and status_c3 == "Validé":
        verdict = "Prometteur (extension 2016–2020 autorisée)"
    elif "Non validé" in [status_c1, status_c2, status_c3]:
        verdict = "Non validé (extension rejetée)"
    else:
        verdict = "En attente (critères incomplets ou C3 non calculé)"

    return df_criteria, verdict


def generate_diagnostics_table(runoff_dict, obs_compliance_dict, gleam_dict=None, ascat_dict=None):
    """Génère la table de synthèse des diagnostics de caractérisation."""
    c_nocdf = obs_compliance_dict.get("DA_nocdf", np.nan)
    c_cdftrain = obs_compliance_dict.get("DA_cdftrain", np.nan)
    c_v2 = obs_compliance_dict.get("DA_v2", np.nan)
    c_statut = "Validé" if (c_nocdf == 100.0 and c_cdftrain == 100.0 and c_v2 == 100.0) else "Échec"

    rows = [
        {
            "Diagnostic": "Garde_Fou_Source_Obs",
            "Description": "Conformité de source des observations assimilées (check_obs_source)",
            "DA_nocdf": f"{c_nocdf:.2f}%" if not np.isnan(c_nocdf) else "Non calculé",
            "DA_cdftrain": f"{c_cdftrain:.2f}%" if not np.isnan(c_cdftrain) else "Non calculé",
            "DA_v2": f"{c_v2:.2f}%" if not np.isnan(c_v2) else "Non calculé",
            "Unite": "%",
            "Statut": c_statut,
        },
        {
            "Diagnostic": "Bilan_Ruissellement_NoahMP",
            "Description": "Ruissellement total simulé par Noah-MP (Qs + Qsb)",
            "DA_nocdf": runoff_dict.get("nocdf", np.nan),
            "DA_cdftrain": runoff_dict.get("cdftrain", np.nan),
            "DA_v2": runoff_dict.get("v2", np.nan),
            "Unite": "mm/an",
            "Statut": "Calculé",
        },
        {
            "Diagnostic": "Correlation_ET_GLEAM",
            "Description": "Corrélation spatio-temporelle médiane avec GLEAM v4.3a (Annuel)",
            "DA_nocdf": gleam_dict.get("DA_nocdf", {}).get("Annuel_2019", np.nan) if gleam_dict else np.nan,
            "DA_cdftrain": gleam_dict.get("DA_cdftrain", {}).get("Annuel_2019", np.nan) if gleam_dict else np.nan,
            "DA_v2": gleam_dict.get("DA_v2", {}).get("Annuel_2019", np.nan) if gleam_dict else np.nan,
            "Unite": "-",
            "Statut": "Calculé" if gleam_dict else "Non calculé",
        },
        {
            "Diagnostic": "Correlation_RZSM_ASCAT",
            "Description": "Corrélation temporelle médiane avec ASCAT SWI T=20 (Couches 2-3, GMIA=0)",
            "DA_nocdf": ascat_dict.get("DA_nocdf", {}).get("Annuel_2019", np.nan) if ascat_dict else np.nan,
            "DA_cdftrain": ascat_dict.get("DA_cdftrain", {}).get("Annuel_2019", np.nan) if ascat_dict else np.nan,
            "DA_v2": ascat_dict.get("DA_v2", {}).get("Annuel_2019", np.nan) if ascat_dict else np.nan,
            "Unite": "-",
            "Statut": "Calculé" if ascat_dict else "Non calculé",
        },
    ]
    return pd.DataFrame(rows)


def compute_noahmp_runoff_budget(exp_dir, land_mask):
    """Calcule le volume annuel de ruissellement simulé (Qs + Qsb) en mm/an."""
    pattern = os.path.join(exp_dir, "output/**/SURFACEMODEL/**/LIS_HIST_*.d01.nc")
    hist_files = sorted(glob.glob(pattern, recursive=True))
    if not hist_files:
        raise FileNotFoundError(f"Aucun fichier LIS_HIST trouvé dans {exp_dir}")

    total_runoff_mm = 0.0
    for f in hist_files[:365]:
        with nc.Dataset(f, "r") as ds:
            if "Qs_tavg" not in ds.variables or "Qsb_tavg" not in ds.variables:
                raise KeyError(f"Variables de ruissellement manquantes dans {f}")
            qs = ds.variables["Qs_tavg"][:]
            qsb = ds.variables["Qsb_tavg"][:]
            if qs.ndim == 3:
                qs = qs[0]
            if qsb.ndim == 3:
                qsb = qsb[0]
            q_tot = qs[land_mask] + qsb[land_mask]
            total_runoff_mm += float(np.mean(q_tot)) * SECONDS_PER_DAY

    return total_runoff_mm


# -----------------------------------------------------------------------------
# 8. Génération du Rapport Markdown
# -----------------------------------------------------------------------------

def df_to_markdown(df):
    """Convertit un DataFrame pandas en tableau Markdown GitHub."""
    headers = [str(col) for col in df.columns]
    lines = []
    lines.append("| " + " | ".join(headers) + " |")
    lines.append("| " + " | ".join(["---"] * len(headers)) + " |")
    for _, row in df.iterrows():
        row_str = [str(row[col]) for col in df.columns]
        lines.append("| " + " | ".join(row_str) + " |")
    return "\n".join(lines)


def generate_markdown_report(df_criteria, df_increments, df_innovations, df_streamflow, df_diagnostics, verdict, metadata=None):
    """Génère le rapport synthétique sans aucune valeur numérique en dur."""
    if metadata is None:
        metadata = {}
    md_lines = []
    md_lines.append("# Rapport d'Évaluation du Pilote DA-V2 2019 (Décision 16)\n")
    md_lines.append(f"**Date de génération :** {metadata.get('run_date', 'N/A')}\n")
    md_lines.append(f"**Verdict Global Décision 16 :** {verdict}\n")

    md_lines.append("## 1. Critères Éliminatoires Formels (C1, C2, C3)\n")
    if not df_criteria.empty:
        c_df = df_criteria.copy()
        for col in ["DA_nocdf", "DA_cdftrain", "DA_v2"]:
            c_df[col] = c_df[col].apply(lambda x: f"{x:.4f}" if isinstance(x, (int, float)) and not np.isnan(x) else "Non calculé")
        md_lines.append(df_to_markdown(c_df))
        md_lines.append("\n")

    md_lines.append("## 2. Bilan des Incréments et de l'Eau Ajoutée par l'Assimilation (C1 & C2)\n")
    if not df_increments.empty:
        inc_df = df_increments.copy()
        for col in ["Inc_L1_mean", "Abs_Inc_L1_mean", "Inc_L2_mean", "Inc_L3_mean", "Inc_L4_mean", "Total_Water_mm", "Abs_Total_Water_mm"]:
            inc_df[col] = inc_df[col].apply(lambda x: f"{x:.4f}" if isinstance(x, (int, float)) and not np.isnan(x) else "N/A")
        md_lines.append(df_to_markdown(inc_df))
        md_lines.append("\n")

    md_lines.append("## 3. Statistiques des Innovations EnKF\n")
    if not df_innovations.empty:
        inv_df = df_innovations.copy()
        for col in ["Innov_mean", "Innov_std", "Innov_norm_std", "Lag1_autocorr"]:
            inv_df[col] = inv_df[col].apply(lambda x: f"{x:.4f}" if isinstance(x, (int, float)) and not np.isnan(x) else "N/A")
        md_lines.append(df_to_markdown(inv_df))
        md_lines.append("\n")

    md_lines.append("## 4. Évaluation Hydrologique HyMAP (C3 & Stations du Sebou)\n")
    if not df_streamflow.empty:
        st_df = df_streamflow.copy()
        kge_cols = [
            "Station_ID", "Bassin", "Pas", "KGE_OL_p1", "KGE_DA_nocdf",
            "KGE_DA_cdftrain", "KGE_DA_v2", "Delta_KGE_v2_vs_cdftrain", "Statut"
        ]
        disp_cols = [c for c in kge_cols if c in st_df.columns]
        sub_disp = st_df[disp_cols].copy()
        for col in ["KGE_OL_p1", "KGE_DA_nocdf", "KGE_DA_cdftrain", "KGE_DA_v2", "Delta_KGE_v2_vs_cdftrain"]:
            if col in sub_disp.columns:
                sub_disp[col] = sub_disp[col].apply(lambda x: f"{x:.4f}" if isinstance(x, (int, float)) and not np.isnan(x) else "Non calculé")
        md_lines.append("### 4.1 Synthèse KGE par station (Référence OL P1 incluse)\n")
        md_lines.append(df_to_markdown(sub_disp))
        md_lines.append("\n")

        b_df = st_df[st_df["Bassin"] == "Bouregreg"].copy()
        if not b_df.empty:
            md_lines.append("### 4.2 Décomposition analytique du KGE (Stations du Bouregreg)\n")
            decomp_rows = []
            exp_labels = [
                ("OL_p1", "Open-Loop (P1)"),
                ("DA_nocdf", "DA-NoCDF"),
                ("DA_cdftrain", "DA-CDF-train"),
                ("DA_v2", "DA-V2"),
            ]
            for _, r in b_df.iterrows():
                sid = r["Station_ID"]
                for ek, elab in exp_labels:
                    decomp_rows.append({
                        "Station": sid,
                        "Expérience": elab,
                        "KGE": f"{r[f'KGE_{ek}']:.4f}" if f"KGE_{ek}" in r and pd.notnull(r[f"KGE_{ek}"]) else "N/A",
                        "r": f"{r[f'r_{ek}']:.4f}" if f"r_{ek}" in r and pd.notnull(r[f"r_{ek}"]) else "N/A",
                        "alpha (dispersion)": f"{r[f'alpha_{ek}']:.4f}" if f"alpha_{ek}" in r and pd.notnull(r[f"alpha_{ek}"]) else "N/A",
                        "beta (volume)": f"{r[f'beta_{ek}']:.4f}" if f"beta_{ek}" in r and pd.notnull(r[f"beta_{ek}"]) else "N/A",
                        "PBIAS (%)": f"{r[f'PBIAS_{ek}']:.2f}%" if f"PBIAS_{ek}" in r and pd.notnull(r[f"PBIAS_{ek}"]) else "N/A",
                    })
            df_decomp = pd.DataFrame(decomp_rows)
            md_lines.append(df_to_markdown(df_decomp))
            md_lines.append("\n")
    md_lines.append("## 5. Diagnostics de Caractérisation et Garde-Fou\n")
    if not df_diagnostics.empty:
        d_df = df_diagnostics.copy()
        for col in ["DA_nocdf", "DA_cdftrain", "DA_v2"]:
            d_df[col] = d_df[col].apply(lambda x: f"{x:.4f}" if isinstance(x, (int, float)) and not np.isnan(x) else str(x))
        md_lines.append(df_to_markdown(d_df))
        md_lines.append("\n")

    return "\n".join(md_lines)


# -----------------------------------------------------------------------------
# 9. CLI & Orchestration
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Évaluation de la Décision 16 sur les simulations 2019.")
    parser.add_argument("--base-dir", type=str, default="experiments/da_v2", help="Dossier contenant les expériences DA.")
    parser.add_argument("--nocdf-name", type=str, default="DA_nocdf_2019", help="Nom du dossier DA-NoCDF.")
    parser.add_argument("--cdftrain-name", type=str, default="DA_cdftrain_2019", help="Nom du dossier DA-CDF-train.")
    parser.add_argument("--v2-name", type=str, default="DA_v2_2019", help="Nom du dossier DA-V2.")
    parser.add_argument("--domain-file", type=str,
                        default=os.path.join(P1_DIR, "data/lis_input/lis_input_NorthMor_5km.nc"),
                        help="Fichier domaine lis_input contenant le masque terre.")
    parser.add_argument("--obs-check-csv", type=str,
                        default="reports/check_obs_source_2019.csv",
                        help="Rapport CSV de conformité des observations.")
    parser.add_argument("--hymap-dir", type=str,
                        default=os.path.join(P1_DIR, "experiments/NorthMor/routing/output/P3_2019"),
                        help="Dossier des sorties routées HyMAP.")
    parser.add_argument("--stations-csv", type=str,
                        default=os.path.join(P1_DIR, "experiments/NorthMor/routing/stations/hymap_stations_pairing.csv"),
                        help="Table de correspondance des stations hydrométriques.")
    parser.add_argument("--obs-daily-csv", type=str,
                        default=os.path.join(P1_DIR, "data/streamflow_clean/obs_daily.csv"),
                        help="Fichier des débits journaliers observés.")
    parser.add_argument("--obs-monthly-csv", type=str,
                        default=os.path.join(P1_DIR, "data/streamflow_clean/obs_monthly.csv"),
                        help="Fichier des débits mensuels observés.")
    parser.add_argument("--output-dir", type=str, default="reports", help="Dossier de destination des rapports.")
    parser.add_argument("--opl-csv", type=str,
                        default=os.path.join(P1_DIR, "experiments/NorthMor/routing/output/OPL_2016_2020_corrigee/t7_sim_daily_12stations_corrigee.csv"),
                        help="Fichier CSV des débits journaliers de l'OL de référence P1.")
    parser.add_argument("--skip-hymap", action="store_true", help="Ignore l'évaluation HyMAP et marque C3 comme 'Non calculé'.")
    parser.add_argument("--skip-external-diags", action="store_true", help="Ignore le calcul des diagnostics externes GLEAM et ASCAT.")
    args = parser.parse_args()

    os.makedirs(args.output_dir, exist_ok=True)
    land_mask = load_domain_mask(args.domain_file)
    gmia_mask = load_gmia_mask()

    exp_map = {
        "DA_nocdf": os.path.join(args.base_dir, args.nocdf_name),
        "DA_cdftrain": os.path.join(args.base_dir, args.cdftrain_name),
        "DA_v2": os.path.join(args.base_dir, args.v2_name),
    }

    # Validation préalable P1 KGE
    max_p1_diff = validate_p1_bouregreg_2019_kge()
    print(f"[OK] Validation P1 KGE Bouregreg 2019 réussie (écart max = {max_p1_diff:.6e})")

    # 1. Contrôle Garde-Fou
    obs_compliance, faulty_cycles = check_obs_source_guardrail(exp_map, obs_csv=args.obs_check_csv, strict=True)
    print(f"[OK] Garde-fou d'assimilation vérifié avec succès : {obs_compliance}")

    # 2. Incréments et bilans d'eau
    incr_summaries = []
    innov_summaries = []
    runoff_dict = {}
    gleam_dict = {}
    ascat_dict = {}

    for exp_label, exp_path in exp_map.items():
        if os.path.exists(exp_path):
            df_incr, pooled_l1 = compute_increments_for_experiment(exp_path, land_mask)
            df_summ_incr = aggregate_increments_by_period(df_incr, pooled_l1, exp_label)
            if not df_summ_incr.empty:
                incr_summaries.append(df_summ_incr)

            df_cycles_innov, p_inv, p_ninv = compute_innovations_for_experiment(exp_path, land_mask)
            df_summ_innov = aggregate_innovations_by_period(df_cycles_innov, p_inv, p_ninv, exp_label)
            if not df_summ_innov.empty:
                innov_summaries.append(df_summ_innov)

            key = "nocdf" if "nocdf" in exp_label else ("cdftrain" if "cdftrain" in exp_label else "v2")
            runoff_dict[key] = compute_noahmp_runoff_budget(exp_path, land_mask)

            if not args.skip_external_diags:
                gleam_dict[exp_label] = compute_gleam_et_diagnostics(exp_path, land_mask)
                ascat_dict[exp_label] = compute_ascat_swi_diagnostics(exp_path, land_mask, gmia_mask)

    df_increments = pd.concat(incr_summaries, ignore_index=True) if incr_summaries else pd.DataFrame()
    df_innovations = pd.concat(innov_summaries, ignore_index=True) if innov_summaries else pd.DataFrame()

    # 3. Débits et KGE (C3)
    df_stations = pd.read_csv(args.stations_csv) if os.path.exists(args.stations_csv) else pd.DataFrame()
    df_streamflow, m_kge_nocdf, m_kge_cdftrain, m_kge_v2, status_c3 = evaluate_streamflow_for_experiments(
        args.hymap_dir, df_stations, args.obs_daily_csv, args.obs_monthly_csv,
        p1_opl_csv=getattr(args, "opl_csv", None), skip_hymap=args.skip_hymap
    )

    # 4. Évaluation des critères Décision 16
    df_criteria, verdict = evaluate_decision16_criteria(df_increments, m_kge_nocdf, m_kge_cdftrain, m_kge_v2, status_c3)

    # 5. Diagnostics complémentaires et garde-fou
    df_diagnostics = generate_diagnostics_table(runoff_dict, obs_compliance, gleam_dict, ascat_dict)

    # 6. Sauvegarde des CSV
    criteria_csv = os.path.join(args.output_dir, "phase4_decision16_criteria.csv")
    increments_csv = os.path.join(args.output_dir, "phase4_decision16_increments_by_period.csv")
    innovations_csv = os.path.join(args.output_dir, "phase4_decision16_innovations.csv")
    streamflow_csv = os.path.join(args.output_dir, "phase4_decision16_streamflow_kge.csv")
    diagnostics_csv = os.path.join(args.output_dir, "phase4_decision16_diagnostics.csv")
    report_md = os.path.join(args.output_dir, "phase4_decision16_report.md")

    df_criteria.to_csv(criteria_csv, index=False)
    df_increments.to_csv(increments_csv, index=False)
    df_innovations.to_csv(innovations_csv, index=False)
    df_streamflow.to_csv(streamflow_csv, index=False)
    df_diagnostics.to_csv(diagnostics_csv, index=False)

    meta = {
        "run_date": datetime.date.today().isoformat(),
        "base_dir": args.base_dir,
    }
    md_content = generate_markdown_report(df_criteria, df_increments, df_innovations, df_streamflow, df_diagnostics, verdict, meta)
    with open(report_md, "w", encoding="utf-8") as f:
        f.write(md_content)

    print(f"[OK] Critères enregistrés dans {criteria_csv}")
    print(f"[OK] Incréments enregistrés dans {increments_csv}")
    print(f"[OK] Innovations enregistrées dans {innovations_csv}")
    print(f"[OK] Débits enregistrés dans {streamflow_csv}")
    print(f"[OK] Diagnostics enregistrés dans {diagnostics_csv}")
    print(f"[OK] Rapport généré dans {report_md}")
    print(f"[VERDICT] {verdict}")


if __name__ == "__main__":
    main()
