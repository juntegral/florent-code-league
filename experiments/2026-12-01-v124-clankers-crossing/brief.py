"""One line per (us, opp, map, seat): seeds and us-W per seed, cond, Ti r150, corridor mine round / kills, spikes by core.
usage: brief.py RES.jsonl [RES.jsonl ...] [--us NAME]"""
import json, sys
from collections import defaultdict

files = [a for a in sys.argv[1:] if a.endswith('.jsonl')]
only = sys.argv[sys.argv.index('--us') + 1] if '--us' in sys.argv else None
rows = {}
for f in files:
    for l in open(f):
        d = json.loads(l)
        rows[(d['us'], d['opp'], d['map'], d['seat'], int(d['seed']))] = d
g = defaultdict(list)
for k, d in sorted(rows.items()):
    if only and k[0] != only:
        continue
    g[k[:4]].append(d)
for k, L in sorted(g.items()):
    w = ''.join(('W' if d.get('us_w') else 'L') if not d.get('fail') else 'F' for d in L)
    print('%-6s %-18s %-6s %s  %s  ti150 %s  cm %s  ck %s  near150 %s  cond %s  tb %d tle %d perr %d' % (
        k[0], k[1], k[2], k[3], w, [d.get('ti150') for d in L], [d.get('cm') for d in L],
        [len(d.get('ck') or []) for d in L], [d.get('near150') for d in L],
        ''.join((d.get('cond') or '?')[0] for d in L), sum(d.get('tb', 0) for d in L), sum(d.get('tle', 0) for d in L),
        sum(d.get('pup_err', 0) for d in L)))
