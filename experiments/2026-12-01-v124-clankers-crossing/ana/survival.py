"""Does the main raider's survival past r200 separate our wins and losses? usage: survival.py raiders.jsonl [minver]
Main raider = the enemy builder with the most spikes within Chebyshev 3 of our core by r150 (crossing.py --main); a game
with no such spike uses the first raider. Per cell: W-L among games where it is alive at r200 / dead before r200
(and how it died: our mine)."""
import sys, json
from collections import defaultdict

minv = int(sys.argv[2]) if len(sys.argv) > 2 else 70
c = defaultdict(lambda: {'alive': [0, 0], 'dead': [0, 0], 'mine': 0})
for l in open(sys.argv[1]):
    g = json.loads(l)
    if g['ver'] < minv or not g['raiders']:
        continue
    sc = lambda z: sum(1 for b in z['builds'] if b[1] == 'spike' and b[4] == 'core' and b[0] <= 150)
    z = max(g['raiders'], key=lambda z: (sc(z), -(z['t_core'] if z['t_core'] is not None else 999)))
    k = c[(g['map'], g['seat'])]
    a = 'alive' if z['died'] is None or z['died'] > 200 else 'dead'
    k[a][0 if g['res'] else 1] += 1
    if a == 'dead' and z['mine']:
        k['mine'] += 1
for k in sorted(c):
    v = c[k]
    print('%s %s  alive at r200: W-L %d-%d   dead before r200: W-L %d-%d (by our mine %d)' % (
        k[0], k[1], v['alive'][0], v['alive'][1], v['dead'][0], v['dead'][1], v['mine']))
