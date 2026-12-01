"""Winner flips between two result files of the same games (gauntlet run.py res.jsonl, or rungames.py lines with
--us FOLDER naming our side). python3 -I flips.py BASE.jsonl NEW.jsonl [--us-base F] [--us-new F]"""
import argparse, json
ap = argparse.ArgumentParser()
ap.add_argument("base")
ap.add_argument("new")
ap.add_argument("--us-base")
ap.add_argument("--us-new")
a = ap.parse_args()


def ld(p, us):
    out = {}
    for l in open(p):
        if not l.startswith("{"):
            continue
        g = json.loads(l)
        if "cell" in g:
            out[(g["cell"], g["seed"])] = (g["winner"] == "us", g["cond"], g["turns"], g["ti_us"], g["ti_them"], g["our_tb"], g["our_tle"])
        else:
            side = "A" if g["A"] == us else "B" if g["B"] == us else None
            if side is None:
                continue
            opp = g["B"] if side == "A" else g["A"]
            o = "B" if side == "A" else "A"
            out[(g["map"], side, opp, g["seed"])] = (g["winner"] == side, g["cond"], g["turns"], g["ti" + side], g["ti" + o],
                                                     g["tracebacks"], sum(g["tled"].values()))
    return out


A, B = ld(a.base, a.us_base), ld(a.new, a.us_new)
keys = sorted(set(A) & set(B))
print("games %d: base wins %d, new wins %d; new tracebacks %d, tle %d" % (
    len(keys), sum(A[k][0] for k in keys), sum(B[k][0] for k in keys), sum(B[k][5] for k in keys), sum(B[k][6] for k in keys)))
for k in keys:
    if A[k][0] != B[k][0]:
        print("flip", k, "W" if A[k][0] else "L", "->", "W" if B[k][0] else "L", B[k][1:5])
