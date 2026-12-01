"""v113 candidates: make(map, seat, name) -> (order or None for the base, note). Seat B is the point mirror of seat A's
candidate (the active inari / varanger orders are point mirrors of each other: race_sched_v100t / v100u).

A name is parts joined by "+"; each part is a key of SPECS (a list of edits) or one edit:
  r<k>@<round>:<x>,<y>;<x>,<y>...[:end|:back<round>|:keep]
      builder k drops its ops from <round> on and builds those tiles in that order (the build ops are taken from
      whichever builder had them; kind and direction as in the base), walking by plan.plan; then dies after its last op
      (end, the default), or walks back and plays its old ops from <round2> (back<round2>), or keeps its old death (keep)
  x@<round>:<sx>,<sy>:<tiles>   a new builder spawned on (sx, sy) at <round> builds the tiles, then dies"""
import ev113
import plan as P

# seat B = the mirror of seat A: inari / varanger point mirrors (x, y) -> (nx - x, ny - y); oresund a left-right mirror
# (x, y) -> (29 - x, y) (its two seat orders are TF's from two games and match that mirror; checked by same_as_base)
MIRROR = {"inari": (43, 23), "varanger": (35, 35), "oresund": (29, None)}
FLIP = {"north": "south", "south": "north", "east": "west", "west": "east", None: None}
FLIPX = {"north": "north", "south": "south", "east": "west", "west": "east", None: None}


def mirror_tile(m, x, y):
    nx, ny = MIRROR[m]
    return (nx - x, y) if ny is None else (nx - x, ny - y)


def mirror_seat(seat, m):        # = experiments/2026-12-01-v100t-tf-seatb/ev100t.py mirror_seat (+ the x-only mirror)
    fl = FLIPX if MIRROR[m][1] is None else FLIP

    def op(o):
        o = tuple(o)
        if o[0] in ("m", "d"):
            return (o[0], o[1]) + mirror_tile(m, o[2], o[3])
        if o[0] == "b":
            return ("b", o[1], o[2]) + mirror_tile(m, o[3], o[4]) + (fl[o[5]],)
        return (o[0], o[1], o[2]) + mirror_tile(m, o[3], o[4]) + tuple(o[5:])
    s = dict(seat)
    s["ops"] = {k: [op(o) for o in v] for k, v in seat["ops"].items()}
    s["spawns"] = [(r,) + mirror_tile(m, x, y) for r, x, y in seat["spawns"]]
    s["src"] = seat["src"] + " (mirror)"
    return s


def same_as_base(m):
    """True when seat B's active order is the mirror of seat A's (then a seat-A candidate's mirror is the seat-B one)."""
    a, _ = ev113.base_seat(m, "A")
    b, _ = ev113.base_seat(m, "B")
    ma = mirror_seat(a, m)
    return (ma["spawns"] == b["spawns"] and ma["deaths"] == b["deaths"]
            and {k: list(v) for k, v in ma["ops"].items()} == {k: list(v) for k, v in b["ops"].items()})


def _tiles(txt):
    return [tuple(int(v) for v in t.split(",")) for t in txt.split(";")] if txt else []


def dist_table(m):
    import json, os
    d = json.load(open(os.path.join(ev113.HERE, "res", "dist_%s.json" % m)))
    belts = {(x, y): (kind, dr) for x, y, kind, dr, dd in d["belts"]}
    dist = {(x, y): dd for x, y, kind, dr, dd in d["belts"]}
    return belts, dist


def edit(s, m, core, spec):
    if spec.startswith("pb"):    # pb<k>@<round>[:margin] pass-by destroys of dead belts (plan.passby)
        head, rest = spec[2:].split("@")
        f = rest.split(":")
        belts, dist = dist_table(m)
        s, added = P.passby(s, int(head), int(f[0]), belts, dist, margin=int(f[1]) if len(f) > 1 else 1)
        s.setdefault("notes", []).append("b%s pass-by destroys %s" % (head, added))
        return s
    if spec.startswith("n@"):    # n@<round>:<sx>,<sy>:<x>,<y>;... a new builder, NEW harvesters on those tiles
        f = spec[2:].split(":")
        sx, sy = (int(v) for v in f[1].split(","))
        tg = [("harvester", x, y, None) for x, y in _tiles(f[2])]
        s, _ = P.add_builder_new(s, m, core, (int(f[0]), sx, sy), tg)
        return s
    if spec.startswith("x@"):
        f = spec[2:].split(":")
        sx, sy = (int(v) for v in f[1].split(","))
        s, _ = P.add_builder(s, m, core, (int(f[0]), sx, sy), _tiles(f[2]))
        return s
    head, rest = spec.split("@")
    k = int(head[1:])
    f = rest.split(":")
    r_from = int(f[0])
    tiles = _tiles(f[1])
    tail = f[2] if len(f) > 2 else "end"
    if tail == "end":
        return P.replan(s, m, core, k, r_from, tiles, death="end")
    if tail.startswith("back"):
        return P.replan(s, m, core, k, r_from, tiles, back=int(tail[4:]))
    if tail == "keep":
        return P.replan(s, m, core, k, r_from, tiles)
    raise ValueError(spec)


