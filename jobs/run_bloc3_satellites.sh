#!/bin/bash
#SBATCH --job-name=bloc3_sat
#SBATCH --account=empowermed-ahl6xm8o7mg-DEFAULT-CPU
#SBATCH --partition=compute
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=00:45:00
#SBATCH --output=reports/slurm_bloc3_sat_%j.log
#SBATCH --error=reports/slurm_bloc3_sat_%j.err

set -euo pipefail
cd /home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling

echo "=== START $(date) | JOB $SLURM_JOB_ID | NODE $(hostname) ==="
/home/mohammad.elaabaribao/.conda/envs/smap-xai-audit/bin/python -u scripts/25_phase4_corrected_ascat_gleam.py
echo "=== END $(date) ==="
