#!/bin/bash
# Run losstag and graphfeat --series on every game in games.json. Prints the command line per game; EXIT n on failure.
cd /home/user/florent-code-league
D=experiments/2026-11-20-band-anatomy/pantheon
python3 -I -c "import json;[print(g['match_id'],g['game'],g['seat'],g['replay']) for g in json.load(open('$D/games.json'))]" | while read m n s r; do
  k=${m:0:8}_$n
  echo "\$ python3 -I tools/replay/losstag.py $r --us $s --out $D/tags/$k.json"
  python3 -I tools/replay/losstag.py "$r" --us $s --out $D/tags/$k.json || echo "EXIT $?"
  echo "\$ python3 -I tools/replay/graphfeat.py $r --team $s --series --every 5 --out $D/gf/$k.json"
  python3 -I tools/replay/graphfeat.py "$r" --team $s --series --every 5 --out $D/gf/$k.json > /dev/null || echo "EXIT $?"
done
