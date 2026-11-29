#!/usr/bin/env python3
"""arg12 count, part K (committed rows only): the top teams' offensive spikes against us (group a, O sides, not oresund) and against each
other (group b), split by what stood on the spike's 8 neighbours at b-1 (ring_en): with an enemy harvester vs belts only. Per split: share,
kills per spike by kind (kills list: buildings that died of a spike strike with this spike the first-placed live spike beside them),
harvester killed, the spike's distance to the defender's core (d_core, Chebyshev at b-1) and the spike's life (died - b).
Usage: python3 -I experiments/2026-11-27-arg12-count/offkind.py > experiments/2026-11-27-arg12-count/offkind_log.txt"""
import gzip, json, os, statistics as st
HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(os.path.dirname(HERE), "2026-11-26-topteam-count")
rows = []
for fn in ("rows_a.jsonl.gz", "rows_b.jsonl.gz"):
    with gzip.open(os.path.join(D, fn), "rt") as f:
        rows += [json.loads(l) for l in f]
print("$ python3 -I experiments/2026-11-27-arg12-count/offkind.py")
for name, sel in (("O (top vs us)", lambda r: r["group"] == "a" and not r["is_us"]), ("T (top vs top)", lambda r: r["group"] == "b")):
    offs = [s for r in rows if sel(r) and r["map"] != "oresund" for s in r["spikes"] if s["contact_at_birth"]]
    for lab, f in (("harvester beside", lambda s: s["ring_en"].get("harvester", 0) > 0),
                   ("belts only", lambda s: s["ring_en"].get("harvester", 0) == 0)):
        xs = [s for s in offs if f(s)]
        if not xs:
            continue
        kh = st.mean(sum(1 for k in s["kills"] if k[0] == "harvester") for s in xs)
        kb = st.mean(sum(1 for k in s["kills"] if k[0] in ("conveyor", "splitter")) for s in xs)
        anyh = sum(1 for s in xs if any(k[0] == "harvester" for k in s["kills"]))
        life = [s["died"] - s["b"] for s in xs if s["died"] is not None]
        nb = st.mean(s["ring_en"].get("conveyor", 0) + s["ring_en"].get("splitter", 0) for s in xs)
        print("%-15s | %-16s | %d (%d%%) | belts beside at b-1 %.2f | kills/spike harvester %.2f belt %.2f | killed >=1 harvester %d%% | "
              "d_core median %s | life median %s (died %d%%)" % (
                  name, lab, len(xs), round(100.0 * len(xs) / len(offs)), nb, kh, kb, round(100.0 * anyh / len(xs)),
                  st.median([s["d_core"] for s in xs if s["d_core"] is not None]), st.median(life) if life else None,
                  round(100.0 * len(life) / len(xs))))
