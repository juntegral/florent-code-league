"""Per-team medians of the mechanism metrics in sides.jsonl (extract.py output).
Usage: python3 -I experiments/2026-11-29-top7-study/summarize.py [sides.jsonl]
Groups: <team> vsTop (other top-7 team), <team> vsUs, and us (our side in games vs top-7)."""
import collections
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "sides.jsonl")
rows = [json.loads(l) for l in open(path)]


def med(L):
    L = [x for x in L if x is not None]
    return statistics.median(L) if L else None


def fmt(v):
    if v is None:
        return "-"
    if isinstance(v, float):
        return "%.1f" % v if abs(v) < 100 else "%d" % v
    return str(v)


def get(r, path):
    v = r
    for k in path.split("."):
        if v is None:
            return None
        v = v.get(k) if isinstance(v, dict) else None
    return v


groups = collections.defaultdict(list)
for r in rows:
    if r["team"] == "us":
        groups["us vs " + r["opp"]].append(r)
        groups["us (all)"].append(r)
    else:
        groups[r["team"] + (" vsUs" if r["opp"] == "us" else " vsTop")].append(r)
        groups[r["team"] + " (all)"].append(r)

COLS = [
    ("win%", lambda L: 100.0 * sum(r["won"] for r in L) / len(L)),
    ("kill%", lambda L: 100.0 * sum(r["won"] and r["cond"] == "core_destroyed" for r in L) / len(L)),
    ("bot25", lambda L: med([get(r, "bots_at.25") for r in L])),
    ("bot100", lambda L: med([get(r, "bots_at.100") for r in L])),
    ("bot200", lambda L: med([get(r, "bots_at.200") for r in L])),
    ("fTiH", lambda L: med([r["first_ti_harv_r"] for r in L])),
    ("fVH", lambda L: med([r["first_v_harv_r"] for r in L])),
    ("noV%", lambda L: 100.0 * sum(r["first_v_harv_r"] is None for r in L) / len(L)),
    ("cTi50", lambda L: med([get(r, "flow.50.conn_ti") for r in L])),
    ("cTi100", lambda L: med([get(r, "flow.100.conn_ti") for r in L])),
    ("cTi200", lambda L: med([get(r, "flow.200.conn_ti") for r in L])),
    ("Ti100", lambda L: med([get(r, "ti_coll_at.100") for r in L])),
    ("Ti200", lambda L: med([get(r, "ti_coll_at.200") for r in L])),
    ("Ti400", lambda L: med([get(r, "ti_coll_at.400") for r in L])),
    ("TiEnd", lambda L: med([r["ti_coll_end"] for r in L])),
    ("bank100", lambda L: med([get(r, "ti_bank_at.100") for r in L])),
    ("bank200", lambda L: med([get(r, "ti_bank_at.200") for r in L])),
    ("HbLt", lambda L: med([r["ti_harv_built"] for r in L])),
    ("Hlost", lambda L: med([r["ti_harv_lost"] for r in L])),
    ("drops", lambda L: med([r["conn_drops_400"] for r in L])),
    ("spk", lambda L: med([r["spikes_built"] for r in L])),
    ("spk200", lambda L: med([get(r, "spikes_by.200") for r in L])),
    ("spk1st", lambda L: med([r["spike_first_r"] for r in L])),
    ("sen", lambda L: med([get(r, "sentinel.n") for r in L])),
    ("sen1st", lambda L: med([get(r, "sentinel.first_r") for r in L])),
    ("gun", lambda L: med([get(r, "gunner.n") for r in L])),
    ("lau", lambda L: med([get(r, "launcher.n") for r in L])),
    ("mine", lambda L: med([r["mines"] for r in L])),
    ("bar", lambda L: med([r["barriers"] for r in L])),
    ("volt", lambda L: med([r["volt_coll_end"] for r in L])),
    ("raid1st", lambda L: med([r["first_bot_enemy_half_r"] for r in L])),
    ("kBelt150", lambda L: med([sum(v for k, v in (r["kills150"] or {}).items() if k.endswith("belt")) for r in L])),
    ("kHarv", lambda L: med([sum(v for k, v in (r["kills"] or {}).items() if k.endswith("harv")) for r in L])),
    ("kBot", lambda L: med([sum(v for k, v in (r["kills"] or {}).items() if k.endswith("bot")) for r in L])),
]
order = sorted(groups, key=lambda k: (k.startswith("us"), k))
print("%-24s %3s " % ("group", "n") + " ".join("%7s" % c for c, _ in COLS))
for k in order:
    L = groups[k]
    print("%-24s %3d " % (k, len(L)) + " ".join("%7s" % fmt(f(L)) for _, f in COLS))
