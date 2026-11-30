"""W-L tallies: bucket x seat, seat-balanced rate, TF split at TF-change time (2026-11-29T22:05..22:58 UTC). python3 -I experiments/2026-11-30-regression-check/tally.py"""
import json, glob, collections
TOP = {'Merch Trader','Pantheon','Fable Maximus','EMPEROR Tung','Clankers','TF','O(1)','Erebus'}
when = {}
for f in glob.glob('ops/cache/match_info/*.json'):
    m = json.load(open(f)).get('match') or {}; when[m.get('id')] = (m.get('completedAt') or '')[5:16]
t = [r for r in map(json.loads, open('ops/scoreboard_rows.jsonl')) if r.get('gid') and r.get('opp') in TOP and r.get('ver') and r.get('seat') and 46 <= r['ver'] <= 55]
bk = lambda v: 'v46-49' if v <= 49 else 'v50-55'
def tab(f, sel=lambda r: True):
    c = collections.defaultdict(lambda: [0, 0])
    for r in t:
        if sel(r): k = f(r); c[k][0] += r['result'] == 1.0; c[k][1] += 1
    return {k: '%d-%d' % (v[0], v[1] - v[0]) for k, v in sorted(c.items())}
print('bucket', tab(lambda r: bk(r['ver'])))
print('bucket x seat', tab(lambda r: (bk(r['ver']), r['seat'])))
print('seat-B share', {b: round(sum(1 for r in t if bk(r['ver']) == b and r['seat'] == 'B') / sum(1 for r in t if bk(r['ver']) == b), 2) for b in ('v46-49', 'v50-55')})
print('opp x bucket', tab(lambda r: (r['opp'], bk(r['ver']))))
new = lambda r: when.get(r['match_id'], '') >= '11-29T22:58'
print('TF five maps, TF old (<=22:05) vs new (>=22:58):')
M = ('heimaey','hallands','inari','varanger','tjorn')
print(tab(lambda r: (r['map'], 'newTF' if new(r) else 'oldTF', bk(r['ver'])), lambda r: r['opp'] == 'TF' and r['map'] in M))
print('five maps all top, by map x bucket', tab(lambda r: (r['map'], bk(r['ver'])), lambda r: r['map'] in M))
print('five maps excl TF', tab(lambda r: (r['map'], bk(r['ver'])), lambda r: r['map'] in M and r['opp'] != 'TF'))
print('all top excl TF, by bucket', tab(lambda r: bk(r['ver']), lambda r: r['opp'] != 'TF'))
print('TF new-only by bucket', tab(lambda r: bk(r['ver']), lambda r: r['opp'] == 'TF' and new(r)))
