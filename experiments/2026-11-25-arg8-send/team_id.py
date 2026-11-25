"""Team id by name from experiments/2026-11-25-selection-8/opponents.txt or ops/results.jsonl (our games)."""
import json, sys
name = sys.argv[1]
for l in open('ops/results.jsonl'):
    r = json.loads(l)
    for g in [r] + (r.get('games') or []):
        o = g.get('opponent') or {}
        if isinstance(o, dict) and o.get('team_name') == name and o.get('team_id'):
            print(o['team_id']); sys.exit(0)
    if r.get('opponent_name') == name and r.get('opponent_id'):
        print(r['opponent_id']); sys.exit(0)
sys.exit("no id for " + name)
