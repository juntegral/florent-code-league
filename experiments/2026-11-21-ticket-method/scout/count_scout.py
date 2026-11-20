#!/usr/bin/env python3
"""Count what the opponent dossiers and challenge log already hold (read only).
Usage: python3 -I experiments/2026-11-21-ticket-method/scout/count_scout.py  (run from repo root)"""
import json, os, collections, sys
ROOT = os.getcwd()
od = os.path.join(ROOT, "ops", "opponents")
FOCUS = ["Pantheon", "Flotte", "Lorem", "Big_O", "5m", "Leviathan"]
split = json.load(open(os.path.join(ROOT, "harness", "pool_split.json")))["split"]
score = set(split["score"])
print("== dossiers")
tot = collections.Counter()
rows = []
for fn in sorted(x for x in os.listdir(od) if x.endswith(".json")):
    d = json.load(open(os.path.join(od, fn)))
    nv = len(d["versions"]); g = collections.Counter(); maps = set(); vsus_m = 0
    vinfo = []
    for vk, v in d["versions"].items():
        times = []
        for gk, gm in v["games"].items():
            g[(gm["kind"], gm["vs_us"])] += 1; maps.add(gm["map"]); times.append(gm["completed_at"])
        vsus_m += v["vs_us"].get("n_matches", 0)
        vinfo.append((vk, len(v["games"]), min(times) if times else None, max(times) if times else None, v["vs_us"].get("n_matches", 0)))
    for k, c in g.items(): tot[k] += c
    rows.append((fn[:-5], nv, sum(g.values()), dict(g), len(maps), vsus_m, vinfo))
print("teams", len(rows), "games_by(kind,vs_us)", dict(tot))
for r in rows:
    if r[0] in FOCUS:
        print("--", r[0], "versions", r[1], "decoded_games", r[2], "by(kind,vs_us)", r[3], "maps_seen", r[4], "matches_vs_us", r[5])
        for vi in sorted(r[6], key=lambda x: (x[2] or "")):
            print("    v%s games=%d first=%s last=%s matches_vs_us=%d" % vi)
print("== challenges")
ch = [json.loads(l) for l in open(os.path.join(ROOT, "ops", "challenges.jsonl")) if l.strip()]
print("n", len(ch), "outcome", dict(collections.Counter(c.get("outcome") for c in ch)))
print("by_set", dict(collections.Counter(c.get("set") for c in ch)))
print("pinned", sum(1 for c in ch if c.get("pin_match")), "unpinned", sum(1 for c in ch if not c.get("pin_match")))
print("by_team", dict(collections.Counter(c.get("team") for c in ch).most_common()))
mapc = collections.Counter(m for c in ch for m in (c.get("maps") or []))
print("map_games_requested", dict(mapc))
print("score_maps_requested", sum(mapc[m] for m in score))
allpool = set(split["select"]) | set(split["confirm"]) | score
print("pool_maps_never_requested", sorted(allpool - set(mapc)))
print("first", ch[0]["t"], "last", ch[-1]["t"])
print("== held-out leakage check: decoded vs-us games in dossiers whose match is a held-out challenge")
ho_sets = {"top5_holdout", "band_holdout", "band_b"}
ho_ids = {c["match_id"] for c in ch if c.get("set") in ho_sets and c.get("match_id")}
ho_maps = {"inari", "lofoten", "samso"}
n_id = 0; n_map = collections.Counter()
for fn in sorted(x for x in os.listdir(od) if x.endswith(".json")):
    d = json.load(open(os.path.join(od, fn)))
    for v in d["versions"].values():
        for gm in v["games"].values():
            if gm["match_id"] in ho_ids: n_id += 1
            if gm["vs_us"] and gm["map"] in ho_maps: n_map[fn[:-5]] += 1
print("decoded games from held-out challenge matches:", n_id)
print("decoded vs-us games on held-out maps, by team:", dict(n_map))
fd = os.path.join(ROOT, "ops", "features")
nf = sum(1 for x in os.listdir(fd) if x.split("_")[0] in ho_ids)
print("feature files from held-out challenge matches:", nf)
print("== intel runs")
runs = [l for l in open(os.path.join(ROOT, "ops", "intel_log.txt")) if " intel: " in l]
print("intel_runs", len(runs), "replay_cap_hit", sum(1 for l in runs if "replay_cap_hit" in l))
print("== pinned vs latest seen version (top5 + band)")
g = json.load(open(os.path.join(ROOT, "ops", "gauntlets.json")))["sets"]
idx = {}
for fn in os.listdir(od):
    if fn.endswith(".json"):
        d = json.load(open(os.path.join(od, fn))); idx[d["team_id"]] = d
stale = 0; n = 0
for sname in ("top5", "band"):
    for e in g[sname]["entries"]:
        d = idx.get(e["team_id"])
        if not d: continue
        pinv = [vk for vk, v in d["versions"].items() if e["pin_match"] in v["match_ids"]]
        last = max(((max([x["completed_at"] for x in v["games"].values()] or [""]), vk, sum(1 for x in v["games"].values() if not x["vs_us"])) for vk, v in d["versions"].items()))
        n += 1; s = pinv and last[1] not in pinv; stale += bool(s)
        print(sname, e["team"], "pinned", pinv, "latest_seen", last[1], "public_games_of_latest", last[2], "STALE" if s else "")
print("stale_pins", stale, "of", n, "(version label = what fcode match info reports; whether it is per-team is unverified)")
