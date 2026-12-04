"""Voltium usage per team per game from server replays.
usage: python3 -I experiments/2026-12-04-voltium/volt.py REPLAY... > rows.jsonl
Each replay yields two rows (side A and side B). Side names come from the file name: NAME_map_SIDE where SIDE is OUR side
(dlb.py), so the opponent 'NAME' is the other side.
"""
import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode as D

DV = {"north": (0, -1), "northeast": (1, -1), "east": (1, 0), "southeast": (1, 1), "south": (0, 1),
      "southwest": (-1, 1), "west": (-1, 0), "northwest": (-1, -1)}


def analyse(path):
    rp = D.read_replay(path)
    mp = rp["map"]
    W, H = mp["width"], mp["height"]
    rows = [r.get("tiles", []) for r in mp["rows"]]
    ore = [(x, y) for y, r in enumerate(rows) for x, t in enumerate(r) if t == 4]
    cores = {D.team_name(c.get("team", 0)): D._pos(c["position"]) for c in mp["cores"]}
    def own(tm, p):  # is ore p closer to team tm's core
        o = "B" if tm == "A" else "A"
        d = lambda c: (p[0] - c[0]) ** 2 + (p[1] - c[1]) ** 2
        return d(cores[tm]) < d(cores[o])
    ents = {}
    life = []
    pl = {"A": {}, "B": {}}
    series = {"A": [], "B": []}  # per round: voltium_collected, voltium, ammo
    fires = {"A": {"gunner": [], "sentinel": []}, "B": {"gunner": [], "sentinel": []}}
    snap = {}  # round -> {tile: entity} snapshot of conveyors/harvesters/cores at selected rounds
    SNAP = (150, 300, 600)
    bypos = {}
    turns = rp["turns"]
    for r, t in enumerate(turns):
        for u in t.get("updates", []):
            if "place_entity" in u:
                e = u["place_entity"]["entity"]
                k = D._kind_of(e)
                if k is None: continue
                tm = D.team_name(e.get("team", 0))
                p = D._pos(e.get("position"))
                row = {"id": e["id"], "team": tm, "kind": k, "p": p, "born": r, "died": None}
                if k == "harvester":
                    row["res"] = e["harvester"].get("resource_type", 0)
                if k in ("conveyor", "splitter"):
                    row["dir"] = D.DIRS[e[k].get("direction", 0)]
                ents[e["id"]] = row
                life.append(row)
                if k != "builder_bot":
                    bypos[p] = row
            elif "remove_entity" in u:
                e = ents.pop(u["remove_entity"].get("id", 0), None)
                if e:
                    e["died"] = r
                    if e["kind"] != "builder_bot" and bypos.get(e["p"]) is e:
                        del bypos[e["p"]]
            elif "update_players" in u:
                for key, tm in (("a", "A"), ("b", "B")):
                    if key in u["update_players"].get("players", {}):
                        pl[tm] = u["update_players"]["players"][key]
            elif "fire_turret" in u:
                f = D._pos(u["fire_turret"].get("from"))
                s = bypos.get(f)
                if s and s["kind"] in ("gunner", "sentinel"):
                    fires[s["team"]][s["kind"]].append(r)
        for tm in "AB":
            p = pl[tm]
            series[tm].append((p.get("voltium_collected", 0), p.get("voltium", 0), p.get("ammo", 0)))
        if r in SNAP:
            snap[r] = dict(bypos)
    return rp, ore, cores, own, life, series, fires, snap, len(turns)


def chain(snap, start_tiles, core_tiles):
    """follow conveyors from tiles adjacent to a harvester; return set of tiles visited"""
    seen = set()
    stack = []
    for t in start_tiles:
        stack.append(t)
    while stack:
        t = stack.pop()
        if t in seen: continue
        e = snap.get(t)
        if not e or e["kind"] not in ("conveyor", "splitter"): continue
        seen.add(t)
        if e["kind"] == "conveyor" and e["dir"] in DV:
            d = DV[e["dir"]]
            stack.append((t[0] + d[0], t[1] + d[1]))
        else:  # splitter: all 8 neighbours that are conveyors (approx.)
            for d in DV.values():
                stack.append((t[0] + d[0], t[1] + d[1]))
    return seen


