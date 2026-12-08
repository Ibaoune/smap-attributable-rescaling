#!/bin/bash
#SBATCH --job-name=p3_final_audit
#SBATCH --account=empowermed-ahl6xm8o7mg-DEFAULT-CPU
#SBATCH --partition=compute
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=00:20:00
#SBATCH --output=/home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling/logs/p3_final_audit_%j.log
#SBATCH --error=/home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling/logs/p3_final_audit_%j.err

set -eo pipefail
export LD_LIBRARY_PATH="${LD_LIBRARY_PATH:-}"
source /home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/NoahMP_Morocco/arch/arch_toubkal.env
which ncdump || true
/home/mohammad.elaabaribao/.conda/envs/smap-xai-audit/bin/python \
  /home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling/scripts/40_p3_final_audit_metadata.py
