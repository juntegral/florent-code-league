"""Titanium collected (us / them) over rounds for a cell's games. usage: tis.py games.txt decdir MAP SEAT [minver]"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[0])))
from common import load, games

mp, seat = sys.argv[3], sys.argv[4]
for gid, s, res, ver, m in games(sys.argv[1], int(sys.argv[5]) if len(sys.argv) > 5 else 70, {mp}):
    p = os.path.join(sys.argv[2], gid + '.json')
    if s != seat or not os.path.exists(p):
        continue
    d = load(p)
    o = 'A' if s == 'B' else 'B'
    R = d['rounds']
    print(ver, gid[:8], 'W' if res else 'L', ' '.join('%d:%d/%d' % (r, R[min(r, len(R) - 1)][s]['titanium_collected'],
                                                     R[min(r, len(R) - 1)][o]['titanium_collected'])
                                         for r in (50, 100, 150, 200, 300, 500, 999)), d['result']['win_condition'])
