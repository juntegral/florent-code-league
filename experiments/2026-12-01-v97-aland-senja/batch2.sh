#!/bin/bash
# v97 batch 2 (arm Y: tjorn / dovre / lofoten mine lists): gauntlet puppets of those maps (v75, Y; seed 1), then gate
# RUSHT / CUTT / mirror seeds 1-2 on both seats.  bash batch2.sh S [PAR]
cd "$(dirname "$0")/../.."
S=$1; PAR=${2:-6}; G=experiments/2026-11-30-gauntlet/run.py
for b in v75 Y; do
  python3 -I $G $S/ar $b $S/q_$b --base v75 --maps tjorn dovre lofoten --seats A B --seeds 1 --par $PAR > $S/q_$b.log 2>&1
done
python3 -I tools/gate.py --us base=$S/ar/v75 --us var=$S/ar/Y --opp rusht=$S/ar/rusht --opp cutt=$S/ar/cutt \
  --opp mirror=$S/ar/v75 --maps tjorn,dovre,lofoten --seeds 1-2 --par $PAR \
  --out $S/gate_y.jsonl --scratch $S/g4 --by-cell > $S/gate_y.txt 2>&1
echo BATCH2 DONE
