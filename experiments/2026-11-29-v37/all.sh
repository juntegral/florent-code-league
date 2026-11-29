#!/bin/bash
# v37 safety set: upload copies v37 vs v34d (six readable maps x two seats), then the LOG copies v37log and v34dlog
# against the local test rusher rusht in both seats; at most 3 games at a time, --tle 10, seed 1.
#   S=<scratch v37/ with up/ from mkup.py> [RA=v37log] bash all.sh ; then python3 -I summ.py $S
set -u
cd "$(dirname "$0")/../.."
export S
mkdir -p $S/h2h $S/rush
for m in senja fano dovre hallands tjorn heimaey; do for seat in A B; do echo "$m $seat"; done; done | xargs -P 3 -L 1 bash -c 'm=$0; seat=$1;
  if [ $seat = A ]; then X=v37; Y=v34d; else X=v34d; Y=v37; fi; n=${m}_$seat;
  .venv/bin/fcode run $S/up/$X $S/up/$Y maps/$m.map26 --seed 1 --tle 10 --json --replay $S/h2h/$n.replay > $S/h2h/$n.json 2> $S/h2h/$n.err || echo "EXIT $? $n"'
for m in senja fano dovre hallands tjorn heimaey; do for a in ${RA:-v37log v34dlog}; do for seat in A B; do echo "$m $a $seat"; done; done; done | xargs -P 3 -L 1 bash -c 'm=$0; a=$1; seat=$2;
  if [ $seat = A ]; then X=$a; Y=rusht; else X=rusht; Y=$a; fi; n=${a}_${m}_$seat;
  .venv/bin/fcode run $S/up/$X $S/up/$Y maps/$m.map26 --seed 1 --tle 10 --json --replay $S/rush/$n.replay > $S/rush/$n.json 2> $S/rush/$n.err || echo "EXIT $? $n"'
echo ALLDONE
