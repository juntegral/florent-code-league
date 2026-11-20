# Recount the outcome numbers used in calibration.md that are not printed verbatim in repo files.
# Reads only: experiments/2026-11-20-v4c-local/b_*.jsonl, ops/challenges.jsonl,
# ops/cache/match_info for sets eco_top5/eco_mid4 (oresund games only). No top5_holdout file is opened.
import json, os, sys
R = sys.argv[1]
E = os.path.join(R, 'experiments/2026-11-20-v4c-local')
def rows(fn):
    for l in open(os.path.join(E, fn)):
        yield json.loads(l)
def side(r, tag):
    return 'A' if tag in r['a'] else 'B'
# (1) per-game spike deaths, v4c and v3, threat bots + v3 (160 games each)
for fn, tag in (('b_v4c.jsonl', 'v4c/'), ('b_v3.jsonl', 'v3/')):
    per = [r['metrics'][side(r, tag)]['spike_deaths'] for r in rows(fn)]
    print(fn, 'games', len(per), 'spike deaths sum', sum(per), 'max/game', max(per), 'games >3', sum(x > 3 for x in per))
# (2) v3 vs threat bots on the T6 spec (8 combat maps x 2 seats x seeds 1-2)
lost = []; mines = 0; n_es = 0; n_sm = 0
for r in rows('b_v3.jsonl'):
    s = side(r, 'v3/')
    opp = r['b'] if s == 'A' else r['a']
    if 'early_sentinel' in opp:
        n_es += 1
        if r['res']['winner'] != s and r['res']['win_condition'] == 'core_destroyed':
            lost.append((r['map'], s, r['seed'], r['res']['turns']))
    if opp.endswith('/spike_mine.py'):
        n_sm += 1; mines += r['metrics'][s]['mine_deaths']
print('v3 vs early_sentinel games', n_es, 'cores lost', lost)
print('v3 vs spike_mine games', n_sm, 'builders killed by mines', mines)
# (3) v3 on oresund in eco_top5 / eco_mid4 (server, pinned opponents)
ours = '58d68446-8985-42f0-bf52-362e697f0fbb'
for l in open(os.path.join(R, 'ops/challenges.jsonl')):
    c = json.loads(l)
    if c['set'] not in ('eco_top5', 'eco_mid4'):
        continue
    p = os.path.join(R, 'ops/cache/match_info', c['match_id'] + '.json')
    if not os.path.exists(p):
        print(c['set'], c['team'], c['match_id'][:8], 'no cache'); continue
    d = json.load(open(p))
    res = [('W' if g['winnerId'] == ours else 'L') for g in d['games'] if g['mapName'] == 'oresund']
    print(c['set'], c['team'], c['match_id'][:8], 'oresund', res)
