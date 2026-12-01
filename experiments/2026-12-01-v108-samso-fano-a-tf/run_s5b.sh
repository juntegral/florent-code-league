#!/bin/bash
# v108 S5 fresh seeds: new TF puppets 7-12 (V75 and S5), RUSHT / CUTT / mirror 7-12 paired, clankers_samso_A s1 again
# (TLE 1 turn under load in run_s5.sh). bash run_s5b.sh S
cd "$(dirname "$0")/../.."
S=$1; E=experiments/2026-12-01-v108-samso-fano-a-tf; R=$E/res; G=experiments/2026-11-30-gauntlet/run.py
rm -rf $S/q7
for B in v75 S5; do
  python3 -I $G $S/ar $B $S/q7 --pupdir $E/puppets --base v75 --seats A --maps samso --seeds 7 8 9 10 11 12 --par 2 \
    2>&1 | grep "^| tf"; rm -rf $S/q7/rep
done
cp $S/q7/res.jsonl $R/pup_S5_s7-12.jsonl
rm -rf $S/qc
python3 -I $G $S/ar S5 $S/qc --base v75 --seats A --maps samso --teams clankers --seeds 1 --par 1 2>&1 | grep "^| cl"
python3 -I tools/gate.py --us base=$S/ar/v75 --us var=$S/ar/S5 --opp rusht=$S/ar/rusht --opp cutt=$S/ar/cutt \
  --opp mirror=base --cells samso:A --seeds 7-12 --par 2 --out $R/gate_S5_s7-12.jsonl --scratch $S/gate 2>&1 \
  | grep -A12 "== matrix"
rm -rf $S/gate $S/qc/rep
echo DONE
