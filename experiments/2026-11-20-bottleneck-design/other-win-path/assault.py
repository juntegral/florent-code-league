#!/usr/bin/env python3
"""What a zero-voltium core assault (builders hitting the core, 2 Ti -> 2 damage, R-ATK-03) would meet and what it has
done in the record. Same 180 non-held-out band combat games of submission 5 as endings.py (links_rows.jsonl; held-out rows
skipped, never decoded). From tools/replay/decode.py events only.

(a) THEIR core as a target at r100/r200/r400/r700: of the 8 tiles orthogonally next to the 2x2 core (the only tiles a
    builder can hit it from, doc:1016), how many are not wall / not blocked by a building that blocks movement
    (harvester, barrier, turret; doc:1376) and not in reach of one of their spikes (Chebyshev 1, R-SPK-01); their turret
    counts; their heals on their own core over the game.
(b) OUR core as their target: builder attacks on our core footprint (count, first/last round), sentinel/gunner shots on
    it, our heals on it, and how the core died.
Usage: python3 -I experiments/2026-11-20-bottleneck-design/other-win-path/assault.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
import holdout  # noqa: E402

SCR = os.environ.get("FLORENT_SCRATCH") or "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/florent/replays/"
CP = (100, 200, 400, 700)
BLOCK = ("harvester", "barrier", "gunner", "sentinel", "launcher", "spike")


def orth(c):
    x, y = c
    return [(x, y - 1), (x + 1, y - 1), (x, y + 2), (x + 1, y + 2), (x - 1, y), (x - 1, y + 1), (x + 2, y), (x + 2, y + 1)]


def med(v):
    v = sorted(x for x in v if x is not None)
    return v[len(v) // 2] if v else None


def one(g, H):
    D = decode.decode(os.path.join(SCR, "%s_game_%s.replay26" % (g["match_id"], g["game"])))
    hd = D["header"]
    W, Hh = hd["width"], hd["height"]
    rows = hd["rows"]
    cores = {c["team"]: tuple(c["pos"]) for c in hd["cores"]}
    us = g["seat"]
    th = "B" if us == "A" else "A"
    N = len(D["rounds"])
    fp = {t: {(cores[t][0] + dx, cores[t][1] + dy) for dx in (0, 1) for dy in (0, 1)} for t in "AB"}
    ents = {}
    snap = {}
    rec = {k: g[k] for k in ("match_id", "game", "map", "opponent", "seat", "won", "win_condition", "go", "fire")}
    rec["N"] = N
    rec["dist"] = abs(cores["A"][0] - cores["B"][0]) + abs(cores["A"][1] - cores["B"][1])
    att = {t: [] for t in "AB"}          # builder attacks ON team t's core
    shots = {t: {} for t in "AB"}        # turret shots ON team t's core by kind
    heals = {t: 0 for t in "AB"}         # heals BY team t on its own core
    cp = list(CP)

    def take(r):
        tiles = []
        for (x, y) in orth(cores[th]):
            if not (0 <= x < W and 0 <= y < Hh) or rows[y][x] == "1":
                continue
            tiles.append((x, y))
        blocked = {(e[1], e[2]) for e in ents.values() if e[0] in BLOCK}
        spikes = [(e[1], e[2]) for e in ents.values() if e[0] == "spike" and e[3] == th]
        free = [t for t in tiles if t not in blocked]
        safe = [t for t in free if not any(abs(t[0] - sx) <= 1 and abs(t[1] - sy) <= 1 for (sx, sy) in spikes)]
        kc = {}
        for e in ents.values():
            if e[3] == th and e[0] in ("spike", "sentinel", "gunner", "barrier", "launcher"):
                kc[e[0]] = kc.get(e[0], 0) + 1
        near_spk = sum(1 for (sx, sy) in spikes if min(max(abs(sx - cx), abs(sy - cy)) for (cx, cy) in fp[th]) <= 2)
        snap[str(r)] = {"open": len(tiles), "free": len(free), "safe": len(safe), "their": kc, "spikes_near_core": near_spk}
    for e in D["events"]:
        r, k = e[0], e[1]
        while cp and r > cp[0]:
            take(cp.pop(0))
        if k == "place":
            ents[e[2]] = (e[4], e[5], e[6], e[3])
        elif k == "remove":
            ents.pop(e[2], None)
        elif k == "attack":
            for t in "AB":
                if e[3] != t and (e[6], e[7]) in fp[t]:
                    att[t].append(r)
        elif k == "fire" and e[2]:
            for t in "AB":
                if e[2] != t and (e[6], e[7]) in fp[t]:
                    shots[t][e[3]] = shots[t].get(e[3], 0) + 1
        elif k == "heal":
            if (e[6], e[7]) in fp[e[3]]:
                heals[e[3]] += 1
    while cp and N - 1 >= cp[0]:
        take(cp.pop(0))
    rec["snap"] = snap
    rec["on_us"] = {"builder_attacks": len(att[us]), "first": att[us][0] if att[us] else None, "last": att[us][-1] if att[us] else None,
                    "shots": shots[us], "our_heals": heals[us]}
    rec["on_them"] = {"builder_attacks": len(att[th]), "shots": shots[th], "their_heals": heals[th]}
    rec["us_core_min"] = min(rw[us]["core_hp"] for rw in D["rounds"])
    return rec


def main():
    H = holdout.Holdout(ROOT)
    out = []
    for line in open(os.path.join(HERE, "links_rows.jsonl")):
        g = json.loads(line)
        if "held_out" in g or g.get("mode") == "eco" or "go" not in g or H.why(g["match_id"], g["map"], g["opponent_id"]):
            continue
        out.append(one(g, H))
    with open(os.path.join(HERE, "assault.jsonl"), "w") as fh:
        for r in out:
            fh.write(json.dumps(r, sort_keys=True) + "\n")
    opps = sorted(set(r["opponent"] for r in out))
    print("games %d" % len(out))
    print("\n[a] THEIR core as a builder target. per opponent and round: games alive | median tiles open (not wall) / free (no blocking building) / safe (free and out of their spikes' reach) | games with safe >= 4 | games with safe == 0 | median their spikes within 2 of their core, sentinels, gunners")
    for o in opps:
        for c in CP:
            rs = [r["snap"][str(c)] for r in out if r["opponent"] == o and str(c) in r["snap"]]
            if not rs:
                continue
            print("  %-22s r%-4d n %2d | open %s free %s safe %s | safe>=4: %2d  safe==0: %2d | spikes near core %s, sentinels %s, gunners %s, barriers %s" % (
                o, c, len(rs), med([s["open"] for s in rs]), med([s["free"] for s in rs]), med([s["safe"] for s in rs]),
                sum(1 for s in rs if s["safe"] >= 4), sum(1 for s in rs if s["safe"] == 0),
                med([s["spikes_near_core"] for s in rs]), med([s["their"].get("sentinel", 0) for s in rs]),
                med([s["their"].get("gunner", 0) for s in rs]), med([s["their"].get("barrier", 0) for s in rs])))
    print("\n[a2] their heals on their own core: games with any, by opponent; and in games where we shot their core")
    for o in opps:
        rs = [r for r in out if r["opponent"] == o]
        hit = [r for r in rs if r["on_them"]["shots"]]
        print("  %-22s games %2d with their core heal %2d | games we shot their core %2d: they healed in %2d, median heals %s; we won %d of those" % (
            o, len(rs), sum(1 for r in rs if r["on_them"]["their_heals"]), len(hit), sum(1 for r in hit if r["on_them"]["their_heals"]),
            med([r["on_them"]["their_heals"] for r in hit]), sum(1 for r in hit if r["won"])))
    print("  our builder attacks on their core, all games: %d" % sum(r["on_them"]["builder_attacks"] for r in out))
    print("\n[b] OUR core as their target: games where their builders hit our core")
    for o in opps:
        rs = [r for r in out if r["opponent"] == o and r["on_us"]["builder_attacks"]]
        if not rs:
            print("  %-22s none" % o)
            continue
        print("  %-22s games %d" % (o, len(rs)))
        for r in sorted(rs, key=lambda r: -r["on_us"]["builder_attacks"]):
            u = r["on_us"]
            print("     %-9s %s end r%-4d %-18s attacks %4d (r%s-r%s, %.1f/round) turret shots %s our heals %d core min %d" % (
                r["map"], "W" if r["won"] else "L", r["N"] - 1, r["win_condition"], u["builder_attacks"], u["first"], u["last"],
                u["builder_attacks"] / max(1, u["last"] - u["first"] + 1), u["shots"], u["our_heals"], r["us_core_min"]))


if __name__ == "__main__":
    main()
