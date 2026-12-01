"""v78 aland seat-A variants: a copy of SRC (a bot folder) whose race_sched_v78.py also holds aland: seat A (core (3,3)) =
the point mirror of Clankers' seat-B order (ext78.py data; aland is point symmetric, showmap.py point 0) with its own race
settings (seat["race"], race_sched.rp), seat B = its v62 opening (race_open_data.OPENS, unchanged: SCHEDS replaces OPENS
for the whole map, so seat B is copied in).
  python3 -I experiments/2026-11-30-v78-cells/mkal.py DATADIR SRC UPDIR NAME ...
  python3 -I experiments/2026-11-30-v78-cells/mkal.py DATADIR --write NAME     (appends to bots/v15/race_sched_v78.py)"""
import os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
N = 31
FLIP = {"north": "south", "south": "north", "east": "west", "west": "east", "northeast": "southwest",
        "southwest": "northeast", "northwest": "southeast", "southeast": "northwest", None: None, "": ""}


def load(datadir, g):
    d = {}
    exec(open(os.path.join(datadir, "aland_%s_B_data.py" % g)).read(), d)
    (core, seat), = d["SCHEDS"]["aland"].items()
    assert core == (27, 27)
    return seat


def mop(a):
    if a[0] in ("m", "d"):
        return (a[0], a[1], N - a[2], N - a[3])
    if a[0] == "b":
        return ("b", a[1], a[2], N - a[3], N - a[4], FLIP[a[5]])
    if a[0] == "p":
        return ("p", a[1], a[2], N - a[3], N - a[4])
    raise ValueError(a)


def seat_a(datadir, g, race, upto=None):
    s = dict(load(datadir, g))
    s["spawns"] = [(r, N - x, N - y) for r, x, y in s["spawns"]]
    s["ops"] = {b: [mop(a) for a in ops if upto is None or a[1] <= upto] for b, ops in s["ops"].items()}
    if upto is not None:
        s["deaths"] = [d if d is not None and d <= upto else None for d in s["deaths"]]
        s["spawns"] = [sp for sp in s["spawns"] if sp[0] <= upto]
        s["deaths"] = s["deaths"][:len(s["spawns"])]
        s["ops"] = {b: o for b, o in s["ops"].items() if b < len(s["spawns"])}
    s["src"] = s["src"] + " Clankers seat B, point mirror" + (" to r%d" % upto if upto else "")
    s["race"] = race
    return s


V = {
    # name: (game, seat-A race settings, ops up to round)
    "C1": ("7184a3a4_g1", {"sched_cap": 0, "sched_hold": 250, "sched_fallback": "end"}, None),
    "C2": ("d05ab0bc_g3", {"sched_cap": 0, "sched_hold": 250, "sched_fallback": "end"}, None),
    "C3": ("7184a3a4_g1", {"sched_cap": 0, "sched_hold": 1000, "sched_fallback": "end"}, None),
    "C4": ("7184a3a4_g1", {"sched_cap": 0, "sched_hold": 100, "sched_fallback": "end"}, None),
    "C5": ("d05ab0bc_g3", {"sched_cap": 0, "sched_hold": 1000, "sched_fallback": "end"}, None),
    "C6": ("7184a3a4_g1", {"sched_cap": 0, "sched_hold": 40, "sched_fallback": "end"}, None),
    "C7": ("7184a3a4_g1", {"sched_cap": 0, "sched_hold": 0, "sched_fallback": "enemy"}, None),
    "C8": ("7184a3a4_g1", {"sched_cap": 14}, 14), "C9": ("7184a3a4_g1", {"sched_cap": 30}, None),
    "C10": ("7184a3a4_g1", {"sched_cap": 60}, None),
}


def entry(datadir, n):
    sys.path.insert(0, os.path.join(ROOT, "bots", "v15"))
    from race_open_data import OPENS
    g, race, upto = V[n]
    return {(3, 3): seat_a(datadir, g, race, upto), (27, 27): OPENS["aland"][(27, 27)]}


def text(datadir, n):
    return ("\n# v78 aland (experiments/2026-11-30-v78-cells/mkal.py variant %s): seat A = Clankers' seat-B order, point mirror,\n"
            "# with its own race settings; seat B = its v62 opening (race_open_data.OPENS) as before.\n"
            "SCHEDS_V78[\"aland\"] = %r\n" % (n, entry(datadir, n)))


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
