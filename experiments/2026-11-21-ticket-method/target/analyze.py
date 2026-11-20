"""Ticket targeting lens: per-opponent records, opponent drift, Bo7 and bracket math.
Read only. Holdout sets (top5_holdout, band_holdout, band_b) are counted, never broken down.
Run: python3 -I experiments/2026-11-21-ticket-method/target/analyze.py  (from repo root)"""
import json, glob, collections, math, itertools
from math import comb

R = [json.loads(l) for l in open('ops/results.jsonl')]
C = [json.loads(l) for l in open('ops/challenges.jsonl')]
HOLD = {'top5_holdout', 'band_holdout', 'band_b'}
set_of = {c['match_id']: c['set'] for c in C}
pin_of = {c['match_id']: c['pin_match'] for c in C}
byid = {r['match_id']: r for r in R}

print('== 0. inventory')
print('results', len(R), collections.Counter(r['kind'] for r in R))
print('challenges', len(C), 'pinned', sum(1 for c in C if c['pin_match']))
hold_ids = [m for m, s in set_of.items() if s in HOLD]
print('holdout challenges (counted only):', len(hold_ids), 'with results:', sum(1 for m in hold_ids if m in byid))
t0, t1 = min(c['t'] for c in C), max(c['t'] for c in C)
print('challenge span', t0, '->', t1)

print('\n== 1. ladder (rated) per opponent: series W-L, games W-L, opp versions, last')
lad = collections.defaultdict(list)
for r in R:
    if r['rated']:
        lad[r['opponent']['team_name']].append(r)
rows = []
for t, xs in lad.items():
    sw = sum(x['won'] for x in xs); gw = sum(x['score_us'] for x in xs); gl = sum(x['score_opp'] for x in xs)
    vers = sorted({x['opponent']['version'] for x in xs})
    rows.append((gl - gw, t, len(xs), sw, gw, gl, vers, max(x['completed_at'] for x in xs)[5:16], sorted({x['our_version'] for x in xs})))
for row in sorted(rows, reverse=True):
    _, t, n, sw, gw, gl, vers, last, ov = row
    print(f'{t[:24]:24} series {sw}-{n-sw}  games {gw}-{gl}  opp_v {vers}  our_v {ov}  last {last}')
L = [r for r in R if r['rated']]
print('ladder total series', len(L), 'won', sum(r['won'] for r in L))
# close series share
sc = collections.Counter(tuple(sorted((r['score_us'], r['score_opp']))) for r in L)
print('ladder score splits (min,max):', dict(sc))

print('\n== 2. unrated non-holdout per opponent x our_version: games W-L (pinned opp version)')
un = collections.defaultdict(lambda: [0, 0])
for r in R:
    if r['rated'] or set_of.get(r['match_id']) in HOLD or r['match_id'] not in set_of:
        continue
    k = (r['opponent']['team_name'], r['opponent']['version'], r['our_version'])
    un[k][0] += r['score_us']; un[k][1] += r['score_opp']
for k in sorted(un):
    w, l = un[k]
    print(f'{k[0][:24]:24} opp_v{k[1]:<4} our_v{k[2]}  {w}-{l}  p={w/(w+l):.2f}')

print('\n== 3. drift: pinned opponent version vs latest version observed anywhere (ops/opponents, results)')
pins = {}
for c in C:
    if c['pin_match']:
        pins.setdefault(c['team'], set()).add(c['pin_match'])
latest = {}
for f in glob.glob('ops/opponents/*.json'):
    d = json.load(open(f))
    best = None
    for v, x in d['versions'].items():
        for g in x['games'].values():
            # only games that are NOT our pinned challenges reveal the opponent's live version
            mid = g.get('match_id')
            live = not (mid in pin_of and pin_of[mid])
            if live and (best is None or g['completed_at'] > best[1]):
                best = (int(v), g['completed_at'], g['kind'])
    latest[d['team_name']] = best
for t, ms in sorted(pins.items()):
    pv = sorted({byid[m]['opponent']['version'] for m in ms if m in byid})
    lv = latest.get(t)
    print(f'{t[:24]:24} pinned_v {pv}  latest_live_v {lv[0] if lv else None} at {lv[1][5:16] if lv else "-"} ({lv[2] if lv else "-"})  {"CHANGED" if lv and pv and lv[0] not in pv else ""}')
print('note: latest_live_v uses games not from our pinned challenges; a team unseen recently may have changed unseen.')

print('\n== 3b. upload pace: version-number span per team over observed time (all games in ops/opponents)')
for f in sorted(glob.glob('ops/opponents/*.json')):
    d = json.load(open(f))
    vs = sorted(int(v) for v in d['versions'])
    if len(vs) > 1:
        ts = sorted(g['completed_at'] for x in d['versions'].values() for g in x['games'].values())
        print(f"{d['team_name'][:24]:24} versions seen {len(vs)}  v{vs[0]}..v{vs[-1]} (+{vs[-1]-vs[0]})  {ts[0][5:16]}..{ts[-1][5:16]}")

