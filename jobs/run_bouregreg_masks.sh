#!/bin/bash
#SBATCH --job-name=bouregreg_masks
#SBATCH --account=empowermed-ahl6xm8o7mg-DEFAULT-CPU
#SBATCH --partition=compute
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --time=00:20:00
#SBATCH --output=reports/slurm_bouregreg_masks_%j.log
#SBATCH --error=reports/slurm_bouregreg_masks_%j.err

set -e
cd /home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling

PYTHON=/home/mohammad.elaabaribao/.conda/envs/smap-xai-audit/bin/python
$PYTHON scripts/21_build_bouregreg_masks.py
