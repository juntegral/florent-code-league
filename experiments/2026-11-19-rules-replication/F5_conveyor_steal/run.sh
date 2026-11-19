#!/bin/bash
# usage: run.sh <botA-dir> <botB-dir> <seed> <tag> ; writes out/<tag>.{cmd,json,stderr}
D=/home/user/florent-code-league/experiments/2026-11-19-rules-replication/F5_conveyor_steal
R=/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/repl
mkdir -p $D/out $R
cd /home/user/florent-code-league
CMD="/home/user/florent-code-league/.venv/bin/fcode run $D/$1 $D/$2 $D/maps/cs20x10.map26 --seed $3 --tle 10 --json --replay $R/F5_$4.replay26"
echo "\$ $CMD" > $D/out/$4.cmd
$CMD > $D/out/$4.json 2> $D/out/$4.stderr
rc=$?
[ $rc -ne 0 ] && echo "EXIT $rc" | tee -a $D/out/$4.cmd
echo done $4 rc=$rc
