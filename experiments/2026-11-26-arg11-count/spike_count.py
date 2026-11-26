#!/usr/bin/env python3
"""arg11 count (stage 2, count first, no verdict): what each candidate part of the package "가시 막기" would need.

Games: experiments/2026-11-26-lever-count/lever3_selected.json (group a = us vs a top-10 team, group b = top-10 vs top-10;
holdout / verdict / sealed filtered in lever3_select.py) plus windows.json (v20 holdn window and v26 window, 35 + 35, pinned
top opponents; filtered in windows.py). graphfeat.refuse_holdout is called again with both team ids before each decode and
the map is asserted not sealed / verdict. Replays stay outside the repo.

For every defending side S (group a: our side and the opponent side; group b: both sides; windows: our side) against the
attacking side E, rounds 0..RMAX (state after round r, decode lifetimes: alive = born <= r and (died is None or died > r)):

  harvester rows (S harvesters born <= RMAX): ring of its 8 neighbours at birth and birth+10 (free = in the map, not wall or
    void, no building, outside S's core 4x4 block where E cannot build a spike R-SPK-02; ore tiles count as free, R-BLD-01;
    a building on the tile denies the spike R-BLD-04, S conveyors R-BLD-06); E spikes that stood at Chebyshev 1 during its
    life; death round and cause (rule of tools/replay/losstag.py analyze().cause, copied as in pkg2-count); responses while
    the first adjacent E spike stood (S heals on the harvester tile, S builder attacks on the spike tile, S turret shots at
    the spike tile); after a spike death: the killing spikes' end, E building on the tile, S rebuild on the tile, S builder
    orthogonally beside the empty tile after the spikes are gone (part c);
  killer rows (E spikes that killed an S harvester or an S belt, born <= RMAX): placing builder (builder_build event at the
    spike's birth round on its tile), the round it was first in S's vision (builder r2 20, core r2 36 from the nearest core
    tile, gunner 13, sentinel 32, launcher 26, spike 8, as in arg9-counts4; walls do not block, R-VIS-01), where it stood
    then, rounds on an existing S gunner line (3 straight / 2 diagonal, stops at the first building or bot or wall, R-TUR-02,
    R-GUN-01, R-GUN-02) or sentinel line (5 / 4, not blocked, R-SEN-03) or beside an S spike, its dwell within Chebyshev 2
    of the spike tile just before placing, the free ring tiles of the killed harvester at b-1, whether the spike tile was
    free at the harvester's birth, and the S belts killed that were on a live harvester->core path the round before (cut);
  side rows: counts per side (harvesters, spike kills, belts killed / cut, barriers / spikes / mines / turrets of S within
    Chebyshev 2 of S harvesters alive at r150, harvester self-removals with and without an adjacent E spike).

Builders cannot attack bots (R-ATK-02), so "engage" means turrets / spikes / mines only.
Usage: python3 -I experiments/2026-11-26-arg11-count/spike_count.py [LIMIT]   -> rows.jsonl.gz, spike_count_log.txt via tee"""
import gzip
import json
import os
import sys
from collections import deque
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
import graphfeat as G  # noqa: E402

RMAX = 300
OUR = json.load(open(os.path.join(ROOT, "ops", "config.json")))["our_team_id"]
FORBID = {"sognefjord", "aland", "andoya", "gotland", "varanger", "lofoten", "samso", "inari"}
VIS = {"builder_bot": 20, "gunner": 13, "sentinel": 32, "launcher": 26, "spike": 8}
CORE_VIS = 36
TURRET_FIRE = ("gunner", "sentinel")
BELTS = ("conveyor", "splitter")
N8 = G.N8
N4 = G.N4


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def other(t):
    return "B" if t == "A" else "A"


