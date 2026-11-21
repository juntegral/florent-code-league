#!/usr/bin/env python3
"""Pre-registered behaviour scenes of v11's two new switches (docs/selection-argument-2.md sections 7, 8, as amended in 13)
on the server games of games_v11.games(): v11 (version 10) is judged; v10 (version 9) and v4d (version 5) are baselines on
the same opponent submissions (selection games: never an evaluation). Plus the plan timeline per game for the Big O look.
Definitions fixed before the first run of this script:

spawn.safe (7: "태어난 칸을 떠나지 못하고 죽은 우리 빌더 가운데, 태어날 때 1칸 안에 살아 있는 적 가시가 있었고 그 가시가 코어 시야
  안이던 것이 0"): as experiments/2026-11-21-v11-local/scene.py (same code): a builder of ours born at round >= 1 that never
  moved (no path entry) and died, with a live enemy spike at Chebyshev <= 1 of its birth tile at its birth round, that spike
  within r^2 36 of a core tile of ours (doc:897). born_reach = such births whatever happened next (spawn.safe should make it
  0: bots/v11/core_unit.py spawn). Undecidable (8): no game where a live enemy spike stood within Chebyshev 1 of one of our 12
  ring tiles (ring_spike_rounds = rounds with such a spike; ring_cover_all = rounds where every ring tile without a building
  of either side was in a live enemy spike's reach, i.e. spawn.safe holds every spawn; units on ring tiles are not counted).
gate.reserve2 (7: "출발 라운드에 살아 있는 알림 칸을 붙들고 있던 빌더(그 칸의 응답자로 지명됐거나 그 칸에 상태 1을 보고했고, 그 뒤 놓지
  않았고, 그 칸의 알림이 출발 라운드에도 실려 있다)가 그 출발의 출격조에 든다(한 번이라도)"): at every departure (head phase
  0 -> 1, bits 18-20) with cls != INTACT (head bits 27-28 at that round):
    live tiles  strict: the alert tile carried (squad word slot 11, valid bit 31, bits 19-24/25-30) in the departure round r;
                loose (the store carries one alert a round, rotating): carried in any round of [r-4, r+2].
    named       responder numbers (head bits 29-31 != 7) carried with a live tile in [r-4, r].
    reporters   R_THREAT (typ 6) reports in slots 12/13 (bots/v11/comms.py unpack_report; status = stamp low 3 bits:
                1 hit-and-answering, 0 released, 2 refused) on a live tile, the last one of that sender on that tile at or
                before r has status 1 (not let go since), the sender's builder alive at r (number -> id from slots 2/3).
    holders     named | reporters; a violation = a holder number set in the squad mask (slot 11 bits 0-6) in any round of
                [r, r+3]. Undecidable: no pressed departure.
  Limit (stated before the run): the replay keeps the store at the end of each round, so a report overwritten in the same
  round is not seen; the reporter set can only be smaller than the core's (a missed holder would hide a violation).
timeline    per game: GO, PLACE, FIRE rounds (first head phase 1, 2, 3), every departure (round, cls, squad, workers alive =
            our builders alive), builders alive at r50/100/150/200, titanium (stock) at r100/200/end, result.
  python3 -I experiments/2026-11-21-v11-server/switch_scenes.py OUT.jsonl > switch_scenes.txt"""
import json
import multiprocessing as mp
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import games_v11  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-21-v10-local"))
import rr  # noqa: E402
import scene  # noqa: E402

SEALED = games_v11.SEALED
NAME = games_v11.NAME


