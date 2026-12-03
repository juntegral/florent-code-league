"""Show one replay round as the template board (bots/v16/tmpl.py), with the same functions the bot uses.

  python3 -I tools/tmpl/board.py REPLAY --round R --team A [--fog] [--at X,Y] [--box X0,Y0,X1,Y1]
    --fog      only what team A has seen up to round R (vision radius of its units, rounds 0..R; buildings as of the
               last round each tile was in vision, so the board is what the bot's Mem would hold; enemy mines hidden)
    --at X,Y   also print, for that tile: code, what the spike / gunner (8 facings) / sentinel (8 facings) / launcher
               shapes cover there (counts by code), and the builder-vision unknown count
Board letters: tmpl.text (own upper case, enemy lower case, o / x builders, ? unknown).
Runs with system python3 (tools/replay/render.py needs PIL)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../replay"))
sys.path.insert(0, os.path.join(HERE, "../../bots/v16"))
from render import Game  # noqa: E402
from textgrid import VISION  # noqa: E402
import tmpl  # noqa: E402

ENVC = {"0": tmpl.E_EMPTY, "1": tmpl.E_WALL, "2": tmpl.E_TI, "4": tmpl.E_VOLT, "5": tmpl.E_VOID}
KIND = {"core": tmpl.K_CORE, "conveyor": tmpl.K_CONV, "splitter": tmpl.K_SPLIT, "harvester": tmpl.K_HARV,
        "barrier": tmpl.K_BAR, "mine": tmpl.K_MINE, "spike": tmpl.K_SPIKE, "sentinel": tmpl.K_SENT,
        "gunner": tmpl.K_GUN, "launcher": tmpl.K_LAU}
DNAME = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]


class Snap:
    """Mem-like arrays (W, H, env, bk, bt, obot, ebot) for tmpl.board / tmpl.bots."""

    def __init__(self, W, H):
        self.W, self.H = W, H
        self.env = bytearray(W * H)
        self.bk = bytearray(W * H)
        self.bt = bytearray(W * H)
        self.obot, self.ebot = set(), {}


def seen_tiles(g, r, team):
    out = set()
    for e in g.entities(r):
        if e["team"] != team or e["kind"] not in VISION:
            continue
        r2 = VISION[e["kind"]]
        src = [(e["x"] + a, e["y"] + b) for a in (0, 1) for b in (0, 1)] if e["kind"] == "core" else [(e["x"], e["y"])]
        for sx, sy in src:
            for dx, dy in tmpl.disc(r2):
                x, y = sx + dx, sy + dy
                if 0 <= x < g.w and 0 <= y < g.h:
                    out.add(y * g.w + x)
    return out


def load(g, r, team, fog):
    W, H = g.w, g.h
    s = Snap(W, H)
    full = [ENVC.get(c, tmpl.E_EMPTY) for row in g.rows for c in row]
    rounds = range(r + 1) if fog else [r]
    for rr in rounds:
        vis = seen_tiles(g, rr, team) if fog else set(range(W * H))
        for i in vis:
            s.env[i] = full[i]
            s.bk[i] = s.bt[i] = 0
        if rr == r:
            s.obot, s.ebot = set(), {}
        for e in g.entities(rr):
            tiles = [(e["x"] + a, e["y"] + b) for a in (0, 1) for b in (0, 1)] if e["kind"] == "core" else [(e["x"], e["y"])]
            for x, y in tiles:
                i = y * W + x
                if i not in vis:
                    continue
                own = e["team"] == team
                if e["kind"] == "builder_bot":
                    if rr == r:
                        if own:
                            s.obot.add(i)
                        else:
                            s.ebot[i] = e["id"]
                    continue
                if e["kind"] == "mine" and not own and fog:
                    continue                                    # hidden from the other team
                s.bk[i] = KIND[e["kind"]]
                s.bt[i] = 1 if own else 2
    return s


def name(c):
    if c == tmpl.C_UNK:
        return "unknown"
    k = tmpl.kind(c)
    if k:
        return ("own " if tmpl.team(c) == 1 else "enemy ") + tmpl.NAME[k]
    return {tmpl.C_EMPTY: "empty", tmpl.C_WALL: "wall", tmpl.C_TI: "Ti ore", tmpl.C_VOLT: "V ore", tmpl.C_PIT: "pit"}[c]


def tally(bd, ts, layer):
    n = {}
    for j in ts:
        key = name(bd[j]) + ("+" + ("own bot" if layer[j] == tmpl.BOT_OWN else "enemy bot") if j in layer else "")
        n[key] = n.get(key, 0) + 1
    return ", ".join("%s %d" % kv for kv in sorted(n.items())) or "-"


def main():
    a = sys.argv[1:]
    path = a[0]
    r = int(a[a.index("--round") + 1])
    team = a[a.index("--team") + 1] if "--team" in a else "A"
    fog = "--fog" in a
    g = Game(path)
    s = load(g, r, team, fog)
    bd = tmpl.board(s)
    layer = tmpl.bots(s)
    W, H = s.W, s.H
    marks = {}
    at = None
    if "--at" in a:
        x, y = map(int, a[a.index("--at") + 1].split(","))
        at = y * W + x
        marks[at] = "@"
    print("%s round %d team %s %s %dx%d" % (os.path.basename(path), r, team, "fog" if fog else "full", W, H))
    txt = tmpl.text(bd, W, H, layer, marks).split("\n")
    print("   " + "".join(str(x % 10) for x in range(W)))
    for y, row in enumerate(txt):
        print("%2d %s" % (y, row))
    if at is None:
        return
    print("\n@ (%d,%d) code %d = %s%s" % (at % W, at // W, bd[at], name(bd[at]),
                                         " + bot" if at in layer else ""))
    print("builder vision r2 20: %d tiles, unknown %d" % (len(tmpl.tiles(W, H, at, tmpl.VISION[20])),
                                                        tmpl.unknown(bd, W, H, at, tmpl.VISION[20])))
    print("spike 8:    " + tally(bd, tmpl.tiles(W, H, at, tmpl.SPIKE8), layer))
    print("launcher:   " + tally(bd, tmpl.tiles(W, H, at, tmpl.LAUNCH), layer))
    for d in range(8):
        h = tmpl.gunner_hit(bd, layer, W, H, at, d)
        hs = "none" if h is None else "not known" if h == -1 else "(%d,%d) %s" % (h % W, h // W, name(bd[h]))
        print("gunner %-2s  hits %-28s sentinel line: %s" % (DNAME[d], hs, tally(bd, tmpl.line(W, H, at, tmpl.K_SENT, d), layer)))


if __name__ == "__main__":
    main()
