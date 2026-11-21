#!/usr/bin/env python3
"""(Copy of experiments/2026-11-21-v10-server/diag_server.py run on v11 = server version 10; definitions unchanged.)
Diagnosis of three readings of verdict_tables.txt on the server games (definitions fixed before this run):
 (a) hits inside core vision (no spike at the first hit) with no alert carried within 3 rounds: other alert tiles carried in
     [r0, r0+3] (the core carries one pair per round in turn: bots/v10/homestate.py make_alerts, carry = pairs[r % n]),
     an enemy spike within Chebyshev 1 of the tile in [r0, r0+3], the tile killed within 3 rounds, a heal of ours on the
     tile in [r0, r0+1] (a heal in the same round hides the HP drop the core reads, experiments/2026-11-21-v10-local/report.md
     "남은 것" 1), cls already != INTACT at r0 - 1.
 (b) healed hit episodes later killed: at the kill round rk, our builders orthogonally beside the tile in rk-1 (a heal reaches
     orthogonal tiles only, doc:1028), our heals on the tile in [rk-4, rk], enemy builder attacks on the tile per round in
     [rk-4, rk] (k), enemy spike / turret shots at the tile in [rk-4, rk]. "attached" = a heal of ours on the tile in
     [rk-4, rk] and a builder of ours beside it at rk-1. A rule-arithmetic contradiction (section 8 row 2) = attached,
     no spike or turret shot in [rk-4, rk], max k <= 2, and healers >= ceil(k/2) in each of those rounds.
 (c) alert episodes with no cause found on the tile in [ra-4, ra]: the last damage to a building of ours on that tile
     before ra, what stands there at ra.
  python3 -I experiments/2026-11-21-v11-server/diag_v11.py experiments/2026-11-21-v11-server/scene_v11.jsonl > diag_v11.txt"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-20-replay-reading"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-21-v10-local"))
import rr  # noqa: E402
import scene  # noqa: E402

decode = rr.decode
rows = [json.loads(l) for l in open(sys.argv[1])]
v10 = [s for s in rows if s["meta"]["version"] == 10]   # v11 (server version 10); name kept from the v10 copy
A = {"rotation": 0, "spike_later": 0, "killed3": 0, "healed_same": 0, "cls_already": 0, "none": 0}
outA, outB, outC = [], [], []
for s in v10:
    g = s["meta"]
    miss = [e for e in s["hits"] if e["vis"] and not e["spike"] and (e["alert_delay"] is None or e["alert_delay"] > 3)]
    hk = [e for e in s["hits"] if e["heals"] and e["killed"] is not None]
    nc = [a for a in s["alert_eps"] if a["cause"] == ["none"]]
    if not (miss or hk or nc):
        continue
    path = rr.open_game(g)
    rp = decode.read_replay(path)
    D = decode.decode(path, with_entities=True)
    us = g["us"]
    them = "B" if us == "A" else "A"
    st = scene.store_series(rp, us)
    N = len(st)
    ev_by = {}
    for ev in D["events"]:
        ev_by.setdefault(ev[0], []).append(ev)
    life = {lf["id"]: lf for lf in D["lifetimes"]}
    ours = [lf for lf in D["lifetimes"] if lf["team"] == us and lf["kind"] == "builder_bot"]

    def pos_at(bid, r):
        lf = life[bid]
        x, y = lf["x"], lf["y"]
        for pr, px, py in lf.get("path", []):
            if pr > r:
                break
            x, y = px, py
        return x, y

    def alive(lf, r):
        return lf["born"] <= r and (lf["died"] is None or lf["died"] > r)
    spikes = {}
    for ev in D["events"]:
        if ev[1] == "place" and ev[3] == them and ev[4] == "spike":
            spikes[ev[2]] = [ev[0], None, ev[5], ev[6]]
        elif ev[1] == "remove" and ev[3] == them and ev[4] == "spike" and ev[2] in spikes:
            spikes[ev[2]][1] = ev[0]

    def spike_near(x, y, a, b):
        return any(p <= b and (q is None or q > a) and abs(sx - x) <= 1 and abs(sy - y) <= 1 for p, q, sx, sy in spikes.values())
    tag = "%s %s %s#%s" % (g["opponent"][:9], g["map"], g["match_id"][:8], g["n"])
    for e in miss:
        r0 = e["r0"]
        T = (e["x"], e["y"])
        other = set()
        for r in range(r0, min(N, r0 + 4)):
            v = st[r][11]
            if (v >> 31) & 1:
                t = ((v >> 19) & 63, (v >> 25) & 63)
                if t != T:
                    other.add(t)
        why = []
        if spike_near(T[0], T[1], r0, r0 + 3):
            why.append("spike_later")
        if e["killed"] is not None and e["killed"] - r0 <= 3:
            why.append("killed3")
        if any(ev[1] == "heal" and ev[3] == us and (ev[6], ev[7]) == T for r in (r0, r0 + 1) for ev in ev_by.get(r, [])):
            why.append("healed_same")
        if other:
            why.append("rotation")
        if r0 > 0 and (st[r0 - 1][0] >> 27) & 3:
            why.append("cls_already")
        for w in why or ["none"]:
            A[w] += 1
        outA.append((tag, T, r0, e["kind"], e["alert_delay"], e["killed"], why, sorted(other)[:4]))
    for e in hk:
        rk = e["killed"]
        T = (e["x"], e["y"])
        heals = [(ev[0], ev[2]) for r in range(rk - 4, rk + 1) for ev in ev_by.get(r, []) if ev[1] == "heal" and ev[3] == us and (ev[6], ev[7]) == T]
        ks = [sum(1 for ev in ev_by.get(r, []) if ev[1] == "attack" and ev[3] == them and (ev[6], ev[7]) == T) for r in range(rk - 4, rk + 1)]
        shots = sorted(set(ev[3] for r in range(rk - 4, rk + 1) for ev in ev_by.get(r, []) if ev[1] == "fire" and ev[2] == them
                           and ((ev[6], ev[7]) == T or (ev[3] == "spike" and max(abs(ev[4] - T[0]), abs(ev[5] - T[1])) <= 1))))
        beside = [lf["id"] for lf in ours if alive(lf, rk - 1) and abs(pos_at(lf["id"], rk - 1)[0] - T[0]) + abs(pos_at(lf["id"], rk - 1)[1] - T[1]) == 1]
        attached = bool(heals) and bool(beside)
        contra = attached and not shots and max(ks) <= 2 and all(
            len(set(h for r2, h in heals if r2 == r)) >= -(-k // 2) for r, k in zip(range(rk - 4, rk + 1), ks) if k)
        outB.append((tag, T, e["kind"], e["r0"], rk, "attached" if attached else "not attached", "k per round %s" % ks,
                     "heals in [rk-4,rk] %d by %d" % (len(heals), len(set(h for r, h in heals))), "beside %d" % len(beside),
                     "shots %s" % shots, "RULE CONTRADICTION" if contra else ""))
    for a in nc:
        ra = a["r"]
        T = tuple(a["tile"])
        lastd = None
        for r in range(ra, -1, -1):
            if any(ev[1] == "damage" and ev[3] == us and (ev[5], ev[6]) == T for ev in ev_by.get(r, [])):
                lastd = r
                break
        lasta = None
        for r in range(ra, -1, -1):
            if any(ev[1] in ("attack", "fire") and (ev[6], ev[7]) == T for ev in ev_by.get(r, [])):
                lasta = r
                break
        reps = []
        for r in range(max(0, ra - 6), ra + 1):
            for sl in (12, 13):
                v = st[r][sl]
                if (v >> 12) & 15 == 6 and (v & 63, (v >> 6) & 63) == T:
                    reps.append((r, (v >> 16) & 63, (v >> 22) & 7))
        outC.append((tag, T, ra, "resp %d" % a["resp"], "last damage on tile r%s" % lastd, "last attack/shot at tile r%s" % lasta,
                     "R_THREAT reports (round, sender, status) %s" % sorted(set(reps))[:4]))
print("(a) hits in core vision without an alert within 3 rounds: %d; reasons (several can apply) %s" % (len(outA), A))
for x in outA:
    print("   ", x)
print("\n(b) healed then killed: %d (attached at the kill %d; rule contradictions %d)" % (
    len(outB), sum(1 for x in outB if x[5] == "attached"), sum(1 for x in outB if x[-1])))
for x in outB:
    print("   ", x)
print("\n(c) alert episodes with no cause found: %d" % len(outC))
for x in outC:
    print("   ", x)
