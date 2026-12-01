"""Per-round collected rate, saturation round, and what team A built after it, from decode.py --entities JSON.
Also: Voltium collected, and the cost under the scale rule of builds after saturation (R-SCALE-01)."""
import json, sys, collections, math
d = json.load(open(sys.argv[1]))
T = sys.argv[2] if len(sys.argv) > 2 else 'A'
R = d['rounds']
col = [r[T]['titanium_collected'] for r in R]
rate = [col[i] - (col[i - 1] if i else 0) for i in range(len(col))]
sat = None
for i in range(len(rate)):
    if all(x >= 80 for x in rate[i:]):
        sat = i; break
print('collected end', col[-1], 'stored end', R[-1][T]['titanium'], 'resources_collected', R[-1][T]['resources_collected'],
      'voltium_collected', R[-1][T]['voltium_collected'], 'first round with 80/round to the end', sat, 'max rate', max(rate))
print('mean rate per 50 rounds:', [round(sum(rate[a:a + 50]) / 50, 1) for a in range(0, 1000, 50)])
L = [e for e in d['lifetimes'] if e['team'] == T and e['kind'] not in ('core',)]
BASE = {'conveyor': 3, 'splitter': 6, 'barrier': 3, 'mine': 6, 'harvester': 20, 'launcher': 20, 'spike': 20, 'builder_bot': 30, 'gunner': 20, 'sentinel': 30}
C = {'conveyor': 1, 'splitter': 1, 'barrier': 1, 'mine': 1, 'harvester': 5, 'launcher': 10, 'spike': 10, 'builder_bot': 20, 'gunner': 20, 'sentinel': 20}
ev = []
for e in L:
    ev.append((e['born'], 1, 'b', e))
    if e['died'] is not None:
        ev.append((e['died'], 2, 'd', e))
ev.sort(key=lambda x: (x[0], x[1]))
scale = 100; spend = 0; after = collections.Counter(); after_cost = collections.Counter(); bycost = collections.Counter()
cut = int(sys.argv[3]) if len(sys.argv) > 3 else (sat or 1000)
for r, _, k, e in ev:
    if k == 'b':
        c = math.floor(BASE[e['kind']] * scale / 100); spend += c; bycost[e['kind']] += c
        if r >= cut:
            after[e['kind']] += 1; after_cost[e['kind']] += c
        scale += C[e['kind']]
    else:
        scale -= C[e['kind']]
print('sim spend', spend, 'by type', dict(bycost), 'end scale', scale)
print('built at/after round', cut, dict(after), 'cost', dict(after_cost))
env = {}
for tr in d['header'].get('tiles', []) if isinstance(d['header'].get('tiles'), list) else []:
    pass
harv = [e for e in L if e['kind'] == 'harvester']
print('harvesters', len(harv), 'born rounds', sorted(e['born'] for e in harv))
