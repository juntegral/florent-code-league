"""Print the board with each live belt's chain distance (mod 36 as 0-9a-z) at round R, harvesters H, core C.
usage: python3 showbelts.py DECODED.json TEAM MAP CX CY R XMAX"""
import json, sys
import tour
from enddump_data import BOARD

d = json.load(open(sys.argv[1]))
T, m, cx, cy, R, xmax = sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6]), int(sys.argv[7])
belts, dist = tour.layout(d, T, (cx, cy), R)
w, h, t = BOARD[m]
har = {(e['x'], e['y']) for e in tour.alive(d, T, R) if e['kind'] == 'harvester'}
D = '0123456789abcdefghijklmnopqrstuvwxyz'
print('    ' + ''.join(str(x % 10) for x in range(xmax)))
for y in range(h):
    row = ''
    for x in range(xmax):
        p = (x, y)
        if cx <= x <= cx + 1 and cy <= y <= cy + 1:
            row += 'C'
        elif p in belts:
            row += D[min(dist[p], 35)]
        elif p in har:
            row += 'H'
        else:
            row += {'0': '.', '1': '#', '2': 'o', '4': 'v', '5': ' '}[t[y * w + x]]
    print('%3d ' % y + row)
print('belts', len(belts), 'by distance', sorted(dist.values()))
