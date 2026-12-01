#!/usr/bin/env bash
# Re-run the v114 analysis numbers (docs/build-v114-tf-sentinel-barriers-2026-12-01.md 1, 3, 4, 5) into out/results.txt
# (command line + output + EXIT). DEC: a folder of decoded server replays (tools/replay/decode.py --entities, <gid>.json)
# holding the v70+ TF games of hallands B, fano B, tjorn A / B (ops/scoreboard_rows.jsonl).
# usage: bash experiments/2026-12-01-v114-tf-sentinel-barriers/run_all.sh DEC
set -u
E=experiments/2026-12-01-v114-tf-sentinel-barriers; D=$1; O=$E/out/results.txt
mkdir -p $E/out; : > "$O"
run() { echo "\$ $*" >> "$O"; "$@" >> "$O" 2>&1; echo "EXIT $?" >> "$O"; echo >> "$O"; }
run python3 -I $E/spots114.py ops/scoreboard_rows.jsonl "$D" hallands:B,fano:B,tjorn:A,tjorn:B
run python3 -I $E/tiles114.py "$D"
run python3 -I $E/volt114.py "$D"
run python3 -I $E/summ114.py $E/res_fid.jsonl
run python3 -I $E/mk114.py --show HBB HBB2 TJA TJA2 TJB TJB2 NOHB5
run python3 -I $E/cmp114.py $E/res_main.jsonl
run python3 -I $E/cmp114.py $E/res_main.jsonl HBB2:hallands:B TJA2:tjorn:A
grep -c "^EXIT [1-9]" "$O" | sed 's/^/failed commands: /' >> "$O"
