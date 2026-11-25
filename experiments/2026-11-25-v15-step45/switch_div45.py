#!/usr/bin/env python3
"""Seeding step test (c) (docs/architecture-v15.md 8 step 3 (다)): a switch-on game and its switch-off twin (same
opponent, map, seed, seat) must be the same until the switch first fires. Pairs ON rows with OFF rows of
rungames15.py by (seat, opponent, map, seed); per pair: the first round where the two replays differ
(tools/replay/branch.py fidelity: entities, team numbers, the store) and the first DL line of the ON game for the
decisions named by --dl (decision/method prefixes, e.g. line.duel/in_vision.clocked,line.duel/guard); OK when there is
no divergence, or the first divergence is at or after that DL line's round. The first divergence is a state row index
(fidelity); --calib says how a DL round maps on it (row = DL round + CALIB; measured on a pair where the switch is the
only difference, see README).
  python3 -I switch_div45.py ON_ROWS.jsonl OFF_ROWS.jsonl --on ID_ON --off ID_OFF --dl DEC/METH[,DEC/METH...] [--calib N]"""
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


def arg(name, default=None):
    a = sys.argv
    return a[a.index(name) + 1] if name in a else default


def key(r, ent):
    for seat, me, opp in (("A", r["a"], r["b"]), ("B", r["b"], r["a"])):
        if me.endswith("/" + ent):
            return seat, opp, r["map"], r["seed"]
    return None


def main():
    on_id, off_id = arg("--on"), arg("--off")
    want = [tuple(x.split("/", 1)) for x in arg("--dl").split(",")]
    calib = int(arg("--calib", "0"))
    on = {}
    for f in sys.argv[1:2]:
        for ln in open(f):
            r = json.loads(ln)
            k = key(r, on_id)
            if k:
                on[k] = r
    n = ok = same = 0
    leaks = []
    gaps = collections.Counter()
    dlc = collections.Counter()
    for ln in open(sys.argv[2]):
        r = json.loads(ln)
        k = key(r, off_id)
        if k is None or k not in on:
            continue
        b = on[k]
        n += 1
        fid = branch.fidelity(b["replay_path"], r["replay_path"])
        d = fid["first_divergence"]
        out = dl_decode.read(b["replay_path"], PARAMS, k[0])
        fire = [x for x in out["lines"] if any(x["decision"] == dd and x["method"].startswith(mm) for dd, mm in want)]
        for x in out["lines"]:
            dlc[("on", x["decision"], x["method"], x["chosen"])] += 1
        for x in dl_decode.read(r["replay_path"], PARAMS, k[0])["lines"]:
            dlc[("off", x["decision"], x["method"], x["chosen"])] += 1
        f0 = min((x["round"] for x in fire), default=None)
        f0x = min(fire, key=lambda x: x["round"]) if fire else None
        good = d is None or (f0 is not None and d >= f0 + calib)
        ok += good
        same += d is None and b["res"] == r["res"]
        if d is not None and f0 is not None:
            gaps[d - f0] += 1
        if not good:
            leaks.append((k, d, f0, fid["diff"][:2] if fid["diff"] else None))
        print("seat %s %-18s %-22s first_div=%-5s first_DL=%-5s %s %s  win on=%s off=%s" % (
            k[0], k[1].split("/")[-1], k[2], d, f0, "OK" if good else "LEAK",
            "" if f0x is None else "(%s %s %s %s)" % (f0x["decision"], f0x["method"], f0x["chosen"], f0x["unit"]),
            (b["res"] or {}).get("winner"), (r["res"] or {}).get("winner")))
    print()
    print("pairs %d: OK (no divergence, or first divergence >= first DL round + %d) %d, same game and result %d, "
          "leaks %d" % (n, calib, ok, same, len(leaks)))
    print("first divergence - first DL round (pairs with both): %s" % dict(sorted(gaps.items())))
    for lk in leaks:
        print("  LEAK %s first_div=%s first_DL=%s diff=%s" % lk)
    print("DL lines by (game, decision, method, chosen): %s" % dict(sorted(dlc.items())))


if __name__ == "__main__":
    main()
