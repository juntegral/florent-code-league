"""Answer rate and latency of OUR seat to enemy turrets planted by our pieces, spikes and sentinels separately, from a
tempo_lag.py `local` jsonl (experiments/2026-12-02-tempo-lag/tempo_lag.py: a plant = an enemy spike within 2 of our
harvester/conveyor/splitter, or an enemy sentinel whose line crosses our core; answer = our spike within 1, our builder
hitting it, our turret shooting it, or its removal).
  python3 -I experiments/2026-12-02-tempo-lag/tempo_lag.py local OUT.jsonl RUN_DIR
  python3 -I experiments/2026-12-02-v16/answer.py OUT.jsonl [--opp v75]
Prints per kind: plants, answered %, median lag, share of lags > 10, and the same for "our builder within 3"."""
import json
import statistics
import sys

opp = sys.argv[sys.argv.index("--opp") + 1] if "--opp" in sys.argv else None
rows = {}
for line in open(sys.argv[1]):
    g = json.loads(line)
    if opp and g["opp"] != opp:
        continue
    for p in g["sides"][g["us"]].get("plant", []):
        for key in (p["kind"], p["kind"] + " (builder<=3)"):
            if key.endswith(")") and not (p.get("ddef") is not None and p["ddef"] <= 3):
                continue
            rows.setdefault(key, []).append(p["lag"])
for k in sorted(rows):
    v = rows[k]
    a = [x for x in v if x is not None]
    print("%-24s n=%4d answered %3.0f%%  median lag %5s  lag>10 %3.0f%% of answered" % (
        k, len(v), 100.0 * len(a) / len(v), statistics.median(a) if a else "-",
        100.0 * sum(1 for x in a if x > 10) / len(a) if a else 0))
