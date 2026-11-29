"""Main-session recount of the v28 verdict numbers from experiments/2026-11-27-arg12-material/cf28.json (counts only).
python3 -I experiments/2026-11-27-arg12-verdict/recount.py > experiments/2026-11-27-arg12-verdict/recount_log.txt"""
import json, collections
d = json.load(open("experiments/2026-11-27-arg12-material/cf28.json"))
print("rows", len(d), collections.Counter(r["part"] for r in d))
print("scene keys", sorted(d[0]["scene"].keys())); print("fid keys", sorted(d[0]["fid"].keys())); print("cost keys", sorted(d[0]["cost"].keys()) if d[0]["cost"] else None)
for part in ("C1", "C2"):
    sc = [r for r in d if r["part"] == part and r.get("scene") and r["scene"].get("b") is not None]
    def fid_ok(r): return bool(r["fid"].get("f1")) and bool(r["fid"].get("f2_ok"))
    out = [r for r in sc if not fid_ok(r)]
    ok = [r for r in sc if fid_ok(r)]
    hit = [r for r in ok if r["scene"].get("i") and r["scene"].get("ii")]
    teams = collections.Counter(r["team"] for r in hit)
    cost = [r for r in hit if r.get("cost")]
    cm = sum(1 for r in cost if r["cost"].get("cost_miss")); cm0 = sum(1 for r in cost if r["cost"].get("cost_miss_no_delay"))
    miss = collections.Counter(str(r["scene"].get("miss")) for r in ok if not (r["scene"].get("i") and r["scene"].get("ii")))
    print(part, "scenes", len(sc), "| fidelity out", len(out), "share %.3f" % (len(out) / max(1, len(sc))), "| fidelity-ok", len(ok), "hits", len(hit),
          "| hit opponents", len(teams), dict(teams), "| raids with cost", len(cost), "cost miss (lit)", cm, "no delay", cm0, "| non-hit labels", dict(miss))
