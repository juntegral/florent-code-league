"""Held-out check of every decoded game (tools/replay/holdout.py rule). usage: heldcheck.py games.txt [games.txt ...]"""
import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), '..', '..', '..', 'tools', 'replay'))
from holdout import Holdout  # noqa: E402

H = Holdout()
rows = {}
for l in open('ops/scoreboard_rows.jsonl'):
    r = json.loads(l)
    if 'gid' in r:
        rows[r['gid']] = r
n = held = 0
for f in sys.argv[1:]:
    for l in open(f):
        g = l.split()[0]
        r = rows[g]
        n += 1
        w = H.why(r['match_id'], r['map'], r.get('opp_id'))
        if w:
            held += 1
            print('HELD', g, r['opp'], r['map'], w)
print('games', n, 'held out', held)
