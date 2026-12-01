"""Our mines in one cell's server games: tile, laid round, gone round, and what it killed. usage:
ourmines.py games.txt decdir MAP SEAT [minver] [x,y ...] (tiles: only these)"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[0])))
from common import load, games

mp, seat = sys.argv[3], sys.argv[4]
minv = int(sys.argv[5]) if len(sys.argv) > 5 else 70
only = {tuple(int(v) for v in a.split(',')) for a in sys.argv[6:]}
for gid, s, res, ver, m in games(sys.argv[1], minv, {mp}):
    p = os.path.join(sys.argv[2], gid + '.json')
    if s != seat or not os.path.exists(p):
        continue
    d = load(p)
    kills = {}
    for ev in d['events']:
        if ev[1] == 'mine':
            kills[ev[2]] = (ev[0], ev[3])
    kinds = {e['id']: (e['team'], e['kind']) for e in d['lifetimes']}
    out = []
    for e in d['lifetimes']:
        if e['team'] == seat and e['kind'] == 'mine' and e['born'] <= 300 and (not only or (e['x'], e['y']) in only):
            k = kills.get(e['id'])
            out.append('%d,%d@%d-%s%s' % (e['x'], e['y'], e['born'], e['died'],
                                         '' if not k else ' KILL r%d %s' % (k[0], '/'.join(kinds.get(k[1], ('?', '?'))))))
    print(ver, gid[:8], 'W' if res else 'L', ' | '.join(sorted(out, key=lambda t: int(t.split('@')[1].split('-')[0]))))
