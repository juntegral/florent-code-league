"""First rounds where two replays differ (per turn updates), printing the differing updates."""
import json, sys
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode as D
a = D.read_replay(sys.argv[1]); b = D.read_replay(sys.argv[2])
n = int(sys.argv[3]) if len(sys.argv) > 3 else 3
ta, tb = a.get("turns", []), b.get("turns", [])
import os
ACT = os.environ.get("ACT")
def clean(u):
    if ACT and any(k in u for k in ("bot_output", "indicator_dot", "indicator_line", "update_players")): return None
    if "bot_output" in u:
        u = dict(u); u["bot_output"] = {k: v for k, v in u["bot_output"].items() if k != "exec_time_us"}
        if len(u["bot_output"]) <= 1: return None
    return json.dumps(u, sort_keys=True)
shown = 0
for i, (x, y) in enumerate(zip(ta, tb)):
    ux = [c for c in map(clean, x.get("updates", [])) if c]
    uy = [c for c in map(clean, y.get("updates", [])) if c]
    if ux != uy:
        sx, sy = set(ux), set(uy)
        print("turn", i, "keys", sorted(set(x.keys())))
        for u in ux:
            if u not in sy: print("  A-only", u[:300])
        for u in uy:
            if u not in sx: print("  B-only", u[:300])
        shown += 1
        if shown >= n: break
