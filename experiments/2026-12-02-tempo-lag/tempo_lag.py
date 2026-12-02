"""Tempo lag, us vs them, measured the same way for both seats of a replay (user question 2026-12-02:
"우리 움직임이 지금까지 왜 상대에 비해서 한두턴 늦는지").

Per game and per side X (the defender / the actor), with Y the other side:
  open   : rounds of X's builder spawns r0-r20, first harvester placed (any / on Ti ore), first round X's
           titanium_collected > 0 (first delivery) and resources_collected > 0.
  intr   : episode = a Y builder ends a round within Chebyshev 4 of a living X harvester or an X core tile, after not
           doing so the round before (or being newly alive). It lasts while the builder stays within 4 and lives.
           any  = first X builder build/attack/heal whose target tile is within Chebyshev 3 of the intruder's tile
                  (in that round), from the entry round to the episode end; lag = that round - entry round.
           host = the same, counting only attacks and builds of a turret (spike/gunner/sentinel/launcher).
           Episodes with no such action are "none".
  plant  : a Y spike placed within Chebyshev 2 of a living X harvester/conveyor/splitter, or a Y sentinel whose
           line (facing, d^2 <= 32) passes over an X core tile -> first X answer: an X spike placed within Chebyshev 1,
           an X builder attack on its tile, an X turret shot at its tile, or its removal. lag = answer - placed;
           censored at game end ("none").
  rebuild: an X harvester removed with hp <= 0 before the last round -> next X harvester born on the same tile.
           "blocked" if a Y building was placed on that tile first; "none" if never.
Rounds are decode.py turn indices (state after turn r).

  python3 -I experiments/2026-12-02-tempo-lag/tempo_lag.py server  OUT.jsonl  [--n-per-opp 8 | --all]
  python3 -I experiments/2026-12-02-tempo-lag/tempo_lag.py local   OUT.jsonl  DIR   # run_set.py folder (*_SEAT_OPP_SEED.r26)
  python3 -I experiments/2026-12-02-tempo-lag/tempo_lag.py table   OUT.jsonl  [--by opp|ver]
"""
import glob
import json
import os
import statistics
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402

TOPS = ["TF", "Fable Maximus", "Clankers", "O(1)", "Pantheon"]
TURRET = {"spike", "gunner", "sentinel", "launcher"}
DIRV = {"NORTH": (0, -1), "NORTHEAST": (1, -1), "EAST": (1, 0), "SOUTHEAST": (1, 1), "SOUTH": (0, 1),
        "SOUTHWEST": (-1, 1), "WEST": (-1, 0), "NORTHWEST": (-1, -1)}


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def other(t):
    return "B" if t == "A" else "A"


def alive(lf, r):
    return lf["born"] <= r and (lf["died"] is None or lf["died"] > r)


def dir_vec(d):
    if d is None:
        return None
    d = str(d).upper().split(".")[-1]
    return DIRV.get(d)


def sentinel_hits(lf, tiles):
    v = dir_vec(lf["dir"])
    if v is None:
        return False
    x, y = lf["x"], lf["y"]
    for k in range(1, 8):
        dx, dy = v[0] * k, v[1] * k
        if dx * dx + dy * dy > 32:
            break
        if (x + dx, y + dy) in tiles:
            return True
    return False


def positions(lf, last):
    """builder tile at the end of each round it lives: {r: (x, y)}"""
    out = {}
    path = lf.get("path", [])
    i = 0
    cur = (lf["x"], lf["y"])
    end = lf["died"] if lf["died"] is not None else last + 1
    for r in range(lf["born"], end):
        while i < len(path) and path[i][0] <= r:
            cur = (path[i][1], path[i][2])
            i += 1
        out[r] = cur
    return out


