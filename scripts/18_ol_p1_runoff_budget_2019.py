#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/18_ol_p1_runoff_budget_2019.py

Ruissellement Noah-MP (Qs + Qsb) 2019 en moyenne sur le domaine pour l'OL de P1,
calculé par la fonction compute_noahmp_runoff_budget du script 12 (diagnostic
Bilan_Ruissellement_NoahMP), sans duplication de code.

Source OL P1 : NoahMP_Morocco/experiments/NorthMor/matrix_2016_2020/OPL_noirr_2016_2020
(sortie LIS dont le ruissellement alimente la configuration HyMAP
lis_hymap2_opl_2016_2020_corrigee.config).

La fonction du script 12 prend les 365 premiers LIS_HIST triés de <exp_dir>/output/**.
Pour l'OL P1 (2016-2020), un répertoire de staging contient des liens symboliques vers
les seuls dossiers mensuels output/2019-01 ... output/2019-12, ce qui reproduit la
fenêtre des runs DA (fichiers LIS_HIST_20190102 ... LIS_HIST_20200101).

Contrôles :
  - la fonction appliquée aux 3 runs DA reproduit reports/phase4_decision16_diagnostics.csv (tol 1e-6) ;
  - le staging OL donne 365 fichiers, dates LIS 2019-01-01 ... 2019-12-31 contiguës.

Sortie : reports/phase4_ol_runoff_2019.csv
"""

import os
import glob
import datetime
import importlib.util

import numpy as np
import pandas as pd
import netCDF4 as nc

WORKSPACE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
spec = importlib.util.spec_from_file_location("evaluate_decision16", os.path.join(WORKSPACE, "scripts/12_evaluate_decision16.py"))
ed16 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ed16)

P1_DIR = ed16.P1_DIR
DOMAIN_FILE = os.path.join(P1_DIR, "data/lis_input/lis_input_NorthMor_5km.nc")
OL_DIR = os.path.join(P1_DIR, "experiments/NorthMor/matrix_2016_2020/OPL_noirr_2016_2020")
STAGE_DIR = os.path.join(WORKSPACE, "data/interim/ol_p1_2019_stage")
DIAG_CSV = os.path.join(WORKSPACE, "reports/phase4_decision16_diagnostics.csv")
OUT_CSV = os.path.join(WORKSPACE, "reports/phase4_ol_runoff_2019.csv")
BASE_EXP = os.path.join(WORKSPACE, "experiments/da_v2")
DA_RUNS = {"DA_nocdf": "DA_nocdf_2019", "DA_cdftrain": "DA_cdftrain_2019", "DA_v2": "DA_v2_2019"}
YEAR = 2019
TOL = 1e-6


def window_info(exp_dir):
    files = sorted(glob.glob(os.path.join(exp_dir, "output/**/SURFACEMODEL/**/LIS_HIST_*.d01.nc"), recursive=True))[:365]
    dates = []
    for f in files:
        with nc.Dataset(f) as ds:
            dates.append(datetime.datetime.strptime(ed16.parse_hymap_date_from_dataset(ds), "%Y-%m-%d").date())
    return files, dates


def main():
    land_mask = ed16.load_domain_mask(DOMAIN_FILE)

    # Staging OL P1
    stage_out = os.path.join(STAGE_DIR, "output")
    os.makedirs(stage_out, exist_ok=True)
    for m in range(1, 13):
        src = os.path.join(OL_DIR, "output", f"{YEAR}-{m:02d}")
        dst = os.path.join(stage_out, f"{YEAR}-{m:02d}")
        if not os.path.isdir(src):
            raise FileNotFoundError(src)
        if not os.path.islink(dst):
            os.symlink(src, dst)

    rows = []
    df_diag = pd.read_csv(DIAG_CSV)
    row_diag = df_diag[df_diag["Diagnostic"] == "Bilan_Ruissellement_NoahMP"].iloc[0]

    targets = [(k, os.path.join(BASE_EXP, v), v) for k, v in DA_RUNS.items()]
    targets.append(("OL_p1", STAGE_DIR, os.path.relpath(OL_DIR, os.path.dirname(P1_DIR))))

    for label, exp_dir, src_label in targets:
        files, dates = window_info(exp_dir)
        expected = [datetime.date(YEAR, 1, 1) + datetime.timedelta(days=i) for i in range(len(dates))]
        assert len(files) == 365, f"{label}: {len(files)} fichiers"
        assert dates == expected, f"{label}: dates non contiguës ou décalées ({dates[0]} ... {dates[-1]})"
        val = ed16.compute_noahmp_runoff_budget(exp_dir, land_mask)
        committed = float(row_diag[label]) if label in row_diag.index else np.nan
        diff = abs(val - committed) if np.isfinite(committed) else np.nan
        if np.isfinite(committed):
            assert diff < TOL, f"{label}: {val} vs committé {committed}"
        rows.append({
            "Run": label,
            "Source": src_label,
            "n_LIS_HIST": len(files),
            "first_LIS_file": os.path.basename(files[0]),
            "last_LIS_file": os.path.basename(files[-1]),
            "first_date": str(dates[0]),
            "last_date": str(dates[-1]),
            "Runoff_Qs_plus_Qsb_mm_an": val,
            "Committed_phase4_decision16_diagnostics": committed,
            "Abs_diff": diff,
        })
        print(f"[OK] {label}: {val:.6f} mm/an", flush=True)

    pd.DataFrame(rows).to_csv(OUT_CSV, index=False)
    print(f"[OK] Écrit : {OUT_CSV}")


if __name__ == "__main__":
    main()
