"""Tally of loss tags for server version 12 (bots/v13 SHIP3) losses completed from 2026-11-23, held-out rows and the confirm maps excluded."""
import json, collections
CONFIRM = {'lofoten', 'samso', 'inari'}  # the verdict maps (CLAUDE.md, decisions 2026-11-22 04:4x precedent): left out
rows = [json.loads(l) for l in open('ops/loss_tags.jsonl')]
w = [r for r in rows if str(r.get('completed_at', '')) >= '2026-11-23' and r.get('our_version') == 12
     and not str(r.get('holdout_rule', '')).startswith('b') and r.get('map') not in CONFIRM and r.get('status') != 'skipped_holdout']
print("losses", len(w), "statuses", collections.Counter(r.get('status') for r in w))
c = collections.Counter(); cm = collections.defaultdict(collections.Counter); first = collections.Counter()
for r in w:
    tags = [t['tag'] for t in (r.get('tags') or [])]
    if tags: first[tags[0]] += 1
    for t in set(tags): c[t] += 1; cm[r['map']][t] += 1
print("any-tag counts", c.most_common())
print("first-tag counts", first.most_common())
for m, cc in sorted(cm.items()): print(" ", m, dict(cc.most_common(4)))
print("opponents", collections.Counter(r['opponent']['team_name'] for r in w).most_common(10))
print("win conditions", collections.Counter(r.get('win_condition') for r in w))
