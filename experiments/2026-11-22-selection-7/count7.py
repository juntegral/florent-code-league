#!/usr/bin/env python3
"""Selection argument 7 (economy map G8: what binds our economy): per-game counts in OUR games. Read-only. Counts only;
nothing here is a verdict. Written and committed before any game of this count was decoded.

Games
  pool        experiments/scout/2026-11-22-layer01/scene_table.py pool(): every ops/features file; a game is refused when, for
              EITHER team id, tools/replay/holdout.py Holdout.why or graphfeat.refuse_holdout refuses (sealed map, held-out
              set, held-out (team, map) pair). Here, BEFORE that: the sealed maps and the verdict maps (lofoten, samso,
              inari) are dropped by name and never decoded. ops/cache/match_info is never printed.
  ours        one team is "meowsaurus" and our server version is 5 (bots/v4d), 10 (v11), 11 (v12) or 12 (v13): the four
              share the economy posture under question (bots/*/config.py: n_open 4, n_max 6, volt.first True,
              anti_turret "gunner", build_order "out").
  pop         top8 = opponent rank 1-8 in loop/ladder/20261122T114638Z-ladder.json (the latest snapshot); band = every
              other opponent.
  map class   from the map, not from results: D = walk distance (4-neighbour BFS over non-wall, non-void tiles) between
              the two core blocks. pit = the map has a pit (header "pit"; oresund in this pool). near: D <= 20; far: D > 20.
              The per-map table is printed as well, so the class cut hides nothing.
  pressure    first_hit = first round an entity of ours takes damage (decode "damage" events of our team).
              early: first_hit <= 50; mid: 51-150; late: > 150 or never. 50 = half of the window W1 (modelling choice;
              the sensitivity cut 30 / 80 is printed too). contact = first round an enemy builder stands within
              Chebyshev 4 of our core block.

Per sample round r = 5, 10, ..., 250 (state after round r; W1 = samples 5..100, W2 = 105..250)
  scale       [model] 1 + sum of the shares of our live entities (doc:1334, doc:1395; R-SCALE-01, R-SCALE-04)
  receivers   our core block and our belts from which the core is reachable (graphfeat.flow_graph, _reach_core)
  own-half ore  an ore tile whose walk distance to our core block is strictly less than to theirs (static, round 0)
  free ore    an own-half ore tile with no building of either team, not on the 8 neighbours of a live enemy spike
              (R-SPK-01), with no enemy builder on it. Titanium and voltium apart.
  chain(o)    conveyors needed from ore o to a receiver: 0 if o is orthogonally next to a receiver (R-HAR-01, R-CNV-02),
              else 1 + the BFS steps over empty non-wall non-void tiles from an orthogonal neighbour of o to a tile
              orthogonally next to a receiver [model: conveyor facing ignored]
  cost(o)     floor(20 x scale) + chain(o) x floor(3 x scale)   (harvester 20, conveyor 3 base: doc:1701-1703)
  c_min       min cost(o) over free titanium ore (None when there is none)
  free builder  a builder of ours alive for the whole window r-4..r (born before r-5: R-CORE-03) that in at least 3 of
              those 5 rounds neither moved nor acted (no build_action / heal / attack event of its id). Sensitivity:
              "strict" = idle in at least 1 round, "loose" = idle in all 5.
  label       TI    free titanium ore exists and our titanium < c_min                    (money is the gate)
              POS   no free titanium ore of our half                                      (position is the gate)
              TURN  free titanium ore, titanium >= c_min, no free builder                  (builder turns are the gate)
              LOGIC free titanium ore, titanium >= c_min, a free builder                    (no resource gate: our rules hold back)
  overlays    AMMO_SG  an enemy gunner/sentinel alive within Chebyshev 8 of our core block or on the 8 neighbours of a
                       line building of ours, our ammo < 24 (bots/v13/config.py ammo_reserve: the gunner answer is shut,
                       bots/v13/defend.py:172) and no spike of ours on its 8 neighbours
              AMMO_SPK the same for an enemy spike (v12+ answer it with titanium spikes, line.duel2/3; v4d/v11 SHIP had only
                       the gunner answer for it)
              PRESS    an enemy builder within Chebyshev 4 of our core block or orthogonally next to a line building of ours
              EHELD    own-half titanium ore tiles holding an enemy building (count)
Turn use (W1, builder-rounds of builders alive the whole round): move, build_econ (harvester/conveyor/splitter placed),
  build_def (spike/gunner/sentinel/barrier/mine/launcher), heal, attack, idle.
Whole game (for "which wins a posture change could endanger")
  gun_pre100   our gunner shots before round 100 (decode "fire" events of our team, shooter gunner)
  sent_fire    our sentinel shots in the game; first_sent = first round a sentinel of ours is placed
  v_first      our first connected voltium harvester came before our first connected titanium harvester
  t_conn1, v_conn1, ammo24 = first rounds with >= 1 connected Ti harvester, >= 1 connected V harvester, ammo >= 24

  python3 -I experiments/2026-11-22-selection-7/count7.py > experiments/2026-11-22-selection-7/count7_run.txt
writes count7_games.jsonl (one row a game, counts only). Two worker processes."""
import json
import multiprocessing as mp
import os
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "scout", "2026-11-22-layer01"))
import scene_table as ST  # noqa: E402

