#!/bin/bash
# Identity grid of the R1 cleanup build (docs/build-r1clean-2026-11-26.md), the method of experiments/2026-11-26-build-stateslot/run.sh:
#   ref  = the rows of experiments/2026-11-26-build-stateslot/rows_idref.jsonl (bots/v15 at e24130f = v20, entry id_v20.py = SHIP3D+HOLDN+MARK,
#          cpu.soft_us 10^9; replays kept in scratch $S/replays_idref, played with the same runner and flags)
#   cand = bots/v15 at the build commit, entry id_base26.py = BASE26+MARK, cpu.soft_us 10^9 (mkbots.txt)
# grid: v4d, spike_raider, early_sentinel, siege_drain x senja, fano, dovre, hallands, tjorn, heimaey x both seats, seed 1, --tle 0 (the 48-pair grid;
# --tle 0: the identity needs a play that does not hang on the machine's timing; the 10 ms limit is checked on the server-game reruns, --tle 10).
# Replays outside the repo. The runner refuses the sealed and the verdict maps. A failed command prints EXIT n.
#   S=<scratch ss/> bash run.sh idcand26      (the identity rows)
#   S=<scratch ss/> bash run.sh idref2 &  S=<scratch ss/> bash run.sh idcand26b   (the CPU pair, run side by side)
set -u
cd "$(dirname "$0")/../.."
E=experiments/2026-11-26-build-r1clean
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
    idcand26)  one idcand26  $S/cand26/v15/id_base26.py ;;
    # CPU pair: both grids played again at the same time (equal machine load) for experiments/.../cpu_grid.py
    idref2)    one idref2    $S/ref/v15/id_v20.py ;;
    idcand26b) one idcand26b $S/cand26/v15/id_base26.py ;;
  esac
done
