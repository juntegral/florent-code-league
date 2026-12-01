"""Per game (seat B, core (27,27)): our mines laid by r50, first enemy spike near my core (Chebyshev <= 3 of the 2x2 core)
and how many by r150, raider turn tile at r58-66, income freeze start, result.  usage: raidtab.py games.txt decdir"""
import sys, os
sys.path.insert(0, sys.argv[0].rsplit('/', 1)[0])
from common import load

games = [l.split() for l in open(sys.argv[1])]
dec = sys.argv[2]
seat = 'B'
them = 'A'


def cheb_core(x, y, cx=27, cy=27):
    dx = 0 if cx <= x <= cx + 1 else min(abs(x - cx), abs(x - cx - 1))
    dy = 0 if cy <= y <= cy + 1 else min(abs(y - cy), abs(y - cy - 1))
    return max(dx, dy)


rows = []
for gid, s, r, v in games:
    if s != seat:
        continue
    p = os.path.join(dec, gid + '.json')
    if not os.path.exists(p):
        continue
    d = load(p)
    mines = sorted((e['born'], e['x'], e['y']) for e in d['lifetimes'] if e['team'] == seat and e['kind'] == 'mine' and e['born'] <= 50)
    mset = ' '.join('%d,%d' % (x, y) for _, x, y in mines)
    near = sorted((e['born'], e['x'], e['y']) for e in d['lifetimes'] if e['team'] == them and e['kind'] == 'spike' and e['born'] <= 150 and cheb_core(e['x'], e['y']) <= 3)
    R = d['rounds']
    col100 = R[100][seat]['titanium_collected']; col300 = R[300][seat]['titanium_collected']
    # raider: enemy bot position at r66
    pos66 = []
    for e in d['lifetimes']:
        if e['kind'] == 'builder_bot' and e['team'] == them:
            last = None
            for pr, x, y in e.get('path') or []:
                if pr <= 70:
                    last = (x, y)
            if last and last[0] >= 17 and last[1] >= 17:
                pos66.append(last)
    # enemy builder deaths in my quarter by r150
    kd = [(e['died'], e['last_x'], e['last_y']) for e in d['lifetimes'] if e['team'] == them and e['kind'] == 'builder_bot' and e['died'] is not None and e['died'] <= 200 and e['last_x'] >= 15 and e['last_y'] >= 15]
    rows.append((int(v), gid[:8], 'W' if r == '1' else 'L', col100, col300, len(near), near[0][0] if near else None, pos66, kd, mset))
rows.sort()
for x in rows:
    print(*x)
