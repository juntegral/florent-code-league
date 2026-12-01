"""Our builders' tiles every K rounds between R0 and R1 in one decoded game, with the Manhattan distance to a tile.
usage: ourbots.py DEC.json SEAT R0 R1 K x,y"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[0])))
from common import load

d = load(sys.argv[1])
seat = sys.argv[2]
R0, R1, K = int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
tx, ty = (int(v) for v in sys.argv[6].split(','))
bots = sorted((e for e in d['lifetimes'] if e['kind'] == 'builder_bot' and e['team'] == seat), key=lambda e: (e['born'], e['id']))
for i, e in enumerate(bots):
    if e['born'] > R1:
        continue
    path = [(e['born'], e['x'], e['y'])] + [tuple(q) for q in e.get('path') or []]
    s = []
    for r in range(max(R0, e['born']), R1 + 1, K):
        if e['died'] is not None and r > e['died']:
            break
        q = [p for p in path if p[0] <= r]
        x, y = q[-1][1], q[-1][2]
        s.append('%d:%d,%d(%d)' % (r, x, y, abs(x - tx) + abs(y - ty)))
    print('b%d born %d died %s  %s' % (i, e['born'], e['died'], ' '.join(s)))
