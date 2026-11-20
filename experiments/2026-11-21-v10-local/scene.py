#!/usr/bin/env python3
"""Scene check of v10 (docs/selection-argument-homecut.md section 7, "행동 장면"): for every kept replay of a game with a
v10 (or v4d, the baseline) seat, the predicted scenes per switch, read from the replay only (tools/replay/decode.py).

  python3 -I scene.py OUT.jsonl ROWS.jsonl...      rows from rungames.py run with RG_KEEP (field replay_path)
Prints one block per game and a total per entry; writes one JSON line per (game, our seat) to OUT.

What is read (all from the replay):
  store       our slot 0 (head) and 11 (squad word) per round: cls = head bits 27-28, responder = head bits 29-31 (7 none),
              alert tile = squad bits 19-30 with valid bit 31, phase = head bits 18-20, squad mask = squad bits 0-6
              (bots/v10/comms.py pack_home_head, pack_home_alert, pack_head, pack_squad). Builder number -> id from
              slots 2/3 (S_NEWID, S_NEWNUM: the core names a new builder there).
  hit         an enemy builder attack (event "attack") whose target tile holds a line building of ours (conveyor,
              harvester, splitter) at that moment. A hit episode = one building of ours, from its first hit.
  k           enemy attacks on that tile in that round.
  core vision the tile within r^2 36 of a core tile (doc:897), as in bots/v10/homestate.py.
  reachable   (rule of homestate.reach_ok, alert latency 2) the nearest builder of ours not in the squad at the first
              hit: d + 2 <= hp / (2 k).
  line heal   our builder heal (event "heal") on a tile holding our line building.
  kill        our line building removed after its hp reached 0 (damage events).
  rebuild     our conveyor / harvester / splitter placed on the tile of a killed line building of ours within 10 rounds.
  in spike    the tile within the 8 neighbours of a live enemy spike (R-SPK-01).
  duel spike  our spike placed with a live enemy spike among its 8 neighbours; "gone" = that enemy spike removed, and
              the rounds from our placement.
  ring        the 12 tiles around the 2x2 core; entrances = the 8 of comms.entrance_tiles.
  reserve     at each departure (phase 0 -> 1): the responders carried in the 4 rounds before (shown), and whether the
              responder carried in the departure round itself (assigned in that round: homestate.update runs before
              strike.step, core_unit.turn) is in the squad mask written that round (a violation of gate.reserve's scene).
  reopen      board entries (store slots 4-10, comms.unpack_entry) whose state goes CLOSED -> OPEN (the core reopened an
              ore: v4d does it on a Voltium retry or an enemy building removed; v10 also on R_REOPEN, line.rebuild).
  flow        PREP rounds with stock (ammo // 2 + voltium) in [60, 140) and cls != INTACT."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "bots", "v10"))
import comms as v10comms  # noqa: E402   (layout only: pure functions, no game import)

LINE = ("conveyor", "harvester", "splitter")
SEALED = {"sognefjord", "aland", "andoya", "gotland", "varanger"}


def entrance_tiles(cx, cy):
    return [(cx, cy - 1), (cx + 1, cy - 1), (cx + 2, cy), (cx + 2, cy + 1),
            (cx, cy + 2), (cx + 1, cy + 2), (cx - 1, cy), (cx - 1, cy + 1)]


def ring_tiles(cx, cy):
    return [(cx + dx, cy + dy) for dx in range(-1, 3) for dy in range(-1, 3) if not (0 <= dx <= 1 and 0 <= dy <= 1)]


def store_series(rp, us):
    key = "a" if us == "A" else "b"
    out = []
    c = [0] * 16
    for turn in rp.get("turns", []):
        for u in turn.get("updates", []):
            if "update_players" in u:
                p = u["update_players"].get("players", {}).get(key)
                if p and p.get("communication"):
                    c = [x & 0xFFFFFFFF for x in p["communication"]] + [0] * 16
        out.append(c[:16])
    return out


def analyze(path, us):
    rp = decode.read_replay(path)
    D = decode.decode(path, with_entities=True)
    them = "B" if us == "A" else "A"
    core = next(c for c in D["header"]["cores"] if c["team"] == us)
    cx, cy = core["pos"]
    fp = [(cx + a, cy + b) for a in (0, 1) for b in (0, 1)]
    ent = set(entrance_tiles(cx, cy))
    ring = set(ring_tiles(cx, cy))
    st = store_series(rp, us)
    nrounds = len(st)
    # builder number -> id (slots 2 and 3)
    id2num = {}
    for c in st:
        if c[2]:
            id2num[c[2]] = c[3] & 63
    life = {lf["id"]: lf for lf in D["lifetimes"]}

    def pos_at(bid, r):
        lf = life[bid]
        x, y = lf["x"], lf["y"]
        for pr, px, py in lf.get("path", []):
            if pr > r:
                break
            x, y = px, py
        return x, y

    def vis(t):
        return min((t[0] - a) ** 2 + (t[1] - b) ** 2 for a, b in fp) <= 36

    def cls(r):
        return (st[r][0] >> 27) & 3 if 0 <= r < nrounds else 0

    def phase(r):
        return (st[r][0] >> 18) & 7 if 0 <= r < nrounds and (st[r][0] >> 24) & 1 else 0

    tile = {}            # (x, y) -> (id, kind) of the building there
    hp = {}
    espikes = {}         # (x, y) -> id of a live enemy spike
    hits = {}            # our building id -> episode
    heals = []
    kills = []
    places = []
    duel = []
    ring_barrier_first = None
    ring_conv_after = []
    max_entr_enemy = 0
    attacks_by_round = {}
    for ev in D["events"]:
        if ev[1] == "attack" and ev[3] == them:
            attacks_by_round.setdefault((ev[0], ev[6], ev[7]), 0)
            attacks_by_round[(ev[0], ev[6], ev[7])] += 1
    for ev in D["events"]:
        r, kind = ev[0], ev[1]
        if kind == "place":
            _, _, bid, t, k, x, y, h = ev
            if k not in ("builder_bot", "core"):
                tile[(x, y)] = (bid, k, t)
            hp[bid] = h
            if t == them and k == "spike":
                espikes[(x, y)] = bid
            if t == them and k == "barrier" and (x, y) in ring and ring_barrier_first is None:
                ring_barrier_first = r
            if t == us and k in LINE:
                places.append((r, x, y, k))
                if ring_barrier_first is not None and (x, y) in ent and k == "conveyor":
                    ring_conv_after.append((r, x, y))
            if t == us and k == "spike":
                near = [(sx, sy, sid) for (sx, sy), sid in espikes.items() if abs(sx - x) <= 1 and abs(sy - y) <= 1]
                for sx, sy, sid in near:
                    duel.append({"r": r, "at": [x, y], "enemy": [sx, sy], "enemy_id": sid, "gone": None})
            if t == them and (x, y) in ent:
                n = sum(1 for e in ent if e in tile and tile[e][2] == them)
                max_entr_enemy = max(max_entr_enemy, n)
        elif kind == "remove":
            _, _, bid, t, k, x, y = ev
            if tile.get((x, y), (None,))[0] == bid:
                del tile[(x, y)]
            if t == them and k == "spike" and espikes.get((x, y)) == bid:
                del espikes[(x, y)]
                for d in duel:
                    if d["enemy_id"] == bid and d["gone"] is None:
                        d["gone"] = r - d["r"]
            if t == us and k in LINE and hp.get(bid, 1) <= 0:
                ins = any(abs(sx - x) <= 1 and abs(sy - y) <= 1 for sx, sy in espikes)
                kills.append({"r": r, "x": x, "y": y, "kind": k, "id": bid, "spike": ins, "hit": bid in hits})
                if bid in hits:
                    hits[bid]["killed"] = r
        elif kind == "damage":
            _, _, bid, t, k, x, y, d, h = ev
            hp[bid] = h
        elif kind == "attack" and ev[3] == them:
            tx, ty = ev[6], ev[7]
            b = tile.get((tx, ty))
            if b is not None and b[2] == us and b[1] in LINE:
                e = hits.get(b[0])
                if e is None:
                    e = hits[b[0]] = {"id": b[0], "x": tx, "y": ty, "kind": b[1], "r0": r, "hp0": hp.get(b[0], 0),
                                      "k0": attacks_by_round.get((r, tx, ty), 1), "kmax": 0, "n": 0, "heals": 0,
                                      "heal_first": None, "killed": None, "vis": vis((tx, ty)),
                                      "spike": any(abs(sx - tx) <= 1 and abs(sy - ty) <= 1 for sx, sy in espikes)}
                e["n"] += 1
                e["kmax"] = max(e["kmax"], attacks_by_round.get((r, tx, ty), 1))
        elif kind == "heal" and ev[3] == us:
            tx, ty = ev[6], ev[7]
            b = tile.get((tx, ty))
            if b is not None and b[2] == us and b[1] in LINE:
                heals.append((r, ev[2], tx, ty))
                e = hits.get(b[0])
                if e is not None:
                    e["heals"] += 1
                    if e["heal_first"] is None:
                        e["heal_first"] = r
                        e["healer_num"] = id2num.get(ev[2] & 0xFFFFFFFF)
    # sense and reach per hit episode
    ours = [lf for lf in D["lifetimes"] if lf["team"] == us and lf["kind"] == "builder_bot"]
    for e in hits.values():
        r0 = e["r0"]
        e["cls_delay"] = next((r - r0 for r in range(r0, min(nrounds, r0 + 30)) if cls(r) != 0), None)
        e["alert_delay"] = next((r - r0 for r in range(r0, min(nrounds, r0 + 30))
                                 if (st[r][11] >> 31) & 1 and ((st[r][11] >> 19) & 63, (st[r][11] >> 25) & 63) == (e["x"], e["y"])),
                                None)
        mask = st[r0][11] & 127 if phase(r0) >= 1 else 0
        best = None
        for lf in ours:
            if lf["born"] > r0 or (lf["died"] is not None and lf["died"] <= r0):
                continue
            n = id2num.get(lf["id"] & 0xFFFFFFFF)
            if n is not None and (mask >> n) & 1:
                continue
            x, y = pos_at(lf["id"], r0)
            d = abs(x - e["x"]) + abs(y - e["y"])
            best = d if best is None else min(best, d)
        e["d_near"] = best
        k = max(1, e["k0"])
        e["reachable"] = best is not None and best + 2 <= e["hp0"] / (2.0 * k)
        e["held"] = e["killed"] is None
    # duel: our line buildings killed within the 8 neighbours of the dueled enemy spike while it stood (from our duel
    # spike's placement to the enemy spike's removal or the game's end): the card predicts this does not fall
    for d in duel:
        end = d["r"] + d["gone"] if d["gone"] is not None else nrounds
        d["line_lost_beside"] = sum(1 for kl in kills if d["r"] <= kl["r"] <= end and abs(kl["x"] - d["enemy"][0]) <= 1
                                    and abs(kl["y"] - d["enemy"][1]) <= 1)
    # rebuilds
    reb = []
    for kl in kills:
        nxt = next((p for p in places if p[1] == kl["x"] and p[2] == kl["y"] and kl["r"] <= p[0] <= kl["r"] + 10), None)
        if nxt is not None:
            reb.append({"kill_r": kl["r"], "place_r": nxt[0], "x": kl["x"], "y": kl["y"], "kind": nxt[3], "spike": kl["spike"]})
    # rebuild inside a live enemy spike's reach (a cheap recheck at placement time)
    reb_in_spike = 0
    live = {}
    pl_set = {(p[0], p[1], p[2]) for p in places}
    for ev in D["events"]:
        if ev[1] == "place" and ev[3] == them and ev[4] == "spike":
            live[(ev[5], ev[6])] = ev[2]
        elif ev[1] == "remove" and ev[3] == them and ev[4] == "spike":
            live.pop((ev[5], ev[6]), None)
        elif ev[1] == "place" and ev[3] == us and ev[4] in LINE:
            if any(rb["place_r"] == ev[0] and rb["x"] == ev[5] and rb["y"] == ev[6] for rb in reb):
                if any(abs(sx - ev[5]) <= 1 and abs(sy - ev[6]) <= 1 for sx, sy in live):
                    reb_in_spike += 1
    del pl_set
    # reserve: departures
    deps = []
    for r in range(1, nrounds):
        if phase(r) >= 1 and phase(r - 1) == 0:
            resp = set()
            for q in range(max(0, r - 4), r + 1):
                n = (st[q][0] >> 29) & 7
                if n != 7 and (st[q][11] >> 31) & 1:
                    resp.add(n)
            mask = st[r][11] & 127
            now = (st[r][0] >> 29) & 7 if (st[r][11] >> 31) & 1 else 7
            took = [now] if now != 7 and (mask >> now) & 1 else []
            deps.append({"r": r, "cls": cls(r), "responders": sorted(resp),
                         "squad": [n for n in range(7) if (mask >> n) & 1],
                         "violation": took if cls(r) != 0 else [], "intact_took_responder": took if cls(r) == 0 else []})
    # board reopen transitions
    W, Hh = D["header"]["width"], D["header"]["height"]
    per = v10comms.board_per_slot(W, Hh)
    prev_state = {}
    reopen = []
    for r in range(nrounds):
        cur = {}
        for sl in range(v10comms.S_BOARD, v10comms.S_BOARD + v10comms.N_BOARD_SLOTS):
            v = st[r][sl]
            for half in range(per):
                e = (v >> ((32 // per) * half)) & ((1 << (32 // per)) - 1)
                if e:
                    x, y, kind, state, asg = v10comms.unpack_entry(e, W, Hh)
                    if state:
                        cur[(x, y)] = state
        for xy, stt in cur.items():
            if stt == v10comms.ST_OPEN and prev_state.get(xy) == v10comms.ST_CLOSED:
                reopen.append([r, xy[0], xy[1]])
        prev_state = cur
    flow_rounds = 0
    for r in range(nrounds):
        row = D["rounds"][r][us]
        stock = row["ammo"] // 2 + row["voltium"]
        if phase(r) == 0 and 60 <= stock < 140 and cls(r) != 0:
            flow_rounds += 1
    cls_rounds = {c: sum(1 for r in range(nrounds) if cls(r) == c) for c in (1, 2)}
    alert_rounds = sum(1 for r in range(nrounds) if (st[r][11] >> 31) & 1)
    return {"cls_rounds": cls_rounds, "alert_rounds": alert_rounds, "hits": sorted(hits.values(), key=lambda e: e["r0"]),
            "line_heals": len(heals), "kills": kills, "rebuilds": reb, "rebuild_in_spike": reb_in_spike, "duel": duel,
            "ring_barrier_first": ring_barrier_first, "ring_conv_after": ring_conv_after, "max_entr_enemy": max_entr_enemy,
            "departures": deps, "flow_rounds": flow_rounds, "turns": nrounds, "reopen": reopen}


def main():
    out = sys.argv[1]
    rows = [json.loads(l) for f in sys.argv[2:] for l in open(f)]
    tot = {}
    with open(out, "w") as fo:
        for row in rows:
            rpth = row.get("replay_path")
            if not rpth or not os.path.exists(rpth) or row["map"].split("/")[-1] in SEALED:
                continue
            for us, ent, opp in (("A", row["a"], row["b"]), ("B", row["b"], row["a"])):
                if not ent.startswith(("bots/v10/", "bots/v4d/")):
                    continue
                if ent.startswith("bots/v4d/") and opp.startswith("bots/v10/"):
                    continue          # the v4d side of a v10 game is not a baseline game
                s = analyze(rpth, us)
                stt = (row.get("c3c6") or {}).get(us, {})
                s.update({"entry": ent, "opp": opp, "map": row["map"], "seed": row["seed"], "seat": us,
                          "winner": (row.get("res") or {}).get("winner"), "replay": os.path.relpath(rpth, ROOT),
                          "bot_stats": {k: v for k, v in stt.items() if k.startswith(("ld_", "alerts", "hits", "losses",
                                        "pressed", "cut", "remote", "reserve", "flow"))}})
                fo.write(json.dumps(s) + "\n")
                H = s["hits"]
                hv = [e for e in H if e["vis"] and not e["spike"]]
                rk1 = [e for e in H if e["reachable"] and e["k0"] <= 1 and not e["spike"]]
                print("%s vs %s %s s%d seat %s win=%s turns=%d" % (ent, opp, row["map"], row["seed"], us, s["winner"], s["turns"]))
                print("  sense: PRESSED %d CUT %d rounds, alert rounds %d; hit episodes %d (core vision, no spike %d: cls<=2r %d,"
                      " alert<=3r %d)" % (s["cls_rounds"][1], s["cls_rounds"][2], s["alert_rounds"], len(H), len(hv),
                                          sum(1 for e in hv if e["cls_delay"] is not None and e["cls_delay"] <= 2),
                                          sum(1 for e in hv if e["alert_delay"] is not None and e["alert_delay"] <= 3)))
                print("  heal: line heals %d; reachable k=1 episodes %d, healed %d, held %d; healed episodes held %d/%d" % (
                    s["line_heals"], len(rk1), sum(1 for e in rk1 if e["heals"]), sum(1 for e in rk1 if e["held"]),
                    sum(1 for e in H if e["heals"] and e["held"]), sum(1 for e in H if e["heals"])))
                print("  rebuild: kills %d (after hits %d, in spike reach %d), any rebuild within 10r %d (in live spike reach %d),"
                      " bot ld_rebuilds %s, bot reopen reports %s, board CLOSED->OPEN %d" % (
                          len(s["kills"]), sum(1 for k in s["kills"] if k["hit"]), sum(1 for k in s["kills"] if k["spike"]),
                          len(s["rebuilds"]), s["rebuild_in_spike"], s["bot_stats"].get("ld_rebuilds"),
                          s["bot_stats"].get("ld_reopen"), len(s["reopen"])))
                print("  reserve: departures %s" % [(d["r"], d["cls"], d["responders"], d["squad"], d["violation"]) for d in s["departures"]])
                print("  duel: %s" % [(d["r"], d["at"], d["enemy"], d["gone"]) for d in s["duel"]])
                print("  ring: first enemy barrier on ring %s, our entrance conveyors after it %d, max entrances held by enemy %d" % (
                    s["ring_barrier_first"], len(s["ring_conv_after"]), s["max_entr_enemy"]))
                print("  flow: PREP rounds with stock 60-139 and cls != INTACT %d; bot flow_hold %s" % (
                    s["flow_rounds"], s["bot_stats"].get("flow_hold")))
                print("  bot stats: %s" % json.dumps(s["bot_stats"], sort_keys=True))
                T = tot.setdefault(ent, {"games": 0, "wins": 0, "hits": 0, "hv": 0, "hv_cls2": 0, "hv_alert3": 0, "rk1": 0,
                                         "rk1_healed": 0, "rk1_held": 0, "line_heals": 0, "kills": 0, "rebuilds": 0,
                                         "reb_in_spike": 0, "deps": 0, "deps_pressed": 0, "viol": 0, "duel": 0,
                                         "duel_gone16": 0, "ring_trig": 0, "ring_conv": 0, "flow_rounds": 0, "reopen": 0,
                                         "ld_rebuilds": 0, "ld_reopen": 0, "ld_heals": 0, "ld_ring_conv": 0,
                                         "ld_duel_spikes": 0, "flow_hold": 0})
                T["games"] += 1
                T["wins"] += 1 if s["winner"] == us else 0
                T["hits"] += len(H)
                T["hv"] += len(hv)
                T["hv_cls2"] += sum(1 for e in hv if e["cls_delay"] is not None and e["cls_delay"] <= 2)
                T["hv_alert3"] += sum(1 for e in hv if e["alert_delay"] is not None and e["alert_delay"] <= 3)
                T["rk1"] += len(rk1)
                T["rk1_healed"] += sum(1 for e in rk1 if e["heals"])
                T["rk1_held"] += sum(1 for e in rk1 if e["held"])
                T["line_heals"] += s["line_heals"]
                T["kills"] += len(s["kills"])
                T["rebuilds"] += len(s["rebuilds"])
                T["reb_in_spike"] += s["rebuild_in_spike"]
                T["deps"] += len(s["departures"])
                T["deps_pressed"] += sum(1 for d in s["departures"] if d["cls"])
                T["intact_took"] = T.get("intact_took", 0) + sum(len(d["intact_took_responder"]) for d in s["departures"])
                T["viol"] += sum(len(d["violation"]) for d in s["departures"])
                T["duel"] += len(s["duel"])
                T["duel_gone16"] += sum(1 for d in s["duel"] if d["gone"] is not None and d["gone"] <= 16)
                T["ring_trig"] += 1 if s["ring_barrier_first"] is not None else 0
                T["ring_conv"] += len(s["ring_conv_after"])
                T["flow_rounds"] += s["flow_rounds"]
                T["reopen"] += len(s["reopen"])
                for k in ("ld_rebuilds", "ld_reopen", "ld_heals", "ld_ring_conv", "ld_duel_spikes", "flow_hold"):
                    T[k] += s["bot_stats"].get(k, 0) or 0
    print()
    print("TOTAL per entry")
    for ent, T in sorted(tot.items()):
        print("%-30s %s" % (ent, json.dumps(T)))


if __name__ == "__main__":
    main()
