"""Enemy spikes on our half that killed our pieces: was the answer's price there? Spike price estimated from the replay's
own building counts (docs/florent-docs.md 1395: scale +1% conveyor/splitter/barrier/mine, +5% harvester, +10%
launcher/spike, +20% builder/gunner/sentinel). Per spike: rounds from its birth to the first round our stock held a spike's
price ("pay"), and to our first spike beside it ("ans", or its death / the end). Splits the wait into "no Ti" and "Ti in
hand, no answer".   python3 -I answerwait.py REPLAY..."""
import collections
import os
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv, ARGS = sys.argv[:1], sys.argv[1:]
src = open(os.path.join(HERE, "spikelife.py")).read().replace("\nmain()\n", "\n")
g = {"__file__": os.path.join(HERE, "spikelife.py")}
exec(src, g)
W = {"conveyor": 1, "splitter": 1, "barrier": 1, "mine": 1, "harvester": 5, "launcher": 10, "spike": 10,
     "builder_bot": 20, "gunner": 20, "sentinel": 20}


def price(row):
    k = row["kinds"]
    sc = 100 + sum(W.get(n, 0) * c for n, c in k.items())
    return 20 * sc // 100


def main():
    tot = collections.Counter()
    nopay, idle = [], []
    scenes = []
    for p in ARGS:
        us = g["seat_of"](p)
        d, rows = g["analyse"](p)
        life = d["lifetimes"]
        end = len(d["rounds"])
        for rw in rows:
            if rw["killed"] == 0:
                continue
            pos, b = rw["pos"], rw["born"]
            dd = rw["died"] if rw["died"] is not None else end
            cs = sorted(l["born"] for l in life if l["team"] == us and l["kind"] == "spike"
                        and g["cheb"]((l["x"], l["y"]), pos) == 1 and l["born"] < dd and (l["died"] is None or l["died"] > b))
            ans = max(cs[0], b) if cs else dd
            pay = next((r for r in range(b, ans) if d["rounds"][r][us]["titanium"] >= price(d["rounds"][r][us])), ans)
            nopay.append(pay - b)
            idle.append(ans - pay)
            dk = "dcore<=2" if rw["dcore"] <= 2 else "dcore3-4" if rw["dcore"] <= 4 else "dcore5-8" if rw["dcore"] <= 8 else "dcore9+"
            tot[dk + " n"] += 1
            tot[dk + " idle10+"] += ans - pay >= 10
            tot[dk + " killed"] += rw["killed"]
            tot[dk + " idle_rounds"] += ans - pay
            tot["n"] += 1
            tot["pay_at_birth"] += pay == b and ans > b
            tot["ti_idle_10+"] += ans - pay >= 10
            if ans - pay >= 30 and len(scenes) < 12:
                scenes.append("%s %s b%d pay r%d ans %s dcore%d killed%d" % (
                    os.path.basename(p), pos, b, pay, ("r%d" % ans) if cs else "never(end r%d)" % dd, rw["dcore"], rw["killed"]))
    print(dict(tot))
    print("rounds without the price: median %d mean %.1f; rounds with it and no answer: median %d mean %.1f sum %d" % (
        st.median(nopay), st.mean(nopay), st.median(idle), st.mean(idle), sum(idle)))
    for s in scenes:
        print("   ", s)


main()
