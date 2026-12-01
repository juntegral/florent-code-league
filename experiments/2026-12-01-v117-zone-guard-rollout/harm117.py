"""Server losses of a cell: what the guard could answer (v117 cell choice).
  python3 -I harm117.py REPLAY:SEAT [REPLAY:SEAT ...]
Per replay (us = SEAT): result, rounds, Ti collected us / them, our harvesters / conveyors destroyed, the enemy's harmful
builds beside my standing harvester / line (spike, sentinel, gunner, launcher, barrier within Chebyshev 1; run117.counts
e_harm) and the round of the first, and enemy builders that died."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run117 as R  # noqa: E402


def main():
    for a in sys.argv[1:]:
        rep, seat = a.rsplit(":", 1)
        d = R.D.decode(rep, with_entities=True)
        c = R.counts(rep, seat)
        th = "B" if seat == "A" else "A"
        res = d["result"]
        first = None
        mine = {}
        for e in d["events"]:
            if e[1] != "place":
                continue
            _r, _k, i, t, kind, x, y = e[:7]
            if t == seat and kind in ("harvester", "conveyor", "splitter"):
                mine[i] = (x, y)
            elif t == th and kind in ("spike", "sentinel", "gunner", "launcher", "barrier") and \
                    any(max(abs(x - q[0]), abs(y - q[1])) <= 1 for q in mine.values()):
                first = e[0]
                break
        died = sum(1 for e in d["lifetimes"] if e["team"] == th and e["kind"] == "builder_bot" and e["died"] is not None)
        print("%s us=%s winner=%s %s r%d Ti us/them %s/%s harv_lost %d conv_lost %d e_harm %d first r%s e_builders_died %d" % (
            os.path.basename(rep)[:18], seat, res["winner"], res["win_condition"], res["turns"],
            res[seat.lower() + "_titanium_collected"], res[th.lower() + "_titanium_collected"], c["harv_lost"], c["conv_lost"],
            c["e_harm"], first, died))


if __name__ == "__main__":
    main()
