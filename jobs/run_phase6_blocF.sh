#!/bin/bash
#SBATCH --job-name=p6_blocF
#SBATCH --account=empowermed-ahl6xm8o7mg-DEFAULT-CPU
#SBATCH --partition=compute
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=00:25:00
#SBATCH --output=logs/p6_blocF_%j.log
#SBATCH --error=logs/p6_blocF_%j.err

set -euo pipefail
cd /home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling
mkdir -p logs reports/phase6

/home/mohammad.elaabaribao/.conda/envs/smap-xai-audit/bin/python scripts/36_phase6_blocF_ensemble_water_origin.py
