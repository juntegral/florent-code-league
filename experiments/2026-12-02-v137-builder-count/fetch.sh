#!/bin/bash
# v137: download the server replays listed in games.json into a scratch folder (never committed).
# Usage: bash fetch.sh GAMES.json OUTDIR
G=$1; O=$2
FC=/home/user/florent-code-league/.venv/bin/fcode
mkdir -p "$O"
python3 -I -c 'import json,sys; [print(r["match_id"], r["game"]) for r in json.load(open(sys.argv[1]))]' "$G" | while read -r m g; do
  f="$O/${m}_game_${g}.replay26"
  [ -s "$f" ] && continue
  timeout 120 "$FC" match replay "$m" --game "$g" --output "$f" >/dev/null 2>&1 || echo "FAIL $m $g"
done
echo DONE
