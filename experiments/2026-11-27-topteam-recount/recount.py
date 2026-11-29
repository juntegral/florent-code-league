"""Main-session recount of the offensive-spike headline numbers of experiments/2026-11-26-topteam-count (README table A and
the opportunity line), straight from rows_a/rows_b with a separate script (not tables.py / extra.py). Counts only.
OFF = spike with contact_at_birth (an enemy harvester/conveyor/splitter already standing on its 8 neighbours at b-1),
the README's definition. "other maps" = not oresund.
python3 -I experiments/2026-11-27-topteam-recount/recount.py > experiments/2026-11-27-topteam-recount/recount_log.txt"""
import gzip, json, os, statistics
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "2026-11-26-topteam-count")
rows = []
for fn in ("rows_a.jsonl.gz", "rows_b.jsonl.gz"):
    with gzip.open(os.path.join(D, fn), "rt") as f:
        rows += [json.loads(l) for l in f]
S = {"U": [], "U20": [], "O": [], "T": []}
for r in rows:
    if r["group"] == "a":
        S["U" if r["is_us"] else "O"].append(r)
        if r["is_us"] and (r.get("version") or 0) >= 20:
            S["U20"].append(r)
    else:
        S["T"].append(r)
print("sides:", {k: len(v) for k, v in S.items()})
for k, v in S.items():
    oth = [r for r in v if r["map"] != "oresund"]
    def frac(rs, R):
        return sum(1 for r in rs if any(s["contact_at_birth"] and s["b"] <= R for s in r["spikes"])) / max(1, len(rs))
    per150 = statistics.mean([sum(1 for s in r["spikes"] if s["contact_at_birth"] and s["b"] <= 150) for r in v])
    perend = statistics.mean([sum(1 for s in r["spikes"] if s["contact_at_birth"]) for r in v])
    firsts = [min(s["b"] for s in r["spikes"] if s["contact_at_birth"]) for r in v if any(s["contact_at_birth"] for s in r["spikes"])]
    ore = [r for r in v if r["map"] == "oresund"]
    print("%-3s other maps n=%d  >=1 OFF by r100 %.0f%%  r150 %.0f%%  r300 %.0f%% | per side <=r150 %.2f  end %.2f | first OFF median %s | oresund sides with OFF %d/%d"
          % (k, len(oth), 100 * frac(oth, 100), 100 * frac(oth, 150), 100 * frac(oth, 300), per150, perend,
             statistics.median(firsts) if firsts else None, sum(1 for r in ore if any(s["contact_at_birth"] for s in r["spikes"])), len(ore)))
    offs = [s for r in v for s in r["spikes"] if s["contact_at_birth"]]
    if offs:
        print("    OFF spikes %d  kills/OFF %.2f  any kill %.0f%%  placer distance to own core median %s" % (
            len(offs), statistics.mean(len(s["kills"]) for s in offs), 100 * sum(1 for s in offs if s["kills"]) / len(offs),
            statistics.median(s["d_own"] for s in offs if s["d_own"] is not None)))
# dcause on a side row = enemy buildings that side killed, by cause (README A7)
for k in ("U", "O", "T"):
    sp = sum(sum(1 for x in r["dcause"]["harvester"].get("spike", []) if x <= 150) for r in S[k])
    allc = sum(sum(1 for x in xs if x <= 150) for r in S[k] for c, xs in r["dcause"]["harvester"].items() if c != "self_removed")
    print("enemy harvesters killed by %s <=r150: spike %d of %d (%.0f%%)" % (k, sp, allc, 100 * sp / max(1, allc)))
