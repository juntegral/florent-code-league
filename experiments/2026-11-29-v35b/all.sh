#!/bin/bash
# v35b safety set: upload copy v35b vs v34dH (the committed v34d folder, hash 3049fb24e064121b), LOG copy v35blog vs
# v34dH (unit-turn timing), six maps x two seats (run_seq.sh), then v35b and v34dH against the test rusher rushtH
# (both seats); at most 3 games at a time.
#   S=<scratch v35b/ with up/ from mkup.py + up/v34dH, up/rushtH from HEAD> bash all.sh ; then python3 -I summ.py $S
set -u
cd "$(dirname "$0")/../.."
export S
S=$S A=v35b B=v34dH SEED=1 bash experiments/2026-11-29-v35b/run_seq.sh
S=$S A=v35blog B=v34dH SEED=1 bash experiments/2026-11-29-v35b/run_seq.sh
mkdir -p $S/rush
for m in senja fano dovre hallands tjorn heimaey; do for a in v35b v34dH; do for seat in A B; do echo "$m $a $seat"; done; done; done | xargs -P 3 -L 1 bash -c 'm=$0; a=$1; seat=$2;
  if [ $seat = A ]; then X=$S/up/$a; Y=$S/up/rushtH; else X=$S/up/rushtH; Y=$S/up/$a; fi
  .venv/bin/fcode run $X $Y maps/$m.map26 --seed 1 --tle 10 --json --replay $S/rush/${a}_${m}_$seat.replay > $S/rush/${a}_${m}_$seat.json 2> $S/rush/${a}_${m}_$seat.err || echo "EXIT $? $a $m $seat"'
echo ALLDONE
