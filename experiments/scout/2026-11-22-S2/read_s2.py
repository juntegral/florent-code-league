#!/usr/bin/env python3
"""Scout S2 layer 2 (docs/scout-method.md section 3): deep read of the four main games fixed in
experiments/scout/2026-11-22-layer01/selection.md section 3. Read-only: tools/replay/decode.py and
tools/replay/graphfeat.py parse the replays; no server call, no write outside this folder.

Games (selection.md section 3, the main four only; G-numbers are ours):
  G1 0d2e0eaa game 7 tjorn    A = we eat rocks (won, core_destroyed)  B = Merch Trader
  G2 0d2e0eaa game 2 fano     A = we eat rocks                        B = Merch Trader (won, core_destroyed)
  G3 c6e57173 game 3 dovre    A = we eat rocks                        B = Merch Trader (won, titanium_collected)
  G4 2ecff1f3 game 4 heimaey  A = Merch Trader                        B = we eat rocks (won, core_destroyed)
Every game passes tools/replay/render.py _refuse_holdout (sealed map, held-out set, held-out (team, map) pair) before it
is decoded; a refusal ends the script.

Definitions (rounds are replay rounds, decode.py convention: state after turns[0..r])
  d_own / d_enemy   Chebyshev distance from a tile to the 2x2 block of the own / enemy core (0 = on it, 1 = the ring).
  line              a team's harvesters and belts; "connected" = the team's core is reachable from it in its flow graph
                    (graphfeat.flow_graph/_reach_core, the same as layer 1's conn).
  spike/mine note   at the round a spike or mine is placed: d_own, d_enemy, enemy line tiles and own line tiles among the 8
                    neighbours (state of the previous round), whether the tile is ore. For a spike: shots (fire events
                    from its tile), enemy builders killed (an enemy builder removed in a round in which it took 12 damage
                    (R-SPK-01) and this spike fired, Chebyshev 1 from its tile; ties shared to every such spike), enemy
                    buildings it took HP from (12-damage events next to a firing spike with no enemy bot there).
  builder death     cause: "mine" (a mine_triggered event names it), "spike" (12 damage that round next to an enemy spike
                    that fired), "sentinel"/"gunner" (a fire event of that kind aimed at its tile), else "other". Doing:
                    its last 6 actions (build: the kind placed on the target tile that round; attack/heal: the kind on the
                    target tile) and its d_own / d_enemy.
  rebuild           a harvester placed on a tile where the same team had a harvester before.
  core kill         damage to the losing core by source: builder attacks on core tiles, turret fire aimed at core tiles
                    (by turret kind), other (launcher throws do no damage).
Usage: python3 -I experiments/scout/2026-11-22-S2/read_s2.py G1 [G2 ...] [--every 25]
Writes games/<G>/read.txt (all tables) and games/<G>/series.tsv next to this file; prints a short summary."""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
import graphfeat as G  # noqa: E402
import render  # noqa: E402

REPLAYS = os.environ.get("FLORENT_SCRATCH") or "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/florent/replays/"
GAMES = {
    "G1": ("0d2e0eaa-4a1c-4c39-bf51-8318df2f03b4", 7, "tjorn"),
    "G2": ("0d2e0eaa-4a1c-4c39-bf51-8318df2f03b4", 2, "fano"),
    "G3": ("c6e57173-31cb-453e-896d-8a982d336a2d", 3, "dovre"),
    "G4": ("2ecff1f3-20af-4acc-9f26-148da2bc2c1c", 4, "heimaey"),
}
SHORT = {"we eat rocks": "WER", "Merch Trader": "MT"}
LINE = ("harvester", "conveyor", "splitter")
N8 = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy]


def other(t):
    return "B" if t == "A" else "A"


def cheb_block(p, core):
    return max(max(core[0] - p[0], 0, p[0] - (core[0] + 1)), max(core[1] - p[1], 0, p[1] - (core[1] + 1)))


def names(mid):
    d = json.load(open(os.path.join(ROOT, "ops", "cache", "match_info", mid + ".json")))
    m = d["match"]
    return {"A": SHORT.get(m["teamAName"], m["teamAName"]), "B": SHORT.get(m["teamBName"], m["teamBName"])}


