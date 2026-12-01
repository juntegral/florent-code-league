"""What the enemy raider could see each round (builder vision r^2 20): our buildings and builders.
usage: vis.py DEC.json SEAT RAIDER_ID R0 R1"""
import sys
sys.path.insert(0, sys.argv[0].rsplit('/', 1)[0])
from common import load

d = load(sys.argv[1])
seat = sys.argv[2]
rid = int(sys.argv[3])
r0, r1 = int(sys.argv[4]), int(sys.argv[5])
L = d['lifetimes']


def pos_at(e, r):
    p = (e['x'], e['y'])
    for pr, x, y in e.get('path') or []:
        if pr <= r:
            p = (x, y)
    return p


rb = [e for e in L if e['id'] == rid][0]
for r in range(r0, r1 + 1):
    rx, ry = pos_at(rb, r)
    seen = []
    for e in L:
        if e['team'] != seat or e['born'] > r or (e['died'] is not None and e['died'] <= r):
            continue
        x, y = pos_at(e, r) if e['kind'] == 'builder_bot' else (e['x'], e['y'])
        if (x - rx) ** 2 + (y - ry) ** 2 <= 20:
            seen.append('%s%d,%d' % (e['kind'][0:2], x, y))
    print(r, (rx, ry), ' '.join(sorted(seen)))
