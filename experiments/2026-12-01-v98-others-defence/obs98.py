"""The user's four observations of 48a73b2b g1, measured: python3 -I obs98.py LABEL:REPLAY:XSIDE [...]
X = the side studied (O(1), or us), K = the other side (Clankers). Halves: a tile is K's half when it is nearer K's core
block (Chebyshev) than X's.
 1 barriers: every X barrier (round, tile, Chebyshev to K core, death round) and whether a K conveyor/splitter/harvester
   stood on that tile earlier ("was K line").
 2 marker: per X builder that spent >= 20 rounds in K's half: rounds there, rounds within Chebyshev 1 / 2 of a K builder,
   how many distinct K builders it was next to (Cheb 1), and K builders' share of rounds in K's half not moving.
 3 lines: X's live conveyors / splitters in X's half at r100, r200, r400: count, conveyor tiles with a parallel X conveyor
   beside them (same direction, side by side), X core entrance tiles fed (X conveyor/splitter on an entrance tile at
   that round), and the X harvesters alive.
 4 response: every K spike / mine / barrier / launcher built in X's half: lifetime (death - birth), how it died (X shot
   = an X spike/turret fired at its tile in its death round, else other), and the round X built a spike within
   Chebyshev 1 of it (counter-spike delay). Summary: median lifetime, share dead within 10 / 20 rounds, median delay."""
import collections, os, statistics as st, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import decode  # noqa: E402


def cheb(x, y, c):
    cx, cy = c
    dx = 0 if cx <= x <= cx + 1 else (cx - x if x < cx else x - cx - 1)
    dy = 0 if cy <= y <= cy + 1 else (cy - y if y < cy else y - cy - 1)
    return max(dx, dy)


def entrances(c):
    cx, cy = c
    return [(cx - 1, cy), (cx - 1, cy + 1), (cx + 2, cy), (cx + 2, cy + 1), (cx, cy - 1), (cx + 1, cy - 1), (cx, cy + 2), (cx + 1, cy + 2)]


DV = {1: (0, -1), 3: (1, 0), 5: (0, 1), 7: (-1, 0), "north": (0, -1), "east": (1, 0), "south": (0, 1), "west": (-1, 0)}


def med(a):
    return round(st.median(a), 1) if a else None


