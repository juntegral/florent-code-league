#!/usr/bin/env python3
"""Server scenes of v10 (server submission version 9) against the pre-registered scenes of
docs/selection-argument-homecut.md sections 7 and 8 (commit 10d9788), read from the server replays only (no debug logs on
the server). Baseline: our version-5 (bots/v4d) band games against the same opponent submissions (selection games: used
only as the baseline, never as the evaluation; section 8).

  python3 -I experiments/2026-11-21-v10-server/scene_server.py OUT.jsonl
One JSON line per game (our seat). Every replay goes through rr.open_game (tools/replay/holdout.py Holdout.why +
graphfeat.refuse_holdout); sealed maps are refused again here.

Per game, the fields of experiments/2026-11-21-v10-local/scene.py analyze() (hit episodes, heals, kills, rebuilds,
departures, board reopen, ...) plus (definitions fixed before the first run):
  seen        a hit episode's tile is inside the core's vision (r^2 36 from a core tile, doc:897) or inside the vision of
              a builder of ours (r^2 20, doc:958) at the first hit (selection argument P5: "코어나 빌더가 첫 타격 때 그 칸을
              본 것").
  reach1      d_near + 1 <= hp0 / (2 k) (latency 1; P5 and section 5.2); reach2 = scene.py's latency 2 ("reachable").
  alert eps   from our store: squad word (slot 11) bit 31 valid, tile = bits 19-24 / 25-30; responder = head bits 29-31.
              An episode = a tile carried with no carry of that tile in the 10 rounds before. Cause, over [ra-4, ra] on
              that tile: enemy builder attack, enemy turret shot (fire event to the tile), enemy spike fire from a
              Chebyshev-1 tile, our own spike fire from a Chebyshev-1 tile, a damage event on our building there; else
              "none".
  touched     the enemy acted on a building of ours (core excluded) anywhere: builder attack or turret/spike shot on its
              tile, or an enemy building placed on our 12 ring tiles, or an enemy spike placed with a building of ours
              among its 8 neighbours. quiet = never touched.
  heal detail per healed episode that was killed: heal rounds, distinct healers, rounds from first heal to kill, kmax.
  departures  scene.py's list plus, for every responder number carried with a valid alert in [r-4, r]: its builder id
              (slots 2/3), in the squad mask in any round of [r, r+3], Manhattan distance to its alert tile at r, r+5,
              r+10 (None when dead), and whether its alert tile was still carried at r.
  rebuild2    for every kill of a line tile of ours: a line building of ours placed on that tile within 2 rounds, the
              builder (build_action event on that tile in that round), whether that builder healed the tile in the 20
              rounds before the kill (the responder), and whether the tile was inside a live enemy spike's reach then.
  reports     builder reports in slots 12/13 (bots/v10/comms.py unpack_report) on value change; R_REOPEN (14) with a
              tile != (63, 63): "ld" when a harvester of ours stood on the tile in the 30 rounds before (linedef.reopen_check),
              "enemy_removed" when an enemy building on the tile was removed in the 10 rounds before (v4d's path).
  reopen_cut  board CLOSED -> OPEN transitions (scene.py) that come after a kill of a line tile of ours in the 40 rounds
              before, and whether an R_REOPEN report for that tile was seen in the 6 rounds before."""
import json
import multiprocessing as mp
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-20-replay-reading"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-21-v10-local"))
import rr  # noqa: E402
import scene  # noqa: E402

decode = rr.decode
SEALED = {"sognefjord", "aland", "andoya", "gotland", "varanger"}
LINE = ("conveyor", "harvester", "splitter")
V10_OPP = {}          # opponent team name -> submission version of the v10 games (filled in games())


def read_jsonl(p):
    return [json.loads(l) for l in open(p) if l.strip()]


def games():
    """v10 candidate games of ops/deep_queue.jsonl (reason candidate, our_version 9) and the v4d band games against the
    same opponent submissions."""
    res = {r["match_id"]: r for r in read_jsonl(os.path.join(ROOT, "ops", "results.jsonl"))}
    out = []
    for q in read_jsonl(os.path.join(ROOT, "ops", "deep_queue.jsonl")):
        if q.get("reason") != "candidate" or q.get("our_version") != 9:
            continue
        r = res[q["match_id"]]
        g = next(x for x in r["games"] if x["n"] == q["game"])
        V10_OPP[q["opp_team"]] = q["opp_version"]
        out.append({"gid": "%s_%s" % (q["match_id"], q["game"]), "match_id": q["match_id"], "n": q["game"], "map": q["map"],
                    "opponent": q["opp_team"], "opp_id": q["opp_team_id"], "opp_version": q["opp_version"],
                    "us": g["our_side"], "won": bool(g["we_won"]), "win_condition": g.get("win_condition"),
                    "completed_at": q["completed_at"], "kind": q["kind"], "version": 9})
    ver = {}
    for r in read_jsonl(os.path.join(ROOT, "ops", "results.jsonl")):
        ver[r["match_id"]] = (r.get("opponent") or {}).get("version")
    for g in rr.band_games(version=5):
        if g["held_out"] or V10_OPP.get(g["opponent"]) != ver.get(g["match_id"]):
            continue
        g = dict(g)
        g.update({"opp_version": ver.get(g["match_id"]), "kind": "band", "version": 5})
        out.append(g)
    out.sort(key=lambda x: (x["version"], x["completed_at"], x["n"]))
    return out


