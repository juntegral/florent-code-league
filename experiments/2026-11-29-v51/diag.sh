#!/bin/bash
# diag: BOT vs OPPS on MAPS (default 6) both seats. env S BOT G OPPS [MAPS] [SEED]
cd "$(dirname "$0")/../.."
MAPS=${MAPS:-"senja fano dovre hallands tjorn heimaey"}
SEED=${SEED:-1}
mkdir -p $S/$G
export S G SEED
{ for o in $OPPS; do for m in $MAPS; do echo "$BOT $o $m"; echo "$o $BOT $m"; done; done; } | xargs -P 3 -L 1 bash -c 'n=$0-$1-$2; /home/user/florent-code-league/.venv/bin/fcode run $S/up/$0 $S/up/$1 maps/$2.map26 --seed $SEED --tle 10 --json --replay $S/$G/$n.replay > $S/$G/$n.json 2> $S/$G/$n.err || echo "EXIT $? $n"'
echo ALLDONE
