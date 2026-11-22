#!/usr/bin/env python3
"""(나) M2's feasibility (experiments/scout/2026-11-22-S1p/summary.md section 5 (나)): does a team we meet cover its own d2
ring with spikes on its 4x4 corners early, and how long do the other side's spikes on its d2 live? Layer-1 counts only.
Standard library only; parsing tools/replay/decode.py (lifetimes). No server call. Nothing is read deeply and no
expectation is tested.

Teams          T in: ranks 1-8 of loop/ladder/20261121T233325Z-ladder.json; the weak four (Pantheon, The Flotte
               Experience, Lorem Ipsum, Big O; experiments/2026-11-20-replay-reading/rr.py WEAK4); the entries of set
               "band" in ops/gauntlets.json. Matched by team_id; the weak-four ids are the band entries' ids.
Games          every ops/features/*.json game with T in a seat, refused as scene_table.py / read_s1p.py (holdout.Holdout.why
               and graphfeat.refuse_holdout for EITHER team id, sealed scoring maps): refused games are counted, never
               decoded. A game between two listed teams gives one row per listed team.
Per (T, game), d = Chebyshev distance to T's 2x2 core block (scene_table.py cheb_block), rows[y][x] of the map header:
  d2 tiles     in-map tiles at d = 2 that are not wall ("1") or pit ("5") (ring.py definition).
  corner cover the d2 tiles within Chebyshev 1 of a live T spike standing on one of the 4 corners of T's 4x4 block
               (ring.py; a spike strikes its 8 neighbours, R-SPK-01/R-SPK-03). live at round r = born <= r and (died is
               None or died > r) (ring.py). "full" = every d2 tile covered. coverable = the d2 tiles are all within
               Chebyshev 1 of an in-map non-wall non-pit corner (else full corner cover is impossible on that map/seat).
  any cover    the same with every live T spike (any tile, Chebyshev <= 1 including its own tile), as a check that a team
               does not cover its ring from other tiles.
  full_round   first round of full corner cover (only birth rounds can raise the cover, so only they are checked).
  R_reach      earliest round a builder of the other team could build on one of T's d2 tiles, a lower bound from the map
               alone: BFS over orthogonal steps (R-MOV-01) on in-map tiles that are not wall, pit or a core footprint
               (R-CORE-04), from the other team's spawn ring (its d = 1 tiles, R-CORE-02) to a tile orthogonally adjacent
               to a d2 tile of T (build range, docs/florent-docs.md:1004); one step per round (move cooldown 1,
               docs/florent-docs.md:958), first move in round 1 (a builder spawned in round 0 first runs in round 1,
               R-CORE-03), the build one round after the last step (R-ACT-01): R_reach = steps + 1. Buildings and units
               are ignored, so the true arrival is never earlier.
  early        full_round <= R_reach. Also reported: full corner cover by round 10 / 30 / 100 and the full_round quartiles.
  enemy d2 spikes  spikes of the other team placed on T's d2 tiles: lifetime = died - born (alive at the end counted
               apart), covered_at_birth = a live T corner spike within Chebyshev 1 at the birth round.
Splits         all games of T; games against us (meowsaurus); games of T's latest version on disk (max teams.<seat>.version
               over T's opened games: the data ages, experiments/scout/2026-11-22-layer01/selection.md section 4).
Usage: python3 -I experiments/scout/2026-11-22-ring-reach/ring_teams.py [--recompute] > experiments/scout/2026-11-22-ring-reach/ring_teams.txt
Writes ring_teams_rows.jsonl (one row per (T, game): derived counts only) next to this file."""
import json
import multiprocessing as mp
import os
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "scout", "2026-11-22-layer01"))
import decode  # noqa: E402
import scene_table as S  # noqa: E402  (pool(), cheb_block, ladder; importing runs nothing)

US = "meowsaurus"
WEAK4 = ("Pantheon", "The Flotte Experience", "Lorem Ipsum", "Big O")
OUT = os.path.join(HERE, "ring_teams_rows.jsonl")
cheb_block = S.cheb_block
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


def other(t):
    return "B" if t == "A" else "A"


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def teams_of_interest():
    L = json.load(open(S.LADDER))["teams"]
    T = {x["team_id"]: {"name": x["team_name"], "rank": x["rank"], "tags": ["top8"]} for x in L if x["rank"] <= 8}
    band = json.load(open(os.path.join(ROOT, "ops", "gauntlets.json")))["sets"]["band"]["entries"]
    rk = {x["team_id"]: x["rank"] for x in L}
    for e in band:
        d = T.setdefault(e["team_id"], {"name": e["team"], "rank": rk.get(e["team_id"]), "tags": []})
        d["tags"].append("band")
        if e["team"] in WEAK4:
            d["tags"].append("weak4")
    return T


