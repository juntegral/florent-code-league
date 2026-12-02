"""Raid placement study (docs/build-v16-2026-12-02.md 8, study table): one rule per arm (raid.RAID_MODE), the same games
(map, seat, opponent, seed) in every arm, compared with the NONE arm (raider walks, builds nothing).

  python3 -I experiments/2026-12-02-v16/raidstudy.py STUDY_DIR ARM [ARM ...]      (STUDY_DIR/out_st_<ARM>/)

Per placement of the raider (DL RAID.spike / RAID.wall / RAID.sent of our team): round bucket (<50, 50-149, >=150),
enemy Ti collected over the next 50 and 100 rounds minus the same window in the NONE game (negative = the enemy earned
less), our Ti spent (the cost on the DL line), the piece's life (rounds until removed, cut at the game end), enemy
builder actions it drew within 50 rounds (enemy heals on the tiles it threatens + enemy builder attacks on it).
Per arm: wins, enemy Ti collected at r100 / r200 vs NONE, the raider's survival at r100 / r200.
Prints one table row per (arm, kind, bucket) and one row per arm."""
import glob
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402

D8 = ((0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1))
FACE = {"north": 0, "northeast": 1, "east": 2, "southeast": 3, "south": 4, "southwest": 5, "west": 6, "northwest": 7}
base = sys.argv[1]
arms = sys.argv[2:]


def results(arm):
    out = {}
    for ln in open(os.path.join(base, "out_st_%s" % arm, "results.txt")):
        f = ln.split()
        if f:
            out[f[0]] = f[1] == "W"
    return out


def coll(d, team):
    return [row[team]["titanium_collected"] for row in d["rounds"]]


def at(series, r):
    return series[min(r, len(series) - 1)]


cache = {}


def load(arm, name):
    k = (arm, name)
    if k not in cache:
        rp = os.path.join(base, "out_st_%s" % arm, name + ".r26")
        d = decode.decode(rp)
        ov = decode.overlays(rp)
        cache[k] = (d, ov)
    return cache[k]


def placements(d, ov, seat):
    out = []
    for r, uid, text in ov["stdout"]:
        if str(ov["team"].get(uid)).upper() not in (seat, "TEAM." + seat):
            continue
        for ln in text.splitlines():
            p = ln.split()
            if len(p) > 6 and p[0] == "DL" and p[3] in ("RAID.spike", "RAID.wall", "RAID.sent"):
                x, y = int(p[5].strip("(,")), int(p[6].strip(")"))
                cost = 0
                for q in p:
                    if q.startswith("cost="):
                        cost = int(q[5:])
                out.append((int(p[1]), p[3][5:], x, y, cost, int(p[2])))
    return out


def first_pick(ov, seat):
    """Round of the raider's first RAID.pick: it knows an enemy piece worth a structure (it has reached their lines)."""
    best = None
    for r, uid, text in ov["stdout"]:
        if str(ov["team"].get(uid)).upper() not in (seat, "TEAM." + seat):
            continue
        for ln in text.splitlines():
            p = ln.split()
            if len(p) > 3 and p[0] == "DL" and p[3] == "RAID.pick":
                if best is None or int(p[1]) < best:
                    best = int(p[1])
    return best


def threat_tiles(d, kind, x, y, r0):
    if kind == "spike":
        return {(x + dx, y + dy) for dx, dy in D8}
    if kind == "sent":
        face = None
        for e in d["events"]:
            if e[0] >= r0 and e[1] == "fire" and e[3] == "sentinel" and (e[4], e[5]) == (x, y):
                tx, ty = e[6] - x, e[7] - y
                face = (0 if tx == 0 else (1 if tx > 0 else -1), 0 if ty == 0 else (1 if ty > 0 else -1))
                break
        if face is None:
            return set()
        n = 4 if face[0] and face[1] else 5
        return {(x + face[0] * j, y + face[1] * j) for j in range(1, n + 1)}
    return set()


