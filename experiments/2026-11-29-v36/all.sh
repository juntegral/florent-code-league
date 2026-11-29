#!/bin/bash
# v36 safety set: upload copy v36 vs v34d, LOG copy v36log vs v34d (unit-turn timing), six maps x two seats
# (experiments/2026-11-29-v35b/run_seq.sh), then v36 against the test rusher rusht (both seats); at most 3 games at a time.
#   S=<scratch v36/ with up/ from mkup.py> bash all.sh ; then python3 -I summ.py $S
set -u
cd "$(dirname "$0")/../.."
export S
S=$S A=v36 B=v34d SEED=1 bash experiments/2026-11-29-v35b/run_seq.sh
S=$S A=v36log B=v34d SEED=1 bash experiments/2026-11-29-v35b/run_seq.sh
mkdir -p $S/rush
for m in senja fano dovre hallands tjorn heimaey; do for seat in A B; do echo "$m v36 $seat"; done; done | xargs -P 3 -L 1 bash -c 'm=$0; a=$1; seat=$2;
  if [ $seat = A ]; then X=$S/up/$a; Y=$S/up/rusht; else X=$S/up/rusht; Y=$S/up/$a; fi
  .venv/bin/fcode run $X $Y maps/$m.map26 --seed 1 --tle 10 --json --replay $S/rush/${a}_${m}_$seat.replay > $S/rush/${a}_${m}_$seat.json 2> $S/rush/${a}_${m}_$seat.err || echo "EXIT $? $a $m $seat"'
echo ALLDONE
