"""Search end tours for the count-only harvesters (tour.py): the tour builder's ops after round CUT are replaced by a
wait and a tour that ends by r999, building the same harvester tiles (any order) and destroying dead belts on the way.
Prints the best orders by modelled cost (sum of the tour harvesters' prices).
usage: python3 tourplan.py DECODED.json MAP SEAT K CUT [MARGIN]
  K: the tour builder (its harvester builds from CUT on are the tour targets; its destroys from CUT on are dropped)."""
import itertools, json, random, sys
import ev113
import plan as P
import tour

dec = json.load(open(sys.argv[1]))
m, seat, k, cut = sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
margin = int(sys.argv[6]) if len(sys.argv) > 6 else 1
core = ev113.CORES[m][seat]
order, _ = ev113.base_seat(m, seat)
targets = [(o[3], o[4]) for o in order["ops"][k] if o[0] == "b" and o[1] >= cut and o[2] == "harvester"]
base_ids = {e['id'] for e in dec['lifetimes'] if e['team'] == seat and e['kind'] == 'harvester'
            and (e['x'], e['y']) in set(targets) and e['born'] >= cut}
belts, dist = tour.layout(dec, seat, core, 960)
scale0 = tour.scale_at(dec, seat, 960, skip_ids=base_ids)
harv = {(e['x'], e['y']) for e in tour.alive(dec, seat, 960) if e['kind'] == 'harvester'
        and (e['x'], e['y']) not in set(targets)}
board = P.Board(m, {"ops": {}, "spawns": [], "deaths": []}, core)
base_cost = 0
# base prices of the targets, from the replay's lifetimes (scale before each)
for e in sorted((e for e in dec['lifetimes'] if e['id'] in base_ids), key=lambda e: (e['born'], e['id'])):
    s = tour.scale_at(dec, seat, e['born'])
    base_cost += tour.BASE['harvester'] * s // 100
print('targets', len(targets), targets)
print('scale0 (r960, without the targets)', scale0, 'base cost of the targets (approx)', base_cost)


def run(seq, t0, start):
    try:
        ops, costs, gone, t = tour.sim(board, start, t0, seq, belts, dist, scale0, margin=margin, blocked=harv)
    except ValueError:
        return None
    if len(costs) < len(seq) or t > 1000:
        return None
    return sum(costs), ops, costs, gone, t


random.seed(1)
best = []
starts = {}
for first in targets:
    starts[first] = [s for s in ((first[0] + dx, first[1] + dy) for dx, dy in P.D4)
                     if board.passable(s, 0) and s not in harv and s not in targets]
cands = []
for _ in range(4000):
    seq = targets[:]
    random.shuffle(seq)
    # greedy repair: nearest neighbour from a random first target
    out = [seq[0]]
    rest = seq[1:]
    while rest:
        c = out[-1]
        rest.sort(key=lambda q: abs(q[0] - c[0]) + abs(q[1] - c[1]) + random.random() * 3)
        out.append(rest.pop(0))
    cands.append(tuple(out))
cands = list(dict.fromkeys(cands))
for seq in cands[:600]:
    st = starts[seq[0]]
    if not st:
        continue
    for t0 in range(900, 990, 3):
        r = run(list(seq), t0, st[0])
        if r is None:
            continue
        best.append((r[0], t0, seq, r[4], len(r[3])))
        break       # the first t0 that fits (earliest end inside the game) - later starts are tried below
    # the latest start that still fits
    lo = None
    for t0 in range(990, 900, -1):
        r = run(list(seq), t0, st[0])
        if r is not None:
            best.append((r[0], t0, seq, r[4], len(r[3])))
            break
best.sort()
for b in best[:8]:
    print('cost %d start r%d end r%d destroyed %d order %s' % (b[0], b[1], b[3], b[4], b[2]))
json.dump([[b[0], b[1], [list(x) for x in b[2]]] for b in best[:20]], open('/dev/stdout', 'w')) if '--json' in sys.argv else None
