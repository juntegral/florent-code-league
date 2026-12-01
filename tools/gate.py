#!/usr/bin/env python3
"""Gate (docs/archetypes-2026-12-01.md): paired local games of a base bot folder and a variant against a set of opponents,
read in us-W/L terms, judged by the worst case over the opponents.

  python3 -I tools/gate.py --us base=DIR [--us var=DIR] --opp NAME=DIR [--opp ...] (--cells map:seat,... | --maps m,...
        --seats A,B) --seeds 1-6 [--par 4] [--out RES.jsonl] [--scratch DIR] [--by-cell] [--report-only]

- `--us` names our folders: the first is the base, the second (optional) the variant. `--opp mirror=base` plays the base
  folder as the opponent (the mirror).
- Seat A means our bot is team A (`fcode run US OPP`), seat B `fcode run OPP US`. Every game: `--tle 10 --json --replay`,
  the replay decoded for TLE turns (tools/replay/decode.py) and then deleted (replays never go in the repo).
- RES.jsonl keeps one line per game (us, opp, map, seat, seed, us_w, cond, turns, us_ti, op_ti, tb, archerr, tle_us,
  tle_op); a game already in it is not played again (resume).
- Prints: per (us x opp) wins / games, mean us Ti / opp Ti (collected), core losses; per opponent the paired flips
  base -> variant (L->W, W->L, same seed and cell); per us the worst case (the minimum win rate over the opponents, ties
  by mean Ti margin) and the comparison "variant worst - base worst". Errors (Tracebacks, ARCHERR, TLE) are summed.
Exit 0; a game whose fcode run failed is printed as `fail` and counted."""
import argparse
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
FCODE = os.environ.get("FCODE", "/home/user/florent-code-league/.venv/bin/fcode")
MAPS = os.path.join(ROOT, "maps")


