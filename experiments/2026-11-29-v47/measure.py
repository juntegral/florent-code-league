"""v47 build measure: per local replay and side, siege spikes (born r2 <= 64 of the enemy core, extract.py class
enemy_core) placed by r200, my siege spikes alive at r100/r200/r300 (Chebyshev <= 3 of the enemy core block),
connected Ti harvesters r150/r200 (graphfeat flow), Ti collected r200/end, winner.
Usage: python3 -I experiments/2026-11-29-v47/measure.py REPLAY... (A/B labels from the file name are not read: seat A
is the first bot of the run)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-29-top7-study"))
import extract as X  # noqa: E402
decode = X.decode


def cheb_fp(p, c):
    return max(max(c[0] - p[0], 0, p[0] - (c[0] + 1)), max(c[1] - p[1], 0, p[1] - (c[1] + 1)))


def main():
    for path in sys.argv[1:]:
        res, N, sides = X.analyze(path)
        D = decode.decode(path, True)
        cores = {c["team"]: tuple(c["pos"]) for c in D["header"]["cores"]}
        out = [os.path.basename(path), "win=%s r=%d %s" % (res["winner"], N, res["win_condition"][:9])]
        for t in "AB":
            o = "B" if t == "A" else "A"
            s = sides[t]
            sp = [l for l in D["lifetimes"] if l["kind"] == "spike" and l["team"] == t and cheb_fp((l["x"], l["y"]), cores[o]) <= 3]
            alive = [sum(1 for l in sp if l["born"] <= k and (l["died"] is None or l["died"] > k)) for k in (100, 200, 300)]
            f = lambda k: (s["flow"].get(k) or {}).get("conn_ti")  # noqa: E731
            c3by200 = sum(1 for l in sp if l["born"] <= 200)
            out.append("%s: siege200=%d c3by200=%d c3n=%d alive=%s conn150=%s conn200=%s ti200=%s tiEnd=%s" % (
                t, s["spike_class_by200"].get("enemy_core", 0), c3by200, len(sp), "/".join(map(str, alive)), f(150), f(200),
                s["ti_coll_at"].get(200), s["ti_coll_end"]))
        print(" | ".join(out))


if __name__ == "__main__":
    main()