G = ST.G
decode = ST.decode
SEALED = {"sognefjord", "aland", "andoya", "gotland", "varanger"}
VERDICT_MAPS = {"lofoten", "samso", "inari"}
VERSIONS = {5: "v4d", 10: "v11", 11: "v12", 12: "v13"}
LADDER = os.path.join(ROOT, "loop", "ladder", "20261122T114638Z-ladder.json")
US = "meowsaurus"
OUT = os.path.join(HERE, "count7_games.jsonl")
SHARE = {"builder_bot": 0.20, "gunner": 0.20, "sentinel": 0.20, "launcher": 0.10, "spike": 0.10, "harvester": 0.05,
         "conveyor": 0.01, "splitter": 0.01, "barrier": 0.01, "mine": 0.01}          # doc:1334
ECON = ("harvester", "conveyor", "splitter")
DEF = ("spike", "gunner", "sentinel", "barrier", "mine", "launcher")
BELTS = ("conveyor", "splitter")
N4, N8 = G.N4, G.N8
AMMO_RESERVE = 24
SAMPLES = list(range(5, 251, 5))


def other(t):
    return "B" if t == "A" else "A"


def cheb_block(x, y, c):
    return max(max(c[0] - x, 0, x - (c[0] + 1)), max(c[1] - y, 0, y - (c[1] + 1)))


def game_list():
    rank = {t["team_id"]: (t["rank"], t["team_name"]) for t in json.load(open(LADDER))["teams"]}
    out, refused = [], {}
    for g in ST.pool():
        if g["map"] in SEALED:
            refused["sealed"] = refused.get("sealed", 0) + 1
            continue
        if g["map"] in VERDICT_MAPS:
            refused["verdict map"] = refused.get("verdict map", 0) + 1
            continue
        names = {s: g["teams"][s]["team_name"] for s in "AB"}
        if US not in names.values():
            continue
        us = "A" if names["A"] == US else "B"
        ver = g["teams"][us].get("version")
        if ver not in VERSIONS:
            continue
        if g["refused"]:
            k = "holdout/other: " + g["refused"].split(":")[0][:40]
            refused[k] = refused.get(k, 0) + 1
            continue
        them = other(us)
        rk = rank.get(g["teams"][them]["team_id"], (None, None))[0]
        out.append({"gid": g["gid"], "path": g["path"], "map": g["map"], "us": us, "ver": VERSIONS[ver],
                    "opp": g["teams"][them]["team_name"], "rank": rk,
                    "pop": "top8" if rk is not None and rk <= 8 else "band", "kind": g["kind"],
                    "won": g["winner"] == us, "wc": g["win_condition"], "rounds": g["rounds"]})
    return out, refused


