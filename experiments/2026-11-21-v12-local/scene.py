#!/usr/bin/env python3
"""Scenes of the v12 switches in local games (docs/selection-argument-3.md 7 and 8: behaviour scenes are checks of the
mechanism, not an evaluation; 11 check 3). Written before the scene games were read; definitions fixed here.

  python3 -I experiments/2026-11-21-v12-local/scene.py s_games.jsonl > scene.txt

Games: rungames.py rows with replay_path and the stderr log (RG_LOG); the v12 seat runs a bots/v12/c_log_*.py entry
(c_log_s = first candidate, c_log_recall / c_log_hold2 / c_log_duel2 = add-ons on it, c_log_sbase = every new switch off).
"Home": within turret_r2 50 of our core position (bots/v11/defend.py:23, defend.threats "near"). Scale [model]: 1 + the
contributions of our standing entities (docs/florent-docs.md:1395: conveyor/splitter/barrier/mine 1%, harvester 5%,
launcher/spike 10%, builder/gunner/sentinel 20%); spike cost = floor(20 x scale).

 V1 turret.verify behaviour (7, bound as amended by 13.2 G2): per enemy sentinel/gunner at home, rounds it stands with no
    spike of ours beside it, a gunner of ours in line geometry (defend.covered_by), and our titanium >= spike cost + 20
    ("gun-only rounds"). Bound per target = its gun clock + the walking distance (BFS over tiles that are not wall, void or
    a standing building other than a conveyor, splitter or mine, in that round) from the nearest builder of ours to a
    tile beside the target, at the first gun-only round, + 1. Scene holds when every target has <= bound such rounds.
    Added after 13.2 G3 (the pay rule now binds turret.verify's spikes; first look at the counts showed a senja target
    held by it): "payable" rounds also pass linedef._pay_ok's model (stock < 60, or Ti - spike cost >= need_ti =
    1.1 x sum(int(30 x (scale + 0.2k)), k < 4): bots/v12/strike.py need_ti). The implementation refuter is a target
    with more payable rounds than its bound; the raw count is printed beside it. Also the rule-exact form: such rounds in which its HP did not fall in
    the last gun clock (answer.gun_clock) rounds ("stale gun-only"; turret.verify restarts the clock while it falls).
    Refuters: a target over 22 (printed with its stale count), three or more spikes of ours beside one enemy turret at once.
 V2 turret.* result (13.2 G5): games where an enemy sentinel shot our core ("siege games"); whether our core lived;
    enemy sentinels that shot our core and stood >= 20 rounds after their first core shot: removed by the end (the
    success), and apart those only spiked.
 V3 13.2 G3: spikes turret.verify opened (report lines ver_open_spikes, ver_open_spikes_prefire), per entry and opponent.
 H1 turret.hold behaviour (7): shots of one gunner of ours at the same enemy building in three consecutive rounds
    s, s+1, s+2 where the target's HP at the end of round s+1 is not below its HP at the end of round s-1 [replay
    approximation of the gunner's own reading, which happens during its turn]. Also the gunners' own counters
    (hold_stops, hold_rounds, from the report lines).
 L1 Leviathan guard (8): enemy turrets removed with a gunner shot of ours at their tile in the 4 rounds up to the removal
    ("gunner kills"), summed per entry against bots/v4d (the stand-in for the winning path).
 R1 gate.recall behaviour (7): phase from our store slot 0 (bits 18-20, valid bit 24: bots/v12/comms.py pack_head).
    Starved GO round [replay form]: phase GO, stock (ammo // 2 + voltium) < 140 and our voltium_collected unchanged over
    the last 4 rounds (one harvester period). D = max(5, Manhattan distance between the cores - 7) (strike.travel with
    the true enemy core). Refuters: a starved run that reaches 2D + 6 rounds still in GO; a GO -> PREP turn (with the
    squad not empty in the round before... not readable: every GO -> PREP turn is listed) with voltium inflow in the 4
    rounds before. Core counters recalls, recall_hold. Result: after a starved run of >= 20 rounds, voltium_collected
    rises again later in the game.
 G1 ring.hold2 behaviour (7): the builders' events "ld ring conveyor (x, y)" (linedef.ring). First enemy barrier on our
    ring (replay). Refuters: a placement in a game with no enemy barrier on our ring before it; within the 8 neighbours of
    a live enemy spike at that round; on a tile where an earlier ring placement of ours was removed. Result: the largest
    number of our 8 entrance tiles holding an enemy building at once; line.rebuild refills ("ld rebuild") on lost ring
    tiles are printed apart (13.2 G4: allowed). Result (13.2 G5): the ring closed = at some round after the first barrier
    none of our 8 entrance tiles is empty or holds a conveyor/harvester/splitter of ours.
 D1 line.duel2 behaviour (7): the builders' events "ld duel spike (x, y) on (tx, ty)" (linedef.duel). n_e at placement
    (live enemy spikes on our spike's 8 neighbours placed before that round; an enemy spike placed in the same round is
    counted apart: linedef checks the tiles it sees right before the build, so one placed later in the round cannot be
    seen; added after the first scene reading found two such), heals of ours on our spike in the 13 rounds after, whether a second
    duel spike of ours went beside the same enemy spike. Refuters: n_e >= 2; a second duel spike on one target. Result:
    pairs with an enemy spike not healed in 14 rounds: gone within 14 rounds with our spike standing.
 S  safety over all rows: non-zero exits, caught errors (report lines), stdout tracebacks, timed-out turns, max exec."""
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import lr  # noqa: E402
import losstag  # noqa: E402

