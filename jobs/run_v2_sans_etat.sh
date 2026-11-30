#!/bin/bash
#SBATCH --job-name=v2_sans_etat
#SBATCH --account=empowermed-ahl6xm8o7mg-DEFAULT-CPU
#SBATCH --partition=compute
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --time=01:00:00
#SBATCH --output=reports/slurm_v2_sans_etat_%j.log
#SBATCH --error=reports/slurm_v2_sans_etat_%j.err

set -e
cd /home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling

PYTHON=/home/mohammad.elaabaribao/.conda/envs/smap-xai-audit/bin/python

echo "=== Running V2_sansEtat Evaluation ==="
echo "Node: $(hostname), Date: $(date)"
export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK

$PYTHON scripts/16_evaluate_v2_sans_etat.py

echo "=== V2_sansEtat Evaluation Finished: $(date) ==="
