#!/usr/bin/env python3
"""(가) M1's reach in OUR games (experiments/scout/2026-11-22-S1p/summary.md section 5 (가)): layer-1 counts only.
Standard library only; parsing tools/replay/decode.py, flow graphs tools/replay/graphfeat.py. No server call. Nothing is
read deeply and no expectation is tested: these are counts for a later selection argument.

Games
  pool          every ops/features/*.json game with meowsaurus in a seat (scene_table.py pool()).
  refusal       as scene_table.py and read_s1p.py: a game is not opened when, for EITHER team id,
                tools/replay/holdout.py Holdout.why(match, map, team) is not None or graphfeat.refuse_holdout refuses, or
                the map is a sealed scoring map. Refused games are counted by reason, never decoded.
  groups        opponent group: "weak4" = Pantheon, The Flotte Experience, Lorem Ipsum, Big O (experiments/2026-11-20-
                replay-reading/rr.py WEAK4); "top8" = ranks 1-8 of loop/ladder/20261121T233325Z-ladder.json that are NOT
                in weak4 (Pantheon is rank 3 and in weak4: it is counted in weak4 only; the row "top8 incl. Pantheon"
                adds it back); "other" = everyone else.
  versions      our server version (ops/features teams.<seat>.version): 5 = bots/v4d (experiments/2026-11-20-replay-
                reading/detect.py header, rr.py), 10 = bots/v11 (experiments/2026-11-21-v11-server/calc_v11.txt:2);
                every other version is pooled as "other".

Per game (our seat us, opponent o; rounds are replay rounds, decode.py: state after turns[0..r])
  conn(r), line tile, line kill, cut event, HOME_CUT
                exactly scene_table.py (experiments/scout/2026-11-22-layer01/scene_table.py header): HOME_CUT = our first
                cut event of the game. "games with a HOME_CUT scene" = games with at least one cut event of ours.
  FIRE          first round our store head shows phase FIRE (rr.phases, phase bits 18-20, layout "v3"); None when the
                head never shows FIRE or the layout is not readable (then the bound is the whole game).
  Z             first round r >= 1 with conn(r) = 0 and conn(r-1) >= 1 (the first drop of our connected harvesters to 0);
                None when it never happens.
  window        rounds r < FIRE and r <= Z (both bounds when present). window cuts = our cut events inside it; the cut at Z
                itself is inside.
  means of a cut (removal round r, killed tile p), over the opponent's actions in rounds r-5..r:
                spike    an o spike FIRED in r-5..r and stands within Chebyshev 1 of p (a spike strike hits all 8
                         surrounding tiles, R-SPK-03/R-SPK-04, docs/florent-docs.md:1119-1121; the fire event names only
                         one target tile, so scene_table.py's "target tile = p" rule can miss spike hits on the other
                         neighbours: both attributions are counted, column "st_spike" = scene_table.py rule).
                builder  an o builder ATTACKED p (attack event target = p).
                turret   an o gunner/sentinel/launcher fire event with target p (scene_table.py rule).
                other    none of the three.
                class = "spike" (spike, no builder), "builder" (builder, no spike), "spike+builder", "turret" (turret
                only), "other".
  spike distance   for a cut with a spike: d = min over the attributed spikes of the Chebyshev distance of the spike's
                tile to our 2x2 core block (scene_table.py cheb_block). d <= 1 is impossible for an enemy spike
                (R-SPK-02); it is printed if it occurs. "d2" = d == 2 (the ring M1's corner spikes strike: each corner's 8
                neighbours hold 5 d2 tiles, the four corners cover all 20, summary.md M1 (2)), "d3+" = d >= 3.
  builder distance for a cut with a builder attack: the Chebyshev distance of the attacking builder's tile (attack event
                position) to our core block, min over the attackers; bins d1, d2, d3, d4+ (d0 impossible: footprint).
  enemy d2 spikes  o spikes whose tile is at Chebyshev 2 of our core block (decode.py lifetimes): count per game,
                lifetime = died - born (censored = alive at the game's end, lifetime to the last round, counted apart),
                "in window" = born inside the window.
  our corner spikes our spikes on the 4 corner tiles of our 4x4 block (ring.py definition), to check that the bots
                counted here had no M1.
Cross-check: the HOME_CUT round of every game also in experiments/scout/2026-11-22-layer01/scene_games.jsonl must equal
that file's seat cut round; mismatches are printed.
Usage: python3 -I experiments/scout/2026-11-22-ring-reach/reach.py [--recompute] > experiments/scout/2026-11-22-ring-reach/reach.txt
Writes reach_games.jsonl (one row per opened game: derived counts only, no replay content) next to this file."""
import json
import multiprocessing as mp
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "scout", "2026-11-22-layer01"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-20-replay-reading"))
import decode  # noqa: E402
import graphfeat as G  # noqa: E402
import scene_table as S  # noqa: E402  (pool(), cheb_block, ladder; importing runs nothing)
import rr  # noqa: E402  (phases)

