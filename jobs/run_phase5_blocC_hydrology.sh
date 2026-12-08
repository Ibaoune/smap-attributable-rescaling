#!/bin/bash
#SBATCH --job-name=blocC_hydro
#SBATCH --account=empowermed-ahl6xm8o7mg-DEFAULT-CPU
#SBATCH --partition=compute
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=00:30:00
#SBATCH --output=logs/blocC_hydro_%j.log
#SBATCH --error=logs/blocC_hydro_%j.err

set -euo pipefail
cd /home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling

/home/mohammad.elaabaribao/.conda/envs/smap-xai-audit/bin/python -u scripts/32_phase5_blocC_hydrology_diagnostics_2019.py
