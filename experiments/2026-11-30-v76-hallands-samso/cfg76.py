"""v76 arms: land.mines lists of the rings of my first harvesters (and the tiles beside them the attackers spiked) on
hallands / samso, per seat, in priority order. Evidence (dec_server.txt = dec76.py on our server games v>=46, losses;
dec_local_*.txt = the same on the gauntlet puppet games): Clankers / Coreflood / Merch spike tiles at Chebyshev <= 8 of my
core by r150 and the harvesters they killed (spike in the ring when it went). Seat lists use both seats' games: the other
seat's tiles through the map's half-turn (hallands (x, y) -> (30 - x, 30 - y), samso (25 - x, 25 - y)).
Tiles on walls, titanium ore and my core are dropped (landmine.py skips them too; Voltium ore is kept: Coreflood put a
spike on samso seat A's Voltium ore (9,11) at r30 before my harvester; my own mine yields to my harvester / conveyor,
builder.py own-mine yield, R-MIN-09).
  python3 -I cfg76.py NAME   -> the JSON {map: override} of arm NAME (for mkarm.py)"""
import json, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-29-map-plans"))
import mapfeat as mf  # noqa: E402

ROT = {"hallands": 30, "samso": 25}
CORE = {"hallands": {"A": (1, 1), "B": (28, 28)}, "samso": {"A": (3, 5), "B": (21, 19)}}
# my first harvesters per seat (server and local V75 games agree: dec_server.txt, dec_local_v75.txt)
HARV = {("hallands", "B"): [(21, 25), (25, 21), (25, 17), (17, 25)],
        ("hallands", "A"): [(9, 5), (5, 9), (5, 13), (13, 5)],
        ("samso", "B"): [(17, 16), (18, 16), (16, 14), (15, 15), (15, 14)],
        ("samso", "A"): [(8, 9), (7, 9), (9, 11), (10, 10), (10, 11), (10, 3), (10, 2)]}
# spike tiles first (server counts of both seats through the half-turn, then the puppet games), then the rings
PRI = {("hallands", "B"): [(20, 25), (24, 21), (26, 21), (24, 20), (26, 20), (20, 24), (24, 17), (26, 18), (24, 16),
                           (22, 25), (21, 24), (25, 22), (16, 25), (18, 25), (17, 24)],
       ("samso", "B"): [(17, 17), (18, 17), (17, 15), (18, 15), (16, 14), (15, 15), (15, 14), (19, 17), (19, 15),
                        (16, 15), (19, 16), (16, 17), (17, 14)],
       ("samso", "A"): [(8, 10), (9, 11), (10, 10), (10, 11), (9, 10), (9, 2), (9, 4), (10, 4), (8, 8), (7, 10),
                        (6, 10), (8, 11), (9, 3), (11, 4)]}
# TF's core-hitting sentinel tile vs my seat A on samso and its orthogonal neighbours (mkproxy.py SPOTS samso B (8,1))
TFSPOT = {("samso", "A"): [(8, 1), (7, 1), (9, 1), (8, 0), (8, 2)]}
# TF's walker vs my seat B on hallands (puppet tf_hallands_B = server 2c27a529, decoded build_action stand -> target):
# r40 (26,17) -> barrier on my ore (25,17), r42 (26,18) -> spike (26,19), r80 (26,24) -> spike (27,24), r85 (24,23) ->
# sentinel (24,24), r93 (28,22) -> sentinel (28,23), r106 (30,26) -> sentinel (29,26): stand tiles first, then targets.
# Laid after the first six ring tiles (the Clankers / Coreflood spikes come r40-48).
TFMID = {("hallands", "B"): [(26, 18), (26, 24), (24, 23), (28, 22), (30, 26), (26, 19), (27, 24), (24, 24), (28, 23),
                             (29, 26), (26, 17)]}


LINES = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ourlines.json")))
FREE_LINES = 0      # set by arm names with "f" (min count of base games that used the tile)


def rot(m, t):
    return (ROT[m] - t[0], ROT[m] - t[1])