def analyse(path):
    d = decode.decode(path, with_entities=True)
    T = d["result"]["turns"]
    last = T - 1
    rows = d["header"]["rows"]
    lt = d["lifetimes"]
    ev = d["events"]
    core = {c["team"]: [(c["pos"][0] + i, c["pos"][1] + j) for i in (0, 1) for j in (0, 1)] for c in d["header"]["cores"]}
    byid = {x["id"]: x for x in lt}
    place_at = defaultdict(list)          # (r, x, y) -> kind
    for e in ev:
        if e[1] == "place":
            place_at[(e[0], e[5], e[6])].append(e[4])
    # actions per team: (r, kind, tx, ty, built_kind)
    acts = {"A": [], "B": []}
    shots = {"A": [], "B": []}
    for e in ev:
        if e[1] in ("attack", "heal", "build_action"):
            tm = e[3]
            tx, ty = e[6], e[7]
            bk = None
            if e[1] == "build_action":
                ks = place_at.get((e[0], tx, ty), [])
                bk = ks[0] if ks else None
            acts[tm].append((e[0], e[1], tx, ty, bk))
        elif e[1] == "fire" and e[2]:
            shots[e[2]].append((e[0], e[6], e[7]))
    out = {"turns": T, "winner": d["result"]["winner"], "sides": {}}
    builders = {t: [x for x in lt if x["team"] == t and x["kind"] == "builder_bot"] for t in "AB"}
    bpos = {x["id"]: positions(x, last) for t in "AB" for x in builders[t]}
    for X in "AB":
        Y = other(X)
        s = {}
        # ---- opening
        sp = sorted(x["born"] for x in builders[X] if x["born"] <= 20)
        hv = sorted((x["born"], rows[x["y"]][x["x"]] if x["y"] < len(rows) and x["x"] < len(rows[x["y"]]) else "?")
                    for x in lt if x["team"] == X and x["kind"] == "harvester")
        s["spawns_r20"] = sp
        s["first_harv"] = hv[0][0] if hv else None
        s["first_ti_harv"] = next((b for b, t in hv if t == "2"), None)
        s["first_ti_coll"] = next((r["r"] for r in d["rounds"] if r[X]["titanium_collected"] > 0), None)
        s["harv_at"] = {str(R): sum(1 for x in lt if x["team"] == X and x["kind"] == "harvester" and alive(x, R)) for R in (20, 40, 60, 100)}
        s["ti_at"] = {str(R): d["rounds"][R][X]["titanium_collected"] if R < T else None for R in (30, 50, 100, 200)}
        s["first_res_coll"] = next((r["r"] for r in d["rounds"] if r[X]["resources_collected"] > 0), None)
        # ---- intrusion episodes (Y builders near X pieces)
        harv = [x for x in lt if x["team"] == X and x["kind"] == "harvester"]
        eps = []
        for b in builders[Y]:
            pos = bpos[b["id"]]
            inside = False
            ep = None
            for r in sorted(pos):
                p = pos[r]
                near = any(cheb(p, c) <= 4 for c in core[X]) or any(alive(h, r) and cheb(p, (h["x"], h["y"])) <= 4 for h in harv)
                if near and not inside:
                    dd = [cheb(p, bpos[o["id"]][r]) for o in builders[X] if r in bpos[o["id"]]]
                    ep = {"r0": r, "r1": r, "id": b["id"], "p0": p, "track": {r: p}, "ddef": min(dd) if dd else None}
                    eps.append(ep)
                elif near:
                    ep["r1"] = r
                    ep["track"][r] = p
                inside = near
        A_ = sorted(acts[X])
        for ep in eps:
            ep["fire"] = next((r - ep["r0"] for (r, tx, ty) in shots[X]
                               if ep["r0"] <= r <= ep["r1"] and ep["track"].get(r) == (tx, ty)), None)
            ep["any"] = ep["host"] = ep["what"] = None
            for (r, k, tx, ty, bk) in A_:
                if r < ep["r0"] or r > ep["r1"]:
                    continue
                p = ep["track"].get(r)
                if p is None or cheb(p, (tx, ty)) > 3:
                    continue
                if ep["any"] is None:
                    ep["any"] = r - ep["r0"]
                    ep["what"] = bk or k
                if ep["host"] is None and (k == "attack" or bk in TURRET):
                    ep["host"] = r - ep["r0"]
                if ep["any"] is not None and ep["host"] is not None:
                    break
            ep["dur"] = ep["r1"] - ep["r0"] + 1
            del ep["track"]
        s["intr"] = [{k: ep[k] for k in ("r0", "dur", "any", "host", "fire", "what", "ddef", "p0")} for ep in eps]
        # ---- enemy spike / sentinel plants near X pieces
        mine = [x for x in lt if x["team"] == X and x["kind"] in ("harvester", "conveyor", "splitter")]
        ctiles = set(core[X])
        plants = []
        for z in lt:
            if z["team"] != Y or z["kind"] not in ("spike", "sentinel"):
                continue
            r0 = z["born"]
            zp = (z["x"], z["y"])
            if z["kind"] == "spike":
                hit = any(alive(m, r0) and cheb(zp, (m["x"], m["y"])) <= 2 for m in mine)
            else:
                hit = sentinel_hits(z, ctiles)
            if not hit:
                continue
            ans = []
            for x in lt:
                if x["team"] == X and x["kind"] == "spike" and x["born"] >= r0 and cheb(zp, (x["x"], x["y"])) <= 1:
                    ans.append((x["born"], "spike"))
            for (r, k, tx, ty, bk) in acts[X]:
                if r >= r0 and k == "attack" and (tx, ty) == zp:
                    ans.append((r, "attack"))
                    break
            for (r, tx, ty) in shots[X]:
                if r >= r0 and (tx, ty) == zp:
                    ans.append((r, "shot"))
                    break
            if z["died"] is not None and z["died"] < last:
                ans.append((z["died"], "died"))
            ans.sort()
            dd = [cheb(zp, bpos[o["id"]][r0]) for o in builders[X] if r0 in bpos[o["id"]]]
            plants.append({"kind": z["kind"], "r0": r0, "p": zp, "ddef": min(dd) if dd else None,
                           "lag": (ans[0][0] - r0) if ans else None, "how": ans[0][1] if ans else None,
                           "left": last - r0})
        s["plant"] = plants
        # ---- harvester killed -> rebuilt on the same ore
        reb = []
        for h in harv:
            if h["died"] is None or h["died"] >= last or h["hp_last"] > 0:
                continue
            t = (h["x"], h["y"])
            thr = [x for x in lt if x["team"] == Y and x["kind"] in TURRET and cheb(t, (x["x"], x["y"])) <= (1 if x["kind"] == "spike" else 3)
                   and alive(x, h["died"])]
            clear = max((x["died"] if x["died"] is not None else last for x in thr), default=h["died"])
            nxt = min((x["born"] for x in harv if (x["x"], x["y"]) == t and x["born"] >= h["died"]), default=None)
            blk = min((x["born"] for x in lt if x["team"] == Y and x["kind"] != "builder_bot" and (x["x"], x["y"]) == t
                       and x["born"] >= h["died"]), default=None)
            if nxt is not None and (blk is None or nxt <= blk):
                reb.append({"r": h["died"], "lag": nxt - h["died"], "st": "rebuilt", "thr": len(thr),
                            "lag_clear": nxt - clear if clear <= nxt else None})
            elif blk is not None:
                reb.append({"r": h["died"], "lag": None, "st": "blocked", "blk": blk - h["died"]})
            else:
                reb.append({"r": h["died"], "lag": None, "st": "none", "left": last - h["died"], "thr": len(thr),
                            "clear_left": (last - clear) if clear < last else 0})
        s["rebuild"] = reb
        out["sides"][X] = s
    return out


