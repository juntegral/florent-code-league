#!/usr/bin/env bash
# Re-run every number in docs/rule-mining-2026-12-01.md. Writes out/results.txt (command line + output + EXIT).
# usage: bash experiments/2026-12-01-rule-mining/run_all.sh SCRATCH REPLAYS
#   (FCODE=<path to fcode> if .venv is not in this checkout)
#   SCRATCH: an empty scratch folder; REPLAYS: the folder of downloaded server replays (<gid>.replay26)
# Decodes the server games listed in out/sel_v70_open.jsonl (ops/scoreboard_rows.jsonl rows, version >= 70, not sealed
# maps, replay on disk) and runs one local inari game of the active bot (v75 upload folder) against an idle bot.
set -u
E=experiments/2026-12-01-rule-mining; F=${FCODE:-.venv/bin/fcode}
S=$1; R=$2; O=$E/out/results.txt
mkdir -p "$S/dec"; : > "$O"
run() { echo "\$ $*" >> "$O"; "$@" >> "$O" 2>&1; echo "EXIT $?" >> "$O"; echo >> "$O"; }
for g in $(python3 -I -c "import json;[print(json.loads(l)['gid']) for l in open('$E/out/sel_v70_open.jsonl')]"); do
  [ -f "$S/dec/$g.json" ] || python3 -I tools/replay/decode.py "$R/$g.replay26" --out "$S/dec/$g.json" --entities > /dev/null
done
python3 -I experiments/2026-11-29-v37/mkup.py "$S/up" --src bots/v15 > /dev/null
run $F run "$S/up/v75" rules/probes/bots/f2_idle maps/inari.map26 --seed 1 --tle 10 --json --replay "$S/inari_v75.replay26"
python3 -I tools/replay/decode.py "$S/inari_v75.replay26" --out "$S/inari_v75.json" --entities > /dev/null
run python3 -I $E/schedcost.py bots/v15/race_sched_v90.py SCHEDS_V90
run python3 -I $E/sat.py "$S/inari_v75.json" A
run python3 -I $E/dump.py "$S/inari_v75.json" A 101
run python3 -I $E/inlets.py "$S/inari_v75.replay26" A 60 110
run python3 -I $E/tax.py "$S/tax.jsonl" "$S"/dec/*.json
run python3 -I $E/taxsum.py $E/out/sel_v70_open.jsonl "$S/tax.jsonl"
run python3 -I $E/coredmg.py $E/out/sel_v70_open.jsonl "$S/dec"
run python3 -I $E/sentspots.py $E/out/sel_v70_open.jsonl "$S/dec" TF
run python3 -I $E/tilehist.py $E/out/sel_v70_open.jsonl "$S/dec" hallands B TF 29,25 29,24 24,24 29,23 28,26 26,25
run python3 -I $E/pitfire.py $E/out/sel_v70_open.jsonl "$S/dec" sognefjord
run python3 -I $E/seatseries.py ops/scoreboard_rows.jsonl 55
run python3 -I $E/seatseries.py ops/scoreboard_rows.jsonl 70
run python3 -I $E/misc.py $E/out/sel_v70_open.jsonl "$S/dec" ops/scoreboard_rows.jsonl
run $F run $E/probe_movedestroy rules/probes/bots/f2_idle maps/dev/dev_open12.map26 --seed 1 --tle 10 --json --replay "$S/rm1.replay26"
grep -c "^EXIT [1-9]" "$O" | sed 's/^/failed commands: /'
