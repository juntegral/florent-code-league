#!/usr/bin/env python3
"""Paired real-game diff (coordinator request): for each pair in pairs_selected.json (a server 11/12 game of ours and a server-10
ladder game against the same opponent submission on the same map, same seat) recover both teams' actions from the two server
replays (tools/replay/branch.py build_script), match units by (kind, birth tile, order of birth on that tile), not by id, and report

  (a) our first divergence round, and the switch fires of the a-game (results/<gid>.json, from run_diag.py) at or before it,
  (b) the opponent's first divergence round (and the first one at or after (a); before (a) = "not clean"), with what differs.

Then renders both server replays at (a), (b), (b)+15 into frames/. A spike's own shots are left out (not decisions).
  python3 -I experiments/2026-11-22-switch-diag/action_diff.py [--pairs pairs_selected.json] [--no-frames]
Holdout: Holdout.why with both team ids before any decoding. Only failed commands print an EXIT line."""
import argparse
import collections
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import branch  # noqa: E402
import holdout  # noqa: E402

SCR = os.environ.get("FLORENT_SCRATCH") or "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/florent"
REPLAYS = os.path.join(SCR, "replays")
OUR_ID = json.load(open(os.path.join(ROOT, "ops", "config.json")))["our_team_id"]


def keyed(sc, team):
    """{round: Counter of (unit key, action)}, unit key = (kind, x, y, k) with k the order of birth on that tile."""
    kinds, key, cnt = {}, {}, collections.Counter()
    for b in sorted(sc["born"][team], key=lambda b: (b[0], b[4])):
        r, kind, x, y, i = b
        k = cnt[(kind, x, y)]
        cnt[(kind, x, y)] += 1
        key[str(i)] = (kind, x, y, k)
        kinds[str(i)] = kind
    out = {}
    for r, units in sc["teams"][team].items():
        c = collections.Counter()
        for uid, acts in units.items():
            if kinds.get(uid) == "spike":
                continue
            for a in acts:
                c[(key.get(uid, ("?", 0, 0, 0)), tuple(a))] += 1
        out[int(r)] = c
    return out


def first_div(a, b, start=0):
    for r in range(start, max(list(a) + list(b) + [0]) + 1):
        if a.get(r, collections.Counter()) != b.get(r, collections.Counter()):
            return r
    return None


def fmt(item):
    (kind, x, y, k), act = item
    return "%s@(%d,%d) %s" % (kind, x, y, " ".join(str(v) for v in act))


def what(a, b, r):
    ca, cb = a.get(r, collections.Counter()), b.get(r, collections.Counter())
    only_a, only_b = list((ca - cb).elements()), list((cb - ca).elements())
    return ("v12/11-game only: " + "; ".join(fmt(i) for i in sorted(only_a, key=str)[:4]) + (" ..." if len(only_a) > 4 else "") +
            " | v10-game only: " + "; ".join(fmt(i) for i in sorted(only_b, key=str)[:4]) + (" ..." if len(only_b) > 4 else ""))


