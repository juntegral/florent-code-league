"""Per-unit CPU time from a replay: exec_time_us and tled per round for one unit id (or the slowest units of a team).
  python3 -I experiments/2026-12-01-siege-tle/unitexec.py REPLAY [--id N] [--team B] [--from R] [--to R] [--top 5]"""
import argparse, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("replay"); ap.add_argument("--id", type=int); ap.add_argument("--team", default="B")
ap.add_argument("--from", dest="r0", type=int, default=0); ap.add_argument("--to", dest="r1", type=int, default=10**6)
ap.add_argument("--top", type=int, default=5)
a = ap.parse_args()
rp = decode.read_replay(a.replay)
team, pos = {}, {}
for c in rp.get("map", {}).get("cores", []):
    team[c.get("id", 0)] = decode.team_name(c.get("team", 0))
rows, per = [], {}
for r, turn in enumerate(rp.get("turns", [])):
    for u in turn.get("updates", []):
        if "place_entity" in u:
            e = u["place_entity"].get("entity", {})
            team[e.get("id", 0)] = decode.team_name(e.get("team", 0))
            pos[e.get("id", 0)] = decode._pos(e.get("position"))
        elif "bot_output" in u:
            bo = u["bot_output"]; i = bo.get("id", 0)
            if team.get(i) != a.team:
                continue
            us, tl = bo.get("exec_time_us", 0), bo.get("tled", 0)
            s = per.setdefault(i, [0, 0, 0])
            s[0] += us; s[1] = max(s[1], us); s[2] += 1 if tl else 0
            if a.id == i and a.r0 <= r <= a.r1:
                rows.append((r, us, tl, pos.get(i), (bo.get("stdout") or "")[:100].replace("\n", " | ")))
if a.id is not None:
    for row in rows:
        print("r%d %6dus tle=%d at=%s %s" % row)
tot_tle = sum(v[2] for v in per.values())
print("team %s tle turns %d; slowest units (id: sum_us max_us tle):" % (a.team, tot_tle))
for i, v in sorted(per.items(), key=lambda kv: -kv[1][1])[:a.top]:
    print("  %d: %d %d %d" % (i, v[0], v[1], v[2]))
