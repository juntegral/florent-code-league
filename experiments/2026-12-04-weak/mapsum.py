"""mapsum.py allgames.jsonl : ladder window (40 matches) win rate per map, burst-map set vs others, per seat, per opponent rating."""
import json, sys
from collections import defaultdict
T5 = {'tjorn', 'lofoten', 'aland', 'fano', 'samso', 'hallands', 'dovre'}   # maps of the top-5 bursts
G = [json.loads(l) for l in open(sys.argv[1])]
by = defaultdict(lambda: [0, 0])
for g in G:
    by[g['map']][0] += g['win']; by[g['map']][1] += 1
for k, (w, n) in sorted(by.items(), key=lambda x: x[1][0] / x[1][1]):
    print('%-11s %s %2d/%2d %3.0f%%' % (k, 'burst' if k in T5 else 'other', w, n, 100 * w / n))
def wr(s): return '%d/%d' % (sum(g['win'] for g in s), len(s))
print('burst maps', wr([g for g in G if g['map'] in T5]), '| other maps', wr([g for g in G if g['map'] not in T5]))
print('seat A', wr([g for g in G if g['seat'] == 'A']), '| seat B', wr([g for g in G if g['seat'] == 'B']))
LOSS = {'Coreflood', 'jazz 2', 'Pantheon', 'O(1)', 'Leviathan', 'TF'}
s = [g for g in G if g['opp'] in LOSS]
print('vs these 6 teams: seat A', wr([g for g in s if g['seat'] == 'A']), '| seat B', wr([g for g in s if g['seat'] == 'B']))
for lab, f in (('opp rated above us (2634)', lambda g: g['orat'] > 2634), ('opp rated at/below us', lambda g: g['orat'] <= 2634)):
    t = [g for g in G if g['orat'] and f(g)]
    print(lab, 'burst', wr([g for g in t if g['map'] in T5]), 'other', wr([g for g in t if g['map'] not in T5]))
