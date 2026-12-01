#!/bin/bash
# The v32 safety games again with at most 3 games at a time (the machine has 4 cores; 12 games at once gave one timed-out
# turn to each side in the same game: load, not the bot). Same games as run_safety.sh (A vs v31, six maps, both seats).
#   S=<scratch v32/> A=v32 SEED=1 bash run_seq.sh
set -u
cd "$(dirname "$0")/../.."
A=${A:-v32}; SEED=${SEED:-1}
mkdir -p $S/rep $S/err
for m in senja fano dovre hallands tjorn heimaey; do for seat in A B; do echo "$m $seat"; done; done | \
  xargs -P 3 -L 1 bash -c 'm=$0; seat=$1; if [ $seat = A ]; then X=$S/up/$A; Y=$S/up/v31; else X=$S/up/v31; Y=$S/up/$A; fi;
    n=${A}_${m}_${seat}_s$SEED; .venv/bin/fcode run $X $Y maps/$m.map26 --seed $SEED --tle 10 --json --replay $S/rep/$n.replay > $S/err/$n.json 2> $S/err/$n.err || echo "EXIT $? $n"'
