"""The v120 inference "our builder leads the enemy walker into our corner", counted. usage:
lead.py raiders.jsonl decdir [minver]
Main raider of a game = the enemy builder with the most spikes within Chebyshev 3 of our core by r150 (crossing.py --main).
Its approach = its steps on our side (closer to our core than to theirs) up to its first stand within Chebyshev 3 of our
core. Per step: 'before' = one of our builders stood on that tile 1-6 rounds earlier (it walks where ours just walked);
'after' = one of ours stood there 1-6 rounds later (the control: both use the same corridors). A game counts as led when
before >= half the approach steps and before > after. Games whose main raider never reaches our core are 'no approach'."""
import sys, os, json
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[0])))
from common import load, bfs, ring

minv = int(sys.argv[3]) if len(sys.argv) > 3 else 70
cells = defaultdict(list)
for l in open(sys.argv[1]):
    g = json.loads(l)
    if g['ver'] < minv or not g['raiders']:
        continue
    sc = lambda z: sum(1 for b in z['builds'] if b[1] == 'spike' and b[4] == 'core' and b[0] <= 150)
    z = max(g['raiders'], key=lambda z: (sc(z), -(z['t_core'] if z['t_core'] is not None else 999)))
    if z['t_core'] is None or sc(z) == 0:
        cells[(g['map'], g['seat'])].append(None)
        continue
    d = load(os.path.join(sys.argv[2], g['gid'] + '.json'))
    rows = d['header']['rows']
    C = {c['team']: tuple(c['pos']) for c in d['header']['cores']}
    them = 'A' if g['seat'] == 'B' else 'B'
    dU = bfs(rows, ring(rows, C[g['seat']]))
    dT = bfs(rows, ring(rows, C[them]))
    occ = defaultdict(list)
    for e in d['lifetimes']:
        if e['kind'] == 'builder_bot' and e['team'] == g['seat']:
            for r, x, y in [(e['born'], e['x'], e['y'])] + [tuple(q) for q in e.get('path') or []]:
                occ[(x, y)].append(r)
    seg = [(r, x, y) for r, x, y in z['path'] if r <= z['t_core'] and dU.get((x, y), 999) < dT.get((x, y), 999)]
    bef = sum(1 for r, x, y in seg if any(r - 6 <= q <= r - 1 for q in occ[(x, y)]))
    aft = sum(1 for r, x, y in seg if any(r + 1 <= q <= r + 6 for q in occ[(x, y)]))
    cells[(g['map'], g['seat'])].append((len(seg), bef, aft, g['res']))
for k in sorted(cells):
    L = cells[k]
    A = [t for t in L if t]
    led = [t for t in A if t[0] and t[1] * 2 >= t[0] and t[1] > t[2]]
    bt = [t for t in A if t[1] > t[2]]
    print('%s %s games %d, main raider at my core with spikes %d, led %d (of them won %d), before > after %d, before share '
          'median %.2f; steps total/before/after: %s' % (
        k[0], k[1], len(L), len(A), len(led), sum(t[3] for t in led), len(bt),
        sorted(t[1] / t[0] for t in A if t[0])[len([t for t in A if t[0]]) // 2] if A else 0,
        ' '.join('%d/%d/%d' % t[:3] for t in A)))
