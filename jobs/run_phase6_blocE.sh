#!/bin/bash
#SBATCH --job-name=p6_blocE
#SBATCH --account=empowermed-ahl6xm8o7mg-DEFAULT-CPU
#SBATCH --partition=compute
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=00:25:00
#SBATCH --output=logs/p6_blocE_%j.log
#SBATCH --error=logs/p6_blocE_%j.err

set -euo pipefail
cd /home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling
mkdir -p logs reports/phase6

/home/mohammad.elaabaribao/.conda/envs/smap-xai-audit/bin/python scripts/35_phase6_blocE_filter_calibration.py
