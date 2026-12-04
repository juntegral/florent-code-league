"""seal.py REPLAY.. : enemy buildings on our 12 core-ring tiles over r40-r200 and our titanium collected (barrier seal check).
seat = our side from the file name suffix."""
import sys, os
sys.path.insert(0, '/home/user/florent-code-league/tools/replay')
from decode import decode
for f in sys.argv[1:]:
    seat = os.path.basename(f)[:-4].split('_')[-1]; th = 'B' if seat == 'A' else 'A'
    d = decode(f, with_entities=True); R = d['rounds']
    cores = {c['team']: tuple(c['pos']) for c in d['header']['cores']}
    cx, cy = cores[seat]
    ring = {(cx + a, cy + b) for a in range(-1, 3) for b in range(-1, 3)} - {(cx + a, cy + b) for a in (0, 1) for b in (0, 1)}
    print('==', os.path.basename(f)[:-4], 'our core', (cx, cy))
    for r in (40, 60, 80, 100, 150, 200, 300):
        if r >= len(R): break
        occ = {}
        for lf in d['lifetimes']:
            if lf['born'] <= r and (lf['died'] is None or lf['died'] > r) and (lf['x'], lf['y']) in ring and lf['kind'] != 'builder_bot':
                occ[(lf['x'], lf['y'])] = ('T' if lf['team'] == th else 'o') + lf['kind'][:3]
        print('  r%d ring: enemy %d own %d free %d | collected us %d them %d' % (r, sum(1 for v in occ.values() if v[0] == 'T'),
              sum(1 for v in occ.values() if v[0] == 'o'), 12 - len(occ), R[r][seat]['titanium_collected'], R[r][th]['titanium_collected']))
