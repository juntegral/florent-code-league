#!/bin/bash
# Identity S1 on the 48-pair grid (docs/selection-argument-12.md 12.10 "같음" S1; docs/build-pkg3-2026-11-27.md), the method of
# experiments/2026-11-26-build-pkg2/grid.sh with the reference played again (the old reference replays are gone from scratch):
#   base = bots/v15 at the parent commit REV (base26 before package 3), entry id_base26.py = BASE26+MARK, cpu.soft_us 10^9
#   cand = bots/v15 of the build (TREE: a staged copy, or a commit), entry id_pkg3off.py = PKG3_BASE+MARK, cpu.soft_us 10^9
# grid: v4d, spike_raider, early_sentinel, siege_drain x senja, fano, dovre, hallands, tjorn, heimaey x both seats, seed 1,
# --tle 0. Replays outside the repo (S = scratch pkg3/). The runner refuses the sealed and the verdict maps.
#   S=<scratch> REV=<base rev> bash grid.sh [prep] [base] [cand]
set -u
cd "$(dirname "$0")/../.."
E=experiments/2026-11-27-build-pkg3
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
    prep)
      { echo "\$ python3 -I experiments/2026-11-25-hyp-build/mkbots.py \$S/base --rev $REV base26=BASE26+MARK"
        python3 -I experiments/2026-11-25-hyp-build/mkbots.py $S/base --rev $REV base26=BASE26+MARK || echo "EXIT $?"
        echo "\$ python3 -I experiments/2026-11-25-hyp-build/mkbots.py \$S/cand ${TREE:+--src \$TREE} pkg3off=PKG3_BASE+MARK"
        python3 -I experiments/2026-11-25-hyp-build/mkbots.py $S/cand ${TREE:+--src $TREE} pkg3off=PKG3_BASE+MARK || echo "EXIT $?"
      } > $E/mkbots.txt 2>&1 ;;
    base) one idbase $S/base/v15/id_base26.py ;;
    cand) one idoff $S/cand/v15/id_pkg3off.py ;;
  esac
done
{ echo '$ python3 -I experiments/2026-11-25-hyp-build/identity.py experiments/2026-11-27-build-pkg3/rows_idbase.jsonl experiments/2026-11-27-build-pkg3/rows_idoff.jsonl --base id_base26.py --cand id_pkg3off.py'
  python3 -I experiments/2026-11-25-hyp-build/identity.py $E/rows_idbase.jsonl $E/rows_idoff.jsonl --base id_base26.py --cand id_pkg3off.py || echo "EXIT $?"; } > $E/identity.txt 2>&1
echo GRIDDONE > $S/grid.done
