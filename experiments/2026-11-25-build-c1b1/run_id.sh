#!/bin/bash
# Identity "switches off = base" of this build (as experiments/2026-11-25-hyp-build/run.sh GRID=id): base tree = bots/v15
# at bf3ece8 (the argument-8 upload code), candidate = this build's bots/v15; both through the entry id_mark.py
# (SHIP3D + MARK, soft 10^9), --tle 0, opponents v4d, spike_raider, early_sentinel, siege_drain, maps senja, fano, dovre,
# hallands, tjorn, heimaey, both seats, seed 1. Failed commands print EXIT n.   S=<scratch> run_id.sh
cd "$(dirname "$0")/../.."
E=experiments/2026-11-25-build-c1b1
OPP=bots/v4d/main.py,bots/_probe/spike_raider.py,bots/_probe/early_sentinel.py,bots/_probe/siege_drain.py
MAPS=senja,fano,dovre,hallands,tjorn,heimaey
for NAME in idbase idcand; do
  export RG_KEEP=$S/replays_$NAME RG_BOTS=$S/
  { echo "\$ RG_KEEP=$RG_KEEP python3 -I experiments/2026-11-25-v15-step45/rungames15.py $E/rows_$NAME.jsonl --grid $S/$NAME/v15/id_mark.py $OPP $MAPS 1 --swap --tle 0"
    python3 -I experiments/2026-11-25-v15-step45/rungames15.py $E/rows_$NAME.jsonl --grid $S/$NAME/v15/id_mark.py $OPP $MAPS 1 --swap --tle 0 || echo "EXIT $?"
  } > $E/run_$NAME.log 2>&1
done
{ echo "\$ python3 -I experiments/2026-11-25-hyp-build/identity.py $E/rows_idbase.jsonl $E/rows_idcand.jsonl --base id_mark.py --cand id_mark.py"
  python3 -I experiments/2026-11-25-hyp-build/identity.py $E/rows_idbase.jsonl $E/rows_idcand.jsonl --base id_mark.py --cand id_mark.py || echo "EXIT $?"
} > $E/identity.txt 2>&1
echo done
