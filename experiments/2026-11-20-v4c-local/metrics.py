"""Per-team game metrics from a replay, for the v4c gates (read only; tools/replay/decode.py does the parsing).

  spike_deaths  builder bots of the team removed in a round (or the round after) in which an enemy spike within
                Chebyshev 1 of the bot's last tile fired and the bot took damage (a spike strike hits the 8 tiles
                around it, R-SPK-01)
  mine_deaths   builder bots of the team that set off an enemy mine (mine_triggered events)
  ti200         titanium collected by round 200 (by the last round when the game ended earlier; end200 is then True)
  depart        first round whose S_HEAD (store slot 0, bits 18-20, bots/v4c/comms.py pack_head) shows a strike phase
                >= 1 (GO); None if never. Only meaningful for bots with the v3 store layout (v3, v4*).
  place, fire   first round with phase >= 2 (PLACE) and >= 3 (FIRE)
  attacks, attacks_max_tile   builder attacks (2 Ti each, R-SCALE-03) and the most on one target tile
  gun_shots, gun_max_tile     gunner shots and the most at one target tile
  spawn_in_reach              builders placed on a tile within Chebyshev 1 of an enemy spike standing then
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402


def phases(path):
    """First rounds with strike phase >= 1, 2, 3 per team, read from the per-round communication arrays."""
    rp = decode.read_replay(path)
    first = {"A": [None, None, None], "B": [None, None, None]}
    for r, turn in enumerate(rp.get("turns", [])):
        for u in turn.get("updates", []):
            if "update_players" not in u:
                continue
            pl = u["update_players"].get("players", {})
            for key, tm in (("a", "A"), ("b", "B")):
                p = pl.get(key)
                if not p or "communication" not in p or not p["communication"]:
                    continue
                v = p["communication"][0] & 0xFFFFFFFF
                if not (v >> 24) & 1:
                    continue        # head not valid
                ph = (v >> 18) & 7
                for k in range(3):
                    if ph >= k + 1 and first[tm][k] is None:
                        first[tm][k] = r
    return first


def metrics(path):
    out = decode.decode(path, with_entities=True)
    ev = out["events"]
    fires = {}
    for e in ev:
        if e[1] == "fire" and e[3] == "spike" and e[2]:
            fires.setdefault(e[0], []).append((e[2], e[4], e[5]))
    dmg = set()
    for e in ev:
        if e[1] == "damage" and e[4] == "builder_bot":
            dmg.add((e[0], e[2]))
    mine_v = {}
    ids = {lf["id"]: lf["team"] for lf in out["lifetimes"]}
    for e in ev:
        if e[1] == "mine":
            t = ids.get(e[3])
            if t:
                mine_v[t] = mine_v.get(t, 0) + 1
    sd = {"A": 0, "B": 0}
    for e in ev:
        if e[1] != "remove" or e[4] != "builder_bot":
            continue
        r, i, tm, x, y = e[0], e[2], e[3], e[5], e[6]
        hit = False
        for rr in (r, r - 1):
            if (rr, i) not in dmg:
                continue
            for (ft, fx, fy) in fires.get(rr, []):
                if ft != tm and abs(fx - x) <= 1 and abs(fy - y) <= 1:
                    hit = True
        if hit:
            sd[tm] += 1
    att = {"A": {}, "B": {}}
    gun = {"A": {}, "B": {}}
    for e in ev:
        if e[1] == "attack":
            k = (e[6], e[7])
            att[e[3]][k] = att[e[3]].get(k, 0) + 1
        elif e[1] == "fire" and e[3] == "gunner" and e[2]:
            k = (e[6], e[7])
            gun[e[2]][k] = gun[e[2]].get(k, 0) + 1
    # builders spawned on a tile in reach of an enemy spike standing at that round (C3 d: should be 0)
    alive = {}
    spawn_in = {"A": 0, "B": 0}
    for e in ev:
        if e[1] == "place" and e[4] == "spike":
            alive[e[2]] = (e[3], e[5], e[6])
        elif e[1] == "remove" and e[2] in alive:
            del alive[e[2]]
        elif e[1] == "place" and e[4] == "builder_bot":
            tm, x, y = e[3], e[5], e[6]
            if any(st != tm and abs(sx - x) <= 1 and abs(sy - y) <= 1 for st, sx, sy in alive.values()):
                spawn_in[tm] += 1
    ph = phases(path)
    rows = out["rounds"]
    res = {}
    for t in "AB":
        k = min(200, len(rows) - 1)
        res[t] = {"spike_deaths": sd[t], "mine_deaths": mine_v.get(t, 0),
                  "ti200": rows[k][t]["titanium_collected"], "end200": k < 200,
                  "harv200": rows[k][t]["kinds"].get("harvester", 0),
                  "depart": ph[t][0], "place": ph[t][1], "fire": ph[t][2],
                  "builders_built": out["result"]["built"][t].get("builder_bot", 0),
                  "W": out["header"]["width"], "spawn_in_reach": spawn_in[t],
                  "attacks": sum(att[t].values()), "attacks_max_tile": max(att[t].values() or [0]),
                  "gun_shots": sum(gun[t].values()), "gun_max_tile": max(gun[t].values() or [0])}
    return res


def fold_stats(units):
    """Sum the C3/C6 counters of one team's V3 report lines (units: [(type, stats)])."""
    out = {}
    lost = set()
    for ty, st in units:
        for k, v in st.items():
            if k == "c3_lost":
                lost.update(v)
            elif k == "closed_ever":
                out.setdefault("closed_ever", [])
                for o in v:
                    if o not in out["closed_ever"]:
                        out["closed_ever"].append(o)
            elif isinstance(v, (int, float)):
                out[k] = out.get(k, 0) + v
    out["c3_lost"] = sorted(lost)
    return out
