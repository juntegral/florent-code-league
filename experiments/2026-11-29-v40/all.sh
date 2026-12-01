#!/bin/bash
# v40 safety set: upload copies v40 vs v39 (six readable maps x two seats), then the LOG copies v40log and v39log against
# the local test cutter cutt (fano, hallands, senja x two seats); at most 3 games at a time, --tle 10, seed 1.
#   S=<scratch v40/ with up/ from experiments/2026-11-29-v37/mkup.py> bash all.sh ; then python3 -I summ.py $S
set -u
cd "$(dirname "$0")/../.."
export S
mkdir -p $S/h2h $S/cut
for m in senja fano dovre hallands tjorn heimaey; do for seat in A B; do echo "$m $seat"; done; done | xargs -P 3 -L 1 bash -c 'm=$0; seat=$1;
  if [ $seat = A ]; then X=v40; Y=v39; else X=v39; Y=v40; fi; n=${m}_$seat;
  .venv/bin/fcode run $S/up/$X $S/up/$Y maps/$m.map26 --seed 1 --tle 10 --json --replay $S/h2h/$n.replay > $S/h2h/$n.json 2> $S/h2h/$n.err || echo "EXIT $? $n"'
for m in fano hallands senja; do for a in v40log v39log; do for seat in A B; do echo "$m $a $seat"; done; done; done | xargs -P 3 -L 1 bash -c 'm=$0; a=$1; seat=$2;
  if [ $seat = A ]; then X=$a; Y=cutt; else X=cutt; Y=$a; fi; n=${a}_${m}_$seat;
  .venv/bin/fcode run $S/up/$X $S/up/$Y maps/$m.map26 --seed 1 --tle 10 --json --replay $S/cut/$n.replay > $S/cut/$n.json 2> $S/cut/$n.err || echo "EXIT $? $n"'
echo ALLDONE
