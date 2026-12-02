#!/usr/bin/env python3
"""Scene atlas extractor (docs/scenes-*-2026-12-02.md): one compact JSON line per server game of ours against a team.

  python3 -I scene_ext.py OUT.jsonl TEAM [TEAM...] [--index FILELIST] [--dl DIR] [--min-ver N]

Games come from ops/scoreboard_rows.jsonl (match, game, map, our seat, result, our server version); held-out pairs are
skipped (tools/replay/holdout.py) and ops/cache/match_info* is never read. A replay is read from FILELIST (paths of
already downloaded <match>_game_<g>.replay26 files) or, if missing, downloaded into DIR with `fcode match replay` and
deleted right after decoding. Games already in OUT are skipped (resume after a restart).

Per game: Ti collected curves; every enemy non-builder entity (kind, born, tile, died, Chebyshev distance to OUR core
block, the kills and core damage it made, heals it got from its own builders); every enemy builder (birth, moves,
landings = moves longer than 1, stands >= 5 rounds, builds by tile and kind, attacks, heals); our losses with killer; our
builders (death tile, killer, deepest point toward their core); first core damage and core damage by source tile."""
import json
import os
import subprocess
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402
from holdout import Holdout  # noqa: E402

FCODE = os.path.join("/home/user/florent-code-league", ".venv", "bin", "fcode")
SAMPLE = (50, 100, 150, 200, 300, 500, 750)
HARM = ("spike", "sentinel", "gunner", "barrier", "mine", "launcher")


def cb(x, y, c):
    """Chebyshev distance from (x, y) to the 2x2 core block with top-left c."""
    dx = 0 if c[0] <= x <= c[0] + 1 else min(abs(x - c[0]), abs(x - c[0] - 1))
    dy = 0 if c[1] <= y <= c[1] + 1 else min(abs(y - c[1]), abs(y - c[1] - 1))
    return max(dx, dy)


