"""v149 health check: per lost game, end type, first events, economy, enemy spikes on our half (builder story for
spikes near our core), our responses, self-inflicted signs. Standard library only.

  python3 -I experiments/2026-12-04-v149health/loss.py OUT.jsonl REPLAY...   (file <Opp>_<map>_<SEAT>.r26, SEAT = ours)

Engine facts used (docs/florent-docs.md): spike hits all 8 neighbours for 12, reload 4, HP 40, may not be built on the
4x4 touching an enemy core (1125); a builder builds on an orthogonally adjacent tile (1774); mine 6 Ti base, 40 dmg to
the first enemy builder on it (1274-1276); barrier 3 Ti base, blocks movement (1704); cost floor(scale*base) (1688).
Killer of a removed entity in round r: an enemy spike fire within Chebyshev 1, an enemy fire aimed at the tile, an enemy
builder attack aimed at the tile, a mine event, else 'own/none' (own destroy or unseen)."""
import json
import os
import sys
from multiprocessing import Pool

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
from decode import decode  # noqa: E402
from graphfeat import flow_features, iter_states  # noqa: E402

CPS = (100, 200, 400)
INC = {"conveyor": 1, "splitter": 1, "barrier": 1, "mine": 1, "harvester": 5, "launcher": 10, "spike": 10,
       "builder_bot": 20, "gunner": 20, "sentinel": 20}   # docs/florent-docs.md 1395
BASE = {"spike": 20, "mine": 6, "barrier": 3}
O4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


