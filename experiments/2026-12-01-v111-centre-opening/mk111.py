"""v111 arms (docs/build-v111-centre-opening-2026-12-01.md): a copy of an upload folder (BASE) whose race_sched_v111.py
holds one map's race entry (both seats; a seat the arm does not change keeps the current entry of bots/v15 race_sched) and
whose mapcfg.py gets the arm's MAPCFG lines.
Seat orders come from extract_sched.py outputs (EXT/<game8>_<team>.json, experiments/2026-11-29-v61-race), folded with
make_data.seat_of, point-mirrored when the copied team sat on the other seat, cut at the cap.
  python3 -I mk111.py EXT BASEDIR OUTROOT ARM ...      (OUTROOT/ARM is (re)made)
  python3 -I mk111.py EXT --write ARM                  (write bots/v15/race_sched_v111.py and append the MAPCFG lines)
Seat spec: (game8, team, our core, keep builders (copied order's k, in order), free builders (copied k: spawned, normal
play from birth), econ only (drop spike / mine / launcher / barrier / sentinel / gunner builds and destroys), cap,
extra seat race settings, both = one step and one build per round as the copied team)."""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-29-v61-race"))
from make_data import seat_of  # noqa: E402
import json  # noqa: E402

FLIP = {"north": "south", "south": "north", "east": "west", "west": "east", "northeast": "southwest",
        "southwest": "northeast", "northwest": "southeast", "southeast": "northwest", None: None, "": ""}
ECON = ("harvester", "conveyor", "splitter")
MAPN = {"hallands": 30, "heimaey": None, "fano": 15}   # point mirror p -> N - p (None: not point symmetric)

# Clankers' hallands seat-B opening (server 89cd9dda g4: r50 160 / r100 570 / r200 1,910 Ti collected; r60 conn 3)
CLKB = "89cd9dda"
A_, B_ = (1, 1), (28, 28)


def S(game, team, core, keep, free=(), econ=True, cap=60, race=None, both=True):
    return dict(game=game, team=team, core=core, keep=keep, free=free, econ=econ, cap=cap, race=race or {}, both=both)


ARMS = {
    # hallands seat A = Clankers B order mirrored; seat B = Clankers B order
    "HA60": ("hallands", {A_: S(CLKB, "B", A_, (0, 2, 3), (1,))}, {}),
    "HA100": ("hallands", {A_: S(CLKB, "B", A_, (0, 2, 3), (1,), cap=100)}, {}),
    "HA60x": ("hallands", {A_: S(CLKB, "B", A_, (0, 2, 3))}, {}),
    "HB60": ("hallands", {B_: S(CLKB, "B", B_, (0, 2, 3), (1,))}, {}),
    "HB100": ("hallands", {B_: S(CLKB, "B", B_, (0, 2, 3), (1,), cap=100)}, {}),
    "HB60x": ("hallands", {B_: S(CLKB, "B", B_, (0, 2, 3))}, {}),
    # HA60 lost RUSHT s1 on Ti (the order ran to r46, normal play then lost the lines): shorter orders
    "HA30": ("hallands", {A_: S(CLKB, "B", A_, (0, 2, 3), (1,), cap=30)}, {}),
    "HA40": ("hallands", {A_: S(CLKB, "B", A_, (0, 2, 3), (1,), cap=40)}, {}),
    "HB30": ("hallands", {B_: S(CLKB, "B", B_, (0, 2, 3), (1,), cap=30)}, {}),
    "HB40": ("hallands", {B_: S(CLKB, "B", B_, (0, 2, 3), (1,), cap=40)}, {}),
    # the free builder (normal play from birth) stood on the order's tiles ((26,18) r17, b0 stuck): no fourth builder
    "HA40x": ("hallands", {A_: S(CLKB, "B", A_, (0, 2, 3), cap=40)}, {}),
    "HB40x": ("hallands", {B_: S(CLKB, "B", B_, (0, 2, 3), cap=40)}, {}),
}
# both seats in one entry (the --write form when both seats pass)
ARMS["HAB"] = ("hallands", {A_: ARMS["HA40x"][1][A_], B_: ARMS["HB60x"][1][B_]}, {})
# fano (not a race map before v111): Clankers' own-seat openings, raider b0 out (econ builders b1-b3);
# seat A 2f87da7b g3 (r50 230 / r100 850), seat B 8ee99da6 g5 (r50 270 / r100 980); the map gets race.sched + adopt
FA_, FB_ = (3, 3), (11, 11)
FCFG = {"race.sched": "fano", "race.adopt": True}
for _cap in (40, 60):
    ARMS["FA%dx" % _cap] = ("fano", {FA_: S("2f87da7b", "A", FA_, (1, 2, 3), cap=_cap)}, FCFG)
    ARMS["FB%dx" % _cap] = ("fano", {FB_: S("8ee99da6g5", "B", FB_, (1, 2, 3), cap=_cap)}, FCFG)
    ARMS["FA%df" % _cap] = ("fano", {FA_: S("2f87da7b", "A", FA_, (1, 2, 3), (0,), cap=_cap)}, FCFG)
    ARMS["FB%df" % _cap] = ("fano", {FB_: S("8ee99da6g5", "B", FB_, (1, 2, 3), (0,), cap=_cap)}, FCFG)


