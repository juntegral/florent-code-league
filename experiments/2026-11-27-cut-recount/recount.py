"""Main-session recount of the headline chain-cut numbers of experiments/2026-11-27-cut-count (Q1, Q2) from rows_ours.jsonl.gz,
without tables.py. Counts only. python3 -I experiments/2026-11-27-cut-recount/recount.py > experiments/2026-11-27-cut-recount/recount_log.txt"""
import gzip, json, os, statistics, collections
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "2026-11-27-cut-count")
rows = [json.loads(l) for l in gzip.open(os.path.join(D, "rows_ours.jsonl.gz"), "rt")]
us = [r for r in rows if r["is_us"] and r["map"] != "oresund"]
print("our sides (non-oresund):", len(us))
H = [h for r in us for h in r["res"]["harv"]]
conn150 = [h for h in H if h.get("first_conn") is not None and h["first_conn"] <= 150]
print("Ti harvesters:", len(H), "connected at some round <= r150:", len(conn150))
print("cut entry keys:", sorted(conn150[0]["cuts"][0].keys()) if any(h["cuts"] for h in conn150) else None)
first = [h["cuts"][0] for h in conn150 if h["cuts"]]
f150 = [c for c in first if c.get("r", c.get("round", 10**9)) <= 150]
print("first cuts all / <=r150:", len(first), len(f150))
cause = collections.Counter(c.get("cause") for c in f150)
print("cause <=r150:", dict(cause))
for k in ("core_d", "bld_core_d", "d_core"):
    v = [c[k] for c in f150 if c.get(k) is not None]
    if v:
        print("cut building %s median %s, share <=4 %.0f%%" % (k, statistics.median(v), 100 * sum(1 for x in v if x <= 4) / len(v)))
sp = [c for c in f150 if c.get("cause") == "spike" and isinstance(c.get("spike"), dict)]
print("spike first cuts with spike info:", len(sp), "spike keys:", sorted(sp[0]["spike"].keys()) if sp else None)
def share(pred):
    return sum(1 for c in sp if pred(c["spike"])) 
for k in ("seen_before_any", "seen_before_bot", "seen_at_place_any"):
    if sp and k in sp[0]["spike"]:
        print(k, share(lambda s: bool(s.get(k))), "/", len(sp))
dc = [c["spike"].get("d_core") for c in sp if c["spike"].get("d_core") is not None]
if dc:
    print("spike core_d median %s, <=4: %d/%d" % (statistics.median(dc), sum(1 for x in dc if x <= 4), len(dc)))
lag = [c["spike"].get("spike_to_cut") for c in sp]
print("placement->cut rounds:", collections.Counter(lag).most_common(3))
