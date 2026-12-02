"""Unit tests of bots/v16/nav.py and hop.py on small hand maps (walls, unseen tiles, mirror fill, pit, hops).
walk() keeps unseen = open; the planner (goal_field, hop.route) also reads the pit and the mirror (nav.prep).
  /home/user/florent-code-league/.venv/bin/python experiments/2026-12-02-v16/nav_test.py [BOT_DIR]
Prints one line per check and 'ALL OK' (exit 0) or the failures (exit 1)."""
import os
import sys

BOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "..",
                                                                         "bots", "v16"))
sys.path.insert(0, BOT)
import const  # noqa: E402
import hop  # noqa: E402
import nav  # noqa: E402
from mem import Mem  # noqa: E402

E_EMPTY, E_WALL, E_UNK, E_VOID = const.E_EMPTY, const.E_WALL, const.E_UNK, const.E_VOID
FAIL = []


class Ct:
    def __init__(self, W, H, pit=None):
        self.W, self.H, self.pit = W, H, pit

    def get_map_width(self):
        return self.W

    def get_map_height(self):
        return self.H

    def get_team(self):
        return 0

    def get_pit(self):
        return self.pit


def mk(rows, seen=None, pit=None, syms=None):
    """rows: strings, '.' empty, '#' wall, '~' void, '?' unseen (planned open). seen: set of (x, y) known; default all
    but '?'."""
    H, W = len(rows), len(rows[0])
    m = Mem(Ct(W, H, pit))
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            i = y * W + x
            if seen is not None and (x, y) not in seen:
                continue
            m.env[i] = {".": E_EMPTY, "#": E_WALL, "~": E_VOID, "?": E_UNK}[c]
    m.vis = [i for i in range(m.N) if m.env[i]]
    if syms is not None:
        m.syms = syms
    m.round = 1
    return m


def check(name, got, want):
    ok = got == want
    print("%-58s %s  got=%r want=%r" % (name, "ok " if ok else "FAIL", got, want))
    if not ok:
        FAIL.append(name)


def T(m, x, y):
    return y * m.W + x


# 1 a wall with one gap: walking goes round (taxicab is only the lower bound)
rows = ["..........",
        ".....#....",
        ".....#....",
        ".....#....",
        ".....#....",
        ".....#....",
        ".....#....",
        ".....#....",
        ".....#....",
        ".........."]
rows[0] = ".....#...."
m = mk(rows)
r = nav.walk(m, T(m, 2, 2), {T(m, 8, 2)})
check("1 wall with a gap at y=9: walk length", r[1], 7 + 6 + 7)
check("1 first step east or south (both shortest)", r[0] in (1, 2), True)

# 2 the same wall unseen: optimistic straight line, then corrected once seen
seen = {(x, y) for x in range(5) for y in range(10)}
m2 = mk(rows, seen=seen)
r = nav.walk(m2, T(m2, 2, 2), {T(m2, 8, 2)})
check("2 unseen wall: optimistic length (straight)", r[1], 6)
for y in range(10):
    m2.env[T(m2, 5, y)] = E_WALL if y < 9 else E_EMPTY
m2.round = 2
r = nav.walk(m2, T(m2, 2, 2), {T(m2, 8, 2)})
check("2 wall seen: replanned length", r[1], 20)

# 3 mirror fill: left half seen with a wall x=2 (y 0..8); map mirror-x, so a wall at x=7 too
rows3 = ["..#....#..",
         "..#....#..",
         "..#....#..",
         "..#....#..",
         "..#....#..",
         "..#....#..",
         "..#....#..",
         "..#....#..",
         "..#....#..",
         ".........."]
seen3 = {(x, y) for x in range(5) for y in range(10)}
m3 = mk(rows3, seen=seen3, syms=["rot", "mx", "my"])
r = nav.walk(m3, T(m3, 4, 0), {T(m3, 9, 0)})
check("3 symmetry unknown: optimistic length", r[1], 5)
m3.syms = ["mx"]
m3.round = 2
check("3 walk() keeps the plain rule (unseen = open)", nav.walk(m3, T(m3, 4, 0), {T(m3, 9, 0)})[1], 5)
D3 = nav.goal_field(m3, {T(m3, 9, 0)})
check("3 symmetry mx known: planner avoids the mirrored wall", D3.get(T(m3, 4, 0)), 3 + 9 + 2 + 9)
check("3 terrain() of an unseen mirrored wall", nav.terrain(m3, T(m3, 7, 3)), E_WALL)
check("3 mem.env not written by the fill", m3.env[T(m3, 7, 3)], E_UNK)
m3b = mk(rows3, seen=seen3, syms=["rot", "mx"])
m3b.core, m3b.ecore = (1, 9 - 1), (10 - 2 - 1, 9 - 1)
check("3 symmetry from the seen enemy core", nav.sym_of(m3b), "mx")

