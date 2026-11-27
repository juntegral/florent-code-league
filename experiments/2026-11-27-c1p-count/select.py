"""C1' raider selection counts (docs/selection-argument-12.md 15.1) over the v28 = PKG3 C1 pairs of
experiments/2026-11-27-arg12-material (59 non-oresund games with a C1 counterfactual). The counterfactual (C1 off, the same react
puppet from FROM) is the world in which no raider is named; whatever raider rule the arm uses, its counterfactual is this run.
So for any candidate (worker m, round r) the delay term of 12.2 (d) is a sum over THIS run's `give ... w=m` lines in [r, close]:
  G     = the number of those gives (G = 0: the delay is 0 exactly under 12.2 (d), whatever the arm does; a fact, not a model)
  D2    = per give, rounds until another worker (in the workers list, not in the squad) holds no task in this run (the model of
          experiments/2026-11-27-arg12-fix/delay.py; it assumes the others' schedules do not move)
  Dup   = per give, close + 1 - a (nobody takes the work; the upper end)
close = min(190, last round). Rules (first round r in [1, 190] with a candidate; among candidates the smallest number, as
core_unit.py raid_off_step picks):
  R0  the v28 raider as named (arm `DL pkg3 raid name`: n, r)
  RA  m holds no task at r, is in the workers list and not in the squad (last V3CORE sample <= r), no `pkg3 turn` (ld, hold,
      defend, emergency) line of m in [r - 6, r], and m has ended at least one task before r (any `task_drop`): "a returning
      worker"
  RB  RA and m holds no task in [r - 6, r] (bots.idle_rounds 6: the R_IDLE report)
  RC  RB and no give to anyone in [r - 6, r] (assign gives every open ore to a free worker: none given = none open)
  RD  RC and, at the last V3CORE sample <= r, left - (workers holding a task) <= 0 (work_left counts open + claimed)
A task of worker w = from its give to its first task_drop at a round >= the give (or its next give, or the game end).
Also: the v28 reach (name -> first raid spike) per game, the dedicated-spawn cost (the raider is a new builder; 30 x scale / 100
plus 20 / scale x our spending in (r, close], cf replay truth, the scale term of 12.2 (c) with a builder's +20).
Usage: FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-c1p-count/select.py > experiments/2026-11-27-c1p-count/select_log.txt"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
MAT = os.path.join(ROOT, "experiments", "2026-11-27-arg12-material")
sys.path.insert(0, MAT)
import lib28 as L  # noqa: E402  (chdir ROOT; holdout on both ids in load28)
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-26-arg11-count"))
import graphfeat as G  # noqa: E402
import spike_count as SC  # noqa: E402
SC.RMAX = 1000

CORE = re.compile(r"^V3CORE .* sq=\[([^\]]*)\] .* r=(\d+) .* left=(\d+) pulsers=\[([^\]]*)\] workers=\[([^\]]*)\]")
DROP = re.compile(r"^DL task_drop (\S+) r(\d+) b(\d+)@")
TURN = re.compile(r"^DL pkg3 turn r(\d+) b(\d+)@\d+ u\d+ \S+ br=(\S+)")
BASE = {"conveyor": 3, "splitter": 6, "barrier": 3, "mine": 6, "harvester": 20, "launcher": 20, "spike": 20, "builder_bot": 30, "gunner": 20, "sentinel": 30}
SHARE = {"conveyor": 1, "splitter": 1, "barrier": 1, "mine": 1, "harvester": 5, "launcher": 10, "spike": 10, "builder_bot": 20, "gunner": 20, "sentinel": 20}


def ints(s):
    return [int(x) for x in s.replace(" ", "").split(",") if x != ""]


def parse(err):
    gives, drops, turns, core, last = [], [], {}, [], 0
    for ln in open(err, errors="replace"):
        m = L.GIVE.match(ln)
        if m:
            gives.append((int(m.group(1)), (int(m.group(2)), int(m.group(3))), int(m.group(4))))
            continue
        m = DROP.match(ln)
        if m:
            drops.append((int(m.group(2)), int(m.group(3)), m.group(1)))
            continue
        m = TURN.match(ln)
        if m:
            turns.setdefault(int(m.group(2)), set()).add(int(m.group(1)))
            continue
        m = CORE.match(ln)
        if m:
            core.append((int(m.group(2)), set(ints(m.group(1))), int(m.group(3)), set(ints(m.group(4))), set(ints(m.group(5)))))
        if ln.startswith("V3"):
            mm = re.search(r" r=(\d+)", ln)
            if mm:
                last = max(last, int(mm.group(1)))
    return gives, drops, turns, core, last


class World:
    def __init__(self, err):
        self.gives, self.drops, self.turns, self.core, self.last = parse(err)
        self.tasks = {}
        for (a, ore, w) in self.gives:
            ends = [r for (r, n, k) in self.drops if n == w and r >= a]
            nxt = [a2 for (a2, o2, w2) in self.gives if w2 == w and a2 > a]
            self.tasks.setdefault(w, []).append((a, min(ends + nxt + [self.last])))

    def sample(self, r):
        s = [c for c in self.core if c[0] <= r]
        return s[-1] if s else None

    def holds(self, w, r):
        return any(a <= r < b for (a, b) in self.tasks.get(w, ()))

    def ended_before(self, w, r):
        return any(n == w and rr < r for (rr, n, k) in self.drops)

    def cands(self, r, rule):
        s = self.sample(r)
        if s is None:
            return []
        _, sq, left, pulsers, workers = s
        out = []
        for m in sorted(workers):
            if m in sq or m in pulsers or self.holds(m, r):
                continue
            if any(r - 6 <= q <= r for q in self.turns.get(m, ())):
                continue
            if not self.ended_before(m, r):
                continue
            if rule in ("RB", "RC", "RD") and any(self.holds(m, q) for q in range(max(0, r - 6), r + 1)):
                continue
            if rule in ("RC", "RD") and any(r - 6 <= a <= r for (a, o, w) in self.gives):
                continue
            if rule == "RD":
                nh = sum(1 for w in workers if self.holds(w, s[0]))
                if left - nh > 0:
                    continue
            out.append(m)
        return out

    def name(self, rule):
        for r in range(1, min(190, self.last) + 1):
            c = self.cands(r, rule)
            if c:
                return r, c[0]
        return None

    def delay(self, m, r):
        close = min(190, self.last)
        gs = [(a, o) for (a, o, w) in self.gives if w == m and r <= a <= close]
        D2 = 0
        for (a, o) in gs:
            q = a
            while q <= close:
                s = self.sample(q)
                others = [v for v in (s[4] if s else ()) if v != m and v not in (s[1] if s else ())]
                if any(not self.holds(v, q) for v in others):
                    break
                q += 1
            D2 += min(q, close + 1) - a
        Dup = sum(close + 1 - a for (a, o) in gs)
        return {"G": len(gs), "D2": D2, "Dup": Dup, "first_after": (gs[0][0] - r) if gs else None, "close": close}


def scale(g, team, r):
    return 100 + sum(SHARE.get(l["kind"], 0) for l in g.life if l["team"] == team and l["kind"] != "core" and g.alive(l, r))


def main():
    print("$ FLORENT_SCRATCH=$F python3 -I experiments/2026-11-27-c1p-count/select.py")
    games = L.games()
    cf = {(r["gid"]): r for r in json.load(open(os.path.join(MAT, "cf28.json"))) if r["part"] == "C1"}
    rows = []
    for gid, run in sorted(L.runs().items()):
        g = games[gid]
        if g["holdout"]:
            continue
        pr = run["pairs"]["C1"]
        if pr.get("react_from") is None:
            continue
        w = L.wdir(gid)
        ea, eb = os.path.join(w, pr["arm_react"] + ".err"), os.path.join(w, pr["cf_react"] + ".err")
        dla = L.dl(ea)
        names = [(rr, int(kv["n"])) for k, rr, who, u, xy, kv, rest in dla if k == "raid name"]
        sp = [rr for k, rr, who, u, xy, kv, rest in dla if k == "raid spike"]
        W = World(eb)
        row = {"gid": gid, "team": g["team"], "map": g["map"], "grp": L.group(g["team"]), "last": W.last}
        if names:
            r0, n0 = names[0]
            row["R0"] = dict(r=r0, m=n0, **W.delay(n0, r0))
            row["reach"] = (sp[0] - r0) if sp else None
            c = cf[gid].get("cost") or {}
            row["R0"]["meas_lit"] = c.get("delay")
            row["R0"]["meas_any"] = c.get("delay_any")
            row["R0"]["counted_hit"] = bool(cf[gid].get("scene") and cf[gid]["fid"]["f1"] and cf[gid]["fid"]["f2_ok"] and cf[gid]["scene"]["i"] and cf[gid]["scene"]["ii"])
            row["R0"]["gain"] = c.get("gain")
            row["R0"]["spent_no_delay"] = c.get("spent_no_delay")
            # the dedicated spawn: the cf replay truth (our seat)
            G.refuse_holdout(g["path"], g["map"], g["team_id"])
            G.refuse_holdout(g["path"], g["map"], L.common.OUR_ID)
            gc = SC.Game(eb[:-4] + ".replay26")
            S = g["seat"]
            close = min(190, gc.R)
            s0 = scale(gc, S, r0)
            spend = sum(BASE.get(l["kind"], 0) * scale(gc, S, l["born"] - 1) // 100 for l in gc.life
                        if l["team"] == S and l["kind"] in BASE and r0 < l["born"] <= close)
            row["spawn"] = {"scale": s0, "spend": spend, "value": 30 * s0 // 100, "scale_term": round(20.0 / s0 * spend, 1)}
        for rule in ("RA", "RB", "RC", "RD"):
            nm = W.name(rule)
            row[rule] = dict(r=nm[0], m=nm[1], **W.delay(nm[1], nm[0])) if nm else None
        rows.append(row)
    json.dump(rows, open(os.path.join(HERE, "select.json"), "w"), indent=1)
    for row in rows:
        print(row["grp"][:3], row["team"][:10], row["map"], "reach=%s" % row.get("reach"),
              " ".join("%s=%s" % (k, (row[k]["r"], row[k]["m"], row[k]["G"], row[k]["D2"], row[k]["Dup"]) if row.get(k) else None) for k in ("R0", "RA", "RB", "RC", "RD")),
              "meas=%s/%s" % ((row.get("R0") or {}).get("meas_any"), (row.get("R0") or {}).get("meas_lit")), "spawn=%s" % row.get("spawn"))


if __name__ == "__main__":
    main()
