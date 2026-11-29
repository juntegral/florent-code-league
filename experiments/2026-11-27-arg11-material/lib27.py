"""Shared analysis helpers of the arg11 material: DL parsing (`DL pkg2 ...` stderr lines of the pkg2log copy), rings, harvester instances, spike
deaths and the tile history around them, from the replay truth (truth.py; state "at r" = after turn r). Facts only.
Team numbers: 0 = A, 1 = B (the replay enum); us = 0 for seat A."""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import truth  # noqa: E402

RX = re.compile(r"^DL pkg2 (ring \w+|mine_yield|rekill \w+|mine yield) r(\d+) b(\S+)@(\d+) u(\d+) (\d+),(\d+) ?(.*)$")
RXG = re.compile(r"^DL pkg2 gun_blocked r(\d+) t u(\d+) ")
KV = re.compile(r"(\w+)=(\S+)")
BASE = {"conveyor": 3, "splitter": 6, "barrier": 3, "mine": 6, "harvester": 20, "launcher": 20, "spike": 20, "gunner": 20, "sentinel": 30,
        "builder_bot": 30}
PCT = {"conveyor": 1, "splitter": 1, "barrier": 1, "mine": 1, "harvester": 5, "launcher": 10, "spike": 10, "builder_bot": 20, "gunner": 20, "sentinel": 20}


def kv(s):
    return dict(KV.findall(s))


def parse_dl(err):
    L, gun, v3err, rep_err = [], 0, 0, 0
    for l in err.splitlines():
        m = RX.match(l)
        if m:
            L.append({"what": m.group(1), "r": int(m.group(2)), "b": m.group(3), "u": int(m.group(5)),
                      "xy": (int(m.group(6)), int(m.group(7))), "kv": kv(m.group(8))})
        elif RXG.match(l):
            gun += 1
        elif l.startswith("V3ERR"):
            v3err += 1
        elif l.startswith("V3 "):
            try:
                rep_err = max(rep_err, json.loads(l[3:]).get("errors", 0))
            except ValueError:
                pass
    return L, gun, v3err, rep_err