def ring_list(m, seat, extra=(), mid=()):
    _, W, H, g = mf.load(m)
    cx, cy = CORE[m][seat]
    core = {(cx + a, cy + b) for a in (0, 1) for b in (0, 1)}
    other = "A" if seat == "B" else "B"
    pri = PRI.get((m, seat)) or [rot(m, t) for t in PRI[(m, other)]]
    pri = pri[:6] + list(mid) + pri[6:]
    out = []
    used = set()
    if FREE_LINES:      # leave my own lines' tiles free (lines76.py; a mine there made the chain plan go round it)
        used = {tuple(int(v) for v in k.split(",")) for k, n in LINES.get("%s %s" % (m, seat), {}).items() if n >= FREE_LINES}
    for t in list(extra) + pri + [(h[0] + dx, h[1] + dy) for h in HARV[(m, seat)] for dy in (-1, 0, 1) for dx in (-1, 0, 1)]:
        if t in out or not (0 <= t[0] < W and 0 <= t[1] < H) or t in core or g.get(t) in (1, 2, 5) or t in used:
            continue
        out.append(t)
    return out


def lm(m, seats, opts=None, extra=None, mid=None):
    ent = []
    for s in seats:
        e = [list(CORE[m][s]), [list(t) for t in ring_list(m, s, (extra or {}).get((m, s), ()),
                                                          (mid or {}).get((m, s), ()))]]
        if opts and s in opts:
            e.append(opts[s])
        ent.append(e)
    return [1000] + ent


def arm(name):
    global FREE_LINES
    FREE_LINES = 5 if "f" in name else 0
    a = {}
    if name.startswith("h"):
        m = "hallands"
    else:
        m = "samso"
    kind = name[1:]
    if kind.startswith("cr"):
        a[m] = {"chain.ring": "mine"}
    elif kind.startswith("r"):
        n = int(kind[1])
        seats = "AB"
        if kind.endswith("A") or kind.endswith("B"):
            seats = kind[-1]
        ext = TFSPOT if "t" in kind else None
        mid = TFMID if "t" in kind else None
        a[m] = {"land.mines": lm(m, seats, extra=ext, mid=mid), "land.n": n}
    elif kind.startswith("s"):
        # small lists (after hr1 / hr3 / hcr lost to V75 / RUSHT / CUTT): only the decoded spike and stand tiles of the
        # first attacks, in the order they came, and none my own lines use in >= 5 base games (lines76.py)
        n = int(kind[1])
        seats = kind[2:].replace("t", "") or "AB"
        ent = []
        for s in seats:
            used = {k for k, c in LINES.get("%s %s" % (m, s), {}).items() if c >= 5}
            tl = [list(t) for t in SMALL[(m, s)] + (SMALL_T.get((m, s), []) if "t" in kind else [])
                  if "%d,%d" % t not in used]
            ent.append([list(CORE[m][s]), tl])
        a[m] = {"land.mines": [1000] + ent, "land.n": n}
    elif kind.startswith("c"):
        # per-seat builders (landmine.seat_opts): "cXY" = seat A builder X, seat B builder Y, the small lists with "t"
        ent = []
        for s, n in zip("AB", kind[1:3]):
            if n == "-":
                continue
            used = {k for k, c in LINES.get("%s %s" % (m, s), {}).items() if c >= 5}
            tl = [list(t) for t in SMALL[(m, s)] + SMALL_T.get((m, s), []) if "%d,%d" % t not in used]
            ent.append([list(CORE[m][s]), tl, {"n": int(n)}])
        a[m] = {"land.mines": [1000] + ent}
    elif kind in TINY:
        # hallands tiny lists with a seat builder and a start round (landmine "from", v76): the tiles where a mine killed
        # the puppets' builders in the hs1t / hs2t games (mine events: B (20,24) r44 Clankers, (26,17) r39 TF, (24,16)
        # r73, (26,18); A (6,13) r36 Merch, (9,3) r83, (6,14), (4,12)), laid after my first harvesters stand (the
        # small lists from r12-20 cost seat B its (25,21) harvester vs RUSHT: hs2t B 0/2, base 2/2)
        ent = []
        for s, v in TINY[kind].items():
            n, fr = v[0], v[1]
            tiles = v[3] if len(v) > 3 else TINY_TILES[(m, s)]
            ent.append([list(CORE[m][s]), [list(t) for t in tiles], {"n": n, "from": fr}])
        a[m] = {"land.mines": [1000] + ent}
        keep = [v[2] for v in TINY[kind].values() if len(v) > 2 and v[2] is not None]
        if keep:
            a[m]["land.keep"] = keep[0]
    return a


