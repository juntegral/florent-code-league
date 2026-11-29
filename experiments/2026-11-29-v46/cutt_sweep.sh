#!/bin/bash
# v46 build: A B map seed per line on stdin; S=<scratch with up/> OUT=<dir> bash cutt_sweep.sh. Used for v46log/v44log vs cutt, 6 maps x 2 seats x seeds 1-2.
# lines "A B map seed"
cd /home/user/florent-code-league
mkdir -p $OUT
xargs -P 3 -L 1 bash -c 'n=$0-$1-$2-s$3; .venv/bin/fcode run $S/up/$0 $S/up/$1 maps/$2.map26 --seed $3 --tle 10 --json \
  --replay $OUT/$n.replay > $OUT/$n.json 2> $OUT/$n.err || echo "EXIT $? $n"'
echo ALLDONE
