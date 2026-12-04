"""duel.py OUTDIR...: our spikes built beside live enemy spikes (born <= 600): number of enemy spikes in reach at birth
(n_e), our spike's life, and how many of the enemy spikes it was beside died during its life."""
import sys, os, json, glob, collections, statistics
sys.path.insert(0, '/home/user/florent-code-league/tools/replay')
from decode import decode
st = collections.defaultdict(lambda: [0, [], 0, 0])
for od in sys.argv[1:]:
    for l in open(os.path.join(od, 'res.jsonl')):
        g = json.loads(l)
        seat = g['seat']; th = 'B' if seat == 'A' else 'A'
        bot = os.path.basename(g['bot'].rstrip('/'))
        rep = os.path.join(od, 'rep', '%s_%s_%d.replay26' % (bot, g['pup'], g['seed']))
        d = decode(rep, with_entities=True)
        T = len(d['rounds'])
        life = d['lifetimes']
        es = [s for s in life if s['team'] == th and s['kind'] == 'spike']
        for o in life:
            if o['team'] != seat or o['kind'] != 'spike' or o['born'] > 600:
                continue
            adj = [s for s in es if max(abs(s['x'] - o['x']), abs(s['y'] - o['y'])) <= 1 and s['born'] <= o['born'] < (s['died'] or 9999)]
            if not adj:
                continue
            od_ = o['died'] or T
            n = min(len(adj), 3)
            st[n][0] += 1
            st[n][1].append(od_ - o['born'])
            st[n][2] += len(adj)
            st[n][3] += sum(1 for s in adj if s['died'] is not None and s['died'] <= od_ + 1)
for n in sorted(st):
    c, lv, na, nk = st[n]
    print('n_e=%d our spikes %d median life %s died<20r %d | enemy spikes beside %d killed during its life %d (%.2f per our spike)' % (
        n, c, statistics.median(lv), sum(1 for x in lv if x < 20), na, nk, nk / c))
