#!/bin/bash
# v97 final batch (one shell): S = scratch with S/ar/{v75,X,rusht,cutt,spiker,sentry}.
#  1. puppets: base v75 cells still missing + X on all aland/senja puppets, seeds 1 2 (p_v75, p_X)
#  2. gate RUSHT / CUTT / mirror seeds 1-3, SPIKER / SENTRY seed 1, aland A/B senja A/B (gate_*.jsonl)
#  3. fresh seeds 7-10 on the faithful puppet cells, v75 and X (f_v75, f_X)
#  4. other maps identical: hallands A / tjorn B v RUSHT seed 1, v75 and X (gate_other.jsonl)
cd "$(dirname "$0")/../.."
S=$1; PAR=${2:-6}; G=experiments/2026-11-30-gauntlet/run.py; P=experiments/2026-12-01-v97-aland-senja/puppets
python3 -I $G $S/ar v75 $S/p_v75 --base v75 --maps aland senja --seats A B --seeds 1 2 --par $PAR --pupdir $P > $S/p_v75.log 2>&1
python3 -I $G $S/ar X $S/p_X --base v75 --maps aland senja --seats A B --seeds 1 2 --par $PAR --pupdir $P > $S/p_X.log 2>&1
python3 -I tools/gate.py --us base=$S/ar/v75 --us var=$S/ar/X --opp rusht=$S/ar/rusht --opp cutt=$S/ar/cutt \
  --opp mirror=$S/ar/v75 --cells aland:A,aland:B,senja:A,senja:B --seeds 1-3 --par $PAR \
  --out $S/gate_rcm.jsonl --scratch $S/g1 --by-cell > $S/gate_rcm.txt 2>&1
python3 -I tools/gate.py --us base=$S/ar/v75 --us var=$S/ar/X --opp spiker=$S/ar/spiker --opp sentry=$S/ar/sentry \
  --cells aland:A,aland:B,senja:A,senja:B --seeds 1-1 --par $PAR --out $S/gate_arch.jsonl --scratch $S/g2 --by-cell > $S/gate_arch.txt 2>&1
for b in v75 X; do
  python3 -I $G $S/ar $b $S/f_$b --base v75 --maps aland senja --teams tf68 clk68 mer61 fab69 --seats A B --seeds 7 8 9 10 \
    --par $PAR --pupdir $P > $S/f_$b.log 2>&1
done
python3 -I tools/gate.py --us base=$S/ar/v75 --us var=$S/ar/X --opp rusht=$S/ar/rusht --cells hallands:A,tjorn:B \
  --seeds 1-1 --par $PAR --out $S/gate_other.jsonl --scratch $S/g3 > $S/gate_other.txt 2>&1
echo BATCH DONE
