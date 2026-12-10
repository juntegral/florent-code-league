#!/usr/bin/env python3
"""Trigger-row detector (experiments/2026-12-10-trigger-hypos/triggers.md).

For each replay and each side, computes the "잴 것" of every row round by round, checks 조건 and 기대, and lists
mismatches (alarms) for both sides. Each alarm carries what happened after (H rounds) for the side that broke the
expectation. Standard library only; state reconstruction is tools/replay/render.Game, flow is tools/replay/graphfeat.

  python3 -I experiments/2026-12-10-trigger-hypos/detect.py --us A REPLAY [REPLAY ...] --out OUT.json

Thresholds marked CONV are conventions (judgement thresholds), used only to decide what counts as one alarm; the rule
constants (RULE) come from docs/florent-docs.md (Reference, Turrets, Harvester, Builder Bot).
"""
import argparse
import json
import os
import sys
from collections import deque, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
from render import Game  # noqa: E402
import graphfeat as gf  # noqa: E402

# RULE constants
SENT_DMG, SENT_RELOAD, CORE_HP = 18, 2, 500
SENT_TTK_CORE = -(-CORE_HP // SENT_DMG) * SENT_RELOAD          # 56 rounds
AMMO_KILL_SENT = -(-40 // 7) * 4                                 # 24 ammo (gunner kills a sentinel)
SPIKE_KILL_SENT = (-(-40 // 12) - 1) * 4 + 1                     # 13 rounds (4 shots, reload 4)
HEAL_HP = 4
BASE = {"builder_bot": 30, "harvester": 20, "spike": 20, "gunner": 20, "launcher": 20, "sentinel": 30,
        "conveyor": 3, "splitter": 6, "barrier": 3, "mine": 6}
SCALE = {"conveyor": .01, "splitter": .01, "barrier": .01, "mine": .01, "harvester": .05, "launcher": .10,
         "spike": .10, "builder_bot": .20, "gunner": .20, "sentinel": .20}
VIS_BUILDER, VIS_CORE = 20, 36
TURRETS = ("spike", "gunner", "sentinel", "launcher")
# CONV thresholds (see triggers.md)
H = 50              # follow-up horizon for "what happened after"
IDLE_MAX = 5
BUILDER_LAG = 10
SELFBLOCK_MAX = 5
DUP_HEAL_MAX = 10
FUTILE_RUN = 10
ABANDON_GAP = 20
EXCH_WIN = 50

STARS = {}


def row(rid, stars):
    STARS[rid] = stars
    return rid


R = {k: row(k, s) for k, s in [
    ("경제.원료-0", 3), ("경제.놀린-돈", 2), ("경제.끊긴-수확기", 2), ("생산.일꾼-모자람", 2),
    ("배치.코어-사선-빈칸", 3), ("배치.여러-표적-자리", 2), ("배치.자기-막힘", 3), ("이동.가만히", 1),
    ("이동.점프-가름", 2), ("정보.다가오는-적", 3), ("정보.같은-곳-죽음", 1), ("정보.원료-쓰임", 2),
    ("통신.위기-모임", 2), ("통신.겹친-수리", 1), ("교전.센티넬-걷기", 3), ("교전.시작한-걷기", 2),
    ("교전.교환비", 2), ("수비.동선-자르기", 1), ("수비.헛된-수리", 3), ("템포.첫-투자", 2), ("템포.두-시계", 1),
    ("계산.시간-초과", 3)]}

N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
N8 = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy]
DIRV = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}


def oth(t):
    return "B" if t == "A" else "A"


class Ctx:
    def __init__(self, path):
        self.path = path
        self.g = Game(path)
        d = self.g.d
        self.rounds = d["rounds"]
        self.T = len(self.rounds)
        self.res = d["result"]
        self.w, self.h, self.rows = self.g.w, self.g.h, self.g.rows
        self.cores = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
        self.ev = defaultdict(list)
        for e in d["events"]:
            self.ev[e[1]].append(e)
        self.life = self.g.life
        # static zones: BFS over terrain from each core footprint
        self.dist = {t: self._bfs(self.core_tiles(t)) for t in "AB"}
        self.zone = {t: {p for p in self.dist[t] if self.dist[t][p] < self.dist[oth(t)].get(p, 10 ** 9)} for t in "AB"}
        self._ents = {}

    def env(self, x, y):
        if not (0 <= x < self.w and 0 <= y < self.h):
            return None
        rw = self.rows[y]
        return rw[x] if x < len(rw) else "0"

    def walk(self, x, y):
        t = self.env(x, y)
        return t is not None and t not in ("1", "5")

    def core_tiles(self, t):
        x, y = self.cores[t]
        return [(x + a, y + b) for a in (0, 1) for b in (0, 1)]

    def _bfs(self, src):
        d = {p: 0 for p in src}
        q = deque(src)
        while q:
            x, y = q.popleft()
            for dx, dy in N4:
                p = (x + dx, y + dy)
                if p not in d and self.walk(*p):
                    d[p] = d[(x, y)] + 1
                    q.append(p)
        return d

    def ents(self, r):
        if r not in self._ents:
            self._ents = {r: self.g.entities(r)}
        return self._ents[r]

    def kinds(self, r, t):
        return self.rounds[r][t].get("kinds", {})

    def scale(self, r, t):
        k = self.kinds(r, t)
        return 1 + sum(SCALE.get(n, 0) * c for n, c in k.items())

    def chebc(self, t, x, y):
        """Chebyshev distance from (x, y) to team t's core footprint."""
        return min(max(abs(x - a), abs(y - b)) for a, b in self.core_tiles(t))

    def winner(self):
        return self.res.get("winner")

    def follow(self, side, r):
        """What happened to `side` over the next H rounds: Ti collected margin change, own core hp change."""
        r2 = min(self.T - 1, r + H)
        a, b = self.rounds[r], self.rounds[r2]
        me, ot = side, oth(side)
        dm = (b[me]["titanium_collected"] - a[me]["titanium_collected"]) - (b[ot]["titanium_collected"] - a[ot]["titanium_collected"])
        return {"h": r2 - r, "ti_margin_change": dm, "core_hp_change": b[me]["core_hp"] - a[me]["core_hp"],
                "side_won_game": self.winner() == side}


def alarm(out, rid, side, r, r2, mag, detail, cx):
    out.append({"row": rid, "side": side, "round": r, "until": r2, "mag": mag, "detail": detail,
                "stars": STARS[rid], "after": cx.follow(side, r)})


# ---------------------------------------------------------------- rows

def r_volt0(cx, s, out, st):
    o = oth(s)
    r0 = next((r for r in range(cx.T) if cx.kinds(r, o).get("sentinel", 0) + cx.kinds(r, o).get("gunner", 0) > 0), None)
    if r0 is None:
        return "condition never met"
    dl = min(cx.T - 1, r0 + SENT_TTK_CORE)
    v = cx.rounds[dl][s]
    stock = v.get("ammo", 0) + 2 * v.get("voltium", 0)
    coll = 2 * v.get("voltium_collected", 0)
    if max(stock, coll) < AMMO_KILL_SENT:
        alarm(out, R["경제.원료-0"], s, r0, dl, AMMO_KILL_SENT - max(stock, coll),
              "enemy ammo turret r%d; by r%d our ammo-equivalent collected %d, stock %d (< %d)" % (r0, dl, coll, stock, AMMO_KILL_SENT), cx)
        return "fired"
    return "not fired"


def empty_ore_in_zone(cx, r, s, ents_tiles):
    for p in cx.zone[s]:
        if cx.env(*p) == "2" and p not in ents_tiles:
            return True
    return False


def bld_tiles(cx, r):
    t = set()
    for e in cx.ents(r):
        if e["kind"] == "core":
            t.update((e["x"] + a, e["y"] + b) for a in (0, 1) for b in (0, 1))
        elif e["kind"] != "builder_bot":
            t.add((e["x"], e["y"]))
    return t


def r_idle_money(cx, s, out, st):
    met, run, start = False, 0, None
    fired = False
    for r in range(cx.T):
        sc = cx.scale(r, s)
        pay = 8 * sc
        need = 20 * sc + 3 * 3 * sc
        c = cx.rounds[r][s]["titanium"] >= need and cx.T - r > pay and empty_ore_in_zone(cx, r, s, bld_tiles(cx, r))
        if c:
            met = True
            if run == 0:
                start = r
            run += 1
        else:
            if run > pay:
                alarm(out, R["경제.놀린-돈"], s, start, r, run,
                      "Ti >= harvester+3 conveyors for %d rounds (payback %.0f) with empty Ti ore in our zone" % (run, pay), cx)
                fired = True
            run = 0
    return "fired" if fired else ("not fired" if met else "condition never met")


def r_unlinked(cx, s, out, st):
    streak = {}
    fired, met = False, False
    flagged = set()
    for r in range(0, cx.T, 5):
        stt = st[r]
        f, conn = gf.flow_features(stt, s)
        if f["harvesters"]:
            met = True
        unc = {tuple(p) for p in f["unconnected_tiles"]}
        for p in list(streak):
            if p not in unc:
                streak.pop(p)
        for p in unc:
            streak.setdefault(p, r)
            lim = 2 * max(1, cx.dist[s].get(p, 10))
            if r - streak[p] >= lim and p not in flagged:
                flagged.add(p)
                alarm(out, R["경제.끊긴-수확기"], s, streak[p], r, r - streak[p],
                      "harvester %s unconnected since r%d (relink bound 2*dist=%d)" % (p, streak[p], lim), cx)
                fired = True
    return "fired" if fired else ("not fired" if met else "condition never met")


def r_builders(cx, s, out, st):
    o = oth(s)
    run, start, met, fired = 0, None, False, False
    for r in range(cx.T):
        a, b = cx.rounds[r][s], cx.rounds[r][o]
        c = (a["titanium"] >= 30 * cx.scale(r, s) and a["units"] < 50 and
             cx.kinds(r, o).get("builder_bot", 0) > cx.kinds(r, s).get("builder_bot", 0))
        if c:
            met = True
            if run == 0:
                start = r
            run += 1
        else:
            if run >= BUILDER_LAG:
                alarm(out, R["생산.일꾼-모자람"], s, start, r, run,
                      "fewer builders than enemy (%d vs %d at start) with Ti for one, %d rounds" %
                      (cx.kinds(start, s).get("builder_bot", 0), cx.kinds(start, o).get("builder_bot", 0), run), cx)
                fired = True
            run = 0
    return "fired" if fired else ("not fired" if met else "condition never met")


def lane_tiles(cx, s):
    ct = cx.core_tiles(s)
    xs, ys = {p[0] for p in ct}, {p[1] for p in ct}
    out = set()
    for y in range(cx.h):
        for x in range(cx.w):
            if (x in xs or y in ys) and (x, y) not in ct and cx.walk(x, y):
                if min((x - a) ** 2 + (y - b) ** 2 for a, b in ct) <= 32:
                    out.add((x, y))
    return out


def r_lanes(cx, s, out, st):
    o = oth(s)
    lanes = lane_tiles(cx, s)
    met, fired = False, False
    series = []
    for r in range(cx.T):
        es = cx.ents(r) if r % 5 == 0 else None
        if es is None:
            continue
        enemy_in = any(e["team"] == o and e["kind"] == "builder_bot" and (e["x"], e["y"]) in cx.zone[s] for e in es)
        if not enemy_in:
            continue
        met = True
        bt = bld_tiles(cx, r)
        cov = set()
        for e in es:
            if e["team"] == s and e["kind"] == "spike":
                cov.update((e["x"] + dx, e["y"] + dy) for dx, dy in N8)
        open_ = [p for p in lanes if p not in bt and p not in cov]
        series.append((r, len(open_)))
    for e in cx.ev["place"]:
        r, _, i, t, k, x, y = e[:7]
        if t == o and k == "sentinel" and (x, y) in lanes:
            alarm(out, R["배치.코어-사선-빈칸"], s, r, r, 1,
                  "enemy sentinel placed on our core lane tile (%d,%d); open lane tiles then %s" %
                  (x, y, next((n for rr, n in reversed(series) if rr <= r), None)), cx)
            fired = True
    st.setdefault("lane_series", {})[s] = series[:: max(1, len(series) // 12)]
    return "fired" if fired else ("not fired" if met else "condition never met")


def r_multi(cx, s, out, st):
    o = oth(s)
    met, fired = False, False
    for e in cx.ev["place"]:
        r, _, i, t, k, x, y = e[:7]
        if t != o or k != "spike" or r == 0:
            continue
        prev = cx.ents(r - 1)
        mine = {(q["x"], q["y"]) for q in prev if q["team"] == s and q["kind"] in ("harvester", "conveyor", "splitter")}
        n = sum((x + dx, y + dy) in mine for dx, dy in N8)
        if (x, y) in cx.zone[s] or n:
            met = True
        if n >= 2:
            alarm(out, R["배치.여러-표적-자리"], s, r, r, n,
                  "enemy spike at (%d,%d) touches %d of our harvester/belt tiles" % (x, y, n), cx)
            fired = True
    return "fired" if fired else ("not fired" if met else "condition never met")


def r_selfblock(cx, s, out, st):
    run, flagged, fired = {}, set(), False
    for r in range(0, cx.T, 2):
        es = cx.ents(r)
        byt = {}
        for e in es:
            if e["kind"] == "core":
                for a in (0, 1):
                    for b in (0, 1):
                        byt[(e["x"] + a, e["y"] + b)] = e
            elif e["kind"] != "builder_bot":
                byt[(e["x"], e["y"])] = e
        cur = set()
        for e in es:
            if e["team"] != s or e["kind"] != "conveyor" or not e.get("dir"):
                continue
            dv = DIRV.get(str(e["dir"]).lower())
            if not dv:
                continue
            q = (e["x"] + dv[0], e["y"] + dv[1])
            tgt = byt.get(q)
            bad = None
            if not cx.walk(*q):
                bad = "wall/void"
            elif tgt is not None and tgt["team"] == s and tgt["kind"] in ("barrier", "harvester") + TURRETS:
                bad = "own " + tgt["kind"]
            if bad:
                cur.add(e["id"])
                run.setdefault(e["id"], (r, bad, (e["x"], e["y"])))
        for i in list(run):
            if i not in cur:
                r0, bad, p = run.pop(i)
                if r - r0 > SELFBLOCK_MAX and i not in flagged:
                    flagged.add(i)
                    alarm(out, R["배치.자기-막힘"], s, r0, r, r - r0, "our conveyor %s points into %s for %d rounds" % (p, bad, r - r0), cx)
                    fired = True
    for i, (r0, bad, p) in run.items():
        if cx.T - r0 > SELFBLOCK_MAX and i not in flagged:
            alarm(out, R["배치.자기-막힘"], s, r0, cx.T - 1, cx.T - r0, "our conveyor %s points into %s until the end" % (p, bad), cx)
            fired = True
    return "fired" if fired else "not fired"


def first_contact(cx, s):
    o = oth(s)
    for r in range(cx.T):
        for e in cx.ents(r):
            if e["team"] == o and e["kind"] == "builder_bot" and (e["x"], e["y"]) in cx.zone[s]:
                return r
    return cx.T


def r_idle(cx, s, out, st):
    fc = st.setdefault("fc", {}).get(s)
    if fc is None:
        fc = st["fc"][s] = first_contact(cx, s)
    acts = defaultdict(set)
    for k in ("build_action", "heal", "attack"):
        for e in cx.ev[k]:
            acts[e[2]].add(e[0])
    pos, run = {}, {}
    fired, met = False, False
    for r in range(min(fc, cx.T)):
        es = cx.ents(r)
        enemies = [(e["x"], e["y"]) for e in es if e["team"] != s and e["kind"] == "builder_bot"]
        if not empty_ore_in_zone(cx, r, s, bld_tiles(cx, r)) if r % 5 == 0 else False:
            continue
        met = True
        for e in es:
            if e["team"] != s or e["kind"] != "builder_bot":
                continue
            p = (e["x"], e["y"])
            near = any((p[0] - a) ** 2 + (p[1] - b) ** 2 <= VIS_BUILDER for a, b in enemies)
            still = pos.get(e["id"]) == p and r not in acts[e["id"]] and not near
            pos[e["id"]] = p
            if still:
                run.setdefault(e["id"], [r - 1, p])
            else:
                if e["id"] in run:
                    r0, p0 = run.pop(e["id"])
                    if r - r0 > IDLE_MAX:
                        alarm(out, R["이동.가만히"], s, r0, r, r - r0, "builder idle at %s for %d rounds before contact" % (p0, r - r0), cx)
                        fired = True
    return "fired" if fired else ("not fired" if met else "condition never met")


def r_scout(cx, s, out, st):
    cxm, cym = (cx.w - 1) / 2, (cx.h - 1) / 2
    cc = cx.cores[s]
    n = int(abs(cc[0] + .5 - cxm) + abs(cc[1] + .5 - cym))
    if n < 10:
        return "condition never met"
    early = [lf for lf in cx.life.values() if lf["team"] == s and lf["kind"] == "builder_bot" and lf["born"] <= 3]
    best = 10 ** 9
    for r in range(min(cx.T, n + 4)):
        for e in cx.ents(r):
            if e["id"] in {lf["id"] for lf in early}:
                best = min(best, (e["x"] - cxm) ** 2 + (e["y"] - cym) ** 2)
    if best > 16:
        alarm(out, R["이동.점프-가름"], s, 0, n + 3, round(best ** .5, 1),
              "no early builder within radius 4 of the map centre by r%d (closest %.1f; centre distance %d)" % (n + 3, best ** .5, n), cx)
        return "fired"
    return "not fired"


def r_approach(cx, s, out, st):
    o = oth(s)
    builds = {}
    for e in cx.ev["build_action"]:
        builds[(e[0], e[6], e[7])] = e[2]
    atk = defaultdict(set)
    for e in cx.ev["attack"]:
        if e[3] == s:
            atk[e[0]].add((e[6], e[7]))
    met, fired = False, False
    for e in cx.ev["place"]:
        r, _, i, t, k, x, y = e[:7]
        if t != o or k not in TURRETS or cx.chebc(s, x, y) > 6:
            continue
        b = builds.get((r, x, y))
        if b is None:
            continue
        met = True
        dwell, engaged = 0, False
        for rr in range(r - 1, max(-1, r - 80), -1):
            es = cx.ents(rr)
            me = next((q for q in es if q["id"] == b), None)
            if me is None or cx.chebc(s, me["x"], me["y"]) > 6:
                break
            dwell += 1
            if (me["x"], me["y"]) in atk[rr] or any(q["team"] == s and q["kind"] == "builder_bot" and
                                                     abs(q["x"] - me["x"]) + abs(q["y"] - me["y"]) <= 1 for q in es):
                engaged = True
        if dwell >= 2 and not engaged:
            alarm(out, R["정보.다가오는-적"], s, r - dwell, r, dwell,
                  "enemy builder %d near our core %d rounds, unengaged, then built %s at (%d,%d)" % (b, dwell, k, x, y), cx)
            fired = True
    return "fired" if fired else ("not fired" if met else "condition never met")


def r_minedeath(cx, s, out, st):
    seen, met, fired = [], False, False
    for e in cx.ev["mine"]:
        r, _, mid, vid, x, y = e[:6]
        lf = cx.life.get(vid)
        if not lf or lf["team"] != s:
            continue
        met = True
        if any(abs(x - a) <= 1 and abs(y - b) <= 1 for a, b in seen):
            alarm(out, R["정보.같은-곳-죽음"], s, r, r, 1, "second builder killed by a hidden mine at/next to (%d,%d)" % (x, y), cx)
            fired = True
        seen.append((x, y))
    return "fired" if fired else ("not fired" if met else "condition never met")


def r_voltuse(cx, s, out, st):
    r0 = next((r for r in range(cx.T) if cx.rounds[r][s].get("voltium_collected", 0) > 0), None)
    if r0 is None:
        return "condition never met"
    shots = sum(1 for e in cx.ev["fire"] if e[2] == s and e[3] in ("gunner", "sentinel"))
    if shots == 0:
        v = cx.rounds[-1][s].get("voltium_collected", 0)
        alarm(out, R["정보.원료-쓰임"], s, r0, cx.T - 1, v, "collected %d voltium from r%d, never fired an ammo turret" % (v, r0), cx)
        return "fired"
    return "not fired"


def core_shooters(cx, s):
    ct = set(cx.core_tiles(s))
    sh = defaultdict(list)
    for e in cx.ev["fire"]:
        if e[2] != s and (e[6], e[7]) in ct:
            sh[(e[4], e[5], e[3])].append(e[0])
    return sh


def r_rally(cx, s, out, st):
    r1 = next((r for r in range(1, cx.T) if cx.rounds[r][s]["core_hp"] < cx.rounds[r - 1][s]["core_hp"]), None)
    if r1 is None:
        return "condition never met"
    sh = [(p[0], p[1]) for p, rs in core_shooters(cx, s).items() if any(r1 - 1 <= r <= r1 + 3 for r in rs)]
    if not sh:
        return "not fired"
    es = cx.ents(r1)
    bots = [(e["x"], e["y"]) for e in es if e["team"] == s and e["kind"] == "builder_bot"]
    if not bots:
        alarm(out, R["통신.위기-모임"], s, r1, r1, 1, "core first hit r%d, no builder alive" % r1, cx)
        return "fired"
    d = min(abs(a - x) + abs(b - y) for a, b in bots for x, y in sh)
    lim = r1 + d + 2
    for r in range(r1, min(cx.T, lim + 1)):
        for e in cx.ents(r):
            if e["team"] == s and e["kind"] == "builder_bot" and any(abs(e["x"] - x) + abs(e["y"] - y) <= 1 for x, y in sh):
                return "not fired"
    dmg = cx.rounds[min(cx.T - 1, lim)][s]["core_hp"] - cx.rounds[r1 - 1][s]["core_hp"]
    alarm(out, R["통신.위기-모임"], s, r1, lim, -dmg,
          "core first hit r%d by %s; nearest builder %d steps; nobody adjacent to a shooter by r%d" % (r1, sh, d, lim), cx)
    return "fired"


def r_dupheal(cx, s, out, st):
    per = defaultdict(set)
    for e in cx.ev["heal"]:
        if e[3] == s:
            per[(e[0], e[6], e[7])].add(e[2])
    dmg = defaultdict(set)
    for e in cx.ev["damage"]:
        if e[3] == s and e[7] < 0:
            dmg[e[0]].add((e[5], e[6]))
    rs = sorted({r for (r, x, y), b in per.items() if len(b) >= 2 and dmg[r] - {(x, y)}})
    if not per:
        return "condition never met"
    if len(rs) >= DUP_HEAL_MAX:
        alarm(out, R["통신.겹친-수리"], s, rs[0], rs[-1], len(rs), "%d rounds with 2+ builders healing one target while another of ours was hit" % len(rs), cx)
        return "fired"
    return "not fired"


def r_sentinel(cx, s, out, st):
    sh = core_shooters(cx, s)
    sents = {p: rs for p, rs in sh.items() if p[2] == "sentinel"}
    if not sents:
        return "condition never met"
    o = oth(s)
    fired = False
    dmg_on = defaultdict(list)
    for e in cx.ev["damage"]:
        if e[3] == o and e[4] == "sentinel" and e[7] < 0:
            dmg_on[(e[5], e[6])].append(e[0])
    for (x, y, _), rs in sents.items():
        f = rs[0]
        lf = next((l for l in cx.life.values() if l["team"] == o and l["kind"] == "sentinel" and l["x"] == x and l["y"] == y
                   and l["born"] <= f and (l["died"] is None or l["died"] >= f)), None)
        died = lf["died"] if lf and lf["died"] is not None else cx.T
        conc = max(1, max(sum(1 for q, rr in sents.items() if any(abs(r - r2) <= 2 for r2 in rr)) for r in rs))
        lim = SENT_TTK_CORE / conc
        first_hit = next((r for r in dmg_on[(x, y)] if r >= f), None)
        late = first_hit is None or first_hit - f > SPIKE_KILL_SENT
        if died - f > lim or late:
            alarm(out, R["교전.센티넬-걷기"], s, f, min(died, cx.T - 1), len(rs) * SENT_DMG,
                  "sentinel (%d,%d) shot our core %d times from r%d; lived %d rounds (limit %.0f, %d concurrent); our first hit on it %s" %
                  (x, y, len(rs), f, died - f, lim, conc, "none" if first_hit is None else "r%d" % first_hit), cx)
            fired = True
    return "fired" if fired else "not fired"


def r_abandon(cx, s, out, st):
    o = oth(s)
    tot = defaultdict(int)
    last = {}
    for e in cx.ev["damage"]:
        if e[3] == o and e[4] in TURRETS and e[7] < 0:
            tot[e[2]] += -e[7]
            last[e[2]] = e[0]
    met, fired = bool(tot), False
    for i, d in tot.items():
        lf = cx.life.get(i)
        if not lf:
            continue
        died = lf["died"]
        if d >= lf["max_hp"] / 2 and (died is None or died - last[i] > ABANDON_GAP) and cx.T - last[i] > ABANDON_GAP:
            alarm(out, R["교전.시작한-걷기"], s, last[i], died if died is not None else cx.T - 1, d,
                  "enemy %s (%d,%d): we dealt %d (max %d), last hit r%d, it lived to %s" %
                  (lf["kind"], lf["x"], lf["y"], d, lf["max_hp"], last[i], died if died is not None else "end"), cx)
            fired = True
    return "fired" if fired else ("not fired" if met else "condition never met")


def r_exchange(cx, s, out, st):
    o = oth(s)
    dmgd = set()
    for e in cx.ev["damage"]:
        dmgd.add((e[0], e[2]))
    loss = {s: defaultdict(int), o: defaultdict(int)}
    for e in cx.ev["remove"]:
        r, _, i, t, k, x, y = e[:7]
        if (x, y) in cx.zone[s] and ((r, i) in dmgd or (r - 1, i) in dmgd or k == "builder_bot"):
            loss[t][r // EXCH_WIN] += BASE.get(k, 0)
    met, fired = False, False
    for w in sorted(set(loss[s]) | set(loss[o])):
        a, b = loss[o][w], loss[s][w]
        if a and b:
            met = True
        if b >= 30 and a < b:
            alarm(out, R["교전.교환비"], s, w * EXCH_WIN, w * EXCH_WIN + EXCH_WIN - 1, b - a,
                  "in our zone r%d-%d: we lost %d, enemy lost %d" % (w * EXCH_WIN, w * EXCH_WIN + EXCH_WIN - 1, b, a), cx)
            fired = True
            met = True
    return "fired" if fired else ("not fired" if met else "condition never met")


def min_vertex_cut(cx, s, blocked):
    """Unit vertex capacity max-flow from the enemy core ring to the ring of our 6-tile core zone."""
    o = oth(s)
    inner = {p for p, d in cx.dist[s].items() if cx.chebc(s, *p) <= 6}
    src = {p for p in cx.dist[o] if cx.chebc(o, *p) <= 1 and p not in cx.core_tiles(o)}
    tiles = [p for p in cx.dist[s] if p not in blocked and p not in cx.core_tiles(s) and p not in cx.core_tiles(o)]
    tset = set(tiles)
    sink = {p for p in inner if p in tset and any((p[0] + dx, p[1] + dy) in tset and (p[0] + dx, p[1] + dy) not in inner for dx, dy in N4)}
    # node split: (p,0)->(p,1) cap 1 ; (p,1)->(q,0) cap inf
    cap = defaultdict(int)
    adj = defaultdict(set)

    def add(u, v, c):
        cap[(u, v)] += c
        adj[u].add(v)
        adj[v].add(u)
    INF = 10 ** 6
    for p in tiles:
        if p in inner and p not in sink:
            continue
        add((p, 0), (p, 1), 1)
        for dx, dy in N4:
            q = (p[0] + dx, p[1] + dy)
            if q in tset and not (q in inner and q not in sink):
                add((p, 1), (q, 0), INF)
    S, Tn = "S", "T"
    for p in src & tset:
        add(S, (p, 0), INF)
    for p in sink:
        add((p, 1), Tn, INF)
    flow = 0
    while flow < 12:
        par = {S: None}
        q = deque([S])
        while q and Tn not in par:
            u = q.popleft()
            for v in adj[u]:
                if v not in par and cap[(u, v)] > 0:
                    par[v] = u
                    q.append(v)
        if Tn not in par:
            break
        v = Tn
        while par[v] is not None:
            u = par[v]
            cap[(u, v)] -= 1
            cap[(v, u)] += 1
            v = u
        flow += 1
    par = {S: None}
    q = deque([S])
    while q:
        u = q.popleft()
        for v in adj[u]:
            if v not in par and cap[(u, v)] > 0:
                par[v] = u
                q.append(v)
    cut = [p for p in tiles if (p, 0) in par and (p, 1) not in par]
    return flow, cut


def r_cut(cx, s, out, st):
    o = oth(s)
    # strong raid: enemy builder episodes in our zone, and our losses in our zone
    episodes, inside = [], False
    for r in range(0, cx.T, 2):
        es = cx.ents(r)
        now = any(e["team"] == o and e["kind"] == "builder_bot" and (e["x"], e["y"]) in cx.zone[s] for e in es)
        if now and not inside:
            episodes.append(r)
        inside = now
    lost = [(e[0], BASE.get(e[4], 0)) for e in cx.ev["remove"] if e[3] == s and (e[5], e[6]) in cx.zone[s] and e[4] in ("harvester", "conveyor", "splitter")]
    if len(episodes) < 2 or not lost:
        return "condition never met"
    r2 = episodes[1]
    first_raid_loss = sum(v for r, v in lost if r < r2) or sum(v for r, v in lost)
    k, cut = min_vertex_cut(cx, s, set())
    wall = 3 * cx.scale(r2, s)
    st.setdefault("cuts", {})[s] = {"k": k, "tiles": cut, "episodes": episodes[:10]}
    if k * wall >= first_raid_loss or k >= 12:
        return "not fired (cut %d not cheaper than first raid loss %d)" % (k, first_raid_loss)
    # did side s put buildings on the cut tiles by the end?
    endb = bld_tiles(cx, cx.T - 1)
    mid = bld_tiles(cx, min(cx.T - 1, r2 + 100))
    covered = [p for p in cut if p in mid]
    if len(covered) < len(cut):
        alarm(out, R["수비.동선-자르기"], s, r2, min(cx.T - 1, r2 + 100), len(cut) - len(covered),
              "%d raids; terrain min cut %d tiles %s (cost %.0f < first raid loss %d); by r%d %d of them built on (end %d)" %
              (len(episodes), k, cut, k * wall, first_raid_loss, min(cx.T - 1, r2 + 100), len(covered), sum(p in endb for p in cut)), cx)
        return "fired"
    return "not fired"


def r_futile(cx, s, out, st):
    ct = set(cx.core_tiles(s))
    heal = defaultdict(int)
    for e in cx.ev["heal"]:
        if e[3] == s and (e[6], e[7]) in ct:
            heal[e[0]] += HEAL_HP
    sh = core_shooters(cx, s)
    shooter_tiles = {(p[0], p[1]) for p in sh}
    hit_src = defaultdict(int)
    for e in cx.ev["damage"]:
        if e[3] != s and (e[5], e[6]) in shooter_tiles and e[7] < 0:
            hit_src[e[0]] += -e[7]
    run, met, fired = None, False, False
    gap = 0
    for r in range(1, cx.T + 1):
        d = (cx.rounds[r - 1][s]["core_hp"] - cx.rounds[r][s]["core_hp"] + heal[r]) if r < cx.T else 0
        if d > 0:
            met = True
            gap = 0
            if run is None:
                run = [r, 0, 0, 0]
            run[1] += d
            run[2] += heal[r]
            run[3] += hit_src[r]
        elif run is not None:
            gap += 1
            if gap > 2 or r == cx.T:
                r0, dd, hh, hs = run
                if r - r0 >= FUTILE_RUN and hh > 0 and hh < dd and hs == 0:
                    alarm(out, R["수비.헛된-수리"], s, r0, r, hh,
                          "core took %d over r%d-%d; we healed %d (%.0f%%) and dealt 0 to its shooters" % (dd, r0, r, hh, 100 * hh / dd), cx)
                    fired = True
                run = None
    return "fired" if fired else ("not fired" if met else "condition never met")


def r_tempo(cx, s, out, st):
    o = oth(s)
    fired = False
    if cx.T > 100:
        a, b = cx.kinds(100, s).get("harvester", 0), cx.kinds(100, o).get("harvester", 0)
        if a < b:
            alarm(out, R["템포.첫-투자"], s, 100, 100, b - a, "harvesters at r100: %d vs %d" % (a, b), cx)
            fired = True
    if cx.T > 200:
        a, b = cx.rounds[200][s]["titanium_collected"], cx.rounds[200][o]["titanium_collected"]
        if b and a / b < 1:
            alarm(out, R["템포.첫-투자"], s, 200, 200, round(b - a), "Ti collected at r200: %d vs %d (%.2f)" % (a, b, a / b), cx)
            fired = True
    return "fired" if fired else "not fired"


def r_race(cx, s, out, st):
    o = oth(s)
    met, fired = False, False
    off = defaultdict(int)
    for e in cx.ev["attack"]:
        if e[3] == s and (e[6], e[7]) in cx.zone[o]:
            off[e[0]] += 1
    for e in cx.ev["fire"]:
        pass
    r = 20
    while r < cx.T - 20:
        a0, a1 = cx.rounds[r - 20][s]["core_hp"], cx.rounds[r][s]["core_hp"]
        b0, b1 = cx.rounds[r - 20][o]["core_hp"], cx.rounds[r][o]["core_hp"]
        if a1 < a0 and b1 < b0:
            met = True
            ta, tb = a1 / ((a0 - a1) / 20), b1 / ((b0 - b1) / 20)
            if ta < tb:
                before = sum(off[x] for x in range(r - 20, r))
                after = sum(off[x] for x in range(r, r + 20))
                if after >= before and after > 0:
                    alarm(out, R["템포.두-시계"], s, r, r + 20, round(tb - ta),
                          "our core ~%.0f rounds left vs enemy ~%.0f; our attacks in enemy zone %d -> %d" % (ta, tb, before, after), cx)
                    fired = True
                    r += 20
        r += 5
    return "fired" if fired else ("not fired" if met else "condition never met")


def r_cpu(cx, s, out, st):
    t = cx.res.get("tle_turns", {}).get(s, 0)
    m = cx.res.get("max_exec_us", {}).get(s, 0)
    if t > 0 or m > 10500:
        alarm(out, R["계산.시간-초과"], s, 0, cx.T - 1, t, "tle_turns %d, max_exec_us %d" % (t, m), cx)
        return "fired"
    return "not fired"


ROWS = [("경제.원료-0", r_volt0), ("경제.놀린-돈", r_idle_money), ("경제.끊긴-수확기", r_unlinked),
        ("생산.일꾼-모자람", r_builders), ("배치.코어-사선-빈칸", r_lanes), ("배치.여러-표적-자리", r_multi),
        ("배치.자기-막힘", r_selfblock), ("이동.가만히", r_idle), ("이동.점프-가름", r_scout),
        ("정보.다가오는-적", r_approach), ("정보.같은-곳-죽음", r_minedeath), ("정보.원료-쓰임", r_voltuse),
        ("통신.위기-모임", r_rally), ("통신.겹친-수리", r_dupheal), ("교전.센티넬-걷기", r_sentinel),
        ("교전.시작한-걷기", r_abandon), ("교전.교환비", r_exchange), ("수비.동선-자르기", r_cut),
        ("수비.헛된-수리", r_futile), ("템포.첫-투자", r_tempo), ("템포.두-시계", r_race), ("계산.시간-초과", r_cpu)]


class States:
    def __init__(self, cx):
        self.cx, self.c = cx, {}

    def __getitem__(self, r):
        if r not in self.c:
            self.c = {r: gf.State(self.cx.w, self.cx.h, self.cx.rows, self.cx.ents(r), r)}
        return self.c[r]


def run(path, us):
    cx = Ctx(path)
    st = {}
    states = States(cx)
    out, status = [], {}
    for side in "AB":
        for rid, fn in ROWS:
            try:
                status[(rid, side)] = fn(cx, side, out, st if fn is not r_unlinked else states)
            except Exception as ex:  # a detector bug is recorded, not hidden
                status[(rid, side)] = "ERROR %r" % (ex,)
    name = os.path.basename(path).replace(".replay26", "")
    for a in out:
        a["game"] = name
        a["who"] = "us" if a["side"] == us else "them"
    return {"game": name, "us": us, "winner": cx.winner(), "turns": cx.T,
            "status": {"%s|%s" % (k[0], "us" if k[1] == us else "them"): v for k, v in status.items()},
            "alarms": out, "extra": {k: v for k, v in st.items() if k in ("lane_series", "cuts", "fc")}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("replays", nargs="+")
    ap.add_argument("--us", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    res = []
    for p in a.replays:
        r = run(p, a.us)
        print("%s: %d alarms (us %d, them %d)" % (r["game"], len(r["alarms"]),
              sum(x["who"] == "us" for x in r["alarms"]), sum(x["who"] == "them" for x in r["alarms"])), flush=True)
        res.append(r)
    json.dump(res, open(a.out, "w"), ensure_ascii=False, indent=1, default=str)


if __name__ == "__main__":
    main()
