#!/usr/bin/env python3
"""A4 log fix check (experiments/2026-11-25-build-a4), item 2: do the switch's actions differ from the base only on the
turns its log marks? Per game of the switch-on grid (seat, opponent, map, seed 1):
  - SAME before/after: the old-log arm (rows_on_before) and the fixed arm (rows_on_after) play the same game
    (tools/replay/branch.py fidelity: no differing round) -- the fix changes no action;
  - SAME after/diag: the fixed arm and its diagnosis copy (rows_on_diag, mkdiag.py: prints only) play the same game;
  - DL lines of the switch (turret.answer/offline) in the old-log and the fixed arm (tools/replay/dl_decode.py);
  - SFX turns of the diagnosis copy: EVERY (turn, unit) where the switch's choice differs from the base's pick;
  - first_div: the first turn where the diagnosis copy's game differs from its base twin (rows_on_bmark, SHIP3D + MARK +
    REPORT at the commit before the fix, the same entry options).
Up to first_div the two games are equal, so every SFX turn before first_div changed no action (state equal through it);
the turn first_div is the first action change, and it is "explained" when an SFX turn falls on it. After first_div the
pair no longer compares (another state) and SFX turns there are counted apart, unjudged.
  python3 -I actions.py DIR      (DIR holds rows_on_bmark, rows_on_before, rows_on_after, rows_on_diag .jsonl)"""
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import branch  # noqa: E402
import decode  # noqa: E402
import dl_decode  # noqa: E402

PARAMS = os.path.join(ROOT, "bots", "v15", "params.py")
WANT = ("turret.answer", "offline")


def load(path, ent):
    out = {}
    for ln in open(path):
        r = json.loads(ln)
        for seat, me, opp in (("A", r["a"], r["b"]), ("B", r["b"], r["a"])):
            if me.endswith("/" + ent):
                out[(seat, opp.split("/")[-1], r["map"], r["seed"])] = r
    return out


def dls(rp, seat):
    out = dl_decode.read(rp, PARAMS, seat)
    return [x for x in out["lines"] if (x["decision"], x["method"]) == WANT and x["chosen"] != "capped"]


def sfx(rp, seat):
    ov = decode.overlays(rp)
    out = []
    for r, uid, text in ov["stdout"]:
        if ov["team"].get(uid) != seat:
            continue
        for ln in text.splitlines():
            if ln.startswith("SFX "):
                p = ln.split()
                out.append({"turn": r, "id": uid, "why": p[1], "here": p[-1].split("=")[1], "text": ln})
    return out


