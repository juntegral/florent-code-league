"""Pulse costs from a decoded replay: for every harvester build after round R0, the scale at that moment (entities born
earlier and still alive, minus those removed in the same round before it - approximated by: removed in the same round),
the cost floor(20 * scale / 100) and how many scale points a 1 Ti cheaper build needs (scale % 5 + 1).
usage: python3 pulsecost.py DECODED.json TEAM [R0]"""
import collections, json, sys
import tour

d = json.load(open(sys.argv[1]))
T = sys.argv[2]
R0 = int(sys.argv[3]) if len(sys.argv) > 3 else 100
L = [e for e in d['lifetimes'] if e['team'] == T and e['kind'] != 'core']
ev = collections.defaultdict(list)
for e in L:
    ev[e['born']].append(('b', e))
    if e['died'] is not None:
        ev[e['died']].append(('d', e))
s = 100
slack = collections.Counter()
costs = collections.Counter()
n = 0
by_r = []
for r in sorted(ev):
    # removals of round r first (a pulse destroys, then builds), then births in id order
    for k, e in ev[r]:
        if k == 'd':
            s -= tour.SHARE[e['kind']]
    for k, e in sorted((x for x in ev[r] if x[0] == 'b'), key=lambda x: x[1]['id']):
        if e['kind'] == 'harvester' and r >= R0:
            c = tour.BASE['harvester'] * s // 100
            costs[c] += 1
            slack[s % 5 + 1] += 1
            n += 1
            by_r.append((r, s, c))
        s += tour.SHARE[e['kind']]
print('harvester builds from r%d: %d' % (R0, n))
print('cost histogram', sorted(costs.items()))
print('scale points to save 1 Ti (count of builds)', sorted(slack.items()))
step = max(1, len(by_r) // 25)
print('samples (round, scale, cost)', by_r[::step])