US = "meowsaurus"
WEAK4 = ("Pantheon", "The Flotte Experience", "Lorem Ipsum", "Big O")
BELTS = ("conveyor", "splitter")
OUT = os.path.join(HERE, "reach_games.jsonl")
cheb_block = S.cheb_block


def other(t):
    return "B" if t == "A" else "A"


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def one(g):
    path = g["path"]
    us = "A" if g["teams"]["A"]["team_name"] == US else "B"
    o = other(us)
    D = decode.decode(path, with_entities=True)
    cores = {c["team"]: tuple(c["pos"]) for c in D["header"]["cores"]}
    core = cores[us]
    ev = {}
    for e in D["events"]:
        ev.setdefault(e[0], []).append(e)
    conn = []
    line_prev = set()
    hits = {}            # our tile -> [(round, "builder"/"turret", attacker pos)] (exact target), scene_table rule
    spike_fires = []     # (round, (x, y)) of o spike fire events
    st_spike = {}        # our tile -> [round] of o spike fire with target = tile (scene_table rule)
    cuts = []
    dmg_prev = set()
    unk_team_fire = 0
    for st in G.iter_states(path):
        r = st.r
        gg = G.flow_graph(st, us)
        reach = G._reach_core(gg)
        conn.append(sum(1 for p, k in gg["nodes"].items() if k == "harvester" and p in reach))
        evs = ev.get(r, [])
        dmg = set(e[2] for e in evs if e[1] == "damage")
        for e in evs:
            if e[1] == "attack" and e[3] == o:
                hits.setdefault((e[6], e[7]), []).append((r, "builder", (e[4], e[5])))
            elif e[1] == "fire":
                if e[2] is None:
                    unk_team_fire += 1
                    continue
                if e[2] != o:
                    continue
                if e[3] == "spike":
                    spike_fires.append((r, (e[4], e[5])))
                    st_spike.setdefault((e[6], e[7]), []).append(r)
                else:
                    hits.setdefault((e[6], e[7]), []).append((r, "turret", (e[4], e[5])))
        for e in evs:
            if e[1] == "remove" and e[3] == us and e[4] in BELTS + ("harvester",):
                tile = (e[5], e[6])
                if (e[2] in dmg or e[2] in dmg_prev) and tile in line_prev and r >= 1 and conn[r] < conn[r - 1]:
                    sp = sorted(set(pos for (rr_, pos) in spike_fires if r - 5 <= rr_ <= r and cheb(pos, tile) <= 1))
                    bl = sorted(set(pos for (rr_, m, pos) in hits.get(tile, []) if m == "builder" and r - 5 <= rr_ <= r))
                    tu = sorted(set(pos for (rr_, m, pos) in hits.get(tile, []) if m == "turret" and r - 5 <= rr_ <= r))
                    sts = any(r - 5 <= x <= r for x in st_spike.get(tile, []))
                    cuts.append({"r": r, "tile": list(tile), "kind": e[4], "d_tile": cheb_block(tile, core),
                                 "spikes": [list(p) for p in sp], "spike_d": min(cheb_block(p, core) for p in sp) if sp else None,
                                 "builders": [list(p) for p in bl], "builder_d": min(cheb_block(p, core) for p in bl) if bl else None,
                                 "turret": bool(tu), "st_spike": sts, "conn_before": conn[r - 1], "conn_after": conn[r]})
        line_prev = set(p for p, k in gg["nodes"].items() if p in reach)
        dmg_prev = dmg
    N = len(conn)
    ph, layout, _ = rr.phases(path, us, core)
    fire = next((r for r, v in enumerate(ph) if v is not None and v >= 3), None)
    Z = next((r for r in range(1, N) if conn[r] == 0 and conn[r - 1] >= 1), None)
    end = min(x for x in (fire - 1 if fire is not None else None, Z, N - 1) if x is not None)
    L = D["lifetimes"]
    cx, cy = core
    corners = {(cx - 1, cy - 1), (cx + 2, cy - 1), (cx - 1, cy + 2), (cx + 2, cy + 2)}
    own_corner = sum(1 for lf in L if lf["team"] == us and lf["kind"] == "spike" and (lf["x"], lf["y"]) in corners)
    life_by_pos = {}
    ed2 = []
    for lf in L:
        if lf["team"] == o and lf["kind"] == "spike":
            life_by_pos.setdefault((lf["x"], lf["y"]), []).append(lf)
            if cheb_block((lf["x"], lf["y"]), core) == 2:
                ed2.append({"born": lf["born"], "died": lf["died"],
                            "life": (lf["died"] if lf["died"] is not None else N - 1) - lf["born"]})
    for c in cuts:      # lifetime of the d2 spike(s) that took part in a cut
        ls = []
        for p in c["spikes"]:
            if cheb_block(tuple(p), core) != 2:
                continue
            for lf in life_by_pos.get(tuple(p), []):
                if lf["born"] <= c["r"] and (lf["died"] is None or lf["died"] >= c["r"] - 5):
                    ls.append((lf["died"] if lf["died"] is not None else N - 1) - lf["born"])
        c["d2_spike_life"] = ls
    res = D["result"]
    return {"gid": g["gid"], "us": us, "opp": g["teams"][o]["team_name"], "opp_id": g["teams"][o]["team_id"],
            "version": g["teams"][us]["version"], "map": g["map"], "won": res["winner"] == us, "rounds": N,
            "check": [res["winner"] == g["winner"], res["turns"] == g["rounds"]], "layout": layout, "fire": fire, "Z": Z,
            "window_end": end, "cuts": cuts, "own_corner_spikes": own_corner, "enemy_d2": ed2, "unk_team_fire": unk_team_fire}


