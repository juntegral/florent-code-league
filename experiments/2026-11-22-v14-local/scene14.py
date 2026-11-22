#!/usr/bin/env python3
"""Behaviour scenes of v14 (docs/selection-argument-7.md 7 as amended in 13.2 O3, O11; build instructions item 7). Reads the
scene grid rows (rungames.py with RG_KEEP / RG_LOG: replay_path, and <replay>.err with the V3LOG / V3CLOG event lines of
the v14 seat) and prints, per v14 entry. Read-only; mechanism checks, not results.
  python3 -I scene14.py SCRATCH_DIR ROWS.jsonl...

claim.first   every harvester of ours placed on a combat map is matched to the last builder plan for its ore (V3LOG "plan
              ore=(x,y) mode=M jobs=[...]", at or before the placement round). A claim_first plan is violated when one of
              its conveyor tiles was placed by us after the plan round and before the harvester (the harvester must come
              first). Counted: harvesters under a claim_first plan / out plan / no logged plan (direct ores: one job,
              no conveyor), violations, first_leak (an enemy conveyor beside the ore kept "out").
claim.contest from V3CLOG: "contest named", "contest claimed", "contest reopen"; from the replay: the round our harvester
              stood on the claimed ore, the round of our first Voltium harvester, and whether the ore was finished again
              (V3LOG "finish typ=3" after the reopen: its chain delivered). Violations: more than one claimed ore in a game,
              reopen before our harvester stood, harvester of the contested ore after the first Voltium harvester when the
              claim came before it.
posture       arm C: the round-0 class (V3CLOG "posture class=...") per map and seat; first titanium vs first Voltium
              harvester placement; first round with Voltium collected; gunners of ours placed while our ammo (the round
              before) was below 24 (the defend.py gate, ammo_reserve); gate.ahead counters from the last core report line."""
import ast
import collections
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402

TI, VO = "2", "4"          # tools/replay/graphfeat.py:71
PLAN = re.compile(r"plan ore=\((\d+),(\d+)\) mode=(\w+) jobs=(\[.*\])$")
FIN = re.compile(r"finish typ=3 ore=\((\d+),(\d+)\)")
LOGL = re.compile(r"^V3LOG r=(\d+) id=(\d+) num=\S+ pos=\(\S+\) (.*)$")
CLOG = re.compile(r"^V3CLOG r=(\d+) (.*)$")