def one(job):
    g, sides = job
    D = decode.decode(g["path"], with_entities=True)
    W, H = D["header"]["width"], D["header"]["height"]
    rows = D["header"]["rows"]
    cores = {c["team"]: tuple(c["pos"]) for c in D["header"]["cores"]}
    L = D["lifetimes"]
    N = D["result"]["turns"]
    foot = set((c[0] + i, c[1] + j) for c in cores.values() for i in (0, 1) for j in (0, 1))

    def ok(p):
        x, y = p
        return 0 <= x < W and 0 <= y < H and y < len(rows) and x < len(rows[y]) and rows[y][x] not in ("1", "5")
    out = []
    for t in sides:
        o = other(t)
        cx, cy = cores[t]
        corners = [(cx - 1, cy - 1), (cx + 2, cy - 1), (cx - 1, cy + 2), (cx + 2, cy + 2)]
        d2 = [(x, y) for x in range(W) for y in range(H) if cheb_block((x, y), cores[t]) == 2 and ok((x, y))]
        coverable = all(any(ok(c) and cheb(p, c) <= 1 for c in corners) for p in d2)
        sp = [lf for lf in L if lf["team"] == t and lf["kind"] == "spike"]
        cs = [lf for lf in sp if (lf["x"], lf["y"]) in corners]

        def live(lst, r):
            return [lf for lf in lst if lf["born"] <= r and (lf["died"] is None or lf["died"] > r)]

        def cover(lst, r):
            lv = live(lst, r)
            return sum(1 for p in d2 if any(cheb(p, (lf["x"], lf["y"])) <= 1 for lf in lv))

        def full_round(lst):
            for r in sorted(set(lf["born"] for lf in lst)):
                if d2 and cover(lst, r) == len(d2):
                    return r
            return None
        # R_reach: BFS from the other team's spawn ring
        src = [(x, y) for x in range(W) for y in range(H) if cheb_block((x, y), cores[o]) == 1 and ok((x, y)) and (x, y) not in foot]
        tgt = set()
        for p in d2:
            for dx, dy in N4:
                q = (p[0] + dx, p[1] + dy)
                if ok(q) and q not in foot:
                    tgt.add(q)
        dist = {p: 0 for p in src}
        dq = deque(src)
        reach = None
        while dq:
            p = dq.popleft()
            if p in tgt:
                reach = dist[p] + 1
                break
            for dx, dy in N4:
                q = (p[0] + dx, p[1] + dy)
                if q not in dist and ok(q) and q not in foot:
                    dist[q] = dist[p] + 1
                    dq.append(q)
        en = []
        for lf in L:
            if lf["team"] == o and lf["kind"] == "spike" and cheb_block((lf["x"], lf["y"]), cores[t]) == 2:
                cov = any(cheb((m["x"], m["y"]), (lf["x"], lf["y"])) <= 1 for m in live(cs, lf["born"]))
                en.append({"born": lf["born"], "died": lf["died"], "covered_at_birth": cov,
                           "life": (lf["died"] if lf["died"] is not None else N) - lf["born"]})
        out.append({"gid": g["gid"], "side": t, "team_id": g["teams"][t]["team_id"], "team": g["teams"][t]["team_name"],
                    "version": g["teams"][t]["version"], "opp": g["teams"][o]["team_name"], "map": g["map"],
                    "won": D["result"]["winner"] == t, "rounds": N, "n_d2": len(d2), "coverable": coverable,
                    "corner_spikes": len(cs), "first_corner_spike": min((lf["born"] for lf in cs), default=None),
                    "full_round": full_round(cs), "full_round_any": full_round(sp),
                    "cover10": cover(cs, 10), "cover30": cover(cs, 30), "cover100": cover(cs, 100), "R_reach": reach,
                    "enemy_d2": en})
    return out


def qs(xs):
    xs = sorted(x for x in xs if x is not None)
    n = len(xs)
    if not n:
        return "-"
    q = lambda f: xs[min(n - 1, int(f * n))]  # noqa: E731
    return "%d/%d/%d" % (q(0.25), q(0.5), q(0.75))


def pct(a, b):
    return "%d/%d (%s)" % (a, b, ("%.0f%%" % (100.0 * a / b)) if b else "-")