def run(gk, every):
    mid, n, mp_ = GAMES[gk]
    path = os.path.join(REPLAYS, "%s_game_%d.replay26" % (mid, n))
    render._refuse_holdout(path)           # SystemExit on a sealed map / held-out game
    nm = names(mid)
    D = decode.decode(path, with_entities=True)
    res = D["result"]
    hdr = D["header"]
    cores = {c["team"]: tuple(c["pos"]) for c in hdr["cores"]}
    rows = D["rounds"]
    N = len(rows)
    life = {lf["id"]: lf for lf in D["lifetimes"]}
    ev = {}
    for e in D["events"]:
        ev.setdefault(e[0], []).append(e)

    def pos_at(i, r):
        lf = life[i]
        x, y = lf["x"], lf["y"]
        for pr, px, py in lf.get("path", []):
            if pr > r:
                break
            x, y = px, py
        return (x, y)

    # ---- per-round states: conn, line sets, building map
    conn = {"A": [], "B": []}
    connv = {"A": [], "B": []}
    reach_tiles = {"A": [], "B": []}
    bld_by_r = []
    for st in G.iter_states(path):
        bm = {}
        for p, b in st.bld.items():
            bm[p] = (b["team"], b["kind"], b["id"])
        bld_by_r.append(bm)
        for t in "AB":
            gg = G.flow_graph(st, t)
            reach = G._reach_core(gg)
            ch = [p for p, k in gg["nodes"].items() if k == "harvester" and p in reach]
            conn[t].append(len(ch))
            connv[t].append(sum(1 for p in ch if st.env(*p) != G.ORE_TI))
            reach_tiles[t].append(set(p for p in gg["nodes"] if p in reach))

    def env(p):
        x, y = p
        if 0 <= y < len(hdr["rows"]) and 0 <= x < len(hdr["rows"][y]):
            return hdr["rows"][y][x]
        return None

    out = []
    P = out.append
    P("%s  %s game %d  map %s %dx%d  A=%s core %s  B=%s core %s" % (gk, mid[:8], n, mp_, hdr["width"], hdr["height"],
                                                                     nm["A"], cores.get("A"), nm["B"], cores.get("B")))
    P("result: winner %s (%s) by %s after %d turns; final ti_collected A %s B %s" % (
        res["winner"], nm.get(res["winner"]), res["win_condition"], res["turns"], res["a_titanium_collected"],
        res["b_titanium_collected"]))
    P("built (whole game): A %s" % json.dumps(res["built"]["A"], sort_keys=True))
    P("                    B %s" % json.dumps(res["built"]["B"], sort_keys=True))
    P("lost  (whole game): A %s" % json.dumps(res["lost"]["A"], sort_keys=True))
    P("                    B %s" % json.dumps(res["lost"]["B"], sort_keys=True))
    P("cores: A d_enemy of B core block = %d (Chebyshev between blocks)" % cheb_block(cores["A"], cores["B"]))

    # ---- series
    P("")
    P("== series every %d rounds (per team: conn(volt) harv ti ti_coll(+d) volt ammo bots spk mine sen gun lau bar core_hp)" % every)
    ser = ["r\tteam\tconn\tconnv\tharv\tti\tti_coll\tvolt\tammo\tbuilders\tspike\tmine\tsentinel\tgunner\tlauncher\tbarrier\tcore_hp"]
    prev_tc = {"A": 0, "B": 0}
    for r in list(range(0, N, every)) + ([N - 1] if (N - 1) % every else []):
        line = ["r%4d" % r]
        for t in "AB":
            x = rows[r][t]
            k = x["kinds"]
            line.append("%s: %d(%d) h%d ti%d tc%d(+%d) v%d a%d b%d s%d m%d S%d G%d L%d B%d hp%d" % (
                nm[t], conn[t][r], connv[t][r], k.get("harvester", 0), x["titanium"], x["titanium_collected"],
                x["titanium_collected"] - prev_tc[t], x["voltium"], x["ammo"], k.get("builder_bot", 0), k.get("spike", 0),
                k.get("mine", 0), k.get("sentinel", 0), k.get("gunner", 0), k.get("launcher", 0), k.get("barrier", 0),
                x["core_hp"]))
            prev_tc[t] = x["titanium_collected"]
        P("  ".join(line))
    for r in range(N):
        for t in "AB":
            x = rows[r][t]
            k = x["kinds"]
            ser.append("\t".join(str(v) for v in (r, nm[t], conn[t][r], connv[t][r], k.get("harvester", 0), x["titanium"],
                                                  x["titanium_collected"], x["voltium"], x["ammo"], k.get("builder_bot", 0),
                                                  k.get("spike", 0), k.get("mine", 0), k.get("sentinel", 0),
                                                  k.get("gunner", 0), k.get("launcher", 0), k.get("barrier", 0), x["core_hp"])))

    # ---- fires and damage index
    fires = {}       # r -> list of (team, kind, from, to)
    for e in D["events"]:
        if e[1] == "fire":
            fires.setdefault(e[0], []).append((e[2], e[3], (e[4], e[5]), (e[6], e[7])))
    dmg = {}         # r -> list of (id, team, kind, (x,y), delta)
    for e in D["events"]:
        if e[1] == "damage":
            dmg.setdefault(e[0], []).append((e[2], e[3], e[4], (e[5], e[6]), e[7]))
    removed = {}     # id -> round
    for e in D["events"]:
        if e[1] == "remove":
            removed[e[2]] = e[0]
    mine_ev = [e for e in D["events"] if e[1] == "mine"]
    mine_victim = {e[3]: e for e in mine_ev}

    # ---- spikes and mines
    P("")
    P("== spikes (placement round, team, tile, d_own, d_enemy, enemy line tiles adjacent [connected], own line adjacent,"
      " ore?, died, strikes (one per round), enemy builders killed, enemy building hits)")
    spike_ids = [lf for lf in D["lifetimes"] if lf["kind"] == "spike"]
    spike_stats = {}
    for lf in spike_ids:
        spike_stats[lf["id"]] = {"shots": 0, "kills": 0, "bhits": 0, "victims": []}
    # attribute spike shots. A spike strike can appear as several fire_turret updates in one round (one per target
    # tile, seen in G4: spike (11,1) has 4 fire rows in r121), so strikes are counted once per (round, spike tile).
    for r, fl in fires.items():
        for (tm, kind, fp, tp) in sorted(set((f[0], f[1], f[2], f[2]) for f in fl if f[1] == "spike")):
            sid = None
            for lf in spike_ids:
                if lf["team"] == tm and (lf["x"], lf["y"]) == fp and lf["born"] <= r and (lf["died"] is None or lf["died"] >= r):
                    sid = lf["id"]
            if sid is None:
                continue
            ss = spike_stats[sid]
            ss["shots"] += 1
            for (i, t2, k2, p2, d2) in dmg.get(r, []):
                if t2 != tm and max(abs(p2[0] - fp[0]), abs(p2[1] - fp[1])) <= 1 and d2 == -12:
                    if k2 == "builder_bot":
                        if removed.get(i) == r:
                            ss["kills"] += 1
                            ss["victims"].append(i)
                    else:
                        ss["bhits"] += 1
    for t in "AB":
        o = other(t)
        lst = [lf for lf in spike_ids if lf["team"] == t]
        P("  %s spikes: %d" % (nm[t], len(lst)))
        for lf in lst:
            p = (lf["x"], lf["y"])
            r0 = max(0, lf["born"] - 1)
            bm = bld_by_r[r0]
            el = sum(1 for dx, dy in N8 if bm.get((p[0] + dx, p[1] + dy), (None, None))[0] == o
                     and bm[(p[0] + dx, p[1] + dy)][1] in LINE)
            elc = sum(1 for dx, dy in N8 if (p[0] + dx, p[1] + dy) in reach_tiles[o][r0])
            ol = sum(1 for dx, dy in N8 if bm.get((p[0] + dx, p[1] + dy), (None, None))[0] == t
                     and bm[(p[0] + dx, p[1] + dy)][1] in LINE)
            ss = spike_stats[lf["id"]]
            P("    r%4d %s (%2d,%2d) d_own %2d d_enemy %2d  enemy_line %d [conn %d]  own_line %d  ore %s  died %s  shots %d"
              "  kills %d  bhits %d" % (lf["born"], nm[t], p[0], p[1], cheb_block(p, cores[t]), cheb_block(p, cores[o]), el,
                                        elc, ol, env(p) in ("2", "4"), lf["died"], ss["shots"], ss["kills"], ss["bhits"]))
    P("")
    P("== mines (placement round, team, tile, d_own, d_enemy, own line adjacent (N4/N8), nearest own line tile (Cheb),"
      " enemy line adjacent N8, ore?, fate)")
    mine_ids = [lf for lf in D["lifetimes"] if lf["kind"] == "mine"]
    by_mine = {e[2]: e for e in mine_ev}
    for t in "AB":
        o = other(t)
        lst = [lf for lf in mine_ids if lf["team"] == t]
        P("  %s mines: %d, triggered %d" % (nm[t], len(lst), sum(1 for lf in lst if lf["id"] in by_mine)))
        for lf in lst:
            p = (lf["x"], lf["y"])
            r0 = max(0, lf["born"] - 1)
            bm = bld_by_r[r0]
            own4 = sum(1 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if bm.get((p[0] + dx, p[1] + dy), (None, None))[0] == t
                       and bm[(p[0] + dx, p[1] + dy)][1] in LINE)
            own8 = sum(1 for dx, dy in N8 if bm.get((p[0] + dx, p[1] + dy), (None, None))[0] == t
                       and bm[(p[0] + dx, p[1] + dy)][1] in LINE)
            en8 = sum(1 for dx, dy in N8 if bm.get((p[0] + dx, p[1] + dy), (None, None))[0] == o
                      and bm[(p[0] + dx, p[1] + dy)][1] in LINE)
            ownline = [q for q, v in bm.items() if v[0] == t and v[1] in LINE]
            near = min((max(abs(q[0] - p[0]), abs(q[1] - p[1])) for q in ownline), default=None)
            if lf["id"] in by_mine:
                me = by_mine[lf["id"]]
                vic = life.get(me[3])
                fate = "TRIGGERED r%d victim %s %s" % (me[0], nm.get(vic["team"]) if vic else "?", vic["kind"] if vic else "?")
            elif lf["died"] is not None:
                fate = "removed r%d (not by trigger)" % lf["died"]
            else:
                fate = "alive at end"
            P("    r%4d %s (%2d,%2d) d_own %2d d_enemy %2d  own_line N4 %d N8 %d  nearest_own_line %s  enemy_line %d  ore %s  %s"
              % (lf["born"], nm[t], p[0], p[1], cheb_block(p, cores[t]), cheb_block(p, cores[o]), own4, own8, near, en8,
                 env(p) in ("2", "4"), fate))

    # ---- builder actions index (for "doing what")
    acts = {}   # id -> list of (r, what, target_kind, target_team, tile)
    place_at = {}
    for e in D["events"]:
        if e[1] == "place":
            place_at[(e[0], e[5], e[6])] = (e[3], e[4])
    for e in D["events"]:
        if e[1] in ("build_action", "attack", "heal"):
            r, i, tp = e[0], e[2], (e[6], e[7])
            if e[1] == "build_action":
                pk = place_at.get((r, tp[0], tp[1]))
                acts.setdefault(i, []).append((r, "build", pk[1] if pk else "?", pk[0] if pk else "?", tp))
            else:
                bm = bld_by_r[max(0, r - 1)]
                b = bm.get(tp)
                acts.setdefault(i, []).append((r, e[1], b[1] if b else "-", b[0] if b else "-", tp))

    P("")
    P("== builder deaths (round, team, born, tile, d_own, d_enemy, cause, last actions)")
    bots = [lf for lf in D["lifetimes"] if lf["kind"] == "builder_bot"]
    deaths = {"A": {}, "B": {}}
    for lf in bots:
        if lf["died"] is None:
            continue
        r = lf["died"]
        t = lf["team"]
        o = other(t)
        p = pos_at(lf["id"], r)
        cause = "other"
        if lf["id"] in mine_victim:
            cause = "mine"
        else:
            took = [d for d in dmg.get(r, []) if d[0] == lf["id"]]
            for (tm, kind, fp, tp) in fires.get(r, []):
                if tm != o:
                    continue
                if kind == "spike" and max(abs(fp[0] - p[0]), abs(fp[1] - p[1])) <= 1 and any(d[4] == -12 for d in took):
                    cause = "spike"
                elif kind in ("sentinel", "gunner") and tp == p:
                    cause = kind
            if cause == "other" and not took:
                cause = "no-damage (self-destruct/other)"
        deaths[t][cause] = deaths[t].get(cause, 0) + 1
        la = acts.get(lf["id"], [])[-6:]
        P("  r%4d %s born r%d at (%2d,%2d) d_own %2d d_enemy %2d  cause %-8s  last: %s" % (
            r, nm[t], lf["born"], p[0], p[1], cheb_block(p, cores[t]), cheb_block(p, cores[o]), cause,
            "; ".join("r%d %s %s%s(%d,%d)" % (a[0], a[1], a[2], "" if a[3] in ("?", "-") else "/" + nm.get(a[3], a[3]),
                                             a[4][0], a[4][1]) for a in la)))
    for t in "AB":
        P("  %s builder deaths by cause: %s (builders spawned %d)" % (nm[t], json.dumps(deaths[t], sort_keys=True),
                                                                    sum(1 for lf in bots if lf["team"] == t)))

    # ---- builder activity summary per team (where and what)
    P("")
    P("== builder actions by team, kind of action x target kind x zone (zone: d_enemy<=6 'enemy', d_own<=6 'home', else 'mid'"
      "; zone of the target tile)")
    for t in "AB":
        o = other(t)
        cnt = {}
        for lf in bots:
            if lf["team"] != t:
                continue
            for a in acts.get(lf["id"], []):
                de, do = cheb_block(a[4], cores[o]), cheb_block(a[4], cores[t])
                z = "enemy" if de <= 6 else ("home" if do <= 6 else "mid")
                key = "%s %s%s %s" % (a[1], a[2], "" if a[3] in ("?", "-") or a[3] == t else "(enemy)", z)
                cnt[key] = cnt.get(key, 0) + 1
        P("  %s: %s" % (nm[t], ", ".join("%s %d" % kv for kv in sorted(cnt.items(), key=lambda kv: -kv[1]))))

    # ---- first contact
    P("")
    P("== first contact")
    for t in "AB":
        o = other(t)
        fd = next((r for r in range(N) for d in dmg.get(r, []) if d[1] == o), None)
        fdk = None
        if fd is not None:
            fdk = [(d[2], d[3]) for d in dmg[fd] if d[1] == o]
        fa = next((a for lf in sorted(bots, key=lambda z: z["born"]) if lf["team"] == t for a in acts.get(lf["id"], [])
                   if a[1] == "attack" and a[3] == o), None)
        fa = min((a for lf in bots if lf["team"] == t for a in acts.get(lf["id"], []) if a[1] == "attack" and a[3] == o),
                 default=None, key=lambda a: a[0])
        near = None
        for r in range(N):
            for lf in bots:
                if lf["team"] != t or lf["born"] > r or (lf["died"] is not None and lf["died"] < r):
                    continue
                if cheb_block(pos_at(lf["id"], r), cores[o]) <= 6:
                    near = (r, lf["id"], pos_at(lf["id"], r))
                    break
            if near:
                break
        P("  %s: first damage dealt to %s r%s %s; first builder attack on an %s building %s; first %s builder within"
          " Chebyshev 6 of %s core: %s" % (nm[t], nm[o], fd, fdk, nm[o], fa, nm[t], nm[o], near))
        sp = [lf for lf in spike_ids if lf["team"] == t]
        fwd = [lf for lf in sp if cheb_block((lf["x"], lf["y"]), cores[o]) < cheb_block((lf["x"], lf["y"]), cores[t])]
        P("    spikes on the enemy side of the board (d_enemy < d_own): %d of %d; first at r%s" % (
            len(fwd), len(sp), fwd[0]["born"] if fwd else None))

    # ---- cuts: line tiles of t removed after damage with conn dropping
    P("")
    P("== cuts suffered (line tile of t removed after damage, conn(r) < conn(r-1)); means = what hit the tile in r-5..r")
    hits = {"A": {}, "B": {}}
    for r in range(N):
        for e in ev.get(r, []):
            if e[1] == "attack":
                hits[other(e[3])].setdefault((e[6], e[7]), []).append((r, "builder"))
            elif e[1] == "fire":
                if e[2]:
                    hits[other(e[2])].setdefault((e[6], e[7]), []).append((r, e[3]))
    spike_tiles = {}
    for lf in spike_ids:
        spike_tiles[lf["id"]] = lf
    cutlist = {"A": [], "B": []}
    for r in range(1, N):
        dset = set(d[0] for d in dmg.get(r, [])) | set(d[0] for d in dmg.get(r - 1, []))
        for e in ev.get(r, []):
            if e[1] == "remove" and e[4] in LINE:
                t = e[3]
                tile = (e[5], e[6])
                if e[2] in dset and tile in reach_tiles[t][r - 1] and conn[t][r] < conn[t][r - 1]:
                    means = set(m for (rr, m) in hits[t].get(tile, []) if r - 5 <= rr <= r)
                    # spike strikes hit all 8 neighbours: a firing enemy spike next to the tile counts as 'spike'
                    for (tm, kind, fp, tp) in fires.get(r, []) + fires.get(r - 1, []):
                        if tm == other(t) and kind == "spike" and max(abs(fp[0] - tile[0]), abs(fp[1] - tile[1])) <= 1:
                            means.add("spike")
                    cutlist[t].append((r, e[4], tile, cheb_block(tile, cores[t]), sorted(means), conn[t][r - 1], conn[t][r]))
    for t in "AB":
        P("  %s: %d cut events" % (nm[t], len(cutlist[t])))
        for c in cutlist[t]:
            P("    r%4d %s (%2d,%2d) d_own %d means %s conn %d->%d" % (c[0], c[1], c[2][0], c[2][1], c[3], c[4], c[5], c[6]))

    # ---- harvester rebuilds
    P("")
    P("== harvesters: built, rebuilt on a tile that had held the same team's harvester before, lost")
    for t in "AB":
        seen = set()
        reb = []
        nb = 0
        for lf in sorted((lf for lf in D["lifetimes"] if lf["kind"] == "harvester" and lf["team"] == t), key=lambda z: z["born"]):
            nb += 1
            p = (lf["x"], lf["y"])
            if p in seen:
                reb.append(lf["born"])
            seen.add(p)
        lost = [lf["died"] for lf in D["lifetimes"] if lf["kind"] == "harvester" and lf["team"] == t and lf["died"] is not None]
        P("  %s: built %d, distinct tiles %d, rebuilds %d (rounds %s), lost %d (rounds %s)" % (
            nm[t], nb, len(seen), len(reb), reb[:60], len(lost), sorted(lost)[:60]))

    # ---- last 100 rounds
    P("")
    lo = max(0, N - 100)
    P("== last 100 rounds (r%d..r%d): built by kind, ti_collected gained, ti/volt/ammo change" % (lo, N - 1))
    for t in "AB":
        bk = {}
        for lf in D["lifetimes"]:
            if lf["team"] == t and lf["born"] >= lo and lf["kind"] != "core":
                bk[lf["kind"]] = bk.get(lf["kind"], 0) + 1
        a, b = rows[lo][t], rows[N - 1][t]
        na = sum(1 for lf in bots if lf["team"] == t for x in acts.get(lf["id"], []) if x[0] >= lo and x[1] == "attack")
        nh = sum(1 for lf in bots if lf["team"] == t for x in acts.get(lf["id"], []) if x[0] >= lo and x[1] == "heal")
        P("  %s: built %s; ti_collected +%d; ti %d->%d; volt %d->%d; ammo %d->%d; volt_collected +%d; builder attacks %d,"
          " heals %d" % (nm[t], json.dumps(bk, sort_keys=True), b["titanium_collected"] - a["titanium_collected"],
                        a["titanium"], b["titanium"], a["voltium"], b["voltium"], a["ammo"], b["ammo"],
                        b["voltium_collected"] - a["voltium_collected"], na, nh))

    # ---- core damage
    P("")
    P("== core damage by source (team whose core is hit: per source, total damage, first/last round)")
    for t in "AB":
        o = other(t)
        ct_ = cores[t]
        ctiles = {(ct_[0] + dx, ct_[1] + dy) for dx in (0, 1) for dy in (0, 1)}
        cid = next(lf["id"] for lf in D["lifetimes"] if lf["kind"] == "core" and lf["team"] == t)
        src = {}
        for r in range(N):
            took = sum(-d[4] for d in dmg.get(r, []) if d[0] == cid)
            if not took:
                continue
            ks = []
            for e in ev.get(r, []):
                if e[1] == "attack" and e[3] == o and (e[6], e[7]) in ctiles:
                    ks.append(("builder_attack", 2))
                elif e[1] == "fire" and e[2] == o and (e[6], e[7]) in ctiles:
                    ks.append((e[3], {"sentinel": 18, "gunner": 7}.get(e[3], 0)))
            expl = sum(v for k, v in ks)
            for k, v in ks:
                s = src.setdefault(k, [0, r, r, 0])
                s[0] += v
                s[2] = r
                s[3] += 1
            if took != expl:
                s = src.setdefault("unexplained", [0, r, r, 0])
                s[0] += took - expl
                s[2] = r
                s[3] += 1
        heal_core = sum(1 for lf in bots if lf["team"] == t for x in acts.get(lf["id"], []) if x[1] == "heal" and x[4] in ctiles)
        P("  %s core (hit by %s): %s; heals on own core %d; core hp end %d" % (
            nm[t], nm[o], ", ".join("%s dmg %d (%d events) r%d-r%d" % (k, v[0], v[3], v[1], v[2]) for k, v in sorted(src.items())),
            heal_core, rows[N - 1][t]["core_hp"]))

    # ---- turrets of other kinds near cores
    P("")
    P("== sentinels / gunners / launchers / barriers placed (round, team, tile, d_own, d_enemy)")
    for t in "AB":
        o = other(t)
        lst = [lf for lf in D["lifetimes"] if lf["team"] == t and lf["kind"] in ("sentinel", "gunner", "launcher", "barrier")]
        P("  %s: %s" % (nm[t], "; ".join("r%d %s (%d,%d) %d/%d%s" % (lf["born"], lf["kind"], lf["x"], lf["y"],
                                                                      cheb_block((lf["x"], lf["y"]), cores[t]),
                                                                      cheb_block((lf["x"], lf["y"]), cores[o]),
                                                                      "" if lf["died"] is None else " died r%d" % lf["died"])
                                             for lf in lst)))

    # ---- added after reading G1-G2 (G3-G4 had been decoded by the first run but their output not yet read): sentinel duels, core healing rate, mine removal, throws
    P("")
    P("== sentinels: born, tile, d_own/d_enemy, died, shots fired, shots at the enemy core, what took its HP (enemy builder"
      " attacks x2, enemy turret fire), heals received")
    for t in "AB":
        o = other(t)
        oc = cores[o]
        octiles = {(oc[0] + dx, oc[1] + dy) for dx in (0, 1) for dy in (0, 1)}
        for lf in [lf for lf in D["lifetimes"] if lf["team"] == t and lf["kind"] == "sentinel"]:
            p = (lf["x"], lf["y"])
            sh = [f for r_, fl in fires.items() for f in fl if f[0] == t and f[1] == "sentinel" and f[2] == p
                  and lf["born"] <= r_ and (lf["died"] is None or r_ <= lf["died"])]
            atk = sum(1 for e in D["events"] if e[1] == "attack" and e[3] == o and (e[6], e[7]) == p
                      and lf["born"] <= e[0] and (lf["died"] is None or e[0] <= lf["died"]))
            tf = sum(1 for r_, fl in fires.items() for f in fl if f[0] == o and f[1] in ("sentinel", "gunner") and f[3] == p
                     and lf["born"] <= r_ and (lf["died"] is None or r_ <= lf["died"]))
            hl = sum(1 for e in D["events"] if e[1] == "heal" and e[3] == t and (e[6], e[7]) == p
                     and lf["born"] <= e[0] and (lf["died"] is None or e[0] <= lf["died"]))
            P("  %s r%d (%d,%d) %d/%d died %s: shots %d, at core %d; enemy builder hits %d, enemy turret shots %d; heals %d" % (
                nm[t], lf["born"], p[0], p[1], cheb_block(p, cores[t]), cheb_block(p, oc), lf["died"], len(sh),
                sum(1 for f in sh if f[3] in octiles), atk, tf, hl))
    P("")
    P("== core duel by 25-round window: damage to the core, heals on it (+4 each, R-HEAL-01), own sentinels alive (max)")
    for t in "AB":
        o = other(t)
        ct_ = cores[t]
        ctiles = {(ct_[0] + dx, ct_[1] + dy) for dx in (0, 1) for dy in (0, 1)}
        cid = next(lf["id"] for lf in D["lifetimes"] if lf["kind"] == "core" and lf["team"] == t)
        cells = []
        for w0 in range(0, N, 25):
            w1 = min(N, w0 + 25)
            dm = sum(-d[4] for r_ in range(w0, w1) for d in dmg.get(r_, []) if d[0] == cid)
            he = sum(1 for e in D["events"] if e[1] == "heal" and e[3] == t and (e[6], e[7]) in ctiles and w0 <= e[0] < w1)
            sen_o = max(rows[r_][o]["kinds"].get("sentinel", 0) for r_ in range(w0, w1))
            if dm or he:
                cells.append("r%d-%d dmg %d heal %d (+%d) %s sentinels<=%d" % (w0, w1 - 1, dm, he, 4 * he, nm[o], sen_o))
        P("  %s core: %s" % (nm[t], "; ".join(cells) if cells else "never hit, never healed"))
    P("")
    P("== mine removals (not by trigger): what took its HP in its last 2 rounds (enemy spike strike next to it, enemy builder"
      " attack) or none (owner's destroy); what stood on the tile within 3 rounds after")
    for t in "AB":
        o = other(t)
        cause = {}
        for lf in [lf for lf in mine_ids if lf["team"] == t and lf["died"] is not None and lf["id"] not in by_mine]:
            r = lf["died"]
            p = (lf["x"], lf["y"])
            took = [d for r_ in (r - 1, r) for d in dmg.get(r_, []) if d[0] == lf["id"]]
            by = "none"
            if took:
                by = "damage"
                for r_ in (r - 1, r):
                    for (tm, kind, fp, tp) in fires.get(r_, []):
                        if tm == o and kind == "spike" and max(abs(fp[0] - p[0]), abs(fp[1] - p[1])) <= 1:
                            by = "enemy spike"
                    if any(e[1] == "attack" and e[3] == o and (e[6], e[7]) == p for e in ev.get(r_, [])):
                        by = "enemy builder attack"
            after = None
            for r_ in range(r, min(N, r + 4)):
                b = bld_by_r[r_].get(p)
                if b is not None and b[2] != lf["id"]:
                    after = "%s %s r%d" % (nm[b[0]], b[1], r_)
                    break
            k = "%s -> %s" % (by, after.split(" r")[0] if after else "empty")
            cause[k] = cause.get(k, 0) + 1
        P("  %s: %s" % (nm[t], "; ".join("%s: %d" % kv for kv in sorted(cause.items(), key=lambda kv: -kv[1])) or "none"))
    P("")
    P("== builder throws (a builder's position changes by more than 1 tile in one round: a launcher throw, R-LAU-02)")
    for t in "AB":
        o = other(t)
        th = []
        for lf in bots:
            if lf["team"] != t:
                continue
            prev = (lf["x"], lf["y"])
            for pr, px, py in lf.get("path", []):
                if abs(px - prev[0]) + abs(py - prev[1]) > 1:
                    th.append((pr, prev, (px, py)))
                prev = (px, py)
        th.sort()
        P("  %s: %d throws%s" % (nm[t], len(th), "; " + "; ".join("r%d %s->%s d_enemy %d->%d" % (
            r_, a, b, cheb_block(a, cores[o]), cheb_block(b, cores[o])) for r_, a, b in th[:25]) if th else ""))
    gd = os.path.join(HERE, "games", gk)
    os.makedirs(gd, exist_ok=True)
    with open(os.path.join(gd, "read.txt"), "w") as f:
        f.write("\n".join(out) + "\n")
    with open(os.path.join(gd, "series.tsv"), "w") as f:
        f.write("\n".join(ser) + "\n")
    print("%s: wrote games/%s/read.txt (%d lines), series.tsv; %s won by %s at %d" % (
        gk, gk, len(out), nm.get(res["winner"]), res["win_condition"], res["turns"]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("games", nargs="+", choices=sorted(GAMES))
    ap.add_argument("--every", type=int, default=25)
    a = ap.parse_args()
    for g in a.games:
        run(g, a.every)


if __name__ == "__main__":
    main()
