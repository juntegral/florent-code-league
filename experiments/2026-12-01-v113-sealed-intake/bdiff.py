"""Build-time diff of two replays (same map and seat): buildings whose birth round differs, and per-round stock.
usage: python3 -I bdiff.py BASE.replay26 ARM.replay26 TEAM [R0 R1]"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools', 'replay'))
import decode as D  # noqa: E402

a, b, T = sys.argv[1:4]
R0, R1 = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (0, 999)


def born(path):
    d = D.decode(path, with_entities=True)
    out = {}
    for e in d['lifetimes']:
        if e['team'] != T or e['kind'] in ('core', 'builder_bot'):
            continue
        k = (e['kind'], (e['x'], e['y']))
        out.setdefault(k, []).append(e['born'])
    return out, d


A, da = born(a)
B, db = born(b)
rows = []
for k in sorted(set(A) | set(B), key=lambda k: min(A.get(k, [9999]) + B.get(k, [9999]))):
    x, y = A.get(k, []), B.get(k, [])
    if x != y and (R0 <= min(x + y) <= R1):
        rows.append((min(x + y), k, x, y))
for r in rows:
    print(r[0], r[1][0], r[1][1], 'base', r[2][:4], 'arm', r[3][:4])
print('stock base/arm', [(i, da['rounds'][i][T]['titanium'], db['rounds'][i][T]['titanium']) for i in range(R0, min(R1, 999) + 1, 2)])
