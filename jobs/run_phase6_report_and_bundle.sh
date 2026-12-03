#!/bin/bash
#SBATCH --job-name=p6_report
#SBATCH --account=empowermed-ahl6xm8o7mg-DEFAULT-CPU
#SBATCH --partition=compute
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:15:00
#SBATCH --output=logs/p6_report_%j.log
#SBATCH --error=logs/p6_report_%j.err

set -euo pipefail
cd /home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling
mkdir -p logs reports/phase6 docs

/home/mohammad.elaabaribao/.conda/envs/smap-xai-audit/bin/python scripts/39_generate_phase6_closure_report.py
