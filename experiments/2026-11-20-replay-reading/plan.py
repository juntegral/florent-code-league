#!/usr/bin/env python3
"""Which gate of our plan held it back, round by round (a reading aid for steps 2-4; also used by the detector).

From our store (bots/v4d/comms.py): slot 0 head (pack_head: alarm bit 17, phase bits 18-20, hurt bit 25), slot 11 squad
(pack_squad: mask bits 0-6, fire bit 7, built bits 12-15, arrived bits 16-18). From the decoded state: stock =
ammo // 2 + voltium, titanium, and the cost scale
   scale = 1 + 0.01 (conveyors + splitters + barriers + mines) + 0.05 harvesters + 0.10 (launchers + spikes)
             + 0.20 (builders + gunners + sentinels)      [model: docs/florent-docs.md:1392, R-SCALE-01; standing entities]
   need_ti = 1.1 * sum_{k<4} int(30 (scale + 0.2 k))      (bots/v4d/strike.py:10-21)
Blocking reason per round (the first that applies; bots/v4d/strike.py:69-110):
   PREP  "volt<60" (stock < depart_volt)  |  "ti/cands" (stock >= 60 but no GO: the titanium forecast of strike.py:74,
         fewer than 2 candidates strike.py:80, or the retry gap strike.py:69; not told apart from a replay)
   GO    "no-arrival" (arrived == 0)  |  "wait-arrival" (some arrived, not all, within arrive_wait)
         |  "volt<140"  |  "ti<gate" (titanium < min(420, need_ti))
   PLACE / FIRE  "-"
Usage: python3 -I experiments/2026-11-20-replay-reading/plan.py G1 [G2 ...]   (labels of selection.json)"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rr  # noqa: E402

decode = rr.decode
SCALE = {"conveyor": 0.01, "splitter": 0.01, "barrier": 0.01, "mine": 0.01, "harvester": 0.05, "launcher": 0.10,
         "spike": 0.10, "builder_bot": 0.20, "gunner": 0.20, "sentinel": 0.20}


def need_ti(scale, guns=6):
    return 1.1 * sum(int(30 * (scale + 0.2 * k)) for k in range(min(guns, 4)))


def store(path, us):
    """Per round: our 16 store slots (carried forward)."""
    rp = decode.read_replay(path)
    key = "a" if us == "A" else "b"
    out, cur = [], None
    for turn in rp.get("turns", []):
        for u in turn.get("updates", []):
            if "update_players" in u:
                p = u["update_players"].get("players", {}).get(key)
                if p and p.get("communication"):
                    cur = [v & 0xFFFFFFFF for v in p["communication"]]
        out.append(cur)
    return out


def plan_rows(g):
    path = rr.open_game(g)
    us = g["us"]
    D = decode.decode(path)
    st = store(path, us)
    rows = []
    go_at = None
    for r, row in enumerate(D["rounds"]):
        t = row[us]
        sl = st[r] if r < len(st) and st[r] else None
        head = sl[0] if sl else 0
        valid = (head >> 24) & 1
        phase = (head >> 18) & 7 if valid else None
        sq = sl[11] if sl and len(sl) > 11 else 0
        arrived = (sq >> 16) & 7
        nsq = bin(sq & 127).count("1")
        scale = 1.0 + sum(SCALE.get(k, 0) * v for k, v in t["kinds"].items())
        need = need_ti(scale)
        stock = t["ammo"] // 2 + t["voltium"]
        if phase == 1 and go_at is None:
            go_at = r
        if phase == 0:
            go_at = None
        if phase is None:
            why = "?"
        elif phase == 0:
            why = "volt<60" if stock < 60 else "ti/cands"
        elif phase == 1:
            if arrived == 0:
                why = "no-arrival"
            elif arrived < nsq and r - go_at <= 60:
                why = "wait-arrival"
            elif stock < 140:
                why = "volt<140"
            elif t["titanium"] < min(420, need):
                why = "ti<gate"
            else:
                why = "gate-open?"
        else:
            why = "-"
        rows.append({"r": r, "phase": phase, "alarm": (head >> 17) & 1 if valid else None, "hurt": (head >> 25) & 1 if valid else None,
                     "squad": nsq, "arrived": arrived, "built": (sq >> 12) & 15, "fire": (sq >> 7) & 1, "stock": stock,
                     "ti": t["titanium"], "scale": round(scale, 2), "need_ti": round(need, 1), "why": why})
    return rows


def spans(rows, key):
    out = []
    for o in rows:
        v = o[key]
        if out and out[-1][2] == v:
            out[-1][1] = o["r"]
        else:
            out.append([o["r"], o["r"], v])
    return out


def main():
    for g in rr.selection():
        if sys.argv[1:] and g["label"] not in sys.argv[1:]:
            continue
        rows = plan_rows(g)
        print("%s %s %s: blocking reason by span (r_from-r_to reason [phase, stock, Ti, need_ti, squad/arrived at the span's end])" % (
            g["label"], g["opponent"], g["map"]))
        for a, b, v in spans(rows, "why"):
            o = rows[b]
            if b - a < 2 and v not in ("-",):
                continue
            print("   r%d-%d %-12s [phase %s stock %d Ti %d need_ti %.0f (gate %.0f) scale %.2f squad %d arrived %d built %d alarm %s]" % (
                a, b, v, o["phase"], o["stock"], o["ti"], o["need_ti"], min(420, o["need_ti"]), o["scale"], o["squad"], o["arrived"],
                o["built"], o["alarm"]))
        al = [(a, b) for a, b, v in spans(rows, "alarm") if v == 1]
        print("   alarm on: %d rounds in %d spans, first r%s" % (sum(b - a + 1 for a, b in al), len(al), al[0][0] if al else None))


if __name__ == "__main__":
    main()
