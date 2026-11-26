#!/bin/bash
# Identity / CPU grid of the state-slot build (docs/build-stateslot-2026-11-26.md), through the step 4-5 runner (at most 2 games
# at a time per call; it refuses the sealed and verdict maps). Trees (scratch, experiments/2026-11-25-hyp-build/mkbots.py,
# cpu.soft_us 10^9 so the time branch is deterministic; mkbots.txt):
#   $S/ref  = bots/v15 at e24130f (v20, the live version): id_v20 = SHIP3D+HOLDN+MARK
#   $S/cand = bots/v15 at fc9572e (this build):           id_base20 = BASE20+MARK (= v20's sets)
# grid: v4d, spike_raider, early_sentinel, siege_drain x senja, fano, dovre, hallands, tjorn, heimaey x both seats, seed 1, --tle 0
# (the 48-pair grid of experiments/2026-11-25-presend10; --tle 0 as there: the identity needs a play that does not hang on the
# machine's timing; the 10 ms limit is checked on the server-game reruns, --tle 10). Replays outside the repo.
#   S=<scratch> run.sh NAME      NAME in idref, idcand. A failed command prints EXIT n.
set -u
cd "$(dirname "$0")/../.."
E=experiments/2026-11-26-build-stateslot
R=experiments/2026-11-25-v15-step45/rungames15.py
IDOPP=bots/v4d/main.py,bots/_probe/spike_raider.py,bots/_probe/early_sentinel.py,bots/_probe/siege_drain.py
IDMAPS=senja,fano,dovre,hallands,tjorn,heimaey
one() {   # NAME BOT
  export RG_KEEP=$S/replays_$1 RG_BOTS=$S/
  mkdir -p $RG_KEEP
  rm -f $E/rows_$1.jsonl
  { echo "\$ RG_KEEP=\$S/replays_$1 python3 -I $R $E/rows_$1.jsonl --grid ${2/$S/\$S} $IDOPP $IDMAPS 1 --swap --tle 0"
    python3 -I $R $E/rows_$1.jsonl --grid $2 $IDOPP $IDMAPS 1 --swap --tle 0 || echo "EXIT $?"
  } > $E/run_$1.log 2>&1
  echo "done $1: $(grep -c . $E/rows_$1.jsonl) rows"
}
for N in "$@"; do
  case $N in
    idref)  one idref  $S/ref/v15/id_v20.py ;;
    idcand) one idcand $S/cand/v15/id_base20.py ;;
  esac
done
