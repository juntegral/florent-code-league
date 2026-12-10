#!/usr/bin/env python3
"""Pick the 7 games by the rule in PREREG.md (metadata only; replays are not opened).

  python3 -I experiments/2026-12-10-trigger-vs-baseline-fair/select_games.py REPLAY_DIR > games.json
"""
import json
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
STRENGTH = ["gg wp", "Clankers", "Merch Trader", "TF", "Fable Maximus"]
PRIOR = {"64b6a277-9478-49d7-ab35-16bf3b368b06_game_%d" % g for g in (1, 2, 3, 4)} | \
        {"8eecc810-c5f4-480c-bed6-6791d493e339_game_%d" % g for g in (2, 3, 5)} | \
        {"13186980-ffe2-49b3-970a-79e8f18fd86b_game_%d" % g for g in (6, 7)}
N, PER_SEAT, PER_MATCH = 7, 2, 3


def main():
    files = {f[:-len(".replay26")] for f in os.listdir(sys.argv[1]) if f.endswith(".replay26")}
    rows = [json.loads(l) for l in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl"))]
    sent = {}
    for l in open(os.path.join(ROOT, "ops", "challenges.jsonl")):
        c = json.loads(l)
        if c.get("match_id"):
            sent[c["match_id"]] = c.get("t") or ""
    for r in rows:
        r["ver"] = r.get("ver", r.get("version"))
        r["mid"] = r.get("match_id") or r["gid"].split("_game")[0]
    losses = [r for r in rows if r["gid"] in files and r.get("result") == 0.0 and isinstance(r["ver"], int)]
    vers = sorted({r["ver"] for r in losses}, reverse=True)
    for v in vers:
        pool = [r for r in losses if r["ver"] == v and r["gid"] not in PRIOR and r["opp"] in STRENGTH]
        if len(pool) < N:
            continue
        # strength asc, then newest match first, then highest game number first
        pool = sorted(pool, key=lambda r: (STRENGTH.index(r["opp"]), _neg(sent.get(r["mid"], "")), -r["game"]))
        for cap in (PER_MATCH, None):
            pick, per_match = [], {}

            def ok(r):
                return r not in pick and (cap is None or per_match.get(r["mid"], 0) < cap)

            def take(r):
                pick.append(r)
                per_match[r["mid"]] = per_match.get(r["mid"], 0) + 1
            for seat in ("A", "B"):
                for r in pool:
                    if sum(1 for p in pick if p["seat"] == seat) >= PER_SEAT:
                        break
                    if r["seat"] == seat and ok(r):
                        take(r)
            for r in pool:
                if len(pick) >= N:
                    break
                if ok(r):
                    take(r)
            if len(pick) == N:
                out = {"version": v, "cap_per_match": cap, "pool_size": len(pool),
                       "pool": [[r["gid"], r["opp"], r["seat"]] for r in pool],
                       "games": [{k: r[k] for k in ("gid", "mid", "game", "opp", "seat", "map", "cond", "rounds", "ver")}
                                 | {"sent": sent.get(r["mid"], "")} for r in pick]}
                json.dump(out, sys.stdout, indent=1, ensure_ascii=False)
                print()
                return
    sys.exit("no version has %d eligible losses" % N)


def _neg(s):
    # newest first for ISO strings: invert characters
    return "".join(chr(0x10FFFF - ord(c)) for c in s) if s else "\U0010FFFF"


if __name__ == "__main__":
    main()