print('\n== 4. Bo7 (all seven played, win = 4+): P(series) vs per-game p')
def bo7(p):
    return sum(comb(7, k) * p**k * (1-p)**(7-k) for k in range(4, 8))
for p in [0.2, 0.3, 0.35, 0.4, 0.45, 0.5, 0.55, 0.6, 0.65, 0.7, 0.8, 0.9]:
    print(f'p={p:.2f}  series={bo7(p):.3f}')
def bo7_het(ps):
    # games on different maps with different p (Poisson-binomial)
    dist = [1.0]
    for p in ps:
        nd = [0.0]*(len(dist)+1)
        for k, q in enumerate(dist):
            nd[k] += q*(1-p); nd[k+1] += q*p
        dist = nd
    return sum(dist[4:])
print('heterogeneous maps, same mean 0.5: [0.9]*3+[0.2]*4 ->', round(bo7_het([0.9]*3+[0.2]*4), 3),
      ' [1,1,1,0,0,0,0.5] ->', round(bo7_het([1,1,1,0,0,0,0.5]), 3))
print('heterogeneous, mean 0.43: [1,1,1,0,0,0,0] ->', round(bo7_het([1,1,1,0,0,0,0]),3), ' vs flat 0.43 ->', round(bo7(3/7),3))
print('inverse: per-game p needed for series 0.6/0.7/0.8/0.9:')
for target in [0.6, 0.7, 0.8, 0.9]:
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = (lo+hi)/2
        lo, hi = (mid, hi) if bo7(mid) < target else (lo, mid)
    print(f'  series {target} needs p>={hi:.3f}')

print('\n== 5. bracket: standard seeding path for seed 17 (single elim, byes to top seeds)')
def path(seed, n):
    size = 1 << math.ceil(math.log2(n))
    # standard bracket order
    order = [1]
    while len(order) < size:
        m = len(order)*2 + 1
        order = [x for s in order for x in (s, m - s)]
    pos = order.index(seed)
    res = []
    block = 1
    while block < size:
        # opponents in sibling block
        start = (pos // block) ^ 1
        sib = order[start*block:(start+1)*block]
        real = [s for s in sib if s <= n]
        res.append(min(real) if real else None)  # favourite of the sibling block
        block *= 2
    return size, res
for n in [141, 100, 64, 48]:
    size, res = path(17, n)
    print(f'entrants {n} (bracket {size}): favourite opponent seed per round (None=bye):', res)
print('series wins needed = rounds with a real opponent')

print('\n== 6. title probability = product of series probabilities along the path (illustration)')
for label, ps in [('all rounds p=0.5', [0.5]*7), ('weak early (0.8,0.8) then 0.45x5', [0.8, 0.8]+[0.45]*5),
                  ('weak early then 0.55x5', [0.8, 0.8]+[0.55]*5)]:
    prod = 1
    for p in ps: prod *= bo7(p)
    print(f'{label:36} -> {prod:.4f}')

print('\n== 7. ticket budget and estimation precision')
cap_per_h = 5 * 3
print('max tickets/hour', cap_per_h, 'games/hour', cap_per_h*7)
used_h = (len(C)) / 19.5
print(f'observed {len(C)} tickets in 19.5 h = {used_h:.1f}/h')
import datetime
last = max(r['completed_at'] for r in R)
now = datetime.datetime.fromisoformat(last.replace('Z', '+00:00'))
freeze = datetime.datetime(2026, 12, 4, 22, 59, tzinfo=datetime.timezone.utc)
hrs_left = (freeze - now).total_seconds() / 3600
print(f'hours from last result {last} to freeze 2026-12-04T22:59Z: {hrs_left:.0f}; capacity {hrs_left*cap_per_h:.0f} tickets / {hrs_left*cap_per_h*7:.0f} games (if no test matches)')
for half in [0.15, 0.10, 0.05]:
    n = math.ceil((1.96**2 * 0.25) / half**2)
    print(f'games for +-{half} (95%, p~0.5): {n} = {math.ceil(n/7)} tickets per opponent')

print('\n== 8. loss tags per opponent (ops/loss_tags.jsonl; holdout-set matches excluded), top tags')
LT = [json.loads(l) for l in open('ops/loss_tags.jsonl')]
per = collections.defaultdict(collections.Counter); nper = collections.Counter()
for x in LT:
    if set_of.get(x['match_id']) in HOLD or x.get('status') != 'ok':
        continue
    o = x['opponent']; o = o.get('team_name') if isinstance(o, dict) else o
    nper[o] += 1
    tags = x['tags']
    if isinstance(tags, dict): tags = list(tags)
    for t in tags:
        per[o][t if isinstance(t, str) else t.get('tag', str(t))] += 1
for o, n in nper.most_common(14):
    print(f'{str(o)[:24]:24} losses {n:3}  ', ', '.join(f'{t}:{c}' for t, c in per[o].most_common(5)))