def seat_entry(ext, mp, spec):
    d = json.load(open(os.path.join(ext, "%s_%s.json" % (spec["game"], spec["team"]))))
    s = seat_of(d)
    core = tuple(d["core"])
    N = MAPN[mp]
    mirror = core != spec["core"]
    if mirror:
        assert N is not None and (N - core[0] - 1, N - core[1] - 1) == spec["core"], (core, spec["core"])

    def mop(a):
        if not mirror:
            return a
        if a[0] in ("m", "d"):
            return (a[0], a[1], N - a[2], N - a[3])
        if a[0] == "b":
            return ("b", a[1], a[2], N - a[3], N - a[4], FLIP[a[5]])
        if a[0] in ("p", "q"):
            return (a[0], a[1], a[2], N - a[3], N - a[4]) + tuple(a[5:])
        raise ValueError(a)
    cap = spec["cap"]
    order = list(spec["keep"]) + [k for k in spec["free"] if k not in spec["keep"]]
    order.sort(key=lambda k: s["spawns"][k][0])          # spawn order of the copied team
    spawns, deaths, ops, free = [], [], {}, []
    for nk, k in enumerate(order):
        r, x, y = s["spawns"][k]
        spawns.append((r, N - x, N - y) if mirror else (r, x, y))
        dr = s["deaths"][k]
        deaths.append(dr if dr is not None and dr <= cap else None)
        if k in spec["free"]:
            free.append(nk)
            ops[nk] = []
            continue
        o = []
        for a in s["ops"].get(k, []):
            if a[1] > cap:
                continue
            if spec["econ"] and ((a[0] == "b" and a[2] not in ECON) or a[0] == "d"):
                continue
            o.append(mop(tuple(a)))
        last = max([i for i, a in enumerate(o) if a[0] != "m"], default=-1)   # no walk after the last build
        ops[nk] = o[:last + 1]
    race = dict(spec["race"], sched_cap=cap)
    e = {"src": "v111 %s %s seat %s%s, builders %s free %s, %s, cap %d" % (
        s["src"][:8], d.get("team"), d.get("team"), " point mirror" if mirror else "", list(spec["keep"]),
        list(spec["free"]), "econ only" if spec["econ"] else "all ops", cap),
        "team": s["team"], "final": s["final"], "spawns": spawns, "deaths": deaths, "ops": ops, "race": race}
    if free:
        e["free"] = tuple(free)
    if spec["both"]:
        e["both"] = True
    return e


def entry(ext, arm):
    mp, seats, _ = ARMS[arm]
    sys.path.insert(0, os.path.join(ROOT, "bots", "v15"))
    import race_sched  # noqa: E402
    cur = dict(race_sched.SCHEDS.get(mp) or {})   # a map not yet in SCHEDS: only the arm's seats (no OPENS copy)
    for core, spec in seats.items():
        cur[core] = seat_entry(ext, mp, spec)
    return mp, cur


def text(ext, arm):
    mp, e = entry(ext, arm)
    cfg = ARMS[arm][2]
    t = "\n# v111 arm %s (experiments/2026-12-01-v111-centre-opening/mk111.py)\nSCHEDS_V111[%r] = %r\n" % (arm, mp, e)
    c = ("\n# v111 arm %s (experiments/2026-12-01-v111-centre-opening/mk111.py)\nMAPCFG[%r] = dict(MAPCFG.get(%r, {}), **%r)\n"
         % (arm, mp, mp, cfg)) if cfg else ""
    return t, c


def main():
    ext = sys.argv[1]
    if sys.argv[2] == "--write":
        for arm in sys.argv[3:]:
            t, c = text(ext, arm)
            with open(os.path.join(ROOT, "bots", "v15", "race_sched_v111.py"), "a") as f:
                f.write(t)
            if c:
                with open(os.path.join(ROOT, "bots", "v15", "mapcfg.py"), "a") as f:
                    f.write(c)
        return
    base, up = sys.argv[2:4]
    for arm in sys.argv[4:]:
        dst = os.path.join(up, arm)
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(base, dst)
        t, c = text(ext, arm)
        with open(os.path.join(dst, "race_sched_v111.py"), "a") as f:
            f.write(t)
        if c:
            with open(os.path.join(dst, "mapcfg.py"), "a") as f:
                f.write(c)
        print(dst)


if __name__ == "__main__":
    main()