# ---------------------------------------------------------------- tables

def qs(xs):
    xs = sorted(xs)
    n = len(xs)
    if not n:
        return "-"
    q = lambda f: xs[min(n - 1, int(f * n))]  # noqa: E731
    return "%d/%d/%d" % (q(0.25), q(0.5), q(0.75))


def pct(a, b):
    return "%d/%d (%s)" % (a, b, ("%.0f%%" % (100.0 * a / b)) if b else "-")


def klass(c):
    s, b = bool(c["spikes"]), bool(c["builders"])
    if s and b:
        return "spike+builder"
    if s:
        return "spike"
    if b:
        return "builder"
    if c["turret"]:
        return "turret"
    return "other"


def bbin(d):
    return "d%d" % d if d <= 3 else "d4+"


def cut_row(lab, cs):
    n = len(cs)
    k = {}
    for c in cs:
        k[klass(c)] = k.get(klass(c), 0) + 1
    sp = [c for c in cs if c["spikes"]]
    d2 = sum(1 for c in sp if c["spike_d"] == 2)
    d3 = sum(1 for c in sp if c["spike_d"] >= 3)
    dl = sum(1 for c in sp if c["spike_d"] <= 1)
    bl = [c for c in cs if c["builders"]]
    bb = {}
    for c in bl:
        bb[bbin(c["builder_d"])] = bb.get(bbin(c["builder_d"]), 0) + 1
    st = sum(1 for c in cs if c["st_spike"])
    return "%-34s %5d | %6d %6d %6d %6d %6d | %6d %6d %6d %4d %8d | %s | %s" % (
        lab, n, k.get("spike", 0), k.get("builder", 0), k.get("spike+builder", 0), k.get("turret", 0), k.get("other", 0),
        len(sp), d2, d3, dl, st, "%-14s" % pct(d2, n), " ".join("%s %d" % (x, bb.get(x, 0)) for x in ("d1", "d2", "d3", "d4+")))


