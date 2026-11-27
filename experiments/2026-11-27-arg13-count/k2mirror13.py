"""k2mirror13: the base's own reconnections (first spike cut <= r150, cut count rows): how long the reconnected harvester stayed
connected before the next cut, its end, or r300, and whether the reconnection came after the cutting spike died (rows13). The
mirror of the K2 cost rule: a relink costs about 3 conveyors (cut count: 3 removed path tiles median).
  python3 -I experiments/2026-11-27-arg13-count/k2mirror13.py > experiments/2026-11-27-arg13-count/k2mirror13.md"""
import gzip, json, os, statistics as stt
HERE = os.path.dirname(os.path.abspath(__file__))
CUT = os.path.join(HERE, "..", "2026-11-27-cut-count")
g13 = {g["gid"]: g for g in (json.loads(l) for l in gzip.open(os.path.join(HERE, "rows13.jsonl.gz"), "rt"))}
rows = []
for l in gzip.open(os.path.join(CUT, "rows_ours.jsonl.gz"), "rt"):
    r = json.loads(l)
    if not r["is_us"] or r["map"] == "oresund":
        continue
    sp = {s["id"]: s for s in g13[r["gid"]]["spikes"]}
    for h in r["res"]["harv"]:
        if not h["cuts"]:
            continue
        cu = h["cuts"][0]
        if cu.get("cause") != "spike" or cu["r"] > 150 or not cu.get("spike") or cu.get("reconn_r") is None:
            continue
        rc = cu["reconn_r"]
        nxt = h["cuts"][1]["r"] if len(h["cuts"]) > 1 else None
        end = min(x for x in (nxt, h["r_last"] + 1, 301) if x is not None)
        sd = sp[cu["spike"]["id"]]["died"]
        rows.append({"held": end - rc, "recut": nxt is not None and nxt <= 300, "after_sd": sd is not None and sd <= rc, "n_new": (cu.get("reconn") or {}).get("n_new")})
print("$ python3 -I experiments/2026-11-27-arg13-count/k2mirror13.py > experiments/2026-11-27-arg13-count/k2mirror13.md\n")
print("base reconnections after a first spike cut <= r150:", len(rows))
print("  connected rounds after the reconnection (to the next cut, the harvester's end or r300): median", stt.median([x["held"] for x in rows]), "all", sorted(x["held"] for x in rows))
print("  re-cut by r300:", sum(x["recut"] for x in rows), "| reconnection came after the cutting spike died:", sum(x["after_sd"] for x in rows))
print("  new path tiles laid, median:", stt.median([x["n_new"] for x in rows if x["n_new"] is not None]))
print("  break-even at 2.5 Ti a round against ~3 conveyors x 3 x scale 2.2 (~20 Ti) + scale term (~3 Ti): 9-10 connected rounds; reconnections holding >= 10:",
      sum(1 for x in rows if x["held"] >= 10))
