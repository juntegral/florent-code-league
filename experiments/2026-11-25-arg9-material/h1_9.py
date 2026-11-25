"""H1 facts of every argument-9 game from the server replay with the counts-2 definitions (experiments/2026-11-25-arg9-counts2/meas2.py analyze, unchanged):
first_beside_h1 (first round an enemy spike is within Chebyshev 1 of H1), first_beside_conv1_fixed (beside H1's first conveyor but not beside H1), first_connected,
H1 death. Separate process on purpose (arg9-counts has its own `common` module). Reads scratch games9.json written from common9.load9().
  python3 -I experiments/2026-11-25-arg9-material/h1_9.py [--workers 4]  -> h1_9.json"""
import json, os, sys
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg9-counts2"))
import meas2   # noqa: E402  (puts arg8-cf scene on the path)
import scene   # noqa: E402
GAMES = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/arg9mat/games9.json"

def work(g):
    try:
        G = scene.track(g["path"], with_acts=False)
        res = meas2.analyze(G, g["seat"])
        h1 = res.get("h1")
        keep = None if h1 is None else {k: h1.get(k) for k in ("xy", "birth", "death", "n_ti_harv", "first_beside_h1", "first_connected", "first_conv_tile", "first_beside_conv1_fixed", "conv1_fixed_order", "first_beside_conv1_dynamic", "adj_core_direct")}
        return {"gid": g["gid"], "arm": g["arm"], "team": g["team"], "map": g["map"], "seat": g["seat"], "n": res["n"], "h1": keep}
    except Exception as e:
        import traceback
        return {"gid": g["gid"], "error": repr(e), "tb": traceback.format_exc()[-400:]}

if __name__ == "__main__":
    gs = json.load(open(GAMES))
    assert not any(g["map"] in {"lofoten", "samso", "inari", "sognefjord", "aland", "andoya", "gotland", "varanger"} for g in gs)
    print("$ python3 -I experiments/2026-11-25-arg9-material/h1_9.py (%d games)" % len(gs), flush=True)
    out = []
    with Pool(2) as p:
        for r in p.imap_unordered(work, gs):
            if "error" in r:
                print("EXIT 1", r["gid"], r["error"], r["tb"], flush=True)
            out.append(r)
    json.dump(sorted(out, key=lambda r: r["gid"]), open(os.path.join(HERE, "h1_9.json"), "w"), indent=1)
    print("games", len(out), "errors", sum("error" in r for r in out))
