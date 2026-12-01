"""v78 one-seat opening variants on a point-symmetric map (generalises mkal.py): a copy of SRC whose race_sched_v78.py also
holds MAP: our seat (core OURS) = the point mirror of TEAM's order in GAME (ext78.py data, the other seat), with its own race
settings (seat["race"], race_sched.rp); the other seat keeps its race_open_data.OPENS opening (copied in, since SCHEDS
replaces OPENS for the whole map) or nothing.
  python3 -I experiments/2026-11-30-v78-cells/mkopen.py DATADIR SRC UPDIR NAME ...
  python3 -I experiments/2026-11-30-v78-cells/mkopen.py DATADIR --write NAME"""
import os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
FLIP = {"north": "south", "south": "north", "east": "west", "west": "east", "northeast": "southwest",
        "southwest": "northeast", "northwest": "southeast", "southeast": "northwest", None: None, "": ""}
# name: (map, N = width - 1, game, team, our core, other core, race settings)
V = {
    "H1": ("hallands", 30, "f6a1591d_g4", "A", (28, 28), (1, 1), {"sched_cap": 14}),
    "H2": ("hallands", 30, "f6a1591d_g4", "A", (28, 28), (1, 1), {"sched_cap": 30}),
    "H3": ("hallands", 30, "f6a1591d_g4", "A", (28, 28), (1, 1), {"sched_cap": 60}),
}


def entry(datadir, n):
    m, N, g, team, ours, other, race = V[n]
    d = {}
    exec(open(os.path.join(datadir, "%s_%s_%s_data.py" % (m, g, team))).read(), d)
    (core, s), = d["SCHEDS"][m].items()
    assert (N - core[0] - 1, N - core[1] - 1) == ours, (core, ours)

    def mop(a):
        if a[0] in ("m", "d"):
            return (a[0], a[1], N - a[2], N - a[3])
        if a[0] == "b":
            return ("b", a[1], a[2], N - a[3], N - a[4], FLIP[a[5]])
        if a[0] == "p":
            return ("p", a[1], a[2], N - a[3], N - a[4])
        raise ValueError(a)
    s = dict(s)
    s["spawns"] = [(r, N - x, N - y) for r, x, y in s["spawns"]]
    cap = race.get("sched_cap") or 10 ** 9   # ops after the cap never run (every race unit drops at cap + 1)
    s["ops"] = {b: [mop(a) for a in o if a[1] <= cap] for b, o in s["ops"].items()}
    s["src"] = s["src"] + " %s seat %s, point mirror" % ("TF" if team else "", team)
    s["race"] = race
    sys.path.insert(0, os.path.join(ROOT, "bots", "v15"))
    from race_open_data import OPENS
    out = {ours: s}
    if other in OPENS.get(m, {}):
        out[other] = OPENS[m][other]
    return m, out


def text(datadir, n):
    m, e = entry(datadir, n)
    return ("\n# v78 %s (experiments/2026-11-30-v78-cells/mkopen.py variant %s): one seat = the other team's order, point mirror,\n"
            "# with its own race settings; the other seat keeps its race_open_data.OPENS opening.\n"
            "SCHEDS_V78[%r] = %r\n" % (m, n, m, e))


def main():
    datadir = sys.argv[1]
    if sys.argv[2] == "--write":
        with open(os.path.join(ROOT, "bots", "v15", "race_sched_v78.py"), "a") as f:
            f.write(text(datadir, sys.argv[3]))
        return
    src, up = sys.argv[2:4]
    for n in sys.argv[4:]:
        dst = os.path.join(up, n)
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(src, dst)
        with open(os.path.join(dst, "race_sched_v78.py"), "a") as f:
            f.write(text(datadir, n))
        print(dst)


main()
