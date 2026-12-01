#!/usr/bin/env python3
"""Our mines (and spikes with --spikes) laid up to round N in the fano server games since MINV for one seat:
tile, round laid, round gone, and the mine events (kills).  python3 -I ourmines.py REPLAYDIR SEAT MINV N [--spikes] OPP..."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402

rep, seat, minv, N = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
kinds = ("mine", "spike") if "--spikes" in sys.argv else ("mine",)
opps = [a for a in sys.argv[5:] if not a.startswith("--")]
rows = [json.loads(l) for l in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl"))]
seen = set()
for r in rows:
    v = r.get("version") or 0
    if r.get("map") != "fano" or r.get("seat") != seat or v < minv or "match_id" not in r or r.get("opp") not in opps:
        continue
    k = (r["match_id"], r["game"])
    if k in seen:
        continue
    seen.add(k)
    p = os.path.join(rep, "%s_game_%d.replay26" % k)
    if not os.path.exists(p):
        continue
    d = D.decode(p, with_entities=True)
    ms = sorted((l["born"], l["kind"][:2], l["x"], l["y"], l["died"]) for l in d["lifetimes"]
                if l["team"] == seat and l["kind"] in kinds and l["born"] <= N)
    ev = [(e[0], e[4], e[5]) for e in d["events"] if e[1] == "mine" and e[0] <= 200]
    print("%s v%d %s g%d %s | %s | kills %s" % (r["opp"], v, k[0][:8], k[1], "W" if r["result"] == 1 else "L",
                                               " ".join("r%d %s(%d,%d)x%s" % m for m in ms), ev))
