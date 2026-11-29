"""Opening determinism of the top-7 teams.
Usage: python3 -I experiments/2026-11-29-opening-determinism/opening_det.py [--contact-r 6] > cells.json (summary printed as markdown)
Games: union of top7-study and map-plans games_index.jsonl; replays found by name under /tmp/claude-0 scratchpads; every game passes
common.blocked() (forbidden maps + holdout pairs) before its replay is opened. Team version: index v, else sides*.jsonl v (map-plans rows have v=None -> cell version '?').
Cell = (team, version, map, seat) with >= 2 games. Per game, per side: builds (round<=60) = sorted (round, kind, x, y, dir) of every placed entity of that team except the core;
builder path = (round, x, y) samples of each builder bot with round <= 30, builders matched across games by (born, spawn x, y).
N-identical: first N builds equal across ALL games of the cell. Divergence round = first round r<=60 whose build set differs between any two games.
Contact before round d: some own event (placement or builder path sample, round <= d-1) within Chebyshev contact-r of an enemy event (round <= d-1) in either game of the differing pair.
First near-enemy spike: first own spike in enemy half (Manhattan: d_own - d_enemy > 0.25*D)."""
import argparse, collections, glob, itertools, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(EXP, "2026-11-29-top7-study"))
from common import ROOT, TOP7, blocked  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--contact-r", type=int, default=6)
a = ap.parse_args()
CR = a.contact_r
files = {os.path.basename(p): p for p in glob.glob("/tmp/claude-0/*/*/*/**/*.replay26", recursive=True)}
vmap = {}
for fn in ("top7-study/sides.jsonl", "map-plans/sides_new.jsonl"):
    p = os.path.join(EXP, "2026-11-29-" + fn)
    if os.path.exists(p):
        for l in open(p):
            r = json.loads(l)
            if r.get("v") is not None:
                vmap[(r["gid"], r["seat"])] = r["v"]
games = {}
for d in ("top7-study", "map-plans"):
    for l in open(os.path.join(EXP, "2026-11-29-%s/games_index.jsonl" % d)):
        r = json.loads(l)
        games[(r["match_id"], r["game"])] = r
cells = collections.defaultdict(list)
skipped = collections.Counter()
for (mid, g), r in sorted(games.items()):
    p = files.get("%s_game_%s.replay26" % (mid, g))
    tids = [r["A"]["id"], r["B"]["id"]]
    if not any(t in TOP7 for t in tids):
        continue
    if not p:
        skipped["no replay"] += 1
        continue
    if blocked(mid, r["map"], tids):
        skipped["blocked"] += 1
        continue
    try:
        D = decode.decode(p, True)
    except Exception:
        skipped['decode error'] += 1
        continue
    L = D["lifetimes"]
    cores = {c["team"]: c["pos"] for c in D["header"]["cores"]}
    Dcc = abs(cores["A"][0] - cores["B"][0]) + abs(cores["A"][1] - cores["B"][1]) or 1
    for seat in "AB":
        tid = r[seat]["id"]
        if tid not in TOP7:
            continue
        opp = "B" if seat == "A" else "A"
        v = r[seat].get("v") or vmap.get((mid + "_" + str(g), seat)) or "?"
        def side(t):
            builds, ev, paths = [], [], {}
            for l in L:
                if l["team"] != t or l["kind"] == "core":
                    continue
                if l["born"] <= 60:
                    builds.append((l["born"], l["kind"], l["x"], l["y"], l["dir"] or ""))
                if l["born"] <= 80:
                    ev.append((l["born"], l["x"], l["y"]))
                if l["kind"] == "builder_bot":
                    pts = [tuple(q) for q in l.get("path", []) if q[0] <= 80]
                    ev += pts
                    paths[(l["born"], l["x"], l["y"])] = [q for q in pts if q[0] <= 30]
            return sorted(builds), ev, paths
        mine, ev_m, paths = side(seat)
        _, ev_o, _ = side(opp)
        spikes = sorted((l["born"], l["x"], l["y"]) for l in L if l["team"] == seat and l["kind"] == "spike"
                        if (abs(l["x"] - cores[seat][0]) + abs(l["y"] - cores[seat][1]) - abs(l["x"] - cores[opp][0]) - abs(l["y"] - cores[opp][1])) > 0.25 * Dcc)
        cells[(TOP7[tid], str(v), r["map"], seat)].append({
            "gid": "%s_%s" % (mid[:8], g), "opp": r["B" if seat == "A" else "A"]["name"], "builds": mine, "ev": ev_m, "ev_o": ev_o, "paths": paths,
            "spike": spikes[0] if spikes else None, "first_spike_r": spikes[0][0] if spikes else None})

