#!/usr/bin/env python3
"""Count tags per tagged loss in ops/loss_tags.jsonl and gap-ledger states. Usage: python3 -I tagcount.py REPO_ROOT"""
import json, sys, collections, os
root = sys.argv[1]
st = collections.Counter(); n = collections.Counter(); tags = collections.Counter()
for l in open(os.path.join(root, "ops/loss_tags.jsonl")):
    d = json.loads(l); st[d.get("status") or d.get("skipped")] += 1
    if d.get("status") != "ok":
        continue
    names = [x if isinstance(x, str) else x.get("tag") for x in (d.get("tags") or [])]
    n[len(names)] += 1
    for t in names: tags[t] += 1
print("lines", sum(st.values()), dict(st))
print("tags per tagged game", sorted(n.items()))
print("tag counts", tags.most_common())
g = [json.loads(l) for l in open(os.path.join(root, "ops/gaps.jsonl"))]
print("gaps", len(g), dict(collections.Counter(x.get("status") for x in g)), dict(collections.Counter(x.get("principle") for x in g)))