def walk_bfs(st, sources):
    dist = {}
    dq = deque()
    for p in sources:
        if st.walkable(*p) and p not in dist:
            dist[p] = 0
            dq.append(p)
    while dq:
        x, y = dq.popleft()
        for dx, dy in N4:
            q = (x + dx, y + dy)
            if q not in dist and st.walkable(*q):
                dist[q] = dist[(x, y)] + 1
                dq.append(q)
    return dist


def ring(c):
    out = []
    for x in range(c[0] - 1, c[0] + 3):
        for y in range(c[1] - 1, c[1] + 3):
            if not (c[0] <= x <= c[0] + 1 and c[1] <= y <= c[1] + 1):
                out.append((x, y))
    return out


def chain_costs(st, us, reach, free):
    """conveyors needed from each free ore to a receiver (model, see header)."""
    recv = set(p for p in reach if p != G.CORE)
    c = st.core[us]
    recv |= {(c["x"] + dx, c["y"] + dy) for dx in (0, 1) for dy in (0, 1)}

    def empty(x, y):
        return st.walkable(*(x, y)) and (x, y) not in st.bld

    start = set()
    for (x, y) in list(recv):
        for dx, dy in N4:
            q = (x + dx, y + dy)
            if empty(*q):
                start.add(q)
    dist = {}
    dq = deque()
    for p in start:
        dist[p] = 0
        dq.append(p)
    while dq:
        x, y = dq.popleft()
        for dx, dy in N4:
            q = (x + dx, y + dy)
            if q not in dist and empty(*q):
                dist[q] = dist[(x, y)] + 1
                dq.append(q)
    out = {}
    for (x, y) in free:
        if any((x + dx, y + dy) in recv for dx, dy in N4):
            out[(x, y)] = 0
            continue
        ds = [dist[(x + dx, y + dy)] for dx, dy in N4 if (x + dx, y + dy) in dist]
        if ds:
            out[(x, y)] = 1 + min(ds)
    return out


