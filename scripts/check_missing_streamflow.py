import os
import glob
import netCDF4 as nc
import numpy as np
import pandas as pd

P1_ROUTING = "/home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/NoahMP_Morocco/experiments/NorthMor/routing"
STATIONS_CSV = os.path.join(P1_ROUTING, "stations/hymap_stations_pairing.csv")
df_st = pd.read_csv(STATIONS_CSV)

stations = [
    ("b_l_chafia", "Bouregreg"),
    ("b_s_jabeur", "Bouregreg"),
    ("b_a_loudah", "Bouregreg"),
    ("ain_timedrine", "Sebou"),
    ("azzaba", "Sebou"),
    ("dar_el_hamra", "Sebou"),
    ("pont_ait_aissa", "Sebou"),
    ("ait_khabbach", "Sebou"),
    ("pont_de_mdez", "Sebou")
]

st_coords = {}
for sid, b in stations:
    row = df_st[df_st["station_id"] == sid].iloc[0]
    st_coords[sid] = (int(row["row_hymap"]), int(row["col_hymap"]), b)

runs = {
    "OL P1": os.path.join(P1_ROUTING, "output/OPL_2016_2020_corrigee/ROUTING"),
    "DA-NoCDF": os.path.join(P1_ROUTING, "output/P3_2019/DA_nocdf_2019/ROUTING"),
    "DA-CDF-train": os.path.join(P1_ROUTING, "output/P3_2019/DA_cdftrain_2019/ROUTING"),
    "DA-V2": os.path.join(P1_ROUTING, "output/P3_2019/DA_v2_2019/ROUTING")
}

results = {sid: {r_name: 0 for r_name in runs} for sid, _ in stations}
total_days = {r_name: 0 for r_name in runs}

for r_name, r_dir in runs.items():
    if r_name == "OL P1":
        files = sorted(glob.glob(os.path.join(r_dir, "2019*", "LIS_HIST_2019*.d01.nc")))
    else:
        files = sorted(glob.glob(os.path.join(r_dir, "**", "LIS_HIST_*.d01.nc"), recursive=True))

    total_days[r_name] = len(files)
    print(f"Run {r_name}: found {len(files)} daily files for 2019", flush=True)

    for f in files:
        with nc.Dataset(f, "r") as ds:
            var = ds.variables["Streamflow_tavg"]
            raw_data = var[:]
            if raw_data.ndim == 3:
                raw_data = raw_data[0]

            for sid, (r, c, _) in st_coords.items():
                val = raw_data[r, c]
                is_missing = False
                if np.ma.is_masked(val):
                    is_missing = True
                elif np.isnan(float(val)):
                    is_missing = True

                if is_missing:
                    results[sid][r_name] += 1

print("\n=== MISSING/MASKED STREAMFLOW DAYS IN 2019 ===", flush=True)
table_rows = []
for sid, b in stations:
    row_dict = {
        "Station": sid,
        "Bassin": b,
        "Row": st_coords[sid][0],
        "Col": st_coords[sid][1],
    }
    for r_name in runs:
        row_dict[r_name] = results[sid][r_name]
    table_rows.append(row_dict)

df_res = pd.DataFrame(table_rows)
print(df_res.to_string(index=False), flush=True)

# Also save to CSV
df_res.to_csv("reports/phase4_missing_streamflow_days_2019.csv", index=False)
print("Saved to reports/phase4_missing_streamflow_days_2019.csv", flush=True)
