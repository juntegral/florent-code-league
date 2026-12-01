#!/bin/bash
# v35t safety games (experiments/2026-11-29-v32/run_seq.sh pattern): A vs B (default v34d), six readable maps, both seats,
# at most 3 games at a time, --tle 10.
#   S=<scratch v35b/> A=v35t B=v34dH SEED=1 bash run_seq.sh
set -u
cd "$(dirname "$0")/../.."
A=${A:-v35t}; B=${B:-v34d}; SEED=${SEED:-1}
export S A B SEED
mkdir -p $S/rep $S/err
for m in senja fano dovre hallands tjorn heimaey; do for seat in A B; do echo "$m $seat"; done; done | \
  xargs -P 3 -L 1 bash -c 'm=$0; seat=$1; if [ $seat = A ]; then X=$S/up/$A; Y=$S/up/$B; else X=$S/up/$B; Y=$S/up/$A; fi;
    n=${A}_${m}_${seat}_s$SEED; ${FC:-.venv/bin/fcode} run $X $Y maps/$m.map26 --seed $SEED --tle 10 --json --replay $S/rep/$n.replay > $S/err/$n.json 2> $S/err/$n.err || echo "EXIT $? $n"'
