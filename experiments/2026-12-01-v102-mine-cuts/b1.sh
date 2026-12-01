#!/bin/bash
# v102 batch 1 (one shell): per cell, base v75 and the cell's arms
#  gate: RUSHT / CUTT / mirror (v75) seeds 1-3, SPIKER / SENTRY seed 1 (g102.py: Ti r200 / end, mines laid)
#  puppets: the cell's puppets seeds 1-2 (gauntlet run.py, replays in S/p_<arm>/rep)
# S = scratch with S/ar/{v75,rusht,cutt,spiker,sentry,<arms>} (bots/arch/mk.py, mk102.py) and S/pups (puppets)
cd "$(dirname "$0")/../.."
S=$1; PAR=${2:-4}; E=experiments/2026-12-01-v102-mine-cuts; G=experiments/2026-11-30-gauntlet/run.py
cell() {  # cell MAP SEAT "ARMS" "PUPTEAMS"
  local m=$1 s=$2 arms=$3 teams=$4 us="--us base=$S/ar/v75"
  for a in $arms; do us="$us --us $a=$S/ar/$a"; done
  python3 -I $E/g102.py $us --opp rusht=$S/ar/rusht --opp cutt=$S/ar/cutt --opp mirror=$S/ar/v75 \
    --cells $m:$s --seeds 1-3 --par $PAR --out $S/gate_${m}_$s.jsonl --scratch $S/g_${m}_$s > $S/gate_${m}_$s.txt 2>&1
  python3 -I $E/g102.py $us --opp spiker=$S/ar/spiker --opp sentry=$S/ar/sentry \
    --cells $m:$s --seeds 1-1 --par $PAR --out $S/gate_${m}_$s.jsonl --scratch $S/g_${m}_$s >> $S/gate_${m}_$s.txt 2>&1
  for a in v75 $arms; do
    python3 -I $G $S/ar $a $S/p_$a --base v75 --maps $m --seats $s --teams $teams --seeds 1 2 --par $PAR --pupdir $S/pups \
      >> $S/p_$a.log 2>&1
  done
  echo "CELL $m $s DONE $(date +%H:%M:%S)"
}
cell fano B "FB1 FB2" "clk69 clkb69 mer61 tf70 tfn clm70b"
cell hallands A "HA1 HA2" "clk68 pan67 clm70a tf merch"
cell samso B "SB1" "clk68 clm70b clankers"
cell samso A "SA1" "clk69 tf68 tfn clm70a"
cell hallands B "HB1" "tf61 clk61 mer61 fab61 cfd61 pan68"
cell heimaey A "HE1" "pan67 clm66a tf"
echo BATCH DONE
