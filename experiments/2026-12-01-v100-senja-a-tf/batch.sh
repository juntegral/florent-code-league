#!/bin/bash
# v100 batch: bash batch.sh S [PAR]   (S/ar = bots/arch/mk.py folders + mk100.py arms; S/pups = senja A puppets:
# tf68 / cfd61 / clk68 from experiments/2026-12-01-v97-aland-senja/puppets, tfv54 = experiments/2026-11-30-v78-cells tf_senja_A)
cd "$(dirname "$0")/../.."
S=$1; PAR=${2:-4}; G=experiments/2026-11-30-gauntlet/run.py; R=experiments/2026-12-01-v100-senja-a-tf/res
# 1. puppets senja A, paired seeds 1-6 then fresh 7-12 (base v75 = the shipped bots/v15 before v100)
for b in v75 P4; do
  python3 -I $G $S/ar $b $S/p_$b --base v75 --maps senja --seats A --seeds 1 2 3 4 5 6 7 8 9 10 11 12 --par $PAR \
    --pupdir $S/pups > $S/p_$b.log 2>&1
done
# 2. gate senja A: RUSHT / CUTT / mirror / SPIKER / SENTRY, seeds 1-6, then RUSHT / CUTT / mirror fresh 7-12
python3 -I tools/gate.py --us base=$S/ar/v75 --us var=$S/ar/P4 --opp rusht=$S/ar/rusht --opp cutt=$S/ar/cutt \
  --opp mirror=base --opp spiker=$S/ar/spiker --opp sentry=$S/ar/sentry --cells senja:A --seeds 1-6 --par $PAR \
  --out $R/gate_a.jsonl --scratch $S/g1 > $R/gate_a.txt 2>&1
python3 -I tools/gate.py --us base=$S/ar/v75 --us var=$S/ar/P4 --opp rusht=$S/ar/rusht --opp cutt=$S/ar/cutt \
  --opp mirror=base --cells senja:A --seeds 7-12 --par $PAR --out $R/gate_a712.jsonl --scratch $S/g2 > $R/gate_a712.txt 2>&1
# 3. identity: senja B and other maps (the post / spawn options are senja A only)
python3 -I tools/gate.py --us base=$S/ar/v75 --us var=$S/ar/P4 --opp rusht=$S/ar/rusht --opp cutt=$S/ar/cutt \
  --opp mirror=base --cells senja:B --seeds 1-2 --par $PAR --out $R/gate_b.jsonl --scratch $S/g3 > $R/gate_b.txt 2>&1
python3 -I tools/gate.py --us base=$S/ar/v75 --us var=$S/ar/P4 --opp rusht=$S/ar/rusht \
  --cells hallands:A,tjorn:B,aland:A,andoya:B,fano:A,samso:B --seeds 1-1 --par $PAR --out $R/gate_other.jsonl \
  --scratch $S/g4 > $R/gate_other.txt 2>&1
echo BATCH DONE
