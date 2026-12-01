#!/bin/bash
# v98 local panel. S = scratch holding up/ (mkup.py of bots/v15 + mk98.py arms). Two lanes run side by side:
#  lane P (puppets): v75 (fidelity) and G2 x 7 Clankers puppets x seeds 1-6, then fresh seeds 7-12
#  lane T (test opponents): gate base v75 vs G2 on sognefjord against rusht, cutt, mirror, spiker, seats A/B, seeds 1-6;
#          then other maps identical: v75 vs G2 against rusht on fano, hallands, gotland, seats A/B, seed 1
S=$1; E=experiments/2026-12-01-v98-others-defence; G=experiments/2026-11-30-gauntlet/run.py; P=${PAR:-4}
[ -d $S/arch/spiker ] || python3 -I bots/arch/mk.py $S/arch > $S/arch.log 2>&1
(
  for a in v75 G2; do
    python3 -I $G $S/up $a $S/pn_$a --base v75 --maps sognefjord --seeds 1 2 3 4 5 6 --par $P --pupdir $E/puppets > $S/pn_$a.log 2>&1
    echo "P $a s1-6 done" >> $S/progress.txt
  done
  for a in v75 G2; do
    python3 -I $G $S/up $a $S/pf_$a --base v75 --maps sognefjord --seeds 7 8 9 10 11 12 --par $P --pupdir $E/puppets > $S/pf_$a.log 2>&1
    echo "P $a s7-12 done" >> $S/progress.txt
  done
) &
(
  python3 -I tools/gate.py --us base=$S/up/v75 --us var=$S/up/G2 --opp rusht=$S/up/rusht --opp cutt=$S/up/cutt --opp mirror=base \
    --opp spiker=$S/arch/spiker --maps sognefjord --seats A,B --seeds 1-6 --par $P --out $S/gate_g2.jsonl --scratch $S/gate > $S/gate_g2.txt 2>&1
  echo "T gate done" >> $S/progress.txt
  python3 -I tools/gate.py --us base=$S/up/v75 --us var=$S/up/G2 --opp rusht=$S/up/rusht --maps fano,hallands,gotland --seats A,B \
    --seeds 1-1 --par $P --out $S/gate_other.jsonl --scratch $S/gate_o > $S/gate_other.txt 2>&1
  echo "T other done" >> $S/progress.txt
) &
wait
