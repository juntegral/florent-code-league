"""h150shift: the K1 cost rule mirror at horizon r150 (rows13p.jsonl.gz: mines <= r150, scale term to r150) with blocked first cuts
<= r150 re-made D rounds later, per game, ALL and FIRST scope; and the game length N of the 60 games (rows13.jsonl.gz).
  python3 -I experiments/2026-11-27-arg13-review/h150shift.py > experiments/2026-11-27-arg13-review/h150shift_log.txt"""
import gzip, json, os, statistics as stt
HERE = os.path.dirname(os.path.abspath(__file__))
CNT = os.path.join(HERE, "..", "2026-11-27-arg13-count")
CUT = os.path.join(HERE, "..", "2026-11-27-cut-count")
print("$ python3 -I experiments/2026-11-27-arg13-review/h150shift.py > experiments/2026-11-27-arg13-review/h150shift_log.txt\n")
games = {json.loads(l)["gid"]: json.loads(l) for l in gzip.open(os.path.join(CNT, "rows13p.jsonl.gz"), "rt")}
cut = {}
for l in gzip.open(os.path.join(CUT, "rows_ours.jsonl.gz"), "rt"):
    r = json.loads(l)
    if r["is_us"] and r["map"] != "oresund":
        cut[r["gid"]] = r
H = 150
for scope in ("ALL", "FIRST"):
    for D in (None, 40, 20, 10):
        hit = miss = 0
        for gid, g in games.items():
            if g["map"] == "oresund":
                continue
            m = g["pol"]["pre2"]["mined"]
            bl = []
            for h in cut[gid]["res"]["harv"]:
                if not h["cuts"]:
                    continue
                cu = h["cuts"][0]
                if cu.get("cause") != "spike" or cu["r"] > H or not cu.get("spike"):
                    continue
                end = min(H, h["r_last"])
                conn = sum(max(0, min(b, end) - max(a, cu["r"]) + 1) for a, b in h["conn_iv"] if b >= cu["r"])
                sv = max(0, end - cu["r"] + 1 - conn)
                r0 = m.get("%d,%d" % (cu["spike"]["x"], cu["spike"]["y"]))
                if r0 is not None and r0 <= cu["spike"]["born"] - 1:
                    bl.append((cu["spike"]["born"], cu["spike"]["id"], sv))
            if not bl:
                continue
            if scope == "FIRST":
                s0 = min(bl)[1]
                bl = [b for b in bl if b[1] == s0]
            b = sum(2.5 * (sv if D is None else min(D, sv)) for _, _, sv in bl)
            if b <= 0:
                continue
            c = g["pol"]["pre2"]["ti"] + g["pol"]["pre2"]["scale_term"]
            hit += 1
            miss += b < c
        print("H=r150 %s D=%s: games with a block %d, cost misses %d (%d%%) -> %s" % (scope, "never" if D is None else D, hit, miss,
              round(100 * miss / hit), "pass" if 2 * miss <= hit else "FAIL"))
g13 = [json.loads(l) for l in gzip.open(os.path.join(CNT, "rows13.jsonl.gz"), "rt")]
N = [g["N"] for g in g13 if g["map"] != "oresund"]
q = stt.quantiles(N, n=4)
print("\ngame length N (last round), 60 non-oresund games: median %g (Q1 %g, Q3 %g), min %d, max %d; games ending <= r300: %d" % (
    stt.median(N), q[0], q[2], min(N), max(N), sum(1 for n in N if n <= 300)))
