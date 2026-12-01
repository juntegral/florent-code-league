"""gotland seat orders from TF's new order (docs/build-v77-new-tf-2026-11-30.md). TF's seat-B order (core (32,32), the
puppet tf_gotland_A game) collects 44,810, its seat-A order (core (2,2), tf_gotland_B) 44,540; the map is point
symmetric (checked here), so seat A takes the point mirror of the seat-B order. Variants:
  plain  both seats = TF seat-B order (seat A mirrored)
  q      as plain, with builder 0's pulse ranges folded into one budgeted pulse ("q", first r0, last r1, x, y, KEEP)
  python3 -I mkgot.py TF_B_DATA.py OUT_DIR [KEEP ...]   -> OUT_DIR/got_plain.py, OUT_DIR/got_q<KEEP>.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT + "/tools/mapgen")
sys.path.insert(0, ROOT + "/tools")
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-29-v62-race-opt"))
import mapcodec  # noqa: E402
from mapid_build import board  # noqa: E402
from evalsched import load_scheds, write_data  # noqa: E402

w, h, rows, _ = board(mapcodec.read("/home/user/florent-code-league/maps/gotland.map26"))
N = w - 1
assert w == h
asym = sum(1 for y in range(h) for x in range(w) if rows[y][x] != rows[N - y][N - x])
print("gotland %dx%d, tiles not point-symmetric: %d" % (w, h, asym))
FLIP = {"north": "south", "south": "north", "east": "west", "west": "east", "northeast": "southwest",
        "southwest": "northeast", "northwest": "southeast", "southeast": "northwest", None: None, "": ""}


def mir(op):
    if op[0] == "m":
        return ("m", op[1], N - op[2], N - op[3])
    if op[0] == "d":
        return ("d", op[1], N - op[2], N - op[3])
    if op[0] in ("p", "q"):
        return (op[0], op[1], op[2], N - op[3], N - op[4]) + tuple(op[5:])
    return ("b", op[1], op[2], N - op[3], N - op[4], FLIP[op[5]])


src, out = sys.argv[1:3]
keeps = [int(k) for k in sys.argv[3:]]
b = load_scheds(src)["gotland"][(32, 32)]
a = dict(b, spawns=[(r, N - x, N - y) for r, x, y in b["spawns"]], deaths=list(b["deaths"]),
         ops={k: [mir(op) for op in ops] for k, ops in b["ops"].items()})
os.makedirs(out, exist_ok=True)
write_data(os.path.join(out, "got_plain.py"), {"gotland": {(32, 32): b, (2, 2): a}}, "v77 gotland: TF seat-B order, seat A mirrored")


def fold_q(seat, keep):
    s = dict(seat, ops={k: list(v) for k, v in seat["ops"].items()})
    for k, ops in s["ops"].items():
        ps = [op for op in ops if op[0] == "p"]
        if len(ps) > 1:
            rest = [op for op in ops if op[0] != "p"]
            s["ops"][k] = rest + [("q", ps[0][1], ps[-1][2], ps[0][3], ps[0][4], keep)]
            print("builder %d: %d pulse ranges r%d-%d -> q keep %d" % (k, len(ps), ps[0][1], ps[-1][2], keep))
    return s


for keep in keeps:
    write_data(os.path.join(out, "got_q%d.py" % keep), {"gotland": {(32, 32): fold_q(b, keep), (2, 2): fold_q(a, keep)}},
               "v77 gotland: q pulse keep %d" % keep)


def last_op(ops):
    return max([op[2] if op[0] in ("p", "q") else op[1] for op in ops], default=0)


def deaths(seat, which):
    """Builders in `which` die the round after their last op (race.die_now: in that round's turn when equal)."""
    s = dict(seat, deaths=list(seat["deaths"]))
    for k in which:
        s["deaths"][k] = last_op(seat["ops"][k]) + 1
    return s


idle = [k for k, d in enumerate(b["deaths"]) if d is not None and d > last_op(b["ops"][k]) + 1]
print("idle-then-die builders (TF): %s, last ops %s, deaths %s" % (idle, [last_op(b["ops"][k]) for k in idle],
                                                                [b["deaths"][k] for k in idle]))
for nm, which in (("d1", [4]), ("d2", idle)):
    write_data(os.path.join(out, "got_%s.py" % nm), {"gotland": {(32, 32): deaths(b, which), (2, 2): deaths(a, which)}},
               "v77 gotland: TF seat-B order, builders %s die after their last op" % which)


def late_q(seat, r_from, keep):
    """The pulse ranges that start at or after r_from fold into one budgeted pulse (pulse whenever the stock pays)."""
    s = dict(seat, ops={k: list(v) for k, v in seat["ops"].items()})
    for k, ops in s["ops"].items():
        late = [op for op in ops if op[0] == "p" and op[1] >= r_from]
        if late:
            s["ops"][k] = [op for op in ops if not (op[0] == "p" and op[1] >= r_from)] + \
                [("q", late[0][1], late[-1][2], late[0][3], late[0][4], keep)]
    return s


# d3: d2 and builder 3 (the seal builder, alive in TF's order; with race.sched_fallback "end" its order end at r399
# would end every race unit, the pulser too) dies after its last op
write_data(os.path.join(out, "got_d3q400_50.py"),
           {"gotland": {(32, 32): late_q(deaths(b, idle + [3]), 400, 50), (2, 2): late_q(deaths(a, idle + [3]), 400, 50)}},
           "v77 gotland: d2 + builder 3 dies after r399 + pulses from r400 as one budgeted pulse keep 50")
for rf in (400, 200):
    for keep in (0, 50):
        write_data(os.path.join(out, "got_d2q%d_%d.py" % (rf, keep)),
                   {"gotland": {(32, 32): late_q(deaths(b, idle), rf, keep), (2, 2): late_q(deaths(a, idle), rf, keep)}},
                   "v77 gotland: d2 + pulses from r%d as one budgeted pulse keep %d" % (rf, keep))