def main():
    d = sys.argv[1]
    bm = load(os.path.join(d, "rows_on_bmark.jsonl"), "id_bmark.py")
    bf = load(os.path.join(d, "rows_on_before.jsonl"), "id_sen.py")
    af = load(os.path.join(d, "rows_on_after.jsonl"), "id_sen.py")
    dg = load(os.path.join(d, "rows_on_diag.jsonl"), "id_sen.py")
    tot = collections.Counter()
    whys = collections.Counter()
    for k in sorted(af):
        seat = k[0]
        same_ba = branch.fidelity(bf[k]["replay_path"], af[k]["replay_path"])["first_divergence"] is None
        same_ad = branch.fidelity(af[k]["replay_path"], dg[k]["replay_path"])["first_divergence"] is None
        fid = branch.fidelity(bm[k]["replay_path"], dg[k]["replay_path"])
        fd = fid["first_divergence"]
        old = dls(bf[k]["replay_path"], seat)
        new = dls(af[k]["replay_path"], seat)
        sx = sfx(dg[k]["replay_path"], seat)
        pre = [s for s in sx if fd is None or s["turn"] < fd]
        at = [s for s in sx if fd is not None and s["turn"] == fd]
        post = [s for s in sx if fd is not None and s["turn"] > fd]
        # the fixed arm plays the diagnosis copy's game (same_ad), so first_div classifies its DL lines too
        tot["dl_pre"] += sum(1 for x in new if fd is None or x["turn"] < fd)
        tot["dl_at"] += sum(1 for x in new if fd is not None and x["turn"] == fd)
        tot["dl_post"] += sum(1 for x in new if fd is not None and x["turn"] > fd)
        tot["dl_pre_div_game"] += sum(1 for x in new if fd is not None and x["turn"] < fd)
        tot["odl_pre"] += sum(1 for x in old if fd is None or x["turn"] < fd)     # old-log arm: same game (same_ba)
        tot["odl_at"] += sum(1 for x in old if fd is not None and x["turn"] == fd)
        tot["odl_post"] += sum(1 for x in old if fd is not None and x["turn"] > fd)
        tot["games"] += 1
        tot["same_before_after"] += same_ba
        tot["same_after_diag"] += same_ad
        tot["old_dl"] += len(old)
        tot["new_dl"] += len(new)
        tot["old_fired_games"] += bool(old)
        tot["new_fired_games"] += bool(new)
        tot["sfx_turns"] += len(sx)
        tot["sfx_pre"] += len(pre)
        tot["sfx_at"] += len(at)
        tot["sfx_post"] += len(post)
        tot["div_games"] += fd is not None
        tot["div_explained"] += bool(at)
        tot["div_unexplained"] += fd is not None and not at
        tot["fired_no_div"] += bool(sx) and fd is None
        for s in pre:
            whys[("no_change", s["why"], s["here"])] += 1
        for s in at:
            whys[("changed", s["why"], s["here"])] += 1
        for s in post:
            whys[("unjudged", s["why"], s["here"])] += 1
        print("seat %s %-18s %-20s old_DL %3d new_DL %3d (%s) SFX %3d: before_div %3d at_div %d after_div %3d | "
              "first_div %-5s first_SFX %-5s first_newDL %-5s before=after %s after=diag %s" % (
                  seat, k[1], k[2], len(old), len(new), ",".join("%s@%d" % (x["chosen"], x["turn"]) for x in new)[:60],
                  len(sx), len(pre), len(at), len(post), fd, min((s["turn"] for s in sx), default=None),
                  min((x["turn"] for x in new), default=None), same_ba, same_ad))
        for s in at:
            print("    at first_div: turn %d u%d %s" % (s["turn"], s["id"], s["text"]))
        if fd is not None and not at:
            print("    first_div %d not on an SFX turn: %s" % (fd, "; ".join(fid["diff"] or [])[:200]))
    print()
    print("games %d; same game old-log arm vs fixed arm %d/%d; fixed arm vs diagnosis copy %d/%d" % (
        tot["games"], tot["same_before_after"], tot["games"], tot["same_after_diag"], tot["games"]))
    print("DL lines turret.answer/offline: old log %d in %d games; fixed log %d in %d games" % (
        tot["old_dl"], tot["old_fired_games"], tot["new_dl"], tot["new_fired_games"]))
    print("fixed-log DL lines: before first_div %d (no action change that turn; %d of them in games that differ later),"
          " at first_div %d, after first_div %d (unjudged)" % (tot["dl_pre"], tot["dl_pre_div_game"], tot["dl_at"],
                                                              tot["dl_post"]))
    print("old-log DL lines: before first_div %d, at first_div %d, after first_div %d" % (
        tot["odl_pre"], tot["odl_at"], tot["odl_post"]))
    print("SFX turns (every turn the choice differs) %d: before first_div %d (no action change), at first_div %d, "
          "after first_div %d (unjudged)" % (tot["sfx_turns"], tot["sfx_pre"], tot["sfx_at"], tot["sfx_post"]))
    print("games that differ from the base twin %d: first difference on an SFX turn %d, not on one %d; games with SFX "
          "turns and no difference %d" % (tot["div_games"], tot["div_explained"], tot["div_unexplained"],
                                          tot["fired_no_div"]))
    print("SFX turns by (class, why, here switch/base):")
    for k, v in sorted(whys.items()):
        print("  %-10s %-6s here=%s  %d" % (k + (v,)))


if __name__ == "__main__":
    main()