def game(row, scratch):
    rp = row.get("replay_path")
    if not rp or not os.path.exists(rp):
        return None
    err = os.path.join(scratch, os.path.basename(rp) + ".err")
    us = "A" if row["a"].startswith("bots/v14") else "B"
    D = decode.decode(rp, with_entities=True)
    rows = D["header"]["rows"]
    team = {lf["id"]: lf["team"] for lf in D["lifetimes"]}
    plans = collections.defaultdict(list)    # ore -> [(round, mode, conveyor tiles)]
    fins = collections.defaultdict(list)     # ore -> [round]
    clog = []
    core_stats = {}
    for ln in open(err):
        m = LOGL.match(ln.rstrip("\n"))
        if m:
            r, uid = int(m.group(1)), int(m.group(2))
            if team.get(uid, us) != us:
                continue
            for ev in m.group(3).split("; "):
                pm = PLAN.match(ev)
                if pm:
                    o = (int(pm.group(1)), int(pm.group(2)))
                    jobs = ast.literal_eval(pm.group(4))
                    plans[o].append((r, pm.group(3), [(j[1], j[2]) for j in jobs if j[0] == "c"]))
                fm = FIN.search(ev)
                if fm:
                    fins[(int(fm.group(1)), int(fm.group(2)))].append(r)
            continue
        m = CLOG.match(ln.rstrip("\n"))
        if m:
            clog.append((int(m.group(1)), m.group(2)))
            continue
        if ln.startswith("V3 "):
            try:
                d = json.loads(ln[3:])
            except ValueError:
                continue
            if d.get("team") == us and d.get("type") == "core":
                core_stats = d.get("stats", {})
    place = collections.defaultdict(list)    # (kind, x, y) -> [round] of our placements
    for ev in D["events"]:
        if ev[1] == "place" and ev[3] == us:
            place[(ev[4], ev[5], ev[6])].append(ev[0])
    out = {"us": us, "plans": plans, "clog": clog, "stats": core_stats}
    # claim.first
    cf = collections.Counter()
    viol = []
    for (k, x, y), rs in place.items():
        if k != "harvester":
            continue
        for rh in rs:
            ps = [p for p in plans.get((x, y), []) if p[0] <= rh]
            if not ps:
                cf["no_plan"] += 1
                continue
            pr, mode, conv = ps[-1]
            cf[mode] += 1
            if mode == "claim_first":
                early = [(cx, cy, r) for cx, cy in conv for r in place.get(("conveyor", cx, cy), []) if pr <= r < rh]
                if early:
                    viol.append(((x, y), rh, pr, early[:3]))
    out["cf"] = cf
    out["cf_viol"] = viol
    # first Ti / V harvester, voltium collected, gunners before ammo
    hv = sorted((r, rows[y][x]) for (k, x, y), rs in place.items() if k == "harvester" for r in rs)
    out["first_ti_h"] = next((r for r, t in hv if t == TI), None)
    out["first_v_h"] = next((r for r, t in hv if t == VO), None)
    R = D["rounds"]
    out["first_v_coll"] = next((rw["r"] for rw in R if rw[us]["voltium_collected"] > 0), None)
    gun = sorted(r for (k, x, y), rs in place.items() if k == "gunner" for r in rs)
    out["gunners"] = len(gun)
    out["first_gunner"] = gun[0] if gun else None
    out["gun_low_ammo"] = [r for r in gun if r >= 1 and R[r - 1][us]["ammo"] < 24]
    # contest
    named = [(r, t) for r, t in clog if t.startswith("contest named")]
    claimed = [(r, t) for r, t in clog if t.startswith("contest claimed")]
    reopen = [(r, t) for r, t in clog if t.startswith("contest reopen")]
    ct = {"named": len(named), "claimed": len(claimed), "reopen": len(reopen)}
    if claimed:
        r0, t = claimed[0]
        x, y = map(int, re.search(r"ore=\((\d+),(\d+)\)", t).groups())
        ct["ore"] = (x, y)
        ct["claimed_r"] = r0
        ct["named_r"] = named[0][0] if named else None
        hs = [r for r in place.get(("harvester", x, y), []) if r >= r0]
        ct["harv_r"] = hs[0] if hs else None
        ct["reopen_r"] = reopen[0][0] if reopen else None
        ct["refin"] = [r for r in fins.get((x, y), []) if ct["reopen_r"] is not None and r > ct["reopen_r"]]
        ct["first_v_h"] = out["first_v_h"]
    out["ct"] = ct
    pc = [t for r, t in clog if t.startswith("posture class")]
    out["posture"] = pc[0] if pc else None
    return out


