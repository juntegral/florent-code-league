"""v113 (docs/build-v113-sealed-intake-2026-12-01.md): sealed-map race orders that beat TF's copied order on the r1000
tiebreak (collected Ti, live harvesters, stored Ti). Library + CLI.

A candidate is a seat order (race_sched format). It is played in its seat against an idle bot (the sealed maps have no
walk between the cores, so the race never meets the enemy and the local tuple is the server tuple:
docs/build-v90-tf-inari-varanger-2026-12-01.md 2). The base is the active bot's order of that seat (race_sched.SCHEDS).

  python3 ev113.py BASE_UPLOAD SCR MAP SEAT CAND[/CAND...] [--seed N] [--rates R0 R1]
BASE_UPLOAD: an mkup.py upload folder (e.g. <scr>/up0/v75); MAP: inari / varanger / oresund; SEAT: A / B.
CAND names: see cands.py (the candidate builders). Output: one JSON line per game."""
import copy, json, os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
sys.path.insert(0, os.path.join(ROOT, "bots", "v15"))
import decode  # noqa: E402
FCODE = "/home/user/florent-code-league/.venv/bin/fcode"
MAPS = os.path.join(ROOT, "maps")
CORES = {"inari": {"A": (2, 11), "B": (40, 11)}, "varanger": {"A": (2, 2), "B": (32, 32)},
         "oresund": {"A": (3, 9), "B": (25, 9)}}
# the data module that holds each map's active order (race_sched.py reads them in this order; the last one wins)
FILES = {"inari": ("race_sched_v100t", "SCHEDS_V100T"), "varanger": ("race_sched_v100u", "SCHEDS_V100U"),
         "oresund": ("race_sched_v92", "SCHEDS_V92")}
IDLE = "class Player:\n    def __init__(self):\n        pass\n\n    def run(self, ct):\n        pass\n"


def base_seat(m, seat):
    mod, var = FILES[m]
    g = {}
    exec(open(os.path.join(ROOT, "bots", "v15", mod + ".py")).read(), g)
    return copy.deepcopy(g[var][m][CORES[m][seat]]), g[var]


def play(base, scr, m, seat, order, tag, seed=1, rates=None, keep=False):
    """Play `order` (None: the base as is) in `seat` of map m against an idle bot; return the end tuple."""
    d = os.path.join(scr, "c", tag)
    shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(base, d)
    if order is not None:
        mod, var = FILES[m]
        _, sc = base_seat(m, seat)
        sc = copy.deepcopy(sc)
        sc[m][CORES[m][seat]] = order
        open(os.path.join(d, mod + ".py"), "w").write("%s = %r\n" % (var, sc))
    idle = os.path.join(scr, "idle")
    os.makedirs(idle, exist_ok=True)
    open(os.path.join(idle, "main.py"), "w").write(IDLE)
    rep = os.path.join(scr, tag + ".replay26")
    a, b = (d, idle) if seat == "A" else (idle, d)
    p = subprocess.run([FCODE, "run", a, b, os.path.join(MAPS, m + ".map26"), "--seed", str(seed), "--tle", "10",
                        "--json", "--replay", rep], capture_output=True, text=True, timeout=3600)
    out = p.stderr + p.stdout
    tb = sum(1 for x in out.splitlines() if "Traceback" in x)
    marks = [x for x in out.splitlines() if x.startswith("race")][:12]
    dd = decode.decode(rep, with_entities=True)
    x = dd["rounds"][-1][seat]
    res = (x["titanium_collected"], x["kinds"].get("harvester", 0), x["titanium"])
    r = {"map": m, "seat": seat, "cand": tag, "res": res, "tb": tb, "tle": dd["result"].get("tle_turns"),
         "marks": marks}
    if rates:
        col = [rr[seat]["titanium_collected"] for rr in dd["rounds"]]
        r["col"] = {i: col[i] for i in range(rates[0], rates[1] + 1)}
        r["sat"] = next((i for i in range(len(col)) if all(col[j] - col[j - 1] >= 80 for j in range(i, len(col)))),
                        None)
    if not keep:
        os.remove(rep)
    shutil.rmtree(d, ignore_errors=True)
    return r


def main():
    base, scr, m, seat, names = sys.argv[1:6]
    seed = int(sys.argv[sys.argv.index("--seed") + 1]) if "--seed" in sys.argv else 1
    rates = None
    if "--rates" in sys.argv:
        i = sys.argv.index("--rates")
        rates = (int(sys.argv[i + 1]), int(sys.argv[i + 2]))
    import cands
    for n in names.split("/"):
        order, note = cands.make(m, seat, n)
        r = play(base, scr, m, seat, order, "%s_%s_%s" % (m, seat, n), seed, rates, keep="--keep" in sys.argv)
        r["note"] = note
        print(json.dumps(r), flush=True)


if __name__ == "__main__":
    main()
