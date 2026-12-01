"""shiftmirror13: the K1 cost rule (per game, horizon r300) on a mechanism that does NOT work: every pre2-blocked first cut is
replaced by a cut D rounds later (the attacker shifts to a neighbouring tile), so the saved connected rounds are min(D, saved).
Uses rows13p_h300.jsonl.gz and the cut count rows. Benefit/cost as in tables13p.py section 3.
  python3 -I experiments/2026-11-27-arg13-count/shiftmirror13.py > experiments/2026-11-27-arg13-count/shiftmirror13.md"""
import gzip, json, os
HERE = os.path.dirname(os.path.abspath(__file__))
CUT = os.path.join(HERE, "..", "2026-11-27-cut-count")
H = 300
games = {json.loads(l)["gid"]: json.loads(l) for l in gzip.open(os.path.join(HERE, "rows13p_h300.jsonl.gz"), "rt")}
first = {}
for l in gzip.open(os.path.join(CUT, "rows_ours.jsonl.gz"), "rt"):
    r = json.loads(l)
    if not r["is_us"] or r["map"] == "oresund":
        continue
    for h in r["res"]["harv"]:
        if not h["cuts"]:
            continue
        cu = h["cuts"][0]
        if cu.get("cause") != "spike" or cu["r"] > H or not cu.get("spike"):
            continue
        end = min(H, h["r_last"])
        conn = sum(max(0, min(b, end) - max(a, cu["r"]) + 1) for a, b in h["conn_iv"] if b >= cu["r"])
        first.setdefault(r["gid"], []).append((cu["spike"]["x"], cu["spike"]["y"], cu["spike"]["born"], max(0, end - cu["r"] + 1 - conn)))
print("$ python3 -I experiments/2026-11-27-arg13-count/shiftmirror13.py > experiments/2026-11-27-arg13-count/shiftmirror13.md\n")
for D in (None, 40, 20, 10, 5):
    hit = miss = 0
    for gid, g in games.items():
        if g["map"] == "oresund":
            continue
        m = g["pol"]["pre2"]["mined"]
        b = 0
        for x, y, rp, sv in first.get(gid, []):
            r0 = m.get("%d,%d" % (x, y))
            if r0 is not None and r0 <= rp - 1:
                b += 2.5 * (sv if D is None else min(D, sv))
        if b > 0:
            c = g["pol"]["pre2"]["ti"] + g["pol"]["pre2"]["scale_term"]
            hit += 1
            miss += b < c
    print("pre2, H=r300, blocked cut re-made %s rounds later: games with a blocked cut %d, cost misses %d (%d%%) -> %s" % (
        "never" if D is None else D, hit, miss, round(100 * miss / hit), "pass" if miss * 2 <= hit else "FAIL"))
