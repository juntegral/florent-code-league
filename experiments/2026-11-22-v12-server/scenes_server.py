#!/usr/bin/env python3
"""Server scenes of v12's two new switches, turret.hold and line.duel2 (docs/selection-argument-3.md 7 and 8, amended in
13.2 G5-G7; v12 = bots/v12 entry SHIP2 = server version 11; v11 = bots/v11 SHIP = server version 10). Definitions fixed
here before the first run. The same code runs on version 10 (the G6 baseline: run and committed before any version-11
game is read) and then on version 11.

  python3 -I experiments/2026-11-22-v12-server/scenes_server.py --version 10 > experiments/2026-11-22-v12-server/baseline_v10.txt
  python3 -I experiments/2026-11-22-v12-server/scenes_server.py --version 11 > experiments/2026-11-22-v12-server/scenes_v11.txt

Games: the deep-queue items of ops/deep_queue.jsonl with reason "candidate" and our_version V (version 10: the 42 band
games of the v11 verdict; version 11: v12's verdict games), joined with ops/results.jsonl. Every replay goes through
rr.open_game (tools/replay/holdout.py + graphfeat.refuse_holdout); the five sealed maps are refused again here by name.
ops/cache/match_info is not read. One process. "First six" = completion order (match completed_at, game number).

Replay reading: experiments/2026-11-21-v12-local/lr.py (read only), and the scene functions of
experiments/2026-11-21-v12-local/scene.py unchanged where they need no bot log (h1, l1, v2). Server games have no bot
log, so the duel placements of scene.py d1 ("ld duel spike" events) are replaced by their replay form below.

 H1 turret.hold behaviour, replay approximation (scene.py h1 unchanged): shots of one gunner of ours at the same enemy
    building (not a builder) in rounds s, s+1, s+2 where the target's HP at the end of s+1 is not below its HP at the end
    of s-1 ("third shots"). Section 7 registers this falsifier for local games (bot records); on the server the
    registered line is direction only (H2). Every third shot found in version 11 is read in the replay before it is
    called anything (a miss of the switch only if the replay shows the hold rule of 5.2 broken: two shots with no HP
    fall, then a third at the same target while no other source lowered it and no gun clock had passed).
 H2 turret.hold server direction (section 7): our gunner shots at an enemy gunner/sentinel/launcher, by h = enemy
    builders standing on an orthogonal neighbour of the target tile in that round (calc3e.py E1's definition): h = 0, 1,
    >= 2; games with a shot at h >= 2. Baseline (section 7, pooled): v11 123 shots in 4 games.
 L1 gunner kills (scene.py l1): enemy turrets removed with a gunner shot of ours at their tile in the 4 rounds up to the
    removal; per opponent. 13.2 G3 dropped the Leviathan 52 line; printed as material only.
 V2 turret.* result 2 (section 8, material only; registered for turret.verify + turret.hold together, and verify is
    not in v12): siege games (an enemy sentinel shot a core tile of ours: scene.py v2) and whether our core lived. First
    six siege games.
 D1 line.duel2 behaviour, replay form ("duel-shaped" spikes: experiments/2026-11-21-v10-local/scene.py's duel and
    calc3e.py E3): every spike of ours placed in round r with at least one enemy spike on its 8 neighbours that is alive
    in r and was placed before r. Per such spike: n_e = those enemy spikes (enemy spikes placed in the same round r are
    counted apart, as in scene.py d1); one row per (our spike, adjacent enemy spike) pair with: our heals on our spike's
    tile in (r, r+13], enemy heals on the enemy spike's tile in [r, r+14], rounds to the enemy spike's removal, whether
    our spike stood more than 14 rounds, "again" = an earlier spike of ours had already been placed beside the same
    enemy spike while it was alive, and "alerted" = the enemy spike's tile was carried as the home alert tile (squad
    word slot 11, valid bit 31, bits 19-24 / 25-30: bots/v12/comms.py pack_home_alert) in some round of [r-20, r]
    (a duel alert names the enemy spike's tile: bots/v12/homestate.py; heal / rebuild / ring alerts name our own or
    entrance tiles). Falsifier candidates (section 7): n_e >= 2; again. The replay form also catches spikes from the
    other build paths of v11 SHIP (the version-10 rows are the background rate), so every candidate in version 11 is
    read in the replay (alerted, frames) before it is called a miss.
    Result (section 8, material only): pairs whose enemy spike had no enemy heal in [r, r+14] ("unhealed"): enemy
    spike gone within 14 rounds and our spike standing 14 rounds after its build; healed pairs apart ("조건 밖").
    First six unhealed pairs in completion order (game order, then round).
 B  baselines and binomial tails (version 10 only, 13.2 G6): p0 for D1's result and V2; tails for n = 6 at p0 and at
    the alternatives of section 8 (0.8 for D1, 0.6 / 0.5 for V2); thresholds read with the cut the section 8 lines
    use: hit = the smallest k with P(X >= k | p0) <= 0.05, miss = the largest k with P(X <= k | alternative) <= 0.05,
    between = undecidable."""
