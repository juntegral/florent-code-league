#!/bin/sh
# Reproduce docs/launcher-study-2026-12-02.md tables. S = a scratch folder (replays are not committed).
set -e
E=$(dirname "$0")
S=${S:?set S to a scratch folder}
mkdir -p "$S/rep" "$S/info"
while read id a b t; do
  .venv/bin/fcode match info "$id" --json > "$S/info/$id.json"
  for g in 1 2 3 4 5 6 7; do
    f="$S/rep/${id}_g$g.replay26"; [ -s "$f" ] || .venv/bin/fcode match replay "$id" -g $g -o "$f" >/dev/null 2>&1 || true
  done
done < "$E/matches.txt"
python3 -I "$E/throws.py" "$E/matches.txt" "$S/info" "$S/rep" "$S/throws.jsonl"
python3 -I "$E/report.py" "$S/throws.jsonl" > "$E/report.txt"
