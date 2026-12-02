#!/usr/bin/env python3
"""Scene atlas, step 2: repeated local scenes of one opponent, per (map, their seat).

Usage: python3 -I scenes.py EX_DIR OUT_JSON [--minv V]
EX_DIR holds the compact game JSONs of extract.py (one opponent). A "scene" is a cluster of occurrences of the same
kind at about the same tile (Chebyshev <= 1, landings/stands <= 2) and round (|r - r0| <= max(15, r0/4)) in several
games of the same cell. Output: per cell the clusters with games, consistency, our result in those games, the harm
done by the entities of the cluster, and example (match_id, game, round).

Occurrence kinds (them = the opponent, us = our bot):
  hop        a thrown chain of one of their builders (Manhattan step > 1), at the landing tile/round; + builds after
  stand      one of their builders staying >= 4 rounds on a tile of OUR half (Chebyshev to our core < to theirs)
  b:<kind>   their building/turret placed in our half, or anywhere within Chebyshev 8 of our core
  heal       their builder healing their own turret/building in our half (episode: same healer + target)
  atk        their builder attacking our entity (episode), anywhere
  minekill   their mine killing our builder;  ourmine: our mine killing their builder
  kill       which of their entities kill our raiders (our builders that died in their half)
  ospike     our spike in their half: how it died (their builder attack / turret) and their spike built within 3 tiles
  harv       their harvester (expansion order; volt = on a Voltium ore tile)
  gather     after our first unit within Chebyshev 4 of their core: their builders within Chebyshev 3 of their core
"""
import collections
import glob
import json
import os
import sys

TURRET = ("spike", "sentinel", "gunner", "launcher")
MIL = ("spike", "sentinel", "gunner", "barrier", "mine", "launcher")