def seeds_of(s):
    out = []
    for part in s.split(","):
        if "-" in part:
            a, b = part.split("-")
            out += list(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return out


def kv(xs):
    out = []
    for x in xs:
        k, v = x.split("=", 1)
        out.append((k, v))
    return out


def key(d):
    return (d["us"], d["opp"], d["map"], d["seat"], int(d["seed"]))


def play(job, scratch):
    us, usdir, opp, oppdir, m, seat, seed = job
    a, b = (usdir, oppdir) if seat == "A" else (oppdir, usdir)
    rep = os.path.join(scratch, "%s_%s_%s_%s_%d.replay26" % (us, opp, m, seat, seed))
    p = subprocess.run([FCODE, "run", a, b, os.path.join(MAPS, m + ".map26"), "--seed", str(seed), "--tle", "10", "--json",
                        "--replay", rep], capture_output=True, text=True, timeout=1800)
    d = {"us": us, "opp": opp, "map": m, "seat": seat, "seed": seed}
    try:
        res = json.loads(p.stdout)
    except Exception:
        d.update({"fail": True, "exit": p.returncode, "out": (p.stdout + p.stderr)[-300:]})
        return d
    o = "B" if seat == "A" else "A"
    me = seat.lower()
    d.update({"us_w": res.get("winner") == seat, "winner": res.get("winner"), "cond": res.get("win_condition"),
              "turns": res.get("turns"), "us_ti": res.get(me + "_titanium_collected"),
              "op_ti": res.get(o.lower() + "_titanium_collected"), "us_st": res.get(me + "_titanium"),
              "tb": p.stderr.count("Traceback"), "archerr": p.stderr.count("ARCHERR")})
    tle = {"A": 0, "B": 0}
    try:
        import decode
        out = decode.decode(rep, with_entities=False)
        for e in out["events"]:
            if e[1] == "tle":
                tle[e[3]] = tle.get(e[3], 0) + 1
            elif e[1] in ("stdout", "stdout_error") and "Traceback" in e[5]:
                d["tb"] += 1
    except Exception as ex:
        d["decode"] = str(ex)[:60]
    d["tle_us"], d["tle_op"] = tle.get(seat, 0), tle.get(o, 0)
    try:
        os.remove(rep)
    except OSError:
        pass
    return d


def report(rows, uss, opps, by_cell):
    rows = [r for r in rows if not r.get("fail")]
    print("\n== matrix (us W / games, mean Ti us / opp, core: games ended by a core kill, + us killed / - us lost) ==")
    print("%-10s" % "us\\opp" + "".join("%-30s" % o for o in opps))
    stat = {}
    for u in uss:
        line = "%-10s" % u
        for o in opps:
            rs = [r for r in rows if r["us"] == u and r["opp"] == o]
            if not rs:
                line += "%-30s" % "-"
                continue
            w = sum(r["us_w"] for r in rs)
            ti = sum(r["us_ti"] or 0 for r in rs) / len(rs)
            oti = sum(r["op_ti"] or 0 for r in rs) / len(rs)
            kill = sum(1 for r in rs if r["cond"] == "core_destroyed" and r["us_w"])
            lost = sum(1 for r in rs if r["cond"] == "core_destroyed" and not r["us_w"])
            stat[(u, o)] = (w / len(rs), ti - oti, w, len(rs))
            line += "%-30s" % ("%d/%d %5.0f/%5.0f +%d-%d" % (w, len(rs), ti, oti, kill, lost))
        print(line)
    if by_cell:
        print("\n== by cell (us W / games, mean us Ti) ==")
        cells = sorted(set((r["map"], r["seat"]) for r in rows))
        for m, s in cells:
            line = "%-14s" % ("%s %s" % (m, s))
            for u in uss:
                for o in opps:
                    rs = [r for r in rows if r["us"] == u and r["opp"] == o and r["map"] == m and r["seat"] == s]
                    if rs:
                        line += " %s/%s %d/%d %.0f" % (u, o, sum(r["us_w"] for r in rs), len(rs),
                                                     sum(r["us_ti"] or 0 for r in rs) / len(rs))
            print(line)
    if len(uss) == 2:
        b, v = uss
        print("\n== paired flips %s -> %s (same opponent, cell, seed) ==" % (b, v))
        idx = {key(r): r for r in rows}
        for o in opps:
            lw = wl = n = 0
            for r in rows:
                if r["us"] != b or r["opp"] != o:
                    continue
                k2 = (v, o, r["map"], r["seat"], int(r["seed"]))
                if k2 not in idx:
                    continue
                n += 1
                if not r["us_w"] and idx[k2]["us_w"]:
                    lw += 1
                if r["us_w"] and not idx[k2]["us_w"]:
                    wl += 1
            print("%-10s pairs=%d L->W %d  W->L %d" % (o, n, lw, wl))
    print("\n== worst case over opponents (min win rate; ties by mean Ti margin) ==")
    worst = {}
    for u in uss:
        cand = [(stat[(u, o)][0], stat[(u, o)][1], o) for o in opps if (u, o) in stat]
        if not cand:
            continue
        cand.sort()
        wr, mg, o = cand[0]
        worst[u] = (wr, mg, o)
        print("%-10s worst = %s %.2f (%d/%d), Ti margin %+.0f" % (u, o, wr, stat[(u, o)][2], stat[(u, o)][3], mg))
    if len(uss) == 2 and all(u in worst for u in uss):
        b, v = uss
        d = worst[v][0] - worst[b][0]
        print("variant worst - base worst = %+.2f (%s)" % (d, "variant not worse" if d >= 0 else "VARIANT WORSE"))
    err = {"tb": sum(r["tb"] for r in rows), "archerr": sum(r["archerr"] for r in rows),
           "tle_us": sum(r.get("tle_us", 0) for r in rows), "tle_op": sum(r.get("tle_op", 0) for r in rows)}
    print("\nerrors:", err, "games:", len(rows))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--us", action="append", required=True)
    ap.add_argument("--opp", action="append", required=True)
    ap.add_argument("--cells", default="")
    ap.add_argument("--maps", default="")
    ap.add_argument("--seats", default="A,B")
    ap.add_argument("--seeds", default="1-6")
    ap.add_argument("--par", type=int, default=4)
    ap.add_argument("--out", default="")
    ap.add_argument("--scratch", default="/tmp/gate_scratch")
    ap.add_argument("--by-cell", action="store_true")
    ap.add_argument("--report-only", action="store_true")
    o = ap.parse_args()
    uss = kv(o.us)
    usd = dict(uss)
    opps = [(n, usd.get(d, d)) for n, d in kv(o.opp)]          # mirror=base: the base folder plays the opponent
    if o.cells:
        cells = [tuple(c.split(":")) for c in o.cells.split(",")]
    else:
        cells = [(m, s) for m in o.maps.split(",") for s in o.seats.split(",")]
    seeds = seeds_of(o.seeds)
    os.makedirs(o.scratch, exist_ok=True)
    rows = []
    if o.out and os.path.exists(o.out):
        rows = [json.loads(l) for l in open(o.out) if l.strip()]
    done = set(key(r) for r in rows if not r.get("fail"))
    jobs = [(u, ud, on, od, m, s, sd) for (m, s) in cells for sd in seeds for (on, od) in opps for (u, ud) in uss
            if (u, on, m, s, sd) not in done]
    if not o.report_only and jobs:
        f = open(o.out, "a") if o.out else None
        with ThreadPoolExecutor(o.par) as ex:
            for d in ex.map(lambda j: play(j, o.scratch), jobs):
                rows.append(d)
                if f:
                    f.write(json.dumps(d) + "\n")
                    f.flush()
                print("fail" if d.get("fail") else "%s v %s %s %s s%d: %s %s r%s Ti %s/%s" % (
                    d["us"], d["opp"], d["map"], d["seat"], d["seed"], "W" if d["us_w"] else "L", d["cond"], d["turns"],
                    d["us_ti"], d["op_ti"]), d.get("out", ""), flush=True)
    cell_set = set(cells)
    seed_set = set(seeds)
    names = set(n for n, _ in opps)
    rows = [r for r in rows if (r["map"], r["seat"]) in cell_set and int(r["seed"]) in seed_set and r["opp"] in names
            and r["us"] in usd]
    report(rows, [u for u, _ in uss], [n for n, _ in opps], o.by_cell)


if __name__ == "__main__":
    main()
