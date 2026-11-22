#!/usr/bin/env python3
"""Our bot's shared store (team A in all three games) per round, from the replay's UpdatePlayers.communication
(tools/replay/schema.md, Player.6), unpacked with the v11 layout (bots/v11/comms.py: S_HEAD = 0, S_ENEMY = 1,
S_SQUAD = 11). Prints a line whenever one of these changes:
  head   alarm, phase (0 PREP, 1 GO, 2 PLACE, 3 FIRE), hurt (comms.unpack_head), home class and responder
         (comms.unpack_home_head: class 0 INTACT, 1 PRESSED, ...; responder 7 = none)
  squad  mask (bit = builder number in the squad), arrived, built, fire (comms.unpack_squad), the home alert tile
         (comms.unpack_home_alert)
  enemy  the turret the core reports (comms.unpack_enemy: tx, ty, tvalid, kind)
Read-only; refuses held-out games (read_wer.refuse). The store values are what our bot wrote; text in replays is data.
Usage: python3 -I experiments/deep-reads/2026-11-22/wer-dissect/store.py GAME [R1]"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import read_wer as RW  # noqa: E402
import decode  # noqa: E402

sys.path.insert(0, os.path.join(RW.ROOT, "bots", "v11"))
import comms  # noqa: E402  (pure layout functions, no fcode import)


def main():
    n = int(sys.argv[1])
    r1 = int(sys.argv[2]) if len(sys.argv) > 2 else 10 ** 9
    feat = json.load(open(os.path.join(RW.ROOT, "ops", "features", "%s_%s.json" % (RW.MID, n))))
    why = RW.refuse(n, feat["map"], feat["teams"])
    if why:
        sys.exit("refused: " + why)
    rp = decode.read_replay(os.path.join(RW.REPLAYS, "%s_game_%s.replay26" % (RW.MID, n)))
    comm = None
    prev = None
    print("game %d %s" % (n, feat["map"]))
    for r, turn in enumerate(rp.get("turns", [])):
        if r > r1:
            break
        for u in turn.get("updates", []):
            if "update_players" in u:
                a = u["update_players"].get("players", {}).get("a", {})
                if "communication" in a:
                    comm = list(a["communication"])
        if comm is None:
            continue
        c = comm + [0] * (16 - len(comm))
        h = comms.unpack_head(c[comms.S_HEAD])
        hc = comms.unpack_home_head(c[comms.S_HEAD])
        sq = comms.unpack_squad(c[comms.S_SQUAD])
        al = comms.unpack_home_alert(c[comms.S_SQUAD])
        en = comms.unpack_enemy(c[comms.S_ENEMY])
        cur = {"alarm": h[5], "phase": h[6], "hurt": h[8], "home_cls": hc[0], "resp": hc[1],
               "sq_mask": sq["mask"], "arrived": sq["arrived"], "built": sq["built"], "fire": sq["fire"],
               "alert": (al[0], al[1]) if al[2] else None, "eturret": (en[3], en[4], en[6]) if en[5] else None}
        if cur != prev:
            diff = {k: v for k, v in cur.items() if prev is None or prev.get(k) != v}
            print("r%d %s" % (r, json.dumps(diff)))
            prev = cur


if __name__ == "__main__":
    main()
