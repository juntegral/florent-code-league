"""k1perwin: pre2-blocked first spike cuts <= r150 per opponent and per window (v20 holdn = the (ㄱ) window of 7.2; pkg2), lay delay
L = 0 and 8, games with >= 1 block. Rows: k1review_rows.jsonl.gz (this folder) and the cut count rows; arm from rows13.jsonl.gz.
  python3 -I experiments/2026-11-27-arg13-review/k1perwin.py > experiments/2026-11-27-arg13-review/k1perwin_log.txt"""
import gzip, json, os
HERE = os.path.dirname(os.path.abspath(__file__))
CNT = os.path.join(HERE, "..", "2026-11-27-arg13-count")
CUT = os.path.join(HERE, "..", "2026-11-27-cut-count")
OPP = ["EMPEROR", "Pantheon", "Torsko", "Cookie", "Erebus"]
print("$ python3 -I experiments/2026-11-27-arg13-review/k1perwin.py > experiments/2026-11-27-arg13-review/k1perwin_log.txt\n")
arm = {json.loads(l)["gid"]: json.loads(l)["arm"] for l in gzip.open(os.path.join(CNT, "rows13.jsonl.gz"), "rt")}
rows = {json.loads(l)["gid"]: json.loads(l) for l in gzip.open(os.path.join(HERE, "k1review_rows.jsonl.gz"), "rt")}
cut = {}
for l in gzip.open(os.path.join(CUT, "rows_ours.jsonl.gz"), "rt"):
    r = json.loads(l)
    if r["is_us"] and r["map"] != "oresund":
        cut[r["gid"]] = r
print("| window | L | " + " | ".join(OPP) + " | all |")
print("|---|---|" + "---|" * 6)
for w in ("holdn", "pkg2"):
    for L in (0, 8):
        cells = []
        tot = [0, 0]
        for o in OPP:
            nb = ng = 0
            for gid, r in cut.items():
                if arm[gid] != w or not rows[gid]["team"].startswith(o):
                    continue
                first2 = {tuple(m["t"]): m["r0"] for m in rows[gid]["mines"]}
                k = 0
                for h in r["res"]["harv"]:
                    if not h["cuts"]:
                        continue
                    cu = h["cuts"][0]
                    if cu.get("cause") != "spike" or cu["r"] > 150 or not cu.get("spike"):
                        continue
                    r0 = first2.get((cu["spike"]["x"], cu["spike"]["y"]))
                    if r0 is not None and r0 <= 150 and r0 + L <= cu["spike"]["born"] - 1:
                        k += 1
                nb += k
                ng += k > 0
            tot[0] += nb
            tot[1] += ng
            cells.append("%d cuts / %d games" % (nb, ng))
        print("| %s | %d | %s | %d / %d |" % (w, L, " | ".join(cells), tot[0], tot[1]))