class Game:
    def __init__(self, path):
        D = decode.decode(path, True)
        self.D = D
        h = D["header"]
        self.W, self.H, self.rows = h["width"], h["height"], h["rows"]
        self.N = len(D["rounds"])
        self.R = min(self.N - 1, RMAX)
        self.life = D["lifetimes"]
        self.byid = {l["id"]: l for l in self.life}
        self.ev = D["events"]
        self.occ = {}
        self.core = {"A": set(), "B": set()}
        for l in self.life:
            if l["kind"] == "core":
                for dx in (0, 1):
                    for dy in (0, 1):
                        self.core[l["team"]].add((l["x"] + dx, l["y"] + dy))
            elif l["kind"] != "builder_bot":
                self.occ.setdefault((l["x"], l["y"]), []).append(l)
        self.block = {t: set((x + dx, y + dy) for (x, y) in self.core[t] for dx in (-1, 0, 1) for dy in (-1, 0, 1))
                      for t in "AB"}
        # builder positions per round (state after round r)
        self.bpos = {}
        for l in self.life:
            if l["kind"] != "builder_bot":
                continue
            end = min(self.R, (l["died"] - 1) if l["died"] is not None else self.R)
            pos = {}
            cur = (l["x"], l["y"])
            path = l.get("path", [])
            k = 0
            # the spawn position is the place position; path entries [r, x, y] are moves made in round r
            for r in range(l["born"], end + 1):
                while k < len(path) and path[k][0] <= r:
                    cur = (path[k][1], path[k][2])
                    k += 1
                pos[r] = cur
            self.bpos[l["id"]] = pos
        self.bots = {t: [l for l in self.life if l["kind"] == "builder_bot" and l["team"] == t] for t in "AB"}
        self.turrets = {t: [l for l in self.life if l["team"] == t and l["kind"] in VIS] for t in "AB"}
        # events
        self.fires, self.attacks, self.heals, self.dmg = {}, {}, {}, set()
        self.mine_v, self.pit, self.build_at = {}, set(), {}
        for e in self.ev:
            k = e[1]
            if k == "fire" and e[2]:
                self.fires.setdefault(e[0], []).append((e[2], e[3], e[4], e[5], e[6], e[7]))
            elif k == "attack":
                self.attacks.setdefault(e[0], []).append((e[3], e[6], e[7], e[2]))
            elif k == "heal":
                self.heals.setdefault(e[0], []).append((e[3], e[6], e[7], e[2]))
            elif k == "damage":
                self.dmg.add((e[0], e[2]))
            elif k == "mine":
                self.mine_v[e[3]] = e[0]
            elif k == "pit_fall":
                self.pit.add(e[2])
            elif k == "build_action":
                self.build_at.setdefault((e[0], e[6], e[7]), []).append((e[2], e[3], e[4], e[5]))
        self.removed = {}
        for e in self.ev:
            if e[1] == "remove":
                self.removed[e[2]] = e[0]
        self._states = {}

    def env(self, p):
        x, y = p
        if not (0 <= x < self.W and 0 <= y < self.H):
            return None
        rw = self.rows[y] if y < len(self.rows) else ""
        return rw[x] if x < len(rw) else "0"

    @staticmethod
    def alive(l, r):
        return l["born"] <= r and (l["died"] is None or l["died"] > r)

    def bld(self, p, r):
        for l in self.occ.get(p, ()):
            if self.alive(l, r):
                return l
        return None

    def bot_at(self, p, r):
        for t in "AB":
            for l in self.bots[t]:
                if self.bpos[l["id"]].get(r) == p and self.alive(l, r):
                    return l
        return None

    def cause(self, r, i, team, x, y):
        mr = self.mine_v.get(i)
        if mr is not None and r - 1 <= mr <= r:
            return "mine"
        if i in self.pit:
            return "pit"
        hit = [rr for rr in (r, r - 1) if (rr, i) in self.dmg]
        if not hit:
            return "self_removed"
        for rr in hit:
            for (ft, fk, fx, fy, tx, ty) in self.fires.get(rr, []):
                if ft != team and fk == "spike" and abs(fx - x) <= 1 and abs(fy - y) <= 1:
                    return "spike"
        for rr in hit:
            for (ft, fk, fx, fy, tx, ty) in self.fires.get(rr, []):
                if ft != team and fk in TURRET_FIRE and (tx, ty) == (x, y):
                    return "turret"
        for rr in hit:
            for (at, tx, ty, _) in self.attacks.get(rr, []):
                if at != team and (tx, ty) == (x, y):
                    return "builder"
        return "other"

    def ring_status(self, p, r, S):
        """free / wall / block / own:<kind> / enemy:<kind> for the 8 neighbours of p (E = enemy of S cannot place a spike
        on S's core 4x4 block, R-SPK-02)."""
        out = {}
        for dx, dy in N8:
            q = (p[0] + dx, p[1] + dy)
            e = self.env(q)
            if e is None or e in (G.WALL, G.VOID):
                out[q] = "wall"
                continue
            if q in self.core[S] or q in self.core[other(S)]:
                out[q] = "core"
                continue
            b = self.bld(q, r)
            if b is not None:
                out[q] = ("own:" if b["team"] == S else "enemy:") + b["kind"]
                continue
            if q in self.block[S]:
                out[q] = "block"
                continue
            out[q] = "free"
        return out

    def visible(self, T, p, r):
        for q in self.core[T]:
            if (q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2 <= CORE_VIS:
                return True
        for l in self.bots[T]:
            if not self.alive(l, r):
                continue
            q = self.bpos[l["id"]].get(r)
            if q and (q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2 <= VIS["builder_bot"]:
                return True
        for l in self.turrets[T]:
            if self.alive(l, r) and (l["x"] - p[0]) ** 2 + (l["y"] - p[1]) ** 2 <= VIS[l["kind"]]:
                return True
        return False

    def on_line(self, T, p, r):
        """p on the fire line of a standing T gunner (blocked) / sentinel (not blocked); beside a T spike."""
        gun = sen = spk = False
        for l in self.turrets[T]:
            if not self.alive(l, r):
                continue
            o = (l["x"], l["y"])
            if l["kind"] == "spike":
                if cheb(o, p) == 1:
                    spk = True
                continue
            if l["kind"] not in TURRET_FIRE or l.get("dir") not in G.DVEC:
                continue
            vx, vy = G.DVEC[l["dir"]]
            diag = vx != 0 and vy != 0
            n = (2 if diag else 3) if l["kind"] == "gunner" else (4 if diag else 5)
            for k in range(1, n + 1):
                q = (o[0] + vx * k, o[1] + vy * k)
                if l["kind"] == "gunner":
                    e = self.env(q)
                    if e is None or e == G.WALL:
                        break
                if q == p:
                    if l["kind"] == "gunner":
                        gun = True
                    else:
                        sen = True
                    break
                if l["kind"] == "gunner" and (self.bld(q, r) is not None or self.bot_at(q, r) is not None):
                    break
        return gun, sen, spk

    def state(self, r):
        st = self._states.get(r)
        if st is not None:
            return st
        ents = []
        for l in self.life:
            if not self.alive(l, r):
                continue
            if l["kind"] == "builder_bot":
                q = self.bpos.get(l["id"], {}).get(r, (l["x"], l["y"]))
                ents.append({"id": l["id"], "team": l["team"], "kind": l["kind"], "x": q[0], "y": q[1], "dir": None})
            else:
                ents.append({"id": l["id"], "team": l["team"], "kind": l["kind"], "x": l["x"], "y": l["y"], "dir": l["dir"]})
        st = G.State(self.W, self.H, self.rows, ents, r)
        if len(self._states) > 64:
            self._states.clear()
        self._states[r] = st
        return st

    def live_line(self, S, r):
        """tiles of S belts / harvesters on a harvester -> core path in the state after round r (graphfeat flow graph)."""
        st = self.state(r)
        g = G.flow_graph(st, S)
        reach = G._reach_core(g)
        fwd = set()
        dq = deque(p for p, k in g["nodes"].items() if k == "harvester")
        fwd.update(dq)
        while dq:
            u = dq.popleft()
            for q in g["edges"].get(u, ()):
                if q != G.CORE and q not in fwd:
                    fwd.add(q)
                    dq.append(q)
        return fwd & reach


def analyze_side(g, S):
    E = other(S)
    R = g.R
    core = g.core[S]

    def core_d(p):
        return min(cheb(p, q) for q in core) if core else None
    spikesE = [l for l in g.life if l["team"] == E and l["kind"] == "spike" and l["born"] <= R]
    harvS = [l for l in g.life if l["team"] == S and l["kind"] == "harvester" and l["born"] <= R]
    beltsS = [l for l in g.life if l["team"] == S and l["kind"] in BELTS and l["born"] <= R]
    harv_rows, killers = [], {}
    # ---- harvesters
    for h in harvS:
        p = (h["x"], h["y"])
        b0 = h["born"]
        died = h["died"] if (h["died"] is not None and h["died"] <= R) else None
        cause = g.cause(died, h["id"], S, p[0], p[1]) if died is not None else None
        ring0 = g.ring_status(p, b0, S)
        free0 = sorted(q for q, v in ring0.items() if v == "free")
        r10 = min(b0 + 10, R)
        ring10 = g.ring_status(p, r10, S)
        adj = [s for s in spikesE if cheb((s["x"], s["y"]), p) == 1 and s["born"] < (died if died is not None else R + 1)
               and (s["died"] is None or s["died"] > b0)]
        adj.sort(key=lambda s: s["born"])
        row = {"id": h["id"], "x": p[0], "y": p[1], "born": b0, "died": died, "cause": cause, "ti": g.env(p) == G.ORE_TI,
               "core_d": core_d(p), "free0": len(free0),
               "ring0": {k: sum(1 for v in ring0.values() if v == k) for k in set(ring0.values())},
               "free10": sum(1 for v in ring10.values() if v == "free"),
               "own_barrier10": sum(1 for v in ring10.values() if v == "own:barrier"),
               "n_adj_spikes": len(adj)}
        if adj:
            s = adj[0]
            sp = (s["x"], s["y"])
            sb = s["born"]
            send = s["died"] if s["died"] is not None else R + 1
            hend = died if died is not None else R + 1
            w_hi = min(send, hend, R + 1)
            row["first_adj"] = {"spike": s["id"], "born": sb, "pre_existing": sb < b0, "died": s["died"],
                                "tile_free_at_birth": sp in free0, "core_d": core_d(sp),
                                "ring_free_before": (sum(1 for v in g.ring_status(p, max(sb - 1, b0), S).values() if v == "free")
                                                     if sb > b0 else None)}
            heals = sum(1 for r in range(sb, w_hi) for (t, tx, ty, _) in g.heals.get(r, []) if t == S and (tx, ty) == p)
            att = sum(1 for r in range(sb, w_hi) for (t, tx, ty, _) in g.attacks.get(r, []) if t == S and (tx, ty) == sp)
            shots = sum(1 for r in range(sb, w_hi) for (ft, fk, fx, fy, tx, ty) in g.fires.get(r, []) if ft == S and (tx, ty) == sp)
            row["resp"] = {"heals": heals, "attacks_on_spike": att, "shots_on_spike": shots,
                           "spike_died_before_h": s["died"] is not None and s["died"] <= R and s["died"] < hend,
                           "spike_cause": (g.cause(s["died"], s["id"], E, sp[0], sp[1])
                                           if s["died"] is not None and s["died"] <= R else None)}
        # killers of a spike death
        if cause == "spike":
            ks = [s for s in spikesE if cheb((s["x"], s["y"]), p) == 1 and s["born"] < died and (s["died"] is None or s["died"] >= died)]
            ks.sort(key=lambda s: s["born"])
            row["killers"] = [s["id"] for s in ks]
            if ks:
                row["kill_delay"] = died - ks[0]["born"]
                killers.setdefault(ks[0]["id"], {"harv": [], "belts": [], "cut": []})["harv"].append(h["id"])
            # part c: the tile after the death
            gone = None
            for r in range(died, R + 1):
                if not any(cheb((s["x"], s["y"]), p) <= 1 and g.alive(s, r) for s in spikesE):
                    gone = r
                    break
            reb = next((l for l in harvS if (l["x"], l["y"]) == p and l["born"] > died), None)
            occ_e = next((l for l in g.occ.get(p, ()) if l["born"] >= died and l["team"] == E), None)
            occ_s = next((l for l in g.occ.get(p, ()) if l["born"] >= died and l["team"] == S), None)
            opp = None
            if gone is not None:
                for r in range(gone, R + 1):
                    if g.bld(p, r) is not None:
                        break
                    if any(g.alive(l, r) and g.bpos[l["id"]].get(r) in [(p[0] + dx, p[1] + dy) for dx, dy in N4] for l in g.bots[S]):
                        opp = r
                        break
            row["after"] = {"spike_gone": gone, "rebuild": reb["born"] if reb else None,
                            "enemy_bld": (occ_e["born"], occ_e["kind"]) if occ_e else None,
                            "own_bld": (occ_s["born"], occ_s["kind"]) if occ_s else None,
                            "builder_beside_after_gone": opp, "game_rounds": g.N}
        harv_rows.append(row)
    # ---- belts killed by spikes
    belt_kills = []
    for l in beltsS:
        if l["died"] is None or l["died"] > R:
            continue
        p = (l["x"], l["y"])
        c = g.cause(l["died"], l["id"], S, p[0], p[1])
        if c != "spike":
            continue
        ks = [s for s in spikesE if cheb((s["x"], s["y"]), p) == 1 and s["born"] < l["died"] and (s["died"] is None or s["died"] >= l["died"])]
        ks.sort(key=lambda s: s["born"])
        live = p in g.live_line(S, l["died"] - 1)
        belt_kills.append({"id": l["id"], "died": l["died"], "core_d": core_d(p), "live": live,
                           "killer": ks[0]["id"] if ks else None})
        if ks:
            k = killers.setdefault(ks[0]["id"], {"harv": [], "belts": [], "cut": []})
            k["belts"].append(l["id"])
            if live:
                k["cut"].append(l["id"])
    # ---- killer spikes
    krows = []
    for sid, kk in killers.items():
        s = g.byid[sid]
        sp = (s["x"], s["y"])
        b = s["born"]
        ba = g.build_at.get((b, sp[0], sp[1]), [])
        ba = [x for x in ba if x[1] == E]
        row = {"spike": sid, "born": b, "x": sp[0], "y": sp[1], "core_d": core_d(sp), "n_harv": len(kk["harv"]),
               "n_belts": len(kk["belts"]), "n_cut": len(kk["cut"]), "builder": None}
        if kk["harv"]:
            hh = g.byid[kk["harv"][0]]
            hp = (hh["x"], hh["y"])
            row["harv_age"] = b - hh["born"]
            row["harv_core_d"] = core_d(hp)
            ring = g.ring_status(hp, max(b - 1, hh["born"]), S)
            row["harv_ring_free_before"] = sum(1 for v in ring.values() if v == "free")
            row["tile_free_at_harv_birth"] = g.ring_status(hp, hh["born"], S).get(sp) == "free"
            row["own_barrier_ring_before"] = sum(1 for v in ring.values() if v == "own:barrier")
        # tile empty before placement
        emp = 0
        for k in range(1, 11):
            if b - k < 0 or g.bld(sp, b - k) is not None:
                break
            emp = k
        row["tile_empty_rounds"] = emp
        row["own_barrier_beside"] = sum(1 for dx, dy in N8 if (lambda bb: bb is not None and bb["team"] == S and bb["kind"] == "barrier")(g.bld((sp[0] + dx, sp[1] + dy), max(b - 1, 0))))
        if ba:
            bid, _, bx, by = ba[0]
            bl = g.byid.get(bid)
            row["builder"] = bid
            row["bstand"] = (bx, by)
            row["bstand_core_d"] = core_d((bx, by))
            if bl is not None:
                pos = g.bpos.get(bid, {})
                fs = None
                for r in range(bl["born"], b + 1):
                    q = pos.get(r)
                    if q is not None and g.visible(S, q, r):
                        fs = r
                        break
                row["b_born"] = bl["born"]
                row["first_seen"] = fs
                row["lead"] = (b - fs) if fs is not None else None
                if fs is not None:
                    q = pos.get(fs)
                    row["fs_core_d"] = core_d(q)
                    row["fs_tile_d"] = cheb(q, sp)
                vis30 = sum(1 for r in range(max(bl["born"], b - 30), b + 1) if pos.get(r) is not None and g.visible(S, pos[r], r))
                row["vis30"] = vis30
                gun = sen = spk = 0
                lo = fs if fs is not None else b
                for r in range(lo, b + 1):
                    q = pos.get(r)
                    if q is None:
                        continue
                    a1, a2, a3 = g.on_line(S, q, r)
                    gun += a1
                    sen += a2
                    spk += a3
                row["on_gun"] = gun
                row["on_sen"] = sen
                row["beside_spike"] = spk
                dw = 0
                for r in range(b, max(bl["born"], b - 60) - 1, -1):
                    q = pos.get(r)
                    if q is None or cheb(q, sp) > 2:
                        break
                    dw += 1
                row["dwell2"] = dw
                # nearest S builder (Manhattan to an orthogonal neighbour of the spike tile) at first seen and b-10
                for tag, rr in (("fs", fs), ("b10", b - 10)):
                    if rr is None or rr < 0:
                        continue
                    best = None
                    for l in g.bots[S]:
                        if not g.alive(l, rr):
                            continue
                        q = g.bpos[l["id"]].get(rr)
                        if q is None:
                            continue
                        d = min(abs(q[0] - sp[0] - dx) + abs(q[1] - sp[1] - dy) for dx, dy in N4)
                        best = d if best is None else min(best, d)
                    row["own_bot_md_" + tag] = best
        rw = g.D["rounds"][min(b, g.N - 1)][S]
        row["S_ti"] = rw["titanium"]
        row["S_ammo"] = rw["ammo"]
        row["S_volt"] = rw["voltium"]
        krows.append(row)
    # ---- side summary
    side = {"n_harv": len(harvS), "n_spikesE": len(spikesE)}
    for RR in (150, R):
        if RR > R:
            continue
        hv = [h for h in harvS if g.alive(h, RR)]
        cnt = {"barrier": 0, "spike": 0, "mine": 0, "gunner": 0, "sentinel": 0}
        seen = set()
        for h in hv:
            for dx in range(-2, 3):
                for dy in range(-2, 3):
                    q = (h["x"] + dx, h["y"] + dy)
                    if q in seen:
                        continue
                    bb = g.bld(q, RR)
                    if bb is not None and bb["team"] == S and bb["kind"] in cnt:
                        cnt[bb["kind"]] += 1
                        seen.add(q)
        allb = {k: sum(1 for l in g.life if l["team"] == S and l["kind"] == k and g.alive(l, RR)) for k in cnt}
        side["r%d" % RR] = {"harv_alive": len(hv), "near2": cnt, "all": allb}
    sr_adj = sr_noadj = 0
    for h in harvS:
        if h["died"] is None or h["died"] > R:
            continue
        if g.cause(h["died"], h["id"], S, h["x"], h["y"]) != "self_removed":
            continue
        if any(cheb((s["x"], s["y"]), (h["x"], h["y"])) <= 1 and g.alive(s, h["died"] - 1) for s in spikesE):
            sr_adj += 1
        else:
            sr_noadj += 1
    side["selfrem_adj_spike"] = sr_adj
    side["selfrem_no_spike"] = sr_noadj
    side["belt_spike_kills"] = len(belt_kills)
    side["belt_cut_kills"] = sum(1 for x in belt_kills if x["live"])
    return {"harv": harv_rows, "killers": krows, "belts": belt_kills, "summary": side}


def process(sel):
    path = sel["path"]
    assert sel["map"] not in FORBID
    ids = sel["ids"]
    for s in ("A", "B"):
        G.refuse_holdout(path, sel["map"], ids[s])
    g = Game(path)
    out = []
    for S in sel["defenders"]:
        res = analyze_side(g, S)
        out.append(dict({k: sel[k] for k in ("group", "window", "match_id", "game", "map")}, side=S,
                        is_us=ids[S] == OUR, team_id=ids[S], opp_id=ids[other(S)], opp_name=sel["names"][other(S)],
                        version=sel["versions"][S], rounds=g.N, **res))
    return out


def safe(sel):
    try:
        return process(sel)
    except SystemExit as e:
        return {"error": "refuse: %s" % e, "sel": sel["match_id"]}
    except Exception as e:  # noqa: BLE001
        import traceback
        return {"error": "%s: %s %s" % (type(e).__name__, e, traceback.format_exc()[-400:]), "sel": sel["match_id"]}


def selections():
    sels = {}
    for s in json.load(open(os.path.join(ROOT, "experiments", "2026-11-26-lever-count", "lever3_selected.json"))):
        d = json.load(open(s["feat"]))
        ids = {t: d["teams"][t]["team_id"] for t in "AB"}
        names = {t: d["teams"][t]["team_name"] for t in "AB"}
        vers = {t: d["teams"][t]["version"] for t in "AB"}
        sels[s["path"]] = {"group": s["group"], "window": None, "path": s["path"], "match_id": s["match_id"], "game": s["game"],
                           "map": s["map"], "ids": ids, "names": names, "versions": vers, "defenders": ("A", "B")}
    for w in json.load(open(os.path.join(HERE, "windows.json"))):
        if w["path"] in sels:
            sels[w["path"]]["window"] = w["window"]
            continue
        us, them = w["seat"], other(w["seat"])
        sels[w["path"]] = {"group": "w", "window": w["window"], "path": w["path"], "match_id": w["match_id"], "game": w["game"],
                           "map": w["map"], "ids": {us: OUR, them: w["opp_id"]}, "names": {us: "us", them: w["opp_name"]},
                           "versions": {us: w["version"], them: None}, "defenders": ("A", "B")}
    return list(sels.values())


def main():
    sels = selections()
    lim = int(sys.argv[1]) if len(sys.argv) > 1 else None
    if lim:
        sels = sels[:lim]
    n_err = n_rows = 0
    with Pool(2) as pool, gzip.open(os.path.join(HERE, "rows.jsonl.gz"), "wt") as fh:
        for res in pool.imap_unordered(safe, sels, chunksize=4):
            if isinstance(res, dict):
                n_err += 1
                print("error:", res)
                continue
            for row in res:
                fh.write(json.dumps(row, separators=(",", ":")) + "\n")
                n_rows += 1
    print("games:", len(sels), "rows:", n_rows, "errors:", n_err)
    print("EXIT 1" if n_err else "EXIT 0")


if __name__ == "__main__":
    main()
