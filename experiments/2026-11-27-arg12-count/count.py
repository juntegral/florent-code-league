#!/usr/bin/env python3
"""arg12 count (stage 2, count first, no verdict): in our v20 / v27 games against the five pinned opponents on the seven readable maps
(games.json from inventory.py; held-out games and sealed / verdict maps were dropped there before any decode, and refuse_holdout is
called again here with both team ids before each decode), how often each candidate trigger of the bundle "공격 가시" is true, what our
builder meets in the enemy's economy, and what a raider would cost us. Decode helpers: Game of experiments/2026-11-26-arg11-count/
spike_count.py (alive = born <= r and (died is None or died > r); state after round r; cause = losstag rule), RMAX raised to 1000.

S = our side, E = the opponent. Definitions (rule ids from rules/register.jsonl):
  target (E Ti harvester with a free ring tile): an E harvester on a Ti ore tile alive at r with >= 1 of its 8 neighbours in the map,
    not wall / void, no building of either team (R-BLD-04; a mine is a building), outside E's core 4x4 block (R-SPK-02). "safe" = that
    free tile is not at Chebyshev 1 of a live E spike (our spike and our standing builder there would be struck, R-SPK-01/03).
    "known" = the harvester tile was inside S's vision at some round in [born, r] (builder r2 20, core r2 36 from the nearest core tile,
    turrets: arg11 VIS; walls do not block, R-VIS-01).
  defence near a target at r: E mines within Chebyshev 2 (R-MIN-01: hidden, but can_build_barrier is False on the tile), E spikes within
    Chebyshev 2, a free ring tile on a live E gunner / sentinel line (Game.on_line), E builders within Chebyshev 2.
  E zone: a tile within Chebyshev 3 of a live E harvester / conveyor / splitter and strictly nearer (Chebyshev to the 2x2 block) to E's
    core than to ours.
  spike-ready round (trigger of "spike on the way"): one of our builders stands on an orthogonal neighbour of a free ring tile of a live E
    Ti harvester (a spike is built on an orthogonally adjacent tile, docs/florent-docs.md:1774) and that tile is not in our core block.
  idle round: a round of a living builder of ours (born+1 .. death-1) with no move (lifetimes path) and no build / attack / heal event.
  cost: our scale = 100 + the scale shares of our living non-core entities (docs/florent-docs.md:1334: conveyor / splitter / barrier /
    mine 1, harvester 5, launcher / spike 10, builder / gunner / sentinel 20); spike cost floor(20 x scale / 100), harvester the same
    (base 20 each, docs/florent-docs.md:1708 and pkg2-count model, checked there against the decoded balance).
  launcher near a target: a live E launcher within Chebyshev 2 of the harvester (a builder of ours standing on a free ring tile can then
    be at Chebyshev 1 of it, the pickup range, docs/florent-docs.md:1100; register R-LAU-05, unprobed).
  connected Ti harvesters (r100, r150): Ti harvesters on a live harvester -> core path (Game.live_line, the lever's measure).
  raid-rule tile (snapshots): bots/v15/spikes.py raid_rule on the true state: free, outside E's core 4x4 block, >= 2 live E harvester /
    conveyor / splitter at Chebyshev 1, not at Chebyshev 1 of a live E spike. rule-ready round: one of our builders in E's half stands
    orthogonally next to such a tile and the Ti gate holds (the trigger of "spike on the way" with the raid rule).
  launcher-adjacent round: a round a builder of ours ends at Chebyshev 1 of a live E launcher (pickup range). thrown: a builder of ours
    whose tile changed by more than one step in a round, with a live E launcher at Chebyshev 1 of its tile the round before.
  Ti gate: our Ti after round r >= spike cost + harvester cost (model above). ready-with-gate rounds: spike-ready rounds where it holds.
  naming proxy (model): first round <= 150 with an E Ti harvester alive, the Ti gate, and one of our builders idle >= 3 rounds in a row.
  E OFF spike (against us): an E spike with an S harvester / conveyor / splitter alive at Chebyshev 1 at b-1 (topteam-count README A0).
    Its placer = the E builder of the build_action on that tile in round b.
Usage: FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-arg12-count/count.py > experiments/2026-11-27-arg12-count/count_log.txt
Writes rows.jsonl.gz (one row per game)."""
import gzip
import json
import os
import sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-26-arg11-count"))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import graphfeat as G  # noqa: E402
import spike_count as SC  # noqa: E402

