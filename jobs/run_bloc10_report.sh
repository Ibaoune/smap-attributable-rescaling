#!/bin/bash
#SBATCH --job-name=bloc10_rep
#SBATCH --account=empowermed-ahl6xm8o7mg-DEFAULT-CPU
#SBATCH --partition=compute
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=4G
#SBATCH --time=00:05:00
#SBATCH --output=logs/bloc10_rep_%j.log
#SBATCH --error=logs/bloc10_rep_%j.err

set -euo pipefail
cd /home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling
mkdir -p logs

/home/mohammad.elaabaribao/.conda/envs/smap-xai-audit/bin/python scripts/29_generate_phase5_overnight_report.py