def one(g):
    try:
        path = rr.open_game(g)
    except rr.Refused as e:
        return {"gid": g["gid"], "refused": str(e)}
    if g["map"] in SEALED:
        return {"gid": g["gid"], "refused": "sealed"}
    us = g["us"]
    them = "B" if us == "A" else "A"
    rp = rr.decode.read_replay(path)
    D = rr.decode.decode(path, with_entities=True)
    st = scene.store_series(rp, us)
    N = len(st)
    core = next(c for c in D["header"]["cores"] if c["team"] == us)
    cx, cy = core["pos"]
    fp = [(cx + a, cy + b) for a in (0, 1) for b in (0, 1)]

    def r2core(x, y):
        return min((x - a) ** 2 + (y - b) ** 2 for a, b in fp)
    ring = scene.ring_tiles(cx, cy)
    # ---- enemy spikes and buildings over time
    espk = {}
    occ = {}             # (x, y) -> building id (either side, not builders / cores)
    occ_t = []           # per round: set of occupied ring tiles
    ev_by = {}
    for ev in D["events"]:
        ev_by.setdefault(ev[0], []).append(ev)
    ring_spike_rounds = 0
    ring_cover_all = 0
    live = {}
    for r in range(N):
        for ev in ev_by.get(r, []):
            if ev[1] == "place" and ev[4] not in ("builder_bot", "core"):
                occ[(ev[5], ev[6])] = ev[2]
                if ev[3] == them and ev[4] == "spike":
                    espk[ev[2]] = [ev[5], ev[6], r, None]
                    live[ev[2]] = (ev[5], ev[6])
            elif ev[1] == "remove":
                if occ.get((ev[5], ev[6])) == ev[2]:
                    del occ[(ev[5], ev[6])]
                if ev[2] in espk:
                    espk[ev[2]][3] = r
                    live.pop(ev[2], None)
        sp = list(live.values())
        if any(abs(sx - x) <= 1 and abs(sy - y) <= 1 for sx, sy in sp for x, y in ring):
            ring_spike_rounds += 1
            free = [t for t in ring if t not in occ]
            if free and all(any(abs(sx - x) <= 1 and abs(sy - y) <= 1 for sx, sy in sp) for x, y in free):
                ring_cover_all += 1
    # ---- spawn.safe
    sd = []
    born_reach = []
    for lf in D["lifetimes"]:
        if lf["team"] != us or lf["kind"] != "builder_bot" or lf["born"] < 1:
            continue
        b, x, y = lf["born"], lf["x"], lf["y"]
        spk = [s for s in espk.values() if s[2] <= b and (s[3] is None or s[3] > b) and abs(s[0] - x) <= 1
               and abs(s[1] - y) <= 1 and r2core(s[0], s[1]) <= 36]
        if spk:
            born_reach.append((b, x, y))
            if not lf.get("path") and lf["died"] is not None:
                sd.append((b, x, y, lf["died"]))
    # ---- number -> id
    num_hist = []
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

    def alive_id(bid, r):
        lf = life.get(bid)
        return lf is not None and lf["born"] <= r and (lf["died"] is None or lf["died"] > r)

    ours = [lf for lf in D["lifetimes"] if lf["team"] == us and lf["kind"] == "builder_bot"]

    def nb(r):
        return sum(1 for lf in ours if lf["born"] <= r and (lf["died"] is None or lf["died"] > r))
    carried = {}
    for r in range(N):
        v = st[r][11]
        if (v >> 31) & 1:
            carried[r] = (((v >> 19) & 63, (v >> 25) & 63), (st[r][0] >> 29) & 7)
    # R_THREAT reports, as seen at the end of each round, on value change
    threat = []          # (round, sender, (x, y), status)
    lastv = {12: None, 13: None}
    for r in range(N):
        for sl in (12, 13):
            v = st[r][sl]
            if v != lastv[sl] and (v >> 31) & 1 and (v >> 12) & 15 == 6:
                threat.append((r, (v >> 16) & 63, (v & 63, (v >> 6) & 63), ((v >> 22) & 511) & 7))
            lastv[sl] = v
    phase = [(st[r][0] >> 18) & 7 for r in range(N)]
    deps = []
    for r in range(1, N):
        if not (phase[r] == 1 and phase[r - 1] == 0):
            continue
        cls = (st[r][0] >> 27) & 3
        mask = set()
        for q in range(r, min(N, r + 4)):
            mask |= set(i for i in range(7) if (st[q][11] & 127) >> i & 1)
        d = {"r": r, "cls": cls, "squad": sorted(i for i in range(7) if (st[r][11] & 127) >> i & 1), "squad_r3": sorted(mask),
             "builders": nb(r)}
        if cls:
            strict = set([carried[r][0]]) if r in carried else set()
            loose = set(carried[q][0] for q in range(max(0, r - 4), min(N, r + 3)) if q in carried)
            out = {}
            for name, T in (("strict", strict), ("loose", loose)):
                named = set(carried[q][1] for q in range(max(0, r - 4), r + 1) if q in carried and carried[q][1] != 7
                            and carried[q][0] in T)
                lastst = {}
                for q, snd, xy, stt in threat:
                    if q <= r and xy in T:
                        lastst[(snd, xy)] = stt
                rep = set(snd for (snd, xy), stt in lastst.items() if stt == 1 and alive_id(id_of(snd, r), r))
                hold = named | rep
                out[name] = {"tiles": sorted(T), "named": sorted(named), "reporters": sorted(rep), "holders": sorted(hold),
                             "violation": sorted(hold & mask)}
            d.update(out)
        deps.append(d)
    rounds = D["rounds"]

    def at(r, k):
        r = min(r, len(rounds) - 1)
        return rounds[r][us][k]
    tl = {"go": next((r for r in range(N) if phase[r] >= 1), None), "place": next((r for r in range(N) if phase[r] >= 2), None),
          "fire": next((r for r in range(N) if phase[r] >= 3), None), "turns": N,
          "builders": {str(q): nb(q) for q in (50, 100, 150, 200) if q < N},
          "ti": {str(q): at(q, "titanium") for q in (100, 200, N - 1)}, "ti_end": at(N - 1, "titanium"),
          "ticoll_end": at(N - 1, "titanium_collected"), "core_hp_end": at(N - 1, "core_hp")}
    return {"gid": g["gid"], "meta": g, "spawn_deaths": sd, "born_reach": born_reach, "ring_spike_rounds": ring_spike_rounds,
            "ring_cover_all": ring_cover_all, "deps": deps, "threat_reports": len(threat), "timeline": tl}


