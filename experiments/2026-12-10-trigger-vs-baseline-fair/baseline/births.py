"""Births/deaths of entities per team and kind in round buckets: python3 -I out/births.py out/dec/X.json [bucket=100]"""
import json, sys, collections
d = json.load(open(sys.argv[1])); B = int(sys.argv[2]) if len(sys.argv) > 2 else 100
c = collections.Counter()
for e in d["lifetimes"]:
    if e["kind"] == "core": continue
    c[(e["team"], e["kind"], "born", e["born"] // B * B)] += 1
    if e["died"] is not None: c[(e["team"], e["kind"], "died", e["died"] // B * B)] += 1
for t in ("A", "B"):
    kinds = sorted({k[1] for k in c if k[0] == t})
    for k in kinds:
        for w in ("born", "died"):
            row = {b: c[(t, k, w, b)] for b in range(0, 1000, B) if c[(t, k, w, b)]}
            if row: print(t, k, w, row)
