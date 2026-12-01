"""Tiles every first raider of a cell steps on (from birth to its first stand within Chebyshev 3 of our core, else to its
first stand on our side + 40). usage: crossing.py raiders.jsonl decdir [minver] [minfrac]

Per cell: tiles stepped on by >= minfrac of the games' first raiders, with the walkable orthogonal neighbours of the tile
(2 = corridor), its walking distance from our core ring (dU) and theirs (dT), and the rounds the raider first stood there
(min / median / max). Also all raiders: the share of games in which ANY raider by r300 stepped on the tile."""
import sys, os, json, statistics as st
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[0])))
from common import load, bfs, ring, width

minv = int(sys.argv[3]) if len(sys.argv) > 3 else 70
minf = float(sys.argv[4]) if len(sys.argv) > 4 else 0.9
MAIN = '--main' in sys.argv     # the raider with the most spikes by our core by r150 (ties: the earlier at our core)


def pick(g):
    if not MAIN:
        return g['raiders'][0]
    sc = lambda z: sum(1 for b in z['builds'] if b[1] == 'spike' and b[4] == 'core' and b[0] <= 150)
    return max(g['raiders'], key=lambda z: (sc(z), -(z['t_core'] if z['t_core'] is not None else 999)))
cells = defaultdict(list)
for l in open(sys.argv[1]):
    g = json.loads(l)
    if g['ver'] >= minv and g['raiders']:
        cells[(g['map'], g['seat'])].append(g)
for k in sorted(cells):
    G = cells[k]
    d = load(os.path.join(sys.argv[2], G[0]['gid'] + '.json'))
    rows = d['header']['rows']
    dU = bfs(rows, ring(rows, tuple(G[0]['core'])))
    dT = bfs(rows, ring(rows, tuple(G[0]['ecore'])))
    first = defaultdict(list)
    anyr = defaultdict(set)
    for gi, g in enumerate(G):
        z = pick(g)
        end = z['t_core'] if z['t_core'] is not None else z['t_half'] + 40
        seen = {}
        for r, x, y in z['path']:
            if r <= end and (x, y) not in seen:
                seen[(x, y)] = r
        for t, r in seen.items():
            first[t].append(r)
        for zz in g['raiders']:
            for r, x, y in zz['path']:
                if r <= 300:
                    anyr[(x, y)].add(gi)
    n = len(G)
    P = [pick(g) for g in G]
    print('== %s %s  games %d (%s raider born r %s at %s; at core r %s; core spikes by r150 %s; alive r200 %d)' % (
        k[0], k[1], n, 'main' if MAIN else 'first', sorted(z['born'] for z in P), sorted(set(tuple(z['bxy']) for z in P)),
        sorted(z['t_core'] for z in P if z['t_core'] is not None),
        sorted(sum(1 for b in z['builds'] if b[1] == 'spike' and b[4] == 'core' and b[0] <= 150) for z in P),
        sum(1 for z in P if z['died'] is None or z['died'] > 200)))
    rowsout = []
    for t, rs in first.items():
        if len(rs) >= minf * n:
            rowsout.append((dU.get(t, 999), t, len(rs), width(rows, *t), dT.get(t, 999), min(rs), st.median(rs), max(rs),
                            len(anyr[t])))
    for du, t, c, w, dt, a, m, b, ar in sorted(rowsout):
        print('  %-9s n=%2d/%d w=%d dU=%2d dT=%2d first r %d/%s/%d  any raider %d/%d%s' % (
            '%d,%d' % t, c, n, w, du, dt, a, m, b, ar, n, '  <corridor' if w == 2 else ''))
