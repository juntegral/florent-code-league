"""Server replays: our builders on the enemy half whose 4 cardinal neighbours are all closed (a builder moves only
N/E/S/W, florent-docs "Move"; a launcher is built only on an orthogonal neighbour, so a closed 4-ring also leaves no
launcher tile). Closed = off board, wall / pit, a blocking building of either team (harvester, barrier, core, gunner,
sentinel, launcher, spike; florent-docs "Passable terrain"), another builder, or an ENEMY mine (passable, but 40 damage
kills a 40-HP builder: our walk refuses a known one). Conveyor / splitter / own mine are open.
Each box is a run of consecutive rounds of one builder in that state (the replay has the true state; what our bot knew
is not in it). Per box: length, the blocker kinds on the 4 sides, how it ended (moved / opened / died / game end).
Also still-runs: same tile >= STILL rounds on the enemy half, with the fewest open sides seen in the run.
  python3 -I boxed.py REPLAY...   (our seat = last letter of the server file name, or <map>_<A|B>_<opp>_<seed>.r26)"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
from decode import decode  # noqa: E402

BLOCK = {"harvester", "barrier", "core", "gunner", "sentinel", "launcher", "spike"}
STILL = 10        # listing threshold only (not used by the bot)
CD = ((0, -1), (1, 0), (0, 1), (-1, 0))


def ch(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def run(path):
    base = os.path.basename(path)[:-4]
    us = base[-1]
    if us not in "AB":
        us = base.split("_")[-3]            # local runs: <map>_<A|B>_<opp>_<seed>.r26
    th = "B" if us == "A" else "A"
    d = decode(path, with_entities=True)
    life, H = d["lifetimes"], d["header"]
    W, Hh = H["width"], H["height"]
    last = d["result"]["turns"]
    wall = {(x, y) for y, row in enumerate(H["rows"]) for x, c in enumerate(row) if c in "15"}
    cores = {c["team"]: tuple(c["pos"]) for c in H["cores"]}
    foot = {t: {(p[0] + a, p[1] + b) for a in (0, 1) for b in (0, 1)} for t, p in cores.items()}

    def cdist(q, t):
        return min(ch(q, f) for f in foot[t])
    bld = {}                                  # tile -> [(born, died, kind, team)]
    for lf in life:
        if lf["kind"] == "builder_bot":
            continue
        if lf["kind"] == "core":
            for f in foot[lf["team"]]:
                bld.setdefault(f, []).append((-1, None, "core", lf["team"]))
            continue
        bld.setdefault((lf["x"], lf["y"]), []).append((lf["born"], lf["died"], lf["kind"], lf["team"]))
    bots = [lf for lf in life if lf["kind"] == "builder_bot"]
    pos = {}                                  # round -> {tile: bot}
    where = {}                                # (bot id, round) -> tile
    for b in bots:
        q = (b["x"], b["y"])
        path_ = list(b.get("path", ()))
        k = 0
        end = b["died"] if b["died"] is not None else last
        for r in range(b["born"], end):
            while k < len(path_) and path_[k][0] <= r:
                q = (path_[k][1], path_[k][2])
                k += 1
            pos.setdefault(r, {})[q] = b
            where[(b["id"], r)] = q

    def side(q, r, me):
        if not (0 <= q[0] < W and 0 <= q[1] < Hh):
            return "edge"
        if q in wall:
            return "wall"
        for (bo, di, kind, tm) in bld.get(q, ()):
            if bo <= r and (di is None or di > r):
                if kind in BLOCK:
                    return ("own_" if tm == us else "enemy_") + kind
                if kind == "mine" and tm == th:
                    return "enemy_mine"
        o = pos.get(r, {}).get(q)
        if o is not None and o is not me:
            return ("own_" if o["team"] == us else "enemy_") + "bot"
        return None
    out = []
    order = {b["id"]: i + 1 for i, b in enumerate(sorted((b for b in bots if b["team"] == us),
                                                          key=lambda b: (b["born"], b["id"])))}
    for b in bots:
        if b["team"] != us:
            continue
        end = b["died"] if b["died"] is not None else last
        box = None
        still = None
        prev = None
        for r in range(b["born"], end):
            q = where.get((b["id"], r))
            if q is None:
                continue
            enemy_half = cdist(q, th) < cdist(q, us)
            sides = [side((q[0] + dx, q[1] + dy), r, b) for dx, dy in CD]
            closed = enemy_half and all(s is not None for s in sides)
            if closed:
                if box is None:
                    box = {"r0": r, "q": q, "kinds": {}, "n": 0, "first": sides, "ord": order[b["id"]],
                           "born": b["born"]}
                box["n"] += 1
                for s in sides:
                    box["kinds"][s] = box["kinds"].get(s, 0) + 1
            elif box is not None:
                box["end"] = "moved" if q != box["q"] else "opened"
                out.append(("box", b["id"], box))
                box = None
            if enemy_half and q == prev:
                if still is None:
                    still = {"r0": r - 1, "q": q, "n": 1, "open": []}
                still["n"] += 1
                still["open"].append(sum(1 for s in sides if s is None))
            else:
                if still is not None and still["n"] >= STILL:
                    still["end"] = "moved"
                    out.append(("still", b["id"], still))
                still = None
            prev = q
        if box is not None:
            box["end"] = "died" if b["died"] is not None else "game_end"
            out.append(("box", b["id"], box))
        if still is not None and still["n"] >= STILL:
            still["end"] = "died" if b["died"] is not None else "game_end"
            out.append(("still", b["id"], still))
    return base, out


def cls(sides):
    """The cheapest escape raid_unbox would take for these 4 sides (step numbers of its docstring)."""
    if any(x in ("own_spike", "own_barrier", "own_launcher") for x in sides):
        return "1_own_raid_piece"
    if "enemy_mine" in sides:
        return "2_enemy_mine"
    if any(x in ("enemy_barrier", "enemy_harvester", "enemy_launcher") for x in sides):
        return "4_enemy_breakable"
    if any(x in ("enemy_bot", "own_bot") for x in sides):
        return "5_bots_wait"
    return "5_unbreakable"


def main():
    tot = {"games": 0, "box": 0, "box_rounds": 0, "box_long": 0, "kinds": {}, "kinds_long": {}, "end": {},
           "end_long": {}, "still": 0, "still_closed": 0, "cls": {}, "cls_raider": {}}
    for p in sys.argv[1:]:
        base, out = run(p)
        tot["games"] += 1
        for typ, bid, x in out:
            if typ == "box":
                tot["box"] += 1
                tot["box_rounds"] += x["n"]
                tot["end"][x["end"]] = tot["end"].get(x["end"], 0) + 1
                for k in x["kinds"]:
                    tot["kinds"][k] = tot["kinds"].get(k, 0) + 1
                if x["n"] >= 3:
                    c = cls(x["first"])
                    key = (c, x["end"] == "died")
                    tot["cls"][key] = tot["cls"].get(key, 0) + 1
                    if x["ord"] == 1:
                        tot["cls_raider"][key] = tot["cls_raider"].get(key, 0) + 1
                    tot["box_long"] += 1
                    tot["end_long"][x["end"]] = tot["end_long"].get(x["end"], 0) + 1
                    for k in x["kinds"]:
                        tot["kinds_long"][k] = tot["kinds_long"].get(k, 0) + 1
                print("BOX %-26s ord=%d born=%d bot=%d at=%s r=%d-%d n=%d end=%s first=%s sides=%s" % (
                    base, x["ord"], x["born"], bid, x["q"], x["r0"], x["r0"] + x["n"] - 1, x["n"], x["end"], "/".join(x["first"]),
                    ",".join("%s:%d" % kv for kv in sorted(x["kinds"].items()))))
            else:
                tot["still"] += 1
                mo = min(x["open"]) if x["open"] else -1
                if mo == 0:
                    tot["still_closed"] += 1
                print("STILL %-26s bot=%d at=%s r=%d n=%d end=%s min_open=%d" % (base, bid, x["q"], x["r0"], x["n"],
                                                                                 x["end"], mo))
    print("TOTAL games=%d boxes=%d box_rounds=%d boxes>=3r=%d" % (tot["games"], tot["box"], tot["box_rounds"],
                                                                 tot["box_long"]))
    print("box ends (all):", tot["end"], " (>=3 rounds):", tot["end_long"])
    print("blocker kinds, boxes with that kind on a side (all):",
          dict(sorted(tot["kinds"].items(), key=lambda kv: -kv[1])))
    print("blocker kinds (boxes >= 3 rounds):", dict(sorted(tot["kinds_long"].items(), key=lambda kv: -kv[1])))
    print("boxes >= 3 rounds by escape class (class, died in the box): all builders", sorted(tot["cls"].items()))
    print("  first-born builder (the raider, RAID_IDX 1):", sorted(tot["cls_raider"].items()))
    print("still runs >= %d rounds on the enemy half: %d (closed ring at some round of the run: %d)" % (
        STILL, tot["still"], tot["still_closed"]))


main()
