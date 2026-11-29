#!/bin/bash
#SBATCH --job-name=eval_d16
#SBATCH --output=reports/eval_decision16_%j.log
#SBATCH --error=reports/eval_decision16_%j.err
#SBATCH --account=empowermed-ahl6xm8o7mg-DEFAULT-CPU
#SBATCH --partition=compute
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --time=02:00:00

cd /srv/lustre01/project/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling
source /home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/NoahMP_Morocco/arch/arch_toubkal.env

echo "=== Lancement Evaluation Decision 16 ==="
date
python3 scripts/12_evaluate_decision16.py
EXIT_CODE=$?
echo "=== Fin Evaluation Decision 16 (Exit Code: $EXIT_CODE) ==="
date
exit $EXIT_CODE
