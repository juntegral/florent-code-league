#!/usr/bin/env python3
"""Which of the 180 band combat games a zero-voltium builder assault on the enemy core (BREAK) could have reached,
under a stated model. Joins endings.jsonl and assault.jsonl (this folder). No replay is read here.

Trigger proxy (the bot's rule is in the design; this is what the saved checkpoints can show):
  STARVED at r200: no GO by r200 and voltium collected r100..r200 < 20.
Model [model, not a measurement]: every builder alive at r200 but one walks dist rounds (Manhattan core distance) and
hits the core once a round for 2 Ti / 2 damage (R-ATK-03, R-SCALE-03, R-ACT-01); money = titanium stored at r200 plus
passive income only, 2.5 a round (R-PASS-01); no enemy heal, no attacker lost. kill = first round the 500 HP are gone.
A game counts as reachable when the enemy core's safe tiles (assault.py) at r200 and r400 are >= 4 and the modelled kill
comes at least 20 rounds before the game's real end.
Usage: python3 -I experiments/2026-11-20-bottleneck-design/other-win-path/addressable.py"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def load(n):
    return {(r["match_id"], r["game"]): r for r in (json.loads(x) for x in open(os.path.join(HERE, n)) if x.strip())}


def kill_round(start, dist, bank, k, income=2.5):
    r = start + dist
    bank += income * dist
    hp = 500
    while hp > 0 and r < 1000:
        r += 1
        bank += income
        n = min(k, int(bank // 2))
        bank -= 2 * n
        hp -= 2 * n
    return r if hp <= 0 else None


def main():
    E, A = load("endings.jsonl"), load("assault.jsonl")
    opps = sorted(set(r["opponent"] for r in E.values()))
    tot = {}
    print("model check: kill_round(start 200, dist 30, bank 0, k 4) = %s ; bank 300 -> %s ; bank 300, k 7 -> %s ; opening all-in start 6 dist 30 bank 230 k 6 -> %s" % (
        kill_round(200, 30, 0, 4), kill_round(200, 30, 300, 4), kill_round(200, 30, 300, 7), kill_round(6, 30, 230, 6)))
    print("\nper opponent: games | STARVED trigger fires at r200 (losses / wins) | of the losses it fires in: enemy core safe>=4 at r200 and r400 | modelled kill >= 20 rounds before the real end (reachable) by ending")
    rows = []
    for o in opps:
        gs = [k for k in E if E[k]["opponent"] == o]
        fl, fw, safe, reach_tc, reach_cd = 0, 0, 0, 0, 0
        for k in gs:
            e, a = E[k], A[k]
            if "us_vc_200" not in e:
                continue
            go = e["go"]
            trig = (go is None or go > 200) and (e["us_vc_200"] - e["us_vc_100"]) < 20
            if not trig:
                continue
            if e["won"]:
                fw += 1
                rows.append((o, e["map"], "W", go, e["N"] - 1, None, None))
                continue
            fl += 1
            s2 = a["snap"].get("200", {}).get("safe", 0)
            s4 = a["snap"].get("400", {}).get("safe", s2)
            kk = max(0, e["us_bots_200"] - 1)
            kr = kill_round(200, a["dist"], e["us_ti_200"], min(kk, 8)) if kk else None
            ok = s2 >= 4 and s4 >= 4
            if ok:
                safe += 1
            reach = ok and kr is not None and kr + 20 <= e["N"] - 1
            if reach:
                if e["win_condition"] == "core_destroyed":
                    reach_cd += 1
                else:
                    reach_tc += 1
            rows.append((o, e["map"], "L:" + ("cd" if e["win_condition"] == "core_destroyed" else "tc"), go, e["N"] - 1, kr, "reach" if reach else ("guarded" if not ok else "late")))
        n200 = sum(1 for k in gs if "us_vc_200" in E[k])
        print("  %-22s games %2d (alive at r200: %2d) | trigger in losses %2d, in wins %2d | safe %2d | reachable: tc-losses %2d, cd-losses %2d" % (
            o, len(gs), n200, fl, fw, safe, reach_tc, reach_cd))
        for key, v in (("fl", fl), ("fw", fw), ("safe", safe), ("tc", reach_tc), ("cd", reach_cd)):
            tot[key] = tot.get(key, 0) + v
    print("  ALL: trigger in losses %(fl)d, in wins %(fw)d | safe %(safe)d | reachable tc %(tc)d, cd %(cd)d" % tot)
    print("\ngames the trigger fires in: opponent map result GO end modelled-kill verdict")
    for x in sorted(rows, key=lambda x: (x[0], x[1], x[2], x[4])):
        print("   %-22s %-9s %-5s go=%-5s end r%-4d kill %-5s %s" % tuple("-" if v is None else v for v in x))
    print("\nlosses that ended before r200 (no checkpoint; an r200 trigger is too late), per opponent:")
    for o in opps:
        print("  %-22s %d" % (o, sum(1 for k in E if E[k]["opponent"] == o and not E[k]["won"] and "us_vc_200" not in E[k])))
    print("\nGO without PLACE (the squad is already at the enemy core): per opponent losses / wins, and enemy core safe>=4 at r200")
    for o in opps:
        gs = [k for k in E if E[k]["opponent"] == o and E[k]["go"] is not None and E[k].get("place") is None]
        print("  %-22s n %2d  lost %2d  | safe>=4 at r100: %2d" % (o, len(gs), sum(1 for k in gs if not E[k]["won"]),
              sum(1 for k in gs if A[k]["snap"].get("100", {}).get("safe", 0) >= 4)))
    print("\ntiebreak conversion: tc-losses where our stored titanium at the end, turned into collected at 10 per 40 stored [model: harvester at scale 2.5 costs 50, the stack returns 10], would have passed their total")
    for k, e in E.items():
        if not e["won"] and e["win_condition"] == "titanium_collected" and e["us_tc_end"] + e["us_ti_end"] / 4.0 > e["th_tc_end"]:
            print("   %-22s %-9s us %d + stored %d vs them %d" % (e["opponent"], e["map"], e["us_tc_end"], e["us_ti_end"], e["th_tc_end"]))


if __name__ == "__main__":
    main()
