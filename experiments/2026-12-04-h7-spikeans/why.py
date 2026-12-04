"""why.py OUTDIR : from DBG lines (instrumented bot), per (game, enemy spike) and round, the best state any builder of
ours reached for that spike before our spike beside it stood. Counts rounds by best state, overall."""
import sys, os, json, collections
sys.path.insert(0, '/home/user/florent-code-league/tools/replay')
from decode import overlays

RANK = ['A:BUILT', 'A:walk', 'A:atstand_cant', 'A:healnear', 'A:noti', 'A:nosite', 'A:gofail', 'A:has', 'A:?',
        'lost', 'cap', 'role', 'chain', 'first', 'siege', 'near_done', 'ban', 'dist', 'notreached']
od = sys.argv[1]
res = [json.loads(l) for l in open(os.path.join(od, 'res.jsonl'))]
tot = collections.Counter()
took_c = collections.Counter()
pergame = []
for g in res:
    if g.get('fail'):
        continue
    bot = os.path.basename(g['bot'].rstrip('/'))
    rep = os.path.join(od, 'rep', '%s_%s_%d.replay26' % (bot, g['pup'], g['seed']))
    ov = overlays(rep)
    best = {}
    for r, i, txt in ov['stdout']:
        if ov['team'].get(i) != g['seat']:
            continue
        for ln in txt.splitlines():
            if not ln.startswith('DBG'):
                continue
            p = ln.split()
            rr, took = int(p[1]), p[3]
            ti = int(p[4][3:])
            for it in [q for q in p[5:] if not q.startswith('#')]:
                xy, w = it.split('=')
                w, d = w.rsplit('/', 1)
                key = (xy, rr)
                cand = (RANK.index(w) if w in RANK else 99, w, took, ti, int(d))
                if key not in best or cand < best[key]:
                    best[key] = cand
    c = collections.Counter()
    for (xy, rr), (k, w, took, ti, d) in best.items():
        lab = w if not w.startswith('A:') or w != 'A:?' else w
        if w in ('lost', 'cap', 'role', 'chain', 'first', 'siege', 'near_done', 'ban', 'dist', 'notreached'):
            lab = '%s[%s]' % (w, took)
        c[lab] += 1
        tot[lab] += 1
    pergame.append((g['pup'], sum(c.values()), c.most_common(6)))
for pg in pergame:
    print(pg)
print('TOTAL spike-rounds unanswered', sum(tot.values()))
for k, v in tot.most_common(30):
    print('%5d %s' % (v, k))
