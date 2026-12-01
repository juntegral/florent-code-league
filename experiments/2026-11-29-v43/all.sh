#!/bin/bash
# v43 safety set: upload copy v43 vs the test rusher rusht on heimaey, fano, hallands (both seats); v43 vs v39 on senja,
# fano, dovre, hallands, tjorn, heimaey (both seats); v43 vs cutt on fano (both seats). Seed 1, --tle 10, at most 3
# games at a time.   S=<scratch with up/ from mkup.py --src bots/v15> bash all.sh ; python3 -I summ.py $S
set -u
cd "$(dirname "$0")/../.."
export S
mkdir -p $S/g
{
for m in heimaey fano hallands; do echo "v43 rusht $m"; echo "rusht v43 $m"; done
for m in senja fano dovre hallands tjorn heimaey; do echo "v43 v39 $m"; echo "v39 v43 $m"; done
echo "v43 cutt fano"; echo "cutt v43 fano"
} | xargs -P 3 -L 1 bash -c 'n=$0-$1-$2; .venv/bin/fcode run $S/up/$0 $S/up/$1 maps/$2.map26 --seed 1 --tle 10 --json \
  --replay $S/g/$n.replay > $S/g/$n.json 2> $S/g/$n.err || echo "EXIT $? $n"'
echo ALLDONE
