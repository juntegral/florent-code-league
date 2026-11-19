#!/bin/bash
# usage: run.sh <map-name> <seed> ; writes out/<map>_s<seed>.{cmd,json,stderr}
D=/home/user/florent-code-league/experiments/2026-11-19-rules-replication/F3_sentinel_tile
R=/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/repl
mkdir -p $D/out $R
cd /home/user/florent-code-league
CMD="/home/user/florent-code-league/.venv/bin/fcode run $D/probe_sentinel $D/probe_sentinel $D/maps/$1.map26 --seed $2 --tle 10 --json --replay $R/F3_$1_s$2.replay26"
echo "\$ $CMD" > $D/out/$1_s$2.cmd
$CMD > $D/out/$1_s$2.json 2> $D/out/$1_s$2.stderr
rc=$?
[ $rc -ne 0 ] && echo "EXIT $rc" | tee -a $D/out/$1_s$2.cmd
echo done $1 $2 rc=$rc
