#!/bin/bash
# v34d safety set: upload copies v34d vs v34e, LOG copies v34dlog vs v34elog (six maps x two seats,
# run_seq.sh), then v34d and v34e (seat A) against the local test rusher rusht on the six maps; at most 3 games at a time.
#   S=<scratch v34d/ with up/ from mkup.py> bash all.sh ; then python3 -I summ.py $S
set -u
cd "$(dirname "$0")/../.."
export S
S=$S A=v34d B=v34e SEED=1 bash experiments/2026-11-29-v34d/run_seq.sh
S=$S A=v34dlog B=v34elog SEED=1 bash experiments/2026-11-29-v34d/run_seq.sh
mkdir -p $S/rush
for m in senja fano dovre hallands tjorn heimaey; do for a in v34d v34e; do echo "$m $a"; done; done | xargs -P 3 -L 1 bash -c 'm=$0; a=$1;
  .venv/bin/fcode run $S/up/$a $S/up/rusht maps/$m.map26 --seed 1 --tle 10 --json --replay $S/rush/${a}_$m.replay > $S/rush/${a}_$m.json 2> $S/rush/${a}_$m.err || echo "EXIT $? $a $m"'
echo ALLDONE
