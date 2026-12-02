#!/usr/bin/env python3
"""fano server games since v75 vs one opponent (ops/scoreboard_rows.jsonl), decoded with fo_dec.game (match_info never read).
Usage: python3 -I cdec.py REPLAYDIR OPP [SEAT] > out.txt"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-12-01-fable-o1-losses"))
import fo_dec  # noqa: E402

rep, opp = sys.argv[1], sys.argv[2]
seat = sys.argv[3] if len(sys.argv) > 3 else None
rows = [json.loads(l) for l in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl"))]
seen, sel = set(), []
for r in rows:
    v = r.get("version") or r.get("ver") or 0
    if r.get("map") != "fano" or r.get("opp") != opp or v < 75 or "result" not in r:
        continue
    if seat and r["seat"] != seat:
        continue
    k = (r["match_id"], r["game"])
    if k in seen:
        continue
    seen.add(k)
    sel.append(r)
sel.sort(key=lambda r: (r["seat"], r.get("version") or 0, r["match_id"]))
sig = {}
for r in sel:
    p = os.path.join(rep, "%s_game_%d.replay26" % (r["match_id"], r["game"]))
    head = "== %s fano %s v%s %s g%d: us %s %s r%d" % (opp, r["seat"], r.get("version"), r["match_id"][:8], r["game"],
                                                   "W" if r["result"] == 1 else "L", r["cond"], r["rounds"])
    if not os.path.exists(p):
        print(head + "\n  no replay")
        continue
    _, out = fo_dec.game(p, r["seat"])
    k = (r["seat"], "\n".join(out))
    if k in sig:
        print(head + "  [identical to %s]" % sig[k])
        continue
    sig[k] = "%s g%d v%s" % (r["match_id"][:8], r["game"], r.get("version"))
    print(head)
    print("\n".join(out))
