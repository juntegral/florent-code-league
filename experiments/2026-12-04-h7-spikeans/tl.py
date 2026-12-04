"""tl.py REPLAY SEAT [XY]: per enemy spike (x,y), the rounds' best state (instrumented DBG lines), compressed runs."""
import sys, collections
sys.path.insert(0, '/home/user/florent-code-league/tools/replay')
from decode import overlays
RANK = ['A:BUILT', 'A:walk', 'A:atstand_cant', 'A:healnear', 'A:noti', 'A:nosite', 'A:gofail', 'A:has', 'A:?',
        'lost', 'cap', 'role', 'chain', 'first', 'siege', 'near_done', 'ban', 'dist', 'notreached']
rep, seat = sys.argv[1], sys.argv[2]
ov = overlays(rep)
best = {}
for r, i, txt in ov['stdout']:
    if ov['team'].get(i) != seat:
        continue
    for ln in txt.splitlines():
        if not ln.startswith('DBG'):
            continue
        p = ln.split()
        rr, took, ti = int(p[1]), p[3], int(p[4][3:])
        c = [q for q in p if q.startswith('#c')]
        c = int(c[0][2:]) if c else -1
        for it in [q for q in p[5:] if not q.startswith('#')]:
            xy, w = it.split('=')
            w, d = w.rsplit('/', 1)
            cand = (RANK.index(w) if w in RANK else 99, w + ('' if w.startswith('A:') else '[' + took + ']'), ti, c, int(d), i)
            if (xy, rr) not in best or cand < best[(xy, rr)]:
                best[(xy, rr)] = cand
by = collections.defaultdict(list)
for (xy, rr), v in sorted(best.items(), key=lambda kv: kv[0][1]):
    by[xy].append((rr, v))
for xy, rows in by.items():
    if len(sys.argv) > 3 and xy != sys.argv[3]:
        continue
    out = []
    for rr, v in rows:
        lab = v[1]
        if out and out[-1][1] == lab and rr - out[-1][3] <= 2:
            out[-1][3] = rr
            out[-1][4] = v[2]
        else:
            out.append([rr, lab, v[2], rr, v[2], v[3], v[4]])
    print(xy, ' | '.join('r%d-%d %s ti%d->%d c%d d%d' % (a, d, l, t0, t1, c, dd) for a, l, t0, d, t1, c, dd in out)[:1500])
