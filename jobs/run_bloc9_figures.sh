#!/bin/bash
#SBATCH --job-name=bloc9_figs
#SBATCH --account=empowermed-ahl6xm8o7mg-DEFAULT-CPU
#SBATCH --partition=compute
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=00:30:00
#SBATCH --output=logs/bloc9_figs_%j.log
#SBATCH --error=logs/bloc9_figs_%j.err

set -euo pipefail
cd /home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling
mkdir -p logs figures/phase5/en

PYTHON=/home/mohammad.elaabaribao/.conda/envs/smap-xai-audit/bin/python

echo "=== Running anti-hardcoded limits pytest suite ==="
$PYTHON -m pytest -v tests/test_figures_no_hardcoded_limits.py tests/test_phase5_figures_no_hardcoded.py

echo "=== Generating Bloc 9 publication figures ==="
$PYTHON scripts/28_phase5_publication_figures.py
