"""v78 variant folders: a copy of SRC (an mkup.py folder of bots/v15) with race_sched_v78.py holding the senja seat orders
of a variant and MAPCFG lines appended to mapcfg.py. With --write, writes bots/v15/race_sched_v78.py for one variant.
  python3 -I experiments/2026-11-30-v78-cells/mk78.py DATADIR SRC UPDIR NAME ...      (variants: V below)
  python3 -I experiments/2026-11-30-v78-cells/mk78.py DATADIR --write NAME
DATADIR holds ext78.py outputs (senja_<game>_<team>_data.py). Seat orders:
  TF-A = TF's seat-A order of ce248a17_g1 (collected 20,130; TF core (18,3) = our seat-A core)
  TF-B = TF's seat-B order of b74c29ed_g7 (17,760; core (18,21))
  mir(X) = X mirrored y -> 25 - y (senja is y-mirror symmetric: showmap.py ymir 0)
  eco(X) = X with only the economy builders' ops (TF-A: b0 b1 b3 b6 conveyors / harvesters; b2 its y12 gap seal to r17);
           the other builders get no ops and no death round, so with sched_fallback "end" + hold they play as normal
           builders from birth."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
H = 25
MAP = "senja"
FLIP = {"north": "south", "south": "north", "northeast": "southeast", "southeast": "northeast", "northwest": "southwest",
        "southwest": "northwest", "east": "east", "west": "west", None: None, "": ""}


def load(datadir, g, team):
    d = {}
    exec(open(os.path.join(datadir, "%s_%s_%s_data.py" % (MAP, g, team))).read(), d)
    (core, seat), = d["SCHEDS"][MAP].items()
    return core, seat


def mir_op(a):
    if a[0] in ("m", "d"):
        return (a[0], a[1], a[2], H - a[3])
    if a[0] == "b":
        return ("b", a[1], a[2], a[3], H - a[4], FLIP[a[5]])
    if a[0] in ("p",):
        return ("p", a[1], a[2], a[3], H - a[4])
    if a[0] == "q":
        return ("q", a[1], a[2], a[3], H - a[4], a[5])
    raise ValueError(a)


def mir(core, seat):
    s = dict(seat)
    s["spawns"] = [(r, x, H - y) for r, x, y in seat["spawns"]]
    s["ops"] = {b: [mir_op(a) for a in ops] for b, ops in seat["ops"].items()}
    s["src"] = seat["src"] + " mirrored y"
    return (core[0], H - core[1] - 1), s


def eco(seat, keep, trunc, kill=True):
    s = dict(seat)
    ops, deaths = {}, list(seat["deaths"])
    for b, o in seat["ops"].items():
        if b in keep:
            ops[b] = list(o)
        elif b in trunc:
            ops[b] = [a for a in o if a[1] <= trunc[b]]
            deaths[b] = None
        else:
            ops[b] = []
            deaths[b] = None
    if not kill:
        deaths = [None] * len(deaths)
    s["ops"], s["deaths"] = ops, deaths
    s["src"] = seat["src"] + " eco"
    return s


def mod(seat, mods):
    """mods: 'e<k>' = builder k gets no ops and no death (a normal builder from birth: done_end with hold + "end");
    't<k>' = builder k keeps its ops to r17 (the y12 / y13 gap seal) and then plays as a normal builder."""
    s = dict(seat)
    ops, deaths = dict(seat["ops"]), list(seat["deaths"])
    for m in mods:
        k = int(m[1:])
        ops[k] = [] if m[0] == "e" else [a for a in ops[k] if a[1] <= 17]
        deaths[k] = None
    s["ops"], s["deaths"] = ops, deaths
    s["src"] = seat["src"] + (" " + ",".join(mods) if mods else "")
    return s


def seats(datadir, which):
    ca, A = load(datadir, "ce248a17_g1", "A")
    cb, B = load(datadir, "b74c29ed_g7", "B")
    assert ca == (18, 3) and cb == (18, 21), (ca, cb)
    base = {"tfA": A, "tfB": B, "ecoA": eco(A, (0, 1, 3, 6), {2: 17}),
            "ecoAk": eco(A, (0, 1, 3, 6), {2: 17}, kill=False)}
    out = {}
    for seat, spec in zip(("A", "B"), which):
        if spec is None:
            continue
        parts = spec.split("-")
        name, mods = parts[0], parts[1:]
        mirror = name.startswith("mir:")
        x = mod(base[name.replace("mir:", "")], mods)
        if seat == "A":
            out[(18, 3)] = x
        else:
            out[(18, 21)] = mir((18, 3), x)[1] if mirror else x
    return {"senja": out}


BASECFG = '"race.sched": "senja", "race.sched_fallback": "end", "race.sched_hold": %d, "race.adopt": True'
V = {
    # name: (seat A spec, seat B spec, hold)
    "F100": ("tfA", "mir:tfA", 100), "F250": ("tfA", "mir:tfA", 250), "F1000": ("tfA", "mir:tfA", 1000),
    "E100": ("ecoA", "mir:ecoA", 100), "E250": ("ecoA", "mir:ecoA", 250), "E1000": ("ecoA", "mir:ecoA", 1000),
    "Ek250": ("ecoAk", "mir:ecoAk", 250),
    "B250": (None, "tfB", 250),
    # seat B: TF's thrown builders land on (18,15) (entries.py: 10 of 14 entries vs the old puppet); land.mines there by
    # builder 4 (its launcher order emptied: it plays as a normal builder from birth)
    "G1": ("tfA", "mir:tfA-e4", 250, "LB"), "G2": ("tfA", "mir:tfA-e4-t2", 250, "LB"),
    "G3": ("tfA", "mir:tfA-e4-e2", 250, "LB2"), "G4": ("tfA-e4", "mir:tfA-e4", 250, "LB"),
}
# ident (race_sched.ident_of): builder 2 must see an enemy barrier by r24 (TF's senja gap seal, r14-17) or the team plays
# as V75 from r23 (a mirror / RUSHT / CUTT opponent: G1 lost those games by not attacking)
V.update({"I1": V["G1"] + ("ID",), "I2": V["F250"] + ("ID",), "I3": ("tfA", "mir:tfA-e4", 250, "LB", "ID20"), "I4": ("tfA", "mir:tfA-e4", 250, "LB", "ID16")})
IDENT = {"ID": (24, 2, "barrier"), "ID20": (20, 2, "barrier"), "ID16": (16, 2, "barrier")}
LM = {
    "LB": 'MAPCFG["senja"]["land.mines"] = (1000, MAPCFG["senja"]["land.mines"][1], ((18, 21), ((18, 15), (18, 14), (19, 15), '
          '(17, 14), (20, 15), (20, 14)), {"n": 4}))',
    "LB2": 'MAPCFG["senja"]["land.mines"] = (1000, MAPCFG["senja"]["land.mines"][1], ((18, 21), ((18, 15), (18, 14), (19, 15), '
           '(17, 14), (20, 15), (20, 14)), {"n": 2}))',
}


def with_ident(sc, n):
    ids = [IDENT[k] for k in V[n][3:] if k in IDENT]
    if ids:
        for core, seat in sc["senja"].items():
            seat["race"] = {"ident": ids[0]}
    return sc


def write_mod(path, sc, name):
    with open(path, "w") as f:
        f.write('"""v78 (docs/build-v78-cells-2026-11-30.md): observed orders for single seats of contested maps, merged '
                'into\nrace_sched.SCHEDS (key: our core position). Generated by experiments/2026-11-30-v78-cells/mk78.py '
                '(variant %s);\ndo not edit by hand.\n' % name)
        for m, d in sc.items():
            for core, s in d.items():
                f.write("  %s core %s: %s, TF collected %s\n" % (m, core, s["src"], s.get("final")))
        f.write('"""\nSCHEDS_V78 = %r\n' % (sc,))


def main():
    datadir = sys.argv[1]
    if sys.argv[2] == "--write":
        a, b, hold = V[sys.argv[3]][:3]
        write_mod(os.path.join(ROOT, "bots", "v15", "race_sched_v78.py"), with_ident(seats(datadir, (a, b)), sys.argv[3]),
                  sys.argv[3])
        return
    import shutil
    src, up = sys.argv[2:4]
    for n in sys.argv[4:]:
        a, b, hold = V[n][:3]
        extra = [LM[k] for k in V[n][3:] if k in LM]
        dst = os.path.join(up, n)
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(src, dst)
        write_mod(os.path.join(dst, "race_sched_v78.py"), with_ident(seats(datadir, (a, b)), n), n)
        with open(os.path.join(dst, "mapcfg.py"), "a") as f:
            f.write('\n# variant %s (experiments/2026-11-30-v78-cells/mk78.py)\nMAPCFG["senja"] = dict(MAPCFG["senja"], **{%s})\n'
                    % (n, BASECFG % hold))
            for line in extra:
                f.write(line + "\n")
        print(dst)


main()
