#!/bin/bash
# v98 incremental check on top of v95 (sognefjord mines.raid, uploaded as v73). S2 = scratch with up/ built from the merged
# bots/v15 (base v75 = v95's sognefjord) and the G2 arm.
#  lane P: fresh seeds 7-9 on the three puppets v75 reproduced best (clk69b, clk67c, clk67a), base and G2
#  lane T: gate base v75 vs G2 on sognefjord against mirror, rusht, cutt, spiker, seats A/B, seeds 1-3; then other maps, seed 1
S=$1; E=experiments/2026-12-01-v98-others-defence; G=experiments/2026-11-30-gauntlet/run.py; P=${PAR:-4}
[ -d $S/arch/spiker ] || python3 -I bots/arch/mk.py $S/arch > $S/arch.log 2>&1
(
  for a in v75 G2; do
    python3 -I $G $S/up $a $S/pf_$a --base v75 --maps sognefjord --teams clk69b clk67c clk67a --seeds 7 8 9 --par $P --pupdir $E/puppets > $S/pf_$a.log 2>&1
    echo "P $a s7-9 done" >> $S/progress.txt
  done
) &
(
  python3 -I tools/gate.py --us base=$S/up/v75 --us var=$S/up/G2 --opp mirror=base --opp rusht=$S/up/rusht --opp cutt=$S/up/cutt \
    --opp spiker=$S/arch/spiker --maps sognefjord --seats A,B --seeds 1-3 --par $P --out $S/gate_g2.jsonl --scratch $S/gate > $S/gate_g2.txt 2>&1
  echo "T gate done" >> $S/progress.txt
  python3 -I tools/gate.py --us base=$S/up/v75 --us var=$S/up/G2 --opp rusht=$S/up/rusht --maps fano,hallands --seats A,B \
    --seeds 1-1 --par $P --out $S/gate_other.jsonl --scratch $S/gate_o > $S/gate_other.txt 2>&1
  echo "T other done" >> $S/progress.txt
) &
wait
