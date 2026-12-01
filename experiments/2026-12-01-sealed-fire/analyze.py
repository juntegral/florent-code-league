"""Sealed maps (inari, oresund, varanger): (1) cross-pit sentinel/gunner reach on TF's real builds, (2) economy benchmark per team.
python3 -I experiments/2026-12-01-sealed-fire/analyze.py > out.txt   (match_info is read inside, never printed)
Sentinel rule (docs/florent-docs.md:1092, rules-audit g3/g8, F1): 8 rays, cardinal 5 tiles, diagonal 4 (r2<=32), ignores walls/void/units.
Gunner: cardinal 3, diagonal 2 (r2<=13), blocked by walls."""
import collections, glob, gzip, json, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "mapgen")); sys.path.insert(0, os.path.join(ROOT, "tools"))
import mapcodec as mc
from mapid_build import board
D8 = [(1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)]
RAY = {"sentinel": (5, 4), "gunner": (3, 2)}
PUP = {"inari": "experiments/2026-12-01-v90-tf-inari-varanger/puppets/tfn_inari_%s.json.gz",
       "varanger": "experiments/2026-12-01-v90-tf-inari-varanger/puppets/tfn_varanger_%s.json.gz",
       "oresund": "experiments/2026-12-01-v83-tf-races/puppets/tf_oresund_%s.json.gz"}
ECON = {"harvester", "conveyor", "splitter"}

def walk(ok, w, h, s):
    seen = {s}; q = [s]
    while q:
        x, y = q.pop()
        for dx, dy in D8[:4]:
            n = (x+dx, y+dy)
            if 0 <= n[0] < w and 0 <= n[1] < h and n not in seen and ok(*n):
                seen.add(n); q.append(n)
    return seen

def reach_part():
    for name in ("inari", "oresund", "varanger"):
        m = mc.read(os.path.join(ROOT, "maps", name + ".map26"))
        w, h, g, cores = board(m)
        ok = lambda x, y: g[y][x] not in (mc.WALL, mc.VOID)
        cs = sorted(cores)  # (team,x,y)
        side = {}
        for t, x, y in cs:
            side[t] = walk(ok, w, h, (x, y))
        pup = {s: json.load(gzip.open(os.path.join(ROOT, PUP[name] % s))) for s in "AB"}
        # puppet _A: our seat A, TF at 'own'. TF builds on the side of core 'own'.
        tfb = {}  # side index -> {tile: kind}
        for s in "AB":
            p = pup[s]; own = tuple(p["own"])
            sid = [t for t, x, y in cs if (x, y) == own][0]
            tiles = {}
            for b in p["bots"]:
                for st in b["steps"]:
                    if st[1] == "build" and st[2] in ECON:
                        tiles[(st[3], st[4])] = st[2]
            tfb[sid] = tiles
        print("\n### %s %dx%d cores %s" % (name, w, h, [(t, x, y) for t, x, y in cs]))
        for src in sorted(side):
            dst = [t for t in side if t != src][0]
            ore = {(x, y) for (x, y) in side[dst] if g[y][x] == mc.TI}
            vore = {(x, y) for (x, y) in side[dst] if g[y][x] == mc.VOLT}
            econ = dict(tfb[dst])
            targets = {**{t: "ti_ore" for t in ore}, **{t: "v_ore" for t in vore}}
            targets.update(econ)
            nh = sum(1 for k in econ.values() if k == "harvester")
            for kind, (rc, rd) in RAY.items():
                hits = collections.defaultdict(set)  # target tile -> set of (turret tile, dir)
                best = {}
                for (x, y) in side[src]:
                    for dx, dy in D8:
                        L = rc if dx == 0 or dy == 0 else rd
                        got = []
                        for k in range(1, L+1):
                            tx, ty = x+dx*k, y+dy*k
                            if not (0 <= tx < w and 0 <= ty < h): break
                            if kind == "gunner" and g[ty][tx] == mc.WALL: break
                            if (tx, ty) in targets and (tx, ty) in side[dst]:
                                got.append((tx, ty))
                                if kind == "gunner": break
                        for t in got: hits[t].add((x, y, (dx, dy)))
                        if got: best[(x, y, (dx, dy))] = got
                reach = sorted(hits)
                byk = collections.Counter(targets[t] for t in reach)
                print("%s side%d->side%d: TF builds %d econ tiles (%d harvesters); %s reachable tiles %d: %s" % (kind, src, dst, len(econ), nh, kind, len(reach), dict(byk)))
                if reach:
                    top = sorted(best.items(), key=lambda kv: -len(kv[1]))[:3]
                    for (x, y, d), got in top:
                        print("   turret (%d,%d) dir %s hits %s" % (x, y, d, [(t, targets[t]) for t in got]))
                    print("   tiles:", [(t, targets[t]) for t in reach][:40])
                    print("   turret tile range:", sorted({(a, b) for t in reach for a, b, _ in hits[t]})[:6], "n=", len({(a, b) for t in reach for a, b, _ in hits[t]}))

