#!/bin/bash
# usage: run.sh <scenario> <map> [seed]   -> out/<scenario>_<map>.txt (command, stderr PX lines, result JSON)
cd "$(dirname "$0")"
SC=$1; MAP=$2; SEED=${3:-1}
OUT=out/${SC}_${MAP}.txt
CMD="PX=$SC /home/user/florent-code-league/.venv/bin/fcode run px px maps/$MAP.map26 --seed $SEED --tle 10 --json --mark 0 --replay out/${SC}_${MAP}.replay26"
echo "\$ $CMD" > $OUT
PX=$SC PYTHONDONTWRITEBYTECODE=1 /home/user/florent-code-league/.venv/bin/fcode run px px maps/$MAP.map26 --seed $SEED --tle 10 --json --mark 0 --replay out/${SC}_${MAP}.replay26 >> $OUT 2>&1
rc=$?; [ $rc -ne 0 ] && echo "EXIT $rc" >> $OUT
echo "games: $(ls out/*.txt | wc -l) files"; echo 1 >> games.count.log
