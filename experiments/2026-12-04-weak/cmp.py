"""cmp.py : opponent-side profile at r100/r150/r200 (median) per opponent group: top-5 (variance feat.jsonl, v135-v140) vs these teams (our matches)."""
import json, statistics as st, sys
groups = {}
for l in open('/home/user/florent-code-league/experiments/2026-12-04-variance/feat.jsonl'):
    g = json.loads(l)
    if g['ver'] in ('135', '136', '137', '138', '139', '140') or True:
        groups.setdefault('T5:' + g['opp'], []).append(g)
for l in open(sys.argv[1]):
    g = json.loads(l)
    lab = g['file'].split('_')[0]
    if lab.startswith('x'):
        continue
    key = ('W:' if lab.startswith('w') else 'L:') + ''.join(c for c in lab if not c.isdigit()).replace('v', '')
    groups.setdefault(key, []).append(g)
def med(v):
    v = [x for x in v if x is not None]
    return '%.1f' % st.median(v) if v else '-'
F = ['harv_them', 'conn_them', 'bld_them', 'tc_them', 'spk_them', 'espk_half', 'sent_them', 'raid_kills', 'line_lost', 'harv_us', 'conn_us', 'tc_us']
for R in ('100', '200'):
    print('R', R, 'n win% |', ' '.join(F))
    for k in sorted(groups):
        gs = [g for g in groups[k] if R in g['cp']]
        wr = sum(g['win'] for g in groups[k]) / len(groups[k])
        print('%-16s %3d %3.0f%% |' % (k, len(groups[k]), 100 * wr), ' '.join('%6s' % med([g['cp'][R].get(f) for g in gs]) for f in F))
