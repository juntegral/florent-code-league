"""Run cutlib.analyze on the 35 PKG2 (v27) server games and the 35 v20 holdn games, both sides of every game (our side = is_us; the opponent
side is the mirror material). Asserts: map not sealed/verdict (common27.SEEN_FORBID), holdout flag false (both team ids), graphfeat.refuse_holdout
with both ids, before any decode. Never prints match_info.
  FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-cut-count/run_ours.py [LIMIT]  -> rows_ours.jsonl.gz, run_ours_log.txt (tee)"""
import gzip, json, os, sys, time
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
MAT = os.path.join(HERE, "..", "2026-11-27-arg11-material")
sys.path.insert(0, MAT)
sys.path.insert(0, HERE)
import common27 as common  # noqa: E402
sys.path.insert(0, os.path.join(common.ROOT, "tools", "replay"))
import graphfeat as GF  # noqa: E402
import common9 as c9  # noqa: E402
import cutlib  # noqa: E402


def work(a):
    g, S = a
    t = time.time()
    res = cutlib.analyze(g["path"], S)
    return {"gid": g["gid"], "arm": g["arm"], "map": g["map"], "team": g["team"], "side": S, "is_us": S == g["seat"],
            "seat": g["seat"], "res": res, "sec": round(time.time() - t, 1)}


def main():
    lim = int(sys.argv[1]) if len(sys.argv) > 1 else None
    print("$ FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-cut-count/run_ours.py %s\n" % (lim or ""))
    gs27, _ = common.load27()
    gs20, _ = c9.load9()
    gs20 = [g for g in gs20 if g["arm"] == "holdn" and os.path.isfile(g["path"])]
    games = []
    for g in gs27 + gs20:
        assert g["map"] not in common.SEEN_FORBID, g["map"]
        assert not g["holdout"], g["gid"]
        GF.refuse_holdout(g["path"], g["map"], g["team_id"])
        GF.refuse_holdout(g["path"], g["map"], common.OUR_ID)
        games.append(g)
    print("games: %d (pkg2 %d, v20holdn %d)" % (len(games), len(gs27), len(gs20)))
    jobs = [(g, S) for g in games for S in ("A", "B")]
    if lim:
        jobs = jobs[:lim]
    out = []
    with Pool(4) as p:
        for i, r in enumerate(p.imap(work, jobs)):
            out.append(r)
            if i % 20 == 0:
                print(i, r["gid"][:8], r["map"], r["side"], r["sec"], "s", flush=True)
    with gzip.open(os.path.join(HERE, "rows_ours.jsonl.gz"), "wt") as f:
        for r in out:
            f.write(json.dumps(r, default=list) + "\n")
    print("done", len(out), "rows; total sec", round(sum(r["sec"] for r in out), 1))


if __name__ == "__main__":
    main()
