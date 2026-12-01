"""Core intake per inlet tile (docs/rule-mining-2026-12-01.md, idea 1a). The core is 2x2, so 8 tiles touch it
orthogonally; each holds one conveyor (one stack = 10 Ti a round, doc:1159,1169) or one harvester (R-HAR-01), so the
intake cap is 80 Ti a round. For each inlet: the rounds in [R0, R1) with no delivery, and the harvesters upstream of it
with their chain distance (pulse candidates: destroy + rebuild gives an immediate stack, R-HAR-02, R-DES-01).
usage: python3 -I inlets.py REPLAY.replay26 TEAM [R0 R1]"""
import os, sys, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools', 'replay'))
import decode as D  # noqa: E402

path, T = sys.argv[1], sys.argv[2]
R0, R1 = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (60, 110)
b = open(path, 'rb').read()
i, n = 0, len(b); mp = None; turns = []
while i < n:
    k, i = D._varint(b, i); f, wt = k >> 3, k & 7
    if wt == 0:
        _, i = D._varint(b, i); continue
    ln, i = D._varint(b, i); a, z = i, i + ln; i = z
    if f == 1:
        mp = D.parse(b, a, z, 'Map')
    elif f == 3:
        if len(turns) < R1 + 5:
            turns.append(D.parse(b, a, z, 'Turn'))
        elif mp is not None:
            break
cores = {D.team_name(c.get('team', 0)): D._pos(c.get('position')) for c in mp.get('cores', [])}
cx, cy = cores[T]
foot = {(cx + dx, cy + dy) for dx in (0, 1) for dy in (0, 1)}
inlets = sorted({(x + ddx, y + ddy) for (x, y) in foot for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1))} - foot)
DV = {'north': (0, -1), 'south': (0, 1), 'east': (1, 0), 'west': (-1, 0)}
ents = {}; tile = {}
deliv = collections.defaultdict(set)
stored = {}
for r, turn in enumerate(turns):
    for u in turn.get('updates', []):
        if 'place_entity' in u:
            e = u['place_entity'].get('entity', {}); kind = D._kind_of(e)
            t = D.team_name(e.get('team', 0)); p = D._pos(e.get('position'))
            if kind in (None, 'builder_bot', 'core') or t != T:
                continue
            sub = e.get(kind, {})
            dr = D.DIRS[sub.get('direction', 0)] if 'direction' in sub else None
            ents[e.get('id', 0)] = p; tile[p] = (kind, dr, r)
        elif 'remove_entity' in u:
            p = ents.pop(u['remove_entity'].get('id', 0), None)
            if p in tile:
                del tile[p]
        elif 'distribute_resources' in u:
            for mv in u['distribute_resources'].get('moves', []):
                fr, to = D._pos(mv.get('from')), D._pos(mv.get('to'))
                if fr in inlets and to in foot:
                    deliv[fr].add(r)
    if r == R1 - 1:
        snap = dict(tile)


def down(p):
    k, dr, _ = snap[p]
    if k == 'conveyor':
        dx, dy = DV[dr]; return [(p[0] + dx, p[1] + dy)]
    if k == 'splitter':
        dx, dy = DV[dr]; return [(p[0] + dx, p[1] + dy), (p[0] + dy, p[1] + dx), (p[0] - dy, p[1] - dx)]
    return []


def inlet_of(p, d=0, seen=()):
    """follow outputs from a belt tile to the core; return (inlet, distance) list"""
    if p in foot:
        return []
    if p in inlets and snap.get(p, (None,))[0] in ('conveyor', 'splitter'):
        if any(q in foot for q in down(p)):
            return [(p, d + 1)]
    res = []
    for q in down(p):
        if q in snap and q not in seen and snap[q][0] in ('conveyor', 'splitter'):
            res += inlet_of(q, d + 1, seen + (p,))
    return res


feeds = collections.defaultdict(list)
for p, (k, dr, born) in snap.items():
    if k != 'harvester':
        continue
    for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        q = (p[0] + ddx, p[1] + ddy)
        if q in snap and snap[q][0] in ('conveyor', 'splitter'):
            for il, dist in inlet_of(q):
                feeds[il].append((p, dist, born))
print(f'team {T} core {cores[T]}; window r{R0}-{R1 - 1}')
for il in inlets:
    k = snap.get(il, ('-', None, None))
    gaps = [r for r in range(R0, R1) if r not in deliv[il]]
    first = min(deliv[il]) if deliv[il] else None
    hs = sorted(set(feeds[il]), key=lambda h: h[1])
    print(f'inlet {il} {k[0]}{"/" + str(k[1]) if k[1] else ""} built r{k[2]} first delivery r{first} '
          f'empty rounds in window {len(gaps)} (last empty r{gaps[-1] if gaps else "-"})')
    print('     upstream harvesters (tile, chain distance to core, built r):', hs[:8])