def one(g):
    us, them = g["us"], other(g["us"])
    D = decode.decode(g["path"], with_entities=True)
    rows = D["rounds"]
    N = len(rows)
    cores = {c["team"]: tuple(c["pos"]) for c in D["header"]["cores"]}
    cu, ce = cores[us], cores[them]
    birth = {lf["id"]: lf.get("birth", lf.get("born")) for lf in D["lifetimes"]}
    acts = {}            # round -> {bot id: kind of action}
    placed = {}          # (round, x, y) -> kind
    first_hit = None
    gun_pre100 = 0
    sent_fire = 0
    first_sent = None
    for e in D["events"]:
        r, k = e[0], e[1]
        if k in ("build_action", "heal", "attack") and e[3] == us:
            acts.setdefault(r, {})[e[2]] = (k, (e[6], e[7]) if len(e) >= 8 else None)
        elif k == "place" and e[3] == us:
            placed[(r, e[5], e[6])] = e[4]
            if e[4] == "sentinel" and first_sent is None:
                first_sent = r
        elif k == "damage" and e[3] == us and first_hit is None and r > 0:
            first_hit = r
        elif k == "fire" and e[2] == us:
            if e[3] == "gunner" and r < 100:
                gun_pre100 += 1
            if e[3] == "sentinel":
                sent_fire += 1
    samples = {}
    turn = {"move": 0, "build_econ": 0, "build_def": 0, "heal": 0, "attack": 0, "idle": 0}
    idle_hist = {}       # bot id -> list of (round, idle bool)
    prev_pos = {}
    half = None
    t_conn1 = v_conn1 = contact = None
    for st in G.iter_states(g["path"]):
        r = st.r
        if r > 250 or st.core[us] is None or st.core[them] is None:
            break          # (fix after the first run stopped on a game whose core fell before r250: no samples after a core is gone)
        if half is None:
            du = walk_bfs(st, ring(cu))
            de = walk_bfs(st, ring(ce))
            ore_t = [(x, y) for y in range(st.h) for x in range(st.w) if st.env(x, y) == G.ORE_TI]
            ore_v = [(x, y) for y in range(st.h) for x in range(st.w) if st.env(x, y) == G.ORE_V]
            big = 10 ** 6
            own_t = [p for p in ore_t if du.get(p, big) < de.get(p, big)]
            own_v = [p for p in ore_v if du.get(p, big) < de.get(p, big)]
            Dcore = min((de[p] for p in ring(cu) if p in de), default=None)
            half = {"own_t": own_t, "own_v": own_v, "n_t": len(ore_t), "n_v": len(ore_v), "D": Dcore,
                    "pit": bool(D["header"].get("pit")),
                    "vdist": min((du[p] for p in own_v if p in du), default=None),
                    "tdist": min((du[p] for p in own_t if p in du), default=None)}
        # builder turn use and idleness, round r (state after round r vs after r-1)
        a_r = acts.get(r, {})
        for b in st.bots[us]:
            bid = b["id"]
            pos = (b["x"], b["y"])
            bb = birth.get(bid)
            if bid in prev_pos and (bb is None or bb < r):
                if bid in a_r:
                    k, tgt = a_r[bid]
                    if k == "build_action":
                        kind = placed.get((r, tgt[0], tgt[1])) if tgt else None
                        tag = "build_econ" if kind in ECON else "build_def" if kind in DEF else "build_econ"
                    else:
                        tag = k
                    idle = False
                elif prev_pos[bid] != pos:
                    tag, idle = "move", False
                else:
                    tag, idle = "idle", True
                if r <= 100:
                    turn[tag] += 1
                idle_hist.setdefault(bid, []).append((r, idle))
            prev_pos[bid] = pos
        if contact is None and any(cheb_block(b["x"], b["y"], cu) <= 4 for b in st.bots[them]):
            contact = r
        need_flow = r in SAMPLES or t_conn1 is None or v_conn1 is None
        if not need_flow:
            continue
        gg = G.flow_graph(st, us)
        reach = G._reach_core(gg)
        ch = [p for p, k in gg["nodes"].items() if k == "harvester" and p in reach]
        if t_conn1 is None and any(st.env(*p) == G.ORE_TI for p in ch):
            t_conn1 = r
        if v_conn1 is None and any(st.env(*p) == G.ORE_V for p in ch):
            v_conn1 = r
        if r not in SAMPLES:
            continue
        row = rows[r][us] if r < N else rows[-1][us]
        kinds = {}
        for e in st.ents:
            if e["team"] == us:
                kinds[e["kind"]] = kinds.get(e["kind"], 0) + 1
        scale = 1.0 + sum(SHARE.get(k, 0) * n for k, n in kinds.items())
        espk = [(e["x"], e["y"]) for e in st.ents if e["team"] == them and e["kind"] == "spike"]
        cov = set()
        for (x, y) in espk:
            for dx, dy in N8:
                cov.add((x + dx, y + dy))
        ebot = {(b["x"], b["y"]) for b in st.bots[them]}
        free_t = [p for p in half["own_t"] if p not in st.bld and p not in cov and p not in ebot]
        free_v = [p for p in half["own_v"] if p not in st.bld and p not in cov and p not in ebot]
        eheld = sum(1 for p in half["own_t"] if p in st.bld and st.bld[p]["team"] == them)
        cc = chain_costs(st, us, reach, free_t)
        hc, kc = int(20 * scale), int(3 * scale)
        c_min = min((hc + n * kc for n in cc.values()), default=None)
        nfree = {"main": 0, "strict": 0, "loose": 0}
        for bid, hist in idle_hist.items():
            w = [i for (rr, i) in hist if r - 4 <= rr <= r]
            if len(w) < 5:
                continue
            n_idle = sum(w)
            nfree["main"] += n_idle >= 3
            nfree["strict"] += n_idle >= 1
            nfree["loose"] += n_idle >= 5
        ti = row["titanium"]
        lab = {}
        for key in nfree:
            if not free_t or c_min is None:
                lab[key] = "POS"
            elif ti < c_min:
                lab[key] = "TI"
            elif nfree[key] == 0:
                lab[key] = "TURN"
            else:
                lab[key] = "LOGIC"
        line = set(p for p, k in gg["nodes"].items())
        lnb = set()
        for (x, y) in line:
            for dx, dy in N8:
                lnb.add((x + dx, y + dy))
        mine_spk = {(e["x"], e["y"]) for e in st.ents if e["team"] == us and e["kind"] == "spike"}

        def unanswered(e):
            return not any((e["x"] + dx, e["y"] + dy) in mine_spk for dx, dy in N8)

        def home(e):
            return cheb_block(e["x"], e["y"], cu) <= 8 or (e["x"], e["y"]) in lnb
        ammo = row["ammo"]
        sg = [e for e in st.ents if e["team"] == them and e["kind"] in ("gunner", "sentinel") and home(e) and unanswered(e)]
        sp = [e for e in st.ents if e["team"] == them and e["kind"] == "spike" and home(e) and unanswered(e)]
        orth_line = set()
        for (x, y) in line:
            for dx, dy in N4:
                orth_line.add((x + dx, y + dy))
        press = any(cheb_block(b["x"], b["y"], cu) <= 4 or (b["x"], b["y"]) in orth_line for b in st.bots[them])
        samples[r] = {"lab": lab, "ti": ti, "c_min": c_min, "n_free_t": len(free_t), "n_free_v": len(free_v),
                      "nb": len(st.bots[us]), "nfree": nfree["main"], "conn": len(ch), "scale": round(scale, 2),
                      "ammo": ammo, "ammo_sg": bool(sg) and ammo < AMMO_RESERVE, "ammo_spk": bool(sp) and ammo < AMMO_RESERVE,
                      "press": press, "eheld": eheld, "eb": len(st.bots[them])}
    ammo24 = next((r for r in range(N) if rows[r][us]["ammo"] >= AMMO_RESERVE), None)

    def at(r, k):
        return rows[min(r, N - 1)][us][k] if N else None

    def ate(r, k):
        return rows[min(r, N - 1)][them][k] if N else None
    return {"gid": g["gid"], "map": g["map"], "ver": g["ver"], "opp": g["opp"], "rank": g["rank"], "pop": g["pop"],
            "kind": g["kind"], "won": g["won"], "wc": g["wc"], "rounds": N, "us": us, "half": half,
            "first_hit": first_hit, "contact": contact, "t_conn1": t_conn1, "v_conn1": v_conn1, "ammo24": ammo24,
            "gun_pre100": gun_pre100, "sent_fire": sent_fire, "first_sent": first_sent, "turn_w1": turn,
            "col": {str(r): at(r, "titanium_collected") for r in (100, 250, 999)},
            "ecol": {str(r): ate(r, "titanium_collected") for r in (100, 250, 999)},
            "samples": {str(k): v for k, v in samples.items()}}


def main():
    games, refused = game_list()
    print("refused before decoding (counts only):", json.dumps(refused, sort_keys=True))
    print("games to read:", len(games))
    rows = []
    with mp.Pool(2) as pool:
        for res in pool.imap_unordered(one, games, chunksize=4):
            rows.append(res)
    rows.sort(key=lambda x: x["gid"])
    with open(OUT, "w") as f:
        for x in rows:
            f.write(json.dumps(x, sort_keys=True) + "\n")
    print("rows written:", len(rows))


if __name__ == "__main__":
    main()
