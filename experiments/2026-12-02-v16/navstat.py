"""Movement facts per game (v16 nav): our raider's arrival at the enemy harvester line, our first answer to an enemy
builder at our pieces, and our launcher hops.
  python3 -I experiments/2026-12-02-v16/navstat.py OUT_DIR [GLOB]
arrive = first round the raider (the builder writing DL RAID.* lines) stands within Chebyshev 2 of a standing enemy
harvester. intr = first round an enemy builder stands within Chebyshev 3 of one of our harvesters or our core;
answer = first round from intr that another builder of ours stands within Chebyshev 2 of such an enemy builder
(delay = answer - intr). hops = our DL HOP.build lines, thrown = HOP.land lines. One line per game, then means."""
import glob
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402


def positions(lt, turns):
    """{round: (x, y)} for a builder lifetime row (born position, then its moves)."""
    out = {}
    if lt.get("born") is None:
        return out
    x, y = lt["x"], lt["y"]
    path = {r: (px, py) for r, px, py in lt.get("path", [])}
    end = lt["died"] if lt.get("died") is not None else turns
    for r in range(max(lt["born"], 0), min(end, 400) + 1):
        if r in path:
            x, y = path[r]
        out[r] = (x, y)
    return out


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def game(rp, seat):
    them = "B" if seat == "A" else "A"
    d = decode.decode(rp, with_entities=True)
    ov = decode.overlays(rp)
    turns = d["result"]["turns"]
    raider, hops, lands = None, 0, 0
    for r, uid, text in ov["stdout"]:
        if str(ov["team"].get(uid)).upper() not in (seat, "TEAM." + seat):
            continue
        for ln in text.splitlines():
            p = ln.split()
            if len(p) > 3 and p[0] == "DL":
                if p[3].startswith("RAID.") and raider is None:
                    raider = int(p[2])
                elif p[3] == "HOP.build":
                    hops += 1
                elif p[3] == "HOP.land":
                    lands += 1
    # harvesters standing per round (enemy and ours)
    harv = {"A": [], "B": []}
    for e in d["events"]:
        if e[1] == "place" and e[4] == "harvester":
            harv[e[3]].append([e[0], None, (e[5], e[6])])
        elif e[1] == "remove" and e[4] == "harvester":
            for h in harv[e[3]]:
                if h[2] == (e[5], e[6]) and h[1] is None:
                    h[1] = e[0]
    bots = {"A": {}, "B": {}}
    for lt in d["lifetimes"]:
        if lt["kind"] == "builder_bot":
            bots[lt["team"]][lt["id"]] = positions(lt, turns)
    core = [c["pos"] for c in d["header"]["cores"] if c["team"] == seat]
    core = [(core[0][0] + a, core[0][1] + b) for a in (0, 1) for b in (0, 1)] if core else []

    def standing(tm, r):
        return [h[2] for h in harv[tm] if h[0] <= r and (h[1] is None or h[1] > r)]

    arrive = None
    if raider in bots[seat]:
        for r, pos in sorted(bots[seat][raider].items()):
            if any(cheb(pos, h) <= 2 for h in standing(them, r)):
                arrive = r
                break
    intr = answer = None
    for r in range(1, min(turns, 400)):
        mine = standing(seat, r) + core
        near = [pos[r] for pos in bots[them].values() if r in pos and any(cheb(pos[r], t) <= 3 for t in mine)]
        if not near:
            continue
        if intr is None:
            intr = r
        ours = [pos[r] for i, pos in bots[seat].items() if i != raider and r in pos]
        if any(cheb(a, b) <= 2 for a in ours for b in near):
            answer = r
            break
    return arrive, intr, answer, hops, lands


out = sys.argv[1]
pat = sys.argv[2] if len(sys.argv) > 2 else "*.r26"
res = {}
if os.path.exists(os.path.join(out, "results.txt")):
    for ln in open(os.path.join(out, "results.txt")):
        f = ln.split()
        if f:
            res[f[0]] = f[1]
agg = {"arrive": [], "delay": [], "hops": 0, "lands": 0, "hopgames": 0}
for rp in sorted(glob.glob(os.path.join(out, pat))):
    name = os.path.basename(rp)[:-4]
    seat = name.split("_")[-3]
    a, i, w, h, l = game(rp, seat)
    dl = (w - i) if (i is not None and w is not None) else None
    if a is not None:
        agg["arrive"].append(a)
    if dl is not None:
        agg["delay"].append(dl)
    agg["hops"] += h
    agg["lands"] += l
    agg["hopgames"] += h > 0
    print("%-34s %s arrive=%s intr=%s answer=%s delay=%s hops=%d thrown=%d" % (
        name, res.get(name, "?"), a, i, w, dl, h, l))


def mean(v):
    return "%.1f(n=%d)" % (sum(v) / len(v), len(v)) if v else "-"


print("SUM arrive=%s delay=%s hops=%d thrown=%d games_with_hops=%d" % (
    mean(agg["arrive"]), mean(agg["delay"]), agg["hops"], agg["lands"], agg["hopgames"]))
