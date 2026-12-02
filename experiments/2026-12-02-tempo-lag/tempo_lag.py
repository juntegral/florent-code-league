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
  python3 -I experiments/2026-12-02-tempo-lag/tempo_lag.py split   OUT.jsonl  SLIP.json   # sched_slip.py output
  python3 -I experiments/2026-12-02-tempo-lag/tempo_lag.py brief   OUT.jsonl                # the report's per-opponent rows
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
    out = {"turns": T, "winner": d["result"]["winner"], "sides": {},
           "cores": {c["team"]: c["pos"] for c in d["header"]["cores"]}, "W": d["header"]["width"], "H": d["header"]["height"]}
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
        s["harv_k"] = [b for b, t in hv[:6]]
        s["harv_list"] = sorted(([x["born"], x["x"], x["y"], x["died"]] for x in lt if x["team"] == X and x["kind"] == "harvester"), key=lambda v: v[0])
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


def med(v):
    v = sorted(x for x in v if x is not None)
    return fmt(statistics.median(v)) if v else "-"


def iqr(v):
    v = sorted(x for x in v if x is not None)
    if not v:
        return "-"
    return "%s (%s–%s)" % (fmt(statistics.median(v)), fmt(v[len(v) // 4]), fmt(v[(3 * len(v)) // 4]))


def pct(a, b):
    return "%d%%" % round(100 * a / b) if b else "-"


def table(inp, by):
    G = [json.loads(ln) for ln in open(inp)]
    groups = defaultdict(list)
    for g in G:
        groups[str(g.get(by, "all"))].append(g)
    order = sorted(groups) + ["ALL"]
    groups["ALL"] = G

    def sides(gs, who):
        return [g["sides"][g["us"] if who == "us" else other(g["us"])] for g in gs]

    print("\n#### 1. opening (median (IQR) round; paired = median of per-game us - them)\n")
    print("| %s | side | builders by r20 | 4th builder | 1st harvester | 1st Ti harvester | 1st Ti delivered | harv@40 | harv@100 | Ti coll@100 | Ti coll@200 |" % by)
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for key in order:
        gs = groups[key]
        for who in ("us", "them", "paired"):
            if who == "paired":
                U, H = sides(gs, "us"), sides(gs, "them")
                dif = lambda f: [f(u) - f(h) if f(u) is not None and f(h) is not None else None for u, h in zip(U, H)]  # noqa: E731
                cells = [med(dif(lambda s: len(s["spawns_r20"]))),
                         med(dif(lambda s: s["spawns_r20"][3] if len(s["spawns_r20"]) > 3 else None)),
                         med(dif(lambda s: s["first_harv"])), med(dif(lambda s: s["first_ti_harv"])),
                         med(dif(lambda s: s["first_ti_coll"])), med(dif(lambda s: s["harv_at"]["40"])),
                         med(dif(lambda s: s["harv_at"]["100"])), med(dif(lambda s: s["ti_at"]["100"])),
                         med(dif(lambda s: s["ti_at"]["200"]))]
            else:
                S = sides(gs, who)
                cells = [iqr([len(s["spawns_r20"]) for s in S]),
                         iqr([s["spawns_r20"][3] if len(s["spawns_r20"]) > 3 else None for s in S]),
                         iqr([s["first_harv"] for s in S]), iqr([s["first_ti_harv"] for s in S]),
                         iqr([s["first_ti_coll"] for s in S]), iqr([s["harv_at"]["40"] for s in S]),
                         iqr([s["harv_at"]["100"] for s in S]), iqr([s["ti_at"]["100"] for s in S]),
                         iqr([s["ti_at"]["200"] for s in S])]
            print("| %s (%d) | %s | %s |" % (key, len(gs), who, " | ".join(cells)))

    print("\n#### 2. intrusion -> first response (defending side; episodes lasting >= 2 rounds)\n")
    print("| %s | defender | episodes | any action: answered, lag | hostile (attack/turret): answered, lag | turret shot: answered, lag | own builder <=3 at entry: n, answered, lag | any-lag bins |" % by)
    print("|---|---|---|---|---|---|---|---|")
    for key in order:
        gs = groups[key]
        for who in ("us", "them"):
            E = [e for s in sides(gs, who) for e in s["intr"] if e["dur"] >= 2]
            Nn = [e for e in E if e["ddef"] is not None and e["ddef"] <= 3]
            cnt = lambda L, k: sum(1 for e in L if e[k] is not None)  # noqa: E731
            print("| %s | %s | %d | %s, %s | %s, %s | %s, %s | %d, %s, %s | %s |" % (
                key, who, len(E), pct(cnt(E, "any"), len(E)), iqr([e["any"] for e in E]),
                pct(cnt(E, "host"), len(E)), iqr([e["host"] for e in E]),
                pct(cnt(E, "fire"), len(E)), iqr([e["fire"] for e in E]),
                len(Nn), pct(cnt(Nn, "any"), len(Nn)), iqr([e["any"] for e in Nn]), bins([e["any"] for e in E])))

    print("\n#### 3. enemy spike/sentinel planted at our pieces -> first answer (defending side)\n")
    print("| %s | defender | plants (spike/sentinel) | answered | lag | how (spike/attack/shot/died) | own builder <=3 at plant: n, lag | lag bins |" % by)
    print("|---|---|---|---|---|---|---|---|")
    for key in order:
        gs = groups[key]
        for who in ("us", "them"):
            P = [x for s in sides(gs, who) for x in s["plant"]]
            Nn = [x for x in P if x["ddef"] is not None and x["ddef"] <= 3]
            hw = defaultdict(int)
            for x in P:
                hw[x["how"]] += 1
            print("| %s | %s | %d (%d/%d) | %s | %s | %d/%d/%d/%d | %d, %s | %s |" % (
                key, who, len(P), sum(x["kind"] == "spike" for x in P), sum(x["kind"] == "sentinel" for x in P),
                pct(sum(x["lag"] is not None for x in P), len(P)), iqr([x["lag"] for x in P]),
                hw["spike"], hw["attack"], hw["shot"], hw["died"], len(Nn), iqr([x["lag"] for x in Nn]),
                bins([x["lag"] for x in P])))

    print("\n#### 4. own harvester killed -> rebuilt on the same ore\n")
    print("| %s | side | killed | rebuilt | lag from kill | lag from threat gone | enemy turret still on it at kill | blocked by enemy building | never (threat gone, rounds left med) |" % by)
    print("|---|---|---|---|---|---|---|---|---|")
    for key in order:
        gs = groups[key]
        for who in ("us", "them"):
            R = [x for s in sides(gs, who) for x in s["rebuild"]]
            nn = [x for x in R if x["st"] == "none"]
            print("| %s | %s | %d | %d (%s) | %s | %s | %d | %d | %d (%s) |" % (
                key, who, len(R), sum(x["st"] == "rebuilt" for x in R), pct(sum(x["st"] == "rebuilt" for x in R), len(R)),
                iqr([x["lag"] for x in R]), iqr([x.get("lag_clear") for x in R]),
                sum(1 for x in R if x.get("thr")), sum(x["st"] == "blocked" for x in R),
                len(nn), med([x.get("clear_left") for x in nn])))


def split(inp, slipp):
    """The same numbers split by whether our seat played a copied race order (sched_slip.py output) and, for events,
    whether the event fell inside the order's window (round <= the seat's sched_cap, or <= sched_hold when larger)."""
    G = [json.loads(ln) for ln in open(inp)]
    sl = {r["gid"]: r for r in json.load(open(slipp))}
    print("\n#### 5. split: our seat with a copied race order (window = r <= max(cap, hold)) vs without\n")
    print("| class | games | paired harv #1 | #2 | #3 | #4 | #5 | #6 | our plants (builder <=3): n, answered, lag | theirs | our intrusions (builder <=3): n, answered, lag | theirs |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for cls in ("race, in window", "race, after window", "no race"):
        gs = [g for g in G if sl.get(g["gid"], {}).get("race") == (cls != "no race")]
        def win(g):
            r = sl[g["gid"]]
            return max(r.get("cap") or 0, r.get("hold") or 0) if r.get("race") else -1
        def keep(g, r0):
            w = win(g)
            if cls == "race, in window":
                return r0 <= w
            if cls == "race, after window":
                return r0 > w
            return True
        cells = []
        for k in (0, 1, 2, 3, 4, 5):
            if cls == "race, after window":
                cells.append("")
                continue
            d = [g["sides"][g["us"]]["harv_k"][k] - g["sides"][other(g["us"])]["harv_k"][k] for g in gs
                 if len(g["sides"][g["us"]]["harv_k"]) > k and len(g["sides"][other(g["us"])]["harv_k"]) > k]
            cells.append("%s (n=%d)" % (med(d), len(d)))
        for kind in ("plant", "intr"):
            for who in ("us", "them"):
                E = []
                for g in gs:
                    X = g["us"] if who == "us" else other(g["us"])
                    for e in g["sides"][X][kind]:
                        if e["ddef"] is None or e["ddef"] > 3 or not keep(g, e["r0"]):
                            continue
                        if kind == "intr" and e["dur"] < 2:
                            continue
                        E.append(e.get("lag") if kind == "plant" else e.get("any"))
                cells.append("%d, %s, %s" % (len(E), pct(sum(x is not None for x in E), len(E)), iqr(E)))
        print("| %s | %d | %s |" % (cls, len(gs), " | ".join(cells)))


def brief(inp):
    """One row per opponent and side: the numbers the report quotes (median; paired = per-game us - them)."""
    G = [json.loads(ln) for ln in open(inp)]
    groups = defaultdict(list)
    for g in G:
        groups[g["opp"]].append(g)
    groups["ALL"] = G
    print("| opp (games) | side | 1st harv | 1st Ti in | harv #3 | harv #4 | paired #3 / #4 | intr., own builder <=3: answered, lag | plants: answered, lag | plants, own builder <=3: lag | harv. killed -> rebuilt | lag from kill / from threat gone |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for key in sorted(groups, key=lambda k: (k == "ALL", k)):
        gs = groups[key]
        for who in ("us", "them"):
            S = [g["sides"][g["us"] if who == "us" else other(g["us"])] for g in gs]
            hk = lambda k: [s["harv_k"][k] if len(s["harv_k"]) > k else None for s in S]  # noqa: E731
            pd = ""
            if who == "us":
                pr = []
                for k in (2, 3):
                    d = [g["sides"][g["us"]]["harv_k"][k] - g["sides"][other(g["us"])]["harv_k"][k] for g in gs
                         if len(g["sides"][g["us"]]["harv_k"]) > k and len(g["sides"][other(g["us"])]["harv_k"]) > k]
                    pr.append(med(d))
                pd = " / ".join(pr)
            E = [e for s in S for e in s["intr"] if e["dur"] >= 2 and e["ddef"] is not None and e["ddef"] <= 3]
            P = [x for s in S for x in s["plant"]]
            Pn = [x for x in P if x["ddef"] is not None and x["ddef"] <= 3]
            R = [x for s in S for x in s["rebuild"]]
            print("| %s (%d) | %s | %s | %s | %s | %s | %s | %s, %s | %s, %s | %s | %d/%d (%s) | %s / %s |" % (
                key, len(gs), who, med([s["first_harv"] for s in S]), med([s["first_ti_coll"] for s in S]),
                med(hk(2)), med(hk(3)), pd,
                pct(sum(e["any"] is not None for e in E), len(E)), med([e["any"] for e in E]),
                pct(sum(x["lag"] is not None for x in P), len(P)), med([x["lag"] for x in P]), med([x["lag"] for x in Pn]),
                sum(x["st"] == "rebuilt" for x in R), len(R), pct(sum(x["st"] == "rebuilt" for x in R), len(R)),
                med([x["lag"] for x in R]), med([x.get("lag_clear") for x in R])))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "server":
        n = int(a[a.index("--n-per-opp") + 1]) if "--n-per-opp" in a else 8
        run_server(a[1], n, "--all" in a)
    elif a[0] == "local":
        run_local(a[1], a[2])
    elif a[0] == "brief":
        brief(a[1])
    elif a[0] == "split":
        split(a[1], a[2])
    elif a[0] == "table":
        table(a[1], a[a.index("--by") + 1] if "--by" in a else "opp")
