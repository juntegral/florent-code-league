#!/usr/bin/env python3
"""How v4d's (submission 5) band combat games END, and what the titanium-collected race looks like in them.
Input: links_rows.jsonl in this folder (made by experiments/2026-11-20-v8-local/links.py --set band --version 5 --out,
which applies tools/replay/holdout.py; rows with held_out are skipped here and never decoded).
Per game (tools/replay/decode.py rows): win condition, end round, titanium collected / stored / harvesters / builders /
turrets of both sides at r100, r200, r400, r700 and the end, our core's minimum HP, both cores' minimum HP.
Usage: python3 -I experiments/2026-11-20-bottleneck-design/other-win-path/endings.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
import holdout  # noqa: E402

SCR = os.environ.get("FLORENT_SCRATCH") or "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/florent/replays/"
CP = (100, 200, 400, 700)


def main():
    H = holdout.Holdout(ROOT)
    out = []
    for line in open(os.path.join(HERE, "links_rows.jsonl")):
        g = json.loads(line)
        if "held_out" in g or g.get("mode") == "eco" or "go" not in g:
            continue
        if H.why(g["match_id"], g["map"], g["opponent_id"]):
            continue
        D = decode.decode(os.path.join(SCR, "%s_game_%s.replay26" % (g["match_id"], g["game"])))
        rows = D["rounds"]
        us = g["seat"]
        th = "B" if us == "A" else "A"
        N = len(rows)
        rec = dict(g)
        rec["N"] = N
        for r in CP + (N - 1,):
            k = "end" if r == N - 1 else str(r)
            if r > N - 1:
                continue
            for t, nm in ((us, "us"), (th, "th")):
                x = rows[r][t]
                rec["%s_tc_%s" % (nm, k)] = x["titanium_collected"]
                rec["%s_ti_%s" % (nm, k)] = x["titanium"]
                rec["%s_h_%s" % (nm, k)] = x["kinds"].get("harvester", 0)
                rec["%s_bots_%s" % (nm, k)] = x["kinds"].get("builder_bot", 0)
                rec["%s_vc_%s" % (nm, k)] = x["voltium_collected"]
        rec["us_core_min"] = min(rw[us]["core_hp"] for rw in rows)
        rec["th_core_min"] = min(rw[th]["core_hp"] for rw in rows)
        out.append(rec)
    with open(os.path.join(HERE, "endings.jsonl"), "w") as fh:
        for r in out:
            fh.write(json.dumps(r, sort_keys=True) + "\n")
    report(out)


def med(v):
    v = sorted(x for x in v if x is not None)
    return v[len(v) // 2] if v else None


def report(out):
    print("combat games %d, won %d" % (len(out), sum(1 for r in out if r["won"])))
    opps = sorted(set(r["opponent"] for r in out))
    print("\n[1] endings per opponent: W/L by win condition (cd = core_destroyed, tc = titanium_collected, other)")
    for o in opps + ["ALL"]:
        rs = [r for r in out if o == "ALL" or r["opponent"] == o]
        c = {}
        for r in rs:
            wc = {"core_destroyed": "cd", "titanium_collected": "tc"}.get(r["win_condition"], r["win_condition"])
            k = ("W" if r["won"] else "L") + ":" + wc
            c[k] = c.get(k, 0) + 1
        print("  %-24s n %3d  %s" % (o, len(rs), "  ".join("%s %d" % kv for kv in sorted(c.items()))))
    print("\n[2] losses on titanium_collected at r1000: our collected / theirs at the end, ratio; and at r200, r400, r700")
    for o in opps:
        rs = [r for r in out if r["opponent"] == o and not r["won"] and r["win_condition"] == "titanium_collected"]
        if not rs:
            continue
        print("  %-24s n %d" % (o, len(rs)))
        for r in sorted(rs, key=lambda r: r["map"]):
            print("     %-9s %s go=%-4s us/th end %6d/%-6d (%.2f)  r200 %5s/%-5s r400 %5s/%-5s r700 %5s/%-5s  harv end %s/%s bots end %s/%s  our core min %d  stored end %d/%d" % (
                r["map"], r["seat"], r["go"], r["us_tc_end"], r["th_tc_end"], r["us_tc_end"] / max(1, r["th_tc_end"]),
                r.get("us_tc_200"), r.get("th_tc_200"), r.get("us_tc_400"), r.get("th_tc_400"), r.get("us_tc_700"), r.get("th_tc_700"),
                r["us_h_end"], r["th_h_end"], r["us_bots_end"], r["th_bots_end"], r["us_core_min"], r["us_ti_end"], r["th_ti_end"]))
    print("\n[3] losses by core_destroyed: end round, and who led on titanium collected when it ended")
    for o in opps:
        rs = [r for r in out if r["opponent"] == o and not r["won"] and r["win_condition"] == "core_destroyed"]
        if not rs:
            continue
        lead = sum(1 for r in rs if r["us_tc_end"] > r["th_tc_end"])
        print("  %-24s n %2d  end round median %s (min %d max %d)  we led on collected at the end in %d" % (
            o, len(rs), med([r["N"] - 1 for r in rs]), min(r["N"] - 1 for r in rs), max(r["N"] - 1 for r in rs), lead))
    print("\n[4] titanium collected at r200: us / them, medians per opponent (all combat games that reached r200)")
    for o in opps:
        rs = [r for r in out if r["opponent"] == o and "us_tc_200" in r]
        print("  %-24s n %2d  us %5s  them %5s  | games where we led at r200: %d | our harvesters r200 med %s, theirs %s" % (
            o, len(rs), med([r["us_tc_200"] for r in rs]), med([r["th_tc_200"] for r in rs]),
            sum(1 for r in rs if r["us_tc_200"] > r["th_tc_200"]), med([r["us_h_200"] for r in rs]), med([r["th_h_200"] for r in rs])))
    print("\n[5] games that went to r1000: W/L, and in the losses the share of the gap = (them - us) / them at the end")
    full = [r for r in out if r["win_condition"] != "core_destroyed"]
    for o in opps:
        rs = [r for r in full if r["opponent"] == o]
        ls = [r for r in rs if not r["won"]]
        gaps = sorted(round((r["th_tc_end"] - r["us_tc_end"]) / max(1, r["th_tc_end"]), 2) for r in ls)
        print("  %-24s r1000 games %2d won %2d | loss gaps %s" % (o, len(rs), sum(1 for r in rs if r["won"]), gaps))
    print("\n[6] wins by titanium_collected (the path already works here)")
    for r in out:
        if r["won"] and r["win_condition"] != "core_destroyed":
            print("     %-22s %-9s go=%s fire=%s us/th end %d/%d" % (r["opponent"], r["map"], r["go"], r["fire"], r["us_tc_end"], r["th_tc_end"]))


if __name__ == "__main__":
    main()
