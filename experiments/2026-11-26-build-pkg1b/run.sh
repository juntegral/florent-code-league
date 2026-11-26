#!/bin/bash
# Identity grid of the PKG1 build (P1 + P5) (docs/build-pkg1b-2026-11-26.md), the method of experiments/2026-11-26-build-r1clean/run.sh:
#   ref  = the rows of experiments/2026-11-26-build-r1clean/rows_idcand26.jsonl (bots/v15 at 0bab963 = base26; bots/v15 has no commit
#          between 0bab963 and 695667c, the HEAD before this build; entry id_base26.py = BASE26+MARK, cpu.soft_us 10^9; replays in scratch
#          $S/../ss/replays_idcand26, played with the same runner and flags)
#   cand = bots/v15 at the build commit, entry id_pkg1off.py = BASE26+MARK (P1 off), cpu.soft_us 10^9 (mkbots.txt)
# grid: v4d, spike_raider, early_sentinel, siege_drain x senja, fano, dovre, hallands, tjorn, heimaey x both seats, seed 1, --tle 0.
# Replays outside the repo. The runner refuses the sealed and the verdict maps. A failed command prints EXIT n.
#   S=<scratch pkg1/> bash run.sh idoff
set -u
cd "$(dirname "$0")/../.."
E=experiments/2026-11-26-build-pkg1b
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
    idoff) one idoff $S/cand/v15/id_pkg1off.py ;;
  esac
done
