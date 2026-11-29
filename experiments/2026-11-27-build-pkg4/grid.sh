#!/bin/bash
# Identity S1 on the 48-pair grid (docs/selection-argument-13.md 12.10 10 S1; docs/build-pkg4-2026-11-27.md), the method of
# experiments/2026-11-27-build-pkg3/grid.sh. The reference is the PKG3 build's base run (rows_idbase.jsonl of that folder:
# bots/v15 at 65870c0 = base26, entry id_base26.py = BASE26+MARK, cpu.soft_us 10^9; its replays stay in scratch pkg3/).
#   cand = the staged build tree (TREE), entry id_pkg4off.py = PKG4_BASE+MARK, cpu.soft_us 10^9
# grid: v4d, spike_raider, early_sentinel, siege_drain x senja, fano, dovre, hallands, tjorn, heimaey x both seats, seed 1,
# --tle 0. Replays outside the repo (S = scratch pkg4/). The runner refuses the sealed and the verdict maps.
#   S=<scratch pkg4> TREE=<staged tree> bash grid.sh [prep] [cand]
set -u
cd "$(dirname "$0")/../.."
E=experiments/2026-11-27-build-pkg4
B=experiments/2026-11-27-build-pkg3
R=experiments/2026-11-25-v15-step45/rungames15.py
IDOPP=bots/v4d/main.py,bots/_probe/spike_raider.py,bots/_probe/early_sentinel.py,bots/_probe/siege_drain.py
IDMAPS=senja,fano,dovre,hallands,tjorn,heimaey
for N in "$@"; do
  case $N in
    prep)
      { echo "\$ python3 -I experiments/2026-11-25-hyp-build/mkbots.py \$S/cand --src \$TREE pkg4off=PKG4_BASE+MARK"
        python3 -I experiments/2026-11-25-hyp-build/mkbots.py $S/cand --src $TREE pkg4off=PKG4_BASE+MARK || echo "EXIT $?"
      } > $E/mkbots.txt 2>&1 ;;
    cand)
      export RG_KEEP=$S/replays_idoff RG_BOTS=$S/
      mkdir -p $RG_KEEP
      rm -f $E/rows_idoff.jsonl
      { echo "\$ RG_KEEP=\$S/replays_idoff python3 -I $R $E/rows_idoff.jsonl --grid \$S/cand/v15/id_pkg4off.py $IDOPP $IDMAPS 1 --swap --tle 0"
        python3 -I $R $E/rows_idoff.jsonl --grid $S/cand/v15/id_pkg4off.py $IDOPP $IDMAPS 1 --swap --tle 0 || echo "EXIT $?"
      } > $E/run_idoff.log 2>&1 ;;
  esac
done
{ echo '$ python3 -I experiments/2026-11-25-hyp-build/identity.py experiments/2026-11-27-build-pkg3/rows_idbase.jsonl experiments/2026-11-27-build-pkg4/rows_idoff.jsonl --base id_base26.py --cand id_pkg4off.py'
  python3 -I experiments/2026-11-25-hyp-build/identity.py $B/rows_idbase.jsonl $E/rows_idoff.jsonl --base id_base26.py --cand id_pkg4off.py || echo "EXIT $?"; } > $E/identity.txt 2>&1
echo GRIDDONE > $S/grid.done
