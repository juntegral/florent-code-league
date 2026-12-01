"""v101: would the T gate (gate_tur (3, 4), gate_by 150) open in our server games on hallands seat B, and when?
Rows from ops/scoreboard_rows.jsonl (map hallands, our seat B, our version >= MINV); replays from the scout folders
(REPDIR ...: <match>_game_<g>.replay26). Ground truth from the replay (any enemy turret the ring builder might see).
  python3 -I srvgate101.py MINV REPDIR ..."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402

minv = int(sys.argv[1])
dirs = sys.argv[2:]
rows = [json.loads(l) for l in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl"))]
keys = None
out = []
for o in rows:
    if keys is None:
        keys = sorted(o.keys())
    if o.get("map") != "hallands":
        continue
    seat = o.get("our_seat") or o.get("seat") or o.get("us")
    ver = o.get("our_version") or o.get("version") or 0
    if seat != "B" or int(ver or 0) < minv:
        continue
    path = None
    for d in dirs:
        p = os.path.join(d, o["gid"] + ".replay26")
        if os.path.exists(p):
            path = p
            break
    out.append((o, path))
if not out:
    print("no rows; keys:", keys)
seen = set()
for o, p in out:
    if o["gid"] in seen:
        continue
    seen.add(o["gid"])
    opp = o.get("opponent") or o.get("opp") or o.get("team")
    res = o.get("result") or o.get("win")
    if p is None:
        print("%-46s %-16s v%s %s no replay" % (o["gid"], opp, o.get("our_version") or o.get("version"), res))
        continue
    d = decode.decode(p, with_entities=True)
    lt = d["lifetimes"]
    c = [L for L in lt if L["team"] == "B" and L["kind"] == "core"][0]
    cx, cy = c["x"], c["y"]
    fa = fg = None
    for L in sorted(lt, key=lambda L: L["born"]):
        if L["team"] != "A" or L["kind"] not in ("spike", "sentinel", "gunner"):
            continue
        dd = max(cx - L["x"], L["x"] - cx - 1, cy - L["y"], L["y"] - cy - 1, 0)
        if fa is None and dd <= 3:
            fa = (L["born"], L["kind"], L["x"], L["y"], dd)
        if fg is None and dd <= 4 and L["kind"] in ("sentinel", "gunner"):
            fg = (L["born"], L["kind"], L["x"], L["y"], dd)
    first = min([x for x in (fa, fg) if x], default=None)
    opens = first is not None and first[0] <= 150
    print("%-46s %-16s v%-3s %-5s %-24s gate %s %s" % (o["gid"], opp, o.get("our_version") or o.get("version"), res,
                                                    "%s r%d" % (d["result"]["win_condition"], d["result"]["turns"]),
                                                    "OPEN r%d" % first[0] if opens else "closed", first))
