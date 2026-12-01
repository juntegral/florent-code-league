"""What-if: defer the count-only harvesters (built after the collection rate reaches its cap) to the last rounds,
and before each purchase destroy every own conveyor/splitter whose stack can no longer reach the core
(chain distance d > 1000 - t). Rules used: R-SCALE-01 (one team-wide scale), R-DES-01 (destroy is free, no
cooldown, removes the share at once), R-SCALE-06 (self_destruct removes +20 at once), R-TIE-01/02 (collected =
delivered only; harvester count includes unconnected ones). Positions/walking are NOT modelled: an upper bound.
usage: dump.py DECODED.json TEAM SAT_ROUND"""
import json, sys, math, collections
d = json.load(open(sys.argv[1])); T = sys.argv[2]; SAT = int(sys.argv[3])
core = [c for c in d['header']['cores'] if c['team'] == T][0]['pos']
foot = {(core[0] + i, core[1] + j) for i in (0, 1) for j in (0, 1)}
L = [e for e in d['lifetimes'] if e['team'] == T and e['kind'] != 'core']
end = [e for e in L if e['died'] is None]
DV = {'north': (0, -1), 'south': (0, 1), 'east': (1, 0), 'west': (-1, 0)}
belts = {(e['x'], e['y']): e for e in end if e['kind'] in ('conveyor', 'splitter')}


def outs(e):
    dx, dy = DV[e['dir']]
    if e['kind'] == 'conveyor':
        return [(e['x'] + dx, e['y'] + dy)]
    # splitter: facing + the two sides
    return [(e['x'] + dx, e['y'] + dy), (e['x'] + dy, e['y'] + dx), (e['x'] - dy, e['y'] - dx)]


dist = {}
def chain(p, seen=()):
    if p in dist:
        return dist[p]
    if p in seen:
        return 10 ** 6
    best = 10 ** 6
    for q in outs(belts[p]):
        if q in foot:
            best = 1
        elif q in belts:
            best = min(best, 1 + chain(q, seen + (p,)))
    dist[p] = best
    return best


for p in belts:
    chain(p)
ds = sorted(dist.values())
print('live belts at end', len(belts), 'chain distance quantiles', ds[0], ds[len(ds) // 4], ds[len(ds) // 2], ds[3 * len(ds) // 4], ds[-1],
      'unreachable', sum(1 for v in ds if v >= 10 ** 6))
nh = sum(1 for e in end if e['kind'] == 'harvester')
late = [e for e in L if e['kind'] == 'harvester' and e['born'] >= SAT]
early_h = nh - len(late)
# as played: cost of late harvesters (recompute scale timeline)
BASE = {'conveyor': 3, 'splitter': 6, 'barrier': 3, 'mine': 6, 'harvester': 20, 'launcher': 20, 'spike': 20, 'builder_bot': 30, 'gunner': 20, 'sentinel': 30}
C = {'conveyor': 1, 'splitter': 1, 'barrier': 1, 'mine': 1, 'harvester': 5, 'launcher': 10, 'spike': 10, 'builder_bot': 20, 'gunner': 20, 'sentinel': 20}
ev = []
for e in L:
    ev.append((e['born'], 1, 'b', e))
    if e['died'] is not None:
        ev.append((e['died'], 2, 'd', e))
ev.sort(key=lambda x: (x[0], x[1]))
scale = 100; late_cost = 0; spend = 0
for r, _, k, e in ev:
    if k == 'b':
        c = math.floor(BASE[e['kind']] * scale / 100); spend += c
        if e['kind'] == 'harvester' and r >= SAT:
            late_cost += c
        scale += C[e['kind']]
    else:
        scale -= C[e['kind']]
print('as played: spend', spend, 'count-only harvesters', len(late), 'their cost', late_cost)
# what-if
other = 0  # non-belt, non-harvester, non-builder live buildings at end (launchers etc.)
for e in end:
    if e['kind'] not in ('conveyor', 'splitter', 'harvester', 'builder_bot'):
        other += C[e['kind']]
n = len(late)
for b in (1, 2, 3, 4, 6):
    rounds = math.ceil(n / b)
    cost = 0; built = 0
    for j in range(rounds):
        t = 1000 - rounds + j
        live = sum(1 for v in dist.values() if v <= 1000 - t)
        for _ in range(min(b, n - built)):
            sc = 100 + other + 5 * (early_h + built) + live + 20 * b
            cost += math.floor(20 * sc / 100); built += 1
    print(f'  b={b} builders kept to the end, purchases in last {rounds} rounds: cost {cost}  saving {late_cost - cost}'
          f'  (minus keeping/spawning builders; a builder spawned late costs 30*scale)')
