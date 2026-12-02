#!/bin/bash
#SBATCH --job-name=bloc1bc_budget
#SBATCH --account=empowermed-ahl6xm8o7mg-DEFAULT-CPU
#SBATCH --partition=compute
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=00:45:00
#SBATCH --output=reports/slurm_bloc1bc_budget_%j.log
#SBATCH --error=reports/slurm_bloc1bc_budget_%j.err

set -euo pipefail
cd /home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling

echo "=== START $(date) | JOB $SLURM_JOB_ID | NODE $(hostname) ==="
/home/mohammad.elaabaribao/.conda/envs/smap-xai-audit/bin/python -u scripts/22_applied_water_bouregreg_and_components.py
echo "=== END $(date) ==="
