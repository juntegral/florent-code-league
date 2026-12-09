import json, sys, collections, os
root = sys.argv[1]
tot = collections.Counter()
files = collections.defaultdict(int)
for dp, dn, fn in os.walk(root):
    if "/.claude/" in dp: continue
    for f in fn:
        if not f.endswith(".jsonl"): continue
        p = os.path.join(dp, f)
        try:
            for line in open(p, encoding="utf-8"):
                try: r = json.loads(line)
                except Exception: continue
                if isinstance(r, dict) and all(k in r for k in ("opp", "map", "seat", "seed", "us_w")):
                    o = str(r["opp"])
                    kind = "pup" if o.startswith("pup") else o
                    tot[kind] += 1
                    if not o.startswith("pup"): files[p] += 1
        except Exception: pass
print(tot.most_common(30))
for p, n in sorted(files.items(), key=lambda kv: -kv[1])[:15]:
    print(n, p.split("experiments/")[1])
