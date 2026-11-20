#!/usr/bin/env python3
"""Situation corpus: tools/replay/situations.py over every server game of ours we may read (ops/results.jsonl: every
version, ladder and challenges, wins and losses). Held-out games (tools/replay/holdout.py rules a-c, and
graphfeat.refuse_holdout inside situations.extract) are counted, never decoded. At most 4 worker processes.

  python3 -I experiments/2026-11-20-situations/build_corpus.py [--workers 4] [--corpus PATH]
Writes:
  games.jsonl (this folder)  one line per game: match, game, map, version, opponent, seat, won, status
                             (decoded / held_out: reason / missing_replay / error)
  --corpus (default <scratch>/situations/corpus.jsonl)  one line per decision point, with the game fields added
Replays: <scratch>/<match>_game_<n>.replay26 (ops/intel.py's naming; FLORENT_SCRATCH overrides). Read only."""
import argparse
import json
import multiprocessing as mp
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import holdout  # noqa: E402
import situations  # noqa: E402

SCR = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/"
COMMS = {1: "v1", 2: "v2"}          # ops/our_versions.json; 3 and later: the v3 head (bots/v3, v4*, v5-v8)


def read_jsonl(p):
    out = []
    for line in open(p):
        line = line.strip()
        if line:
            out.append(json.loads(line))
    return out


def work(job):
    g, path = job
    t = time.time()
    try:
        o = situations.extract(path, g["seat"], g["comms"], map_name=g["map"], opponent_id=g["opponent_id"])
    except SystemExit as e:
        return g, None, "held_out: %s" % e, time.time() - t
    except Exception as e:  # noqa: BLE001 (one bad replay must not stop the corpus)
        return g, None, "error: %s: %s" % (type(e).__name__, str(e)[:150]), time.time() - t
    return g, o, "decoded", time.time() - t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--corpus", default=os.path.join(SCR, "situations", "corpus.jsonl"))
    a = ap.parse_args()
    a.workers = max(1, min(4, a.workers))
    scratch = os.environ.get("FLORENT_SCRATCH") or os.path.join(SCR, "florent", "replays")
    H = holdout.Holdout(ROOT)
    games, jobs = [], []
    for r in read_jsonl(os.path.join(ROOT, "ops", "results.jsonl")):
        opp = r.get("opponent") or {}
        for gm in r.get("games", []):
            g = {"gid": "%s_%s" % (r["match_id"], gm["n"]), "match_id": r["match_id"], "game": gm["n"], "map": gm["map"],
                 "version": r.get("our_version"), "kind": r.get("kind"), "opponent": opp.get("team_name"),
                 "opponent_id": opp.get("team_id"), "seat": gm["our_side"], "won": gm.get("we_won"),
                 "win_condition": gm.get("win_condition"), "rounds": gm.get("rounds"),
                 "comms": COMMS.get(r.get("our_version"), "v3")}
            why = H.why(r["match_id"], gm["map"], opp.get("team_id"))
            if why or gm.get("scored_map"):
                g["status"] = "held_out: %s" % (why or "c: sealed scoring map")
                games.append(g)
                continue
            path = os.path.join(scratch, "%s_game_%s.replay26" % (r["match_id"], gm["n"]))
            if not os.path.isfile(path):
                g["status"] = "missing_replay"
                games.append(g)
                continue
            jobs.append((g, path))
    t0 = time.time()
    os.makedirs(os.path.dirname(os.path.abspath(a.corpus)), exist_ok=True)
    n_pts = 0
    secs = []
    with open(a.corpus, "w") as fc, mp.Pool(a.workers) as pool:
        for g, o, status, dt in pool.imap_unordered(work, jobs, chunksize=2):
            g["status"] = status
            secs.append(dt)
            if o is not None:
                g["first"] = o["game"]["first"]
                g["spike_chain_core"] = o["game"]["spike_chain_core"]
                g["layout"] = o["game"]["layout"]
                for p in o["points"]:
                    p.update({k: g[k] for k in ("gid", "map", "version", "kind", "opponent", "opponent_id", "seat")})
                    fc.write(json.dumps(p, separators=(",", ":")) + "\n")
                    n_pts += 1
            games.append(g)
    games.sort(key=lambda g: (g["match_id"], g["game"]))
    with open(os.path.join(HERE, "games.jsonl"), "w") as fg:
        for g in games:
            fg.write(json.dumps(g, sort_keys=True) + "\n")
    st = {}
    for g in games:
        k = g["status"].split(":")[0]
        st[k] = st.get(k, 0) + 1
    print("games %d: %s" % (len(games), ", ".join("%s %d" % kv for kv in sorted(st.items()))))
    print("decision points %d -> %s" % (n_pts, a.corpus))
    print("wall %.0f s with %d workers; per game median %.1f s, max %.1f s" % (
        time.time() - t0, a.workers, sorted(secs)[len(secs) // 2] if secs else 0, max(secs) if secs else 0))


if __name__ == "__main__":
    main()