import argparse
import collections
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-20-replay-reading"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-21-v12-local"))
import rr  # noqa: E402
import lr  # noqa: E402
import scene  # noqa: E402
decode = rr.decode

SEALED = {"sognefjord", "aland", "andoya", "gotland", "varanger"}
TUR = ("gunner", "sentinel", "launcher")


def read_jsonl(p):
    return [json.loads(l) for l in open(p) if l.strip()]


def games(version):
    res = {r["match_id"]: r for r in read_jsonl(os.path.join(ROOT, "ops", "results.jsonl"))}
    out = []
    for q in read_jsonl(os.path.join(ROOT, "ops", "deep_queue.jsonl")):
        if q.get("reason") != "candidate" or q.get("our_version") != version:
            continue
        r = res.get(q["match_id"])
        if r is None:
            continue
        g = next(x for x in r["games"] if x["n"] == q["game"])
        out.append({"gid": "%s_%s" % (q["match_id"], q["game"]), "match_id": q["match_id"], "n": q["game"],
                    "map": q["map"], "opponent": q["opp_team"], "opp_id": q["opp_team_id"],
                    "opp_version": q["opp_version"], "us": g["our_side"], "won": bool(g["we_won"]),
                    "win_condition": g.get("win_condition"), "completed_at": q["completed_at"], "status": q["status"]})
    out.sort(key=lambda x: (x["completed_at"], x["n"]))
    return out


def squad_alerts(path, us):
    """Alert tile (x, y) carried in our store slot 11 per round (None when not valid); carried forward."""
    rp = decode.read_replay(path)
    key = "a" if us == "A" else "b"
    out = []
    cur = None
    for turn in rp.get("turns", []):
        for u in turn.get("updates", []):
            if "update_players" in u:
                p = u["update_players"].get("players", {}).get(key)
                if p and p.get("communication") and len(p["communication"]) > 11:
                    cur = p["communication"][11] & 0xFFFFFFFF
        if cur is None or not (cur >> 31) & 1:
            out.append(None)
        else:
            out.append(((cur >> 19) & 63, (cur >> 25) & 63))
    return out


def h2(G, us, them):
    bots = [i for i, e in G["ents"].items() if e["team"] == them and e["kind"] == "builder_bot"]
    tgt = scene.by_tile(G, them, TUR)
    c = collections.Counter()
    cache = {}
    for f in G["fires"]:
        if f[1] != us or f[2] != "gunner":
            continue
        r, t = f[0], (f[5], f[6])
        if scene.at(G, tgt.get(t, ()), r) is None:
            continue
        if r not in cache:
            cache[r] = set(lr.bot_at(G, b, r) for b in bots if lr.alive(G["ents"][b], r))
        h = sum(1 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (t[0] + dx, t[1] + dy) in cache[r])
        c[min(h, 2)] += 1
    return dict(c)


def d1(G, us, them, alerts):
    E = G["ents"]
    esp = [(i, e) for i, e in E.items() if e["team"] == them and e["kind"] == "spike"]
    mine = sorted(((i, e) for i, e in E.items() if e["team"] == us and e["kind"] == "spike"), key=lambda x: (x[1]["born"], x[0]))
    core = G["cores"][us]
    seen = collections.Counter()
    out = []
    for i, e in mine:
        g = (e["x"], e["y"])
        r = e["born"]
        adj = [(j, f) for j, f in esp if lr.alive(f, r) and f["born"] < r and lr.cheb1((f["x"], f["y"]), g)]
        if not adj:
            continue
        same = sum(1 for j, f in esp if f["born"] == r and lr.cheb1((f["x"], f["y"]), g))
        oh = sum(1 for h in G["heals"] if h[2] == us and (h[3], h[4]) == g and r < h[0] <= r + 13)
        stand = e["died"] is None or e["died"] - r > 14
        for j, f in adj:
            t = (f["x"], f["y"])
            eh = sum(1 for h in G["heals"] if h[2] == them and (h[3], h[4]) == t and r <= h[0] <= r + 14)
            al = any(alerts[q] == t for q in range(max(0, r - 20), min(r + 1, len(alerts))))
            out.append({"r": r, "ours": g, "ours_id": i, "enemy": t, "enemy_id": j, "n_e": len(adj), "same_round": same,
                        "our_heals13": oh, "enemy_heals14": eh,
                        "gone": None if f["died"] is None else f["died"] - r, "ours_stand14": stand,
                        "ours_life": None if e["died"] is None else e["died"] - r, "again": seen[j] > 0,
                        "alerted": al, "d_core": lr.cheb_block(g, core)})
            seen[j] += 1
    return out


