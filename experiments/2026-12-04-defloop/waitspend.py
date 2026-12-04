"""Enemy spikes on our half that killed pieces of ours: rounds until our first spike beside them (or never), our stock
when they went up, and what we placed meanwhile (the first 20 rounds of the wait): where the answer's price went.
  python3 -I waitspend.py REPLAY..."""
import collections
import os
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.argv, ARGS = sys.argv[:1], sys.argv[1:]
src = open(os.path.join(HERE, "spikelife.py")).read().replace("\nmain()\n", "\n")
g = {"__file__": os.path.join(HERE, "spikelife.py")}
exec(src, g)


def main():
    spend = collections.Counter()
    waits, tis, n_never, n = [], [], 0, 0
    over = 0
    for p in ARGS:
        us = g["seat_of"](p)
        d, rows = g["analyse"](p)
        life = d["lifetimes"]
        end = len(d["rounds"])
        for rw in rows:
            if rw["killed"] == 0 or rw["heals"]:
                continue
            pos, b = rw["pos"], rw["born"]
            dd = rw["died"] if rw["died"] is not None else end
            cs = sorted(l["born"] for l in life if l["team"] == us and l["kind"] == "spike"
                        and g["cheb"]((l["x"], l["y"]), pos) == 1 and l["born"] < dd and (l["died"] is None or l["died"] > b))
            first = max(cs[0], b) if cs else None
            n += 1
            if first is None:
                n_never += 1
            w = (first if first is not None else dd) - b
            waits.append(w)
            tis.append(d["rounds"][b][us]["titanium"])
            if d["rounds"][b][us]["titanium"] >= 60:
                over += 1
            for l in life:
                if l["team"] == us and b <= l["born"] < b + min(w, 20) and l["kind"] != "builder_bot":
                    spend[l["kind"]] += 1
    print("unhealed killing enemy spikes on our half: n=%d never answered=%d wait median %d (mean %.1f) stock at birth "
          "median %d, >=60: %d" % (n, n_never, st.median(waits), st.mean(waits), st.median(tis), over))
    print("placed by us in the first 20 rounds of the wait:", dict(spend.most_common()))


main()
