#!/bin/bash
# Run losstag and graphfeat series on every selected game. Usage: bash run_tools.sh (from repo root)
cd /home/user/florent-code-league
D=experiments/2026-11-20-band-anatomy/the-flotte-experience
python3 -I -c "import json;[print(g['id'],g['replay'],g['us']) for g in json.load(open('$D/games.json'))['games']]" | while read id rp us; do
  echo "$ python3 -I tools/replay/losstag.py $rp --us $us --out $D/losstag/$id.json"
  python3 -I tools/replay/losstag.py $rp --us $us --out $D/losstag/$id.json || echo "EXIT $?"
  echo "$ python3 -I tools/replay/graphfeat.py $rp --team $us --series --every 5 --out $D/graphfeat/$id.json"
  python3 -I tools/replay/graphfeat.py $rp --team $us --series --every 5 --out $D/graphfeat/$id.json > /dev/null || echo "EXIT $?"
done