rows = {}
armrow = {}
for arm in arms:
    res = results(arm)
    none = results("NONE")
    agg = {"n": 0, "w": 0, "w_none": 0, "e100": 0.0, "e150": 0.0, "e200": 0.0, "alive100": 0, "alive200": 0, "fired": 0,
           "pick": 0, "npick": 0, "first": 0}
    for name in sorted(res):
        if name not in none:
            continue
        seat = name.split("_")[-3]
        them = "B" if seat == "A" else "A"
        d, ov = load(arm, name)
        dn, _ = load("NONE", name)
        ea, en = coll(d, them), coll(dn, them)
        agg["n"] += 1
        agg["w"] += res[name]
        agg["w_none"] += none[name]
        agg["e100"] += at(ea, 100) - at(en, 100)
        agg["e150"] += at(ea, 150) - at(en, 150)
        agg["e200"] += at(ea, 200) - at(en, 200)
        pl = placements(d, ov, seat)
        fp = first_pick(ov, seat)
        if fp is not None:
            agg["pick"] += fp
            agg["npick"] += 1
        raider = pl[0][5] if pl else None
        died = None
        if raider is not None:
            agg["fired"] += 1
            agg["first"] += pl[0][0]
            for e in d["events"]:
                if e[1] == "remove" and e[4] == "builder_bot" and e[2] == raider:
                    died = e[0]
                    break
            agg["alive100"] += died is None or died > 100
            agg["alive200"] += died is None or died > 200
        end = d["result"]["turns"]
        for (r0, kind, x, y, cost, uid) in pl:
            b = "<50" if r0 < 50 else "50-149" if r0 < 150 else ">=150"
            k = (arm, kind, b)
            row = rows.setdefault(k, {"n": 0, "d50": 0.0, "d100": 0.0, "n100": 0, "cost": 0, "life": 0, "drawn": 0})
            row["n"] += 1
            row["d50"] += (at(ea, r0 + 50) - at(ea, r0)) - (at(en, r0 + 50) - at(en, r0))
            if r0 + 100 <= min(end, dn["result"]["turns"]):
                row["n100"] += 1
                row["d100"] += (at(ea, r0 + 100) - at(ea, r0)) - (at(en, r0 + 100) - at(en, r0))
            row["cost"] += cost
            life = end - r0
            for e in d["events"]:
                if e[0] > r0 and e[1] == "remove" and e[3] == seat and (e[5], e[6]) == (x, y):
                    life = e[0] - r0
                    break
            row["life"] += life
            tt = threat_tiles(d, kind, x, y, r0)
            drawn = 0
            for e in d["events"]:
                if not (r0 <= e[0] < r0 + 50) or e[3] != them:
                    continue
                if e[1] == "heal" and (e[6], e[7]) in tt:
                    drawn += 1
                elif e[1] == "attack" and (e[6], e[7]) == (x, y):
                    drawn += 1
            row["drawn"] += drawn
    armrow[arm] = agg

print("| arm | kind | when | placements | enemy Ti next 50 vs NONE (mean) | next 100 (mean, n) | our Ti per piece | "
      "life (mean rounds) | enemy builder actions drawn / 50 rounds |")
print("|---|---|---|---|---|---|---|---|---|")
for k in sorted(rows):
    v = rows[k]
    n = v["n"]
    print("| %s | %s | %s | %d | %+.0f | %s | %.0f | %.0f | %.1f |" % (
        k[0], k[1], k[2], n, v["d50"] / n, ("%+.0f (%d)" % (v["d100"] / v["n100"], v["n100"])) if v["n100"] else "-",
        v["cost"] / n, v["life"] / n, v["drawn"] / n))
print()
print("| arm | games | wins (NONE) | raider placed | first pick / first placement (mean round) | enemy Ti r100 / r150 / "
      "r200 vs NONE | raider alive r100 / r200 |")
print("|---|---|---|---|---|---|---|")
for arm in arms:
    a = armrow[arm]
    n = a["n"] or 1
    f = a["fired"] or 1
    print("| %s | %d | %d (%d) | %d | %s / %s | %+.0f / %+.0f / %+.0f | %d%% / %d%% |" % (
        arm, a["n"], a["w"], a["w_none"], a["fired"], ("%.0f" % (a["pick"] / a["npick"])) if a["npick"] else "-",
        ("%.0f" % (a["first"] / a["fired"])) if a["fired"] else "-", a["e100"] / n, a["e150"] / n, a["e200"] / n,
        100 * a["alive100"] // f, 100 * a["alive200"] // f))