SPECS = {
    # inari north: b0 lays (1,2) and the column top first (no row-1 tiles), b3 adds (4,1),(3,1) after its last
    # harvester, b1 lays the core end from (0,7)
    "vn1": ["r0@79:1,2;0,2;0,3;0,4;0,5;0,6", "r3@90:4,1;3,1", "r1@85:0,8;0,7;0,9;0,10;1,11;0,11"],
    "vn1b": ["r1@85:0,8;0,7;0,9;0,10;1,11;0,11"],
    "vn1c": ["r0@79:1,2;0,2;0,3;0,4;0,5;0,6", "r3@90:4,1;3,1"],
    # north: b0 keeps its row-1 tiles and lays (1,2)..(0,4); b1 lays (0,5)..(0,8) from (0,7); a new builder from (1,10)
    # lays the core end
    "vn2": ["r0@82:1,2;0,2;0,3;0,4", "r1@85:0,6;0,8;0,7;0,5", "x@88:1,10:0,10;1,11;0,9;0,11"],
    "vn2b": ["r0@82:1,2;0,2;0,3;0,4", "r1@85:0,6;0,8;0,7;0,5;0,9;0,10;1,11;0,11"],
    # south: a new builder from (1,13) lays (0,16),(0,15),(0,13),(0,12); b4 lays (0,18),(0,14), then its old walk
    "vs2": ["x@84:1,13:0,16;0,15;0,13;0,12", "r4@85:0,18;0,14:back99"],
    "vs2b": ["x@80:1,13:0,16;0,15;0,13;0,12", "r4@85:0,18;0,14:back99"],
    # south, b4 alone (Ti-neutral): after (0,20) r79 it lays the column toward the core ahead of the front
    "vs3": ["r4@80:0,18;1,21;0,21;0,16;0,15;0,14;0,13;0,12:back99"],
    "vs3b": ["r4@80:1,21;0,21;0,18;0,16;0,15;0,14;0,13;0,12:back99"],
    "vs3c": ["r4@70:0,13;0,14;0,15;0,16;0,17;0,18;0,19;0,20;1,21;0,21;0,12:back99"],
    # inari stored: best of search.py (seed 1, 16 games): b0 stops after (0,4) and dies r90; b1 from r80 lays (0,5)..(1,11)
    "in4": ["r0@82:1,2;0,2;0,3;0,4", "r1@80:0,5;0,6;0,7;0,8;0,9;0,10;0,11;1,11"],
    # oresund: b1 lays (6,11) beside its walk (r16-17); b2 dies after (6,12) instead of r23
    "or1": ["r1@16:6,11:back17", "r2@22:"],
    # oresund: b1 lays the west column (2,14)..(2,10) straight after (1,15) (done r34, not r40), then its old ops
    "or2": ["r1@26:2,14;2,13;2,12;2,11;2,10:back41"],
    # b2 lays (1,21),(0,21) right after (2,21); b4 the rest toward the core
    "vs4": ["r2@78:1,21;0,21;5,22;5,21;6,22;4,22;6,21;7,22;7,21", "r4@80:0,18;0,16;0,15;0,14;0,13;0,12:back99"],
}


def order(m, seat, name):
    core = ev113.CORES[m]["A"]
    base, _ = ev113.base_seat(m, "A")
    s = base
    for part in name.split("+"):
        for sp in SPECS.get(part, [part]):
            s = edit(s, m, core, sp)
    left = s.pop("pool", {})
    if left:
        raise ValueError("builds dropped and not given to any builder: %s" % sorted(left))
    nb = sum(1 for ops in base["ops"].values() for o in ops if o[0] == "b")
    na = sum(1 for ops in s["ops"].values() for o in ops if o[0] == "b") - s.pop("new_builds", 0)
    if na != nb:
        raise ValueError("build count %d != base %d" % (na, nb))
    s["src"] = "v113 " + name + " on " + base["src"]
    notes = s.pop("notes", [])
    return (s if seat == "A" else mirror_seat(s, m)), notes


def make(m, seat, name):
    if name == "base":
        return None, "base"
    s, notes = order(m, seat, name)
    return s, "; ".join([name] + notes)
