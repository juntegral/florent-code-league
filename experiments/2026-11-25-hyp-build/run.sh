#!/bin/bash
# One grid of local games (experiments/2026-11-25-hyp-build), through the step 4-5 runner (at most 2 games at a time;
# it refuses the sealed and verdict maps). Rows go to rows_<NAME>.jsonl, the log to run_<NAME>.log, replays outside the
# repo ($S/replays_<NAME>). A failed command prints EXIT n.
#   S=<scratch> NAME=<rows> BOTS=<entry,...> GRID=id|on [TLE=0|10] run.sh
set -u
cd "$(dirname "$0")/../.."
E=experiments/2026-11-25-hyp-build
export RG_KEEP=$S/replays_$NAME RG_BOTS=$S/
case ${GRID:?grid} in
  id) OPP=bots/v4d/main.py,bots/_probe/spike_raider.py,bots/_probe/early_sentinel.py,bots/_probe/siege_drain.py
      MAPS=senja,fano,dovre,hallands,tjorn,heimaey ;;
  on) OPP=${OPP:-bots/_probe/spike_raider.py,bots/_probe/spike_mine.py,bots/_probe/early_sentinel.py,bots/_probe/siege_drain.py}
      MAPS=senja,fano,dovre,hallands,tjorn,heimaey,bank/b10_rot_30x20,bank/b26_my_22x22 ;;
esac
{ echo "\$ GRID=$GRID BOTS=$BOTS OPP=$OPP MAPS=$MAPS TLE=${TLE:-0} python3 -I experiments/2026-11-25-v15-step45/rungames15.py $E/rows_$NAME.jsonl --grid ..."
  python3 -I experiments/2026-11-25-v15-step45/rungames15.py $E/rows_$NAME.jsonl --grid $BOTS $OPP $MAPS 1 --swap --tle ${TLE:-0} || echo "EXIT $?"
} > $E/run_$NAME.log 2>&1
echo "done $NAME: $(grep -c . $E/rows_$NAME.jsonl) rows"