SCALE = {"conveyor": 1, "splitter": 1, "barrier": 1, "mine": 1, "harvester": 5, "launcher": 10, "spike": 10,
         "builder_bot": 20, "gunner": 20, "sentinel": 20}
MAXHP = {"gunner": 25, "sentinel": 40, "launcher": 30, "spike": 40}


def gun_clock(k):
    return -(-MAXHP[k] // 7) + 1


def entr(c):
    x, y = c
    return [(x, y - 1), (x + 1, y - 1), (x, y + 2), (x + 1, y + 2), (x - 1, y), (x - 1, y + 1), (x + 2, y), (x + 2, y + 1)]


def ring(c):
    return set((c[0] + a, c[1] + b) for a in (-1, 0, 1, 2) for b in (-1, 0, 1, 2)) - \
        set((c[0] + a, c[1] + b) for a in (0, 1) for b in (0, 1))


def scale_series(G, us):
    d = [0] * (G["turns"] + 1)
    for e in G["ents"].values():
        if e["team"] != us or e["kind"] not in SCALE:
            continue
        d[max(0, e["born"])] += SCALE[e["kind"]]
        if e["died"] is not None:
            d[e["died"]] -= SCALE[e["kind"]]
    out = []
    s = 0
    for r in range(G["turns"]):
        s += d[r]
        out.append(1.0 + s / 100.0)
    return out


def hp_series(G, i):
    """HP of entity i at the end of every round of its life (dict r -> hp)."""
    e = G["ents"][i]
    out = {}
    h = e["max_hp"]
    ch = collections.defaultdict(int)
    last = {}
    for r, d, after in G["hp"].get(i, ()):
        last[r] = after
    end = e["died"] if e["died"] is not None else G["turns"]
    for r in range(max(0, e["born"]), end):
        if r in last:
            h = last[r]
        out[r] = h
    return out


def by_tile(G, team, kinds):
    m = collections.defaultdict(list)
    for i, e in G["ents"].items():
        if e["team"] == team and e["kind"] in kinds:
            m[(e["x"], e["y"])].append(i)
    return m


def at(G, ids, r):
    for i in ids:
        if lr.alive(G["ents"][i], r):
            return i
    return None


def v1(G, us, them, sc):
    c = G["cores"][us]
    ours = [e for e in G["ents"].values() if e["team"] == us and e["kind"] in ("spike", "gunner")]
    out = []
    max_sp = 0
    for i, e in G["ents"].items():
        if e["team"] != them or e["kind"] not in ("sentinel", "gunner", "launcher"):
            continue
        t = (e["x"], e["y"])
        if not lr.near_core(t, c):
            continue
        hp = hp_series(G, i)
        end = e["died"] if e["died"] is not None else G["turns"]
        n = stale = npay = 0
        bound = None
        for r in range(max(0, e["born"]), end):
            nsp = sum(1 for o in ours if o["kind"] == "spike" and lr.alive(o, r) and lr.cheb1((o["x"], o["y"]), t))
            max_sp = max(max_sp, nsp)
            if e["kind"] == "launcher" or nsp:
                continue
            if not any(o["kind"] == "gunner" and lr.alive(o, r) and lr.lined((o["x"], o["y"]), t) for o in ours):
                continue
            ti = G["play"][r][us]["titanium"]
            if ti < int(20 * sc[r]) + 20:
                continue
            n += 1
            stock = G["play"][r][us]["ammo"] // 2 + G["play"][r][us]["voltium"]
            need = 1.1 * sum(int(30 * (sc[r] + 0.2 * k)) for k in range(4))
            if stock < 60 or ti - int(20 * sc[r]) >= need:
                npay += 1
            if bound is None:
                bound = gun_clock(e["kind"]) + walk_to(G, us, t, r) + 1
            k = gun_clock(e["kind"])
            if r - k >= e["born"] and hp.get(r - k, e["max_hp"]) <= hp[r]:
                stale += 1
        if n:
            out.append((e["kind"], t, n, stale, bound, npay))
    return out, max_sp


BLOCK = ("harvester", "barrier", "gunner", "sentinel", "launcher", "spike", "core")


def walk_to(G, us, t, r):
    """BFS steps from the nearest builder of ours (round r) to a tile on the 8 neighbours of t (a builder of ours
    standing there already: 0). 999 when none reaches."""
    W, H = len(G["env"][0]) if G["env"] else G["W"], len(G["env"])
    occ = set()
    for e in G["ents"].values():
        if e["kind"] in BLOCK and lr.alive(e, r):
            if e["kind"] == "core":
                occ.update((e["x"] + a, e["y"] + b) for a in (0, 1) for b in (0, 1))
            else:
                occ.add((e["x"], e["y"]))
    goals = set((t[0] + dx, t[1] + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy)
    starts = [lr.bot_at(G, i, r) for i, e in G["ents"].items() if e["team"] == us and e["kind"] == "builder_bot"
              and lr.alive(e, r)]
    starts = [p for p in starts if p is not None]
    seen = set(starts)
    q = collections.deque((p, 0) for p in starts)
    while q:
        p, d = q.popleft()
        if p in goals:
            return d
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (p[0] + dx, p[1] + dy)
            if n in seen or not (0 <= n[0] < W and 0 <= n[1] < H):
                continue
            if G["env"][n[1]][n[0]] in (1, 5) or n in occ:
                continue
            seen.add(n)
            q.append((n, d + 1))
    return 999


def v2(G, us, them):
    c = G["cores"][us]
    cores = set((c[0] + a, c[1] + b) for a in (0, 1) for b in (0, 1))
    sen = by_tile(G, them, ("sentinel",))
    first = {}
    for f in G["fires"]:
        if f[1] == them and f[2] == "sentinel" and (f[5], f[6]) in cores:
            i = at(G, sen.get((f[3], f[4]), ()), f[0])
            if i is not None and i not in first:
                first[i] = f[0]
    if not first:
        return None
    sp = [e for e in G["ents"].values() if e["team"] == us and e["kind"] == "spike"]
    vis = ans = spk = 0
    for i, f0 in first.items():
        e = G["ents"][i]
        end = e["died"] if e["died"] is not None else G["turns"]
        if end - f0 < 20:
            continue
        vis += 1
        t = (e["x"], e["y"])
        if e["died"] is not None:
            ans += 1
        elif any(lr.cheb1((o["x"], o["y"]), t) and o["born"] < end for o in sp):
            spk += 1
    lived = not (G["win_condition"] == "core_destroyed" and G["winner"] == them)
    return {"shooters": len(first), "visible": vis, "removed": ans, "spiked_only": spk, "core_lived": lived}


def h1(G, us, them):
    gun = by_tile(G, us, ("gunner",))
    tgt = by_tile(G, them, ("gunner", "sentinel", "launcher", "spike", "conveyor", "harvester", "splitter", "barrier"))
    bots = [i for i, e in G["ents"].items() if e["team"] == them and e["kind"] == "builder_bot"]
    shots = collections.defaultdict(list)
    for f in G["fires"]:
        if f[1] == us and f[2] == "gunner":
            shots[(f[3], f[4])].append((f[0], (f[5], f[6])))
    viol = []
    triples = 0
    hps = {}
    for g, sh in shots.items():
        rs = {}
        for r, t in sh:
            rs[r] = t
        for r, t in sh:
            if rs.get(r + 1) != t or rs.get(r + 2) != t:
                continue
            i = at(G, tgt.get(t, ()), r)
            if i is None or at(G, tgt.get(t, ()), r + 2) != i:
                continue
            if any(lr.bot_at(G, b, r + 2) == t and lr.alive(G["ents"][b], r + 2) for b in bots):
                continue
            if i not in hps:
                hps[i] = hp_series(G, i)
            h = hps[i]
            if r - 1 not in h or r + 1 not in h:
                continue
            triples += 1
            if h[r + 1] >= h[r - 1]:
                viol.append((r, g, t, G["ents"][i]["kind"], h[r - 1], h[r + 1]))
    return triples, viol


def l1(G, us, them):
    kills = 0
    for i, e in G["ents"].items():
        if e["team"] != them or e["kind"] not in ("gunner", "sentinel", "launcher", "spike") or e["died"] is None:
            continue
        d = e["died"]
        if any(f[1] == us and f[2] == "gunner" and (f[5], f[6]) == (e["x"], e["y"]) and d - 4 <= f[0] <= d
               for f in G["fires"]):
            kills += 1
    return kills


def r1(G, rp, us, them):
    comm = losstag.read_comm(rp, us)
    ph = [((v >> 18) & 7) if v is not None and (v >> 24) & 1 else None for v in comm]
    c = G["cores"][us]
    e = G["cores"][them]
    D = max(5, abs(e[0] - c[0]) + abs(e[1] - c[1]) - 7)
    P = G["play"]
    runs = []
    run = None
    recalls = []
    for r in range(len(ph)):
        st = P[r][us]["ammo"] // 2 + P[r][us]["voltium"]
        vin = P[r][us]["voltium_collected"] - P[max(0, r - 4)][us]["voltium_collected"]
        starved = ph[r] == 1 and st < 140 and r >= 4 and vin == 0
        if starved:
            if run is None:
                run = [r, r]
            run[1] = r
        else:
            if run is not None:
                runs.append(tuple(run) + (ph[r],))
            run = None
        if r > 0 and ph[r - 1] == 1 and ph[r] == 0:
            recalls.append((r, vin))
    if run is not None:
        runs.append(tuple(run) + (None,))
    over = [x for x in runs if x[1] - x[0] + 1 >= 2 * D + 6 and x[2] in (1, None)]
    back = []
    for a, b, nxt in runs:
        if b - a + 1 >= 20:
            later = P[-1][us]["voltium_collected"] > P[b][us]["voltium_collected"]
            back.append((a, b, later))
    return {"D": D, "runs": [(a, b) for a, b, n in runs if b - a + 1 >= 10], "over": over,
            "go_prep": recalls, "back": back}


def events(L, prefix):
    out = []
    for r, uid, num, xy, evs in L:
        for ev in evs:
            if ev.startswith(prefix):
                nums = [int(v) for v in ev.replace("(", " ").replace(")", " ").replace(",", " ").split() if v.lstrip("-").isdigit()]
                out.append((r, nums))
    return out


def g1(G, L, us, them):
    c = G["cores"][us]
    rg = ring(c)
    E = set(entr(c))
    bar = [e["born"] for e in G["ents"].values() if e["team"] == them and e["kind"] == "barrier" and (e["x"], e["y"]) in rg]
    first_bar = min(bar) if bar else None
    esp = [e for e in G["ents"].values() if e["team"] == them and e["kind"] == "spike"]
    conv = by_tile(G, us, ("conveyor",))
    pl = events(L, "ld ring conveyor")
    reb = events(L, "ld rebuild")
    viol = []
    lost = {}
    placed = []
    for r, n in pl:
        t = (n[0], n[1])
        if first_bar is None or first_bar > r:
            viol.append(("no barrier before", r, t))
        if any(lr.alive(s, r) and lr.cheb1((s["x"], s["y"]), t) for s in esp):
            viol.append(("in spike reach", r, t))
        if t in lost and lost[t] < r:
            viol.append(("refill of a lost ring tile", r, t))
        i = None
        for j in conv.get(t, ()):
            if G["ents"][j]["born"] == r:
                i = j
        if i is not None and G["ents"][i]["died"] is not None:
            lost.setdefault(t, G["ents"][i]["died"])
        placed.append((r, t))
    reb_lost = [(r, (n[0], n[1])) for r, n in reb if (n[0], n[1]) in lost and lost[(n[0], n[1])] <= r]
    held = 0
    if first_bar is not None:
        en = [e for e in G["ents"].values() if e["team"] == them and e["kind"] != "builder_bot" and (e["x"], e["y"]) in E]
        for r in range(first_bar, G["turns"]):
            held = max(held, len(set((e["x"], e["y"]) for e in en if lr.alive(e, r))))
    closed = False
    if first_bar is not None:
        allb = [e for e in G["ents"].values() if e["kind"] not in ("builder_bot", "core") and (e["x"], e["y"]) in E]
        for r in range(first_bar, G["turns"]):
            ok = 0
            for tt in E:
                here = [e for e in allb if (e["x"], e["y"]) == tt and lr.alive(e, r)]
                if not here or any(e["team"] == us and e["kind"] in ("conveyor", "harvester", "splitter") for e in here):
                    ok += 1
            if ok == 0:
                closed = True
                break
    spike_ring = any((s["x"], s["y"]) in rg or any(lr.cheb1((s["x"], s["y"]), t) for t in E) for s in esp)
    return {"first_bar": first_bar, "placed": placed, "viol": viol, "rebuild_on_lost": reb_lost, "held_max": held,
            "closed": closed,
            "spike_at_entrances": spike_ring}


def d1(G, L, us, them):
    esp = [e for e in G["ents"].values() if e["team"] == them and e["kind"] == "spike"]
    pl = events(L, "ld duel spike")
    out = []
    seen = collections.Counter()
    for r, n in pl:
        g = (n[0], n[1])
        t = (n[2], n[3])
        seen[t] += 1
        n_e = sum(1 for s in esp if lr.alive(s, r) and s["born"] < r and lr.cheb1((s["x"], s["y"]), g))
        same = sum(1 for s in esp if s["born"] == r and lr.cheb1((s["x"], s["y"]), g) and (s["x"], s["y"]) != t)
        oh = sum(1 for h in G["heals"] if h[2] == us and (h[3], h[4]) == g and r < h[0] <= r + 13)
        es = [s for s in esp if (s["x"], s["y"]) == t and lr.alive(s, r)]
        eh = gone = None
        ours_stand = None
        if es:
            s = es[0]
            eh = sum(1 for h in G["heals"] if h[2] == them and (h[3], h[4]) == t and r <= h[0] <= r + 14)
            gone = None if s["died"] is None else s["died"] - r
            mine = [e for e in G["ents"].values() if e["team"] == us and e["kind"] == "spike" and (e["x"], e["y"]) == g
                    and e["born"] == r]
            if mine:
                ours_stand = mine[0]["died"] is None or mine[0]["died"] - r > 14
        out.append({"r": r, "ours": g, "enemy": t, "n_e": n_e, "same_round": same, "our_heals13": oh, "enemy_heals14": eh, "gone": gone,
                    "ours_stand14": ours_stand, "again": seen[t] > 1})
    return out


def main():
    rows = [json.loads(l) for f in sys.argv[1:] for l in open(f)]
    S = collections.Counter()
    maxus = 0
    T = collections.defaultdict(lambda: collections.Counter())
    lev = collections.defaultdict(lambda: collections.Counter())
    V3 = collections.Counter()
    for row in rows:
        S["games"] += 1
        S["exit!=0"] += row["exit"] != 0
        S["caught"] += row["report"]["A"]["caught_errors"] + row["report"]["B"]["caught_errors"]
        S["tb"] += len(row.get("stderr_tb", []))
        rpd = row.get("replay", {})
        S["tle"] += sum((rpd.get("tle_turns") or {}).values())
        S["stdout_err"] += rpd.get("stdout_errors", 0)
        us = "A" if row["a"].startswith("bots/v12/") else "B"
        them = "B" if us == "A" else "A"
        ent = (row["a"] if us == "A" else row["b"]).split("/")[-1]
        opp = "/".join((row["b"] if us == "A" else row["a"]).split("/")[-2:])
        maxus = max(maxus, (rpd.get("max_exec_us") or {}).get(us, 0))
        rp = row.get("replay_path")
        if not rp or not os.path.exists(rp):
            S["no_replay"] += 1
            continue
        G = lr.read(rp)
        L = lr.read_log(rp + ".err")
        st = row.get("c3c6", {}).get(us, {})
        tag = "%s vs %s %s seat %s" % (ent, opp, row["map"], us)
        X = T[ent]
        X["games"] += 1
        sc = scale_series(G, us)
        tg, msp = v1(G, us, them, sc)
        X["v1_targets"] += len(tg)
        X["v1_over_bound"] += sum(1 for k, t, n, s, bd, npy in tg if n > bd)
        X["v1_over_bound_stale"] += sum(1 for k, t, n, s, bd, npy in tg if s > bd)
        X["v1_over_bound_payable"] += sum(1 for k, t, n, s, bd, npy in tg if npy > bd)
        X["v1_over22(old bound)"] += sum(1 for k, t, n, s, bd, npy in tg if n > 22)
        X["v1_max_spikes_beside"] = max(X["v1_max_spikes_beside"], msp)
        X["v1_spikes3"] += msp >= 3
        for k, t, n, s, bd, npy in tg:
            if n > bd and ent != "c_log_sbase.py":
                print("V1 over bound %s: %s %s gun-only %d, stale %d, payable %d, bound %d" % (tag, k, t, n, s, npy, bd))
        if msp >= 3:
            print("V1 three spikes %s: %d" % (tag, msp))
        s2 = v2(G, us, them)
        if s2:
            X["v2_siege_games"] += 1
            X["v2_core_lived"] += s2["core_lived"]
            X["v2_visible"] += s2["visible"]
            X["v2_removed"] += s2["removed"]
            X["v2_spiked_only"] += s2["spiked_only"]
        X["v3_ver_open_spikes(bot)"] += st.get("ver_open_spikes", 0)
        X["v3_ver_open_prefire(bot)"] += st.get("ver_open_spikes_prefire", 0)
        V3[(ent, opp)] += st.get("ver_open_spikes_prefire", 0)
        trip, hv = h1(G, us, them)
        X["h1_triples"] += trip
        X["h1_viol"] += len(hv)
        X["h1_hold_stops(bot)"] += st.get("hold_stops", 0)
        X["h1_hold_rounds(bot)"] += st.get("hold_rounds", 0)
        if hv and ent != "c_log_sbase.py":
            print("H1 third shot %s: %s" % (tag, hv[:4]))
        if opp == "v4d/c_report.py":
            lev[ent]["games"] += 1
            lev[ent]["gunner_kills"] += l1(G, us, them)
            lev[ent]["won"] += row["res"]["winner"] == us
        rr_ = r1(G, rp, us, them)
        X["r1_starved_runs>=10"] += len(rr_["runs"])
        X["r1_over_2D+6"] += len(rr_["over"])
        X["r1_go_prep"] += len(rr_["go_prep"])
        X["r1_go_prep_with_inflow"] += sum(1 for r, v in rr_["go_prep"] if v > 0)
        X["r1_recalls(bot)"] += st.get("recalls", 0)
        X["r1_recall_hold(bot)"] += st.get("recall_hold", 0)
        X["r1_starved20"] += len(rr_["back"])
        X["r1_starved20_volt_back"] += sum(1 for a, b, l in rr_["back"] if l)
        if rr_["over"] and ent != "c_log_sbase.py":
            print("R1 starved past 2D+6 %s: D %d runs %s" % (tag, rr_["D"], rr_["over"]))
        if ent in ("c_log_recall.py", "c_log_s.py") and (rr_["go_prep"] or rr_["runs"]):
            print("R1 %s: D %d starved runs>=10 %s go->prep %s back %s" % (tag, rr_["D"], rr_["runs"], rr_["go_prep"],
                                                                        rr_["back"]))
        g = g1(G, L, us, them)
        X["g1_barrier_games"] += g["first_bar"] is not None
        X["g1_placed"] += len(g["placed"])
        X["g1_viol"] += len(g["viol"])
        X["g1_rebuild_on_lost"] += len(g["rebuild_on_lost"])
        if g["first_bar"] is not None:
            X["g1_held6+"] += g["held_max"] >= 6
            X["g1_ring_closed"] += g["closed"]
            X["g1_spike_at_entrances"] += g["spike_at_entrances"]
        if g["placed"] or g["viol"]:
            print("G1 %s: first barrier %s, placed %s, refuters %s, line.rebuild on lost %s, max held %d" % (
                tag, g["first_bar"], g["placed"], g["viol"], g["rebuild_on_lost"], g["held_max"]))
        dd = d1(G, L, us, them)
        X["d1_spikes"] += len(dd)
        X["d1_ne2"] += sum(1 for d in dd if d["n_e"] >= 2)
        X["d1_enemy_spike_same_round"] += sum(1 for d in dd if d["same_round"])
        X["d1_again"] += sum(1 for d in dd if d["again"])
        X["d1_heals3"] += sum(1 for d in dd if d["our_heals13"] >= 3)
        un = [d for d in dd if d["enemy_heals14"] == 0]
        X["d1_unhealed_pairs"] += len(un)
        X["d1_unhealed_gone14_ours_stand"] += sum(1 for d in un if d["gone"] is not None and d["gone"] <= 14 and
                                                  d["ours_stand14"])
        X["d1_healed_pairs(out of conditions)"] += sum(1 for d in dd if d["enemy_heals14"])
        X["d1_stop(bot)"] += st.get("ld_duel2_stop", 0)
        for d in dd:
            print("D1 %s: r%d ours %s enemy %s n_e %d our heals(13) %d enemy heals(14) %s gone %s ours stand(14) %s%s" % (
                tag, d["r"], d["ours"], d["enemy"], d["n_e"], d["our_heals13"], d["enemy_heals14"], d["gone"],
                d["ours_stand14"], " AGAIN" if d["again"] else ""))
    print()
    print("safety: %s; max unit-turn %d us (two games at a time)" % (dict(S), maxus))
    for ent in sorted(T):
        print("%s: %s" % (ent, ", ".join("%s %s" % kv for kv in sorted(T[ent].items()))))
    print("13.2 G3: spikes turret.verify opened before FIRE (bot report lines, lower bound), by entry and opponent: %s" %
          ", ".join("%s/%s %d" % (k[0], k[1], v) for k, v in sorted(V3.items()) if v))
    print("Leviathan guard stand-in (against bots/v4d, both seats, all scene maps):")
    for ent in sorted(lev):
        print("  %s: %s" % (ent, dict(lev[ent])))


if __name__ == "__main__":
    main()
