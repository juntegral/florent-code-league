#!/usr/bin/env python3
"""Identity "switch off = base" (experiments/2026-11-25-hyp-build): pairs the games of the base entry (bots/v15 at the
base commit, SHIP3D) with the games of the candidate entry (the new tree, SHIP3D: every new switch off) by seat,
opponent, map and seed. A pair is SAME when tools/replay/branch.py fidelity finds no round where the state differs
(entities with kind, tile, HP, direction, team; team numbers; the 16-slot store), both games have as many rounds, and
the CLI results are equal. Also counted: exit codes, tracebacks, timed-out turns.
  python3 -I identity.py BASE_ROWS.jsonl CAND_ROWS.jsonl --base id_base.py --cand id_off.py"""
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import branch  # noqa: E402


def arg(name):
    return sys.argv[sys.argv.index(name) + 1]


def load(path, ent):
    out = {}
    for ln in open(path):
        r = json.loads(ln)
        for seat, me, opp in (("A", r["a"], r["b"]), ("B", r["b"], r["a"])):
            if me.endswith("/" + ent):
                out[(seat, opp.split("/")[-1], r["map"], r["seed"])] = r
    return out


def main():
    base = load(sys.argv[1], arg("--base"))
    cand = load(sys.argv[2], arg("--cand"))
    tot = collections.Counter()
    for k in sorted(cand):
        c = cand[k]
        b = base.get(k)
        if b is None:
            tot["unpaired"] += 1
            continue
        fid = branch.fidelity(b["replay_path"], c["replay_path"])
        same = fid["first_divergence"] is None and fid["rounds_server"] == fid["rounds_local"] and b["res"] == c["res"]
        bad = sum(1 for x in (b, c) if x["exit"] != 0 or x.get("stderr_tb") or (x.get("replay") or {}).get("stdout_errors"))
        tle = sum(sum((x.get("replay") or {}).get("tle_turns", {}).values()) for x in (b, c))
        tot["pairs"] += 1
        tot["same"] += same
        tot["bad_runs"] += bad
        tot["tle_turns"] += tle
        print("seat %s %-16s %-22s s%d %s first_div=%s rounds=%d/%d win=%s %s" % (
            k[0], k[1], k[2], k[3], "SAME" if same else "DIFF", fid["first_divergence"], fid["rounds_server"],
            fid["rounds_local"], (c["res"] or {}).get("winner"), "" if same else (fid["diff"] or [])[:2]))
    print()
    print("pairs %d  same %d  unpaired %d  bad runs %d  timed-out turns %d" % (
        tot["pairs"], tot["same"], tot["unpaired"], tot["bad_runs"], tot["tle_turns"]))


if __name__ == "__main__":
    main()
