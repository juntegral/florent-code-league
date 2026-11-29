import json
from collections import Counter, defaultdict
rows = [json.loads(l) for l in open('/home/user/florent-code-league/experiments/2026-11-29-top7-study/sides.jsonl')]
by = defaultdict(list)
for r in rows:
    by[r['map']].append(r)
for m, rs in sorted(by.items()):
    n = len(rs)
    cond = Counter(r['cond'] for r in rs)
    spk = sum(1 for r in rs if r['spikes_built'] > 0) / n
    tur = sum(1 for r in rs if r['sentinel']['n'] + r['gunner']['n'] > 0) / n
    lau = sum(1 for r in rs if r['launcher']['n'] > 0) / n
    mines = sum(1 for r in rs if r['mines'] > 0) / n
    half = [r['first_bot_enemy_half_r'] for r in rs if r['first_bot_enemy_half_r'] is not None]
    half.sort()
    print(m, n, dict(cond), 'spk %.2f tur %.2f lau %.2f mines %.2f' % (spk, tur, lau, mines),
          'enemy-half n=%d med=%s' % (len(half), half[len(half) // 2] if half else None),
          'ti_end med', sorted(r['ti_coll_end'] for r in rs)[n // 2])
us = [r for r in rows if r['team'] == 'us']
print('us per map: ', {m: (sum(1 for r in us if r['map'] == m and r['won']), sum(1 for r in us if r['map'] == m)) for m in by})
