#!/bin/bash
#SBATCH --job-name=xgb_shap_eval
#SBATCH --account=empowermed-ahl6xm8o7mg-DEFAULT-CPU
#SBATCH --partition=compute
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --time=01:00:00
#SBATCH --output=reports/slurm_xgb_shap_%j.log
#SBATCH --error=reports/slurm_xgb_shap_%j.err

set -e
cd /home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling

PYTHON=/home/mohammad.elaabaribao/.conda/envs/smap-xai-audit/bin/python

echo "=== Running XGBoost TreeSHAP Evaluation ==="
echo "Node: $(hostname), Date: $(date)"
export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK

$PYTHON scripts/15_evaluate_xgboost_shap.py

echo "=== XGBoost TreeSHAP Evaluation Finished: $(date) ==="
