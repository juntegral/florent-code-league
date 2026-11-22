#!/usr/bin/env python3
"""Diagnosis entry line.duel.in_vision = off (entries.DUEL_CLEAN_OFF; not an identity entry): for each game of
id_off_s0 against the v15 id_base_s0 game of the same opponent, map and seat, the first round where the two games differ
(tools/replay/branch.py fidelity) and the DL lines of the off game (duel spikes it placed: only out-of-vision ones are
expected; an in_vision line would be a corner duel, ring.corners is off here).
  python3 -I off_div.py OFF_ROWS.jsonl BASE_ROWS.jsonl"""
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import branch  # noqa: E402
import dl_decode  # noqa: E402

PARAMS = os.path.join(ROOT, "bots", "v15", "params.py")


def key(r):
    for seat, me, opp in (("A", r["a"], r["b"]), ("B", r["b"], r["a"])):
        if "/v15/id_" in me:
            return seat, opp, r["map"], r["seed"]
    raise ValueError(r["a"])


def main():
    off = [json.loads(ln) for ln in open(sys.argv[1])]
    base = {key(r): r for r in map(json.loads, open(sys.argv[2])) if "id_base_s0" in r["a"] + r["b"]}
    same = 0
    divs = []
    dlc = collections.Counter()
    for r in off:
        k = key(r)
        b = base[k]
        fid = branch.fidelity(b["replay_path"], r["replay_path"])
        out = dl_decode.read(r["replay_path"], PARAMS, k[0])
        lines = [(d["round"], d["decision"], d["method"], d["chosen"]) for d in out["lines"]]
        for ln in lines:
            dlc[ln[1:]] += 1
        d = fid["first_divergence"]
        same += d is None and b["res"] == r["res"]
        if d is not None:
            divs.append(d)
        print("seat %s %-18s %-22s first_div=%s  win base=%s off=%s  DL=%s" % (
            k[0], k[1].split("/")[-1], k[2], d, (b["res"] or {}).get("winner"), (r["res"] or {}).get("winner"),
            lines[:3]))
    print()
    print("games %d, same as SHIP3 base (no divergence, same result) %d, divergent %d" % (len(off), same, len(divs)))
    if divs:
        divs.sort()
        print("first divergence round: min %s, median %s, max %s" % (divs[0], divs[len(divs) // 2], divs[-1]))
    print("DL lines of the off games by (decision, method, chosen): %s" % dict(dlc))


if __name__ == "__main__":
    main()