def tag(s):
    m = s["meta"]
    return "%s %s %s#%s %s %s" % (m["opponent"][:9], m["map"], m["match_id"][:8], m["n"], m["us"], "W" if m["won"] else "L")


def main():
    G = games_v11.games()
    with mp.Pool(2) as pool:
        res = pool.map(one, G, chunksize=1)
    with open(sys.argv[1], "w") as fh:
        for x in res:
            fh.write(json.dumps(x, sort_keys=True) + "\n")
    bad = [x for x in res if "refused" in x or "error" in x]
    print("games %d %s, refused %d %s" % (len(res), dict(Counter(NAME[g["version"]] for g in G)), len(bad), bad[:3]))
    for v in (10, 9, 5):
        S = [x for x in res if "meta" in x and x["meta"]["version"] == v]
        print("\n==== %s (version %d): %d games" % (NAME[v], v, len(S)))
        rs = [s for s in S if s["ring_spike_rounds"]]
        print("  spawn.safe: games with a live enemy spike touching our ring %d (rounds with it %d, rounds with every free ring tile"
              " in reach %d); births within 1 of a live enemy spike in core vision %d; of them never moved and died %d" % (
                  len(rs), sum(s["ring_spike_rounds"] for s in S), sum(s["ring_cover_all"] for s in S),
                  sum(len(s["born_reach"]) for s in S), sum(len(s["spawn_deaths"]) for s in S)))
        for s in rs:
            print("     %s: ring-spike rounds %d, all-covered %d, births in reach %s, spawn deaths %s" % (
                tag(s), s["ring_spike_rounds"], s["ring_cover_all"], s["born_reach"][:6], s["spawn_deaths"][:6]))
        P = [(s, d) for s in S if s["meta"]["map"] != "oresund" for d in s["deps"] if d["cls"]]
        print("  gate.reserve2: departures %d, with cls != INTACT %d (PRESSED %d, CUT %d)" % (
            sum(len(s["deps"]) for s in S if s["meta"]["map"] != "oresund"), len(P), sum(1 for s, d in P if d["cls"] == 1),
            sum(1 for s, d in P if d["cls"] == 2)))
        for name in ("strict", "loose"):
            print("    [%s] departures with a holder %d, holders %d (named %d, reporters %d), violations %d %s" % (
                name, sum(1 for s, d in P if d[name]["holders"]), sum(len(d[name]["holders"]) for s, d in P),
                sum(len(d[name]["named"]) for s, d in P), sum(len(d[name]["reporters"]) for s, d in P),
                sum(len(d[name]["violation"]) for s, d in P),
                [(tag(s), d["r"], d[name]["violation"]) for s, d in P if d[name]["violation"]]))
        for s, d in P:
            print("     %s dep r%d cls %d squad %s builders %d | loose tiles %s named %s reporters %s" % (
                tag(s), d["r"], d["cls"], d["squad_r3"], d["builders"], d["loose"]["tiles"], d["loose"]["named"],
                d["loose"]["reporters"]))


if __name__ == "__main__":
    main()