def ch(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def one(path):
    base = os.path.basename(path)[:-4]
    opp, mp, us = base.split("_")
    th = "B" if us == "A" else "A"
    d = decode(path, with_entities=True)
    ev, R, life = d["events"], d["rounds"], d["lifetimes"]
    res = d["result"]
    g = {"game": base, "opp": opp, "map": mp, "seat": us, "win": res["winner"] == us, "wc": res["win_condition"],
         "turns": res["turns"]}
    if g["win"]:
        return g
    cores = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
    foot = {t: {(cores[t][0] + a, cores[t][1] + b) for a in (0, 1) for b in (0, 1)} for t in cores}
    cd = lambda p, t: min(ch(p, f) for f in foot[t])  # noqa: E731
    inlets = set()
    for f in foot[us]:
        for dx, dy in O4:
            q = (f[0] + dx, f[1] + dy)
            if q not in foot[us]:
                inlets.add(q)
    ours_half = lambda p: cd(p, us) < cd(p, th)  # noqa: E731
    byr = {}
    for e in ev:
        byr.setdefault(e[0], []).append(e)
    lid = {lf["id"]: lf for lf in life}

    def pos_at(lf, r):
        p = (lf["x"], lf["y"])
        for q in lf.get("path", ()):
            if q[0] <= r:
                p = (q[1], q[2])
            else:
                break
        return p

    def killer(r, p, victim_team):
        en = th if victim_team == us else us
        for f in byr.get(r, ()):
            if f[1] == "fire" and f[2] == en and f[3] == "spike" and ch((f[4], f[5]), p) <= 1:
                return "spike@%d,%d" % (f[4], f[5])
        for f in byr.get(r, ()):
            if f[1] == "fire" and f[2] == en and (f[6], f[7]) == p:
                return f[3]
            if f[1] == "attack" and f[3] == en and (f[6], f[7]) == p:
                return "builder"
            if f[1] == "mine" and (f[4], f[5]) == p:
                return "mine"
        return "own/none"

    # 1. end type
    core_hits = {}
    for e in ev:
        if e[1] == "fire" and e[2] == th:
            tgt = (e[6], e[7])
            if tgt in foot[us] or (e[3] == "spike" and any(ch((e[4], e[5]), f) <= 1 for f in foot[us])):
                core_hits.setdefault(e[3], []).append(e[0])
    g["core_hits"] = {k: [len(v), v[0], v[-1]] for k, v in core_hits.items()}
    first_core_dmg = next((e[0] for e in ev if e[1] == "damage" and e[3] == us and e[4] == "core"), None)
    g["first_core_dmg"] = first_core_dmg
    g["core_hp_end"] = R[-1][us]["core_hp"]
    if g["wc"] == "core_destroyed":
        last = {k: v[-1] for k, v in core_hits.items()}
        g["end"] = "core kill by " + (max(last, key=last.get) if last else "?")
    else:
        g["end"] = "tiebreak:" + g["wc"]

    # 3. economy
    g["eco"] = {}
    for r in CPS:
        if r < len(R):
            g["eco"][r] = {"us_tc": R[r][us]["titanium_collected"], "them_tc": R[r][th]["titanium_collected"],
                           "us_hv": R[r][us]["kinds"].get("harvester", 0), "them_hv": R[r][th]["kinds"].get("harvester", 0)}
    g["final_tc"] = [R[-1][us]["titanium_collected"], R[-1][th]["titanium_collected"]]
    for st in iter_states(path):
        if st.r in CPS:
            g["eco"][st.r]["us_link"] = flow_features(st, us)[0]["connected"]
            g["eco"][st.r]["them_link"] = flow_features(st, th)[0]["connected"]
        if st.r >= max(CPS):
            break

    # first losses of ours
    hv_lost = []
    line_lost = []
    for e in ev:
        if e[1] == "remove" and e[3] == us and e[4] in ("harvester", "conveyor", "splitter"):
            k = killer(e[0], (e[5], e[6]), us)
            if k != "own/none":
                (hv_lost if e[4] == "harvester" else line_lost).append((e[0], (e[5], e[6]), k))
    g["first_hv_killed"] = hv_lost[:3]
    g["hv_killed_n"] = len(hv_lost)
    g["hv_killed_by"] = {}
    for x in hv_lost:
        kk = x[2].split("@")[0]
        g["hv_killed_by"][kk] = g["hv_killed_by"].get(kk, 0) + 1
    g["line_killed_n"] = len(line_lost)
    g["first_line_killed"] = line_lost[:2]
    own_destroy = sum(1 for e in ev if e[1] == "remove" and e[3] == us and e[4] in ("harvester", "conveyor", "splitter")
                      and killer(e[0], (e[5], e[6]), us) == "own/none")
    g["line_removed_no_enemy"] = own_destroy

    # 4. enemy spikes on our half
    espk = [lf for lf in life if lf["team"] == th and lf["kind"] == "spike" and ours_half((lf["x"], lf["y"]))]
    ourb = [lf for lf in life if lf["team"] == us and lf["kind"] == "builder_bot"]
    enb = {lf["id"]: lf for lf in life if lf["team"] == th and lf["kind"] == "builder_bot"}
    acts = {}
    for e in ev:
        if e[1] in ("build_action", "attack", "heal") and e[3] == us:
            kind = e[1]
            if kind == "build_action":
                pl = next((f for f in byr.get(e[0], ()) if f[1] == "place" and f[3] == us and (f[5], f[6]) == (e[6], e[7])),
                          None)
                kind = "build:" + (pl[4] if pl else "?")
            acts.setdefault(e[2], []).append((e[0], kind, (e[6], e[7])))
    spikes = []
    for lf in sorted(espk, key=lambda l: l["born"]):
        p, b = (lf["x"], lf["y"]), lf["born"]
        kills = []
        for e in ev:
            if e[1] == "remove" and e[3] == us and lf["born"] <= e[0] and (lf["died"] is None or e[0] <= lf["died"]) \
                    and ch((e[5], e[6]), p) <= 1:
                if any(f[1] == "fire" and f[2] == th and f[3] == "spike" and (f[4], f[5]) == p for f in byr.get(e[0], ())):
                    kills.append((e[0], e[4]))
        hits = {}
        for e in ev:
            if e[1] == "damage" and e[2] == lf["id"]:
                k = killer(e[0], p, th)
                hits[k.split("@")[0]] = hits.get(k.split("@")[0], 0) + 1
        s = {"tile": p, "born": b, "died": lf["died"], "d_core": cd(p, us), "beside_inlet": any(ch(p, q) <= 1 for q in inlets),
             "inlets_in_reach": sorted(q for q in inlets if ch(p, q) <= 1), "kills": len(kills),
             "kills_kind": {}, "first_kill": kills[0][0] if kills else None, "hits_taken": hits}
        for _, k in kills:
            s["kills_kind"][k] = s["kills_kind"].get(k, 0) + 1
        if s["d_core"] <= 4:
            ba = next((e for e in byr.get(b, []) + byr.get(b - 1, []) if e[1] == "build_action" and e[3] == th and
                       (e[6], e[7]) == p), None)
            if ba:
                bl = enb.get(ba[2])
                stand = (ba[4], ba[5])
                s["builder"] = ba[2]
                s["stand"] = stand
                if bl:
                    rr = b
                    while rr > bl["born"] and pos_at(bl, rr - 1) == stand:
                        rr -= 1
                    s["stood_rounds"] = b - rr
                    s["builder_born"] = [bl["born"], (bl["x"], bl["y"]), "their core" if cd((bl["x"], bl["y"]), th) <= 1
                                         else "elsewhere d_ourcore %d" % cd((bl["x"], bl["y"]), us)]
                    ent = None
                    for r0 in range(bl["born"], b + 1):
                        if ours_half(pos_at(bl, r0)):
                            if ent is None:
                                ent = r0
                        else:
                            ent = None
                    s["on_our_half_since"] = ent
                    s["warning_rounds"] = b - ent if ent is not None else None
                    near6 = next((r0 for r0 in range(bl["born"], b + 1) if cd(pos_at(bl, r0), us) <= 6), None)
                    s["within6_since"] = near6
                    # path last 12 rounds
                    s["path_tail"] = [(r0, pos_at(bl, r0)) for r0 in range(max(bl["born"], b - 12), b + 1)
                                      if r0 == max(bl["born"], b - 12) or pos_at(bl, r0) != pos_at(bl, r0 - 1)]
                    r1 = b
                    while r1 > bl["born"] and ch(pos_at(bl, r1 - 1), p) <= 5:
                        r1 -= 1
                    s["within5_of_site_rounds"] = b - r1
                w0 = (ent if (bl and ent is not None) else b - 10)
                near = []
                for ob in ourb:
                    if ob["born"] > b or (ob["died"] is not None and ob["died"] < w0):
                        continue
                    dmin = min((ch(pos_at(ob, r0), p), r0) for r0 in range(max(w0, ob["born"]), b + 1))
                    if dmin[0] <= 5:
                        a = [x for x in acts.get(ob["id"], ()) if w0 <= x[0] <= b + 4]
                        near.append({"id": ob["id"], "dmin": dmin[0], "at": dmin[1], "pos_b": pos_at(ob, b),
                                     "acts": a[:8], "n_acts": len(a)})
                s["our_builders_near"] = near
                sc = 100 + sum(INC.get(o["kind"], 0) for o in life if o["team"] == us and o["born"] <= b and
                               (o["died"] is None or o["died"] > b))
                s["our_cost_at_b"] = {k: sc * BASE[k] // 100 for k in ("spike", "mine", "barrier")}
                s["our_ti_at_b"] = R[b][us]["titanium"]
                hist = []
                for o in life:
                    if o["team"] == us and o["kind"] in ("barrier", "mine", "spike", "conveyor", "harvester", "splitter") and \
                            ((o["x"], o["y"]) == p or (o["x"], o["y"]) == stand) and o["born"] <= b:
                        hist.append((o["kind"], (o["x"], o["y"]), o["born"], o["died"],
                                     killer(o["died"], (o["x"], o["y"]), us) if o["died"] is not None else None))
                s["our_history_site_stand"] = hist
        spikes.append(s)
    g["enemy_spikes_our_half"] = spikes

    # 5. our responses
    first_es = spikes[0]["born"] if spikes else None
    osp = [lf for lf in life if lf["team"] == us and lf["kind"] == "spike"]
    g["our_spikes"] = {"n": len(osp), "on_our_half": sum(1 for lf in osp if ours_half((lf["x"], lf["y"]))),
                       "first": sorted(((lf["born"], (lf["x"], lf["y"])) for lf in osp))[:4]}
    g["our_mines"] = {"n": sum(1 for lf in life if lf["team"] == us and lf["kind"] == "mine"),
                      "triggered": sum(1 for e in ev if e[1] == "mine" and lid.get(e[2], {}).get("team") == us),
                      "enemy_mines_hit_us": sum(1 for e in ev if e[1] == "mine" and lid.get(e[2], {}).get("team") == th)}
    g["our_barriers"] = sum(1 for lf in life if lf["team"] == us and lf["kind"] == "barrier")
    g["our_heals"] = sum(1 for e in ev if e[1] == "heal" and e[3] == us)
    esp_tiles = {(s["tile"], s["born"], s["died"]) for s in spikes}
    att = [e for e in ev if e[1] == "attack" and e[3] == us and any((e[6], e[7]) == t and b0 <= e[0] and (d0 is None or e[0] <= d0)
                                                                   for t, b0, d0 in esp_tiles)]
    g["our_attacks_on_espikes"] = len(att)
    g["espikes_killed"] = sum(1 for s in spikes if s["died"] is not None)
    g["first_espike"] = first_es

    # 6. self-inflicted: own buildings on our inlets (not a conveyor into the core) over time, idle builders
    bad = []
    for lf in life:
        if lf["team"] == us and (lf["x"], lf["y"]) in inlets and lf["kind"] not in ("builder_bot", "conveyor", "core"):
            bad.append((lf["kind"], (lf["x"], lf["y"]), lf["born"], lf["died"]))
    g["own_noncv_on_inlet"] = bad
    idle = []
    for ob in ourb:
        end = ob["died"] if ob["died"] is not None else len(R) - 1
        times = sorted(x[0] for x in acts.get(ob["id"], ()))
        pts = [ob["born"]] + times + [end]
        gap = max((pts[i + 1] - pts[i], pts[i]) for i in range(len(pts) - 1))
        if gap[0] >= 60:
            tiles = {pos_at(ob, r0) for r0 in range(gap[1], gap[1] + gap[0])}
            idle.append((ob["id"], gap[1], gap[0], len(tiles)))
    g["idle_builders_60"] = idle
    g["builders_total"] = len(ourb)
    return g


if __name__ == "__main__":
    out = sys.argv[1]
    with Pool(8) as p:
        rows = p.map(one, sys.argv[2:])
    with open(out, "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    print("wrote", out, len(rows), "games,", sum(1 for r in rows if not r["win"]), "losses")
