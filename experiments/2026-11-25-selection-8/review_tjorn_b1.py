#!/usr/bin/env python3
"""Review of docs/selection-argument-8.md 3.1 (마) B1 ③: the one local B1 fire with no divergence (tjorn, our seat B,
spike_raider, seed 1: experiments/2026-11-25-hyp-build/on_b1.txt:49 "fired 1 first_DL 63 first_div None"). What did the
ring builder do after its dot? Reads the local replay of that game (outside the repo, the hyp-build scratch) with
tools/replay/decode.py; nothing of the bot is run.
  python3 -I experiments/2026-11-25-selection-8/review_tjorn_b1.py REPLAY [UNIT_ID ORE_X ORE_Y DOT_ROUND]
Prints the harvester's build round at the ore, our barriers within Chebyshev 1 of it, the unit's hp changes and its
removal. Standard library only."""
import sys
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402


def main():
    rp = decode.read_replay(sys.argv[1])
    uid, ox, oy, r0 = (int(x) for x in (sys.argv[2:6] or (35615129, 13, 16, 63)))
    moves = 0
    for r, t in enumerate(rp.get("turns", [])):
        for u in t.get("updates", []):
            k = next(iter(u))
            v = u[k]
            if k == "place_entity":
                e = v.get("entity", {})
                p = e.get("position", {})
                if e.get("team", 0) == 1 and "harvester" in e and (p.get("x"), p.get("y")) == (ox, oy):
                    print("r%d our harvester placed at %d,%d" % (r, ox, oy))
                if e.get("team", 0) == 1 and "barrier" in e and max(abs(p.get("x", 0) - ox), abs(p.get("y", 0) - oy)) <= 1:
                    print("r%d our barrier in the ring at %d,%d" % (r, p.get("x"), p.get("y")))
            elif k == "update_hp" and v.get("id") == uid and r >= r0:
                print("r%d unit %d hp %+d" % (r, uid, v.get("delta", 0)))
            elif k == "remove_entity" and v.get("id") == uid:
                print("r%d unit %d removed" % (r, uid))
            elif k == "move_builder_bot" and v.get("id") == uid and r >= r0:
                moves += 1
    print("turns %d; moves of unit %d from r%d: %d" % (len(rp.get("turns", [])), uid, r0, moves))


if __name__ == "__main__":
    main()
