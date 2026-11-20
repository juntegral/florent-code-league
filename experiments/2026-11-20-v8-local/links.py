#!/usr/bin/env python3
"""Link metrics of strike.lean (experiments/2026-11-20-band-anatomy/plan.md C1; predictions S1-S3 of
experiments/2026-11-20-v8-local/predictions.md) from SERVER replays, for the S1/S2 screening. Read only: no platform call
unless --download is given (then only `fcode match replay`, read only); never runs a game.

Games: every game of our matches in ops/results.jsonl that match the filters (--set: the challenge set in
ops/challenges.jsonl, e.g. band; --match: match ids; --version: our submission version; --since: completed_at >= ISO).
Each game is first checked against tools/replay/holdout.py (held-out challenge sets such as band_holdout and band_b,
held-out (opponent, map) pairs, sealed maps) and then graphfeat.refuse_holdout; a held-out game is counted (win/loss,
win condition) and never decoded. Economy maps (our strike off: losstag strike mode "eco") count apart.

Per decoded combat game (tools/replay/losstag.py analyze, our seat, store layout v3): GO, PLACE, FIRE rounds (store slot 0
phase bits 18-20), the first round a sentinel of ours was placed (decode place events), the first round the enemy core
was hit by us, win, win condition.
Summary per (version, opponent) and overall:
  GO->PLACE  games with PLACE / games with GO          (S1)
  PLACE->FIRE games with FIRE / games with PLACE       (S2)
  GO->first sentinel: median of (first sentinel - GO) over games with GO and a sentinel   (S3)
  and wins among games with FIRE / without.

Usage:
  python3 -I experiments/2026-11-20-v8-local/links.py --set band [--version 5] [--since 2026-11-20T00:00] [--out OUT.jsonl]
  python3 -I experiments/2026-11-20-v8-local/links.py --match <id> [--match <id> ...]
Replays are looked up as <scratch>/<match>_game_<n>.replay26 (ops/intel.py's naming; FLORENT_SCRATCH overrides)."""
import argparse
import json
import os
import statistics
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
import graphfeat  # noqa: E402
import holdout  # noqa: E402
import losstag  # noqa: E402

DEFAULT_SCRATCH = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/florent/replays/"


def read_jsonl(p):
    out = []
    if os.path.isfile(p):
        for line in open(p):
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    pass
    return out


def refused(path, mp, opp):
    """graphfeat.refuse_holdout raises SystemExit to refuse; turn that into a reason string."""
    try:
        graphfeat.refuse_holdout(path, mp, opp)
    except SystemExit as e:
        return str(e)
    return None


