#!/usr/bin/env python3
"""An early, opponent-blind signal for "the voltium path will be blocked": what stands or walks near OUR core early.
Same game set as endings.py (held-out rows skipped, never decoded). Per game (tools/replay/decode.py, lifetimes paths):
  B6  first round an enemy builder is within Chebyshev 6 of our 2x2 core block (the core sees r2 36, doc:1366)
  nB  distinct enemy builders seen within 6 of our core by r40 and by r80
  T6  first round an enemy building other than a conveyor (spike, sentinel, gunner, barrier, launcher, harvester)
      stands within Chebyshev 6 of our core, and its kind
Printed per opponent with our result, so that a rule can be read off the wins (where it must stay silent).
Usage: python3 -I experiments/2026-11-20-bottleneck-design/other-win-path/early_signal.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
import holdout  # noqa: E402

SCR = os.environ.get("FLORENT_SCRATCH") or "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/florent/replays/"


def med(v):
    v = sorted(x for x in v if x is not None)
    return v[len(v) // 2] if v else None


def main():
    H = holdout.Holdout(ROOT)
    out = []
    for line in open(os.path.join(HERE, "links_rows.jsonl")):
        g = json.loads(line)
        if "held_out" in g or g.get("mode") == "eco" or "go" not in g or H.why(g["match_id"], g["map"], g["opponent_id"]):
            continue
        D = decode.decode(os.path.join(SCR, "%s_game_%s.replay26" % (g["match_id"], g["game"])), True)
        cores = {c["team"]: tuple(c["pos"]) for c in D["header"]["cores"]}
        us = g["seat"]
        th = "B" if us == "A" else "A"
        cx, cy = cores[us]

        def dc(x, y):
            return max(max(cx - x, x - cx - 1, 0), max(cy - y, y - cy - 1, 0))
        seen = {}
        for lf in D["lifetimes"]:
            if lf.get("team") != th or lf.get("kind") != "builder_bot":
                continue
            for (r, x, y) in lf.get("path", []):
                if dc(x, y) <= 6:
                    seen[lf["id"]] = r
                    break
        T6 = None
        for e in D["events"]:
            if e[1] == "place" and e[3] == th and e[4] not in ("builder_bot", "conveyor", "core", "splitter") and dc(e[5], e[6]) <= 6:
                T6 = (e[0], e[4])
                break
        rs = sorted(seen.values())
        out.append({"opponent": g["opponent"], "map": g["map"], "won": g["won"], "go": g["go"], "end": len(D["rounds"]) - 1,
                    "win_condition": g["win_condition"], "B6": rs[0] if rs else None, "nB40": sum(1 for r in rs if r <= 40),
                    "nB80": sum(1 for r in rs if r <= 80), "T6": T6[0] if T6 else None, "T6kind": T6[1] if T6 else None})
    with open(os.path.join(HERE, "early_signal.jsonl"), "w") as fh:
        for r in out:
            fh.write(json.dumps(r, sort_keys=True) + "\n")
    print("games %d" % len(out))
    print("per opponent x result: n | B6 by r40 / by r80 / never | T6 by r60 / by r100 | median B6, T6 | first T6 kinds")
    for o in sorted(set(r["opponent"] for r in out)):
        for w in (True, False):
            rs = [r for r in out if r["opponent"] == o and r["won"] == w]
            if not rs:
                continue
            kinds = {}
            for r in rs:
                if r["T6"] is not None and r["T6"] <= 100:
                    kinds[r["T6kind"]] = kinds.get(r["T6kind"], 0) + 1
            print("  %-22s %s n %2d | B6<=40: %2d  B6<=80: %2d  never: %2d | T6<=60: %2d  T6<=100: %2d | med B6 %s T6 %s | %s" % (
                o, "W" if w else "L", len(rs), sum(1 for r in rs if r["B6"] is not None and r["B6"] <= 40),
                sum(1 for r in rs if r["B6"] is not None and r["B6"] <= 80), sum(1 for r in rs if r["B6"] is None),
                sum(1 for r in rs if r["T6"] is not None and r["T6"] <= 60), sum(1 for r in rs if r["T6"] is not None and r["T6"] <= 100),
                med([r["B6"] for r in rs]), med([r["T6"] for r in rs]), kinds))
    print("\nrule candidates over all 180 games: fires in losses / fires in wins")
    for name, f in (("B6<=40", lambda r: r["B6"] is not None and r["B6"] <= 40),
                    ("B6<=40 and nB40>=2", lambda r: r["nB40"] >= 2),
                    ("T6<=60", lambda r: r["T6"] is not None and r["T6"] <= 60),
                    ("T6<=100", lambda r: r["T6"] is not None and r["T6"] <= 100),
                    ("T6<=100 and no GO before T6", lambda r: r["T6"] is not None and r["T6"] <= 100 and (r["go"] is None or r["go"] > r["T6"])),
                    ("T6<=150 and no GO before T6", lambda r: r["T6"] is not None and r["T6"] <= 150 and (r["go"] is None or r["go"] > r["T6"]))):
        L = [r for r in out if not r["won"]]
        Wn = [r for r in out if r["won"]]
        per = {}
        for r in out:
            if f(r):
                k = r["opponent"] + (":W" if r["won"] else ":L")
                per[k] = per.get(k, 0) + 1
        print("  %-30s losses %3d/%d  wins %2d/%d  %s" % (name, sum(1 for r in L if f(r)), len(L), sum(1 for r in Wn if f(r)), len(Wn), sorted(per.items())))


if __name__ == "__main__":
    main()
