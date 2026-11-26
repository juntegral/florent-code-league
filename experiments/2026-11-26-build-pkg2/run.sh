#!/bin/bash
# Identity grid of the package-2 build (M1 + M2 on P5) (docs/build-pkg2-2026-11-26.md), the method of experiments/2026-11-26-build-r1clean/run.sh:
#   ref  = the rows of experiments/2026-11-26-build-r1clean/rows_idcand26.jsonl (bots/v15 at 0bab963 = base26, entry id_base26.py =
#          BASE26+MARK, cpu.soft_us 10^9; replays in scratch $S/../ss/replays_idcand26, played with the same runner and flags; the
#          package-1 builds since then matched it 48/48 with their switches off, docs/build-pkg1b-2026-11-26.md)
#   cand = bots/v15 at the build commit, entry id_pkg2off.py = BASE26+MARK (every package-2 switch off), cpu.soft_us 10^9 (mkbots.txt)
# grid: v4d, spike_raider, early_sentinel, siege_drain x senja, fano, dovre, hallands, tjorn, heimaey x both seats, seed 1, --tle 0.
# Replays outside the repo. The runner refuses the sealed and the verdict maps. A failed command prints EXIT n.
#   S=<scratch pkg2/> bash run.sh idoff
set -u
cd "$(dirname "$0")/../.."
E=experiments/2026-11-26-build-pkg2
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
    idoff) one idoff $S/cand/v15/id_pkg2off.py ;;
  esac
done
