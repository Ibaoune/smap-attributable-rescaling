#!/bin/bash
#SBATCH --job-name=bourg_et_chk
#SBATCH --account=empowermed-ahl6xm8o7mg-DEFAULT-CPU
#SBATCH --partition=compute
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=00:20:00
#SBATCH --output=logs/bourg_et_chk_%j.log
#SBATCH --error=logs/bourg_et_chk_%j.err

set -euo pipefail
cd /home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling
mkdir -p logs

/home/mohammad.elaabaribao/.conda/envs/smap-xai-audit/bin/python scripts/30_bouregreg_gleam_et_and_obs_balance_2019.py
