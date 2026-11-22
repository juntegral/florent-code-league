#!/usr/bin/env python3
"""Identity of bots/v15 against bots/v14 (docs/architecture-v15.md 12 F4; steps 1-2 change no behaviour).

  python3 -I identity15.py ROWS.jsonl...        (rows of rungames15.py; replays read from the paths in the rows)

Pairs every v15 game with the v14 game of the same identity entry (id_<base|A|C>_<s0|s9>.py), opponent, map, seed and
seat. A pair is SAME when tools/replay/branch.py fidelity finds no round where the game state differs (entities with
kind, tile, HP, direction, team; team numbers; the 16-slot store) and the CLI results (winner, turns, win condition,
titanium, units, buildings) are equal. stdout is not part of the state (the decision log changes only stdout and
indicators). For the marked entries (A, C) the SW lines of the v14 replay, mapped to (decision, method), must equal
the DL lines of the v15 replay (turn, unit id, tile, chosen; capped lines by count), and every v15 DL line that is not
`capped` must have its indicator dot (dl_decode.py). Also counted: exit codes, tracebacks, timed-out turns."""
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

SW2DL = {"claim.first": ("chain.plan", "claim_first"), "posture": ("posture", "split"),
         "volt.first": ("ore.order", "ti_first"), "claim.contest": ("ore.contest", "contest"),
         "line.duel2": ("line.duel", "in_vision.clocked"), "line.duel3": ("line.duel", "out_vision.clocked"),
         "gate.ahead": ("strike", "gate.ahead"), "turret.hold": ("turret.fire", "hold")}
PARAMS = os.path.join(ROOT, "bots", "v15", "params.py")


def who(row):
    """-> (version, entry, seat, opponent) of our bot in the row."""
    for seat, me, opp in (("A", row["a"], row["b"]), ("B", row["b"], row["a"])):
        parts = me.split("/")
        if len(parts) >= 2 and parts[-2] in ("v14", "v15") and parts[-1].startswith("id_"):
            return parts[-2], parts[-1], seat, opp
    raise ValueError(row["a"] + " " + row["b"])


def sw_lines(replay, team):
    ov = decode.overlays(replay)
    recs, capped = [], collections.Counter()
    for r, uid, text in ov["stdout"]:
        if ov["team"].get(uid) != team:
            continue
        for ln in text.splitlines():
            p = ln.split()
            if not p or p[0] != "SW":
                continue
            dm = SW2DL[p[1]]
            if len(p) == 3 and p[2] == "capped":
                capped[(uid,) + dm] += 1
                continue
            x, y = (int(v) for v in p[4].split(","))
            recs.append((r, int(p[2][1:]), uid, x, y) + dm + (p[5],))
    return sorted(recs), capped


def dl_lines(replay, team):
    out = dl_decode.read(replay, PARAMS, team)
    recs, capped = [], collections.Counter()
    for d in out["lines"]:
        if d["chosen"] == "capped":
            capped[(d["id"], d["decision"], d["method"])] += 1
            continue
        recs.append((d["turn"], d["round"], d["id"], d["x"], d["y"], d["decision"], d["method"], d["chosen"]))
    return sorted(recs), capped, out


def main():
    rows = [json.loads(ln) for f in sys.argv[1:] for ln in open(f)]
    games = {}
    for r in rows:
        v, ent, seat, opp = who(r)
        games[(v, ent, seat, opp, r["map"], r["seed"])] = r
    tot = collections.Counter()
    by = collections.defaultdict(collections.Counter)
    diffs = []
    for (v, ent, seat, opp, mp, seed), r15 in sorted(games.items()):
        if v != "v15":
            continue
        r14 = games.get(("v14", ent, seat, opp, mp, seed))
        if r14 is None:
            tot["unpaired"] += 1
            continue
        fid = branch.fidelity(r14["replay_path"], r15["replay_path"])
        res_same = r14["res"] == r15["res"]
        same = fid["first_divergence"] is None and fid["rounds_server"] == fid["rounds_local"] and res_same
        bad_run = [x for x in (r14, r15) if x["exit"] != 0 or x.get("stderr_tb") or
                   (x.get("replay") or {}).get("stdout_errors")]
        tle = sum(sum((x.get("replay") or {}).get("tle_turns", {}).values()) for x in (r14, r15))
        log = ""
        if "_base_" not in ent:
            sw, swc = sw_lines(r14["replay_path"], seat)
            dl, dlc, out = dl_lines(r15["replay_path"], seat)
            log_same = sw == dl and swc == dlc
            dots_ok = out["dots_matched_to_lines"] == len(dl) and out["n_dots"] == len(dl) and not out["unknown_dots"]
            tot["log_pairs"] += 1
            tot["log_same"] += log_same
            tot["dots_ok"] += dots_ok
            tot["dl_lines"] += len(dl)
            tot["dl_capped"] += sum(dlc.values())
            tot["dots"] += out["n_dots"]
            log = " log=%s(%d) dots=%s(%d)" % ("SAME" if log_same else "DIFF", len(dl), "OK" if dots_ok else "BAD",
                                               out["n_dots"])
            if not (log_same and dots_ok):
                diffs.append("LOG %s seat %s %s %s s%d: sw %d dl %d capped %s/%s dots %d" % (
                    ent, seat, opp.split("/")[-1], mp, seed, len(sw), len(dl), dict(swc), dict(dlc), out["n_dots"]))
        tot["pairs"] += 1
        tot["same"] += same
        tot["bad_runs"] += len(bad_run)
        tot["tle_turns"] += tle
        k = ent.replace(".py", "")
        by[k]["pairs"] += 1
        by[k]["same"] += same
        if not same:
            diffs.append("STATE %s seat %s %s %s s%d: first divergence %s %s res_same=%s" % (
                ent, seat, opp.split("/")[-1], mp, seed, fid["first_divergence"], (fid["diff"] or [])[:2], res_same))
        print("%-14s seat %s %-18s %-22s s%d %s first_div=%s rounds=%d turns=%s%s" % (
            ent, seat, opp.split("/")[-1], mp, seed, "SAME" if same else "DIFF", fid["first_divergence"],
            fid["rounds_local"], (r15["res"] or {}).get("turns"), log))
    print()
    for k in sorted(by):
        print("%-12s same %d / %d" % (k, by[k]["same"], by[k]["pairs"]))
    print("TOTAL pairs %d, same %d, unpaired v15 games %d; failed runs (exit, traceback, stdout error) %d; timed-out "
          "turns %d" % (tot["pairs"], tot["same"], tot["unpaired"], tot["bad_runs"], tot["tle_turns"]))
    print("decision log: pairs %d, SW == DL %d, every DL line has its dot %d; DL lines %d (capped %d), dots %d" % (
        tot["log_pairs"], tot["log_same"], tot["dots_ok"], tot["dl_lines"], tot["dl_capped"], tot["dots"]))
    print("differences: %d" % len(diffs))
    for d in diffs:
        print("  " + d)


if __name__ == "__main__":
    main()
