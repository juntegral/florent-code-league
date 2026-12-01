"""The first enemy builder through the dovre row-21 corridor (tile (18,21)) per seat-B game: its birth, crossing round,
death round and last tile.  usage: fate.py games.txt decdir"""
import sys, os
sys.path.insert(0, sys.argv[0].rsplit('/', 1)[0])
from common import load

for gid, s, r, v in sorted((l.split() for l in open(sys.argv[1])), key=lambda x: int(x[3])):
    p = os.path.join(sys.argv[2], gid + '.json')
    if s != 'B' or not os.path.exists(p):
        continue
    d = load(p)
    best = None
    for e in d['lifetimes']:
        if e['kind'] == 'builder_bot' and e['team'] == 'A':
            for pr, x, y in e.get('path') or []:
                if (x, y) == (18, 21):
                    if best is None or pr < best[0]:
                        best = (pr, e)
                    break
    if best:
        e = best[1]
        print(v, gid[:8], 'W' if r == '1' else 'L', 'born', e['born'], 'crossed', best[0], 'died', e['died'],
              'at', (e['last_x'], e['last_y']))
