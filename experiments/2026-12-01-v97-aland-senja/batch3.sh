#!/bin/bash
# v97 batch 3 (arm XS2 = S4 senja A + A2a aland A intercept; seat B of both maps = the base by construction):
#  aland A puppets (XS2, seeds 1 2), gate aland:A RUSHT/CUTT/mirror seeds 1-3 (XS2 only; the base is in gate_rcm),
#  SPIKER/SENTRY seed 1 on aland:A, senja:A (base + XS2), fresh seeds 7-10 on the faithful cells (base + XS2),
#  other maps identical (hallands A, tjorn B v RUSHT seed 1).   bash batch3.sh S [PAR]
cd "$(dirname "$0")/../.."
S=$1; PAR=${2:-6}; G=experiments/2026-11-30-gauntlet/run.py; P=experiments/2026-12-01-v97-aland-senja/puppets
python3 -I $G $S/ar XS2 $S/p_XS2 --base v75 --maps aland --seats A --seeds 1 2 --par $PAR --pupdir $P > $S/p_XS2.log 2>&1
python3 -I tools/gate.py --us var=$S/ar/XS2 --opp rusht=$S/ar/rusht --opp cutt=$S/ar/cutt --opp mirror=$S/ar/v75 \
  --cells aland:A --seeds 1-3 --par $PAR --out $S/gate_xs2.jsonl --scratch $S/g6 > $S/gate_xs2.txt 2>&1
python3 -I tools/gate.py --us base=$S/ar/v75 --us var=$S/ar/XS2 --opp spiker=$S/ar/spiker --opp sentry=$S/ar/sentry \
  --cells aland:A,senja:A --seeds 1-1 --par $PAR --out $S/gate_arch2.jsonl --scratch $S/g7 --by-cell > $S/gate_arch2.txt 2>&1
for b in v75 XS2; do
  python3 -I $G $S/ar $b $S/f_$b --base v75 --maps aland senja --teams tf68 clk68 mer61 fab69 --seats A --seeds 7 8 9 10 \
    --par $PAR --pupdir $P > $S/f_$b.log 2>&1
done
python3 -I tools/gate.py --us base=$S/ar/v75 --us var=$S/ar/XS2 --opp rusht=$S/ar/rusht --cells hallands:A,tjorn:B \
  --seeds 1-1 --par $PAR --out $S/gate_other.jsonl --scratch $S/g3 > $S/gate_other.txt 2>&1
echo BATCH3 DONE
