#!/bin/bash
# v51 safety set: BOT (v51 = the upload copy) vs v50 and vs the test cutter cutt on senja, fano, dovre, hallands, tjorn,
# heimaey (both seats); BOT vs the test rusher rusht on fano, heimaey (both seats). Seed SEED (default 1), --tle 10, at
# most 3 games at a time. Never a sealed or held-out map.
#   S=<scratch with up/ from experiments/2026-11-29-v37/mkup.py $S/up --src bots/v15> BOT=v51 G=g [SEED=1] bash all.sh
set -u
cd "$(dirname "$0")/../.."
SEED=${SEED:-1}
export S BOT G SEED
mkdir -p $S/$G
{
for o in v50 cutt; do for m in senja fano dovre hallands tjorn heimaey; do echo "$BOT $o $m"; echo "$o $BOT $m"; done; done
for m in fano heimaey; do echo "$BOT rusht $m"; echo "rusht $BOT $m"; done
} | xargs -P 3 -L 1 bash -c 'n=$0-$1-$2; /home/user/florent-code-league/.venv/bin/fcode run $S/up/$0 $S/up/$1 maps/$2.map26 --seed $SEED --tle 10 --json \
  --replay $S/$G/$n.replay > $S/$G/$n.json 2> $S/$G/$n.err || echo "EXIT $? $n"'
echo ALLDONE
