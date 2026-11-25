#!/bin/bash
# Identity grids of the acting R3 build (experiments/2026-11-25-build-r3active), through the step 4-5 runner (at most 2
# games at a time; it refuses the sealed and verdict maps). Trees (scratch, experiments/2026-11-25-hyp-build/mkbots.py,
# cpu.soft_us fixed at 10^9 so the time branch is deterministic):
#   $S/base = bots/v15 at 177a62b (HEAD before this build): id_mark = SHIP3D+MARK
#   $S/cand = this build's bots/v15: id_mark = SHIP3D+MARK (line.relay False), id_r3s = SHIP3D+RELAY_SHADOW+MARK,
#             id_r3a = SHIP3D+RELAY+MARK+REPORT (line.relay True: not an identity arm; CPU and caught-exception check on
#             the grid: debug.report prints the guard's V3ERR lines and the runner counts them as caught_errors)
# grid: v4d, spike_raider, early_sentinel, siege_drain x senja, fano, dovre, hallands, tjorn, heimaey x both seats,
#   seed 1, --tle 0 (as experiments/2026-11-25-build-r3shadow/run.sh).
# Rows to rows_<NAME>.jsonl, log to run_<NAME>.log, replays outside the repo. A failed command prints EXIT n.
#   S=<scratch> run.sh [NAME ...]
set -u
cd "$(dirname "$0")/../.."
E=experiments/2026-11-25-build-r3active
R=experiments/2026-11-25-v15-step45/rungames15.py
IDOPP=bots/v4d/main.py,bots/_probe/spike_raider.py,bots/_probe/early_sentinel.py,bots/_probe/siege_drain.py
IDMAPS=senja,fano,dovre,hallands,tjorn,heimaey
one() {   # NAME BOT OPP MAPS TLE
  export RG_KEEP=$S/replays_$1 RG_BOTS=$S/
  rm -f $E/rows_$1.jsonl
  { echo "\$ RG_KEEP=$RG_KEEP python3 -I $R $E/rows_$1.jsonl --grid $2 $3 $4 1 --swap --tle $5"
    python3 -I $R $E/rows_$1.jsonl --grid $2 $3 $4 1 --swap --tle $5 || echo "EXIT $?"
  } > $E/run_$1.log 2>&1
  echo "done $1: $(grep -c . $E/rows_$1.jsonl) rows"
}
for N in ${@:-idbase idoff idr3s idr3a}; do
  case $N in
    idbase) one idbase $S/base/v15/id_mark.py $IDOPP $IDMAPS 0 ;;
    idoff)  one idoff  $S/cand/v15/id_mark.py $IDOPP $IDMAPS 0 ;;
    idr3s)  one idr3s  $S/cand/v15/id_r3s.py  $IDOPP $IDMAPS 0 ;;
    idr3a)  one idr3a  $S/cand/v15/id_r3a.py  $IDOPP $IDMAPS 0 ;;
  esac
done