SC.RMAX = 1000
OUR = json.load(open(os.path.join(ROOT, "ops", "config.json")))["our_team_id"]
FORBID = {"sognefjord", "aland", "andoya", "gotland", "varanger", "lofoten", "samso", "inari"}
SNAP = (30, 50, 100, 150, 300)
ECON = ("harvester", "conveyor", "splitter")
SHARE = {"conveyor": 1, "splitter": 1, "barrier": 1, "mine": 1, "harvester": 5, "launcher": 10, "spike": 10,
         "builder_bot": 20, "gunner": 20, "sentinel": 20}
cheb = SC.cheb


def blockd(core, p):
    return min(cheb(p, q) for q in core) if core else 99


def run(sel):
    G.refuse_holdout(sel["path"], sel["map"], sel["opp_id"])
    G.refuse_holdout(sel["path"], sel["map"], OUR)
    assert sel["map"] not in FORBID
    g = SC.Game(sel["path"])
    S = sel["seat"]
    E = SC.other(S)
    R = g.R
    coreS, coreE = g.core[S], g.core[E]
    lifeE = [l for l in g.life if l["team"] == E]
    lifeS = [l for l in g.life if l["team"] == S]
    harvE = [l for l in lifeE if l["kind"] == "harvester" and g.env((l["x"], l["y"])) == G.ORE_TI]
    spikesE = [l for l in lifeE if l["kind"] == "spike"]
    minesE = [l for l in lifeE if l["kind"] == "mine"]
    launE = [l for l in lifeE if l["kind"] == "launcher"]
    tiS = [rw[S]["titanium"] for rw in g.D["rounds"]]

    def scale_at(r):
        return 100 + sum(SHARE.get(l["kind"], 0) for l in lifeS if l["kind"] != "core" and g.alive(l, r))
    scl = {}

    def gate(r):
        """our Ti >= spike cost + harvester cost (both floor(20 x scale), model) after round r"""
        if r not in scl:
            scl[r] = 20 * scale_at(r) // 100
        return r < len(tiS) and tiS[r] >= 2 * scl[r]
    botsE = g.bots[E]
    botsS = g.bots[S]

    def free(q, r):
        e = g.env(q)
        if e is None or e in (G.WALL, G.VOID) or q in coreE or q in coreS or q in g.block[E]:
            return False
        return g.bld(q, r) is None

    def espike_near(q, r, d=1):
        return any(g.alive(l, r) and cheb((l["x"], l["y"]), q) <= d for l in spikesE)

    # first round each E Ti harvester was in our vision
    known = {}
    for h in harvE:
        p = (h["x"], h["y"])
        end = min(R, h["died"] - 1 if h["died"] is not None else R, 300)
        for r in range(h["born"], end + 1):
            if g.visible(S, p, r):
                known[h["id"]] = r
                break
    econE = [l for l in lifeE if l["kind"] in ECON]
    occE = {}
    for l in econE:
        occE.setdefault((l["x"], l["y"]), []).append(l)
    row = {k: sel[k] for k in ("match_id", "game", "map", "seat", "opp_name", "version", "kind")}
    row["rounds"] = g.N - 1
    snaps = {}
    for r in SNAP:
        if r > R:
            continue
        hs = [h for h in harvE if g.alive(h, r)]
        tg, tgsafe, tgknown, mines2, mine_h, spk2, gun, eb2, ages, dE, dS, lau2 = 0, 0, 0, 0, 0, 0, 0, 0, [], [], [], 0
        for h in hs:
            p = (h["x"], h["y"])
            fr = [p2 for p2 in ((p[0] + dx, p[1] + dy) for dx, dy in G.N8) if free(p2, r)]
            if not fr:
                continue
            tg += 1
            ages.append(r - h["born"])
            dE.append(blockd(coreE, p))
            dS.append(blockd(coreS, p))
            if any(not espike_near(q, r) for q in fr):
                tgsafe += 1
            if known.get(h["id"]) is not None and known[h["id"]] <= r:
                tgknown += 1
            m = sum(1 for l in minesE if g.alive(l, r) and cheb((l["x"], l["y"]), p) <= 2)
            mines2 += m
            mine_h += 1 if m else 0
            spk2 += 1 if espike_near(p, r, 2) else 0
            if any(g.on_line(E, q, r)[0] or g.on_line(E, q, r)[1] for q in fr):
                gun += 1
            if any(g.alive(b, r) and g.bpos[b["id"]].get(r) and cheb(g.bpos[b["id"]][r], p) <= 2 for b in botsE):
                eb2 += 1
            if any(g.alive(l, r) and cheb((l["x"], l["y"]), p) <= 2 for l in launE):
                lau2 += 1
        # raid-rule tiles (bots/v15/spikes.py raid_rule on the true state): free, outside E's core 4x4 block, >= 2 live E chain
        # buildings (harvester / conveyor / splitter) at Chebyshev 1, not at Chebyshev 1 of a live E spike
        cand = set()
        for l in lifeE:
            if l["kind"] in ECON and g.alive(l, r):
                for dx, dy in G.N8:
                    cand.add((l["x"] + dx, l["y"] + dy))
        rt, rth, rtd = 0, 0, []
        for q in cand:
            if not free(q, r) or espike_near(q, r):
                continue
            nb = [e2 for dx, dy in G.N8 for e2 in occE.get((q[0] + dx, q[1] + dy), ()) if g.alive(e2, r)]
            if len(nb) >= 2:
                rt += 1
                rth += 1 if any(e2["kind"] == "harvester" for e2 in nb) else 0
                rtd.append(blockd(coreE, q))
        snaps[r] = {"rule_tiles": rt, "rule_tiles_h": rth, "rule_dE_min": min(rtd) if rtd else None,
                    "ti_alive": len(hs), "targets": tg, "safe": tgsafe, "known": tgknown, "mines2": mines2, "mine_h": mine_h,
                    "spike2": spk2, "gunline": gun, "ebot2": eb2, "launch2": lau2,
                    "e_launchers": sum(1 for l in launE if g.alive(l, r)), "age_med": sorted(ages)[len(ages) // 2] if ages else None,
                    "dE_med": sorted(dE)[len(dE) // 2] if dE else None, "dS_med": sorted(dS)[len(dS) // 2] if dS else None,
                    "ti": g.D["rounds"][r][S]["titanium"] if r < len(g.D["rounds"]) else None}
        if r in (100, 150):
            for T, key in ((E, "e_conn_ti"), (S, "s_conn_ti")):
                live = g.live_line(T, r)
                snaps[r][key] = sum(1 for l in g.life if l["team"] == T and l["kind"] == "harvester" and g.alive(l, r)
                                    and g.env((l["x"], l["y"])) == G.ORE_TI and (l["x"], l["y"]) in live)
        # our cost scale and spike / harvester cost at r
        sc = 100 + sum(SHARE.get(l["kind"], 0) for l in lifeS if l["kind"] != "core" and g.alive(l, r))
        snaps[r]["scale"] = sc
        snaps[r]["spike_cost"] = 20 * sc // 100
    row["snaps"] = snaps
    row["first_target"] = min((r for r in range(0, min(R, 300) + 1)
                               if any(g.alive(h, r) for h in harvE)), default=None)
    row["first_known"] = min(known.values()) if known else None
    # our builders: E zone, spike-ready rounds, deaths, idle
    harvE_t = {}
    for h in harvE:
        harvE_t.setdefault((h["x"], h["y"]), []).append(h)
    acts = {}
    for e in g.ev:
        if e[1] in ("build_action", "attack", "heal"):
            acts.setdefault(e[2], set()).add(e[0])
    bots = []
    for l in botsS:
        pos = g.bpos[l["id"]]
        moves = set(p[0] for p in l.get("path", []))
        first_zone, zone_r, ready, ready_r = None, {150: 0, 300: 0, 1000: 0}, {150: 0, 300: 0, 1000: 0}, None
        readyg, readyg_r, runs = {150: 0, 300: 0, 1000: 0}, None, {}
        ladj, thrown, prevq = {150: 0, 300: 0, 1000: 0}, {150: 0, 300: 0, 1000: 0}, None
        rr_, rr_first = {150: 0, 300: 0, 1000: 0}, None
        idle150, run_, maxrun = 0, 0, 0
        for r in sorted(pos):
            q = pos[r]
            if r <= 150 and l["born"] < r and (l["died"] is None or r < l["died"]):
                if r not in moves and r not in acts.get(l["id"], ()):
                    idle150 += 1
                    run_ += 1
                    maxrun = max(maxrun, run_)
                else:
                    run_ = 0
                runs[r] = run_
            la = any(g.alive(x, r) and cheb((x["x"], x["y"]), q) <= 1 for x in launE)
            if prevq is not None and abs(prevq[0] - q[0]) + abs(prevq[1] - q[1]) > 1 and \
                    any(g.alive(x, r - 1) and cheb((x["x"], x["y"]), prevq) <= 1 for x in launE):
                for k in thrown:
                    if r <= k:
                        thrown[k] += 1
            prevq = q
            if la:
                for k in ladj:
                    if r <= k:
                        ladj[k] += 1
            inz = False
            if blockd(coreE, q) < blockd(coreS, q):
                for dx in range(-3, 4):
                    for dy in range(-3, 4):
                        for e2 in occE.get((q[0] + dx, q[1] + dy), ()):
                            if g.alive(e2, r):
                                inz = True
                                break
                        if inz:
                            break
                    if inz:
                        break
            if inz:
                if first_zone is None:
                    first_zone = r
                for k in zone_r:
                    if r <= k:
                        zone_r[k] += 1
            rd = False
            for dx, dy in G.N4:
                t = (q[0] + dx, q[1] + dy)
                if t in g.block[S] or not free(t, r):
                    continue
                for ex, ey in G.N8:
                    for h in harvE_t.get((t[0] + ex, t[1] + ey), ()):
                        if g.alive(h, r):
                            rd = True
                if rd:
                    break
            if blockd(coreE, q) < blockd(coreS, q):
                ok = False
                for dx, dy in G.N4:
                    t = (q[0] + dx, q[1] + dy)
                    if not free(t, r) or espike_near(t, r):
                        continue
                    if sum(1 for ex, ey in G.N8 for e2 in occE.get((t[0] + ex, t[1] + ey), ()) if g.alive(e2, r)) >= 2:
                        ok = True
                        break
                if ok and gate(r):
                    if rr_first is None:
                        rr_first = r
                    for k in rr_:
                        if r <= k:
                            rr_[k] += 1
            if rd:
                if ready_r is None:
                    ready_r = r
                for k in ready:
                    if r <= k:
                        ready[k] += 1
                if gate(r):
                    if readyg_r is None:
                        readyg_r = r
                    for k in readyg:
                        if r <= k:
                            readyg[k] += 1
        died = l["died"] if l["died"] is not None and l["died"] <= R else None
        cause = None
        if died is not None:
            lp = pos.get(died - 1) or pos.get(max(pos)) if pos else (l["x"], l["y"])
            cause = g.cause(died, l["id"], S, lp[0], lp[1])
            dzone = blockd(coreE, lp) < blockd(coreS, lp)
        else:
            dzone = None
        bots.append({"id": l["id"], "born": l["born"], "died": died, "cause": cause, "died_in_E_half": dzone,
                     "first_zone": first_zone, "zone_rounds": zone_r, "ready_first": ready_r, "ready_rounds": ready,
                     "readyg_first": readyg_r, "readyg_rounds": readyg, "runs": runs, "launch_adj": ladj, "thrown": thrown, "rule_ready": rr_, "rule_ready_first": rr_first,
                     "idle150": idle150, "maxrun150": maxrun})
    # raider-naming proxy (model): first round <= 150 with an E Ti harvester alive, our Ti gate, and a builder of ours that has been
    # still with no action for >= 3 rounds in a row (an idle builder; the core's own idle list is not in the replay)
    row["name_proxy"] = None
    for r in range(1, min(R, 150) + 1):
        if any(b["runs"].get(r, 0) >= 3 for b in bots) and gate(r) and any(g.alive(h, r) for h in harvE):
            row["name_proxy"] = r
            break
    for b in bots:
        del b["runs"]
    row["bots"] = bots
    # E OFF spikes against us and their placers
    econS = [l for l in lifeS if l["kind"] in ECON]
    offs = []
    for sp in spikesE:
        b = sp["born"]
        p = (sp["x"], sp["y"])
        if b > R:
            continue
        if not any(g.alive(l, b - 1) and cheb((l["x"], l["y"]), p) == 1 for l in econS):
            continue
        pl = [x for x in g.build_at.get((b, p[0], p[1]), ()) if x[1] == E]
        pid = pl[0][0] if pl else None
        pb = g.byid.get(pid) if pid else None
        offs.append({"b": b, "placer": pid, "placer_died": pb["died"] if pb else None,
                     "placer_dOwn": blockd(coreE, g.bpos.get(pid, {}).get(b, p)) if pid else None,
                     "spike_died": sp["died"]})
    row["e_off"] = offs
    # our own OFF spikes (v20 / v27 have no raid; for the base line)
    row["s_off"] = sum(1 for sp in lifeS if sp["kind"] == "spike" and sp["born"] <= R and
                       any(g.alive(l, sp["born"] - 1) and cheb((l["x"], l["y"]), (sp["x"], sp["y"])) == 1 for l in econE))
    # E builders killed by our mines (v27 M1), and our builders killed by E mines by round
    row["our_mine_kills"] = sum(1 for v, rr in g.mine_v.items() if g.byid.get(v, {}).get("team") == E)
    row["e_mines_150"] = sum(1 for l in minesE if l["born"] <= 150)
    return row


def safe(sel):
    try:
        return run(sel)
    except SystemExit as e:
        return {"error": "refused: %s" % e, "match_id": sel["match_id"], "game": sel["game"]}
    except Exception as e:  # noqa: BLE001
        return {"error": repr(e)[:300], "match_id": sel["match_id"], "game": sel["game"]}


def main():
    sels = json.load(open(os.path.join(HERE, "games.json")))
    if len(sys.argv) > 1:
        sels = sels[:int(sys.argv[1])]
    with Pool(4) as pool:
        rows = pool.map(safe, sels)
    err = [r for r in rows if "error" in r]
    ok = [r for r in rows if "error" not in r]
    with gzip.open(os.path.join(HERE, "rows.jsonl.gz"), "wt") as f:
        for r in ok:
            f.write(json.dumps(r) + "\n")
    print("$ python3 -I experiments/2026-11-27-arg12-count/count.py")
    print("games %d, decoded %d, errors %d" % (len(sels), len(ok), len(err)))
    for e in err:
        print("  error", e["match_id"][:8], e["game"], e["error"])


if __name__ == "__main__":
    main()