def extras(path, us, s):
    rp = decode.read_replay(path)
    D = decode.decode(path, with_entities=True)
    them = "B" if us == "A" else "A"
    core = next(c for c in D["header"]["cores"] if c["team"] == us)
    cx, cy = core["pos"]
    fp = [(cx + a, cy + b) for a in (0, 1) for b in (0, 1)]
    ring = set(scene.ring_tiles(cx, cy))
    st = scene.store_series(rp, us)
    N = len(st)
    num_hist = []                    # (round, number, id)
    last = None
    for r, c in enumerate(st):
        if c[2] and (c[2], c[3] & 63) != last:
            last = (c[2], c[3] & 63)
            num_hist.append((r, c[3] & 63, c[2]))
    life = {lf["id"]: lf for lf in D["lifetimes"]}
    life32 = {lf["id"] & 0xFFFFFFFF: lf["id"] for lf in D["lifetimes"]}

    def id_of(num, r):
        bid = None
        for rr_, n, i in num_hist:
            if rr_ > r:
                break
            if n == num:
                bid = i
        return life32.get(bid) if bid is not None else None

    def alive(bid, r):
        lf = life.get(bid)
        return lf is not None and lf["born"] <= r and (lf["died"] is None or lf["died"] > r)

    def pos_at(bid, r):
        lf = life[bid]
        x, y = lf["x"], lf["y"]
        for pr, px, py in lf.get("path", []):
            if pr > r:
                break
            x, y = px, py
        return x, y

    ours = [lf for lf in D["lifetimes"] if lf["team"] == us and lf["kind"] == "builder_bot"]
    ev_by = {}
    for ev in D["events"]:
        ev_by.setdefault(ev[0], []).append(ev)
    # ---- hit episodes: seen by core or builder, latency-1 reach
    for e in s["hits"]:
        r0 = e["r0"]
        sb = False
        for lf in ours:
            if lf["born"] > r0 or (lf["died"] is not None and lf["died"] <= r0):
                continue
            x, y = pos_at(lf["id"], r0)
            if (x - e["x"]) ** 2 + (y - e["y"]) ** 2 <= 20:
                sb = True
                break
        e["seen_b"] = sb
        e["seen"] = bool(e["vis"] or sb)
        k = max(1, e["k0"])
        e["reach1"] = e["d_near"] is not None and e["d_near"] + 1 <= e["hp0"] / (2.0 * k)
    # ---- building map over time (for causes and touch)
    tile = {}
    espk = {}
    ospk = {}
    touched = None
    touch_kind = None
    our_kills_r = []
    enemy_removed = []
    harv_at = {}             # (x, y) -> last round a harvester of ours stood there
    alert_last = {}
    alert_eps = []
    carried = {}             # round -> (tile, responder)
    for r in range(N):
        v = st[r][11]
        if (v >> 31) & 1:
            carried[r] = (((v >> 19) & 63, (v >> 25) & 63), (st[r][0] >> 29) & 7)
    for r in range(N):
        for ev in ev_by.get(r, []):
            k = ev[1]
            if k == "place":
                _, _, bid, t, kind, x, y, h = ev
                if kind not in ("builder_bot", "core"):
                    tile[(x, y)] = (bid, kind, t)
                if t == us and kind == "harvester":
                    harv_at[(x, y)] = r
                if t == them and kind == "spike":
                    espk[(x, y)] = bid
                    if touched is None and any(tile.get((x + a, y + b), (0, 0, None))[2] == us
                                               for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b):
                        touched, touch_kind = r, "spike placed beside"
                if t == us and kind == "spike":
                    ospk[(x, y)] = bid
                if t == them and (x, y) in ring and touched is None:
                    touched, touch_kind = r, "ring building " + kind
            elif k == "remove":
                _, _, bid, t, kind, x, y = ev
                if tile.get((x, y), (None,))[0] == bid:
                    del tile[(x, y)]
                if t == them:
                    espk.pop((x, y), None) if espk.get((x, y)) == bid else None
                    enemy_removed.append((r, x, y, kind))
                if t == us:
                    ospk.pop((x, y), None) if ospk.get((x, y)) == bid else None
                    if kind == "harvester":
                        harv_at[(x, y)] = r
            elif k == "attack" and ev[3] == them:
                b = tile.get((ev[6], ev[7]))
                if b is not None and b[2] == us and touched is None:
                    touched, touch_kind = r, "builder attack on " + b[1]
            elif k == "fire" and ev[2] == them:
                b = tile.get((ev[6], ev[7]))
                if b is not None and b[2] == us and b[1] != "core" and touched is None:
                    touched, touch_kind = r, "%s shot on %s" % (ev[3], b[1])
        if r in carried:
            T, resp = carried[r]
            if alert_last.get(T) is None or r - alert_last[T] > 10:
                cause = []
                for q in range(max(0, r - 4), r + 1):
                    for ev in ev_by.get(q, []):
                        if ev[1] == "attack" and ev[3] == them and (ev[6], ev[7]) == T:
                            cause.append("attack")
                        elif ev[1] == "fire" and ev[2] == them and (ev[6], ev[7]) == T:
                            cause.append("fire:%s" % ev[3])
                        elif ev[1] == "fire" and ev[3] == "spike" and max(abs(ev[4] - T[0]), abs(ev[5] - T[1])) <= 1:
                            cause.append("spike_fire_%s" % ("enemy" if ev[2] == them else "own"))
                        elif ev[1] == "damage" and ev[3] == us and (ev[5], ev[6]) == T:
                            cause.append("damage")
                alert_eps.append({"r": r, "tile": list(T), "resp": resp, "cause": sorted(set(cause)) or ["none"],
                                  "after_touch": touched is not None and touched <= r})
            alert_last[T] = r
    # ---- healed and killed
    heals_by = {}
    for ev in D["events"]:
        if ev[1] == "heal" and ev[3] == us:
            heals_by.setdefault((ev[6], ev[7]), []).append((ev[0], ev[2]))
    for e in s["hits"]:
        if e["heals"] and e["killed"] is not None:
            hs = [(r, h) for r, h in heals_by.get((e["x"], e["y"]), []) if e["r0"] <= r <= e["killed"]]
            span = e["killed"] - (e["heal_first"] or e["killed"]) + 1
            e["heal_detail"] = {"heal_rounds": sorted(set(r for r, h in hs)), "healers": len(set(h for r, h in hs)),
                                "span": span, "every_round": len(set(r for r, h in hs)) >= span - 1}
    # ---- departures: responders
    for d in s["departures"]:
        r = d["r"]
        resp = {}
        for q in range(max(0, r - 4), r + 1):
            if q in carried and carried[q][1] != 7:
                resp[carried[q][1]] = (q, carried[q][0])
        info = []
        for n, (q, T) in sorted(resp.items()):
            bid = id_of(n, r)
            insq = any((st[x][11] & 127) >> n & 1 for x in range(r, min(N, r + 4)))
            dist = {}
            for off in (0, 5, 10):
                rx = r + off
                if bid is not None and rx < N and alive(bid, rx):
                    x, y = pos_at(bid, rx)
                    dist[str(off)] = abs(x - T[0]) + abs(y - T[1])
                else:
                    dist[str(off)] = None
            still = r in carried and carried[r][0] == T or any(carried.get(x, (None,))[0] == T for x in range(r, min(N, r + 3)))
            info.append({"num": n, "id": bid, "last_carried": q, "tile": list(T), "in_squad_r_r3": insq, "dist": dist,
                         "tile_still_carried": still})
        d["resp_info"] = info
    # ---- rebuild within 2 rounds and its builder
    ba = {}
    for ev in D["events"]:
        if ev[1] == "build_action" and ev[3] == us:
            ba.setdefault((ev[0], ev[6], ev[7]), []).append(ev[2])
    places = [(ev[0], ev[5], ev[6], ev[4], ev[2]) for ev in D["events"] if ev[1] == "place" and ev[3] == us and ev[4] in LINE]
    live = {}
    spikes_at = []           # (round placed, round removed, x, y) of enemy spikes
    for ev in D["events"]:
        if ev[1] == "place" and ev[3] == them and ev[4] == "spike":
            live[ev[2]] = [ev[0], None, ev[5], ev[6]]
        elif ev[1] == "remove" and ev[3] == them and ev[4] == "spike" and ev[2] in live:
            live[ev[2]][1] = ev[0]
    spikes_at = list(live.values())

    def in_live_spike(x, y, r):
        return any(a <= r and (b is None or b > r) and abs(sx - x) <= 1 and abs(sy - y) <= 1 for a, b, sx, sy in spikes_at)
    reb2 = []
    for kl in s["kills"]:
        nxt = next((p for p in places if p[1] == kl["x"] and p[2] == kl["y"] and kl["r"] <= p[0] <= kl["r"] + 2), None)
        healers = set(h for r, h in heals_by.get((kl["x"], kl["y"]), []) if kl["r"] - 20 <= r <= kl["r"])
        row = {"kill_r": kl["r"], "x": kl["x"], "y": kl["y"], "kind": kl["kind"], "hit": kl["hit"], "spike": kl["spike"],
               "healed_before": bool(healers), "rebuilt2": nxt is not None}
        if nxt is not None:
            bs = ba.get((nxt[0], nxt[1], nxt[2]), [])
            row.update({"place_r": nxt[0], "builder": bs, "by_healer": any(b in healers for b in bs),
                        "in_live_spike": in_live_spike(nxt[1], nxt[2], nxt[0])})
        reb2.append(row)
    s["rebuild2"] = reb2
    # every rebuild within 10 rounds (scene.py) inside a live spike's reach: who built it
    rb_spk = []
    for rb in s["rebuilds"]:
        if in_live_spike(rb["x"], rb["y"], rb["place_r"]):
            bs = ba.get((rb["place_r"], rb["x"], rb["y"]), [])
            healers = set(h for r, h in heals_by.get((rb["x"], rb["y"]), []) if rb["kill_r"] - 20 <= r <= rb["kill_r"])
            rb_spk.append({"kill_r": rb["kill_r"], "place_r": rb["place_r"], "x": rb["x"], "y": rb["y"], "builder": bs,
                           "by_healer": any(b in healers for b in bs), "gap": rb["place_r"] - rb["kill_r"]})
    s["rebuild_in_spike_detail"] = rb_spk
    # ---- reports
    reps = []
    lastv = {12: None, 13: None}
    for r in range(N):
        for sl in (12, 13):
            v = st[r][sl]
            if v != lastv[sl] and (v >> 31) & 1:
                x, y, typ, sender, stamp = v & 63, (v >> 6) & 63, (v >> 12) & 15, (v >> 16) & 63, (v >> 22) & 511
                if typ == 14:
                    kind = "sched" if (x, y) == (63, 63) else (
                        "enemy_removed" if any(q[1] == x and q[2] == y and r - 10 <= q[0] <= r for q in enemy_removed)
                        else ("ld" if harv_at.get((x, y)) is not None and harv_at[(x, y)] >= r - 30 else "other"))
                    reps.append({"r": r, "x": x, "y": y, "sender": sender, "kind": kind})
            lastv[sl] = v
    s["reopen_reports"] = reps
    s["reopen_cut"] = []
    for rx, x, y in s["reopen"]:
        cut = [kl["r"] for kl in s["kills"] if rx - 40 <= kl["r"] <= rx]
        rep = any(p["x"] == x and p["y"] == y and rx - 6 <= p["r"] <= rx for p in reps)
        s["reopen_cut"].append({"r": rx, "x": x, "y": y, "kill_before": bool(cut), "report_before": rep})
    s["touched"] = touched
    s["touch_kind"] = touch_kind
    s["alert_eps"] = alert_eps
    s["turns"] = N
    return s


def one(g):
    try:
        path = rr.open_game(g)
    except rr.Refused as e:
        return {"gid": g["gid"], "refused": str(e)}
    if g["map"] in SEALED:
        return {"gid": g["gid"], "refused": "sealed"}
    try:
        s = scene.analyze(path, g["us"])
        s = extras(path, g["us"], s)
    except Exception as e:  # noqa: BLE001
        return {"gid": g["gid"], "error": repr(e)}
    s["meta"] = g
    return s


def main():
    G = games()
    with mp.Pool(2) as pool:
        res = pool.map(one, G, chunksize=1)
    with open(sys.argv[1], "w") as fh:
        for x in res:
            fh.write(json.dumps(x, sort_keys=True) + "\n")
    bad = [x for x in res if "refused" in x or "error" in x]
    print("games %d (v10 %d, v4d %d), refused or error %d %s" % (
        len(G), sum(1 for g in G if g["version"] == 9), sum(1 for g in G if g["version"] == 5), len(bad), bad[:3]))


if __name__ == "__main__":
    main()
