#!/usr/bin/env python3
"""Step 5: check a cause by replaying. One lost game is branched a few rounds before its turning round with switches
that already exist in bots/_judge (tools/replay/judge.py ALTS through bots/_judge/main_branch.py: local_guard,
home_clear, audit_noidle, ...), against the REACTIVE puppet of the server opponent (tools/replay/branch.py mode react,
experiments/2026-11-20-judge3/prereg.md). The window is (R, R + 25]: the limit inside which judge3 showed the baseline
to reproduce the server game and beyond which the puppet has no plan of its own (judge3 report.md "한계").

For each branch (the baseline "none" first; it must reproduce the server game through R + 25, branch.fidelity):
  the series of rr.series_path on the local replay, rule.py's composite state S(r), and
  behind_from   the first round of the run of behind rounds (S < 0, gaps < 10 as in rule.py) that reaches R + 25;
                None = not behind at the window's end (the turning point is not in the window any more)
  conn, conn_v, stock, phase at R + 5, +10, ..., +25; our entrance tiles (the 8 tiles orthogonally beside our core,
  bots/v4d/comms.py entrance_tiles) holding an enemy building at R + 25; judge.window measures; puppet failure share.
Local games only (.venv/bin/fcode run, --tle 10); two worker processes.
Usage: python3 -I experiments/2026-11-20-replay-reading/branch_check.py G5:30:audit_noidle,local_guard,home_clear [...]"""
import json
import multiprocessing as mp
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rr  # noqa: E402
import rule  # noqa: E402

sys.path.insert(0, os.path.join(rr.ROOT, "tools", "replay"))
import judge  # noqa: E402

WORK = os.path.join(rr.SCR, "replay-reading", "branch")
G = rr.G


def entrance_blocked(path, us, r):
    for st in G.iter_states(path):
        if st.r == r:
            c = st.core[us]
            if c is None:
                return None
            cx, cy = c["x"], c["y"]
            tiles = [(cx, cy - 1), (cx + 1, cy - 1), (cx + 2, cy), (cx + 2, cy + 1), (cx, cy + 2), (cx + 1, cy + 2),
                     (cx - 1, cy), (cx - 1, cy + 1)]
            return sum(1 for t in tiles if t in st.bld and st.bld[t]["team"] != us)
    return None


def measure(g, path, R):
    s = rr.series_path(path, g)
    end = min(R + judge.H, s["turns"] - 1)
    cut = dict(s, rows=s["rows"][:end + 1], turns=end + 1, won=False)
    tp = rule.turning(cut)
    marks = {}
    for k in range(0, judge.H + 1, 5):
        r = R + k
        if r <= end:
            o = s["rows"][r]
            marks[r] = {"conn": o["us"]["conn"], "conn_v": o["us"]["conn_v"], "stock": o["stock"], "phase": o["phase"],
                        "ti": o["us"]["ti"], "S": tp["S"][r], "core": o["us"]["core"], "them_conn": o["them"]["conn"]}
    return {"end": end, "behind_from": tp["T"], "per": tp["per"], "marks": marks,
            "entrance_blocked_end": entrance_blocked(path, g["us"], end)}


def main():
    os.makedirs(WORK, exist_ok=True)
    sel = {g["label"]: g for g in rr.selection()}
    out = []
    for spec in sys.argv[1:]:
        lab, R, alts = spec.split(":")
        R = int(R)
        g = sel[lab]
        rr.open_game(g)                                   # both holdout checks
        gi = judge.prepare(g["gid"], WORK, "react")       # checks again; writes the opponent puppet
        if "refused" in gi:
            print("%s refused: %s" % (lab, gi["refused"]))
            continue
        base = judge.run_branch((gi, "none", R, WORK))
        jobs = [(gi, a, R, WORK) for a in alts.split(",")]
        with mp.Pool(2) as pool:
            res = [base] + pool.map(judge.run_branch, jobs)
        summ = json.load(open(os.path.join(rr.HERE, "games", lab, "summary.json")))
        print("=" * 100)
        print("%s %s %s: branch at R = %d, window (R, %d]; server game: turning round %s, per indicator %s" % (
            lab, g["opponent"], g["map"], R, R + judge.H, summ["turning"], summ["turning_per_indicator"]))
        for b in res:
            if b.get("exit") != 0 or "m" not in b:
                print("  %-13s FAILED exit %s %s %s" % (b["alt"], b.get("exit"), b.get("error", ""), b.get("stderr", "")[-200:]))
                print("EXIT %s" % b.get("exit"))
                continue
            loc = os.path.join(WORK, g["gid"], "R%d" % R, b["alt"] + ".replay26")
            m = measure(g, loc, R)
            pc = b.get("puppet") or {}
            share = (sum(pc.get("fail", {}).values()) if isinstance(pc.get("fail"), dict) else pc.get("fail", 0)) + pc.get("dropped", 0)
            share = share / float(pc["script"]) if pc.get("script") else None
            row = {"label": lab, "R": R, "alt": b["alt"], "judge": b["m"], "reproduced": b.get("reproduced"),
                   "first_divergence": b.get("first_divergence"), "diverged_at": b.get("diverged_at"), "puppet": pc,
                   "puppet_fail_share": share, **m}
            out.append(row)
            print("  %-13s %s behind_from %-5s (conn %s) | entrance tiles with an enemy building at r%d: %s | puppet fail+dropped %s of %s" % (
                b["alt"], ("baseline reproduced through R+25: %s (first divergence %s)" % (b.get("reproduced"), b.get("first_divergence")))
                if b["alt"] == "none" else ("diverged from the baseline at r%s" % b.get("diverged_at")),
                m["behind_from"], m["per"]["conn"], m["end"], m["entrance_blocked_end"],
                "-" if share is None else "%.3f" % share, pc.get("script")))
            for r, o in sorted(m["marks"].items()):
                print("      r%-4d S %2d conn %d (volt %d) stock %3d phase %s Ti %3d core %d | their conn %d" % (
                    r, o["S"], o["conn"], o["conn_v"], o["stock"], o["phase"], o["ti"], o["core"], o["them_conn"]))
            jm = b["m"]
            print("      judge.window: ti_coll %s conn_end %s wealth_end %s d_core %s losses %s lost_value %s placed_value %s" % (
                jm["ti_coll"], jm["conn_end"], jm["wealth_end"], jm["d_core"], jm["losses"], jm["lost_value"], jm["placed_value"]))
    with open(os.path.join(rr.HERE, "branch_check.jsonl"), "a") as fh:
        for row in out:
            fh.write(json.dumps(row, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