def ch(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def extract(path, us):
    d = D.decode(path, with_entities=True)
    th = "B" if us == "A" else "A"
    cores = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
    C, E = cores[us], cores[th]
    life = d["lifetimes"]
    ev = d["events"]
    rounds = d["rounds"]
    n = len(rounds)
    byid = {l["id"]: l for l in life}

    def alive_at(tile, team, r):
        for l in tiles.get(tile, ()):
            if l["team"] == team and l["born"] <= r and (l["died"] is None or l["died"] >= r):
                return l
        return None
    tiles = defaultdict(list)
    for l in life:
        if l["kind"] not in ("builder_bot", "core"):
            tiles[(l["x"], l["y"])].append(l)
    # builder position per round (for attack / heal sources we have the tile in the event)
    fires = defaultdict(list)  # round -> [(team, kind, from, to, shooter_id)]
    attacks = defaultdict(list)  # round -> [(team, builder_id, from, to)]
    mines = defaultdict(list)  # round -> [(pos, victim_id, mine_id)]
    builds = defaultdict(list)  # builder id -> [(r, tx, ty)]
    heals = []  # (r, team, builder id, bx, by, tx, ty)
    for e in ev:
        k = e[1]
        if k == "fire":
            sh = alive_at((e[4], e[5]), e[2], e[0])
            fires[e[0]].append((e[2], e[3], (e[4], e[5]), (e[6], e[7]), sh["id"] if sh else None))
        elif k == "attack":
            attacks[e[0]].append((e[3], e[2], (e[4], e[5]), (e[6], e[7])))
        elif k == "mine":
            mines[e[0]].append(((e[4], e[5]), e[3], e[2]))
        elif k == "build_action":
            builds[e[2]].append((e[0], e[6], e[7]))
        elif k == "heal":
            heals.append((e[0], e[3], e[2], e[4], e[5], e[6], e[7]))
    # damage attribution: each damage event to a team-T entity -> shooter (id or "b<builder id>" or "mine") of the other team
    dmg_by = defaultdict(lambda: defaultdict(int))  # shooter key -> victim kind -> damage
    last_hit = {}  # victim id -> (round, shooter key, shooter kind, shooter tile)
    core_dmg = defaultdict(int)  # (shooter kind, tile) -> damage to our core
    core_first = None
    for e in ev:
        if e[1] != "damage":
            continue
        r, vid, vteam, vkind, vx, vy, dd = e[0], e[2], e[3], e[4], e[5], e[6], -e[7]
        if vkind == "builder_bot":
            lv = byid.get(vid)
            vt = (lv["last_x"], lv["last_y"]) if lv else (vx, vy)
            # position at r: walk path
            if lv:
                vt = (lv["x"], lv["y"])
                for q in lv.get("path", []):
                    if q[0] > r:
                        break
                    vt = (q[1], q[2])
        else:
            vt = (vx, vy)
        other = "B" if vteam == "A" else "A"
        src = None
        blk = [(vt[0] + a, vt[1] + b) for a in (0, 1) for b in (0, 1)] if vkind == "core" else [vt]
        for f in fires.get(r, ()):
            if f[0] == other and f[3] in blk:
                src = (f[4], f[1], f[2])
                break
        if src is None:
            for f in fires.get(r, ()):
                if f[0] == other and f[1] == "spike" and min(ch(f[2], t) for t in blk) <= 1:
                    src = (f[4], f[1], f[2])
                    break
        if src is None:
            for a in attacks.get(r, ()):
                if a[0] == other and a[3] in blk:
                    src = ("b%d" % a[1], "builder", a[2])
                    break
        if src is None:
            for m in mines.get(r, ()):
                if m[1] == vid or m[0] == vt:
                    src = ("m%d" % m[2], "mine", m[0])
                    break
        if src is None:
            src = (None, "?", None)
        dmg_by[src[0]][vkind] += dd
        last_hit[vid] = (r, src[0], src[1], src[2])
        if vteam == us and vkind == "core":
            core_dmg[(src[1], tuple(src[2]) if src[2] else None)] += dd
            if core_first is None:
                core_first = (r, src[1], list(src[2]) if src[2] else None)
    kills_by = defaultdict(lambda: defaultdict(int))
    for l in life:
        if l["died"] is None or l["died"] >= n - 1 or l["kind"] == "core":
            continue
        h = last_hit.get(l["id"])
        if h and h[0] >= l["died"] - 1:
            kills_by[h[1]][l["kind"]] += 1

    def side(x, y):
        a, b = cb(x, y, C), cb(x, y, E)
        return "u" if a < b else ("t" if b < a else "m")
    place_at = {}
    for l in life:
        place_at[(l["born"], l["x"], l["y"])] = l
    out = {"C": list(C), "E": list(E), "n": n, "W": d["header"]["width"], "H": d["header"]["height"],
           "win": d["result"]["winner"], "cond": d["result"]["win_condition"]}
    out["ti"] = {str(r): [rounds[r][us]["titanium_collected"], rounds[r][th]["titanium_collected"]] for r in SAMPLE if r < n}
    out["ti"]["end"] = [rounds[-1][us]["titanium_collected"], rounds[-1][th]["titanium_collected"]]
    out["hp"] = {str(r): rounds[r][us]["core_hp"] for r in (100, 200, 300, 500) if r < n}
    out["hp"]["end"] = rounds[-1][us]["core_hp"]
    out["hpE"] = rounds[-1][th]["core_hp"]
    out["core_first"] = core_first
    out["core_dmg"] = sorted(([k[0], list(k[1]) if k[1] else None, v] for k, v in core_dmg.items()), key=lambda x: -x[2])
    # enemy non-builder entities (harmful kinds anywhere; harvesters as the expansion order)
    tb = []
    hv = []
    for l in life:
        if l["team"] != th or l["kind"] in ("builder_bot", "core", "conveyor", "splitter"):
            continue
        if l["kind"] == "harvester":
            hv.append([l["born"], l["x"], l["y"], l["died"]])
            continue
        kb = kills_by.get(l["id"], {})
        tb.append({"k": l["kind"], "b": l["born"], "x": l["x"], "y": l["y"], "d": l["died"], "dC": cb(l["x"], l["y"], C),
                   "s": side(l["x"], l["y"]), "kill": dict(kb), "dmg": dict(dmg_by.get(l["id"], {}))})
    out["tb"] = tb
    out["hv"] = sorted(hv)[:20]
    out["ohv"] = sorted([l["born"], l["x"], l["y"], l["died"]] for l in life if l["team"] == us and l["kind"] == "harvester")[:20]
    # enemy builders
    hb = defaultdict(list)
    for h in heals:
        hb[h[2]].append(h)
    bb = []
    for l in life:
        if l["kind"] != "builder_bot":
            continue
        path = [[l["born"], l["x"], l["y"]]] + [list(q) for q in l.get("path", [])]
        lands = []
        stands = []
        for i in range(1, len(path)):
            if abs(path[i][1] - path[i - 1][1]) + abs(path[i][2] - path[i - 1][2]) > 1:
                lands.append(path[i])
        end = l["died"] if l["died"] is not None else n
        for i in range(len(path)):
            r1 = path[i + 1][0] if i + 1 < len(path) else end
            if r1 - path[i][0] >= 5:
                stands.append([path[i][0], r1, path[i][1], path[i][2]])
        bl = []
        for (r, tx, ty) in builds.get(l["id"], []):
            p = place_at.get((r, tx, ty)) or place_at.get((r + 1, tx, ty))
            bl.append([r, p["kind"] if p else "?", tx, ty])
        hl = []
        for h in hb.get(l["id"], []):
            t = alive_at((h[5], h[6]), l["team"], h[0])
            hl.append([h[0], h[5], h[6], t["kind"] if t else "core?"])
        at = []
        for r, lst in attacks.items():
            for a in lst:
                if a[1] == l["id"]:
                    t = alive_at(a[3], us if l["team"] == th else th, r)
                    at.append([r, a[3][0], a[3][1], t["kind"] if t else ("core" if cb(a[3][0], a[3][1], E if l["team"] == us else C) == 0 else "?")])
        at.sort()
        h = last_hit.get(l["id"]) if l["died"] is not None and l["died"] < n - 1 else None
        row = {"id": l["id"], "b": l["born"], "d": l["died"], "x0": l["x"], "y0": l["y"], "lx": l["last_x"], "ly": l["last_y"],
               "lands": lands, "stands": stands, "builds": bl, "heals": hl, "att": at[:200],
               "kb": [h[2], list(h[3]) if h[3] else None] if h else None,
               "minC": min(cb(p[1], p[2], C) for p in path), "minE": min(cb(p[1], p[2], E) for p in path)}
        if l["team"] == th:
            # first round within 6 of our core block, and the path on our half (compressed)
            row["in6"] = next(([p[0], p[1], p[2]] for p in path if cb(p[1], p[2], C) <= 6), None)
            row["path"] = [p for p in path if side(p[1], p[2]) != "t"][:400]
            bb.append(row)
        else:
            row.pop("heals")
            row["path_th"] = [p for p in path if side(p[1], p[2]) == "t"][:200]
            out.setdefault("ob", []).append(row)
    out["bb"] = bb
    # our non-builder losses (killer attributed)
    lost = []
    for l in life:
        if l["team"] != us or l["kind"] in ("builder_bot", "core") or l["died"] is None or l["died"] >= n - 1:
            continue
        h = last_hit.get(l["id"])
        if h and h[0] >= l["died"] - 1:
            lost.append([l["kind"], l["born"], l["x"], l["y"], l["died"], h[2], list(h[3]) if h[3] else None])
        else:
            lost.append([l["kind"], l["born"], l["x"], l["y"], l["died"], "self", None])
    out["lost"] = lost
    # our turrets / mines (where and what they did)
    our_t = []
    for l in life:
        if l["team"] != us or l["kind"] not in HARM:
            continue
        our_t.append([l["kind"], l["born"], l["x"], l["y"], l["died"], side(l["x"], l["y"]),
                      dict(kills_by.get(l["id"], {})), (last_hit.get(l["id"]) or (None, None, None, None))[2]
                      if l["died"] is not None and l["died"] < n - 1 else None])
    out["ot"] = our_t
    return out


def main():
    a = sys.argv[1:]
    out = a[0]
    teams = []
    idx_f = None
    dl = None
    minv = 0
    i = 1
    while i < len(a):
        if a[i] == "--index":
            idx_f = a[i + 1]
            i += 2
        elif a[i] == "--dl":
            dl = a[i + 1]
            i += 2
        elif a[i] == "--min-ver":
            minv = int(a[i + 1])
            i += 2
        else:
            teams.append(a[i])
            i += 1
    idx = {}
    if idx_f:
        for p in open(idx_f):
            p = p.strip()
            if p:
                idx.setdefault(os.path.basename(p)[:-len(".replay26")], p)
    done = set()
    if os.path.exists(out):
        for line in open(out):
            try:
                done.add(json.loads(line)["gid"])
            except ValueError:
                pass
    h = Holdout(ROOT)
    rows = [json.loads(l) for l in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl"))]
    seen = set()
    todo = []
    for r in rows:
        if r.get("opp") not in teams or "match_id" not in r:
            continue
        v = r.get("version") or r.get("ver") or 0
        if v < minv:
            continue
        gid = "%s_game_%d" % (r["match_id"], r["game"])
        if gid in seen or gid in done:
            continue
        seen.add(gid)
        if h.why(r["match_id"], r["map"], r.get("opp_id")):
            continue
        todo.append((r, gid, v))
    print("todo", len(todo), file=sys.stderr)
    f = open(out, "a")
    for r, gid, v in todo:
        p = idx.get(gid)
        tmp = None
        if not p and dl:
            os.makedirs(dl, exist_ok=True)
            tmp = os.path.join(dl, gid + ".replay26")
            subprocess.run([FCODE, "match", "replay", r["match_id"], "--game", str(r["game"]), "--output", tmp],
                           cwd="/home/user/florent-code-league", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           timeout=180)
            p = tmp if os.path.isfile(tmp) and os.path.getsize(tmp) > 0 else None
        if not p:
            print("noreplay", gid, file=sys.stderr)
            continue
        try:
            x = extract(p, r["seat"])
        except Exception as e:  # noqa
            print("error", gid, repr(e)[:200], file=sys.stderr)
            x = None
        if tmp and os.path.exists(tmp):
            os.remove(tmp)
        if x is None:
            continue
        x.update({"gid": gid, "team": r["opp"], "map": r["map"], "us": r["seat"], "mid": r["match_id"], "g": r["game"],
                  "ver": v, "res": r["result"]})
        f.write(json.dumps(x, separators=(",", ":")) + "\n")
        f.flush()


if __name__ == "__main__":
    main()
