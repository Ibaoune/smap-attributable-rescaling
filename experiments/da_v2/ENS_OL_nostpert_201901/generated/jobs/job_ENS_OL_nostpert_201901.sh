#!/bin/bash
#SBATCH --job-name=ENS_OL_nostpert_201901
#SBATCH --output=/srv/lustre01/project/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling/experiments/da_v2/ENS_OL_nostpert_201901/logs/012019/ENS_OL_nostpert_201901_%j.log
#SBATCH --error=/srv/lustre01/project/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling/experiments/da_v2/ENS_OL_nostpert_201901/logs/012019/ENS_OL_nostpert_201901_%j.err
#SBATCH --time=06:00:00
#SBATCH --account=empowermed-ahl6xm8o7mg-DEFAULT-CPU
#SBATCH --partition=compute
#SBATCH --nodes=1
#SBATCH --ntasks=32

set -e
RUN_DIR="/srv/lustre01/project/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling/experiments/da_v2/ENS_OL_nostpert_201901/run"
mkdir -p "$RUN_DIR"
for d in data src arch shared domain; do
    if [ -d "/home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/NoahMP_Morocco/$d" ]; then
        ln -sfn "/home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/NoahMP_Morocco/$d" "$RUN_DIR/$d"
    fi
done
cd "$RUN_DIR"

source arch/arch_toubkal.env

echo "============================================="
echo " LIS NorthMor - ENS_OL_nostpert_201901"
echo " Start: 2019-01-01 | End: 2019-02-01"
echo "============================================="

time mpirun -n 32 ./src/lisf/lis/LIS -f /srv/lustre01/project/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling/experiments/da_v2/ENS_OL_nostpert_201901/generated/configs/lis_ENS_OL_nostpert_201901.config

echo "============================================="
echo " Validation restart 2019-02-01 00:00"
echo "============================================="
ls -la /srv/lustre01/project/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling/experiments/da_v2/ENS_OL_nostpert_201901/output/2019-01/SURFACEMODEL/201902/LIS_RST_NOAHMP401_201902010000.d01.nc
