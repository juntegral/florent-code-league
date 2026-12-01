"""v105: would v104 arm H's healer-first target show up in the server's sognefjord seat A games? (docs/build-v105-...)
Per game (scoreboard rows: sognefjord, our seat A, version >= V, replay in the scout folder): the rounds where an enemy
builder stands within r^2 98 of my core tile (2,11) (icpt.py measures from b.core_xy()) orthogonally beside a damaged
enemy building (hp below its first seen hp) - H's "healer" - and of those the rounds where one of my builders is within
r^2 20 (BUILDER_BOT_VISION_RADIUS_SQ) of it (H's builder could see it). Also the same without the damage condition
(lingering enemy builder within r^2 50 = arm I's r2). Prints the first such round and counts per game.
  python3 -I srvheal105.py [V] [REPLAY_DIR] [--all]     (--all: every map and seat, losses only, per-cell counts)"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402

V = int(sys.argv[1]) if len(sys.argv) > 1 else 60
R = sys.argv[2] if len(sys.argv) > 2 else \
    "/tmp/claude-0/-home-user-florent-code-league/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent/replays"
CORE = (2, 11)
CORES = {"aland": ((3, 3), (27, 27)), "andoya": ((2, 5), (20, 5)), "dovre": ((2, 2), (27, 27)), "fano": ((3, 3), (11, 11)),
         "gotland": ((2, 2), (32, 32)), "hallands": ((1, 1), (28, 28)), "heimaey": ((3, 5), (21, 13)),
         "lofoten": ((1, 1), (25, 25)), "samso": ((3, 5), (21, 19)), "senja": ((18, 3), (18, 21)),
         "sognefjord": ((2, 11), (32, 11)), "tjorn": ((3, 13), (17, 13))}   # = v104 mk104.py CORE
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


def one(path, us, CORE=CORE):
    rp = D.read_replay(path)
    th = "B" if us == "A" else "A"
    ents, pos, occ, hp, hp0 = {}, {}, {}, {}, {}
    heal_r, seen_r, near_r, near_seen_r = [], [], [], []
    for r, turn in enumerate(rp.get("turns", [])):
        for u in turn.get("updates", []):
            if "place_entity" in u:
                e = u["place_entity"].get("entity", {})
                k = D._kind_of(e)
                if k is None:
                    continue
                x, y = D._pos(e.get("position"))
                ents[e["id"]] = (D.team_name(e.get("team", 0)), k)
                pos[e["id"]] = (x, y)
                hp[e["id"]] = e.get("hp", 0)
                hp0[e["id"]] = e.get("hp", 0)
                if k not in ("builder_bot", "core"):
                    occ[(x, y)] = e["id"]
            elif "move_builder_bot" in u:
                m = u["move_builder_bot"]
                if m.get("id") in pos:
                    pos[m["id"]] = D._pos(m.get("to"))
            elif "update_hp" in u:
                h = u["update_hp"]
                if h.get("id") in hp:
                    hp[h["id"]] += h.get("delta", 0)
            elif "remove_entity" in u:
                i = u["remove_entity"].get("id", 0)
                ents.pop(i, None)
                p = pos.pop(i, None)
                if p and occ.get(p) == i:
                    del occ[p]
        mine = [pos[i] for i, (t, k) in ents.items() if t == us and k == "builder_bot" and i in pos]
        hl = nr = False
        hs = ns = False
        for i, (t, k) in ents.items():
            if t != th or k != "builder_bot" or i not in pos:
                continue
            x, y = pos[i]
            d2 = (x - CORE[0]) ** 2 + (y - CORE[1]) ** 2
            see = any((x - a) ** 2 + (y - b) ** 2 <= 20 for a, b in mine)
            if d2 <= 50:
                nr = True
                ns = ns or see
            if d2 <= 98:
                for dx, dy in N4:
                    b = occ.get((x + dx, y + dy))
                    if b is not None and ents.get(b, ("",))[0] == th and hp.get(b, 0) < hp0.get(b, 0):
                        hl = True
                        hs = hs or see
                        break
        if hl:
            heal_r.append(r)
        if hs:
            seen_r.append(r)
        if nr:
            near_r.append(r)
        if ns:
            near_seen_r.append(r)
    f = lambda L: (L[0] if L else None, len(L))  # noqa: E731
    return f(heal_r), f(seen_r), f(near_r), f(near_seen_r)


rows = [json.loads(x) for x in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl"))]
if "--all" in sys.argv:     # every cell: losses v V+ with a replay; per cell the games with a seen healer / seen r2 50 visitor
    import collections
    cell = collections.defaultdict(list)
    for d in rows:
        if d.get("map") in CORES and int(d.get("version") or 0) >= V and not d.get("result") and \
                os.path.exists(os.path.join(R, d["gid"] + ".replay26")):
            cell[(d["map"], d["seat"])].append(d)
    print("cell | losses | healer seen by my builder (games, first-round median) | r2 50 visitor seen (games, median first)")
    for (m, st), L in sorted(cell.items()):
        core = CORES[m][0 if st == "A" else 1]
        hs, ns = [], []
        for d in L:
            a, b, c, e = one(os.path.join(R, d["gid"] + ".replay26"), st, core)
            if b[0] is not None:
                hs.append(b[0])
            if e[0] is not None:
                ns.append(e[0])
        med = lambda x: sorted(x)[len(x) // 2] if x else None  # noqa: E731
        print("%s %s | %d | %d r%s | %d r%s" % (m, st, len(L), len(hs), med(hs), len(ns), med(ns)), flush=True)
    sys.exit(0)
rows = [d for d in rows if d.get("map") == "sognefjord" and d.get("seat") == "A" and int(d.get("version") or 0) >= V]
print("gid opp ver us_result rounds | healer (first, rounds) | healer seen by my builder | enemy builder r2<=50 | seen")
for d in rows:
    p = os.path.join(R, d["gid"] + ".replay26")
    if not os.path.exists(p):
        continue
    a, b, c, e = one(p, "A")
    print(d["gid"][:8], d["gid"][-1], d["opp"], d["version"], "W" if d["result"] else "L", d["rounds"], "|", a, "|", b, "|", c, "|", e)
