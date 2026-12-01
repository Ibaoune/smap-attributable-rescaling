#!/bin/bash
#SBATCH --job-name=ol_p1_runoff
#SBATCH --account=empowermed-ahl6xm8o7mg-DEFAULT-CPU
#SBATCH --partition=compute
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --time=01:00:00
#SBATCH --output=reports/slurm_ol_p1_runoff_%j.log
#SBATCH --error=reports/slurm_ol_p1_runoff_%j.err

set -e
cd /home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling
PYTHON=/home/mohammad.elaabaribao/.conda/envs/smap-xai-audit/bin/python
$PYTHON scripts/18_ol_p1_runoff_budget_2019.py
