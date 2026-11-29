"""Per-turn CPU of our units on the 48-pair grid at --tle 10 (cpugrid.sh): every bot_output exec_time_us of a unit of our team
in each replay (tools/replay/decode.py). Prints, per folder, p50, p99, p99.9 and max over all our unit turns, the per-game
p99 (median, max), timed-out turns, and for pkg4 - off the per-game p99 difference; and the caught exceptions of the pkg4log
grid (V3 report lines counted by rungames15.py: caught_errors, report_units; stderr tracebacks).
  python3 -I experiments/2026-11-27-build-pkg4/cpugrid.py > experiments/2026-11-27-build-pkg4/cpu.txt"""
import json, os, statistics, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import decode  # noqa: E402


def ours(row, name):
    seat = "A" if row["a"].rstrip("/").endswith("/up/" + name) else "B"
    d = decode.decode(row["replay_path"], True)
    team = {lf["id"]: lf["team"] for lf in d["lifetimes"]}
    us, tle = [], 0
    for turn in decode.read_replay(row["replay_path"]).get("turns", []):
        for u in turn.get("updates", []):
            bo = u.get("bot_output")
            if bo is not None and team.get(bo.get("id", 0)) == seat:
                us.append(bo.get("exec_time_us", 0))
                tle += 1 if bo.get("tled") else 0
    return seat, us, tle


def pct(xs, q):
    return xs[min(len(xs) - 1, int(q * len(xs)))]


def main():
    print("$ python3 -I experiments/2026-11-27-build-pkg4/cpugrid.py")
    per = {}
    for name in ("off", "pkg4", "pkg4log", "pkg4on3"):
        allu, tl, n, bad = [], 0, 0, 0
        for ln in open(os.path.join(HERE, "rows_cpu_%s.jsonl" % name)):
            r = json.loads(ln)
            n += 1
            bad += 1 if r["exit"] != 0 or r["res"] is None else 0
            seat, us, tle = ours(r, name)
            opp = (r["b"] if seat == "A" else r["a"]).split("/")[-1]
            us.sort()
            per.setdefault((seat, opp, r["map"]), {})[name] = (pct(us, 0.99), us[-1])
            allu += us
            tl += tle
        allu.sort()
        p99s = [v[name][0] for v in per.values() if name in v]
        mxs = [v[name][1] for v in per.values() if name in v]
        print("%-8s games %d bad %d unit-turns %d: p50 %d p99 %d p99.9 %d max %d us; per-game p99 median %d max %d; per-game max median %d; timed-out turns %d" % (
            name, n, bad, len(allu), pct(allu, 0.5), pct(allu, 0.99), pct(allu, 0.999), allu[-1], statistics.median(p99s), max(p99s),
            statistics.median(mxs), tl))
    d = [v["pkg4"][0] - v["off"][0] for v in per.values() if "pkg4" in v and "off" in v]
    print("per-game p99 pkg4 - off: median %d, min %d, max %d us (%d games)" % (statistics.median(d), min(d), max(d), len(d)))
    ce = ru = tb = 0
    for ln in open(os.path.join(HERE, "rows_cpu_pkg4log.jsonl")):
        r = json.loads(ln)
        ce += sum((r.get("caught_errors") or {}).values())
        tb += len(r.get("stderr_tb") or [])
    print("pkg4log grid: caught errors (V3 report `errors`, both seats) %d, stderr tracebacks %d" % (ce, tb))


if __name__ == "__main__":
    main()
