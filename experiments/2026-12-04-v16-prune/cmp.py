"""usage: python3 cmp.py base.txt new.txt  (lines of runset.py) -> per game base vs new, sums"""
import sys


def load(f):
    out = {}
    for ln in open(f):
        p = ln.split()
        if len(p) < 6:
            continue
        key = tuple(p[1:5])
        kv = dict(x.split('=', 1) for x in p[5:] if '=' in x)
        out[key] = kv
    return out


a, b = load(sys.argv[1]), load(sys.argv[2])
F = ('win', 'turns', 'col', 'ecol', 'idle900', 'idle_samples', 'mines', 'mineti', 'destroyed_spk', 'err', 'tle')
tot = {}
for k in sorted(set(a) & set(b)):
    x, y = a[k], b[k]
    print(' '.join(k), ' | '.join('%s %s->%s' % (f, x.get(f), y.get(f)) for f in F))
    for f in ('col', 'idle_samples', 'mines', 'mineti', 'destroyed_spk'):
        for t, d in (('a', x), ('b', y)):
            try:
                tot[(f, t)] = tot.get((f, t), 0) + int(d.get(f, 0))
            except ValueError:
                pass
    for t, d in (('a', x), ('b', y)):
        tot[('W', t)] = tot.get(('W', t), 0) + (d.get('win') == 'W')
print({k: v for k, v in sorted(tot.items())})