def main():
    scratch = sys.argv[1]
    rows = []
    for f in sys.argv[2:]:
        rows += [json.loads(l) for l in open(f)]
    by = collections.defaultdict(list)
    for row in rows:
        me = row["a"] if row["a"].startswith("bots/v14") else row["b"]
        g = game(row, scratch)
        if g is None:
            print("no replay: %s %s %s s%d" % (row["a"], row["b"], row["map"], row["seed"]))
            continue
        opp = row["b"] if me == row["a"] else row["a"]
        by[me.split("/")[-1]].append((opp.split("/")[-1], row["map"], row["seed"], g))
    for ent in sorted(by):
        G = by[ent]
        print("=" * 100)
        print("%s: %d games" % (ent, len(G)))
        tot = collections.Counter()
        nv = 0
        for opp, mp, s, g in G:
            tot.update(g["cf"])
            nv += len(g["cf_viol"])
        leak = sum(g["stats"].get("first_leak", 0) for o, m, s, g in G)
        print("claim.first: harvesters by the mode of their last plan %s; violations (a conveyor of a claim_first plan "
              "before its harvester) %d" % (dict(tot), nv))
        for opp, mp, s, g in G:
            for v in g["cf_viol"][:2]:
                print("   VIOL %s %s s%d seat %s ore %s harvester r%d plan r%d early conveyors %s" % (
                    opp, mp, s, g["us"], v[0], v[1], v[2], v[3]))
        # contest
        cg = [(o, m, s, g) for o, m, s, g in G if g["ct"]["named"] or g["ct"]["claimed"]]
        print("claim.contest: games with a named ore %d, with a claimed ore %d (of %d)" % (
            sum(1 for x in G if x[3]["ct"]["named"]), sum(1 for x in G if x[3]["ct"]["claimed"]), len(G)))
        bad = collections.Counter()
        for opp, mp, s, g in cg:
            c = g["ct"]
            flags = []
            if c["claimed"] > 1:
                flags.append("MORE_THAN_ONE_CLAIMED")
            if c.get("reopen_r") is not None and (c.get("harv_r") is None or c["reopen_r"] < c["harv_r"]):
                flags.append("REOPEN_BEFORE_HARVESTER")
            if c.get("harv_r") is not None and c.get("first_v_h") is not None and c["claimed_r"] <= c["first_v_h"] \
                    and c["harv_r"] > c["first_v_h"]:
                flags.append("HARV_AFTER_FIRST_VOLT")
            for f in flags:
                bad[f] += 1
            print("   %-20s %-20s s%d seat %s named %s claimed %s ore %s at r%s | harvester r%s | first V harvester r%s | "
                  "reopen r%s | finished again (chain delivered) r%s %s" % (
                      opp, mp, s, g["us"], c["named"], c["claimed"], c.get("ore"), c.get("claimed_r"), c.get("harv_r"),
                      c.get("first_v_h"), c.get("reopen_r"), (c.get("refin") or [None])[0], " ".join(flags)))
        print("claim.contest violations: %s" % (dict(bad) or "none"))
        # posture / timing
        cls = collections.defaultdict(set)
        for opp, mp, s, g in G:
            if g["posture"]:
                cls[mp].add((g["us"], g["posture"].split(" gaps")[0], g["posture"].split("gaps=")[1].split(" cands")[0]))
        if cls:
            print("posture class per map (seat, class, ring gaps over the symmetry candidates):")
            for mp in sorted(cls):
                print("   %-22s %s" % (mp, sorted(cls[mp])))
        tv = collections.Counter()
        for opp, mp, s, g in G:
            a, b = g["first_ti_h"], g["first_v_h"]
            if a is None and b is None:
                tv["none"] += 1
            elif b is None or (a is not None and a < b):
                tv["ti_first"] += 1
            elif a is None or b < a:
                tv["v_first"] += 1
            else:
                tv["same_round"] += 1
        print("first harvester kind (placement): %s" % dict(tv))
        vc = sorted(g["first_v_coll"] for o, m, s, g in G if g["first_v_coll"] is not None)
        print("first round with Voltium collected: median %s (n %d), games with none %d" % (
            vc[len(vc) // 2] if vc else None, len(vc), sum(1 for x in G if x[3]["first_v_coll"] is None)))
        gl = [(o, m, s, g["us"], g["gun_low_ammo"]) for o, m, s, g in G if g["gun_low_ammo"]]
        fg = sorted(g["first_gunner"] for o, m, s, g in G if g["first_gunner"] is not None)
        print("gunners: games with any %d, first gunner median r%s; gunners placed while ammo < 24 the round before: %d %s" % (
            len(fg), fg[len(fg) // 2] if fg else None, len(gl), gl[:4]))
        ah = collections.Counter()
        for o, m, s, g in G:
            for k in ("ahead_hold", "ahead_pass"):
                ah[k] += g["stats"].get(k, 0)
            if g["stats"].get("ahead_hold"):
                ah["games_held"] += 1
        if ah:
            print("gate.ahead (last core report line of each game): %s" % dict(ah))
        print("by map: first Ti harvester / first V harvester / first V collected (median over games)")
        bm = collections.defaultdict(list)
        for o, m, s, g in G:
            bm[m].append(g)
        for m in sorted(bm):
            def med(k):
                v = sorted(g[k] for g in bm[m] if g[k] is not None)
                return v[len(v) // 2] if v else None
            print("   %-22s n %2d  Ti r%s  V r%s  Vcoll r%s" % (m, len(bm[m]), med("first_ti_h"), med("first_v_h"),
                                                            med("first_v_coll")))


if __name__ == "__main__":
    main()
