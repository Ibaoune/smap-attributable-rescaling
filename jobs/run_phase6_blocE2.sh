#!/bin/bash
#SBATCH --job-name=p6_blocE2
#SBATCH --account=empowermed-ahl6xm8o7mg-DEFAULT-CPU
#SBATCH --partition=compute
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=00:20:00
#SBATCH --output=logs/p6_blocE2_%j.log
#SBATCH --error=logs/p6_blocE2_%j.err

set -euo pipefail
cd /home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling
mkdir -p logs reports/phase6

/home/mohammad.elaabaribao/.conda/envs/smap-xai-audit/bin/python scripts/38_phase6_blocE2_forecast_var_check.py --target-val 0.0025 --top-k 15 --window-hours 24 --min-cycle-obs 100
