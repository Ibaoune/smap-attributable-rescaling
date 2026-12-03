#!/bin/bash
#SBATCH --job-name=p6_blocB
#SBATCH --account=empowermed-ahl6xm8o7mg-DEFAULT-CPU
#SBATCH --partition=compute
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=00:40:00
#SBATCH --output=logs/p6_blocB_%j.log
#SBATCH --error=logs/p6_blocB_%j.err

set -euo pipefail
cd /home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling
mkdir -p logs reports/phase6 figures/phase6/en

/home/mohammad.elaabaribao/.conda/envs/smap-xai-audit/bin/python scripts/34_phase6_blocB_bouregreg_increments.py
