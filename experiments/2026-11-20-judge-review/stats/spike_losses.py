#!/usr/bin/env python3
"""Spike cell: independent recount of 'losses' from the local branch replays (baseline none, local_guard, home_clear),
broken down by entity kind, plus our placements and our undamaged removals in (R, R+25]. Every game is first passed
through tools/replay/holdout.py Holdout.why (my own lookup in ops/results.jsonl); a held-out game is counted, not decoded.
  python3 -I experiments/2026-11-20-judge-review/stats/spike_losses.py"""
import json, os, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
from holdout import Holdout  # noqa: E402

WORK = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/judge"
J = os.path.join(ROOT, "experiments", "2026-11-20-judge")
SPIKE = "spike_chain_core<r80"
H = 25


def info(gid):
    mid, n = gid.rsplit("_", 1)
    for l in open(os.path.join(ROOT, "ops", "results.jsonl")):
        r = json.loads(l)
        if r["match_id"] == mid:
            g = [x for x in r["games"] if str(x["n"]) == n][0]
            return mid, g["map"], g["our_side"], (r.get("opponent") or {}).get("team_id")
    return None


def count(path, us, R):
    D = decode.decode(path)
    N = len(D["rounds"])
    r2 = min(R + H, N - 1)
    dmg = {}
    for e in D["events"]:
        if e[1] == "damage":
            dmg.setdefault(e[2], set()).add(e[0])
    kinds, undamaged, placed = {}, {}, {}
    for e in D["events"]:
        if not (R < e[0] <= r2 and e[3] == us):
            continue
        if e[1] == "remove" and e[4] != "core":
            hit = e[0] in dmg.get(e[2], ()) or (e[0] - 1) in dmg.get(e[2], ())
            tgt = kinds if hit else undamaged
            tgt[e[4]] = tgt.get(e[4], 0) + 1
        if e[1] == "place":
            placed[e[4]] = placed.get(e[4], 0) + 1
    return {"h": r2 - R, "loss_by_kind": kinds, "losses": sum(kinds.values()), "undamaged_removed": undamaged,
            "placed": placed}


def main():
    ho = Holdout()
    rows = [json.loads(l) for l in open(os.path.join(J, "rows.jsonl")) if l.strip()]
    sp = {}
    for r in rows:
        if r["cell"] == SPIKE:
            sp.setdefault((r["gid"], r["R"]), {})[r["alt"]] = r
    held = 0
    agg = {}
    dump = []
    mism = 0
    for (gid, R), alts in sorted(sp.items()):
        mid, mp, us, opp = info(gid)
        w = ho.why(mid, mp, opp)
        if w:
            held += 1
            print("%s held out (%s): not decoded" % (gid, w))
            continue
        d = os.path.join(WORK, gid, "R%d" % R)
        res = {}
        for a in ("none", "local_guard", "home_clear"):
            res[a] = count(os.path.join(d, a + ".replay26"), us, R)
        for a in ("local_guard", "home_clear"):
            if res[a]["losses"] != alts[a]["alt_m"]["losses"] or res["none"]["losses"] != alts[a]["base"]["losses"]:
                mism += 1
        print("%s R%d map %s us %s | base loss %d %s undamaged_rm %s placed %s" % (
            gid, R, mp, us, res["none"]["losses"], res["none"]["loss_by_kind"], res["none"]["undamaged_removed"],
            res["none"]["placed"]))
        for a in ("local_guard", "home_clear"):
            print("    %-11s loss %d %s undamaged_rm %s placed %s" % (a, res[a]["losses"], res[a]["loss_by_kind"],
                                                                 res[a]["undamaged_removed"], res[a]["placed"]))
        dump.append({"gid": gid, "R": R, "res": res})
        for a in res:
            for fld in ("loss_by_kind", "placed", "undamaged_removed"):
                for k, v in res[a][fld].items():
                    agg.setdefault((a, fld, k), 0)
                    agg[(a, fld, k)] += v
    json.dump(dump, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "spike_losses.json"), "w"), indent=0)
    print("\nheld out (not decoded): %d; games decoded: %d; losses mismatches vs rows.jsonl: %d" % (
        held, len(sp) - held, mism))
    for fld in ("loss_by_kind", "placed", "undamaged_removed"):
        ks = sorted(set(k for (a, f, k) in agg if f == fld))
        print("%s totals over games:" % fld)
        for k in ks:
            print("   %-12s none %4d  local_guard %4d  home_clear %4d" % (
                k, agg.get(("none", fld, k), 0), agg.get(("local_guard", fld, k), 0), agg.get(("home_clear", fld, k), 0)))


if __name__ == "__main__":
    main()
