#!/usr/bin/env python3
"""For question (a) of the Big O dissect (tied healing / builder-time lock), written after dissect_scan.py and the first
timelines were read (so: an analysis count, not a pre-registered detector). Per dissect game (dissect_games.py), over the
whole game and over rounds 0-300:
  heal rounds     (builder, round) pairs with a heal event of ours on a line tile of ours
  attached        of those, the healed tile was attacked by an enemy builder in that round or the round before
  free            the rest (no enemy builder attack on the tile in [r-1, r]); a free heal still mends earlier damage
  streaks         per builder, maximal runs of consecutive heal rounds on one tile (gap <= 1 round): the 5 longest with
                  (tile, first, last, length, attacked rounds inside, killed at the end?)
  builder share   heal rounds / builder-rounds alive
Replays through rr.open_game.
  python3 -I experiments/2026-11-21-v11-server/dissect_heal.py > dissect_heal.txt"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import games_v11  # noqa: E402,F401
import dissect_games  # noqa: E402
import rr  # noqa: E402

LINE = ("conveyor", "harvester", "splitter")


def main():
    for g in dissect_games.games():
        D = rr.decode.decode(rr.open_game(g), with_entities=True)
        us = g["us"]
        them = "B" if us == "A" else "A"
        N = len(D["rounds"])
        tile = {}
        att = set()          # (round, x, y) enemy builder attack on a building of ours
        heals = []           # (builder, round, x, y)
        kills = {}           # (x, y) -> rounds our line building there was removed
        for e in D["events"]:
            k = e[1]
            if k == "place":
                tile[(e[5], e[6])] = (e[2], e[4], e[3])
            elif k == "remove":
                if tile.get((e[5], e[6]), (None,))[0] == e[2]:
                    del tile[(e[5], e[6])]
                if e[3] == us and e[4] in LINE:
                    kills.setdefault((e[5], e[6]), []).append(e[0])
            elif k == "attack" and e[3] == them:
                b = tile.get((e[6], e[7]))
                if b and b[2] == us:
                    att.add((e[0], e[6], e[7]))
            elif k == "heal" and e[3] == us:
                b = tile.get((e[6], e[7]))
                if b and b[2] == us and b[1] in LINE:
                    heals.append((e[2], e[0], e[6], e[7]))
        alive = sum(D["rounds"][r][us]["kinds"].get("builder_bot", 0) for r in range(N))
        alive300 = sum(D["rounds"][r][us]["kinds"].get("builder_bot", 0) for r in range(min(300, N)))

        def attached(r, x, y):
            return (r, x, y) in att or (r - 1, x, y) in att
        H = heals
        H3 = [h for h in H if h[1] < 300]
        print("%s %s %s seat %s: heal rounds %d (attached %d, free %d), share %.3f | r0-300: %d (attached %d, free %d), share %.3f" % (
            g["label"], g["map"], "W" if g["won"] else "L", us, len(H), sum(1 for h in H if attached(*h[1:])),
            sum(1 for h in H if not attached(*h[1:])), len(H) / float(alive), len(H3), sum(1 for h in H3 if attached(*h[1:])),
            sum(1 for h in H3 if not attached(*h[1:])), len(H3) / float(alive300)))
        st = []
        by = {}
        for b, r, x, y in sorted(H, key=lambda h: (h[0], h[2], h[3], h[1])):
            by.setdefault((b, x, y), []).append(r)
        for (b, x, y), rs in by.items():
            a = rs[0]
            p = rs[0]
            for r in rs[1:] + [None]:
                if r is not None and r - p <= 2:
                    p = r
                    continue
                inside = sum(1 for q in range(a, p + 1) if attached(q, x, y))
                killed = next((q for q in kills.get((x, y), []) if p <= q <= p + 3), None)
                st.append((p - a + 1, (x, y), a, p, inside, killed))
                if r is not None:
                    a = p = r
        st.sort(reverse=True)
        for L, t, a, p, inside, killed in st[:5]:
            print("     streak %3d rounds on %s r%d-r%d, attacked rounds inside %d, killed at end %s" % (L, t, a, p, inside, killed))


if __name__ == "__main__":
    main()
