"""Chronological (opp,map,seat) result signature (rounds,cond,W/L) with our version; a signature change at same our-version = opponent change; at our-version change = ours (or both).
Run: python3 -I experiments/2026-11-30-regression-check/signature_seq.py"""
import json, glob, os, sys, collections
SCR = os.environ.get('FLORENT_SCRATCH', '/tmp/claude-0/-home-user-florent-code-league/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent')
TOP = {'Merch Trader','Pantheon','Fable Maximus','EMPEROR Tung','Clankers','TF','O(1)','Erebus'}
MAPS = ('heimaey','hallands','inari','varanger','tjorn')
rows = [r for r in map(json.loads, open('ops/scoreboard_rows.jsonl')) if r.get('gid') and r.get('opp') in TOP and r.get('map') in MAPS and r.get('ver') and 46 <= r['ver'] <= 56 and r.get('seat')]
when = {}
for f in glob.glob('ops/cache/match_info/*.json'):
    m = json.load(open(f)).get('match') or {}; when[m.get('id')] = (m.get('completedAt') or '')[5:16]
seq = collections.defaultdict(list)
for r in rows: seq[(r['opp'], r['map'], r['seat'])].append((when.get(r['match_id'], ''), r['ver'], r['rounds'], r.get('cond'), 'W' if r['result'] == 1 else 'L'))
for k in sorted(seq):
    out = []; last = None
    for t, v, rn, c, w in sorted(seq[k]):
        sig = (rn, c, w)
        out.append('%s v%d %s%s' % (t[3:], v, '%d/%s/%s' % (rn, (c or '')[:6], w), ' *' if last and sig != last else '')); last = sig
    print('%s %s %s: ' % k + ' ; '.join(out))
