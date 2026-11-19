#!/bin/bash
# usage: run.sh <botA-dir> <botB-dir> <map-name> <seed> <tag> ; writes out/<tag>.{cmd,json,stderr}
D=/home/user/florent-code-league/experiments/2026-11-19-rules-replication/F4_friendly_fire
R=/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/repl
mkdir -p $D/out $R
cd /home/user/florent-code-league
CMD="/home/user/florent-code-league/.venv/bin/fcode run $D/$1 $D/$2 $D/maps/$3.map26 --seed $4 --tle 10 --json --replay $R/F4_$5.replay26"
echo "\$ $CMD" > $D/out/$5.cmd
$CMD > $D/out/$5.json 2> $D/out/$5.stderr
rc=$?
[ $rc -ne 0 ] && echo "EXIT $rc" | tee -a $D/out/$5.cmd
echo done $5 rc=$rc
