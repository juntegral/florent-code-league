"""Local safety facts of run_seq.sh games: W/L, errors, our and their builders killed by enemy spikes, unspike dots
(spike.unspike, colour 218,40,77), r150 connected Ti both sides (../2026-11-29-v32/conn_count.py one()), tle, max unit-turn.
  python3 -I facts.py S A B SEED"""
import json, os, sys
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-29-v32"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-27-cut-count"))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import conn_count as CC  # noqa
import cutlib as CL  # noqa
import decode  # noqa
S, A, B, SEED = sys.argv[1:5]
tot = Counter()
print("$ python3 -I experiments/2026-11-29-v34e/facts.py", " ".join(sys.argv[1:]))
for m in ("senja", "fano", "dovre", "hallands", "tjorn", "heimaey"):
    for seat in "AB":
        n = "%s_%s_%s_s%s" % (A, m, seat, SEED)
        rp = os.path.join(S, "rep", n + ".replay")
        js = json.load(open(os.path.join(S, "err", n + ".json")))
        err = open(os.path.join(S, "err", n + ".err")).read()
        nerr = err.count("Traceback") + err.count("Error")
        ctx = CL.Ctx(rp)
        E = "B" if seat == "A" else "A"
        nerr += sum(1 for e in ctx.D["events"] if e[1] == "stdout_error")
        sk = {}
        for T in "AB":
            k = 0
            for b in ctx.bots[T]:
                d = b["died"]
                if d is None or d >= ctx.N - 1: continue
                p = ctx.bpos[b["id"]].get(d - 1) or (b["last_x"], b["last_y"])
                if ctx.cause(d, b["id"], T, p[0], p[1]) == "spike": k += 1
            sk[T] = k
        us = 0
        try:
            ov = decode.overlays(rp)
            dots = ov["dots"] if isinstance(ov, dict) else ov[0]
            us = sum(1 for d in dots if tuple(d[-3:]) == (218, 40, 77))
        except Exception:
            us = -1
        o1 = CC.one(rp, seat); o2 = CC.one(rp, E)
        win = js.get("winner") == seat
        print("%-9s seat %s %s r%-4s %-20s err %d | spike-killed builders us %d them %d | unspike dots %d | c150 us %s them %s | clast us %s them %s | tle %d max_us %d" % (
            m, seat, "W" if win else "L", js.get("turns"), js.get("win_condition"), nerr, sk[seat], sk[E], us,
            o1["c150"], o2["c150"], o1["clast"], o2["clast"], o1["tle"], o1["max_us"]))
        tot["W"] += win; tot["err"] += nerr; tot["sk_us"] += sk[seat]; tot["sk_them"] += sk[E]; tot["tle"] += o1["tle"]
        tot["c150_us"] += o1["c150"] or 0; tot["c150_them"] += o2["c150"] or 0; tot["us_dots"] += max(us, 0)
        tot["max_us"] = max(tot["max_us"], o1["max_us"])
print("TOTAL", dict(tot))