def run_server(outp, nper, allg):
    rows = [json.loads(ln) for ln in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl"))]
    files = {os.path.basename(p)[:-9]: p for p in glob.glob("/tmp/claude-0/**/*_game_*.replay26", recursive=True)}
    sel = [r for r in rows if (r.get("version") or 0) >= 100 and r["opp"] in TOPS and r["gid"] in files]
    seen = set()
    sel2 = []
    for r in sorted(sel, key=lambda r: (-(r.get("version") or 0), r["gid"])):
        if r["gid"] in seen:
            continue
        seen.add(r["gid"])
        sel2.append(r)
    if not allg:
        cnt = defaultdict(int)
        keep = []
        for r in sel2:
            if cnt[r["opp"]] < nper:
                cnt[r["opp"]] += 1
                keep.append(r)
        sel2 = keep
    with open(outp, "w") as f:
        for r in sel2:
            a = analyse(files[r["gid"]])
            a.update({"gid": r["gid"], "map": r["map"], "us": r["seat"], "opp": r["opp"], "ver": r.get("version"),
                      "result": r.get("result")})
            f.write(json.dumps(a) + "\n")
    print("wrote %d games -> %s" % (len(sel2), outp))


def run_local(outp, dr):
    with open(outp, "w") as f:
        n = 0
        for p in sorted(glob.glob(os.path.join(dr, "*.r26"))):
            nm = os.path.basename(p)[:-4]
            parts = nm.split("_")
            a = analyse(p)
            a.update({"gid": nm, "map": "_".join(parts[:-3]), "us": parts[-3], "opp": parts[-2], "ver": "local"})
            f.write(json.dumps(a) + "\n")
            n += 1
    print("wrote %d games -> %s" % (n, outp))


def q(v):
    v = [x for x in v if x is not None]
    if not v:
        return "-"
    v = sorted(v)
    return "%s [%s–%s] n=%d" % (fmt(statistics.median(v)), fmt(v[len(v) // 4]), fmt(v[(3 * len(v)) // 4]), len(v))


def fmt(x):
    return ("%d" % x) if float(x).is_integer() else ("%.1f" % x)


def bins(v, edges=(0, 1, 2, 5, 10)):
    """'0:a 1:b 2:c 3-5:d 6-10:e >10:f none:g' share of episodes"""
    lab = []
    n = len(v)
    if not n:
        return "-"
    c = defaultdict(int)
    for x in v:
        if x is None:
            c["none"] += 1
        elif x == 0:
            c["0"] += 1
        elif x == 1:
            c["1"] += 1
        elif x == 2:
            c["2"] += 1
        elif x <= 5:
            c["3-5"] += 1
        elif x <= 10:
            c["6-10"] += 1
        else:
            c[">10"] += 1
    for k in ("0", "1", "2", "3-5", "6-10", ">10", "none"):
        lab.append("%s:%d%%" % (k, round(100 * c[k] / n)))
    return " ".join(lab)


def table(inp, by):
    G = [json.loads(ln) for ln in open(inp)]
    groups = defaultdict(list)
    for g in G:
        groups[g[by] if by in g else "all"].append(g)
    groups["ALL"] = G
    for key in sorted(groups, key=lambda k: (k == "ALL", str(k))):
        gs = groups[key]
        print("\n### %s (%d games)" % (key, len(gs)))
        for who in ("us", "them"):
            S = [g["sides"][g["us"] if who == "us" else other(g["us"])] for g in gs]
            k = lambda i: [s["spawns_r20"][i] if len(s["spawns_r20"]) > i else None for s in S]  # noqa: E731
            nsp = [len(s["spawns_r20"]) for s in S]
            intr = [e for s in S for e in s["intr"]]
            intr2 = [e for e in intr if e["dur"] >= 2]
            pl = [p for s in S for p in s["plant"]]
            rb = [x for s in S for x in s["rebuild"]]
            print("| %s | spawns<=r20 %s | b1 %s | b2 %s | b3 %s | b4 %s | harv %s | Ti harv %s | Ti coll %s | res coll %s |" % (
                who, q(nsp), q(k(0)), q(k(1)), q(k(2)), q(k(3)), q([s["first_harv"] for s in S]),
                q([s["first_ti_harv"] for s in S]), q([s["first_ti_coll"] for s in S]), q([s["first_res_coll"] for s in S])))
            print("|   intr(defending) eps=%d (dur>=2: %d) | any: %s | %s | host: %s | %s |" % (
                len(intr), len(intr2), q([e["any"] for e in intr2]), bins([e["any"] for e in intr2]),
                q([e["host"] for e in intr2]), bins([e["host"] for e in intr2])))
            print("|   plants faced n=%d (spike %d, sentinel %d) | lag %s | %s |" % (
                len(pl), sum(p["kind"] == "spike" for p in pl), sum(p["kind"] == "sentinel" for p in pl),
                q([p["lag"] for p in pl]), bins([p["lag"] for p in pl])))
            print("|   harv killed n=%d | rebuilt %d lag %s | blocked %d | none %d |" % (
                len(rb), sum(x["st"] == "rebuilt" for x in rb), q([x["lag"] for x in rb]),
                sum(x["st"] == "blocked" for x in rb), sum(x["st"] == "none" for x in rb)))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "server":
        n = int(a[a.index("--n-per-opp") + 1]) if "--n-per-opp" in a else 8
        run_server(a[1], n, "--all" in a)
    elif a[0] == "local":
        run_local(a[1], a[2])
    elif a[0] == "table":
        table(a[1], a[a.index("--by") + 1] if "--by" in a else "opp")
