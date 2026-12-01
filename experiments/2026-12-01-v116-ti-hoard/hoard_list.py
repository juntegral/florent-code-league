"""List v70+ server games where our stored Ti >= 500 for >= 100 rounds. usage: hoard_list.py ROWS DEC_DIR"""
import json, sys, os, collections
rows = [json.loads(l) for l in open(sys.argv[1])]
D = sys.argv[2]
out = []
for r in rows:
    if r.get('version', 0) < 70 or 'gid' not in r:
        continue
    d = json.load(open(os.path.join(D, r['gid'] + '.json')))
    us = r['seat']; them = 'B' if us == 'A' else 'A'
    R = d['rounds']
    h = [i for i, x in enumerate(R) if x[us]['titanium'] >= 500]
    if len(h) < 100:
        continue
    first = h[0]
    best = cur = 1; bs = h[0]; s0 = h[0]
    for a, b in zip(h, h[1:]):
        if b == a + 1:
            cur += 1
        else:
            cur = 1; s0 = b
        if cur > best:
            best = cur; bs = s0
    L = len(R) - 1
    col = lambda i, t: R[min(i, L)][t]['titanium_collected']
    harv = lambda i, t: R[min(i, L)][t]['kinds'].get('harvester', 0)
    res = 'W' if r['result'] == 1 else 'L'
    o = dict(gid=r['gid'], ver=r['version'], opp=r['opp'], map=r['map'], seat=us, res=res,
             cond=d['result'].get('win_condition'), turns=len(R), n500=len(h), first500=first, run=best, run_start=bs,
             stock_end=R[-1][us]['titanium'], stock_max=max(x[us]['titanium'] for x in R),
             col_first=col(first, us), col_first100=col(first + 100, us), col_end=R[-1][us]['titanium_collected'],
             col_end_opp=R[-1][them]['titanium_collected'],
             harv_first=harv(first, us), harv_end=harv(L, us), kinds_first=R[first][us]['kinds'],
             kinds_end=R[L][us]['kinds'])
    out.append(o)
for o in out:
    print(json.dumps(o))
c = collections.Counter((o['opp'], o['map'], o['seat'], o['res']) for o in out)
print('#', len(out), 'games', sorted(c.items()), file=sys.stderr)
