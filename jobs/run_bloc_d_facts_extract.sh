#!/bin/bash
#SBATCH --job-name=bloc_d_facts
#SBATCH --account=empowermed-ahl6xm8o7mg-DEFAULT-CPU
#SBATCH --partition=compute
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=00:15:00
#SBATCH --output=logs/bloc_d_facts_%j.log
#SBATCH --error=logs/bloc_d_facts_%j.err

set -euo pipefail
cd /home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling
mkdir -p logs

/home/mohammad.elaabaribao/.conda/envs/smap-xai-audit/bin/python scripts/31_extract_manuscript_facts_v2_tables.py
