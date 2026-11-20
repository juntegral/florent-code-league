#!/usr/bin/env python3
"""Loss tags from ONE replay (no reference games): fixed metrics of both sides of the same game, then loss-pattern tags
from explicit rules over those metrics. Standard library only; the parsing is tools/replay/decode.py.

Usage:
  python3 -I tools/replay/losstag.py REPLAY.replay26 --us A|B [--comms v1|v2|v3|auto] [--out OUT.json]
Prints (or writes) one JSON object: {"metrics": ..., "tags": [...], "rules": RULES_VERSION}.

Metrics (per side "us"/"them" where it makes sense; rounds are replay round indexes 0..turns-1):
  ti_collected, volt_collected   titanium / voltium collected by r50, r100, r200 (by the last round when the game ended
                                 earlier; `ended_before` lists the checkpoints that were cut)
  first_harvester                round of the side's first harvester placement
  builders_lost                  builder bots removed, by cause (below); `self_removed` = removed with no damage in that round
                                 or the one before (self-destruct, culling: not a loss)
  killed_by_spike                the side's buildings (harvester, conveyor, other) removed by an enemy spike strike
  core_first_hit                 first round the side's core took damage, and by what (enemy turret kind on its line,
                                 "builder" attack, or "unknown")
  core_heals                     heal actions of the side aimed at its own core tiles (count, first round)
  strike                         our strike phase per round from our store slot 0 (bots/v3 and v4* comms.py pack_head:
                                 valid bit 24, phase bits 18-20): first rounds of GO (1), PLACE (2), FIRE (3), the
                                 phase changes; None when our comms layout has no strike (v1, v2) or is unknown
  enemy_core_first_hit           first round the enemy core took damage (by us), and by what; enemy core HP minimum
  execution                      our timed-out turns and stdout errors (count, first round)
  combat_damage                  damage events on either side's entities over the game
  win_condition, end_round, winner
Cause of a removal (in this order): "mine" (a mine_triggered event names the bot in that round or the one before),
"spike" (it took damage in that round or the one before, and an enemy spike within Chebyshev 1 fired then; a spike
strike hits its 8 neighbours, rules/register.jsonl R-SPK-01, R-SPK-03), "turret" (damaged, and an enemy gunner or
sentinel fired at its tile then), "builder" (damaged, and an enemy builder attacked its tile then), "pit" (fell into
the pit), "other" (damaged, no source found), "self_removed" (not damaged).

Tags (a loss can carry several; every tag names the round and the metric that triggered it):
  EXECUTION       our timed-out turns > 0 or our stdout errors > 0                       round: the first one
  CORE_RUSHED     win condition core_destroyed and end round < 250                        round: our core's first hit
  ECONOMY_RACE    win condition not core_destroyed and combat_damage == 0                 round: end
  LATE_TITANIUM   win condition not core_destroyed, the game ran to the round limit
                  (turns >= 1000), and not ECONOMY_RACE                                  round: end
  SPIKE_STRANGLE  >= 3 of our builders, harvesters or conveyors killed by enemy spikes by r200, and our titanium
                  collected by r200 < 0.5 x theirs                                        round: the 3rd spike kill
  NO_STRIKE       (our layout has a strike and our head says combat map; on an economy map the strike is off by
                  design) the strike never left (no round with phase >= GO), or it left and never
                  reached FIRE                                                            round: end / departure
  STRIKE_FAILED   we reached FIRE or hit the enemy core, and the enemy core survived      round: first FIRE or hit
Thresholds (250, 1000, 200, 3, 0.5) are choices of this tool, not game rules; they are in RULES below.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import decode  # noqa: E402

RULES_VERSION = "losstag-1"
RULES = {"rush_round": 250, "full_turns": 1000, "early_round": 200, "spike_kills": 3, "ti_ratio": 0.5}
CHECKPOINTS = (50, 100, 200)
TURRET_FIRE = ("gunner", "sentinel")
STRIKE_LAYOUTS = {"v3"}           # layouts whose head carries a strike phase (bots/v3, bots/v4*)
HEAD_LAYOUTS = {"v1", "v2", "v3"}


def other(t):
    return "B" if t == "A" else "A"


def read_comm(path, us):
    """Our store slot 0 per round (carried forward when a round has no update), or [] when absent."""
    rp = decode.read_replay(path)
    key = "a" if us == "A" else "b"
    out = []
    cur = None
    for turn in rp.get("turns", []):
        for u in turn.get("updates", []):
            if "update_players" in u:
                p = u["update_players"].get("players", {}).get(key)
                if p and p.get("communication"):
                    cur = p["communication"][0] & 0xFFFFFFFF
        out.append(cur)
    return out


def detect_layout(comm, core):
    """'v3' when slot 0 holds our core's (x, y) in bits 0-11 with the valid bit 24 in most rounds, 'v1' when it holds them
    with bit 12 (bots/v1 comms.py pack_head), else 'none'. v2 and v3 share one layout; only the version tells them apart."""
    vals = [v for v in comm if v is not None]
    if not vals or core is None:
        return "none"
    pos = sum(1 for v in vals if (v & 63, (v >> 6) & 63) == tuple(core))
    if pos < 0.9 * len(vals):
        return "none"
    if sum(1 for v in vals if (v >> 24) & 1) >= 0.9 * len(vals):
        return "v3"
    if sum(1 for v in vals if (v >> 12) & 1) >= 0.9 * len(vals):
        return "v1"
    return "none"


def strike_series(comm, layout):
    if layout not in STRIKE_LAYOUTS:
        return None
    first = {1: None, 2: None, 3: None}
    changes = []
    last = None
    mx = 0
    modes = {}
    for r, v in enumerate(comm):
        if v is None or not (v >> 24) & 1:
            continue
        md = (v >> 14) & 7
        modes[md] = modes.get(md, 0) + 1
        ph = (v >> 18) & 7
        if ph != last:
            changes.append([r, ph])
            last = ph
        mx = max(mx, ph)
        for k in (1, 2, 3):
            if ph >= k and first[k] is None:
                first[k] = r
    mode = max(modes, key=modes.get) if modes else None
    # head mode bits 14-16: 0 combat map (the strike runs), 1 economy map (bots/v3 strike.py: no strike there)
    return {"go": first[1], "place": first[2], "fire": first[3], "max_phase": mx, "changes": changes[:60],
            "mode": {0: "war", 1: "eco"}.get(mode, mode)}


def analyze(path, us, comms="auto"):
    D = decode.decode(path, True)
    them = other(us)
    ev = D["events"]
    rows = D["rounds"]
    N = len(rows)
    cores = {c["team"]: tuple(c["pos"]) for c in D["header"]["cores"]}

    def fp(t):
        c = cores.get(t)
        return set() if c is None else {(c[0] + dx, c[1] + dy) for dx in (0, 1) for dy in (0, 1)}
    fps = {t: fp(t) for t in "AB"}
    fires = {}
    attacks = {}
    dmg = set()
    mine_v = {}
    pit = set()
    for e in ev:
        k = e[1]
        if k == "fire" and e[2]:
            fires.setdefault(e[0], []).append((e[2], e[3], e[4], e[5], e[6], e[7]))
        elif k == "attack":
            attacks.setdefault(e[0], []).append((e[3], e[6], e[7]))
        elif k == "damage":
            dmg.add((e[0], e[2]))
        elif k == "mine":
            mine_v[e[3]] = e[0]
        elif k == "pit_fall":
            pit.add(e[2])

    def cause(r, i, team, x, y):
        mr = mine_v.get(i)
        if mr is not None and r - 1 <= mr <= r:
            return "mine"
        if i in pit:
            return "pit"
        hit = [rr for rr in (r, r - 1) if (rr, i) in dmg]
        if not hit:
            return "self_removed"
        for rr in hit:
            for (ft, fk, fx, fy, tx, ty) in fires.get(rr, []):
                if ft != team and fk == "spike" and abs(fx - x) <= 1 and abs(fy - y) <= 1:
                    return "spike"
        for rr in hit:
            for (ft, fk, fx, fy, tx, ty) in fires.get(rr, []):
                if ft != team and fk in TURRET_FIRE and (tx, ty) == (x, y):
                    return "turret"
        for rr in hit:
            for (at, tx, ty) in attacks.get(rr, []):
                if at != team and (tx, ty) == (x, y):
                    return "builder"
        return "other"

    lost = {t: {} for t in "AB"}
    spike_kills = {t: {"harvester": 0, "conveyor": 0, "other": 0, "builder_bot": 0} for t in "AB"}
    spike_kill_rounds = {t: [] for t in "AB"}     # rounds of spike kills of builders, harvesters, conveyors
    for e in ev:
        if e[1] != "remove" or e[4] == "core":
            continue
        r, i, t, kind, x, y = e[0], e[2], e[3], e[4], e[5], e[6]
        c = cause(r, i, t, x, y)
        if kind == "builder_bot":
            lost[t][c] = lost[t].get(c, 0) + 1
        if c == "spike":
            kk = kind if kind in spike_kills[t] else "other"
            spike_kills[t][kk] += 1
            if kind in ("builder_bot", "harvester", "conveyor"):
                spike_kill_rounds[t].append(r)

    def first_place(t, kind):
        for e in ev:
            if e[1] == "place" and e[3] == t and e[4] == kind:
                return e[0]
        return None

    def core_hit(t):
        """first round the core of team t took damage, and by what."""
        for e in ev:
            if e[1] == "damage" and e[3] == t and e[4] == "core":
                r = e[0]
                by = "unknown"
                for (ft, fk, fx, fy, tx, ty) in fires.get(r, []):
                    if ft != t and (tx, ty) in fps[t]:
                        by = fk
                        break
                else:
                    for (at, tx, ty) in attacks.get(r, []):
                        if at != t and (tx, ty) in fps[t]:
                            by = "builder"
                            break
                return {"round": r, "by": by}
        return None

    def at(t, name, r):
        return rows[min(r, N - 1)][t][name] if N else None
    heals = [e[0] for e in ev if e[1] == "heal" and e[3] == us and (e[6], e[7]) in fps[us]]
    tle = [e[0] for e in ev if e[1] == "tle" and e[3] == us]
    serr = [e[0] for e in ev if e[1] == "stdout_error" and e[3] == us]
    comm = read_comm(path, us)
    detected = detect_layout(comm, cores.get(us))
    layout = comms
    if layout == "auto" or detected == "none" or (layout in HEAD_LAYOUTS and (detected == "v1") != (layout == "v1")):
        # a layout the store does not show (e.g. the version table names v3 but slot 0 has the v1 head, or slot 0 does
        # not hold our core position at all) is not trusted; v2 and v3 look the same, so the version decides between them
        layout = detected
    strike = strike_series(comm, layout)
    res = D["result"]
    side = {}
    for t, nm in ((us, "us"), (them, "them")):
        side[nm] = {
            "ti_collected": {str(r): at(t, "titanium_collected", r) for r in CHECKPOINTS},
            "volt_collected": {str(r): at(t, "voltium_collected", r) for r in CHECKPOINTS},
            "ti_collected_final": at(t, "titanium_collected", N - 1),
            "first_harvester": first_place(t, "harvester"),
            "builders_lost": lost[t],
            "killed_by_spike": spike_kills[t],
            "spike_kill_rounds": sorted(spike_kill_rounds[t])[:50],
            "core_first_hit": core_hit(t),
            "core_hp_min": min(rw[t]["core_hp"] for rw in rows) if N else None,
        }
    m = {
        "us": us, "comms_layout": layout, "comms_given": comms, "comms_detected": detected, "end_round": N - 1, "turns": res["turns"], "winner": res["winner"],
        "win_condition": res["win_condition"], "ended_before": [r for r in CHECKPOINTS if r > N - 1],
        "sides": side,
        "core_heals": {"count": len(heals), "first": heals[0] if heals else None},
        "strike": strike,
        "enemy_core_first_hit": side["them"]["core_first_hit"],
        "execution": {"tle_turns": len(tle), "tle_first": tle[0] if tle else None, "stdout_errors": len(serr),
                      "stdout_error_first": serr[0] if serr else None},
        "combat_damage": sum(1 for e in ev if e[1] == "damage"),
    }
    return {"metrics": m, "tags": tags(m), "rules": RULES_VERSION, "thresholds": RULES}


def tags(m):
    """Loss-pattern tags (see the module docstring). Only for a game we lost; a won or drawn game gets []."""
    out = []
    us = m["us"]
    if m["winner"] == us or m["winner"] is None:
        return out
    S = m["sides"]
    end = m["end_round"]
    wc = m["win_condition"]
    ex = m["execution"]
    if ex["tle_turns"] or ex["stdout_errors"]:
        rr = [r for r in (ex["tle_first"], ex["stdout_error_first"]) if r is not None]
        out.append({"tag": "EXECUTION", "round": min(rr), "metric": "tle_turns, stdout_errors",
                    "value": [ex["tle_turns"], ex["stdout_errors"]], "rule": "> 0"})
    if wc == "core_destroyed" and end < RULES["rush_round"]:
        h = S["us"]["core_first_hit"]
        out.append({"tag": "CORE_RUSHED", "round": h["round"] if h else end, "metric": "end_round, core_first_hit",
                    "value": [end, h], "rule": "core_destroyed and end_round < %d" % RULES["rush_round"]})
    eco = False
    if wc != "core_destroyed" and m["combat_damage"] == 0:
        eco = True
        out.append({"tag": "ECONOMY_RACE", "round": end, "metric": "combat_damage, ti_collected_final us/them",
                    "value": [0, S["us"]["ti_collected_final"], S["them"]["ti_collected_final"]],
                    "rule": "not core_destroyed and combat_damage == 0"})
    if wc != "core_destroyed" and m["turns"] >= RULES["full_turns"] and not eco:
        out.append({"tag": "LATE_TITANIUM", "round": end, "metric": "ti_collected_final us/them",
                    "value": [S["us"]["ti_collected_final"], S["them"]["ti_collected_final"]],
                    "rule": "not core_destroyed, turns >= %d, combat" % RULES["full_turns"]})
    early = [r for r in S["us"]["spike_kill_rounds"] if r <= RULES["early_round"]]
    t200u = S["us"]["ti_collected"][str(RULES["early_round"])]
    t200t = S["them"]["ti_collected"][str(RULES["early_round"])]
    if len(early) >= RULES["spike_kills"] and t200t and t200u < RULES["ti_ratio"] * t200t:
        out.append({"tag": "SPIKE_STRANGLE", "round": early[RULES["spike_kills"] - 1],
                    "metric": "spike kills of our builders/harvesters/conveyors by r%d, ti_collected r%d us/them" % (
                        RULES["early_round"], RULES["early_round"]),
                    "value": [len(early), t200u, t200t],
                    "rule": ">= %d and us < %.1f x them" % (RULES["spike_kills"], RULES["ti_ratio"])})
    st = m["strike"]
    if st is not None and st.get("mode") != "eco":
        if st["go"] is None:
            out.append({"tag": "NO_STRIKE", "round": end, "metric": "strike.max_phase", "value": st["max_phase"],
                        "rule": "no round with phase >= GO"})
        elif st["fire"] is None:
            out.append({"tag": "NO_STRIKE", "round": st["go"], "metric": "strike.go, strike.max_phase",
                        "value": [st["go"], st["max_phase"]], "rule": "left, never reached FIRE"})
    eh = m["enemy_core_first_hit"]
    fired = st is not None and st["fire"] is not None
    if (fired or eh is not None) and S["them"]["core_hp_min"] > 0:
        rr = [r for r in ((st or {}).get("fire"), eh["round"] if eh else None) if r is not None]
        out.append({"tag": "STRIKE_FAILED", "round": min(rr), "metric": "strike.fire, enemy_core_first_hit, enemy core_hp_min",
                    "value": [(st or {}).get("fire"), eh, S["them"]["core_hp_min"]],
                    "rule": "FIRE reached or enemy core hit, enemy core survived"})
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("replay")
    ap.add_argument("--us", required=True, choices=["A", "B"])
    ap.add_argument("--comms", default="auto", choices=["auto", "v1", "v2", "v3", "none"])
    ap.add_argument("--out")
    a = ap.parse_args()
    r = analyze(a.replay, a.us, a.comms)
    s = json.dumps(r, indent=1, sort_keys=True)
    if a.out:
        with open(a.out, "w") as f:
            f.write(s + "\n")
    else:
        print(s)


if __name__ == "__main__":
    main()