TINY_TILES = {("hallands", "B"): [(20, 24), (26, 18), (26, 17), (24, 16), (20, 25)],
              ("hallands", "A"): [(9, 3), (6, 13), (6, 14), (4, 12), (5, 3)]}
B3 = [(20, 24), (26, 18), (26, 17)]
TINY = {"tB335": {"B": (3, 35)}, "tB236": {"B": (2, 36)}, "tB036": {"B": (0, 36)}, "tB146": {"B": (1, 46)},
        "tA031": {"A": (0, 31)}, "tA112": {"A": (1, 12)}, "tA242": {"A": (2, 42)},
        # round 2 (seat B vs RUSHT: tB146 lost s1 r244, tB236 0/2): later starts, a stock gate, three tiles
        "tB164": {"B": (1, 64)}, "tB064": {"B": (0, 64)}, "tB146k": {"B": (1, 46, 60)}, "tB2k": {"B": (2, 36, 60)},
        "tB146s": {"B": (1, 46, None, B3)}, "tB250": {"B": (2, 50)},
        # round 3: builder 1 keeps to its own corner (the Clankers stand / spike beside my (21,25) harvester)
        "tB146w": {"B": (1, 46, None, [(20, 24), (20, 25)])}, "tB146x": {"B": (1, 46, None, [(20, 24), (20, 25), (24, 16)])}}


# hallands B: Clankers stand (20,24) -> spike (20,25) r45 (kills harvester (21,25) r54; puppet clankers_hallands_B and
# server fb8cbf17, 898983c3, 5b7c2285), TF's walker (26,17) / (26,18) r40-42, Merch spike (24,21) r40 (my line: its ring
# corner (24,20)), Coreflood stand (27,20) -> spike (27,21) r48, Clankers (24,17) beside harvester (25,17) (killed r83),
# then TF's r80-106 stands / targets (26,24), (24,23), (27,24), (24,24), (30,26).
# hallands A: the puppet clankers_hallands_A / server 1bda7682 spikes (9,3) r64, (14,6) (kills (13,5) r64), (5,3) r71,
# (3,4), (3,5), (5,6), (9,8), (6,12), and seat B's tiles through the half-turn ((24,17) -> (6,13), (26,18) -> (4,12),
# (27,20) -> (3,10), (27,21) -> (3,9), (24,16) -> (6,14)).
# samso B: Coreflood spike (17,17) r36 (kills (17,16) r45, server 1c10c2d4 2346ba56 bcb6c9e8 d37a96fc), Clankers stand
# (18,13) -> spike (18,14) r36-44 (5accd2fe f57fd925), stands (18,20) / (18,21) -> spike (19,20) r71-76, then (24,18)
# r81-101, (20,17), (22,15).
# samso A: Coreflood stand (8,11) -> spike on my Voltium ore (9,11) r30 (f340c34d), Clankers (9,4) / (10,4) / (11,4)
# r67-88, then (7,6), (5,8), (6,5); "t": TF's sentinel tile (8,1) and its orthogonal neighbours (mkproxy SPOTS samso B).
SMALL = {("hallands", "B"): [(20, 24), (20, 25), (26, 18), (24, 20), (27, 20), (27, 21), (24, 17), (24, 16), (26, 17)],
         ("hallands", "A"): [(9, 3), (14, 6), (5, 3), (6, 13), (4, 12), (3, 10), (3, 9), (3, 4), (3, 5), (5, 6), (9, 8),
                             (6, 12), (6, 14)],
         ("samso", "B"): [(17, 17), (18, 13), (18, 14), (18, 21), (18, 20), (19, 20), (24, 18), (20, 17), (22, 15)],
         ("samso", "A"): [(8, 11), (9, 11), (9, 4), (10, 4), (11, 4), (7, 6), (5, 8), (6, 5)]}
SMALL_T = {("hallands", "B"): [(26, 24), (24, 23), (27, 24), (24, 24), (30, 26)],
           ("samso", "A"): [(8, 1), (7, 1), (9, 1), (8, 0)]}


if __name__ == "__main__":
    if sys.argv[1] == "show":
        FREE_LINES = int(sys.argv[2]) if len(sys.argv) > 2 else 0
        for m in ("hallands", "samso"):
            for s in "AB":
                print(m, s, ring_list(m, s))
    else:
        print(json.dumps(arm(sys.argv[1])))
