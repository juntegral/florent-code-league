#!/bin/bash
# usage: run.sh <tag> <botA> <botB> <map-name> <seed> ; writes out/<tag>.{cmd,json,stderr}
D=/home/user/florent-code-league/experiments/2026-11-19-rules-replication/F2_core_exception
R=/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/repl
mkdir -p $D/out $R
cd /home/user/florent-code-league
CMD="/home/user/florent-code-league/.venv/bin/fcode run $D/$2 $D/$3 maps/dev/$4.map26 --seed $5 --tle 10 --json --replay $R/F2_$1.replay26"
echo "\$ $CMD" > $D/out/$1.cmd
$CMD > $D/out/$1.json 2> $D/out/$1.stderr
rc=$?
[ $rc -ne 0 ] && echo "EXIT $rc" | tee -a $D/out/$1.cmd
echo done $1 rc=$rc
