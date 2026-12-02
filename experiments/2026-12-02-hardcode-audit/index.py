"""Hardcode audit: map the server games of our versions >= 100 (ops/scoreboard_rows.jsonl) to replay files on disk.
Usage: python3 -I experiments/2026-12-02-hardcode-audit/index.py OUT.json [extra replay dirs ...]"""
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
rows = [json.loads(l) for l in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl"))]
rows = [r for r in rows if "map" in r and (r.get("version") or 0) >= 100]
files = {}
for p in glob.glob("/tmp/claude-0/**/*_game_*.replay26", recursive=True):
    if os.path.getsize(p) > 1000:
        files.setdefault(os.path.basename(p)[:-len(".replay26")], p)
out = []
seen = set()
for r in rows:
    if r["gid"] in seen:
        continue
    seen.add(r["gid"])
    out.append({k: r.get(k) for k in ("gid", "match_id", "game", "map", "seat", "opp", "opp_id", "version", "result", "rounds", "cond")}
               | {"replay": files.get(r["gid"])})
json.dump(out, open(sys.argv[1], "w"), indent=0)
print(len(out), "games;", sum(1 for o in out if o["replay"]), "with replay")