def ring8(O):
    return [(O[0] + dx, O[1] + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy]


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def build_rings(L):
    """Rings from the DL lines: per builder u a start closes at its end line. Returns list of dicts with O, u, r0, k, tiles, end_r, why, laid,
    early, paused, pauses, h, pause_rounds [(r, why)], mines [(r, at)], jobs [(r, kind)]; end_r None = no end line."""
    rings, live = [], {}
    for d in L:
        w, u = d["what"], d["u"]
        if w == "ring start":
            rg = {"O": d["xy"], "u": u, "b": d["b"], "r0": d["r"], "k": int(d["kv"].get("k", 0)),
                  "tiles": [tuple(int(a) for a in t.split(":")) for t in d["kv"].get("tiles", "").split(";") if t and t != "-"],
                  "end_r": None, "why": None, "pause_rounds": [], "mines": [], "jobs": []}
            rings.append(rg)
            live[u] = rg
        elif w == "ring end":
            rg = live.pop(u, None)
            if rg is not None:
                rg["end_r"] = d["r"]
                rg["why"] = d["kv"].get("why")
                for f in ("laid", "early", "used", "paused", "pauses", "left", "h"):
                    rg[f] = int(d["kv"].get(f, 0))
        elif w == "ring pause" and u in live:
            live[u]["pause_rounds"].append((d["r"], d["kv"].get("why")))
        elif w == "ring mine" and u in live:
            live[u]["mines"].append((d["r"], tuple(int(a) for a in d["kv"]["at"].split(",")), d["kv"]))
        elif w == "ring job" and u in live:
            live[u]["jobs"].append((d["r"], d["kv"].get("kind")))
    return rings


class Game:
    def __init__(self, g, replay_path, err_path):
        self.g = g
        self.us = 0 if g["seat"] == "A" else 1
        self.them = 1 - self.us
        self.T = truth.Truth(replay_path)
        if err_path is None:
            self.L, self.gun, self.v3err, self.rep_err = [], 0, 0, 0
        else:
            self.L, self.gun, self.v3err, self.rep_err = parse_dl(open(err_path, errors="replace").read())
        self.rings = build_rings(self.L)
        self.yields = {}
        for d in self.L:
            if d["what"] in ("mine_yield", "mine yield"):
                self.yields.setdefault(d["xy"], []).append(d["r"])
        T = self.T
        self.hp = {}
        self.fires = {}
        self.mine_trig = {}
        self.attacks = {}
        for e in T.events:
            if e[1] == "hp" and e[3] < 0:
                self.hp.setdefault(e[2], set()).add(e[0])
            elif e[1] == "fire":
                self.fires.setdefault(e[0], []).append(tuple(e[2:]))
            elif e[1] == "mine":
                self.mine_trig.setdefault(e[2], []).append(e)
            elif e[1] == "attack":
                self.attacks.setdefault((e[3], e[4]), []).append((e[0], e[2]))
        self.last = T.turns - 1

    # ---- scale (cost-scale percent just before round r's builds: our live entities placed at rounds < r)
    def scale(self, r):
        T = self.T
        s = 100
        for (x, y), recs in T.blds.items():
            for r0, rr, kind, team, i in recs:
                if team == self.us and kind in PCT and r0 < r and (rr is None or rr >= r):
                    s += PCT[kind]
        for i, tl in T.bots.items():
            if T.bot_team[i] == self.us and tl[0][0] < r and (i not in T.bot_gone or T.bot_gone[i] >= r):
                s += 20
        return s

    def harvesters(self, tile):
        return [h for h in self.T.blds.get(tile, ()) if h[2] == "harvester" and h[3] == self.us]

    def spike_death(self, rec, tile):
        """The spike death of our harvester record rec (r0, rr, kind, team, id) on tile: None, or dict with S, r_place, r_shot, r_death.
        The losstag rule: removed at rr with damage in that round or the one before and an enemy spike on the 8 neighbours that fired then;
        the deciding spike = the first enemy spike that fired at the tile during the harvester's life."""
        T = self.T
        r0, rr, kind, team, i = rec
        if rr is None:
            return None
        dmg = self.hp.get(i, set())
        if rr not in dmg and rr - 1 not in dmg:
            return None
        ok = False
        for q in (rr, rr - 1):
            for fx, fy, tx, ty in self.fires.get(q, ()):
                b = T.at(fx, fy, q)
                if b and b[0] == "spike" and b[1] == self.them and cheb((fx, fy), tile) == 1:
                    ok = True
        if not ok:
            return None
        for q in range(r0, rr + 1):
            for fx, fy, tx, ty in self.fires.get(q, ()):
                if (tx, ty) == tile:
                    b = T.at(fx, fy, q)
                    if b and b[0] == "spike" and b[1] == self.them:
                        return {"S": (fx, fy), "r_place": T.byid[b[2]][0], "r_shot": q, "r_death": rr, "spike_id": b[2]}
        return None

    def death_cause(self, rec, tile):
        """Cause of the death of our building record on tile when it is not a spike death: enemy turret kind that fired at the tile in the last two
        rounds, enemy builder attacks, our own destroy (no hp events), the game end, or unknown."""
        T = self.T
        r0, rr, kind, team, i = rec
        if rr is None:
            return "alive"
        causes = set()
        for q in (rr, rr - 1):
            for fx, fy, tx, ty in self.fires.get(q, ()):
                if (tx, ty) == tile:
                    b = T.at(fx, fy, q)
                    if b and b[1] == self.them:
                        causes.add("enemy_" + b[0])
            for qq, bi in self.attacks.get(tile, ()):
                if qq in (q,) and T.bot_team.get(bi) == self.them:
                    causes.add("enemy_builder_attack")
        if causes:
            return "+".join(sorted(causes))
        if not (self.hp.get(i, set()) & {rr, rr - 1}):
            return "no_damage(destroy_or_game_end)" if rr < self.last else "game_end"
        return "unknown_damage"

    def mine_removal(self, mrec, S):
        """Cause of the removal of our mine record (r0, rr, 'mine', team, id) on tile S: used (a mine_triggered), enemy_attack, enemy_spike,
        ours (a mine_yield of ours that round), unknown; plus the round."""
        T = self.T
        r0, rm, kind, team, i = mrec
        if rm is None:
            return {"why": "alive", "r": None}
        if any(e[0] == rm for e in self.mine_trig.get(i, ())):
            return {"why": "used", "r": rm}
        at = [(q, b) for q, b in self.attacks.get(S, ()) if rm - 4 <= q <= rm and T.bot_team.get(b) == self.them]
        if at:
            return {"why": "enemy_attack", "r": rm, "n": len(at)}
        for q in (rm, rm - 1):
            for fx, fy, tx, ty in self.fires.get(q, ()):
                if (tx, ty) == S:
                    b = T.at(fx, fy, q)
                    if b and b[0] == "spike" and b[1] == self.them:
                        return {"why": "enemy_spike", "r": rm}
        if any(abs(q - rm) <= 1 for q in self.yields.get(S, ())):
            return {"why": "ours", "r": rm}
        return {"why": "unknown", "r": rm}

    def enemy_bots(self, r):
        return self.T.bots_at(r, self.them)


def scale_series(G):
    """scale_start[r] = cost scale in percent at the start of round r for our team (100 + contributions of our live entities placed at rounds < r, removed
    at rounds >= r not yet counted): conveyor/splitter/barrier/mine 1, harvester 5, launcher/spike 10, builder bot/gunner/sentinel 20 (docs/florent-docs.md:1334).
    Builds of the same round are not ordered (the price of a build uses the value at the start of its round: approximate)."""
    T = G.T
    n = T.turns + 2
    d = [0] * (n + 1)
    for (x, y), recs in T.blds.items():
        for r0, rr, kind, team, i in recs:
            if team == G.us and kind in PCT:
                d[min(r0 + 1, n)] += PCT[kind]
                if rr is not None:
                    d[min(rr + 1, n)] -= PCT[kind]
    for i, tl in T.bots.items():
        if T.bot_team[i] == G.us:
            d[min(tl[0][0] + 1, n)] += 20
            if i in T.bot_gone:
                d[min(T.bot_gone[i] + 1, n)] -= 20
    out, s = [], 100
    for r in range(n + 1):
        s += d[r]
        out.append(s)
    return out


def price(kind, scale_pct):
    return (BASE[kind] * scale_pct) // 100


def spend(G, scale, a, b):
    """Ti our buildings (and builder bots) placed in rounds [a, b] cost (floor(base * scale / 100), scale at the start of the round)."""
    T = G.T
    tot = 0
    for (x, y), recs in T.blds.items():
        for r0, rr, kind, team, i in recs:
            if team == G.us and kind in BASE and a <= r0 <= b:
                tot += price(kind, scale[min(r0, len(scale) - 1)])
    for i, tl in T.bots.items():
        if T.bot_team[i] == G.us and a <= tl[0][0] <= b and tl[0][0] > 0:
            tot += price("builder_bot", scale[min(tl[0][0], len(scale) - 1)])
    return tot
