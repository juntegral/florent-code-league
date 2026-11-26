"""CPU of the 35 server-game reruns (run2.py, --tle 10, 2 games at a time): our unit turns' exec_time_us per game, every package
switch off (the off record run = base26 + MARK, the server game) against PKG2 (the pkg2 upload folder, the counted run's opponent
and react round). Per game p99 and max (runs/*.json);
summary: median and max of the per-game p99, max of the per-game max, timed-out turns.
  python3 -I experiments/2026-11-26-build-pkg2/cpu.py > cpu.txt"""
import glob, json, os
HERE = os.path.dirname(os.path.abspath(__file__))
print("$ python3 -I experiments/2026-11-26-build-pkg2/cpu.py > cpu.txt\n")
rows = []
for f in sorted(f for f in glob.glob(os.path.join(HERE, "runs", "*_game_*.json")) if not os.path.basename(f).startswith("cf_")):
    g = json.load(open(f))
    if "on" not in g:
        continue
    o, n = g["off"]["cpu"], g["on"]["cpu"]
    rows.append((g, o, n))
    print("%s %-14s %-8s off p99 %5d max %5d | on p99 %5d max %5d | tle %d/%d | from %s" % (
        g["gid"][:8] + g["gid"][-2:], g["team"][:14], g["map"], o["p99"], o["max"], n["p99"], n["max"], o["tle"], n["tle"], g["pairs"]["p"]["react_from"]))
med = lambda xs: sorted(xs)[len(xs) // 2]
for tag, k in (("off", 1), ("on", 2)):
    p = [r[k]["p99"] for r in rows]
    m = [r[k]["max"] for r in rows]
    print("\n%s: games %d, per-game p99 median %d max %d; per-game max median %d max %d; timed-out turns %d" % (
        tag, len(rows), med(p), max(p), med(m), max(m), sum(r[k]["tle"] for r in rows)))
d = sorted(r[2]["p99"] - r[1]["p99"] for r in rows)
print("per-game p99 on - off: median %+d, min %+d, max %+d" % (d[len(d) // 2], d[0], d[-1]))
dv = [r for r in rows if r[0]["pairs"]["p"]["react_from"] is not None]
d2 = sorted(r[2]["p99"] - r[1]["p99"] for r in dv)
if d2:
    print("games where the PKG2 arm left the server game (react FROM set) %d: per-game p99 on - off median %+d, min %+d, max %+d" % (len(dv), d2[len(d2) // 2], d2[0], d2[-1]))
