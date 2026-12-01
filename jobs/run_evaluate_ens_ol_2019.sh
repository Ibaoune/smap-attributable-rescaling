#!/bin/bash
#SBATCH --job-name=eval_ens_ol
#SBATCH --account=empowermed-ahl6xm8o7mg-DEFAULT-CPU
#SBATCH --partition=compute
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --time=01:00:00
#SBATCH --output=reports/slurm_ens_ol_2019_%j.log
#SBATCH --error=reports/slurm_ens_ol_2019_%j.err

set -e
cd /home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling

PYTHON=/home/mohammad.elaabaribao/.conda/envs/smap-xai-audit/bin/python
$PYTHON scripts/19_evaluate_ens_ol_2019.py
