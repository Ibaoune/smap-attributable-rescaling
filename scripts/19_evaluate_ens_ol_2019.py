#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/19_evaluate_ens_ol_2019.py

Évaluation post hoc de C3 (non décisionnelle, Décision 16, commit 3f2e1e0) :
- Importe directement les fonctions de scripts/12_evaluate_decision16.py sans le modifier.
- Calcule KGE, r, alpha, beta et PBIAS aux 3 stations du Bouregreg
  (b_l_chafia, b_s_jabeur, b_a_loudah) pour OL P1, ENS_OL_2019, DA-NoCDF,
  DA-CDF-train et DA-V2.
- Calcule la part expliquée par l'ensemble :
    (beta_ENSOL - beta_OLP1) / (beta_DA - beta_OLP1)
  pour chaque run DA.
- Calcule le ruissellement Noah-MP (Qs + Qsb, mm/an, moyenne domaine terre)
  d'ENS_OL_2019 avec la même fonction compute_noahmp_runoff_budget du script 12.
- Assertion obligatoire : reproduction de reports/phase4_decision16_streamflow_kge.csv
  pour OL P1 et les 3 DA à 1e-9 près.

Sorties :
  - reports/phase4_ens_ol_2019_streamflow.csv
  - reports/phase4_ens_ol_2019_runoff.csv
  - reports/phase4_ens_ol_2019_report.md
