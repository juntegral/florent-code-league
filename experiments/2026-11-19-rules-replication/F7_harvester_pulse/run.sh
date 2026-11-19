#!/bin/bash
# Usage: run.sh TAG BOT_A BOT_B SEED [MAP]   (from repo root; writes out/TAG.txt, replay under scratchpad)
set -u
cd /home/user/florent-code-league
D=experiments/2026-11-19-rules-replication/F7_harvester_pulse
R=/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/repl
TAG=$1; A=$2; B=$3; S=$4; MAP=${5:-f7_adj12}
CMD=".venv/bin/fcode run $D/$A $D/$B $D/maps/$MAP.map26 --seed $S --tle 10 --json --replay $R/$TAG.replay26"
{ echo "\$ $CMD"; $CMD 2>&1; rc=$?; [ $rc -ne 0 ] && echo "EXIT $rc"; } > $D/out/$TAG.txt
python3 -I tools/replay/decode.py $R/$TAG.replay26 --out $R/$TAG.json > /dev/null
