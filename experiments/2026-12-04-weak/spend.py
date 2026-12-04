"""spend.py REPLAY : per team, placements by kind per 200-round window, removals of own line, builders spawned."""
import sys, os
sys.path.insert(0, '/home/user/florent-code-league/tools/replay')
from decode import decode
p = sys.argv[1]
seat = os.path.basename(p)[:-4].split('_')[-1]; th = 'B' if seat == 'A' else 'A'
d = decode(p, with_entities=True)
for tm, lab in ((seat, 'us'), (th, 'them')):
    for w in range(0, 1000, 200):
        pl = {}
        for e in d['events']:
            if e[1] == 'place' and e[3] == tm and w <= e[0] < w + 200:
                pl[e[4]] = pl.get(e[4], 0) + 1
        print(lab, 'r%d-%d' % (w, w + 199), pl)
