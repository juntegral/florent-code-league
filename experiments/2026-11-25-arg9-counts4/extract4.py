"""Runs meas4.analyze over every filtered game (old common.load: forbidden maps and holdout removed BEFORE any decode),
for the 'came to our line' spikes of counts2 -> out/preempt.jsonl, out/games4.jsonl. python3 -I extract4.py [--limit N] [--workers W]"""
import sys, os, json, gzip, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg9-counts"))
import common
import meas4
from multiprocessing import Pool

SP = os.path.join(HERE, "..", "2026-11-25-arg9-counts2", "out", "spikes.jsonl.gz")


def work(a):
    g, rows = a
    import scene
    try:
        G = scene.track(g["path"], with_acts=False)
        res, go = meas4.analyze(G, g["seat"], rows)
        return dict(g, rows=res, open_at=go)
    except Exception as e:  # noqa
        import traceback
        return dict(g, error=repr(e), tb=traceback.format_exc()[-800:])


if __name__ == "__main__":
    lim = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
    wk = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 4
    gs, drop = common.load()
    assert not any(g["map"] in common.FORBID for g in gs)
    by = collections.defaultdict(list)
    for l in gzip.open(SP, "rt"):
        s = json.loads(l)
        if s["harvester_rel"] == "before" or s["conveyor_rel"] == "before":
            by[s["gid"]].append(s)
    gids = {g["gid"] for g in gs}
    assert set(by) <= gids, "spike games not in filtered load"
    jobs = [(g, by.get(g["gid"], [])) for g in gs]   # all filtered games (games without such spikes give the denominator for the open-tile counts)
    if lim:
        jobs = jobs[:lim]
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    n_err = nrow = 0
    with Pool(wk) as p, open(os.path.join(HERE, "out", "preempt.jsonl"), "w") as f, open(os.path.join(HERE, "out", "games4.jsonl"), "w") as fg:
        for r in p.imap_unordered(work, jobs, chunksize=2):
            if "error" in r:
                n_err += 1
                print("ERR", r["gid"], r["error"], r["tb"][-300:])
                continue
            rows = r.pop("rows")
            oa = r.pop("open_at")
            key = {k: r[k] for k in ("gid", "map", "seat", "opp", "band", "version", "rounds")}
            fg.write(json.dumps(dict(key, n_spikes=len(rows), open_at={str(k): v for k, v in oa.items()})) + "\n")
            for s in rows:
                f.write(json.dumps(s) + "\n")
                nrow += 1
    print("games", len(jobs), "errors", n_err, "rows", nrow, "dropped", drop)
    print("EXIT 1" if n_err else "EXIT 0")
