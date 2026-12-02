"""v142 safety (docs/build-v142-varanger-tf-2026-12-02.md): varanger, both seats, seeds, against RUSHT / CUTT / the current
build (mirror), once with the current build (BASE) and once with the v142 switch on (ON), and the OFF identity check
(the build with the held lines commented, OFF, against BASE, idle opponent, full per-round tuple compared).
Writes one JSON line per game: build, opponent, seat, seed, winner (us W/L), win condition, rounds, our tuple
(collected, harvesters, stored), Tracebacks, TLE turns, the race-alt mark seen.
  python3 -I safety142.py OUT.jsonl SCR BASE ON OFF RUSHT CUTT [--seeds 1,2,3] [--from]"""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
FCODE = "/home/user/florent-code-league/.venv/bin/fcode"
MAP = os.path.join(ROOT, "maps", "varanger.map26")
IDLE = "class Player:\n    def __init__(self):\n        pass\n\n    def run(self, ct):\n        pass\n"


def game(scr, tag, us, opp, seat, seed, curve=False):
    rep = os.path.join(scr, tag.replace(":", "_") + ".replay26")
    a, b = (us, opp) if seat == "A" else (opp, us)
    p = subprocess.run([FCODE, "run", a, b, MAP, "--seed", str(seed), "--tle", "10", "--json", "--replay", rep],
                       capture_output=True, text=True, timeout=3600)
    j = json.loads(p.stdout[p.stdout.index("{"):])
    d = decode.decode(rep, with_entities=True)
    x = d["rounds"][-1][seat]
    marks = sorted({ln.split(" core r")[0] for o in decode.overlays(rep)["stdout"] for ln in o[2].splitlines()
                    if ln.startswith("race-alt")})
    row = {"tag": tag, "seat": seat, "seed": seed, "res": "W" if j["winner"] == seat else "L",
           "cond": j["win_condition"], "turns": j["turns"],
           "tuple": (x["titanium_collected"], x["kinds"].get("harvester", 0), x["titanium"]),
           "tb": sum(1 for ln in (p.stderr + p.stdout).splitlines() if "Traceback" in ln),
           "exc": sum(1 for ln in (p.stderr + p.stdout).splitlines() if "Exception" in ln or "Error" in ln),
           "tle": d["result"].get("tle_turns", {}).get(seat), "alt": marks}
    if curve:
        row["curve"] = [[r[seat]["titanium_collected"], r[seat]["kinds"].get("harvester", 0), r[seat]["titanium"]]
                        for r in d["rounds"]]
    os.remove(rep)
    return row


def main():
    out, scr, base, on, off, rusht, cutt = sys.argv[1:8]
    seeds = [int(s) for s in (sys.argv[sys.argv.index("--seeds") + 1] if "--seeds" in sys.argv else "1,2,3").split(",")]
    os.makedirs(os.path.join(scr, "idle"), exist_ok=True)
    open(os.path.join(scr, "idle", "main.py"), "w").write(IDLE)
    idle = os.path.join(scr, "idle")
    jobs = []
    for seat in "AB":   # OFF identity: base and OFF against an idle bot, per-round tuples
        jobs.append(("ident:base:%s" % seat, base, idle, seat, 1, True))
        jobs.append(("ident:off:%s" % seat, off, idle, seat, 1, True))
    for oname, opp in (("rusht", rusht), ("cutt", cutt), ("mirror", base)):
        for seat in "AB":
            for seed in seeds:
                for bname, us in (("base", base), ("on", on)):
                    jobs.append(("%s:%s:%s:%d" % (bname, oname, seat, seed), us, opp, seat, seed, False))
    if "--from" in sys.argv:    # summarise an earlier run's lines again
        rows = [json.loads(x) for x in open(out)]
        for r in rows:
            r["tag"] = r["tag"].replace("_", ":")
    else:
        with ThreadPoolExecutor(2) as ex:      # at most 2 games at once (shared 4 cores)
            rows = list(ex.map(lambda j: game(scr, j[0], j[1], j[2], j[3], j[4], j[5]), jobs))
        with open(out, "w") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
    # summary
    by = {r["tag"]: r for r in rows}
    for seat in "AB":
        a, b = by["ident:base:%s" % seat], by["ident:off:%s" % seat]
        print("OFF identity seat %s: base %s off %s, per-round curve %s" % (
            seat, a["tuple"], b["tuple"], "identical" if a["curve"] == b["curve"] else "DIFFERENT"))
    print("%-7s %-4s %-4s | %-4s %-26s | %-4s %-26s | %s" % ("opp", "seat", "seed", "base", "cond/tuple", "on", "cond/tuple",
                                                         "flip"))
    flips = 0
    for oname in ("rusht", "cutt", "mirror"):
        for seat in "AB":
            for seed in seeds:
                a = by["base:%s:%s:%d" % (oname, seat, seed)]
                b = by["on:%s:%s:%d" % (oname, seat, seed)]
                fl = "" if a["res"] == b["res"] else "%s->%s" % (a["res"], b["res"])
                flips += bool(fl)
                print("%-7s %-4s %-4d | %-4s %-26s | %-4s %-26s | %s" % (
                    oname, seat, seed, a["res"], "%s %s" % (a["cond"][:10], tuple(a["tuple"])), b["res"],
                    "%s %s" % (b["cond"][:10], tuple(b["tuple"])), fl))
    print("flips", flips, "tracebacks", sum(r["tb"] for r in rows), "TLE turns", sum(r["tle"] or 0 for r in rows),
          "on games with race-alt v142 mark", sum(1 for r in rows if r["tag"].startswith("on:") and
                                                   "race-alt v142 varanger" in r["alt"]),
          "of", sum(1 for r in rows if r["tag"].startswith("on:")),
          "base/off games with a race-alt mark", sum(1 for r in rows if not r["tag"].startswith("on:") and r["alt"]))


if __name__ == "__main__":
    main()