def cut_header(title):
    print(title)
    print("%-34s %5s | %6s %6s %6s %6s %6s | %6s %6s %6s %4s %8s | %-14s | %s" % (
        "rows", "cuts", "spike", "build", "sp+bd", "turret", "other", "w/spk", "spk d2", "d3+", "d<=1", "st_spike",
        "M1 reach (d2)", "builder distance (cuts with a builder attack)"))


def main():
    L = S.ladder()
    rank = {tid: v[0] for tid, v in L.items()}
    allg = [g for g in S.pool() if US in [g["teams"][s]["team_name"] for s in "AB"]]
    ref = [g for g in allg if g["refused"]]
    todo = [g for g in allg if not g["refused"]]
    res = {}
    if os.path.isfile(OUT) and "--recompute" not in sys.argv:
        for line in open(OUT):
            x = json.loads(line)
            res[x["gid"]] = x
    missing = [g for g in todo if g["gid"] not in res]
    if missing:
        with mp.Pool(2) as p:
            for x in p.imap_unordered(one, missing, chunksize=4):
                res[x["gid"]] = x
        with open(OUT, "w") as fh:
            for gid in sorted(res):
                fh.write(json.dumps(res[gid], sort_keys=True) + "\n")
    rc = {}
    for g in ref:
        k = g["refused"][:70]
        rc[k] = rc.get(k, 0) + 1
    print("our games on disk %d; refused (never opened) %d: %s" % (len(allg), len(ref), "; ".join(
        "%s %d" % kv for kv in sorted(rc.items(), key=lambda kv: -kv[1]))))
    bad = [gid for gid, x in res.items() if not all(x["check"])]
    print("opened %d (decoder result = feature-file result in all but %d); fire events with unknown shooter team: %d" % (
        len(res), len(bad), sum(x["unk_team_fire"] for x in res.values())))
    # cross-check against scene_table.py
    mm, nchk = [], 0
    stp = os.path.join(ROOT, "experiments", "scout", "2026-11-22-layer01", "scene_games.jsonl")
    for line in open(stp):
        y = json.loads(line)
        x = res.get(y["gid"])
        if not x:
            continue
        nchk += 1
        a = y["seats"][x["us"]]["cut"]
        b = x["cuts"][0] if x["cuts"] else None
        if (a is None) != (b is None) or (a and b and (a["r"] != b["r"] or a["tile"] != b["tile"])):
            mm.append(y["gid"])
    print("cross-check with scene_games.jsonl: %d common games, HOME_CUT (round, tile) mismatches %d %s" % (nchk, len(mm), mm[:5]))
    lay = {}
    for x in res.values():
        k = (x["version"], x["layout"], x["fire"] is not None)
        lay[k] = lay.get(k, 0) + 1
    print("store layout and FIRE seen, by our version: %s" % "; ".join(
        "v%s %s fire=%s %d" % (k[0], k[1], k[2], v) for k, v in sorted(lay.items())))
    oc = sum(1 for x in res.values() if x["own_corner_spikes"])
    print("games where we had any spike on our own 4x4 corners: %d of %d" % (oc, len(res)))
    print()

    def grp(x):
        if x["opp"] in WEAK4:
            return "weak4"
        if rank.get(x["opp_id"], 99) <= 8:
            return "top8"
        return "other"

    def ver(x):
        return {5: "v5(v4d)", 10: "v10(v11)"}.get(x["version"], "v-other")
    rows = list(res.values())
    sel = []
    for gl in ("all", "weak4", "top8", "top8 incl. Pantheon", "other"):
        for vl in ("all", "v5(v4d)", "v10(v11)", "v-other"):
            def f(x, gl=gl, vl=vl):
                gok = gl == "all" or grp(x) == gl or (gl == "top8 incl. Pantheon" and (grp(x) == "top8" or x["opp"] == "Pantheon"))
                return gok and (vl == "all" or ver(x) == vl)
            sel.append(("%s / %s" % (gl, vl), [x for x in rows if f(x)]))

    print("A0. games and cut scenes per row (all = wins and losses; L = losses only)")
    print("%-34s %6s %6s | %-15s %-15s %-15s | %-15s | %s" % (
        "rows", "games", "lost", "HOME_CUT games", "HOME_CUT in win", "HOME_CUT L", "window cuts", "window cuts per cut game (q1/med/q3)"))
    for lab, xs in sel:
        hc = [x for x in xs if x["cuts"]]
        inw = [x for x in hc if x["cuts"][0]["r"] <= x["window_end"]]
        wc = [[c for c in x["cuts"] if c["r"] <= x["window_end"]] for x in hc]
        print("%-34s %6d %6d | %-15s %-15s %-15s | %-15s | %s" % (
            lab, len(xs), sum(1 for x in xs if not x["won"]), pct(len(hc), len(xs)), pct(len(inw), len(hc)),
            pct(sum(1 for x in hc if not x["won"]), sum(1 for x in xs if not x["won"])),
            "%d" % sum(len(w) for w in wc), qs([len(w) for w in wc])))
    print("  HOME_CUT in win = HOME_CUT round <= window end (before FIRE and at or before the first drop to 0)")
    print()
    for title, pick in (("A1. HOME_CUT (our first cut of the game), all games with one", lambda x: x["cuts"][:1]),
                        ("A2. HOME_CUT, lost games only", lambda x: x["cuts"][:1] if not x["won"] else []),
                        ("A3. every cut inside the window (before FIRE, up to the first drop to 0), all games",
                         lambda x: [c for c in x["cuts"] if c["r"] <= x["window_end"]]),
                        ("A4. every cut inside the window, lost games only",
                         lambda x: [c for c in x["cuts"] if c["r"] <= x["window_end"]] if not x["won"] else [])):
        cut_header(title)
        for lab, xs in sel:
            print(cut_row(lab, [c for x in xs for c in pick(x)]))
        print("  spike/build/sp+bd/turret/other = class of the cut; w/spk = cuts with an attributed enemy spike (8-neighbour"
              " rule); spk d2 / d3+ / d<=1 = that spike's Chebyshev distance to our core block; st_spike = cuts the"
              " scene_table.py target-tile rule calls spike; M1 reach (d2) = cuts with an enemy spike at d2 / all cuts")
        print()
    print("A5. enemy spikes standing on our d2 ring (Chebyshev 2 of our core block), whole game and born inside the window")
    print("%-34s %6s | %-16s %6s %-12s %-14s %-10s | %-16s %6s %-12s" % (
        "rows", "games", "games with any", "spikes", "life q1/m/q3", "died<=16", "alive end", "games any (win)", "spikes", "life q1/m/q3"))
    for lab, xs in sel:
        ga = [x for x in xs if x["enemy_d2"]]
        sp = [s for x in xs for s in x["enemy_d2"]]
        dead = [s for s in sp if s["died"] is not None]
        gw = [x for x in xs if any(s["born"] <= x["window_end"] for s in x["enemy_d2"])]
        spw = [s for x in xs for s in x["enemy_d2"] if s["born"] <= x["window_end"]]
        print("%-34s %6d | %-16s %6d %-12s %-14s %-10s | %-16s %6d %-12s" % (
            lab, len(xs), pct(len(ga), len(xs)), len(sp), qs([s["life"] for s in dead]),
            pct(sum(1 for s in dead if s["life"] <= 16), len(dead)), "%d" % (len(sp) - len(dead)),
            pct(len(gw), len(xs)), len(spw), qs([s["life"] for s in spw if s["died"] is not None])))
    print("  life = died - born over the spikes that died (alive at the end counted apart); died<=16 = within 4 strikes of"
          " a spike period of 4 rounds (R-SPK-01), the reference of summary.md M1 (4)")
    print()
    print("A6. lifetime of the enemy d2 spikes that took part in a window cut (q1/median/q3, rounds; alive at end -> last round)")
    for lab, xs in sel:
        ls = [v for x in xs for c in x["cuts"] if c["r"] <= x["window_end"] for v in c["d2_spike_life"]]
        if lab.endswith("/ all"):
            print("  %-34s n %4d  %s" % (lab, len(ls), qs(ls)))
    print()
    print("A7. kind of the killed line tile and its distance to our core block (HOME_CUT, all games)")
    for lab, xs in sel:
        if not lab.endswith("/ all"):
            continue
        cs = [x["cuts"][0] for x in xs if x["cuts"]]
        kd, dd = {}, {}
        for c in cs:
            kd[c["kind"]] = kd.get(c["kind"], 0) + 1
            b = "d%d" % c["d_tile"] if c["d_tile"] <= 3 else "d4+"
            dd[b] = dd.get(b, 0) + 1
        print("  %-34s %s | tile %s" % (lab, ", ".join("%s %d" % kv for kv in sorted(kd.items())),
                                         ", ".join("%s %d" % (b, dd.get(b, 0)) for b in ("d1", "d2", "d3", "d4+"))))
    print()
    # geometry: the tiles the four corner spikes strike (their 8 neighbours) outside the core footprint, by distance
    core = (10, 10)
    cn = [(9, 9), (12, 9), (9, 12), (12, 12)]
    struck = set((c[0] + dx, c[1] + dy) for c in cn for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy)
    struck = set(p for p in struck if cheb_block(p, core) >= 1)
    byd = {}
    for p in struck:
        byd[cheb_block(p, core)] = byd.get(cheb_block(p, core), 0) + 1
    n1 = sum(1 for x in range(5, 17) for y in range(5, 17) if cheb_block((x, y), core) == 1)
    n2 = sum(1 for x in range(5, 17) for y in range(5, 17) if cheb_block((x, y), core) == 2)
    print("A8. geometry (open board): the 4 corner spikes strike %s tiles by distance %s; d1 ring %d tiles (4 of them the"
          " corners themselves), d2 ring %d tiles" % (len(struck), sorted(byd.items()), n1, n2))
    print("    so an enemy builder on any non-corner d1 tile or any d2 tile stands in their strike range. Cuts whose cutter"
          " stood there: spike at d2 OR attacking builder at d <= 2 (a builder on a corner tile would be on our spike's tile:"
          " impossible while it stands)")
    print("%-34s | %-16s %-16s | %-16s %-16s" % ("rows", "HOME_CUT all", "HOME_CUT lost", "window all", "window lost"))
    for lab, xs in sel:
        def inr(c):
            return c["spike_d"] == 2 or (c["builder_d"] is not None and c["builder_d"] <= 2)
        h = [x["cuts"][0] for x in xs if x["cuts"]]
        hl = [x["cuts"][0] for x in xs if x["cuts"] and not x["won"]]
        w = [c for x in xs for c in x["cuts"] if c["r"] <= x["window_end"]]
        wl = [c for x in xs if not x["won"] for c in x["cuts"] if c["r"] <= x["window_end"]]
        print("%-34s | %-16s %-16s | %-16s %-16s" % (lab, pct(sum(map(inr, h)), len(h)), pct(sum(map(inr, hl)), len(hl)),
                                                    pct(sum(map(inr, w)), len(w)), pct(sum(map(inr, wl)), len(wl))))
    print()
    oc = {}
    for x in rows:
        if x["own_corner_spikes"]:
            oc[x["version"]] = oc.get(x["version"], 0) + 1
    print("A9. games with any spike of ours on our own 4x4 corners, by our version: %s" % ", ".join(
        "v%d %d" % kv for kv in sorted(oc.items())))


if __name__ == "__main__":
    main()
