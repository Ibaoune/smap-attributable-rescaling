#!/bin/bash
#SBATCH --job-name=xgb_train_fold
#SBATCH --account=empowermed-ahl6xm8o7mg-DEFAULT-CPU
#SBATCH --partition=compute
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --time=01:00:00
#SBATCH --array=0-4
#SBATCH --output=reports/slurm_xgb_train_%A_%a.log
#SBATCH --error=reports/slurm_xgb_train_%A_%a.err

set -e
cd /home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling

PYTHON=/home/mohammad.elaabaribao/.conda/envs/smap-xai-audit/bin/python

echo "=== Running XGBoost Training for Fold ${SLURM_ARRAY_TASK_ID} ==="
echo "Node: $(hostname), Date: $(date)"
export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK

$PYTHON scripts/14_train_phase2c_xgboost_fold.py --fold ${SLURM_ARRAY_TASK_ID}

echo "=== Fold ${SLURM_ARRAY_TASK_ID} Finished: $(date) ==="