# 4 pit: void columns 4-5 (width 2); nobody walks over; a hop crosses
rows4 = ["....??....", "....??....", "....??....", "....??....", "....??...."]
m4 = mk(rows4, pit=("x", 4, 2))
m4.vis = [i for i in range(m4.N) if m4.env[i]]
D4 = nav.goal_field(m4, {T(m4, 8, 2)})
check("4 pit known from get_pit: planner finds no walk across", T(m4, 2, 2) in D4, False)
check("4 pit tiles in the terrain guess", nav.terrain(m4, T(m4, 4, 0)), E_VOID)
check("4 mem.env not written by the pit", m4.env[T(m4, 4, 0)], E_UNK)
res = hop.route(m4, T(m4, 3, 2), {T(m4, 8, 2)}, 100, 20)
check("4 pit width 2: route builds a launcher", res and res["act"], "build")
if res and res["act"] == "build":
    L, Tl = res["tile"], res["land"]
    check("4 landing across the pit within r^2 26 of L", (Tl % m4.W >= 6, m4.d2(L, Tl) <= 26), (True, True))
m5 = mk(["....???...", "....???...", "....???...", "....???...", "....???..."], pit=("x", 4, 3))
res = hop.route(m5, T(m5, 3, 2), {T(m5, 8, 2)}, 100, 20)
check("4 pit width 3: no route (a throw would lose the bot)", res, None)

# 5 hop over a long wall: hopping beats walking by >= GAIN; with no Ti it walks
rows6 = ["....#.........",
         "....#.........",
         "....#.........",
         "....#.........",
         "....#.........",
         "....#.........",
         "....#.........",
         "....#.........",
         "..............",
         ".............."]
m6 = mk(rows6)
st, gl = T(m6, 3, 0), T(m6, 9, 0)
walk_len = nav.walk(m6, st, {gl})[1]
res = hop.route(m6, st, {gl}, 100, 20)
check("5 long wall: walking length", walk_len, 8 + 6 + 8)
check("5 long wall: route hops", res and res["act"], "build")
check("5 hop ETA at least GAIN better", res and res["eta"] + hop.GAIN <= walk_len, True)
res0 = hop.route(m6, st, {gl}, 0, 20)
check("5 no budget: route walks", res0 and res0["act"], "move")
check("5 walking ETA equals BFS length", res0 and res0["eta"], walk_len)

# 6 open field, short trip: no hop (not worth GAIN)
m7 = mk(["." * 10 for _ in range(10)])
res = hop.route(m7, T(m7, 1, 1), {T(m7, 4, 1)}, 100, 20)
check("6 short open trip: walk", res and res["act"], "move")
res = hop.route(m7, T(m7, 0, 0), {T(m7, 9, 9)}, 100, 20)
check("6 long open trip (18): hop", res and res["act"], "build")

# 7 the arrival bound: hop_lb and eta_field
check("7 hop_lb(0)", hop.hop_lb(0), 0)
check("7 hop_lb(1) walks", hop.hop_lb(1), 1)
check("7 hop_lb(3) one hop", hop.hop_lb(3), 2)
check("7 hop_lb(6.0) one hop", hop.hop_lb(6.0), 2)
check("7 hop_lb(12) two hops", hop.hop_lb(12), 4)
ew = hop.eta_field(m6, [st])
eh = hop.eta_field(m6, [st], hops=True)
check("7 eta walk to the far side", ew.get(gl), walk_len)
check("7 eta with hops <= walk everywhere", all(eh[i] <= ew[i] for i in ew), True)
check("7 eta with hops to the far side", eh.get(gl), hop.hop_lb(6.0))
e5 = hop.eta_field(m5, [T(m5, 1, 2)], hops=True)
check("7 eta over a wide pit: unreachable", T(m5, 8, 2) in e5, False)

# 8 unseen landing tiles may be used (the launcher sees its range); a known wall never is
m8 = mk(rows6, seen={(x, y) for x in range(6) for y in range(10)})
res = hop.route(m8, st, {gl}, 100, 20)
check("8 hop over the wall with the far side unseen", res and res["act"], "build")
m9 = mk(["....#....", "....#....", "....#.##.", "....#.##.", "....#...."])
L9 = hop.best_hop(m9, T(m9, 3, 1), nav.goal_field(m9, {T(m9, 8, 0)}), None)
check("8 landing never on a known wall", L9 is not None and m9.env[L9[2]] != E_WALL, True)

# 9 sight: a landing among unseen tiles shows more; decisive tiles (the symmetries disagree on them) count twice
m10 = mk(["#........."] + ["." * 10 for _ in range(9)], seen={(x, y) for x in range(5) for y in range(10)},
         syms=["rot", "mx", "my"])
check("9 sight deep in the unseen half > at its edge",
      hop.sight_value(m10, T(m10, 8, 5)) > hop.sight_value(m10, T(m10, 4, 5)), True)
marks = hop.sight_marks(m10)
check("9 the mirror of the seen corner wall under mx is decisive", T(m10, 9, 0) in marks, True)
check("9 an unseen tile all symmetries agree on is not", T(m10, 6, 4) in marks, False)

print("ALL OK" if not FAIL else "FAILED: %s" % ", ".join(FAIL))
sys.exit(1 if FAIL else 0)
