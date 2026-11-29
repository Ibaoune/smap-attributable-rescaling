#!/bin/bash
#SBATCH --job-name=remap_runoff_2019
#SBATCH --account=empowermed-ahl6xm8o7mg-DEFAULT-CPU
#SBATCH --partition=compute
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=16
#SBATCH --time=00:30:00
#SBATCH --output=/home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling/reports/remap_runoff_2019_%j.log
#SBATCH --error=/home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling/reports/remap_runoff_2019_%j.err

set -e
cd /home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/NoahMP_Morocco
source arch/arch_toubkal.env

echo "=== [1/3] Remapping DA_nocdf_2019 ==="
python3 experiments/NorthMor/routing/scripts/remap_runoff_da_nocdf_2019.py

echo "=== [2/3] Remapping DA_cdftrain_2019 ==="
python3 experiments/NorthMor/routing/scripts/remap_runoff_da_cdftrain_2019.py

echo "=== [3/3] Remapping DA_v2_2019 ==="
python3 experiments/NorthMor/routing/scripts/remap_runoff_da_v2_2019.py

echo "=== All 3 remappings completed successfully! ==="
