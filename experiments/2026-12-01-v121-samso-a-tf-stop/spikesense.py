"""v121: does TF's walker stay out of our spikes' reach? For each decoded server game (seat A = us), every TF builder's
tile at the end of each round vs our spikes alive then (built <= that round, not yet removed): rounds spent in reach
(Chebyshev 1), and the round after each new spike whose reach held a TF builder (did it step out?).
  python3 -I spikesense.py DEC.json ...      (tools/replay/decode.py --entities output)"""
import json
import sys


def main():
    tot_r = tot_in = 0
    for f in sys.argv[1:]:
        d = json.load(open(f))
        L = d["lifetimes"]
        spikes = [(e["x"], e["y"], e["born"], e["died"] if e["died"] is not None else 10 ** 6)
                  for e in L if e["team"] == "A" and e["kind"] == "spike"]
        rows = []
        for e in L:
            if e["team"] != "B" or e["kind"] != "builder_bot":
                continue
            pos = {}
            last = None
            path = {t: (x, y) for t, x, y in e.get("path", [])}
            end = e["died"] if e["died"] is not None else d["result"]["turns"]
            for t in range(e["born"], end + 1):
                last = path.get(t, last)
                pos[t] = last
            n_r = n_in = 0
            new_hits = []
            for t, p in sorted(pos.items()):
                if p is None or p[0] > 12:
                    continue        # only our half of samso (x <= 12)
                live = [s for s in spikes if s[2] <= t < s[3]]
                n_r += 1
                inr = [s for s in live if max(abs(s[0] - p[0]), abs(s[1] - p[1])) <= 1]
                if inr:
                    n_in += 1
                for s in live:
                    if s[2] == t and max(abs(s[0] - p[0]), abs(s[1] - p[1])) <= 1:
                        q = pos.get(t + 1)
                        out = q is not None and max(abs(s[0] - q[0]), abs(s[1] - q[1])) > 1
                        new_hits.append("spike %d,%d r%d: bot %d,%d -> r%d %s (%s)" % (
                            s[0], s[1], t, p[0], p[1], t + 1, q, "out" if out else "STAYS"))
            if n_r:
                print("%s bot %d born r%d: rounds on our half %d, in reach of our spike %d" % (
                    f.split("/")[-1], e["id"], e["born"], n_r, n_in))
                for h in new_hits:
                    print("   ", h)
            tot_r += n_r
            tot_in += n_in
    print("TOTAL rounds on our half %d, in reach %d" % (tot_r, tot_in))


main()
