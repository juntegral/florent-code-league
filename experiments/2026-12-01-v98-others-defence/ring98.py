"""Core-ring occupancy: python3 -I ring98.py REPLAY [CHEB] [MAXR]
For each core, every tile within Chebyshev CHEB (default 3) of the 2x2 core block: map terrain and every entity that
stood there (team, kind, born, died, killer guess = enemy spike adjacent at death). Also, per side, the Ti collected per
100 rounds, and builder arrivals (thrown = a jump of 2+ tiles) into the other side's ring.
Prints a tile map per core: '#' wall, 'T' Ti ore, 'V' voltium ore, '.' empty, 'C' core."""
import collections, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import decode  # noqa: E402

p = sys.argv[1]
CH = int(sys.argv[2]) if len(sys.argv) > 2 else 3
MAXR = int(sys.argv[3]) if len(sys.argv) > 3 else 2000
d = decode.decode(p, True)
h = d["header"]; L = d["lifetimes"]
rows = h["rows"] if "rows" in h else h.get("tiles")
core = {l["team"]: (l["x"], l["y"]) for l in L if l["kind"] == "core"}
TER = {"0": ".", "1": "#", "2": "T", "4": "V", "5": "~"}


def cheb(x, y, c):
    cx, cy = c
    dx = 0 if cx <= x <= cx + 1 else (cx - x if x < cx else x - cx - 1)
    dy = 0 if cy <= y <= cy + 1 else (cy - y if y < cy else y - cy - 1)
    return max(dx, dy)


print("cores", core, "winner", d["result"].get("winner"), d["result"].get("win_condition"), d["result"].get("turns"))
for t, c in sorted(core.items()):
    print("==== core", t, c)
    for y in range(c[1] - CH, c[1] + 2 + CH):
        line = ""
        for x in range(c[0] - CH, c[0] + 2 + CH):
            if not (0 <= y < len(rows) and 0 <= x < len(rows[y])):
                line += " "; continue
            line += "C" if cheb(x, y, c) == 0 else TER.get(rows[y][x], "?")
        print("   y%2d x%d.. %s" % (y, c[0] - CH, line))
    occ = collections.defaultdict(list)
    for l in L:
        if l["kind"] in ("core", "builder_bot") or l["born"] > MAXR:
            continue
        k = cheb(l["x"], l["y"], c)
        if 1 <= k <= CH:
            occ[(k, l["x"], l["y"])].append(l)
    for key in sorted(occ):
        k, x, y = key
        s = " ".join("%s%s%d-%s" % ("o" if l["team"] == t else "E", l["kind"][:4], l["born"], l["died"] if l["died"] is not None else "end")
                     for l in sorted(occ[key], key=lambda l: l["born"]))
        print("  d%d (%d,%d)[%s] %s" % (k, x, y, TER.get(rows[y][x], "?"), s))
    # enemy builders entering ring
    ent = []
    for l in L:
        if l["kind"] != "builder_bot" or l["team"] == t:
            continue
        prev = (l["x"], l["y"]); first = None
        for r, x, y in l.get("path", []):
            if cheb(x, y, c) <= CH and first is None:
                first = (r, x, y, max(abs(x - prev[0]), abs(y - prev[1])) >= 2)
            prev = (x, y)
        if first:
            ent.append((first, l["born"], l["died"]))
    print("  enemy builders entering ring (round, x, y, thrown?) born died:", sorted(ent)[:30])
# kill attribution: for each removed non-bot entity, the shots that hit its tile in its death round
shots = collections.defaultdict(list)
for e in d["events"]:
    if e[1] == "fire":
        shots[(e[0], e[6], e[7])].append((e[2], e[3], e[4], e[5]))
    elif e[1] == "attack":
        shots[(e[0], e[6], e[7])].append((e[3], "builder", None, None))
for t in sorted(core):
    kills = collections.Counter()
    for l in L:
        if l["team"] != t or l["died"] is None or l["kind"] in ("core",) or l["died"] > MAXR:
            continue
        s = [x for x in shots.get((l["died"], l["x"], l["y"]), []) if x[0] != t]
        if l["kind"] == "builder_bot":
            continue
        who = "%s@(%s,%s)" % (s[0][1], s[0][2], s[0][3]) if s else "self/none"
        kills[(l["kind"], who)] += 1
    print("deaths of", t, "by shooter:", sorted(kills.items(), key=lambda kv: -kv[1])[:25])
for t in sorted(core):
    print("Ticol per 100", t, [d["rounds"][r][t]["titanium_collected"] for r in range(0, len(d["rounds"]), 100)])