def binom_tail(n, p, k, upper):
    ks = range(k, n + 1) if upper else range(0, k + 1)
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in ks)


def tails(name, n, p0, alt):
    print("   %s: n = %d, p0 = %s" % (name, n, "%.3f" % p0 if p0 is not None else "none (no rows)"))
    if p0 is None:
        print("      no baseline: the line is undecidable (13.2 G6)")
        return
    hit = next((k for k in range(n + 1) if binom_tail(n, p0, k, True) <= 0.05), None)
    miss = max((k for k in range(n + 1) if binom_tail(n, alt, k, False) <= 0.05), default=None)
    for k in range(n + 1):
        print("      k=%d  P(X >= k | p0) %.4f | P(X <= k | %.2f) %.4f" % (k, binom_tail(n, p0, k, True), alt,
                                                                           binom_tail(n, alt, k, False)))
    print("      -> hit k >= %s, miss k <= %s, undecidable between (cut 0.05 on both sides)" % (hit, miss))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", type=int, required=True)
    a = ap.parse_args()
    V = a.version
    print("$ python3 -I experiments/2026-11-22-v12-server/scenes_server.py --version %d" % V)
    gs = games(V)
    rows = []
    refused = collections.Counter()
    for g in gs:
        if g["map"] in SEALED:
            refused["sealed map"] += 1
            continue
        try:
            path = rr.open_game(g)
        except rr.Refused as e:
            refused[str(e)[:60]] += 1
            continue
        G = lr.read(path)
        us = g["us"]
        them = "B" if us == "A" else "A"
        trip, hv = scene.h1(G, us, them)
        al = squad_alerts(path, us)
        row = dict(g, rounds=G["turns"], h1_triples=trip, h1_viol=hv, h2=h2(G, us, them), l1=scene.l1(G, us, them),
                   v2=scene.v2(G, us, them), d1=d1(G, us, them, al))
        rows.append(row)
    print("games %d (deep queue, candidate, our_version %d); read %d; refused %s" % (len(gs), V, len(rows), dict(refused)))
    print("by opponent: %s" % sorted(collections.Counter(g["opponent"] for g in rows).items()))
    print()
    print("== H1 turret.hold third shots (replay approximation; scene.py h1)")
    print("   triples %d, third shots with no HP fall %d, games with one %d" % (
        sum(r["h1_triples"] for r in rows), sum(len(r["h1_viol"]) for r in rows), sum(1 for r in rows if r["h1_viol"])))
    for r in rows:
        if r["h1_viol"]:
            print("   %s %-14s %-9s seat %s: %d -> %s" % (r["gid"], r["opponent"][:14], r["map"], r["us"], len(r["h1_viol"]),
                                                      [(v[0], v[1], v[2], v[3], v[4], v[5]) for v in r["h1_viol"][:8]]))
    print()
    print("== H2 turret.hold server direction: our gunner shots at enemy gunner/sentinel/launcher by h")
    tot = collections.Counter()
    for r in rows:
        tot.update(r["h2"])
    print("   shots %d: h=0 %d, h=1 %d, h>=2 %d | games with a shot at h>=2: %d (W %d)" % (
        sum(tot.values()), tot.get(0, 0), tot.get(1, 0), tot.get(2, 0),
        sum(1 for r in rows if r["h2"].get(2, 0)), sum(1 for r in rows if r["h2"].get(2, 0) and r["won"])))
    for op in sorted(set(r["opponent"] for r in rows)):
        c = collections.Counter()
        for r in rows:
            if r["opponent"] == op:
                c.update(r["h2"])
        print("   %-22s shots %4d: h=0 %4d, h=1 %4d, h>=2 %4d" % (op[:22], sum(c.values()), c.get(0, 0), c.get(1, 0), c.get(2, 0)))
    print()
    print("== L1 gunner kills of enemy turrets (material; 13.2 G3 dropped the Leviathan line)")
    for op in sorted(set(r["opponent"] for r in rows)):
        X = [r for r in rows if r["opponent"] == op]
        print("   %-22s games %d won %d gunner kills %d" % (op[:22], len(X), sum(r["won"] for r in X), sum(r["l1"] for r in X)))
    print()
    print("== V2 siege games (an enemy sentinel shot our core) and core kept (material only)")
    S = [r for r in rows if r["v2"]]
    print("   siege games %d, core lived %d; first six: %s -> kept %d" % (
        len(S), sum(r["v2"]["core_lived"] for r in S),
        [(r["gid"][:8], r["map"], r["v2"]["core_lived"]) for r in S[:6]], sum(r["v2"]["core_lived"] for r in S[:6])))
    p_v2 = (sum(r["v2"]["core_lived"] for r in S) / float(len(S))) if S else None
    print()
    print("== D1 line.duel2: duel-shaped spikes of ours (replay form)")
    P = [dict(d, gid=r["gid"], opponent=r["opponent"], map=r["map"], seat=r["us"]) for r in rows for d in r["d1"]]
    sp = {}
    for d in P:
        sp.setdefault((d["gid"], d["ours_id"]), d)
    print("   duel-shaped spikes %d, pairs %d | spikes with n_e >= 2: %d | pairs 'again': %d | spikes with an enemy spike "
          "placed the same round: %d | pairs alerted: %d" % (
              len(sp), len(P), sum(1 for d in sp.values() if d["n_e"] >= 2), sum(1 for d in P if d["again"]),
              sum(1 for d in sp.values() if d["same_round"]), sum(1 for d in P if d["alerted"])))
    print("   spikes healed >= 3 times by us in 13 rounds: %d of %d" % (sum(1 for d in sp.values() if d["our_heals13"] >= 3), len(sp)))
    for d in P:
        print("   %s %-14s %-9s %s r%-4d ours %s enemy %s n_e %d same %d d_core %d heals ours(13) %d enemy(14) %d gone %s "
              "ours_stand14 %s life %s alerted %s%s%s" % (
                  d["gid"], d["opponent"][:14], d["map"], d["seat"], d["r"], d["ours"], d["enemy"], d["n_e"], d["same_round"],
                  d["d_core"], d["our_heals13"], d["enemy_heals14"], d["gone"], d["ours_stand14"], d["ours_life"],
                  d["alerted"], " N_E>=2" if d["n_e"] >= 2 else "", " AGAIN" if d["again"] else ""))
    U = [d for d in P if d["enemy_heals14"] == 0]
    Hd = [d for d in P if d["enemy_heals14"] > 0]
    ok = [d for d in U if d["gone"] is not None and d["gone"] <= 14 and d["ours_stand14"]]
    print("   result: unhealed pairs %d, enemy gone <= 14 and ours stands %d | healed pairs (out of conditions) %d" % (
        len(U), len(ok), len(Hd)))
    f6 = U[:6]
    print("   first six unhealed pairs: %s -> %d" % (
        [(d["gid"][:8], d["map"], d["r"]) for d in f6],
        sum(1 for d in f6 if d["gone"] is not None and d["gone"] <= 14 and d["ours_stand14"])))
    p_d1 = (len(ok) / float(len(U))) if U else None
    print()
    print("== S safety: games won %d of %d" % (sum(r["won"] for r in rows), len(rows)))
    if V == 10:
        print()
        print("== B baselines from version 10 only (13.2 G6) and binomial tails")
        print("   D1 result p0 = %s (%d/%d unhealed pairs)" % (p_d1, len(ok), len(U)))
        print("   V2 core kept p0 = %s (%d/%d siege games)" % (p_v2, sum(r["v2"]["core_lived"] for r in S), len(S)))
        tails("D1 duel pairs won (hit = many)", 6, p_d1, 0.8)
        tails("V2 core kept in siege games (hit = many)", 6, p_v2, 0.6)
    with open(os.path.join(HERE, "scenes_v%d.jsonl" % V), "w") as fh:
        for r in rows:
            fh.write(json.dumps(r, sort_keys=True, default=str) + "\n")
    print("rows written to scenes_v%d.jsonl" % V)
    print("EXIT lines: none")


if __name__ == "__main__":
    main()
