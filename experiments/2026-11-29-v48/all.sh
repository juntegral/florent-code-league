#!/bin/bash
# v48 safety set: BOT (v48 = the upload copy, v48log = its LOG copy) vs v44 on senja, fano, dovre, hallands, tjorn, heimaey
# (both seats); BOT vs the test cutter cutt and the test rusher rusht on fano, heimaey, hallands (both seats). Seed 1,
# --tle 10, at most 3 games at a time.
#   S=<scratch with up/ from experiments/2026-11-29-v37/mkup.py $S/up --src bots/v15> BOT=v48 G=g bash all.sh
set -u
cd "$(dirname "$0")/../.."
export S BOT G
mkdir -p $S/$G
{
for m in senja fano dovre hallands tjorn heimaey; do echo "$BOT v44 $m"; echo "v44 $BOT $m"; done
for m in fano heimaey hallands; do for o in cutt rusht; do echo "$BOT $o $m"; echo "$o $BOT $m"; done; done
} | xargs -P 3 -L 1 bash -c 'n=$0-$1-$2; .venv/bin/fcode run $S/up/$0 $S/up/$1 maps/$2.map26 --seed 1 --tle 10 --json \
  --replay $S/$G/$n.replay > $S/$G/$n.json 2> $S/$G/$n.err || echo "EXIT $? $n"'
echo ALLDONE
