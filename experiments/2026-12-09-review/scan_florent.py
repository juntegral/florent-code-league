# Scan Florent local result files: rows with map, seed, seat, winner. Report counts, distinct maps/seeds.
import json, os, sys, collections
root = sys.argv[1]
out = []
for dp, dn, fn in os.walk(root):
    if "/.claude/" in dp or "/.git" in dp:
        continue
    for f in fn:
        if not f.endswith(".jsonl"):
            continue
        p = os.path.join(dp, f)
        try:
            rows = []
            with open(p, encoding="utf-8") as fh:
                for i, line in enumerate(fh):
                    if i > 20000: break
                    try: rows.append(json.loads(line))
                    except Exception: pass
        except Exception:
            continue
        rr = [r for r in rows if isinstance(r, dict) and "map" in r and "seed" in r and ("us_w" in r or "won" in r or "winner" in r)]
        if len(rr) < 100:
            continue
        maps = {str(r["map"]) for r in rr}
        seeds = {str(r["seed"]) for r in rr}
        us = collections.Counter(str(r.get("us")) for r in rr)
        opp = collections.Counter(str(r.get("opp")) for r in rr)
        out.append((len(rr), p, len(maps), len(seeds), dict(us.most_common(4)), len(opp)))
for o in sorted(out, reverse=True)[:25]:
    print(o)
