#!/usr/bin/env python3
"""Could a counter-race (all builders but one leave to hit the enemy core, 2 Ti / 2 damage a hit) beat the enemy's kill
of our core in the core_destroyed losses? Same game set as endings.py (held-out rows skipped, never decoded).
Per core_destroyed loss: S = the first round an enemy sentinel or gunner stands within Chebyshev 8 of our core block;
our stored titanium and builders at S; modelled kill round (addressable.kill_round: walk dist, passive income only,
no heal, no attacker lost) from S, and from an opening all-in (start r6, bank 230, 6 builders; [model]) ; the real end.
Usage: python3 -I experiments/2026-11-20-bottleneck-design/other-win-path/siege_race.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
sys.path.insert(0, HERE)
import decode  # noqa: E402
import holdout  # noqa: E402
from addressable import kill_round  # noqa: E402

SCR = os.environ.get("FLORENT_SCRATCH") or "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/florent/replays/"


def main():
    H = holdout.Holdout(ROOT)
    A = {(r["match_id"], r["game"]): r for r in (json.loads(x) for x in open(os.path.join(HERE, "assault.jsonl")))}
    out = []
    for line in open(os.path.join(HERE, "links_rows.jsonl")):
        g = json.loads(line)
        if "held_out" in g or g.get("mode") == "eco" or "go" not in g or H.why(g["match_id"], g["map"], g["opponent_id"]):
            continue
        if g["won"] or g["win_condition"] != "core_destroyed":
            continue
        D = decode.decode(os.path.join(SCR, "%s_game_%s.replay26" % (g["match_id"], g["game"])))
        cores = {c["team"]: tuple(c["pos"]) for c in D["header"]["cores"]}
        us = g["seat"]
        th = "B" if us == "A" else "A"
        cx, cy = cores[us]
        S = None
        for e in D["events"]:
            if e[1] == "place" and e[3] == th and e[4] in ("sentinel", "gunner"):
                d = max(max(cx - e[5], e[5] - cx - 1, 0), max(cy - e[6], e[6] - cy - 1, 0))
                if d <= 8:
                    S = e[0]
                    break
        a = A[(g["match_id"], g["game"])]
        end = len(D["rounds"]) - 1
        rec = {"opponent": g["opponent"], "map": g["map"], "end": end, "S": S, "dist": a["dist"], "go": g["go"],
               "safe100": a["snap"].get("100", {}).get("safe")}
        if S is not None:
            rw = D["rounds"][min(S, end)][us]
            rec["ti_S"] = rw["titanium"]
            rec["bots_S"] = rw["kinds"].get("builder_bot", 0)
            k = max(0, rec["bots_S"] - 1)
            rec["kill_from_S"] = kill_round(S, a["dist"], rw["titanium"], min(k, 8)) if k else None
        rec["kill_opening"] = kill_round(6, a["dist"], 230, 6)
        out.append(rec)
    with open(os.path.join(HERE, "siege_race.jsonl"), "w") as fh:
        for r in out:
            fh.write(json.dumps(r, sort_keys=True) + "\n")
    for o in sorted(set(r["opponent"] for r in out)):
        rs = [r for r in out if r["opponent"] == o]
        withS = [r for r in rs if r["S"] is not None]
        winS = [r for r in withS if r.get("kill_from_S") and r["kill_from_S"] + 10 <= r["end"]]
        winO = [r for r in rs if r["kill_opening"] and r["kill_opening"] + 10 <= r["end"]]
        ss = sorted(r["S"] for r in withS)
        print("%-22s cd-losses %2d | enemy turret within 8 of our core in %2d (S median %s, min %s) | modelled race from S won by >= 10 rounds: %2d | opening all-in won by >= 10 rounds: %2d" % (
            o, len(rs), len(withS), ss[len(ss) // 2] if ss else None, ss[0] if ss else None, len(winS), len(winO)))
        for r in sorted(rs, key=lambda r: (r["map"], r["end"])):
            print("    %-9s dist %2d end r%-4d S %-5s ti@S %-5s bots@S %-3s kill from S %-5s opening kill %-5s their core safe tiles r100 %s" % (
                r["map"], r["dist"], r["end"], r["S"], r.get("ti_S"), r.get("bots_S"), r.get("kill_from_S"), r["kill_opening"], r["safe100"]))


if __name__ == "__main__":
    main()
