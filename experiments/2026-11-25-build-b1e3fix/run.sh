#!/bin/bash
# Local identity / CPU grids of the b1e3fix build, through the step 4-5 runner (at most 2 games at a time; it refuses the sealed and
# verdict maps). Trees (scratch, experiments/2026-11-25-hyp-build/mkbots.py, cpu.soft_us 10^9):
#   $S/ref  = bots/v15 at e24130f (v20, the live version): id_v20 = SHIP3D+HOLDN+MARK
#   $S/cand = this build's bots/v15 (committed HEAD): id_base20 = BASE20+MARK, id_ring20, id_fold20, id_relay20
# grid: v4d, spike_raider, early_sentinel, siege_drain x senja, fano, dovre, hallands, tjorn, heimaey x both seats, seed 1, --tle 0
# (the 48-pair grid of experiments/2026-11-25-build-r3active and build-c1n-e3). Rows to rows_<NAME>.jsonl, log to run_<NAME>.log,
# replays outside the repo. A failed command prints EXIT n.   S=<scratch> run.sh [NAME ...]
set -u
cd "$(dirname "$0")/../.."
E=experiments/2026-11-25-build-b1e3fix
R=experiments/2026-11-25-v15-step45/rungames15.py
IDOPP=bots/v4d/main.py,bots/_probe/spike_raider.py,bots/_probe/early_sentinel.py,bots/_probe/siege_drain.py
IDMAPS=senja,fano,dovre,hallands,tjorn,heimaey
one() {   # NAME BOT
  export RG_KEEP=$S/replays_$1 RG_BOTS=$S/
  rm -f $E/rows_$1.jsonl
  { echo "\$ RG_KEEP=$RG_KEEP python3 -I $R $E/rows_$1.jsonl --grid $2 $IDOPP $IDMAPS 1 --swap --tle 0"
    python3 -I $R $E/rows_$1.jsonl --grid $2 $IDOPP $IDMAPS 1 --swap --tle 0 || echo "EXIT $?"
  } > $E/run_$1.log 2>&1
  echo "done $1: $(grep -c . $E/rows_$1.jsonl) rows"
}
for N in ${@:-idref idbase20 idring20 idfold20 idrelay20}; do
  case $N in
    idref)     one idref     $S/ref/v15/id_v20.py ;;
    idbase20)  one idbase20  $S/cand/v15/id_base20.py ;;
    idring20)  one idring20  $S/cand/v15/id_ring20.py ;;
    idfold20)  one idfold20  $S/cand/v15/id_fold20.py ;;
    idrelay20) one idrelay20 $S/cand/v15/id_relay20.py ;;
  esac
done