def cd(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def game_items(g):
    m = g["meta"]
    us, th = m["us"], m["them"]
    cu, ct = tuple(m["cores"][us]), tuple(m["cores"][th])
    rows = g["rows"]

    def ours(p):  # tile in our half
        return cd(p, cu) < cd(p, ct)

    def tile(p):
        try:
            return rows[p[1]][p[0]]
        except IndexError:
            return "?"
    E = {e[0]: e for e in g["ents"]}  # id, team, kind, born, died, x, y, dir, by
    at = collections.defaultdict(list)  # tile -> entities
    for e in g["ents"]:
        at[(e[5], e[6])].append(e)

    def ent_at(p, team, r, kinds=None):
        for e in at.get(tuple(p), []):
            if e[1] == team and e[3] <= r and (e[4] is None or e[4] >= r) and (kinds is None or e[2] in kinds):
                return e
        return None
    core_us = [e[0] for e in g["ents"] if e[2] == "core" and e[1] == us]
    # builder positions over time
    B = {}
    for b in g["bots"]:
        path = [(b["b"], b["x"], b["y"])] + [tuple(x) for x in b["mv"]]
        B[b["id"]] = dict(b, path=path)

    def pos_at(bid, r):
        p = B[bid]["path"]
        q = p[0]
        for s in p:
            if s[0] <= r:
                q = s
            else:
                break
        return (q[1], q[2])
    # --- damage attribution: (round, our entity id) -> list of (source key)
    fires = collections.defaultdict(list)
    for f in g["ev"]["fire"]:
        if f[1] == th:
            fires[f[0]].append(f)
    atks = collections.defaultdict(list)
    for a in g["ev"]["attack"]:
        atks[a[0]].append(a)
    mines = collections.defaultdict(list)
    for x in g["ev"]["mine"]:
        mines[x[0]].append(x)
    bot_team = {b["id"]: b["t"] for b in g["bots"]}
    harm = collections.Counter()      # their entity id -> damage dealt to us
    kills = collections.Counter()     # their entity id -> our entities killed
    core_dmg = collections.Counter()  # their entity id -> damage to our core
    killer = {}                       # our entity/bot id -> (kind, their id, tile)
    our_ids = {e[0]: e for e in g["ents"] if e[1] == us}
    our_bots = {b["id"]: B[b["id"]] for b in g["bots"] if b["t"] == us}
    died = {i: e[4] for i, e in our_ids.items()}
    died.update({i: b["d"] for i, b in our_bots.items()})
    for r, i, d in g["ev"]["dmg"]:
        if i in our_ids:
            e = our_ids[i]
            p = (e[5], e[6])
            is_core = e[2] == "core"
        elif i in our_bots:
            p = pos_at(i, r)
            is_core = False
        else:
            continue
        src = []
        for f in fires.get(r, []):
            to = (f[5], f[6])
            if (is_core and cd(to, p) <= 1) or to == p:
                s = ent_at((f[3], f[4]), th, r, TURRET)
                src.append(("fire", f[2], s[0] if s else None, (f[3], f[4])))
        for a in atks.get(r, []):
            if a[2] == th and ((a[5], a[6]) == p or (is_core and cd((a[5], a[6]), p) <= 1)):
                src.append(("atk", "builder", a[1], (a[3], a[4])))
        for x in mines.get(r, []):
            if x[2] == i:
                s = ent_at((x[3], x[4]), th, r, ("mine",))
                src.append(("mine", "mine", s[0] if s else x[1], (x[3], x[4])))
        if not src:
            continue
        share = -d / len(src)
        for s in src:
            harm[s[2]] += share
            if is_core:
                core_dmg[s[2]] += share
        if died.get(i) is not None and died[i] in (r, r + 1):
            killer[i] = src[0]
            kills[src[-1][2]] += 1
    items = []

    def add(kk, p, r, **kw):
        items.append(dict(k=kk, t=list(p), r=r, **kw))
    # --- hops (their builders)
    built_by = collections.defaultdict(list)
    for e in g["ents"]:
        if e[8] is not None:
            built_by[e[8]].append(e)
    for bid, b in B.items():
        if b["t"] != th:
            continue
        p = b["path"]
        throws = [(r1, (x0, y0), (x1, y1)) for (r0, x0, y0), (r1, x1, y1) in zip(p, p[1:])
                  if abs(x1 - x0) + abs(y1 - y0) > 1]
        ch = []
        for t in throws:
            if ch and t[0] - ch[-1][-1][0] <= 4:
                ch[-1].append(t)
            else:
                ch.append([t])
        for c in ch:
            land, r = c[-1][2], c[-1][0]
            after = sorted([e for e in built_by.get(bid, []) if r <= e[3] <= r + 15], key=lambda e: e[3])
            add("hop", land, r, n=len(c), src=list(c[0][1]), bid=bid, ours=ours(land), du=cd(land, cu),
                after=["%s@%d(%d,%d)" % (e[2], e[3], e[5], e[6]) for e in after][:6],
                harm=round(sum(harm[e[0]] for e in after)), kills=sum(kills[e[0]] for e in after), died=b["d"])
        # stands in our half
        for j, (r0, x, y) in enumerate(p):
            r1 = p[j + 1][0] if j + 1 < len(p) else (b["d"] if b["d"] is not None else m["turns"])
            if r1 - r0 >= 4 and ours((x, y)):
                bl = [e for e in built_by.get(bid, []) if r0 - 1 <= e[3] <= r1]
                add("stand", (x, y), r0, dur=r1 - r0, bid=bid, du=cd((x, y), cu),
                    built=["%s@%d(%d,%d)" % (e[2], e[3], e[5], e[6]) for e in bl][:6],
                    harm=round(sum(harm[e[0]] for e in bl)), kills=sum(kills[e[0]] for e in bl))
    # --- their builds in our half / near our core
    for e in g["ents"]:
        if e[1] != th or e[2] == "core":
            continue
        p = (e[5], e[6])
        if ours(p) or cd(p, cu) <= 8:
            life = (e[4] if e[4] is not None else m["turns"]) - e[3]
            add("b:" + e[2], p, e[3], du=cd(p, cu), life=life, harm=round(harm[e[0]]), kills=kills[e[0]],
                core=round(core_dmg[e[0]]), ore=tile(p), eid=e[0])
        if e[2] == "harvester":
            add("harv", p, e[3], ore=tile(p), du=cd(p, cu), dt=cd(p, ct))
    # --- heals of their own things in our half
    eps = {}
    for h in g["ev"]["heal"]:
        if h[2] != th:
            continue
        tg = (h[5], h[6])
        if not ours(tg):
            continue
        e = ent_at(tg, th, h[0])
        if e is None:
            continue
        k = (h[1], e[0])
        if k not in eps:
            eps[k] = [h[0], h[0], 0, e]
        eps[k][1] = h[0]
        eps[k][2] += 1
    for (hid, eid), (r0, r1, n, e) in eps.items():
        add("heal", (e[5], e[6]), r0, n=n, last=r1, kind=e[2], du=cd((e[5], e[6]), cu), harm=round(harm[eid]),
            kills=kills[eid])
    # --- their builder attacks on our things (episodes)
    eps = {}
    for a in g["ev"]["attack"]:
        if a[2] != th:
            continue
        tg = (a[5], a[6])
        e = ent_at(tg, us, a[0])
        kind = e[2] if e else "bot"
        if e is None:
            if not any(pos_at(i, a[0]) == tg for i in our_bots if our_bots[i]["b"] <= a[0] and
                       (our_bots[i]["d"] is None or our_bots[i]["d"] >= a[0])):
                kind = "?"
        k = (a[1], tg)
        if k not in eps:
            eps[k] = [a[0], a[0], 0, kind]
        eps[k][1] = a[0]
        eps[k][2] += 1
    for (aid, tg), (r0, r1, n, kind) in eps.items():
        add("atk", tg, r0, n=n, last=r1, kind=kind, ours=ours(tg), du=cd(tg, cu))
    # --- mines
    for x in g["ev"]["mine"]:
        vt = bot_team.get(x[2])
        if vt == us:
            add("minekill", (x[3], x[4]), x[0], du=cd((x[3], x[4]), cu))
        elif vt == th:
            add("ourmine", (x[3], x[4]), x[0], du=cd((x[3], x[4]), cu))
    # --- how our raiders die (our builders dying in their half)
    for i, b in our_bots.items():
        if b["d"] is None:
            continue
        p = pos_at(i, b["d"])
        if ours(p):
            continue
        k = killer.get(i)
        add("kill", p, b["d"], how=(k[1] if k else "none"), src=list(k[3]) if k else None, dt=cd(p, ct))
    # --- our spikes in their half
    for i, e in our_ids.items():
        if e[2] != "spike" or ours((e[5], e[6])):
            continue
        p = (e[5], e[6])
        k = killer.get(i)
        counter = [f for f in g["ents"] if f[1] == th and f[2] == "spike" and cd((f[5], f[6]), p) <= 3
                   and e[3] <= f[3] <= e[3] + 15]
        hl = [h for h in g["ev"]["heal"] if h[2] == th and any(cd((h[5], h[6]), (f[5], f[6])) == 0 for f in counter)]
        add("ospike", p, e[3], died=e[4], how=(k[1] if k else ("alive" if e[4] is None else "none")),
            counter=len(counter), counter_heals=len(hl), dt=cd(p, ct))
    # --- gather: their builders near their core after our first unit there
    thr = None
    for i, b in our_bots.items():
        for (r, x, y) in b["path"]:
            if cd((x, y), ct) <= 4 and (thr is None or r < thr[0]):
                thr = (r, (x, y))
                break
    for e in g["ents"]:
        if e[1] == us and e[2] in TURRET and cd((e[5], e[6]), ct) <= 4 and (thr is None or e[3] < thr[0]):
            thr = (e[3], (e[5], e[6]))
    if thr is not None:
        r0 = thr[0]

        def near(r):
            return sum(1 for bid, b in B.items() if b["t"] == th and b["b"] <= r and (b["d"] is None or b["d"] > r)
                       and cd(pos_at(bid, r), ct) <= 3)
        mx = max(near(r) for r in range(r0, min(r0 + 40, m["turns"])))
        hl = sum(1 for h in g["ev"]["heal"] if h[2] == th and r0 <= h[0] <= r0 + 40 and cd((h[5], h[6]), ct) <= 4)
        at_ = sum(1 for a in g["ev"]["attack"] if a[2] == th and r0 <= a[0] <= r0 + 40)
        add("gather", thr[1], r0, before=near(max(0, r0 - 1)), max40=mx, heals40=hl, atk40=at_)
    # game-level numbers
    chp = g["core_hp"]
    idx = 0 if us == "A" else 1
    first_core = next((c[0] for c in chp if c[1 + idx] < 500), None)
    first_harm = None
    for r, i, d in g["ev"]["dmg"]:
        if (i in our_ids or i in our_bots) and d < 0:
            first_harm = r
            break
    last = g["rnd"][-1]
    stats = {"first_core_dmg": first_core, "first_harm": first_harm, "ti_us": last[us][1], "ti_th": last[th][1],
             "volt_us": last[us][3], "volt_th": last[th][3]}
    for rr in g["rnd"]:
        if rr["r"] == 300:
            stats["ti300_us"], stats["ti300_th"] = rr[us][1], rr[th][1]
            stats["h300_us"], stats["h300_th"] = rr[us][8], rr[th][8]
    return items, stats


def cluster(occ, kind):
    """occ: list of (gi, item). Greedy clustering by tile and round."""
    tol_t = 2 if kind in ("hop", "stand", "gather", "kill") else 1
    cl = []
    for gi, it in sorted(occ, key=lambda x: x[1]["r"]):
        t, r = it["t"], it["r"]
        for c in cl:
            if cd(t, c["t0"]) <= tol_t and abs(r - c["r0"]) <= max(15, c["r0"] // 4):
                c["occ"].append((gi, it))
                break
        else:
            cl.append({"t0": t, "r0": r, "occ": [(gi, it)]})
    return cl


def main():
    ex, out = sys.argv[1], sys.argv[2]
    minv = int(sys.argv[sys.argv.index("--minv") + 1]) if "--minv" in sys.argv else 0
    games = []
    for f in sorted(glob.glob(os.path.join(ex, "*.json"))):
        g = json.load(open(f))
        if (g["meta"].get("version") or 0) < minv:
            continue
        try:
            items, st = game_items(g)
        except Exception as e:  # noqa: BLE001
            print("ERR", os.path.basename(f), repr(e)[:200])
            continue
        games.append((g["meta"], items, st))
    cells = collections.defaultdict(list)
    for gi, (m, items, st) in enumerate(games):
        cells[(m["map"], m["them"])].append(gi)
    res = {}
    for (mp, ts), gis in sorted(cells.items()):
        N = len(gis)
        wins = sum(1 for gi in gis if games[gi][0]["result_us"] == 1)
        occ = collections.defaultdict(list)
        for gi in gis:
            for it in games[gi][1]:
                occ[it["k"]].append((gi, it))
        cls = []
        for kind, oc in occ.items():
            for c in cluster(oc, kind):
                gset = sorted(set(gi for gi, _ in c["occ"]))
                if len(gset) < 2:
                    continue
                its = [it for _, it in c["occ"]]
                tiles = collections.Counter(tuple(it["t"]) for it in its)
                rs = sorted(it["r"] for it in its)
                firsts = {}
                for gi, it in c["occ"]:
                    if gi not in firsts or it["r"] < firsts[gi][1]["r"]:
                        firsts[gi] = (gi, it)
                ex_ = sorted(firsts.values(), key=lambda x: -(games[x[0]][0].get("version") or 0))
                w = sum(1 for gi in gset if games[gi][0]["result_us"] == 1)
                agg = {}
                for key in ("harm", "kills", "core", "n", "dur", "counter", "counter_heals", "max40", "before",
                            "heals40", "atk40", "life"):
                    v = [it[key] for it in its if isinstance(it.get(key), (int, float))]
                    if v:
                        agg[key] = round(sum(v) / len(gset), 1)
                hows = collections.Counter(str(it.get("how") or it.get("kind") or it.get("ore") or "") for it in its)
                cls.append({
                    "kind": kind, "tile": list(tiles.most_common(1)[0][0]), "tiles": len(tiles), "r_med": rs[len(rs) // 2],
                    "r_min": rs[0], "r_max": rs[-1], "games": len(gset), "N": N, "cons": round(len(gset) / N, 2),
                    "occ": len(its), "w_with": w, "w_cell": wins,
                    "w_without": wins - w, "N_without": N - len(gset), "per_game": agg,
                    "how": dict(hows.most_common(4)),
                    "du": its[0].get("du"), "ours": its[0].get("ours"),
                    "ex": [[games[gi][0]["match_id"], games[gi][0]["game"], it["r"], games[gi][0].get("version"),
                            games[gi][0]["result_us"],
                            {k: it[k] for k in ("after", "built", "n", "dur", "how", "src", "counter", "max40",
                                                "heals40", "harm", "kills", "core") if k in it}]
                           for gi, it in ex_[:3]],
                })
        st = [games[gi][2] for gi in gis]

        def med(key):
            v = sorted(s[key] for s in st if s.get(key) is not None)
            return v[len(v) // 2] if v else None
        res["%s|%s" % (mp, ts)] = {
            "map": mp, "them": ts, "us": "B" if ts == "A" else "A", "N": N, "wins_us": wins,
            "versions": sorted(set(games[gi][0].get("version") for gi in gis)),
            "conds": dict(collections.Counter("%s:%s" % (games[gi][0]["result_us"], games[gi][0]["cond"])
                                              for gi in gis)),
            "turns_med": sorted(games[gi][0]["turns"] for gi in gis)[N // 2],
            "first_core_dmg_med": med("first_core_dmg"), "first_harm_med": med("first_harm"),
            "ti_us_med": med("ti_us"), "ti_th_med": med("ti_th"), "ti300_us_med": med("ti300_us"),
            "ti300_th_med": med("ti300_th"), "volt_us_med": med("volt_us"), "volt_th_med": med("volt_th"),
            "h300_us_med": med("h300_us"), "h300_th_med": med("h300_th"),
            "clusters": sorted(cls, key=lambda c: (-c["games"], c["r_med"])),
        }
    json.dump(res, open(out, "w"), indent=0)
    print("games", len(games), "cells", len(res))


if __name__ == "__main__":
    main()
