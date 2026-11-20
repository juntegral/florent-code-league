"""Which strike gate held in the server top5 games where our squad departed (plan.md, change 1).
For every game of server_games.jsonl (set top5, versions 3 and 6, the seven dissectable maps) with a departure: our
titanium, Voltium stock (ammo // 2 + voltium, bots/v5b/strike.py:66) and unit count from tools/replay/decode.py rounds,
between the departure and the first FIRE (or the end). The gate out of PH_GO is stock >= fire_volt 140 and
titanium >= min(fire_ti 420, need_ti) once the squad has arrived (bots/v5b/strike.py:96-99, config.py:26); need_ti
depends on the cost scale, which the replay does not carry, so titanium is shown against 420 (always enough) and 200
(a low bound of need_ti: 1.1 * (30+36+42+48) = 171.6 at scale 100%).

graphfeat.refuse_holdout runs on every replay before it is opened; only the rows of server_games.jsonl are read.

Usage:
  python3 -I experiments/2026-11-20-v5b-transfer/plan_gates.py experiments/2026-11-20-v5b-transfer/server_games.jsonl \
      > experiments/2026-11-20-v5b-transfer/plan_gates.txt
"""
import json
import os
import statistics
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
import graphfeat  # noqa: E402

FIRE_VOLT = 140
DEPART_VOLT = 60
TOP5_MAPS = ("senja", "oresund", "fano", "dovre", "hallands", "tjorn", "heimaey")


def squad_series(path, us):
    """Our store slot 11 (comms.S_SQUAD: squad mask bits 0-6, arrived count bits 16-18; bots/v5b/comms.py:143-150, the
    same packing in bots/v3) per round, carried forward."""
    rp = decode.read_replay(path)
    key = "a" if us == "A" else "b"
    out = []
    cur = 0
    for turn in rp.get("turns", []):
        for u in turn.get("updates", []):
            if "update_players" in u:
                p = u["update_players"].get("players", {}).get(key)
                if p and p.get("communication") and len(p["communication"]) > 11:
                    cur = p["communication"][11] & 0xFFFFFFFF
        out.append((bin(cur & 127).count("1"), (cur >> 16) & 7))
    return out


