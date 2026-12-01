"""v91: compact per-game extract of every decoded server game vs the top teams (ver >= 55, ops/scoreboard_rows.jsonl,
replays in the scout cache R). One JSON line per game to OUT:
  estr  enemy structures born on our half (spike / sentinel / gunner / launcher / mine): kind x y born died, shots at our
        things, our deaths within N rounds after its birth inside its reach (our harvester / conveyor / splitter / builder
        deaths), core-damage events in N rounds when our core is in its reach
  ours  tiles our own non-mine buildings stood on (born <= 400) -> first round; tiles a claim mine must never take
  intr  enemy builders that entered our half: born, entry round / tile, thrown?, path tiles on our half, first round any
        of ours damaged it, death round, what it built on our half, our Ti / ammo at entry and the max while it stayed
Our half = tiles strictly nearer our core centre than theirs (any symmetry). us W/L comes from the replay winner vs our
seat and is checked against the scoreboard row (row_result).
  python3 -I ext91.py OUT [N=30] [PAR=4]"""
import json
import os
import sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402

R = "/tmp/claude-0/-home-user-florent-code-league/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent/replays"
N = int(sys.argv[2]) if len(sys.argv) > 2 else 30
REACH = {"spike": 2, "sentinel": 32, "gunner": 13, "launcher": 8, "mine": 0}
EK = ("spike", "sentinel", "gunner", "launcher", "mine")
OURK = ("harvester", "conveyor", "splitter", "builder_bot")


def ver(r):
    try:
        return int(str(r.get("ver")).lstrip("v"))
    except Exception:
        return -1


