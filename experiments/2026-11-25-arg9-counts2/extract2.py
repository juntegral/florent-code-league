"""Runs meas2.analyze over every filtered game (old common.load) in parallel -> out/per_game2.jsonl, out/spikes.jsonl,
out/kills.jsonl. python3 -I extract2.py [--limit N] [--workers W]"""
import sys, os, json, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import meas2
import common
from multiprocessing import Pool


def work(g):
    import scene
    try:
        G = scene.track(g["path"], with_acts=False)
        res = meas2.analyze(G, g["seat"])
        return dict(g, res=res)
    except Exception as e:  # noqa
        import traceback
        return dict(g, error=repr(e), tb=traceback.format_exc()[-600:])


if __name__ == "__main__":
    lim = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
    wk = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 4
    gs, drop = common.load()      # forbidden maps and holdout removed before any decode
    assert not any(g["map"] in common.FORBID for g in gs)
    if lim:
        gs = gs[:lim]
    out = os.path.join(HERE, "out")
    os.makedirs(out, exist_ok=True)
    n_err = 0
    with Pool(wk) as p, open(os.path.join(out, "per_game2.jsonl"), "w") as f, \
            open(os.path.join(out, "spikes.jsonl"), "w") as fs, open(os.path.join(out, "kills.jsonl"), "w") as fk:
        for r in p.imap_unordered(work, gs, chunksize=2):
            if "error" in r:
                n_err += 1
                print("ERR", r["gid"], r["error"], r["tb"][-300:])
                continue
            res = r.pop("res")
            sp = res.pop("spikes")
            ks = res.pop("kills")
            r["res"] = res
            f.write(json.dumps(r) + "\n")
            key = {k: r[k] for k in ("gid", "map", "seat", "opp", "band", "version")}
            for s in sp:
                fs.write(json.dumps(dict(key, **s)) + "\n")
            for k in ks:
                fk.write(json.dumps(dict(key, **k)) + "\n")
    print("games", len(gs), "errors", n_err, "dropped", drop)
    print("EXIT 1" if n_err else "EXIT 0")
