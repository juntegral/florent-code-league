"""When enemy builders stand on given tiles in one cell's server games (any opponent list). usage:
tilepass.py games.txt decdir MAP SEAT [minver] x,y [x,y ...]
Per game: the result and, per tile, the rounds an enemy builder stepped onto it (first step of each builder, <= r300),
'b<born>' tags the builder; also the first round any of OUR builders stood on it."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[0])))
from common import load, games

mp, seat = sys.argv[3], sys.argv[4]
minv = int(sys.argv[5])
tiles = [tuple(int(v) for v in a.split(',')) for a in sys.argv[6:]]
for gid, s, res, ver, m in games(sys.argv[1], minv, {mp}):
    p = os.path.join(sys.argv[2], gid + '.json')
    if s != seat or not os.path.exists(p):
        continue
    d = load(p)
    them = 'A' if seat == 'B' else 'B'
    out = {t: [] for t in tiles}
    ours = {t: None for t in tiles}
    for e in d['lifetimes']:
        if e['kind'] != 'builder_bot':
            continue
        path = [(e['born'], e['x'], e['y'])] + [tuple(q) for q in e.get('path') or []]
        for t in tiles:
            r = next((r for r, x, y in path if (x, y) == t and r <= 300), None)
            if r is None:
                continue
            if e['team'] == them:
                out[t].append('%d(b%d%s)' % (r, e['born'], ',d%s' % e['died'] if e['died'] and e['died'] - r <= 3 else ''))
            elif ours[t] is None or r < ours[t]:
                ours[t] = r
    print(ver, gid[:8], 'W' if res else 'L', ' | '.join('%d,%d: %s ours %s' % (t[0], t[1], ' '.join(sorted(out[t], key=lambda q: int(q.split('(')[0]))) or '-', ours[t])
                                                     for t in tiles))
