"""One row per dovre game: version, W/L, Ti collected curves, longest zero-income streak, harvesters held per side by region.
usage: table.py games.txt decdir SEAT"""
import sys, os
sys.path.insert(0, sys.argv[0].rsplit('/', 1)[0])
from common import load

games = [l.split() for l in open(sys.argv[1])]
dec = sys.argv[2]
seat = sys.argv[3]
them = 'A' if seat == 'B' else 'B'
out = []
for gid, s, r, v in games:
    if s != seat:
        continue
    p = os.path.join(dec, gid + '.json')
    if not os.path.exists(p):
        continue
    d = load(p)
    R = d['rounds']
    def col(t, i):
        i = min(i, len(R) - 1)
        return R[i][t]['titanium_collected']
    def streak(t, start=60):
        best = cur = 0; bs = None; cs = None
        for i in range(start, len(R)):
            if R[i][t]['titanium_collected'] == R[i - 1][t]['titanium_collected']:
                cur += 1
                if cs is None:
                    cs = i
                if cur > best:
                    best = cur; bs = cs
            else:
                cur = 0; cs = None
        return best, bs
    # harvester deaths of ours / theirs and who-placed spikes count in our quarter
    hd = {seat: 0, them: 0}
    for e in d['lifetimes']:
        if e['kind'] == 'harvester' and e['died'] is not None:
            hd[e['team']] += 1
    zs_us = streak(seat); zs_th = streak(them)
    out.append((int(v), gid[:8], 'W' if r == '1' else 'L', [col(seat, i) for i in (100, 200, 300, 500, 999)],
                [col(them, i) for i in (100, 200, 300, 500, 999)], zs_us, zs_th, hd[seat], hd[them], len(R)))
out.sort()
print('ver gid W  us Ti r100/200/300/500/end | them Ti ... | us zero-income streak(len,start) | them | harv deaths us/them | rounds')
for o in out:
    print(o[0], o[1], o[2], '/'.join(map(str, o[3])), '|', '/'.join(map(str, o[4])), '| z', o[5], o[6], '| hd', o[7], o[8], '|', o[9])
