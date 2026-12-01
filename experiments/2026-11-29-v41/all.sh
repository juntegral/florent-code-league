#!/bin/bash
# v41 safety set: upload copy v41 (src) vs v39 (active bytes, rev dc902a7) on six readable maps x two seats; then v41 and
# v39 against the local test rusher rusht (src) in both seats on the same six maps; at most 3 games at a time, --tle 10,
# seed 1.   S=<scratch with up/ (src) and head/ (dc902a7) from mkup.py> bash all.sh ; python3 -I summ.py $S
set -u
cd "$(dirname "$0")/../.."
export S
mkdir -p $S/h2h $S/rush
M="senja fano dovre hallands tjorn heimaey"
for m in $M; do for seat in A B; do echo "$m $seat"; done; done | xargs -P 3 -L 1 bash -c 'm=$0; seat=$1;
  if [ $seat = A ]; then X=$S/up/v41; Y=$S/head/v39; else X=$S/head/v39; Y=$S/up/v41; fi; n=${m}_$seat;
  .venv/bin/fcode run $X $Y maps/$m.map26 --seed 1 --tle 10 --json --replay $S/h2h/$n.replay > $S/h2h/$n.json 2> $S/h2h/$n.err || echo "EXIT $? $n"'
for m in $M; do for a in v41 v39; do for seat in A B; do echo "$m $a $seat"; done; done; done | xargs -P 3 -L 1 bash -c 'm=$0; a=$1; seat=$2;
  if [ $a = v41 ]; then P=$S/up/v41; else P=$S/head/v39; fi;
  if [ $seat = A ]; then X=$P; Y=$S/up/rusht; else X=$S/up/rusht; Y=$P; fi; n=${a}_${m}_$seat;
  .venv/bin/fcode run $X $Y maps/$m.map26 --seed 1 --tle 10 --json --replay $S/rush/$n.replay > $S/rush/$n.json 2> $S/rush/$n.err || echo "EXIT $? $n"'
echo ALLDONE