"""

import os
import glob
import datetime
import importlib.util

import numpy as np
import pandas as pd
import netCDF4 as nc

WORKSPACE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCRIPT12_PATH = os.path.join(WORKSPACE, "scripts", "12_evaluate_decision16.py")

spec12 = importlib.util.spec_from_file_location("evaluate_decision16", SCRIPT12_PATH)
ed16 = importlib.util.module_from_spec(spec12)
spec12.loader.exec_module(ed16)

P1_DIR = ed16.P1_DIR
DOMAIN_FILE = os.path.join(P1_DIR, "data/lis_input/lis_input_NorthMor_5km.nc")
HYMAP_DIR = os.path.join(P1_DIR, "experiments/NorthMor/routing/output/P3_2019")
STATIONS_CSV = os.path.join(P1_DIR, "experiments/NorthMor/routing/stations/hymap_stations_pairing.csv")
OBS_DAILY_CSV = os.path.join(P1_DIR, "data/streamflow_clean/obs_daily.csv")
OBS_MONTHLY_CSV = os.path.join(P1_DIR, "data/streamflow_clean/obs_monthly.csv")
OPL_CSV = os.path.join(P1_DIR, "experiments/NorthMor/routing/output/OPL_2016_2020_corrigee/t7_sim_daily_12stations_corrigee.csv")
OL_RUNOFF_CSV = os.path.join(WORKSPACE, "reports/phase4_ol_runoff_2019.csv")
REF_KGE_CSV = os.path.join(WORKSPACE, "reports/phase4_decision16_streamflow_kge.csv")
REF_DIAG_CSV = os.path.join(WORKSPACE, "reports/phase4_decision16_diagnostics.csv")

BASE_EXP = os.path.join(WORKSPACE, "experiments/da_v2")
REPORTS_DIR = os.path.join(WORKSPACE, "reports")
TARGET_BOUREGREG = ["b_l_chafia", "b_s_jabeur", "b_a_loudah"]
TOL_KGE = 1e-9
TOL_RUNOFF = 1e-6


def read_hymap_series_for_experiment(hymap_out_dir, exp_dir_name, df_stations):
    """Lit les séries journalières HyMAP (même convention que script 12)."""
    nc_dir = os.path.join(hymap_out_dir, exp_dir_name, "ROUTING")
    files = sorted(glob.glob(os.path.join(nc_dir, "**", "LIS_HIST_*.d01.nc"), recursive=True))
    if len(files) < 365:
        raise FileNotFoundError(f"Simulation HyMAP incomplète dans {nc_dir} ({len(files)}/365 jours)")

    series = {sid: {} for sid in df_stations["station_id"].unique()}
    for f in files:
        with nc.Dataset(f, "r") as ds:
            dt_str = ed16.parse_hymap_date_from_dataset(ds)
            flow = np.nan_to_num(ds.variables["Streamflow_tavg"][:].filled(0.0))
            if flow.ndim == 3:
                flow = flow[0]
            for _, row in df_stations.iterrows():
                sid = row["station_id"]
                r, c = int(row["row_hymap"]), int(row["col_hymap"])
                series[sid][dt_str] = float(flow[r, c])
    return series, len(files)


def lis_hist_window_info(exp_dir):
    files = sorted(glob.glob(os.path.join(exp_dir, "output/**/SURFACEMODEL/**/LIS_HIST_*.d01.nc"), recursive=True))[:365]
    dates = []
    for f in files:
        with nc.Dataset(f, "r") as ds:
            dates.append(ed16.parse_hymap_date_from_dataset(ds))
    return files, dates


def main():
    os.makedirs(REPORTS_DIR, exist_ok=True)
    df_stations = pd.read_csv(STATIONS_CSV)
    df_ref_kge = pd.read_csv(REF_KGE_CSV)
    df_ref_diag = pd.read_csv(REF_DIAG_CSV)

    # 1. Recalcul OL P1 + 3 DA via la fonction exacte du script 12
    df_s12, _, _, _, _ = ed16.evaluate_streamflow_for_experiments(
        HYMAP_DIR, df_stations, OBS_DAILY_CSV, OBS_MONTHLY_CSV, p1_opl_csv=OPL_CSV, skip_hymap=False
    )

    # 2. Assertion obligatoire à 1e-9 près contre reports/phase4_decision16_streamflow_kge.csv
    check_cols = []
    for m in ["KGE", "r", "alpha", "beta", "PBIAS"]:
        for ek in ["OL_p1", "DA_nocdf", "DA_cdftrain", "DA_v2"]:
            check_cols.append(f"{m}_{ek}")
    check_cols.append("Delta_KGE_v2_vs_cdftrain")

    max_abs_diff = 0.0
    for sid in TARGET_BOUREGREG:
        row_new = df_s12[df_s12["Station_ID"] == sid].iloc[0]
        row_ref = df_ref_kge[df_ref_kge["Station_ID"] == sid].iloc[0]
        for col in check_cols:
            v_new = float(row_new[col])
            v_ref = float(row_ref[col])
            diff = abs(v_new - v_ref)
            max_abs_diff = max(max_abs_diff, diff)
            assert diff <= TOL_KGE, (
                f"Écart > {TOL_KGE} sur {sid} / {col} : recalculé={v_new} vs référence={v_ref} (diff={diff})"
            )
    print(f"[ASSERT OK] OL P1 et 3 DA reproduisent {REF_KGE_CSV} (max_abs_diff = {max_abs_diff:.3e} <= {TOL_KGE:.0e})")

    # 3. Lecture HyMAP ENS_OL_2019 et évaluation sur les mêmes dates valides que le script 12
    df_obs_d = pd.read_csv(OBS_DAILY_CSV)
    df_opl = pd.read_csv(OPL_CSV)
    df_opl_2019 = df_opl[(df_opl["date"] >= "2019-01-01") & (df_opl["date"] <= "2019-12-31")].copy()
    ol_series = {
        sid: dict(zip(df_opl_2019["date"], df_opl_2019[sid].astype(float)))
        for sid in TARGET_BOUREGREG if sid in df_opl_2019.columns
    }
    da_series = {
        "nocdf": read_hymap_series_for_experiment(HYMAP_DIR, "DA_nocdf_2019", df_stations)[0],
        "cdftrain": read_hymap_series_for_experiment(HYMAP_DIR, "DA_cdftrain_2019", df_stations)[0],
        "v2": read_hymap_series_for_experiment(HYMAP_DIR, "DA_v2_2019", df_stations)[0],
    }
    ens_ol_series, n_hymap_ens_ol = read_hymap_series_for_experiment(HYMAP_DIR, "ENS_OL_2019", df_stations)

    rows_streamflow = []
    for sid in TARGET_BOUREGREG:
        sub_o = df_obs_d[
            (df_obs_d["station_id"] == sid)
            & (df_obs_d["date"] >= "2019-01-01")
            & (df_obs_d["date"] <= "2019-12-31")
        ].copy()
        sub_o = sub_o.dropna(subset=["q_m3s"]).sort_values("date")

        o_dates = sub_o["date"].tolist()
        o_vals = sub_o["q_m3s"].to_numpy()

        s_ol = np.array([ol_series.get(sid, {}).get(d, np.nan) for d in o_dates])
        s_ens = np.array([ens_ol_series.get(sid, {}).get(d, np.nan) for d in o_dates])
        s_no = np.array([da_series["nocdf"].get(sid, {}).get(d, np.nan) for d in o_dates])
        s_cd = np.array([da_series["cdftrain"].get(sid, {}).get(d, np.nan) for d in o_dates])
        s_v2 = np.array([da_series["v2"].get(sid, {}).get(d, np.nan) for d in o_dates])

        v_mask = np.isfinite(s_no) & np.isfinite(s_cd) & np.isfinite(s_v2) & np.isfinite(s_ol)
        assert np.isfinite(s_ens[v_mask]).all(), f"Valeurs non finies ENS_OL_2019 sur {sid}"

        m_ens = ed16.calc_metrics_p1(o_vals[v_mask], s_ens[v_mask])
        row_s12 = df_s12[df_s12["Station_ID"] == sid].iloc[0]

        beta_ol = float(row_s12["beta_OL_p1"])
        beta_ens = float(m_ens["beta"])
        beta_no = float(row_s12["beta_DA_nocdf"])
        beta_cd = float(row_s12["beta_DA_cdftrain"])
        beta_v2 = float(row_s12["beta_DA_v2"])

        part_no = (beta_ens - beta_ol) / (beta_no - beta_ol)
        part_cd = (beta_ens - beta_ol) / (beta_cd - beta_ol)
        part_v2 = (beta_ens - beta_ol) / (beta_v2 - beta_ol)

        rec = {
            "Station_ID": sid,
            "Bassin": "Bouregreg",
            "Pas": "Journalier",
            "N_jours_valides": int(v_mask.sum()),
            "N_fichiers_HyMAP_ENS_OL": int(n_hymap_ens_ol),
            "KGE_OL_p1": float(row_s12["KGE_OL_p1"]),
            "KGE_ENS_OL_2019": float(m_ens["KGE"]),
            "KGE_DA_nocdf": float(row_s12["KGE_DA_nocdf"]),
            "KGE_DA_cdftrain": float(row_s12["KGE_DA_cdftrain"]),
            "KGE_DA_v2": float(row_s12["KGE_DA_v2"]),
            "r_OL_p1": float(row_s12["r_OL_p1"]),
            "r_ENS_OL_2019": float(m_ens["r"]),
            "r_DA_nocdf": float(row_s12["r_DA_nocdf"]),
            "r_DA_cdftrain": float(row_s12["r_DA_cdftrain"]),
            "r_DA_v2": float(row_s12["r_DA_v2"]),
            "alpha_OL_p1": float(row_s12["alpha_OL_p1"]),
            "alpha_ENS_OL_2019": float(m_ens["alpha"]),
            "alpha_DA_nocdf": float(row_s12["alpha_DA_nocdf"]),
            "alpha_DA_cdftrain": float(row_s12["alpha_DA_cdftrain"]),
            "alpha_DA_v2": float(row_s12["alpha_DA_v2"]),
            "beta_OL_p1": beta_ol,
            "beta_ENS_OL_2019": beta_ens,
            "beta_DA_nocdf": beta_no,
            "beta_DA_cdftrain": beta_cd,
            "beta_DA_v2": beta_v2,
            "PBIAS_OL_p1": float(row_s12["PBIAS_OL_p1"]),
            "PBIAS_ENS_OL_2019": float(m_ens["PBIAS"]),
            "PBIAS_DA_nocdf": float(row_s12["PBIAS_DA_nocdf"]),
            "PBIAS_DA_cdftrain": float(row_s12["PBIAS_DA_cdftrain"]),
            "PBIAS_DA_v2": float(row_s12["PBIAS_DA_v2"]),
            "Part_expliquee_DA_nocdf": float(part_no),
            "Part_expliquee_DA_cdftrain": float(part_cd),
            "Part_expliquee_DA_v2": float(part_v2),
            "Max_abs_diff_vs_decision16_csv": float(max_abs_diff),
        }
        rows_streamflow.append(rec)
        print(
            f"[OK] {sid}: KGE_OL={rec['KGE_OL_p1']:.4f}, KGE_ENS_OL={rec['KGE_ENS_OL_2019']:.4f}, "
            f"beta_OL={beta_ol:.4f}, beta_ENS_OL={beta_ens:.4f}, "
            f"Part(nocdf={part_no:.4f}, cdftrain={part_cd:.4f}, v2={part_v2:.4f})"
        )

    df_streamflow_out = pd.DataFrame(rows_streamflow)
    out_streamflow_csv = os.path.join(REPORTS_DIR, "phase4_ens_ol_2019_streamflow.csv")
    df_streamflow_out.to_csv(out_streamflow_csv, index=False)
    print(f"[OK] Écrit : {out_streamflow_csv}")

    # 4. Ruissellement Noah-MP (Qs + Qsb, mm/an, moyenne domaine terre) — définition identique au script 12
    land_mask = ed16.load_domain_mask(DOMAIN_FILE)
    row_diag_runoff = df_ref_diag[df_ref_diag["Diagnostic"] == "Bilan_Ruissellement_NoahMP"].iloc[0]
    df_ol_runoff = pd.read_csv(OL_RUNOFF_CSV)
    ol_p1_runoff_ref = float(df_ol_runoff[df_ol_runoff["Run"] == "OL_p1"]["Runoff_Qs_plus_Qsb_mm_an"].iloc[0])

    runoff_targets = [
        ("ENS_OL_2019", os.path.join(BASE_EXP, "ENS_OL_2019"), np.nan),
        ("DA_nocdf", os.path.join(BASE_EXP, "DA_nocdf_2019"), float(row_diag_runoff["DA_nocdf"])),
        ("DA_cdftrain", os.path.join(BASE_EXP, "DA_cdftrain_2019"), float(row_diag_runoff["DA_cdftrain"])),
        ("DA_v2", os.path.join(BASE_EXP, "DA_v2_2019"), float(row_diag_runoff["DA_v2"])),
    ]

    rows_runoff = [
        {
            "Run": "OL_p1",
            "n_LIS_HIST": int(df_ol_runoff[df_ol_runoff["Run"] == "OL_p1"]["n_LIS_HIST"].iloc[0]),
            "first_date": str(df_ol_runoff[df_ol_runoff["Run"] == "OL_p1"]["first_date"].iloc[0]),
            "last_date": str(df_ol_runoff[df_ol_runoff["Run"] == "OL_p1"]["last_date"].iloc[0]),
            "Runoff_Qs_plus_Qsb_mm_an": ol_p1_runoff_ref,
            "Reference_csv_mm_an": ol_p1_runoff_ref,
            "Abs_diff": 0.0,
        }
    ]
    for label, exp_dir, ref_val in runoff_targets:
        files, dates = lis_hist_window_info(exp_dir)
        assert len(files) == 365, f"{label}: {len(files)} fichiers LIS_HIST"
        assert dates[0] == "2019-01-01" and dates[-1] == "2019-12-31", f"{label}: fenêtre {dates[0]}..{dates[-1]}"
        val = float(ed16.compute_noahmp_runoff_budget(exp_dir, land_mask))
        diff = abs(val - ref_val) if np.isfinite(ref_val) else np.nan
        if np.isfinite(ref_val):
            assert diff <= TOL_RUNOFF, f"{label}: runoff {val} vs ref {ref_val} (diff={diff})"
        rows_runoff.append({
            "Run": label,
            "n_LIS_HIST": len(files),
            "first_date": dates[0],
            "last_date": dates[-1],
            "Runoff_Qs_plus_Qsb_mm_an": val,
            "Reference_csv_mm_an": ref_val,
            "Abs_diff": diff,
        })
        print(f"[OK] Ruissellement {label}: {val:.6f} mm/an")

    df_runoff_out = pd.DataFrame(rows_runoff)
    out_runoff_csv = os.path.join(REPORTS_DIR, "phase4_ens_ol_2019_runoff.csv")
    df_runoff_out.to_csv(out_runoff_csv, index=False)
    print(f"[OK] Écrit : {out_runoff_csv}")

    # 5. Rapport Markdown sans chiffre en dur ni phrase interprétative
    md_lines = [
        "# Évaluation post hoc de C3 : ENS_OL_2019 (Décision 16)\n",
        f"- **Date de génération :** {datetime.date.today().isoformat()}",
        "- **Statut :** Analyse post hoc non décisionnelle (Décision 16). Le verdict de la Décision 16 reste inchangé.",
        f"- **Vérification de reproduction (OL P1 et 3 DA vs `reports/phase4_decision16_streamflow_kge.csv`) :** écart maximal absolu = `{max_abs_diff:.3e}` (seuil `{TOL_KGE:.0e}`).",
        "- **Sorties CSV :** `reports/phase4_ens_ol_2019_streamflow.csv`, `reports/phase4_ens_ol_2019_runoff.csv`\n",
        "## 1. Métriques hydrologiques journalières aux 3 stations du Bouregreg (2019)\n",
    ]

    exp_specs = [
        ("OL_p1", "OL_p1"),
        ("ENS_OL_2019", "ENS_OL_2019"),
        ("DA_nocdf", "DA_nocdf"),
        ("DA_cdftrain", "DA_cdftrain"),
        ("DA_v2", "DA_v2"),
    ]
    decomp_rows = []
    for _, r in df_streamflow_out.iterrows():
        for ek, elab in exp_specs:
            decomp_rows.append({
                "Station_ID": r["Station_ID"],
                "Run": elab,
                "N_jours": int(r["N_jours_valides"]),
                "KGE": f"{r[f'KGE_{ek}']:.4f}",
                "r": f"{r[f'r_{ek}']:.4f}",
                "alpha": f"{r[f'alpha_{ek}']:.4f}",
                "beta": f"{r[f'beta_{ek}']:.4f}",
                "PBIAS (%)": f"{r[f'PBIAS_{ek}']:.2f}",
            })
    md_lines.append(ed16.df_to_markdown(pd.DataFrame(decomp_rows)))
    md_lines.append("\n")

    md_lines.append("## 2. Part expliquée par l'ensemble : $(\\beta_{\\text{ENSOL}} - \\beta_{\\text{OLP1}}) / (\\beta_{\\text{DA}} - \\beta_{\\text{OLP1}})$\n")
    part_rows = []
    for _, r in df_streamflow_out.iterrows():
        part_rows.append({
            "Station_ID": r["Station_ID"],
            "beta_OL_p1": f"{r['beta_OL_p1']:.4f}",
            "beta_ENS_OL_2019": f"{r['beta_ENS_OL_2019']:.4f}",
            "Part_DA_nocdf": f"{r['Part_expliquee_DA_nocdf']:.4f}",
            "Part_DA_cdftrain": f"{r['Part_expliquee_DA_cdftrain']:.4f}",
            "Part_DA_v2": f"{r['Part_expliquee_DA_v2']:.4f}",
        })
    md_lines.append(ed16.df_to_markdown(pd.DataFrame(part_rows)))
    md_lines.append("\n")

    md_lines.append("## 3. Bilan de ruissellement Noah-MP en moyenne sur le domaine terre (`Qs + Qsb`, mm/an)\n")
    runoff_md = df_runoff_out[["Run", "n_LIS_HIST", "first_date", "last_date", "Runoff_Qs_plus_Qsb_mm_an"]].copy()
    runoff_md["Runoff_Qs_plus_Qsb_mm_an"] = runoff_md["Runoff_Qs_plus_Qsb_mm_an"].map(lambda x: f"{x:.4f}")
    md_lines.append(ed16.df_to_markdown(runoff_md))
    md_lines.append("")

    out_report_md = os.path.join(REPORTS_DIR, "phase4_ens_ol_2019_report.md")
    with open(out_report_md, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines))
    print(f"[OK] Écrit : {out_report_md}")


if __name__ == "__main__":
    main()
