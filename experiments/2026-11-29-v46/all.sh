#!/bin/bash
# v46 safety set: upload copy v46 vs v44 on senja, fano, dovre, hallands, tjorn, heimaey (both seats); v46 vs the test
# cutter cutt and the test rusher rusht on fano and heimaey (both seats). Seed 1, --tle 10, at most 3 games at a time.
#   S=<scratch with up/ from experiments/2026-11-29-v37/mkup.py $S/up --src bots/v15> bash all.sh
set -u
cd "$(dirname "$0")/../.."
export S
mkdir -p $S/g
{
for m in senja fano dovre hallands tjorn heimaey; do echo "v46 v44 $m"; echo "v44 v46 $m"; done
for m in fano heimaey; do for o in cutt rusht; do echo "v46 $o $m"; echo "$o v46 $m"; done; done
} | xargs -P 3 -L 1 bash -c 'n=$0-$1-$2; .venv/bin/fcode run $S/up/$0 $S/up/$1 maps/$2.map26 --seed 1 --tle 10 --json \
  --replay $S/g/$n.replay > $S/g/$n.json 2> $S/g/$n.err || echo "EXIT $? $n"'
echo ALLDONE
