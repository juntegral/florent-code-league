#!/bin/bash
# Safety games of the v32 build (docs/build-v32-2026-11-29.md): A vs v31 on six readable maps, both seats, seed $SEED (default 1), --tle 10,
# with the upload-shaped folders of mkup.py. Replays and stderr outside the repo ($S). Writes rows for conn_count.py.
#   S=<scratch v32/> A=v32 bash run_safety.sh
set -u
cd "$(dirname "$0")/../.."
A=${A:-v32}
SEED=${SEED:-1}
MAPS="senja fano dovre hallands tjorn heimaey"
mkdir -p $S/rep $S/err
ROWS=$S/rows_${A}_s$SEED.jsonl
: > $ROWS
for m in $MAPS; do
  for seat in A B; do
    if [ $seat = A ]; then X=$S/up/$A; Y=$S/up/v31; else X=$S/up/v31; Y=$S/up/$A; fi
    n=${A}_${m}_${seat}_s$SEED
    ( .venv/bin/fcode run $X $Y maps/$m.map26 --seed $SEED --tle 10 --json --replay $S/rep/$n.replay > $S/err/$n.json 2> $S/err/$n.err || echo "EXIT $? $n" ) &
    o=$([ $seat = A ] && echo B || echo A)
    printf '{"replay":"%s","seat":"%s","tag":"%s","map":"%s","seed":%s}\n' $S/rep/$n.replay $seat $A $m $SEED >> $ROWS
    printf '{"replay":"%s","seat":"%s","tag":"v31opp_%s","map":"%s","seed":%s}\n' $S/rep/$n.replay $o $A $m $SEED >> $ROWS
  done
done
wait
