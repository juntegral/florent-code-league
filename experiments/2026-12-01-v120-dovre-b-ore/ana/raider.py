"""Trace enemy builders that enter our quarter. usage: raider.py DEC.json SEAT R1 [qx qy]
Prints each enemy builder's path (round,x,y) up to R1 compressed, plus what it built (build_action events)."""
import sys
sys.path.insert(0, sys.argv[0].rsplit('/', 1)[0])
from common import load

d = load(sys.argv[1])
seat = sys.argv[2]
R1 = int(sys.argv[3])
them = 'A' if seat == 'B' else 'B'
inq = (lambda x, y: x >= 17 and y >= 17) if seat == 'B' else (lambda x, y: x <= 13 and y <= 13)
builds = {}
for ev in d['events']:
    if ev[0] > R1:
        break
    if ev[1] == 'build_action':
        builds.setdefault(ev[2], []).append((ev[0], ev[4], ev[5], ev[6], ev[7]))
place = {}
for ev in d['events']:
    if ev[0] > R1:
        break
    if ev[1] == 'place':
        place[(ev[0], ev[5], ev[6])] = ev[4]
for e in d['lifetimes']:
    if e['kind'] != 'builder_bot' or e['team'] != them:
        continue
    path = [p for p in e.get('path') or [] if p[0] <= R1]
    if not any(inq(x, y) for _, x, y in path):
        continue
    print('bot', e['id'], 'born', e['born'], 'died', e['died'], 'at', (e['last_x'], e['last_y']))
    s = []
    for r, x, y in path:
        s.append('%d:%d,%d' % (r, x, y))
    print('  path', ' '.join(s))
    bl = []
    for r, bx, by, tx, ty in builds.get(e['id'], []):
        k = place.get((r, tx, ty), '?')
        bl.append('%d:%s@%d,%d' % (r, k, tx, ty))
    print('  builds', ' '.join(bl))
