#!/usr/bin/env python3
"""Behaviour scenes of v14 (docs/selection-argument-7.md 7 as amended in 13.2 O3, O11; build instructions item 7). Reads the
scene grid rows (rungames.py with RG_KEEP / RG_LOG: replay_path, and <replay>.err with the V3LOG / V3CLOG event lines of
the v14 seat) and prints, per v14 entry. Read-only; mechanism checks, not results.
  python3 -I scene14.py SCRATCH_DIR ROWS.jsonl...

claim.first   per builder plan (V3LOG "plan ore=(x,y) mode=M jobs=[...]" of builder id b at round p), the window is p up
              to b's next plan. In it, b's build actions (replay "build_action", matched to a "place" of ours on the
              target tile in that round) are read: the plan counts as "harvester first" when b placed the harvester on
              the ore before any conveyor of the plan's jobs, "conveyor first" when b placed one of the plan's conveyors
              first, and "no harvester" when b placed no harvester on that ore in the window (task dropped, replanned,
              or the ore had one). A violation is a claim_first plan read "conveyor first". Direct ores (harvester only)
              and harvester-only tasks log no such plan.
claim.contest from V3CLOG: "contest named", "contest claimed", "contest reopen"; from the replay: the round our harvester
              stood on the claimed ore, the round of our first Voltium harvester, and whether the ore was finished again
              (V3LOG "finish typ=3" after the reopen: its chain delivered). Violations: more than one claimed ore in a game,
              reopen before our harvester stood, the contested task planned (V3LOG "contest plan") after the first plan of
              a Voltium ore (the key puts it before Voltium, 5.3; with parallel builders a nearer Voltium harvester may
              still stand first: its placement round is printed, not judged).
posture       arm C: the round-0 class (V3CLOG "posture class=...") per map and seat; first titanium vs first Voltium
              harvester placement; first round with Voltium collected; gunners of ours placed while our ammo (the round
              before, plus 2 per Voltium the core converts first and per Voltium collected that round) was below 24 (the
              defend.py gate, ammo_reserve); gate.ahead counters from the last core report line."""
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
    cplans = []
    core_stats = {}
    bstats = {}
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
                    plans[o].append((r, pm.group(3), [(j[1], j[2]) for j in jobs if j[0] == "c"], uid,
                                     any(j[0] == "h" for j in jobs)))
                fm = FIN.search(ev)
                if fm:
                    fins[(int(fm.group(1)), int(fm.group(2)))].append(r)
                cm = re.match(r"contest plan ore=\((\d+),(\d+)\)", ev)
                if cm:
                    cplans.append(r)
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
                core_stats = d.get("stats") or {}
            elif d.get("team") == us:
                bstats[d.get("id")] = d.get("stats") or {}
    place = collections.defaultdict(list)    # (kind, x, y) -> [round] of our placements
    for ev in D["events"]:
        if ev[1] == "place" and ev[3] == us:
            place[(ev[4], ev[5], ev[6])].append(ev[0])
    bsum = collections.Counter()
    for st in bstats.values():
        for k, v in st.items():
            if isinstance(v, (int, float)):
                bsum[k] += v
    out = {"us": us, "plans": plans, "clog": clog, "stats": core_stats, "bstats": bsum}
    # claim.first, per builder plan window
    placed_at = collections.defaultdict(set)      # (round, x, y) -> kinds of ours placed there that round
    for (k, x, y), rs in place.items():
        for r in rs:
            placed_at[(r, x, y)].add(k)
    acts = collections.defaultdict(list)          # builder id -> [(round, (tx, ty), kinds placed)]
    for ev in D["events"]:
        if ev[1] == "build_action" and ev[3] == us and len(ev) >= 8:
            acts[ev[2]].append((ev[0], (ev[6], ev[7]), placed_at.get((ev[0], ev[6], ev[7]), set())))
    hlife = collections.defaultdict(list)         # ore tile -> [(born, died)] of our harvesters there
    for lf in D["lifetimes"]:
        if lf["team"] == us and lf["kind"] == "harvester":
            hlife[(lf["x"], lf["y"])].append((lf["born"], lf["died"]))

    def h_alive(o, r0, r1):
        return [1 for b0, d0 in hlife.get(o, []) if b0 <= r1 and (d0 is None or d0 >= r0)]

    bplans = collections.defaultdict(list)        # builder id -> [(round, ore, mode, conveyor tiles, h job)]
    for o, ps in plans.items():
        for p in ps:
            bplans[p[3]].append((p[0], o, p[1], p[2], p[4]))
    cf = collections.Counter()
    viol = []
    for b, ps in bplans.items():
        ps.sort()
        for i, (pr, o, mode, conv, hjob) in enumerate(ps):
            end = ps[i + 1][0] if i + 1 < len(ps) else 10 ** 6
            if not hjob:
                cf[(mode, "harvester already stood (no h job)")] += 1
                continue
            cset = set(conv)
            first = None
            for r, t, kinds in acts.get(b, []):
                if r < pr or r >= end:
                    continue
                if t == o and "harvester" in kinds:
                    first = ("harvester first", r)
                    break
                if t in cset and "conveyor" in kinds:
                    first = ("conveyor first", r)
                    break
            res = first[0] if first else "no harvester"
            if res == "conveyor first" and any(h_alive(o, pr, first[1])):
                # a harvester of ours (another builder's) stood on the ore between the plan and that conveyor: the job
                # list popped the harvester as done (builder.do_task), so the order held; not a violation
                res = "conveyor first, a harvester of ours stood since the plan"
            cf[(mode, res)] += 1
            if mode == "claim_first" and res == "conveyor first":
                viol.append((o, first[1], pr, b))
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
    # ammo the builder could see at its turn: last round's ammo + 2 per Voltium the core converts first (R-AMMO-01) +
    # 2 per Voltium collected this round (an upper bound: some of it may arrive after the builder's turn)
    out["gun_low_ammo"] = [r for r in gun if r >= 1 and R[r - 1][us]["ammo"] + 2 * R[r - 1][us]["voltium"] +
                           2 * (R[r][us]["voltium_collected"] - R[r - 1][us]["voltium_collected"]) < 24]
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
        vp = [p[0] for o, ps in plans.items() if rows[o[1]][o[0]] == VO for p in ps]
        ct["first_v_plan"] = min(vp) if vp else None
        ct["contest_plan"] = cplans[0] if cplans else None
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
        leak = sum(g["bstats"].get("first_leak", 0) for o, m, s, g in G)
        print("claim.first: plans by (mode, what the planning builder placed first) %s; violations (claim_first plan, "
              "conveyor first) %d; first_leak (enemy conveyor beside the ore, kept out) %d" % (
                  dict(sorted(tot.items())), nv, leak))
        for opp, mp, s, g in G:
            for v in g["cf_viol"][:2]:
                print("   VIOL %s %s s%d seat %s ore %s conveyor r%d plan r%d builder %d" % (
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
            if c.get("contest_plan") is not None and c.get("first_v_plan") is not None and \
                    c["contest_plan"] > c["first_v_plan"] and c["claimed_r"] <= c["first_v_plan"]:
                flags.append("CONTEST_PLANNED_AFTER_VOLT_PLAN")
            for f in flags:
                bad[f] += 1
            print("   %-20s %-20s s%d seat %s named %s claimed %s ore %s at r%s | contest plan r%s, first V plan r%s | "
                  "harvester r%s | first V harvester r%s | reopen r%s | finished again (chain delivered) r%s %s" % (
                      opp, mp, s, g["us"], c["named"], c["claimed"], c.get("ore"), c.get("claimed_r"),
                      c.get("contest_plan"), c.get("first_v_plan"), c.get("harv_r"), c.get("first_v_h"),
                      c.get("reopen_r"), (c.get("refin") or [None])[0], " ".join(flags)))
        nre = sum(1 for o, m, s, g in cg if g["ct"].get("reopen_r") is not None)
        nfin = sum(1 for o, m, s, g in cg if g["ct"].get("refin"))
        print("claim.contest: claimed games %d, reopened %d, chain delivered after the reopen %d" % (
            sum(1 for o, m, s, g in cg if g["ct"]["claimed"]), nre, nfin))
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
