"""Runs meas.analyze over every filtered game (common.load) in parallel; writes out/per_game.jsonl (one row per game).
python3 -I extract.py [--limit N] [--workers W]"""
import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common
from multiprocessing import Pool


def work(g):
    import meas, scene
    try:
        t0 = time.time()
        G = scene.track(g["path"], with_acts=False)
        res = meas.analyze(G, g["seat"])
        res.pop("_conn", None)
        winner_ok = None
        w = G.result.get("winner") if isinstance(G.result, dict) else None
        if w in ("A", "B"):
            winner_ok = ((w == g["seat"]) == bool(g["we_won"]))
        return dict(g, res=res, winner_consistent=winner_ok, secs=round(time.time() - t0, 2))
    except Exception as e:  # noqa
        import traceback
        return dict(g, error=repr(e), tb=traceback.format_exc()[-600:])


if __name__ == "__main__":
    lim = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
    wk = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 4
    gs, drop = common.load()
    if lim:
        gs = gs[:lim]
    os.makedirs("out", exist_ok=True)
    n_err = 0
    with Pool(wk) as p, open("out/per_game.jsonl", "w") as f:
        for k, r in enumerate(p.imap_unordered(work, gs, chunksize=2)):
            f.write(json.dumps(r) + "\n")
            if "error" in r:
                n_err += 1
                print("ERR", r["gid"], r["error"], r["tb"][-300:])
    print("games", len(gs), "errors", n_err, "dropped", drop)
    if n_err:
        print("EXIT 1")