def byround(b, r):
    return sorted(x for x in b if x[0] == r)

def contact(g1, g2, d):
    for g in (g1, g2):
        own = [(x, y) for r, x, y in g["ev"] if r <= d - 1]
        en = [(x, y) for r, x, y in g["ev_o"] if r <= d - 1]
        for (x, y) in own:
            for (u, w) in en:
                if max(abs(x - u), abs(y - w)) <= CR:
                    return True
    return False

res = []
for key, G in sorted(cells.items()):
    if len(G) < 2:
        continue
    row = {"team": key[0], "v": key[1], "map": key[2], "seat": key[3], "n": len(G), "games": [g["gid"] for g in G], "opps": [g["opp"] for g in G]}
    seqs = [g["builds"] for g in G]
    for N in (10, 20):
        row["id%d" % N] = all(s[:N] == seqs[0][:N] for s in seqs)
    row["id_all"] = all(s == seqs[0] for s in seqs)
    div = None
    for r in range(0, 61):
        if any(byround(s, r) != byround(seqs[0], r) for s in seqs):
            div = r
            break
    row["div"] = div
    if div is not None:
        # a differing pair at round div
        pr = next((g1, g2) for g1, g2 in itertools.combinations(G, 2) if byround(g1["builds"], div) != byround(g2["builds"], div))
        row["contact_before_div"] = contact(pr[0], pr[1], div)
        row["same_opp_pair"] = pr[0]["opp"] == pr[1]["opp"]
    # builder paths (<= r30)
    keys = set.intersection(*[set(g["paths"]) for g in G])
    allkeys = set.union(*[set(g["paths"]) for g in G])
    same = [k for k in keys if all(g["paths"][k] == G[0]["paths"][k] for g in G)]
    row["bpath_same"] = len(same)
    row["bpath_matched"] = len(keys)
    row["bpath_total"] = len(allkeys)
    # first path divergence round
    pd = None
    for k in keys:
        for g in G[1:]:
            for p0, p1 in itertools.zip_longest(G[0]["paths"][k], g["paths"][k]):
                if p0 != p1:
                    rr = min(q[0] for q in (p0, p1) if q)
                    pd = rr if pd is None else min(pd, rr)
                    break
    row["bpath_div"] = pd
    sp = [g["spike"] for g in G]
    row["spike_r"] = [s[0] if s else None for s in sp]
    row["spike_tile"] = [(s[1], s[2]) if s else None for s in sp]
    row["spike_tile_same"] = all(s is not None for s in sp) and len(set(row["spike_tile"])) == 1
    res.append(row)
json.dump(res, open(os.path.join(HERE, "cells_r%d.json" % CR), "w"), default=str)

# ---- markdown summary (known version first, then version-unknown pooled cells)
import statistics
def pct(x, n):
    return "%d/%d" % (x, n)
print("skipped:", dict(skipped), " games used:", sum(len(v) for v in cells.values()), " contact-r:", CR)
for title, sel in (("버전 확인 칸", lambda r: r["v"] != "?"), ("버전 미확인(v=?) 칸, 참고용", lambda r: r["v"] == "?")):
    print("\n### " + title + "\n")
    print("| 팀 | 칸 | 앞10 동일 | 앞20 동일 | r60 전부 동일 | 갈린 칸의 첫 갈림 r (최소/중앙값) | 갈림 전 접촉 / 접촉 없음 | 빌더 r30 경로 동일 | 근접 spike 첫 r 같음 | spike 타일 반복 |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    by = collections.defaultdict(list)
    for r in res:
        if sel(r):
            by[r["team"]].append(r)
    for t, R in sorted(by.items()):
        n = len(R)
        dv = [r["div"] for r in R if r["div"] is not None]
        ct = sum(1 for r in R if r["div"] is not None and r["contact_before_div"])
        nc = sum(1 for r in R if r["div"] is not None and not r["contact_before_div"])
        bs = sum(r["bpath_same"] for r in R); bt = sum(r["bpath_matched"] for r in R)
        spc = [r for r in R if all(s is not None for s in r["spike_r"])]
        spr = sum(1 for r in spc if len(set(r["spike_r"])) == 1)
        spt = sum(1 for r in spc if r["spike_tile_same"])
        print("| %s | %d | %s | %s | %s | %s / %s | %d / %d | %s | %s | %s |" % (t, n, pct(sum(r["id10"] for r in R), n), pct(sum(r["id20"] for r in R), n), pct(sum(r["id_all"] for r in R), n),
              min(dv) if dv else "-", statistics.median(dv) if dv else "-", ct, nc, pct(bs, bt), pct(spr, len(spc)), pct(spt, len(spc))))