def render(replay, rounds, out):
    cmd = [sys.executable, "-I", os.path.join(ROOT, "tools", "replay", "render.py"), replay, "--rounds",
           ",".join(str(r) for r in rounds), "--out", out]
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if p.returncode != 0:
        print("EXIT %d %s\n%s" % (p.returncode, " ".join(cmd[2:]), p.stderr[-300:]), flush=True)
        return None
    return os.path.relpath(out, ROOT)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pairs", default="pairs_selected.json")
    ap.add_argument("--no-frames", action="store_true")
    ap.add_argument("--out", default="pairs_result.jsonl")
    a = ap.parse_args()
    pairs = json.load(open(os.path.join(HERE, a.pairs)))
    print("$ python3 -I experiments/2026-11-22-switch-diag/action_diff.py --pairs %s (%d pairs)" % (a.pairs, len(pairs)), flush=True)
    H = holdout.Holdout()
    os.makedirs(os.path.join(HERE, "frames"), exist_ok=True)
    fh = open(os.path.join(HERE, a.out), "w")
    for p in pairs:
        ga = "%s_game_%d" % (p["a_match"], p["a_n"])
        gb = "%s_game_%d" % (p["b_match"], p["b_n"])
        why = None
        for m, t in ((p["a_match"], p["opp_team_id"]), (p["a_match"], OUR_ID), (p["b_match"], p["opp_team_id"]), (p["b_match"], OUR_ID)):
            why = why or H.why(m, p["map"], t)
        if why:
            print("refused %s: %s" % (ga, why))
            continue
        us, them = p["a_our_side"], "B" if p["a_our_side"] == "A" else "A"
        sa = branch.build_script(os.path.join(REPLAYS, ga + ".replay26"), p["map"], p["opp_team_id"])
        sb = branch.build_script(os.path.join(REPLAYS, gb + ".replay26"), p["map"], p["opp_team_id"])
        ours_a, ours_b = keyed(sa, us), keyed(sb, us)
        opp_a, opp_b = keyed(sa, them), keyed(sb, them)
        d_us = first_div(ours_a, ours_b)
        d_opp = first_div(opp_a, opp_b)
        d_opp_after = first_div(opp_a, opp_b, d_us) if d_us is not None else None
        res = json.load(open(os.path.join(HERE, "results", ga + ".json"))) if os.path.exists(os.path.join(HERE, "results", ga + ".json")) else None
        fires, fidel = {}, None
        if res:
            fidel = res["fidelity"]["first_divergence"]
            fires = {k: [f[0] for f in v] for k, v in res["fires"].items() if v}
        at = None
        if d_us is None:
            at = "no divergence"
        elif res is None:
            at = "no log"
        elif fidel is not None and fidel <= d_us:
            at = "no log (fidelity run diverged at %d)" % fidel
        else:
            same = [k for k, v in fires.items() if d_us in v]
            near = sorted(((r, k) for k, v in fires.items() for r in v if r <= d_us), reverse=True)[:1]
            at = ("switch fire at the same round: " + ",".join(same)) if same else \
                ("other (no switch fire at this round; latest earlier fire: %s)" % ("%s r%d" % (near[0][1], near[0][0]) if near else "none"))
        ff = min([r for v in fires.values() for r in v] or [0]) if fires else None
        ff = ff if fires and any(fires.values()) else None
        d_opp_after_fire = first_div(opp_a, opp_b, ff) if ff is not None else None
        clean = d_opp is None or d_us is None or d_opp >= d_us
        turns_a, turns_b = sa["turns"], sb["turns"]
        rounds = [r for r in (d_us, d_opp_after if d_opp_after is not None else d_opp) if r is not None]
        b_r = d_opp_after if d_opp_after is not None else d_opp
        rows = {"a_game": ga, "b_game": gb, "map": p["map"], "opp": p["opp"], "opp_version": p["opp_version"],
                "a_version": p["a_version"], "a_we_won": p["a_we_won"], "b_we_won": p["b_we_won"], "d_us": d_us, "us_at": at,
                "first_fire": ff, "d_opp_after_first_fire": d_opp_after_fire, "d_opp_first": d_opp, "d_opp_after_us": d_opp_after, "clean": clean,
                "us_what": what(ours_a, ours_b, d_us) if d_us is not None else None,
                "opp_what": what(opp_a, opp_b, b_r) if b_r is not None else None, "fires": fires,
                "turns_a": turns_a, "turns_b": turns_b, "frames": {}}
        if not a.no_frames and d_us is not None:
            rr = [d_us] + ([b_r, b_r + 15] if b_r is not None else []) + ([ff] if ff is not None else [])
            for tag, g, T in (("v12" if p["a_version"] == 12 else "v11", ga, turns_a), ("v10", gb, turns_b)):
                rs = sorted(set(min(r, T - 1) for r in rr))
                out = os.path.join(HERE, "frames", "pair_%s_g%d_%s.png" % (p["a_match"][:8], p["a_n"], tag + "_" + p["b_match"][:8] if tag == "v10" else tag))
                rows["frames"][tag] = {"png": render(os.path.join(REPLAYS, g + ".replay26"), rs, out), "rounds": rs}
        fh.write(json.dumps(rows, sort_keys=True) + "\n")
        fh.flush()
        print("%s g%d (v%d) vs v10 %s g%d | %s %s: our div %s [%s] | opp first %s, after ours %s, clean=%s, first switch fire %s, opp div after it %s" % (
            p["a_match"][:8], p["a_n"], p["a_version"], p["b_match"][:8], p["b_n"], p["opp"][:10], p["map"], d_us, at, d_opp,
            d_opp_after, clean, ff, d_opp_after_fire), flush=True)
        print("    ours: %s\n    opp : %s" % (rows["us_what"], rows["opp_what"]), flush=True)


if __name__ == "__main__":
    main()
