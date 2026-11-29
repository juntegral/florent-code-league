"""v52 build measure: per local replay, winner / rounds / win condition and per seat: connected Ti harvesters r200 and Ti
collected r200 (graphfeat flow via the top-7 study's extract.analyze), the raider's first enemy-half round of each raid
(dl raid.off half: "r<round> since=<name round>"), and the v52 decision-log marks in the replay stdout (raid.ferry build /
throw / landed / timeout, lau.snatch build / kill_mine / kill_pit / push / retire).
Usage: python3 -I experiments/2026-11-29-v52/measure.py REPLAY... (seat A is the first bot of the run)."""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-29-top7-study"))
import extract as X  # noqa: E402
decode = X.decode
MARKS = ("raid.ferry build", "raid.ferry throw", "raid.ferry landed", "raid.ferry timeout", "lau.snatch build",
         "lau.snatch kill_mine", "lau.snatch kill_pit", "lau.snatch push", "lau.snatch retire")


def main():
    for path in sys.argv[1:]:
        res, N, sides = X.analyze(path)
        ov = decode.overlays(path)
        out = [os.path.basename(path), "win=%s r=%d %s" % (res["winner"], N, res["win_condition"][:9])]
        lines = [(ov["team"].get(i), x) for r, i, x in ov["stdout"]]
        for t in "AB":
            s = sides[t]
            f = (s["flow"].get(200) or {}).get("conn_ti")
            mk = {}
            half = []
            for tm, x in lines:
                if tm != t:
                    continue
                for m in MARKS:
                    mk[m] = mk.get(m, 0) + len(re.findall("DL " + re.escape(m) + " ", x))
                for h in re.findall(r"DL raid\.off half r\d+ \S+ u\d+ \d+,\d+ [AB] r(\d+) since=(\d+)", x):
                    half.append("%s/%s" % (h[0], h[1]))
            out.append("%s: conn200=%s ti200=%s half=%s marks=%s" % (
                t, f, s["ti_coll_at"].get(200), ",".join(half) or "-",
                ",".join("%s=%d" % (m.split(" ")[0].split(".")[-1] + ":" + m.split(" ")[1], v) for m, v in mk.items() if v)))
        print(" | ".join(out))


if __name__ == "__main__":
    main()
