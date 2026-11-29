#!/bin/bash
#SBATCH --job-name=fig_da16
#SBATCH --account=empowermed-ahl6xm8o7mg-DEFAULT-CPU
#SBATCH --partition=compute
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --time=01:00:00
#SBATCH --output=reports/fig_da16_%j.log
#SBATCH --error=reports/fig_da16_%j.err

set -e
cd /home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling

echo "=== Lancement de la génération des figures F12-F16 ==="
date

python3 scripts/13_figures_da_pilot.py

echo "=== Fin de la génération des figures ==="
date