def main():
    with open(sys.argv[1]) as fh:
        S = [json.loads(x) for x in fh if x.strip()]
    gs = [g for g in S if g["strike_go"] is not None]
    print("== strike gates between departure and first FIRE (or the end); stock = ammo // 2 + voltium")
    print("   %-5s %-13s %-8s %3s %4s %4s %4s | at go: %5s %5s | go..stop: %6s %7s %6s %6s %6s %6s %6s | %s" % (
        "ver", "opponent", "map", "won", "go", "fire", "end", "stock", "ti", "rounds", "stk_max", "stk140", "ti420",
        "ti200", "both", "ti_med", "units go/min/stop, sentinels max"))
    agg = {}
    spend = []
    squad = []
    for g in sorted(gs, key=lambda g: (g["version"], g["strike_fire"] is None, g["opponent"], g["map"])):
        assert g["map"] in TOP5_MAPS and g["src"] == "server"
        path = g["replay"]
        if not os.path.isfile(path):
            print("   missing replay %s" % os.path.basename(path))
            continue
        graphfeat.refuse_holdout(path)
        D = decode.decode(path, False)
        us = g["us"]
        rows = D["rounds"]
        go = g["strike_go"]
        stop = g["strike_fire"] if g["strike_fire"] is not None else rows[-1]["r"]
        seg = [row[us] for row in rows if go <= row["r"] <= stop]
        at_go = next(row[us] for row in rows if row["r"] >= go)
        stock = [x["ammo"] // 2 + x["voltium"] for x in seg]
        ti = [x["titanium"] for x in seg]
        n = len(seg)
        s140 = sum(1 for s in stock if s >= FIRE_VOLT)
        t420 = sum(1 for t in ti if t >= 420)
        t200 = sum(1 for t in ti if t >= 200)
        both = sum(1 for s, t in zip(stock, ti) if s >= FIRE_VOLT and t >= 420)
        units = [x["units"] for x in seg]
        sent = max(x["kinds"].get("sentinel", 0) for x in seg)
        acts = {}
        for e in D["events"]:
            if not go <= e[0] <= stop:
                continue
            if e[1] == "place" and e[3] == us:
                acts[e[4]] = acts.get(e[4], 0) + 1
            elif e[1] in ("heal", "attack") and e[3] == us:
                acts[e[1]] = acts.get(e[1], 0) + 1
        spend.append((g, n, acts))
        sq = squad_series(path, us)[go:stop + 1]
        size0 = max((a for a, b in sq[:5]), default=0)
        arr1 = sum(1 for a, b in sq if b >= 1)
        ready = sum(1 for k, (a, b) in enumerate(sq) if a > 0 and (b >= a or (b >= 1 and k > 60)))
        ready_stock = sum(1 for k, (a, b) in enumerate(sq) if a > 0 and (b >= a or (b >= 1 and k > 60))
                          and k < len(stock) and stock[k] >= FIRE_VOLT)
        ti_ready = [ti[k] for k, (a, b) in enumerate(sq) if a > 0 and (b >= a or (b >= 1 and k > 60))
                    and k < len(stock) and stock[k] >= FIRE_VOLT]
        squad.append((g, n, size0, max((b for a, b in sq), default=0), arr1, ready, ready_stock,
                      max(ti_ready) if ti_ready else None, sum(1 for a, b in sq if a == 0)))
        print("   v%d.%d  %-13s %-8s %3d %4d %4s %4d | %12d %5d | %15d %7d %6d %6d %6d %6d %6d | %d/%d/%d, %d" % (
            g["version"], g["run"], g["opponent"], g["map"], g["won"], go, g["strike_fire"], g["end_round"],
            at_go["ammo"] // 2 + at_go["voltium"], at_go["titanium"], n, max(stock), s140, t420, t200, both,
            statistics.median(ti), units[0], min(units), units[-1], sent))
        if g["strike_fire"] is None:
            k = "v%d never fired" % g["version"]
            a = agg.setdefault(k, {"games": 0, "stock_never_140": 0, "stock_140_ti_never_420": 0, "both_some_round": 0})
            a["games"] += 1
            if s140 == 0:
                a["stock_never_140"] += 1
            elif both == 0:
                a["stock_140_ti_never_420"] += 1
            else:
                a["both_some_round"] += 1
    print("== our paid actions between departure and first FIRE (or the end): placements by kind, heals (1 Ti each), "
          "builder attacks (2 Ti each)")
    for g, n, acts in spend:
        print("   v%d.%d  %-13s %-8s fire %-4s rounds %4d | %s" % (
            g["version"], g["run"], g["opponent"], g["map"], g["strike_fire"], n,
            ", ".join("%s %d" % (k, acts[k]) for k in sorted(acts))))
    print("== squad arrival (store slot 11) between departure and first FIRE (or the end). ready = every squad member "
          "arrived, or one arrived and more than arrive_wait 60 rounds passed (bots/v5b/strike.py:96-97)")
    print("   columns: squad size at go, max arrived, rounds with arrived >= 1, rounds ready, rounds ready and stock >= "
          "140, highest titanium in those rounds, rounds with an empty squad")
    for g, n, size0, amax, arr1, ready, rs, tmax, empty in squad:
        print("   v%d.%d  %-13s %-8s fire %-4s rounds %4d | squad %d, max arrived %d, arrived>=1 %d, ready %d, "
              "ready+stock %d, max ti then %s, empty squad %d" % (
                  g["version"], g["run"], g["opponent"], g["map"], g["strike_fire"], n, size0, amax, arr1, ready, rs,
                  tmax, empty))
    print("== departed and never fired, by the gate that was never met")
    for k in sorted(agg):
        print("   %s: %s" % (k, json.dumps(agg[k])))
    never_departed(S)


def never_departed(S):
    """War-mode games with no departure: was the Voltium stock ever >= depart_volt 60 (bots/v5b/strike.py:69,
    config.py:26)? The other departure gate is titanium + income * travel >= need_ti (strike.py:71-73)."""
    print("== war-mode games with no departure: Voltium stock against depart_volt 60")
    print("   columns: voltium collected at the end, max stock, rounds with stock >= 60 (our titanium and unit count "
          "in those rounds), our core first hit, end")
    tot = {}
    for g in sorted((g for g in S if g["strike_mode"] == "war" and g["strike_go"] is None),
                    key=lambda g: (g["version"], g["run"], g["opponent"], g["map"])):
        path = g["replay"]
        if not os.path.isfile(path):
            print("   missing replay %s" % os.path.basename(path))
            continue
        graphfeat.refuse_holdout(path)
        D = decode.decode(path, False)
        us = g["us"]
        rows = [row[us] for row in D["rounds"]]
        stock = [x["ammo"] // 2 + x["voltium"] for x in rows]
        vc = rows[-1]["voltium_collected"]
        s60 = sum(1 for s in stock if s >= DEPART_VOLT)
        k = "v%d" % g["version"]
        a = tot.setdefault(k, {"games": 0, "voltium_collected_0": 0, "stock_never_60": 0, "stock_60_some_round": 0})
        a["games"] += 1
        a["voltium_collected_0"] += 1 if vc == 0 else 0
        a["stock_never_60" if s60 == 0 else "stock_60_some_round"] += 1
        ti60 = [x["titanium"] for x, s in zip(rows, stock) if s >= DEPART_VOLT]
        un60 = [x["units"] for x, s in zip(rows, stock) if s >= DEPART_VOLT]
        if g["version"] == 6:
            print("   v%d.%d  %-13s %-8s won %d | volt collected %4d, max stock %4d, rounds stock>=60 %4d "
                  "(titanium then: max %s, median %s; units then: min %s), core first hit %s, end %d %s" % (
                      g["version"], g["run"], g["opponent"], g["map"], g["won"], vc, max(stock), s60,
                      max(ti60) if ti60 else None, statistics.median(ti60) if ti60 else None,
                      min(un60) if un60 else None,
                      (g["our_core_first_hit"] or {}).get("round"), g["end_round"], g["win_condition"]))
    for k in sorted(tot):
        print("   %s (per-game rows shown for v6 only): %s" % (k, json.dumps(tot[k])))


if __name__ == "__main__":
    main()
