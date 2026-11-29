"""count the 12.1 rule-1 tickets in ops/challenges.jsonl (read-only) and check their match ids against the 70-game selection sample files."""
import json, gzip, glob, os
rows = [json.loads(l) for l in open('ops/challenges.jsonl')]
pins = ['8b5932b1', '0bf8b248', 'bd5df261', 'de8e7efa', '9810ba35']
q = [r for r in rows if r.get('purpose') == 'dissect' and r.get('outcome') == 'sent' and r.get('our_version_at_send') == 20
     and r.get('t', '') >= '2026-11-27T16:00' and r.get('team_id', '')[:8] in pins]
print('tickets', len(q))
for r in q:
    print(r['t'], r['team_id'][:8], r.get('team'), 'maps', len(r['maps']), 'oresund' in r['maps'], str(r['match_id'])[:8] if r.get('match_id') else None)
ids = set()
for r in q:
    m = r.get('match_id'); ids.update(m if isinstance(m, list) else [m])
ids.discard(None)
print('ids', len(ids))
hit = 0
for f in glob.glob('experiments/2026-11-27-arg1[23]*/*') + glob.glob('experiments/2026-11-27-cut-count/*'):
    if os.path.isdir(f): continue
    try: s = gzip.open(f, 'rt').read() if f.endswith('.gz') else open(f, errors='ignore').read()
    except Exception: continue
    for i in ids:
        if i in s: hit += 1; print('HIT', f, i[:8])
print('hits', hit)
