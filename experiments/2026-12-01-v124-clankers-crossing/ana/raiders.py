"""Clankers' raiders per server game: every enemy builder that reaches our side (closer to our core than to theirs by the
static walking BFS) before r300. usage: raiders.py games.txt decdir out.jsonl [minver]

Per raider: birth round and tile, the round it first stands on our side (t_half), the round it first comes within
Chebyshev 3 of our core's 2x2 (t_core), death round and cause (a mine event naming it), its builds (kind@tile, round; split
into near our core = Chebyshev <= 3 and elsewhere on our side), its attacks on buildings (count), and the "lead" score:
the share of its steps on our side up to t_core (or t_half + 40) onto a tile one of our builders stood on 1-6 rounds
before (the v120 inference "our builder leads the walker in"). Per game: enemy spikes within Chebyshev 3 of our core by
r150 and the first round, our titanium collected at r150 / r300, the result."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[0])))
from common import load, games, bfs, ring, cheb_core, cores

G = games(sys.argv[1], int(sys.argv[4]) if len(sys.argv) > 4 else 70)
out = open(sys.argv[3], 'w')
for gid, seat, res, ver, mp in G:
    p = os.path.join(sys.argv[2], gid + '.json')
    if not os.path.exists(p):
        continue
    d = load(p)
    rows = d['header']['rows']
    C = cores(d)
    us, them = seat, ('A' if seat == 'B' else 'B')
    dU = bfs(rows, ring(rows, C[us]))
    dT = bfs(rows, ring(rows, C[them]))
    ours = lambda x, y: dU.get((x, y), 999) < dT.get((x, y), 999)
    place = {}
    builds = {}
    attacks = {}
    minekill = {}
    spikes150 = []
    for ev in d['events']:
        r, k = ev[0], ev[1]
        if k == 'place':
            place[(r, ev[5], ev[6])] = ev[4]
            if ev[3] == them and ev[4] == 'spike' and r <= 150 and cheb_core(C[us], ev[5], ev[6]) <= 3:
                spikes150.append(r)
        elif k == 'build_action':
            builds.setdefault(ev[2], []).append((r, ev[6], ev[7]))
        elif k == 'attack':
            attacks.setdefault(ev[2], []).append((r, ev[6], ev[7]))
        elif k == 'mine':
            minekill[ev[3]] = (r, ev[4], ev[5])
    occ = {}     # (x, y) -> rounds one of our builders stood there
    for e in d['lifetimes']:
        if e['kind'] == 'builder_bot' and e['team'] == us:
            for r, x, y in [(e['born'], e['x'], e['y'])] + [tuple(q) for q in e.get('path') or []]:
                occ.setdefault((x, y), []).append(r)
    raiders = []
    for e in d['lifetimes']:
        if e['kind'] != 'builder_bot' or e['team'] != them:
            continue
        path = [(e['born'], e['x'], e['y'])] + [tuple(q) for q in e.get('path') or []]
        t_half = next((r for r, x, y in path if ours(x, y) and r < 300), None)
        if t_half is None:
            continue
        t_core = next((r for r, x, y in path if cheb_core(C[us], x, y) <= 3), None)
        bl = []
        for r, tx, ty in builds.get(e['id'], []):
            kd = place.get((r, tx, ty), '?')
            bl.append((r, kd, tx, ty, 'core' if cheb_core(C[us], tx, ty) <= 3 else ('ours' if ours(tx, ty) else 'theirs')))
        t_end = t_core if t_core is not None else t_half + 40
        seg = [(r, x, y) for r, x, y in path if t_half <= r <= t_end and ours(x, y)]
        led = sum(1 for r, x, y in seg if any(r - 6 <= q <= r - 1 for q in occ.get((x, y), ())))
        raiders.append(dict(id=e['id'], born=e['born'], bxy=(e['x'], e['y']), t_half=t_half, t_core=t_core,
                            died=e['died'], last=(e['last_x'], e['last_y']), mine=minekill.get(e['id']),
                            builds=bl, attacks=len(attacks.get(e['id'], [])),
                            lead=(led, len(seg)), path=[q for q in path if q[0] <= 400]))
    raiders.sort(key=lambda z: z['t_half'])
    rd = d['rounds']
    ti = lambda r: rd[min(r, len(rd) - 1)][us]['titanium_collected']
    out.write(json.dumps(dict(gid=gid, seat=seat, res=res, ver=ver, map=mp, core=C[us], ecore=C[them],
                              rounds=len(rd), spikes150=len(spikes150), spike1=min(spikes150) if spikes150 else None,
                              ti150=ti(150), ti300=ti(300), raiders=raiders)) + '\n')
