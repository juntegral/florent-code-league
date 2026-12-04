import sys, os, json, collections, statistics
sys.path.insert(0, '/home/user/florent-code-league/tools/replay')
from decode import overlays
od = sys.argv[1]
C = collections.Counter()
gap = []
for l in open(os.path.join(od, 'res.jsonl')):
    g = json.loads(l)
    bot = os.path.basename(g['bot'].rstrip('/'))
    rep = os.path.join(od, 'rep', '%s_%s_%d.replay26' % (bot, g['pup'], g['seed']))
    ov = overlays(rep)
    seen = set()
    for r, i, txt in ov['stdout']:
        if ov['team'].get(i) != g['seat']:
            continue
        for ln in txt.splitlines():
            if not (ln.startswith('DBG') and '#c' in ln):
                continue
            p = ln.split()
            rr = int(p[1])
            if rr in seen:
                continue
            seen.add(rr)
            ti = int(p[4][3:])
            c = int([q for q in p if q.startswith('#c')][0][2:])
            rs = int([q for q in p if q.startswith('#rs')][0][3:])
            inc = int([q for q in p if q.startswith('#inc')][0][4:])
            k = ('afford' if ti >= c + rs else 'ti<cost' if ti < c else 'reserve') + (' earn' if inc else ' noearn')
            C[k] += 1
            if ti < c:
                gap.append(c - ti)
print(C)
print('cost-ti gap median', statistics.median(gap) if gap else None, 'n', len(gap))