def run(path):
    base = os.path.basename(path)[:-4]
    if "~" in base:
        nA, nB, mapn, _ = base.split("~")
        names = {"A": nA.replace("_", " "), "B": nB.replace("_", " ")}
        nm, our = None, None
    else:
        nm, mapn, our = base.rsplit("_", 2)
        names = None
    rp, ore, cores, own, life, series, fires, snap, n = analyse(path)
    win = D.team_name(rp["winner"]) if "winner" in rp else None
    out = []
    for tm in "AB":
        opp = "B" if tm == "A" else "A"
        who = names[tm] if names else ("US" if tm == our else nm)
        vh = [e for e in life if e["team"] == tm and e["kind"] == "harvester" and e.get("res") == 4]
        th = [e for e in life if e["team"] == tm and e["kind"] == "harvester" and e.get("res") == 1]
        ownh = [e for e in vh if own(tm, e["p"])]
        enh = [e for e in vh if not own(tm, e["p"])]
        turr = [e for e in life if e["team"] == tm and e["kind"] in ("gunner", "sentinel")]
        vc = series[tm]
        first_deliv = next((r for r, v in enumerate(vc) if v[0] > 0), None)
        vcol = vc[-1][0]
        ammo_end = vc[-1][2]
        volt_end = vc[-1][1]
        spent = 2 * (vcol - volt_end) - ammo_end  # ammo shot (conversion total - balance)
        def alive(r): return sum(1 for e in vh if e["born"] <= r and (e["died"] is None or e["died"] > r))
        # sharing: at round 300 (or the last snapshot), volt harvesters alive; chain tiles; Ti harvesters touching chain
        shared = None
        for sr in (300, 150):
            if sr in snap and alive(sr):
                s = snap[sr]
                tot_ti = 0; nvh = 0
                tis = [e for e in th if e["born"] <= sr and (e["died"] is None or e["died"] > sr)]
                for h in vh:
                    if not (h["born"] <= sr and (h["died"] is None or h["died"] > sr)): continue
                    nvh += 1
                    nb = [(h["p"][0] + dx, h["p"][1] + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
                    ch = chain(s, nb, None)
                    touching = set()
                    for t in tis:
                        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                            if (t["p"][0] + dx, t["p"][1] + dy) in ch: touching.add(t["id"])
                    tot_ti += len(touching)
                shared = [sr, nvh, round(tot_ti / max(nvh, 1), 1)]
                break
        ev = sorted([(e["born"], 1) for e in vh] + [(e["died"], -1) for e in vh if e["died"] is not None])
        cur = peak = 0
        for _, dlt in ev:
            cur += dlt; peak = max(peak, cur)
        out.append({"vh_peak": peak, "who": who, "team": who, "opp": names[opp] if names else (nm if who == "US" else "US"), "map": mapn, "side": tm,
                    "win": win == tm, "rounds": n, "ore": len(ore), "ore_own": sum(own(tm, o) for o in ore),
                    "vh_total": len(vh), "vh_own": len(ownh), "vh_enemy": len(enh),
                    "vh_first": min((e["born"] for e in vh), default=None),
                    "vh_alive": {str(r): alive(r) for r in (50, 100, 200, 400, 800)},
                    "vh_lost": sum(1 for e in vh if e["died"] is not None),
                    "ti_h": len(th), "deliv_first": first_deliv, "vcol": vcol, "volt_end": volt_end,
                    "ammo_spent": spent, "ammo_end": ammo_end,
                    "gun": sum(e["kind"] == "gunner" for e in turr), "sent": sum(e["kind"] == "sentinel" for e in turr),
                    "turret_first": min((e["born"] for e in turr), default=None),
                    "fire_first": min([x for k in fires[tm].values() for x in k[:1]], default=None),
                    "shots_g": len(fires[tm]["gunner"]), "shots_s": len(fires[tm]["sentinel"]),
                    "shared": shared, "file": base})
    return out


if __name__ == "__main__":
    for p in sys.argv[1:]:
        try:
            for row in run(p):
                print(json.dumps(row))
        except Exception as ex:
            print(json.dumps({"error": str(ex), "file": p}), file=sys.stderr)
