"""Per-turn CPU of our units on the identity grid (rows_idref = v20 tree e24130f, rows_idcand = this build; --tle 0, cpu.soft_us
10^9, the same 48 games, two runners at a time with two games each, so the machine's load is in the numbers): every
bot_output exec_time_us of a unit of our team. Prints p50, p99, p99.9, max over all our unit turns of each grid, and the
per-game p99 of cand minus ref (median, min, max).
  python3 -I experiments/2026-11-26-build-stateslot/cpu_grid.py > experiments/2026-11-26-build-stateslot/cpu_grid.txt"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import decode  # noqa: E402


def ours(row, ent):
    seat = "A" if row["a"].endswith("/" + ent) else "B"
    d = decode.decode(row["replay_path"], True)
    team = {lf["id"]: lf["team"] for lf in d["lifetimes"]}
    us = []
    for turn in decode.read_replay(row["replay_path"]).get("turns", []):
        for u in turn.get("updates", []):
            bo = u.get("bot_output")
            if bo is not None and team.get(bo.get("id", 0)) == seat:
                us.append(bo.get("exec_time_us", 0))
    return seat, us


def pct(xs, q):
    return xs[min(len(xs) - 1, int(q * len(xs)))]


def main():
    print("$ python3 -I experiments/2026-11-26-build-stateslot/cpu_grid.py")
    allu, per = {}, {}
    for name, ent in (("idref", "id_v20.py"), ("idcand", "id_base20.py")):
        allu[name] = []
        for ln in open(os.path.join(HERE, "rows_%s.jsonl" % name)):
            r = json.loads(ln)
            seat, us = ours(r, ent)
            opp = (r["b"] if seat == "A" else r["a"]).split("/")[-1]
            us.sort()
            per.setdefault((seat, opp, r["map"]), {})[name] = pct(us, 0.99)
            allu[name] += us
        xs = sorted(allu[name])
        print("%-7s our unit turns %d  p50 %d  p99 %d  p99.9 %d  max %d (us)" % (name, len(xs), pct(xs, .5), pct(xs, .99), pct(xs, .999), xs[-1]))
    d = sorted(v["idcand"] - v["idref"] for v in per.values() if len(v) == 2)
    print("per-game p99, cand - ref (us), %d games: median %d, min %d, max %d" % (len(d), d[len(d) // 2], d[0], d[-1]))


if __name__ == "__main__":
    main()