def main():
    T = teams_of_interest()
    allg = S.pool()
    rel = [g for g in allg if any(g["teams"][s]["team_id"] in T for s in "AB")]
    ref = [g for g in rel if g["refused"]]
    todo = [g for g in rel if not g["refused"]]
    res = {}
    if os.path.isfile(OUT) and "--recompute" not in sys.argv:
        for line in open(OUT):
            x = json.loads(line)
            res.setdefault(x["gid"], []).append(x)
    missing = [(g, [s for s in "AB" if g["teams"][s]["team_id"] in T]) for g in todo if g["gid"] not in res]
    if missing:
        with mp.Pool(2) as p:
            for xs in p.imap_unordered(one, missing, chunksize=4):
                res[xs[0]["gid"]] = xs
        with open(OUT, "w") as fh:
            for gid in sorted(res):
                for x in res[gid]:
                    fh.write(json.dumps(x, sort_keys=True) + "\n")
    rc = {}
    for g in ref:
        k = g["refused"][:70]
        rc[k] = rc.get(k, 0) + 1
    print("games on disk with a listed team %d; refused (never opened) %d: %s" % (
        len(rel), len(ref), "; ".join("%s %d" % kv for kv in sorted(rc.items(), key=lambda kv: -kv[1]))))
    print("opened %d games" % len(res))
    for tid, d in sorted(T.items(), key=lambda kv: (kv[1]["rank"] or 99)):
        nref = sum(1 for g in ref if any(g["teams"][s]["team_id"] == tid for s in "AB"))
        print("  %-24s rank %-3s %-16s refused games %d" % (d["name"], d["rank"], "+".join(d["tags"]), nref))
    print()
    rows = [x for xs in res.values() for x in xs]
    order = sorted(T.items(), key=lambda kv: (kv[1]["rank"] or 99))
    latest = {tid: max([x["version"] for x in rows if x["team_id"] == tid and x["version"] is not None], default=None)
              for tid in T}
    splits = []
    for tid, d in order:
        xs = [x for x in rows if x["team_id"] == tid]
        lab = "%s [%s]" % (d["name"], "+".join(d["tags"]))
        splits.append((lab, "all", xs))
        splits.append((lab, "vs us", [x for x in xs if x["opp"] == US]))
        splits.append((lab, "latest v%s" % latest[tid], [x for x in xs if x["version"] == latest[tid]]))
    print("B1. own corner cover of the d2 ring (corner spikes on the team's 4x4 corners)")
    print("%-34s %-11s %5s %5s | %-15s %-15s | %-15s %-15s %-15s | %-12s %-12s | %-15s %s" % (
        "team", "split", "games", "!cov", "any corner sp", "early(<=reach)", "full by r10", "full by r30", "full by r100",
        "full_round", "R_reach", "full any spike", "1st corner spike"))
    for lab, sl, xs in splits:
        n = len(xs)
        print("%-34s %-11s %5d %5d | %-15s %-15s | %-15s %-15s %-15s | %-12s %-12s | %-15s %s" % (
            lab, sl, n, sum(1 for x in xs if not x["coverable"]), pct(sum(1 for x in xs if x["corner_spikes"]), n),
            pct(sum(1 for x in xs if x["full_round"] is not None and x["R_reach"] is not None and x["full_round"] <= x["R_reach"]), n),
            pct(sum(1 for x in xs if x["cover10"] == x["n_d2"] and x["n_d2"]), n),
            pct(sum(1 for x in xs if x["cover30"] == x["n_d2"] and x["n_d2"]), n),
            pct(sum(1 for x in xs if x["cover100"] == x["n_d2"] and x["n_d2"]), n),
            qs([x["full_round"] for x in xs]), qs([x["R_reach"] for x in xs]),
            pct(sum(1 for x in xs if x["full_round_any"] is not None), n), qs([x["first_corner_spike"] for x in xs])))
    print("  !cov = games whose map/seat makes full corner cover impossible; early = full corner cover at or before R_reach;"
          " full_round, R_reach, 1st corner spike = q1/median/q3 rounds over the games where they exist; full any spike ="
          " games where the team's spikes on any tiles covered all d2 tiles at some point")
    print()
    print("B2. the other side's spikes on the team's d2 ring: lifetime (died - born; alive at the end counted apart)")
    print("%-34s %-11s %5s | %-15s %6s %-12s %-15s %5s | %6s %-12s %-15s | %6s %-12s %-15s" % (
        "team", "split", "games", "games with any", "spikes", "life q1/m/q3", "died<=16", "alive",
        "cov@b", "life cov", "died<=16 cov", "!cov@b", "life !cov", "died<=16 !cov"))
    for lab, sl, xs in splits:
        n = len(xs)
        sp = [s for x in xs for s in x["enemy_d2"]]

        def part(ss):
            dd = [s for s in ss if s["died"] is not None]
            return len(ss), qs([s["life"] for s in dd]), pct(sum(1 for s in dd if s["life"] <= 16), len(dd))
        a = part(sp)
        c = part([s for s in sp if s["covered_at_birth"]])
        u = part([s for s in sp if not s["covered_at_birth"]])
        print("%-34s %-11s %5d | %-15s %6d %-12s %-15s %5d | %6d %-12s %-15s | %6d %-12s %-15s" % (
            lab, sl, n, pct(sum(1 for x in xs if x["enemy_d2"]), n), a[0], a[1], a[2],
            sum(1 for s in sp if s["died"] is None), c[0], c[1], c[2], u[0], u[1], u[2]))
    print("  died<=16 = share of the dead spikes that died within 16 rounds (4 spike periods, R-SPK-01); cov@b = born within"
          " Chebyshev 1 of a live corner spike of the team")


if __name__ == "__main__":
    main()