def measure(path, seat):
    m = losstag.analyze(path, seat, "v3")["metrics"]
    D = decode.decode(path)
    fs = next((e[0] for e in D["events"] if e[1] == "place" and e[3] == seat and e[4] == "sentinel"), None)
    st = m["strike"] or {}
    return {"mode": st.get("mode"), "go": st.get("go"), "place": st.get("place"), "fire": st.get("fire"),
            "first_sentinel": fs, "enemy_core_hit": (m["enemy_core_first_hit"] or {}).get("round"),
            "winner": m["winner"], "win_condition": m["win_condition"], "turns": m["turns"]}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--set", action="append", default=[])
    ap.add_argument("--match", action="append", default=[])
    ap.add_argument("--version", type=int, action="append", default=[])
    ap.add_argument("--since")
    ap.add_argument("--out")
    ap.add_argument("--download", action="store_true", help="fetch missing replays with `fcode match replay` (read only)")
    a = ap.parse_args()
    H = holdout.Holdout(ROOT)
    scratch = os.environ.get("FLORENT_SCRATCH") or DEFAULT_SCRATCH
    chal = read_jsonl(os.path.join(ROOT, "ops", "challenges.jsonl"))
    want = set(a.match)
    for c in chal:
        if c.get("set") in a.set and c.get("match_id"):
            want.add(c["match_id"])
    rows = []
    for r in read_jsonl(os.path.join(ROOT, "ops", "results.jsonl")):
        if want and r["match_id"] not in want:
            continue
        if not want and (a.set or a.match):
            continue
        if a.version and r.get("our_version") not in a.version:
            continue
        if a.since and (r.get("completed_at") or "") < a.since:
            continue
        opp = (r.get("opponent") or {})
        for g in r.get("games", []):
            row = {"match_id": r["match_id"], "game": g["n"], "map": g["map"], "opponent": opp.get("team_name"),
                   "opponent_id": opp.get("team_id"), "our_version": r.get("our_version"), "seat": g["our_side"],
                   "won": g.get("we_won"), "win_condition": g.get("win_condition")}
            why = H.why(r["match_id"], g["map"], opp.get("team_id"))
            if why or g.get("scored_map"):
                row["held_out"] = why or "c: sealed scoring map"
                rows.append(row)
                continue
            path = os.path.join(scratch, "%s_game_%s.replay26" % (r["match_id"], g["n"]))
            why = refused(path, g["map"], opp.get("team_id"))
            if why:
                row["held_out"] = why
                rows.append(row)
                continue
            if not os.path.isfile(path) and a.download:
                os.makedirs(scratch, exist_ok=True)
                subprocess.run([os.path.join(ROOT, ".venv", "bin", "fcode"), "match", "replay", r["match_id"], "--game",
                                str(g["n"]), "--output", path], capture_output=True, text=True, timeout=180)
            if not os.path.isfile(path):
                row["missing_replay"] = path
                rows.append(row)
                continue
            try:
                row.update(measure(path, g["our_side"]))
            except Exception as e:  # noqa: BLE001 (one bad replay must not stop the count)
                row["error"] = "%s: %s" % (type(e).__name__, str(e)[:120])
            rows.append(row)
    if a.out:
        with open(a.out, "w") as fh:
            for row in rows:
                fh.write(json.dumps(row, sort_keys=True) + "\n")
    summarize(rows)


def summarize(rows):
    held = [r for r in rows if "held_out" in r]
    miss = [r for r in rows if "missing_replay" in r or "error" in r]
    dec = [r for r in rows if "go" in r]
    war = [r for r in dec if r.get("mode") != "eco"]
    eco = [r for r in dec if r.get("mode") == "eco"]
    print("games %d: decoded %d (combat %d, economy %d), held out %d (counted only: won %d), missing/error %d" % (
        len(rows), len(dec), len(war), len(eco), len(held), sum(1 for r in held if r.get("won")), len(miss)))

    def line(label, rs):
        go = [r for r in rs if r["go"] is not None]
        pl = [r for r in go if r["place"] is not None]
        fi = [r for r in pl if r["fire"] is not None]
        gap = [r["first_sentinel"] - r["go"] for r in go if r["first_sentinel"] is not None and r["first_sentinel"] >= r["go"]]
        gp = [r["place"] - r["go"] for r in pl]
        fired_w = sum(1 for r in rs if r["fire"] is not None and r.get("won"))
        nofire_w = sum(1 for r in rs if r["fire"] is None and r.get("won"))
        print("  %-40s games %3d won %3d | GO %3d  GO->PLACE %3d/%-3d  PLACE->FIRE %3d/%-3d | GO->PLACE med %5s | "
              "GO->1st sentinel med %5s (n %d) | won with FIRE %d, without %d" % (
                  label, len(rs), sum(1 for r in rs if r.get("won")), len(go), len(pl), len(go), len(fi), len(pl),
                  statistics.median(gp) if gp else "-", statistics.median(gap) if gap else "-", len(gap), fired_w, nofire_w))
    line("all combat", war)
    keys = sorted(set((r["our_version"], r["opponent"]) for r in war), key=lambda k: (k[0] or 0, k[1] or ""))
    for v, o in keys:
        line("v%s %s" % (v, o), [r for r in war if r["our_version"] == v and r["opponent"] == o])
    for v in sorted(set(r["our_version"] for r in war), key=lambda x: x or 0):
        line("v%s all" % v, [r for r in war if r["our_version"] == v])


if __name__ == "__main__":
    main()
