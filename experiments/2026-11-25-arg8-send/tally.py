"""Tally argument-8 paired tickets: version check, per-arm/per-opponent/per-map outcomes.
Usage: python3 -I experiments/2026-11-25-arg8-send/tally.py"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "ops"))
os.chdir(ROOT)
import challenge  # noqa: E402

ops = challenge.Ops()
ids = set()
for l in open("ops/challenges.jsonl"):
    r = json.loads(l)
    if r.get("expect_path") == "docs/selection-argument-8.md" and r.get("outcome") == "sent" and r.get("our_version_at_send") in (15, 16, 17, 18):
        ids.add(r["match_id"])
gs = [g for g in ops.games() if g["match_id"] in ids]
print("matches logged:", len(ids), "complete matches:", len({g["match_id"] for g in gs}), "games:", len(gs))
bad = sorted({(g["match_id"][:8], g["version_at_send"], g["version"]) for g in gs if g["version"] != g["version_at_send"]})
print("version mismatches (match, at_send, played):", bad or "none")
# base windows 1 and 5 are both v15: split by send time order
order = {}
for l in open("ops/challenges.jsonl"):
    r = json.loads(l)
    if r.get("match_id") in ids:
        order[r["match_id"]] = r["t"]
v15 = sorted([m for m in ids if any(g["match_id"] == m and g["version"] == 15 for g in gs)], key=lambda m: order[m])
first5 = set(v15[:5])
def arm(g):
    if g["version"] == 15:
        return "base1" if g["match_id"] in first5 else "base5"
    return {16: "hold", 17: "ring", 18: "risk"}[g["version"]]
arms = ["base1", "base5", "hold", "ring", "risk"]
teams = sorted({g["team"] for g in gs})
maps = ["senja", "oresund", "fano", "dovre", "hallands", "tjorn", "heimaey"]
cell = {}
for g in gs:
    cell[(arm(g), g["team"], g["map"])] = g
print("\nwins (d) per arm x team, out of 7 maps")
print("%-14s" % "team" + "".join("%7s" % a for a in arms))
for t in teams:
    print("%-14s" % t[:14] + "".join("%7s" % ("%g" % sum(cell[(a, t, m)]["d"] for m in maps if (a, t, m) in cell)) for a in arms))
print("%-14s" % "TOTAL" + "".join("%7s" % ("%g" % sum(g["d"] for g in gs if arm(g) == a)) for a in arms))
print("\nper game: d / titanium share / win condition, rows team-map")
for t in teams:
    for m in maps:
        row = []
        for a in arms:
            g = cell.get((a, t, m))
            row.append("-" if g is None else "%d/%s/%s" % (g["d"], "na" if g["share"] is None else "%.2f" % g["share"], (g["cond"] or "")[:6]))
        print("%-10s %-9s " % (t[:10], m) + " ".join("%-18s" % x for x in row))
print("\nflips vs base1 (arm differs from base1) and base5 vs base1 (placebo):")
for a in ["base5", "hold", "ring", "risk"]:
    up = [(t, m) for t in teams for m in maps if (a, t, m) in cell and ("base1", t, m) in cell and cell[(a, t, m)]["d"] > cell[("base1", t, m)]["d"]]
    dn = [(t, m) for t in teams for m in maps if (a, t, m) in cell and ("base1", t, m) in cell and cell[(a, t, m)]["d"] < cell[("base1", t, m)]["d"]]
    print("%-6s +%d %s" % (a, len(up), up))
    print("%-6s -%d %s" % (a, len(dn), dn))
