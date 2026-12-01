#!/bin/bash
# v108 S5 check (base V75 rows are in res/gate_S3_s1-6.jsonl, res/pup_new_s1-6_I3.jsonl, res/pup_old_s1-2_S3.jsonl):
# bash run_s5.sh S
cd "$(dirname "$0")/../.."
S=$1; E=experiments/2026-12-01-v108-samso-fano-a-tf; R=$E/res; G=experiments/2026-11-30-gauntlet/run.py
python3 -I tools/gate.py --us base=$S/ar/S5 --opp rusht=$S/ar/rusht --opp cutt=$S/ar/cutt --opp mirror=$S/ar/v75 \
  --opp spiker=$S/ar/spiker --opp sentry=$S/ar/sentry --cells samso:A --seeds 1-6 --par 2 --out $R/gate_S5_s1-6.jsonl \
  --scratch $S/gate 2>&1 | grep -A4 "== matrix"
rm -rf $S/q5
python3 -I $G $S/ar S5 $S/q5 --pupdir $E/puppets --base v75 --seats A --maps samso --seeds 1 2 3 4 5 6 --par 2 2>&1 | grep "^| tf"
python3 -I $G $S/ar S5 $S/q5 --base v75 --seats A --maps samso --teams clankers tf --seeds 1 2 --par 2 2>&1 | grep "^| "
python3 -I $G $S/ar S5 $S/q5 --pupdir experiments/2026-12-01-v86-tf-rush/puppets --base v75 --seats A --maps samso \
  --seeds 1 2 --par 2 2>&1 | grep "^| t"
cp $S/q5/res.jsonl $R/pup_S5.jsonl
python3 -I tools/gate.py --us base=$S/ar/v75 --us var=$S/ar/S5 --opp rusht=$S/ar/rusht \
  --cells samso:B,fano:A --seeds 1 --par 2 --out $R/ident_S5.jsonl --scratch $S/gate 2>&1 | grep "pairs="
rm -rf $S/q5/rep $S/gate
echo DONE
