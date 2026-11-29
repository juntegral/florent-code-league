"""k2dead: first spike cuts <= r150 (60 non-oresund games, our side) split by what died first: the cutting spike while the cut
harvester stood (the K2 cases of reconn13b), the harvester before the spike (K2 would see the lost tiles empty and spike-free once
the spike dies, but the chain feeds nothing: the tiles' upstream harvester is gone), or the spike never died. Games per class.
  python3 -I experiments/2026-11-27-arg13-review/k2dead.py > experiments/2026-11-27-arg13-review/k2dead_log.txt"""
import gzip, json, os
HERE = os.path.dirname(os.path.abspath(__file__))
CNT = os.path.join(HERE, "..", "2026-11-27-arg13-count")
CUT = os.path.join(HERE, "..", "2026-11-27-cut-count")
print("$ python3 -I experiments/2026-11-27-arg13-review/k2dead.py > experiments/2026-11-27-arg13-review/k2dead_log.txt\n")
g13 = {g["gid"]: g for g in (json.loads(l) for l in gzip.open(os.path.join(CNT, "rows13.jsonl.gz"), "rt"))}
cls = {"spike died, harvester stood": [], "harvester died first, spike died later": [], "spike never died": []}
for l in gzip.open(os.path.join(CUT, "rows_ours.jsonl.gz"), "rt"):
    r = json.loads(l)
    if not r["is_us"] or r["map"] == "oresund":
        continue
    sp = {s["id"]: s for s in g13[r["gid"]]["spikes"]}
    for h in r["res"]["harv"]:
        if not h["cuts"]:
            continue
        cu = h["cuts"][0]
        if cu.get("cause") != "spike" or cu["r"] > 150 or not cu.get("spike"):
            continue
        s = sp[cu["spike"]["id"]]
        if s["died"] is None:
            k = "spike never died"
        elif s["died"] <= h["r_last"]:
            k = "spike died, harvester stood"
        else:
            k = "harvester died first, spike died later"
        cls[k].append(r["gid"])
for k, v in cls.items():
    print("%-40s cases %3d  games %2d" % (k, len(v), len(set(v))))
