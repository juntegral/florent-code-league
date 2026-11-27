"""reconn13: after a first spike cut <= r150, did the cutting spike die while the harvester still stood cut, and did we reconnect
after that? From rows13.jsonl.gz (spike death) and the cut count rows. No replay opened.
  python3 -I experiments/2026-11-27-arg13-count/reconn13.py > experiments/2026-11-27-arg13-count/reconn13.md"""
import gzip, json, os, statistics as stt
HERE = os.path.dirname(os.path.abspath(__file__))
CUT = os.path.join(HERE, "..", "2026-11-27-cut-count")
OPP = ["EMPEROR Tung", "Pantheon", "Torsko", "Cookie SE", "Erebus"]
short = lambda t: next((o for o in OPP if t.startswith(o.split()[0])), t)
g13 = {g["gid"]: g for g in (json.loads(l) for l in gzip.open(os.path.join(HERE, "rows13.jsonl.gz"), "rt"))}
cut = [json.loads(l) for l in gzip.open(os.path.join(CUT, "rows_ours.jsonl.gz"), "rt")]
cut = [r for r in cut if r["is_us"] and r["map"] != "oresund"]
rows = []
for r in cut:
    sp = {s["id"]: s for s in g13[r["gid"]]["spikes"]}
    for h in r["res"]["harv"]:
        if not h["cuts"]:
            continue
        cu = h["cuts"][0]
        if cu.get("cause") != "spike" or cu["r"] > 150 or not cu.get("spike"):
            continue
        s = sp[cu["spike"]["id"]]
        sd = s["died"]
        rc = cu.get("reconn_r")
        hl = h["r_last"]
        died_h = h["died"] is not None
        k = "spike_alive_until_h_end" if (sd is None or sd > hl) else "spike_died_while_h_stood"
        rows.append(dict(opp=short(r["team"]), sd=sd, rc=rc, hl=hl, k=k, cut=cu["r"], died_h=died_h,
                         after=(rc - sd) if (rc is not None and sd is not None) else None, rc_before_sd=(rc is not None and (sd is None or rc < sd))))
print("$ python3 -I experiments/2026-11-27-arg13-count/reconn13.py > experiments/2026-11-27-arg13-count/reconn13.md\n")
print("first spike cuts <= r150 (harvester units):", len(rows))
for o in OPP + [None]:
    v = [x for x in rows if o is None or x["opp"] == o]
    a = [x for x in v if x["k"] == "spike_died_while_h_stood"]
    rr = [x for x in a if x["rc"] is not None and x["rc"] >= x["sd"]]
    gap = [x["hl"] - x["sd"] for x in a]
    print("%-13s cuts %3d | cutting spike died while the harvester stood: %3d (harvester stood after it, median %s rounds) | reconnected after the spike died: %d (median %s rounds after) | reconnected before the spike died: %d" % (
        o or "all", len(v), len(a), stt.median(gap) if gap else "-", len(rr), stt.median([x["after"] for x in rr]) if rr else "-",
        sum(1 for x in v if x["rc_before_sd"])))
