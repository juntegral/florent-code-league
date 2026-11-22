#!/usr/bin/env python3
"""Read the v15 decision log back from a replay (docs/architecture-v15.md 4.2, 12 item 2; bots/v15/run_dlog.py).

  python3 -I tools/replay/dl_decode.py REPLAY [--params bots/v15/params.py] [--team A|B] [--json OUT]

Two channels, both from tools/replay/decode.py overlays():
  - stdout lines `DL <decision> <method> r<round> <unit> u<id> <x>,<y> <chosen>` (local replays; server replays carry no
    stdout: R-REP-01);
  - indicator dots whose colour is in params.DL_COLOURS (read from the params file with ast, nothing of the bot is
    imported or run). A dot gives the round (turn index), the drawing unit id, the tile and (decision, method); the
    `chosen` word is not in the dot.
Prints one row per record and a summary: lines, dots, dots matched to a line (same round, unit id, tile, decision,
method), dots with an unknown colour. Exit 0."""
import argparse
import ast
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import decode  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))


def colour_table(params_path):
    """(r, g, b) -> (decision, method), from the literal dict of `DL_COLOURS = _c("DL_COLOURS", {...}, ...)`."""
    t = ast.parse(open(params_path).read())
    for n in t.body:
        if isinstance(n, ast.Assign) and any(isinstance(x, ast.Name) and x.id == "DL_COLOURS" for x in n.targets):
            v = n.value
            if isinstance(v, ast.Call):
                v = v.args[1]
            d = ast.literal_eval(v)
            inv = {}
            for k, c in d.items():
                if tuple(c) in inv:
                    raise SystemExit("colour %s used twice in %s" % (c, params_path))
                inv[tuple(c)] = tuple(k)
            return inv
    raise SystemExit("no DL_COLOURS in %s" % params_path)


def parse_line(r, uid, ln):
    """One stdout line -> record or None. The round in the line is the bot's get_current_round()."""
    p = ln.split()
    if len(p) != 8 or p[0] != "DL" or not p[3].startswith("r") or not p[5].startswith("u"):
        return None
    try:
        x, y = (int(v) for v in p[6].split(","))
        return {"src": "line", "turn": r, "round": int(p[3][1:]), "unit": p[4], "id": int(p[5][1:]), "x": x, "y": y,
                "decision": p[1], "method": p[2], "chosen": p[7], "out_id": uid}
    except ValueError:
        return None


def read(replay, params_path, team=None):
    ov = decode.overlays(replay)
    inv = colour_table(params_path)
    lines, dots, unknown, other = [], [], [], 0
    for r, uid, text in ov["stdout"]:
        for ln in text.splitlines():
            if ln.startswith("DL "):
                rec = parse_line(r, uid, ln)
                if rec is None:
                    other += 1
                elif team is None or ov["team"].get(rec["id"]) == team:
                    rec["team"] = ov["team"].get(rec["id"])
                    lines.append(rec)
    for r, uid, x, y, cr, cg, cb in ov["dots"]:
        if team is not None and ov["team"].get(uid) != team:
            continue
        k = inv.get((cr, cg, cb))
        if k is None:
            unknown.append([r, uid, x, y, cr, cg, cb])
            continue
        dots.append({"src": "dot", "turn": r, "id": uid, "x": x, "y": y, "decision": k[0], "method": k[1],
                     "team": ov["team"].get(uid)})
    key = lambda d: (d["turn"], d["id"], d["x"], d["y"], d["decision"], d["method"])  # noqa: E731
    pool = {}
    for d in lines:
        if d["chosen"] != "capped":
            pool[key(d)] = pool.get(key(d), 0) + 1
    matched = 0
    for d in dots:
        if pool.get(key(d), 0) > 0:
            pool[key(d)] -= 1
            matched += 1
    return {"lines": lines, "dots": dots, "unknown_dots": unknown, "bad_lines": other, "n_lines": len(lines),
            "n_lines_capped": sum(1 for d in lines if d["chosen"] == "capped"), "n_dots": len(dots),
            "dots_matched_to_lines": matched, "n_indicator_lines": len(ov["lines"]),
            "line_round_eq_turn": all(d["round"] == d["turn"] for d in lines)}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("replay")
    ap.add_argument("--params", default=os.path.join(ROOT, "bots", "v15", "params.py"))
    ap.add_argument("--team", choices=("A", "B"))
    ap.add_argument("--json")
    ap.add_argument("--quiet", action="store_true", help="summary only")
    a = ap.parse_args()
    out = read(a.replay, a.params, a.team)
    if not a.quiet:
        for d in sorted(out["lines"] + out["dots"], key=lambda d: (d["turn"], d["id"], d["src"])):
            print("%-4s t%-4d %s u%-10d %3d,%-3d %-12s %-20s %s" % (
                d["src"], d["turn"], d.get("team"), d["id"], d["x"], d["y"], d["decision"], d["method"],
                d.get("chosen", "") + (" " + d["unit"] if "unit" in d else "")))
    summ = {k: v for k, v in out.items() if k not in ("lines", "dots")}
    summ["unknown_dots"] = len(out["unknown_dots"])
    print("dl_decode %s: %s" % (a.replay, json.dumps(summ, sort_keys=True)))
    if a.json:
        with open(a.json, "w") as f:
            json.dump(out, f, separators=(",", ":"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