def scale_part():
    for name in ("inari", "oresund", "varanger"):
        p = json.load(gzip.open(os.path.join(ROOT, PUP[name] % "A")))
        for R in (50, 100, 200):
            c = sum(1 for b in p["bots"] for st in b["steps"] if st[0] <= R and st[1] == "build" and st[2] in ("conveyor", "splitter", "barrier"))
            hv = sum(1 for b in p["bots"] for st in b["steps"] if st[0] <= R and st[1] == "build" and st[2] == "harvester")
            bb = sum(1 for b in p["bots"] if b["born"][0] <= R)
            sc = 1 + .01*c + .05*hv + .2*(bb-0)  # born includes spawned builders
            print("%s r%d: conv/spl %d harv %d builders %d scale %.2f -> sentinel %d Ti, gunner %d Ti, next-sentinel scale +20%%" % (name, R, c, hv, bb, sc, int(30*sc), int(20*sc)))

def econ_part():
    ver = json.load(open(os.path.join(ROOT, "ops/our_versions.json")))
    up = {int(k): v["uploaded"] for k, v in ver.items() if k.isdigit() and isinstance(v, dict) and v.get("uploaded")}
    print("v40 uploaded", up.get(40), "v70", up.get(70))
    rows = []
    for f in glob.glob(os.path.join(ROOT, "ops/features/*.json")):
        d = json.load(open(f))
        if d["map"] not in ("inari", "oresund", "varanger") or d["rounds"] != 1000: continue
        for s in "AB":
            f_ = d["features"][s]; t = d["teams"][s]
            rows.append(dict(map=d["map"], team=t["team_name"], ver=t["version"], col=f_["collected_final"], harv=f_["final_kinds"].get("harvester", 0),
                             hmax=f_["harvesters_max"], vc=f_.get("voltium_collected"), at=d["completed_at"], cond=d["win_condition"], win=(d["winner_side"] == s), gid=d["match_id"][:8]))
    best = {}
    for r in rows:
        k = (r["map"], r["team"])
        if k not in best or (r["col"], r["harv"]) > (best[k]["col"], best[k]["harv"]): best[k] = r
    for name in ("inari", "oresund", "varanger"):
        print("\n## %s decoded games %d rows(sides)" % (name, sum(1 for r in rows if r["map"] == name)))
        for r in sorted([r for k, r in best.items() if k[0] == name], key=lambda r: -r["col"])[:8]:
            print("  %-22s col %6d harv %2d (max %2d) v%-4s %s %s" % (r["team"], r["col"], r["harv"], r["hmax"], r["ver"], r["at"][:10], r["gid"]))
    # games count by team
    # varanger: match_info + challenge_ti
    mi = {}
    for f in glob.glob(os.path.join(ROOT, "ops/cache/match_info/*.json")):
        d = json.load(open(f)); mi[d["match"]["id"]] = d
    out = collections.defaultdict(list)
    for f in glob.glob(os.path.join(ROOT, "ops/cache/challenge_ti/*.json")):
        b = os.path.basename(f)[:-5]; mid, n = b.rsplit("_", 1)
        if mid not in mi: continue
        d = json.load(open(f)); m = mi[mid]["match"]
        g = [g for g in mi[mid]["games"] if g["gameNumber"] == int(n)]
        if not g or g[0]["mapName"] not in ("inari", "oresund", "varanger"): continue
        g = g[0]
        out[g["mapName"]].append((d["a"], d["b"], m["teamAName"], m["teamBName"], d["turns"], d["win_condition"], g["winnerSide"], m["completedAt"][:10]))
    for name, L in out.items():
        print("\n## challenge_ti %s n=%d" % (name, len(L)))
        top = {}
        for a, b, na, nb, tr, wc, ws, dt in L:
            for team, v, other in ((na, a, b), (nb, b, a)):
                if tr == 1000 and (team not in top or v > top[team][0]): top[team] = (v, other, wc, dt)
        for team, v in sorted(top.items(), key=lambda kv: -kv[1][0])[:6]: print("  %-22s %s" % (team, v))
    cnt = collections.Counter()
    for mid, d in mi.items():
        for g in d["games"]:
            if g["mapName"] in ("inari", "oresund", "varanger"):
                cnt[(g["mapName"], g["winCondition"], g["winnerSide"] is not None)] += 1
    print("\nwin conditions all cached games:", sorted(cnt.items()))

if __name__ == "__main__":
    reach_part(); print("\n=== cost ==="); scale_part(); print("\n=== economy ==="); econ_part()
