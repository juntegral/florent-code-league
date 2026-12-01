#!/bin/bash
# v102 batch 2 (one shell, after b1): gotland GT1 (race.skip_mines) on S/ar2 (bots/arch/mk.py of the branch with
# race.skip_mines; base v75 there = the same play as S/ar/v75), puppets in S/pups2. Same layout as b1.sh.
cd "$(dirname "$0")/../.."
S=$1; PAR=${2:-4}; E=experiments/2026-12-01-v102-mine-cuts; G=experiments/2026-11-30-gauntlet/run.py; A=$S/ar2
cell() {
  local m=$1 s=$2 arms=$3 teams=$4 us="--us base=$A/v75"
  for a in $arms; do us="$us --us $a=$A/$a"; done
  python3 -I $E/g102.py $us --opp rusht=$A/rusht --opp cutt=$A/cutt --opp mirror=$A/v75 \
    --cells $m:$s --seeds 1-3 --par $PAR --out $S/gate_${m}_$s.jsonl --scratch $S/g_${m}_$s > $S/gate_${m}_$s.txt 2>&1
  python3 -I $E/g102.py $us --opp spiker=$A/spiker --opp sentry=$A/sentry \
    --cells $m:$s --seeds 1-1 --par $PAR --out $S/gate_${m}_$s.jsonl --scratch $S/g_${m}_$s >> $S/gate_${m}_$s.txt 2>&1
  for a in v75 $arms; do
    python3 -I $G $A $a $S/p2_$a --base v75 --maps $m --seats $s --teams $teams --seeds 1 2 --par $PAR --pupdir $S/pups2 \
      >> $S/p2_$a.log 2>&1
  done
  echo "CELL $m $s DONE $(date +%H:%M:%S)"
}
cell gotland A "GT1" "tf clankers o1 fable"
cell gotland B "GT1" "tf clankers clm68b"
echo BATCH2 DONE