def one(row):
    f = "%s/%s_game_%s.replay26" % (R, row["match_id"], row["game"])
    try:
        d = decode.decode(f, with_entities=True)
    except Exception as ex:
        return {"gid": row["gid"], "err": str(ex)[:100]}
    us = row["seat"]
    th = "B" if us == "A" else "A"
    cores = {c["team"]: c["pos"] for c in d["header"]["cores"]}
    uc, ec = cores[us], cores[th]
    ucx, ucy = uc[0] + 0.5, uc[1] + 0.5
    ecx, ecy = ec[0] + 0.5, ec[1] + 0.5

    def half(x, y):
        return (x - ucx) ** 2 + (y - ucy) ** 2 < (x - ecx) ** 2 + (y - ecy) ** 2

    res = d["result"]
    uswin = res.get("winner") == us
    rounds = d["rounds"]
    life = d["lifetimes"]
    ev = d["events"]
    deaths = []
    for e in life:
        if e["team"] == us and e["kind"] in OURK and e["died"] is not None:
            if e["kind"] == "builder_bot":
                deaths.append((e["died"], e["kind"], e.get("last_x", e["x"]), e.get("last_y", e["y"])))
            else:
                deaths.append((e["died"], e["kind"], e["x"], e["y"]))
    coredmg = [x[0] for x in ev if x[1] == "damage" and x[3] == us and x[4] == "core" and x[7] < 0]
    fires = {}
    for x in ev:
        if x[1] == "fire" and x[2] == th:
            fires.setdefault((x[4], x[5]), []).append((x[0], x[6], x[7]))
    ours = {}
    for e in life:
        if e["team"] == us and e["kind"] not in ("builder_bot", "core", "mine") and e["born"] <= 400:
            t = "%d,%d" % (e["x"], e["y"])
            ours[t] = min(ours.get(t, 9999), e["born"])
    estr = []
    for e in life:
        if e["team"] != th or e["kind"] not in EK or not half(e["x"], e["y"]):
            continue
        x, y, b, dd = e["x"], e["y"], e["born"], e["died"]
        rr = REACH[e["kind"]]
        harm = [k for (r, k, a, c) in deaths if b <= r <= b + N and (a - x) ** 2 + (c - y) ** 2 <= max(rr, 2)]
        cd = 0
        if e["kind"] in ("sentinel", "gunner", "spike"):
            nx, ny = min(max(x, uc[0]), uc[0] + 1), min(max(y, uc[1]), uc[1] + 1)
            if (nx - x) ** 2 + (ny - y) ** 2 <= rr:
                cd = sum(1 for r in coredmg if b <= r <= b + N)
        shots = sum(1 for (r, tx, ty) in fires.get((x, y), []) if r >= b and (dd is None or r <= dd) and (tx, ty) != (x, y))
        estr.append([e["kind"], x, y, b, dd, shots, harm, cd])
    builds = {}
    for x in ev:
        if x[1] == "build_action" and x[3] == th:
            builds.setdefault(x[2], []).append((x[0], x[6], x[7]))
    placed = {}
    for x in ev:
        if x[1] == "place" and x[3] == th:
            placed[(x[0], x[5], x[6])] = x[4]
    dmg_on = {}
    for x in ev:
        if x[1] == "damage" and x[3] == th and x[4] == "builder_bot" and x[7] < 0:
            dmg_on.setdefault(x[2], []).append(x[0])
    mine_kills = {x[3]: x[0] for x in ev if x[1] == "mine"}
    intr = []
    for e in life:
        if e["team"] != th or e["kind"] != "builder_bot":
            continue
        path = [[e["born"], e["x"], e["y"]]] + e.get("path", [])
        ent = None
        tiles = []
        prev = None
        thrown = False
        for (r, x, y) in path:
            if half(x, y):
                if ent is None:
                    ent = (r, x, y)
                    thrown = prev is not None and abs(prev[0] - x) + abs(prev[1] - y) > 2
                if not tiles or tiles[-1][1:] != [x, y]:
                    tiles.append([r, x, y])
            prev = (x, y)
        if ent is None:
            continue
        r0 = ent[0]
        fd = [r for r in dmg_on.get(e["id"], []) if r >= r0]
        bl = []
        for (r, x, y) in builds.get(e["id"], []):
            if r >= r0 and half(x, y):
                bl.append([r, placed.get((r, x, y), "?"), x, y])
        dd = e["died"]
        end = dd if dd is not None else len(rounds) - 1
        ti0 = rounds[min(r0, len(rounds) - 1)][us]
        stay = [rounds[r][us] for r in range(r0, min(end, len(rounds) - 1) + 1)]
        intr.append({"born": e["born"], "entry": list(ent), "thrown": thrown, "n_tiles": len(tiles), "tiles": tiles[:60],
                     "first_dmg": fd[0] if fd else None, "died": dd, "mine_kill": mine_kills.get(e["id"]),
                     "built": bl, "ti0": ti0.get("titanium"), "ammo0": ti0.get("ammo"),
                     "ti_max": max(s.get("titanium", 0) for s in stay) if stay else None,
                     "ammo_max": max(s.get("ammo", 0) for s in stay) if stay else None})
    harv150 = rounds[min(150, len(rounds) - 1)][us]["kinds"].get("harvester", 0)
    return {"gid": row["gid"], "map": row["map"], "seat": us, "opp": row["opp"], "ver": ver(row), "uswin": uswin,
            "row_result": row["result"], "rounds": len(rounds) - 1, "cond": res.get("win_condition"), "ucore": uc,
            "ecore": ec, "W": d["header"]["width"], "H": d["header"]["height"], "harv150": harv150,
            "ti_end": [res.get("%s_titanium_collected" % us.lower()), res.get("%s_titanium_collected" % th.lower())],
            "estr": estr, "ours": ours, "intr": intr}


def main():
    out = sys.argv[1]
    par = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    rows = [json.loads(l) for l in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl"))]
    seen, todo = set(), []
    for r in rows:
        if ver(r) < 55 or r["gid"] in seen:
            continue
        seen.add(r["gid"])
        if os.path.exists("%s/%s_game_%s.replay26" % (R, r["match_id"], r["game"])):
            todo.append(r)
    with Pool(par) as p, open(out, "w") as fo:
        for rec in p.imap_unordered(one, todo, chunksize=4):
            fo.write(json.dumps(rec) + "\n")
    print(len(todo), "games ->", out)


if __name__ == "__main__":
    main()