def run(lab, p, X):
    K = "B" if X == "A" else "A"
    d = decode.decode(p, True)
    L = d["lifetimes"]; n = len(d["rounds"]) - 1
    core = {l["team"]: (l["x"], l["y"]) for l in L if l["kind"] == "core"}
    inK = lambda x, y: cheb(x, y, core[K]) < cheb(x, y, core[X])
    alive = lambda l, r: l["born"] <= r and (l["died"] is None or l["died"] > r)
    print("## %s X=%s core %s, K core %s, winner %s %s r%d" % (lab, X, core[X], core[K], d["result"].get("winner"), d["result"].get("win_condition"), n))
    # 1 barriers
    kline = collections.defaultdict(list)
    for l in L:
        if l["team"] == K and l["kind"] in ("conveyor", "splitter", "harvester"):
            kline[(l["x"], l["y"])].append(l["born"])
    bars = sorted((l for l in L if l["team"] == X and l["kind"] == "barrier"), key=lambda l: l["born"])
    print(" 1 barriers %d: %s" % (len(bars), " ".join("r%d(%d,%d)d%d%s%s" % (
        l["born"], l["x"], l["y"], cheb(l["x"], l["y"], core[K]), "x%d" % l["died"] if l["died"] is not None else "",
        "*K" if any(b < l["born"] for b in kline.get((l["x"], l["y"]), [])) else "") for l in bars)))
    # 2 marker
    def track(l):
        pos = {}
        cur = (l["x"], l["y"]) if not l.get("path") else None
        path = l.get("path", [])
        first = path[0] if path else None
        # position at round r: last path entry <= r; before the first move, the birth tile is unknown -> use first move
        out = {}
        j = 0
        last = None
        end = l["died"] if l["died"] is not None else n
        for r in range(l["born"], end + 1):
            while j < len(path) and path[j][0] <= r:
                last = (path[j][1], path[j][2]); j += 1
            out[r] = last if last is not None else (first[1], first[2]) if first else (l["x"], l["y"])
        return out
    bots = {t: [(l, track(l)) for l in L if l["team"] == t and l["kind"] == "builder_bot"] for t in "AB"}
    for l, tr in bots[X]:
        rk = [r for r, q in tr.items() if inK(*q)]
        if len(rk) < 20:
            continue
        n1 = n2 = 0; who = set()
        for r in rk:
            q = tr[r]; best = 9
            for kl, kt in bots[K]:
                kq = kt.get(r)
                if kq is None:
                    continue
                dd = max(abs(kq[0] - q[0]), abs(kq[1] - q[1]))
                best = min(best, dd)
                if dd <= 1:
                    who.add(kl["id"])
            n1 += best <= 1; n2 += best <= 2
        print(" 2 X builder born r%d died %s: rounds in K half %d (first r%d), within Cheb1 of a K builder %d, Cheb2 %d, distinct K builders touched %d" % (
            l["born"], l["died"], len(rk), rk[0], n1, n2, len(who)))
    for l, tr in bots[K]:
        rk = [r for r in sorted(tr) if inK(*tr[r]) and r > 0]
        still = sum(1 for r in rk if tr.get(r - 1) == tr[r])
        print("   K builder born r%d died %s: rounds in K half %d, not moving %d" % (l["born"], l["died"], len(rk), still))
    # 3 lines
    E = set(entrances(core[X]))
    for r in (100, 200, 400):
        if r > n:
            break
        cv = [l for l in L if l["team"] == X and l["kind"] in ("conveyor", "splitter") and alive(l, r) and not inK(l["x"], l["y"])]
        tiles = {(l["x"], l["y"]): l["dir"] for l in cv if l["kind"] == "conveyor"}
        par = 0
        for (x, y), dr in tiles.items():
            v = DV.get(dr)
            if not v:
                continue
            side = [(x + v[1], y + v[0]), (x - v[1], y - v[0])]
            par += any(tiles.get(s) == dr for s in side)
        fed = sum(1 for l in cv if (l["x"], l["y"]) in E)
        hv = sum(1 for l in L if l["team"] == X and l["kind"] == "harvester" and alive(l, r))
        print(" 3 r%d: X conveyors+splitters in own half %d (splitters %d), conveyors with a parallel twin %d, entrance tiles fed %d, harvesters %d" % (
            r, len(cv), sum(1 for l in cv if l["kind"] == "splitter"), par, fed, hv))
    # 4 response
    shots = collections.defaultdict(set)
    for e in d["events"]:
        if e[1] == "fire":
            shots[(e[0], e[6], e[7])].add(e[2])
        elif e[1] == "attack":
            shots[(e[0], e[6], e[7])].add(e[3])
    xsp = [l for l in L if l["team"] == X and l["kind"] == "spike"]
    rows = []
    for l in L:
        if l["team"] != K or l["kind"] not in ("spike", "mine", "barrier", "launcher") or inK(l["x"], l["y"]):
            continue
        life = (l["died"] if l["died"] is not None else n) - l["born"]
        how = "alive" if l["died"] is None else ("X" if X in shots.get((l["died"], l["x"], l["y"]), set()) else "other")
        cs = [s["born"] for s in xsp if s["born"] >= l["born"] and max(abs(s["x"] - l["x"]), abs(s["y"] - l["y"])) <= 1]
        rows.append((l["kind"], l["born"], (l["x"], l["y"]), life, how, (min(cs) - l["born"]) if cs else None))
    for k in ("spike", "mine", "barrier", "launcher"):
        R = [x for x in rows if x[0] == k]
        if not R:
            continue
        lv = [x[3] for x in R if x[4] != "alive"]
        print(" 4 K %s in X half: %d, dead %d (by X shot %d), median life %s, dead<=10r %d, <=20r %d, alive at end %d, median counter-spike delay %s (n %d)" % (
            k, len(R), len(lv), sum(1 for x in R if x[4] == "X"), med(lv), sum(1 for x in lv if x <= 10), sum(1 for x in lv if x <= 20),
            sum(1 for x in R if x[4] == "alive"), med([x[5] for x in R if x[5] is not None]), sum(1 for x in R if x[5] is not None)))
        if k == "spike":
            print("     ", " ".join("r%d(%d,%d)L%d%s%s" % (b, t[0], t[1], lf, h[0], "" if c is None else "c%d" % c) for _, b, t, lf, h, c in sorted(R, key=lambda x: x[1])[:30]))


for a in sys.argv[1:]:
    lab, p, X = a.rsplit(":", 2)
    run(lab, p, X)
