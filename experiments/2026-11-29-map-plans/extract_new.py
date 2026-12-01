"""Per-game, per-side metrics for games in games_index.jsonl that the top-7 study did not decode (the 8 newly opened maps
and our newer games).  Same definitions as experiments/2026-11-29-top7-study/extract.py (its analyze() is reused).
Usage: python3 -I extract_new.py > sides_new.jsonl   (skips held-out games; drops a game whose decoded winner/rounds differ)"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common_mp import ROOT, TOP7, US, blocked  # noqa: E402
sys.path.insert(1, os.path.join(ROOT, "experiments", "2026-11-29-top7-study"))
from extract import analyze, oth  # noqa: E402


def main():
    old = {json.loads(l)["gid"] for l in open(os.path.join(ROOT, "experiments", "2026-11-29-top7-study", "sides.jsonl"))}
    idx = [json.loads(l) for l in open(os.path.join(HERE, "games_index.jsonl"))]
    for g in idx:
        gid = "%s_%s" % (g["match_id"], g["game"])
        if gid in old or not g.get("replay") or not os.path.isfile(g["replay"]):
            continue
        if blocked(g["match_id"], g["map"], [g["A"]["id"], g["B"]["id"]]):
            continue
        try:
            res, N, sides = analyze(g["replay"])
        except Exception as e:  # noqa: BLE001
            sys.stderr.write("FAIL %s %s\n" % (gid, e))
            continue
        if res["winner"] != g["winner_side"] or res["turns"] != g["rounds"]:
            sys.stderr.write("MISMATCH %s\n" % gid)
            continue
        for t in "AB":
            me, op = g[t], g[oth(t)]
            if me["id"] not in TOP7 and me["id"] != US:
                continue
            row = {"gid": gid, "map": g["map"], "seat": t, "team": TOP7.get(me["id"], "us"), "v": me["v"],
                   "opp": TOP7.get(op["id"], "us" if op["id"] == US else op["name"]), "opp_v": op["v"],
                   "won": res["winner"] == t, "cond": res["win_condition"], "rounds": N, "completed_at": g["completed_at"]}
            row.update(sides[t])
            row["opp_ti_coll_at"] = sides[oth(t)]["ti_coll_at"]
            row["opp_flow150_conn_ti"] = (sides[oth(t)]["flow"][150] or {}).get("conn_ti")
            row["opp_ti_harv_at"] = sides[oth(t)]["ti_harv_at"]
            print(json.dumps(row, sort_keys=True))
            sys.stdout.flush()


if __name__ == "__main__":
    main()
