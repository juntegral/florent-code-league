"""Runs meas3.analyze over every filtered game (old common.load: forbidden maps and holdout removed before any decode)
-> out/timeline.jsonl. python3 -I extract3.py [--limit N] [--workers W]"""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import meas3
import common
from multiprocessing import Pool


def work(g):
    import scene
    try:
        G = scene.track(g["path"], with_acts=False)
        return dict(g, rows=meas3.analyze(G, g["seat"]))
    except Exception as e:  # noqa
        import traceback
        return dict(g, error=repr(e), tb=traceback.format_exc()[-800:])


if __name__ == "__main__":
    lim = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
    wk = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 4
    gs, drop = common.load()
    assert not any(g["map"] in common.FORBID for g in gs)
    if lim:
        gs = gs[:lim]
    out = os.path.join(HERE, "out")
    os.makedirs(out, exist_ok=True)
    n_err = nrow = 0
    with Pool(wk) as p, open(os.path.join(out, "timeline.jsonl"), "w") as f, open(os.path.join(out, "games3.jsonl"), "w") as fg:
        for r in p.imap_unordered(work, gs, chunksize=2):
            if "error" in r:
                n_err += 1
                print("ERR", r["gid"], r["error"], r["tb"][-300:])
                continue
            rows = r.pop("rows")
            key = {k: r[k] for k in ("gid", "map", "seat", "opp", "band", "version")}
            fg.write(json.dumps(dict(key, rounds=r["rounds"], n_rows=len(rows))) + "\n")
            for s in rows:
                f.write(json.dumps(dict(key, **s)) + "\n")
                nrow += 1
    print("games", len(gs), "errors", n_err, "rows", nrow, "dropped", drop)
    print("EXIT 1" if n_err else "EXIT 0")
