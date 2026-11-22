#!/usr/bin/env python3
"""Scenes of the v13 switches in local games (docs/selection-argument-5.md 7 and 8 as amended in 13.2: behaviour scenes are
checks of the mechanism, not an evaluation; 11 check 3). Definitions fixed here before the scene games were read.

  python3 -I experiments/2026-11-22-v13-local/scene13.py s_*.jsonl > scene.txt

Games: rungames.py rows with replay_path and the stderr log (RG_LOG); the v13 seat runs a bots/v13/c_log*.py entry
(c_log = FIRST, c_log_base = every new switch off = v12 SHIP2, c_log_avoid / c_log_duel3 = SHIP2 + one switch,
c_log_clock / c_log_corners = FIRST + one add-on). Never a verdict map (rungames.py refuses lofoten, samso, inari).
Events: builder V3LOG lines (lr.read_log), core V3CLOG lines. Spike reach = the 8 neighbours (R-SPK-01); builder vision
r2 20 (doc:958); core vision r2 36 from the footprint (R-CORE-12).

 A  chain.avoid (5.1, 7, 13.2 O5-O6).
    A1 refuter: a line building of ours (conveyor, harvester, splitter) built (replay builder_build) by a builder of ours
       on the 8 neighbours of an enemy spike alive at that round and placed before it, that this builder "knew": the
       spike tile was within d2 <= 20 of that builder's end-of-round position at some round q with spike.born <= q <= r - 1
       and r - q <= 60 (c3.age: a spike not seen for 60 rounds lapses). Builds while the core named an exempt Voltium ore
       (V3CLOG "avoid exempt", O6) are counted apart (the exempt ore's chain is planned as v12). The base entry's count
       is the same count with the switch off (what chain.avoid removes).
    A2 refuter: a reopen (V3CLOG "avoid reopen ore=... gone=[...]") while an enemy spike placed before that round still
       stands on one of the "gone" tiles.
    A3 counts: closures (builder events "avoid close"), reroutes ("avoid reroute"), replans ("avoid replan"), reopens,
       spike-gone reports, exempt Voltium ores named (O6), rounds with an exempt ore (core report av_exempt_rounds).
    A4 (not a test; P10's count): line buildings of ours placed on the 8 neighbours of a live enemy spike, and of those
       removed while it still stood ("died under").
 D  line.duel3 (5.2, 7, 13.2 O1-O2). Events "ld duel spike (gx,gy) on (tx,ty) d3 ne=k" and "ld duel3 report (x,y) via ..".
    Refuters: (a) our duel3 spike on a tile in the core's vision; (b) n_e >= 2 at placement (live enemy spikes placed
    before that round on our spike's 8 neighbours; one placed in the same round counted apart, as for line.duel2);
    (c) a second duel spike of ours (any duel event) beside the same enemy spike in one game ("AGAIN"); (d) a duel3 spike
    whose target no builder reported before (no "ld duel3 report" event at that tile) or whose report's via tile never
    held a line building of ours up to the report round. Also: opportunities (13.2 O1 line of 7): enemy spikes out of
    core vision touching a line building of ours while a builder of ours saw them (the o1_count.py definition), against
    reports and duel3 spikes. The clock: duel3 targets released by "duel2 clock".
 C  gate.clock (5.3, 7, 13.2 O8). Core events "clock hold|pass hp rho D ours theirs" and "depart hp rho squad cands".
    Refuters: (a) a depart round with rho > 0 whose pass line has ours >= theirs; (b) a hold line with ours < theirs.
    Replay recount at every logged hold/pass round: rho' = net core HP loss over the 20 rounds before (HP at the end of
    rounds r-21 .. r-1, what the core read at its turn), compared with the logged rho (agreement count). home_keep: rho > 0
    departs with the squad and candidate counts; core report counters clock_keep, clock_shrunk, clock_keep_wait.
 K  ring.corners (argument 4 5.3, argument 5 5.4). Events "ld duel spike ... corner". Refuters: (a) not on a corner tile
    of our ring; (b) no enemy spike at d2 of our core alive before that round; (c) on a corner where a spike of ours stood
    before in that game (lost corners are not used again; "once per corner"); (d) n_e >= 2 at the corner.
 R  raid.dry / raid.keep (docs/selection-argument-6.md 5, 7 as amended in 13.2-13.3; entries c_log_raid, c_log_raidkeep).
    Core events "raid name n= dry= stock= hp= rho= phase=", "raid release n= why=", "raid died n="; builder events
    "raid spike (x,y) lines= d= ti0= ti= need= harv= duel=", "raid stop".
    Refuters: (1) a name line with dry < 12, stock >= 60 (depart_volt), rho > 0 or phase != 0 (PREP); replay recount at
    that round: stock (ammo // 2 + voltium at the end of r - 1) >= 60, or our core HP net fall over r-21 .. r-1;
    (2) a raid spike on the enemy core's 4x4 block (Chebyshev <= 1 from its 2x2), with fewer than 2 enemy line buildings
    alive on its 8 neighbours in the replay, on the 8 neighbours of an enemy spike alive then that this builder knew (the
    A1 vision proxy), or with titanium after it below the harvester cost (logged ti < harv); (3) a second raider named
    while one is named (the core holds one number: printed if the log shows two names without a release/death between);
    (4) a raider named again after a death with no reopen of a closed ore between ("avoid reopen" core events).
    raid.keep refuters: a heal of ours on our raid spike from a tile in reach of a live enemy spike, or while two or more
    live enemy spikes stand on the raid spike's 8 neighbours. Counts: trigger rounds, named, spikes, task stops, ends
    with no target (report lines), opportunity vs action per game (trigger > 0 / named / >= 1 spike).
 L  Leviathan guard stand-in (as v12 scene.py L1): enemy turrets removed with a gunner shot of ours in the 4 rounds up to
    the removal, per entry against bots/v4d.
 S  safety over all rows: non-zero exits, caught errors (report lines), stdout tracebacks, timed-out turns, max exec."""
import collections
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lr  # noqa: E402

LINE = ("conveyor", "harvester", "splitter")
NUM = re.compile(r"-?\d+")


def nums(s):
    return [int(v) for v in NUM.findall(s)]


def events(L, prefix):
    out = []
    for r, uid, num, xy, evs in L:
        for ev in evs:
            if ev.startswith(prefix):
                out.append((r, uid, ev))
    return out


def clog(path):
    out = []
    if not os.path.exists(path):
        return out
    for ln in open(path):
        if ln.startswith("V3CLOG "):
            m = re.match(r"V3CLOG r=(\d+) (.*)", ln.rstrip("\n"))
            if m:
                out.append((int(m.group(1)), m.group(2)))
    return out


def core_vis(p, c):
    return min((p[0] - fx) ** 2 + (p[1] - fy) ** 2 for fx in (c[0], c[0] + 1) for fy in (c[1], c[1] + 1)) <= 36


def bpos_series(G, bid):
    """{round: (x, y)} end-of-round positions of builder bid over its life."""
    e = G["ents"][bid]
    pts = G["pos"].get(bid, [])
    out = {}
    k = 0
    cur = (e["x"], e["y"])
    end = e["died"] if e["died"] is not None else G["turns"]
    for r in range(max(0, e["born"]), end):
        while k < len(pts) and pts[k][0] <= r:
            cur = (pts[k][1], pts[k][2])
            k += 1
        out[r] = cur
    return out


def a_scene(G, L, C, us, them):
    esp = [e for e in G["ents"].values() if e["team"] == them and e["kind"] == "spike"]
    ours = {(e["x"], e["y"], e["born"]): e for e in G["ents"].values() if e["team"] == us and e["kind"] in LINE}
    exempt = []                  # [(from, to)] rounds with an exempt ore named
    cur = None
    for r, t in C:
        if t.startswith("avoid exempt"):
            if "ore=" in t and cur is None:
                cur = r
            elif "none" in t and cur is not None:
                exempt.append((cur, r))
                cur = None
    if cur is not None:
        exempt.append((cur, G["turns"]))
    bp = {}
    viol = []
    viol_ex = []
    for r, bid, team, tx, ty in G["builds"]:
        if team != us:
            continue
        e = ours.get((tx, ty, r))
        if e is None:
            continue
        near = [s for s in esp if lr.alive(s, r) and s["born"] < r and max(abs(s["x"] - tx), abs(s["y"] - ty)) <= 1]
        if not near:
            continue
        if bid not in bp:
            bp[bid] = bpos_series(G, bid)
        P = bp[bid]
        known = []
        for s in near:
            for q in range(max(s["born"], r - 60), r):
                p = P.get(q)
                if p is not None and (p[0] - s["x"]) ** 2 + (p[1] - s["y"]) ** 2 <= 20:
                    known.append((s["x"], s["y"]))
                    break
        if known:
            item = (r, e["kind"], (tx, ty), known)
            (viol_ex if any(a <= r < b for a, b in exempt) else viol).append(item)
    reo = []
    reo_viol = []
    for r, t in C:
        if t.startswith("avoid reopen"):
            n = nums(t)
            ore = (n[0], n[1])
            gone = [(n[k], n[k + 1]) for k in range(2, len(n) - 1, 2)]
            stand = [g for g in gone if any((s["x"], s["y"]) == g and lr.alive(s, r) and s["born"] < r for s in esp)]
            reo.append((r, ore, gone))
            if stand:
                reo_viol.append((r, ore, stand))
    placed = 0
    died_under = 0
    for e in ours.values():
        b = e["born"]
        for s in esp:
            if s["born"] < b and lr.alive(s, b) and max(abs(e["x"] - s["x"]), abs(e["y"] - s["y"])) <= 1:
                placed += 1
                if e["died"] is not None and (s["died"] is None or e["died"] <= s["died"]):
                    died_under += 1
                break
    return {"viol": viol, "viol_exempt": viol_ex, "reopen": reo, "reopen_viol": reo_viol,
            "close": len(events(L, "avoid close")), "reroute": len(events(L, "avoid reroute")),
            "replan": len(events(L, "avoid replan")), "gone_rep": len(events(L, "avoid spike gone")),
            "exempt_named": sum(1 for r, t in C if t.startswith("avoid exempt ore=")),
            "placed_in_reach": placed, "died_under": died_under}


def d_scene(G, L, us, them):
    c = G["cores"][us]
    esp = [e for e in G["ents"].values() if e["team"] == them and e["kind"] == "spike"]
    ours = [e for e in G["ents"].values() if e["team"] == us and e["kind"] in LINE]
    reports = {}
    for r, uid, ev in events(L, "ld duel3 report"):
        n = nums(ev.replace("duel3", "duel"))
        reports.setdefault((n[0], n[1]), []).append((r, (n[2], n[3]) if len(n) >= 4 else None))
    pl = events(L, "ld duel spike")
    seen = collections.Counter()
    out = []
    for r, uid, ev in pl:
        n = nums(ev)
        g = (n[0], n[1])
        t = (n[2], n[3])
        seen[t] += 1
        d3 = " d3" in ev
        if not d3:
            continue
        n_e = sum(1 for s in esp if lr.alive(s, r) and s["born"] < r and lr.cheb1((s["x"], s["y"]), g))
        same = sum(1 for s in esp if s["born"] == r and lr.cheb1((s["x"], s["y"]), g) and (s["x"], s["y"]) != t)
        rep = [x for x in reports.get(t, []) if x[0] <= r]
        via_ok = any(v is not None and any(o["x"] == v[0] and o["y"] == v[1] and o["born"] <= rr for o in ours)
                     for rr, v in rep)
        es = [s for s in esp if (s["x"], s["y"]) == t and lr.alive(s, r)]
        gone = None
        eh = None
        if es:
            s = es[0]
            gone = None if s["died"] is None else s["died"] - r
            eh = sum(1 for h in G["heals"] if h[2] == them and (h[3], h[4]) == t and r <= h[0] <= r + 14)
        out.append({"r": r, "ours": g, "enemy": t, "in_core_vis": core_vis(g, c), "n_e": n_e, "same_round": same,
                    "reported": bool(rep), "via_ok": via_ok, "gone": gone, "enemy_heals14": eh})
    again = sum(1 for t, k in seen.items() if k > 1)
    # opportunities (o1_count.py definition, the whole game)
    builders = [i for i, e in G["ents"].items() if e["team"] == us and e["kind"] == "builder_bot"]
    bps = {i: bpos_series(G, i) for i in builders}
    opp = 0
    out_sp = 0
    for s in esp:
        if core_vis((s["x"], s["y"]), c):
            continue
        s_end = s["died"] if s["died"] is not None else G["turns"]
        touch = False
        hit = False
        for o in ours:
            if max(abs(o["x"] - s["x"]), abs(o["y"] - s["y"])) > 1:
                continue
            lo = max(s["born"], o["born"])
            hi = min(s_end, o["died"] if o["died"] is not None else G["turns"])
            if lo >= hi:
                continue
            touch = True
            for q in range(lo, hi):
                if any((p[0] - s["x"]) ** 2 + (p[1] - s["y"]) ** 2 <= 20 for p in (bps[i].get(q) for i in builders)
                       if p is not None):
                    hit = True
                    break
            if hit:
                break
        out_sp += touch
        opp += hit
    clock_rel = sum(1 for r, uid, ev in events(L, "ld release") if "duel2 clock" in ev)
    return {"spikes": out, "again": again, "reports": sum(len(v) for v in reports.values()), "touch_out": out_sp,
            "opportunities": opp, "clock_releases": clock_rel}


def c_scene(G, C, us):
    hp = [G["hpcore"][r] for r in range(G["turns"])]
    lines = []
    for r, t in C:
        if t.startswith("clock ") or t.startswith("depart "):
            kv = dict(re.findall(r"(\w+)=([-\d.]+)", t))
            lines.append((r, t.split()[0] + (" " + t.split()[1] if t.startswith("clock") else ""), kv))
    holds = [x for x in lines if x[1] == "clock hold"]
    passes = {x[0]: x for x in lines if x[1] == "clock pass"}
    deps = [x for x in lines if x[1] == "depart"]
    viol_a = [d for d in deps if float(d[2]["rho"]) > 0 and d[0] in passes and
              float(passes[d[0]][2]["ours"]) >= float(passes[d[0]][2]["theirs"])]
    viol_b = [h for h in holds if float(h[2]["ours"]) < float(h[2]["theirs"])]
    agree = tot = 0
    for r, kind, kv in lines:
        if kind not in ("clock hold", "clock pass"):
            continue
        tot += 1
        seq = [hp[q] for q in range(max(0, r - 21), r)]
        rho = (seq[0] - seq[-1]) / float(len(seq) - 1) if len(seq) >= 2 and seq[0] > seq[-1] else 0.0
        agree += abs(rho - float(kv["rho"])) < 0.01
    keep = [(d[0], int(d[2]["squad"]), int(d[2]["cands"]), float(d[2]["rho"])) for d in deps if float(d[2]["rho"]) > 0]
    return {"holds": len(holds), "passes": len(passes), "departs": len(deps), "viol_a": viol_a, "viol_b": viol_b,
            "rho_agree": (agree, tot), "keep_departs": keep, "hold_rounds": [h[0] for h in holds]}


def k_scene(G, L, us, them):
    c = G["cores"][us]
    corners = {(c[0] - 1, c[1] - 1), (c[0] + 2, c[1] - 1), (c[0] - 1, c[1] + 2), (c[0] + 2, c[1] + 2)}
    esp = [e for e in G["ents"].values() if e["team"] == them and e["kind"] == "spike"]
    mysp = [e for e in G["ents"].values() if e["team"] == us and e["kind"] == "spike"]
    out = []
    for r, uid, ev in events(L, "ld duel spike"):
        if " corner" not in ev:
            continue
        n = nums(ev)
        g = (n[0], n[1])
        d2_before = any(lr.cheb_block((s["x"], s["y"]), c) == 2 and s["born"] < r and lr.alive(s, r) for s in esp)
        earlier = any((m["x"], m["y"]) == g and m["born"] < r for m in mysp)
        n_e = sum(1 for s in esp if lr.alive(s, r) and s["born"] < r and lr.cheb1((s["x"], s["y"]), g))
        out.append({"r": r, "at": g, "corner": g in corners, "d2_before": d2_before, "earlier_here": earlier, "n_e": n_e})
    return out


def r_scene(G, L, C, us, them):
    c = G["cores"][us]
    en = G["cores"][them]
    esp = [e for e in G["ents"].values() if e["team"] == them and e["kind"] == "spike"]
    eline = [e for e in G["ents"].values() if e["team"] == them and e["kind"] in LINE]
    out = {"name_viol": [], "name_viol_ext": [], "spike_viol": [], "two_named": 0, "renamed_no_reopen": 0, "names": 0,
           "spikes": 0, "keep_viol": []}
    named = None
    died_at = None
    reopen_rounds = [r for r, t in C if t.startswith("avoid reopen")]
    hp = G["hpcore"]
    for r, t in C:
        if t.startswith("raid name"):
            kv = dict(re.findall(r"(\w+)=([-\d.]+)", t))
            out["names"] += 1
            if named is not None:
                out["two_named"] += 1
            named = r
            if died_at is not None and not any(died_at <= q <= r for q in reopen_rounds):
                out["renamed_no_reopen"] += 1
            if int(kv["dry"]) < 12 or int(kv["stock"]) >= 60 or float(kv["rho"]) > 0 or int(kv["phase"]) != 0:
                out["name_viol"].append((r, kv))
            pl = G["play"][r - 1][us] if r >= 1 else G["play"][0][us]
            seq = [hp[q] for q in range(max(0, r - 21), r)]
            if pl["ammo"] // 2 + pl["voltium"] >= 60 or (len(seq) >= 2 and seq[0] > seq[-1]):
                out["name_viol_ext"].append((r, pl["ammo"] // 2 + pl["voltium"], seq[0] if seq else None,
                                             seq[-1] if seq else None))
        elif t.startswith("raid release"):
            named = None
        elif t.startswith("raid died"):
            named = None
            died_at = r
    bp = {}
    mine = {}
    for r, uid, ev in events(L, "raid spike"):
        n = nums(ev)
        g = (n[0], n[1])
        kv = dict(re.findall(r"(\w+)=([-\d.]+)", ev))
        out["spikes"] += 1
        why = []
        if lr.cheb_block(g, en) <= 1:
            why.append("4x4")
        # standing when our builder acted in round r (a removal later in the same round, e.g. by an earlier spike of ours,
        # still counts as standing at the build)
        nl = sum(1 for e in eline if e["born"] < r and (e["died"] is None or e["died"] >= r) and
                 lr.cheb1((e["x"], e["y"]), g))
        if nl < 2:
            why.append("lines %d" % nl)
        if uid in G["ents"]:
            if uid not in bp:
                bp[uid] = bpos_series(G, uid)
            P = bp[uid]
            for s in esp:
                if lr.alive(s, r) and s["born"] < r and lr.cheb1((s["x"], s["y"]), g):
                    if any(P.get(q) is not None and (P[q][0] - s["x"]) ** 2 + (P[q][1] - s["y"]) ** 2 <= 20
                           for q in range(max(s["born"], r - 60), r)):
                        why.append("covered by known %s" % ((s["x"], s["y"]),))
        if int(kv.get("ti", 0)) < int(kv.get("harv", 0)):
            why.append("ti %s < harv %s" % (kv.get("ti"), kv.get("harv")))
        mine[g] = r
        if why:
            out["spike_viol"].append((r, g, why))
    for hr, bid, team, tx, ty in G["heals"]:
        if team != us or (tx, ty) not in mine or hr < mine[(tx, ty)]:
            continue
        if bid not in bp and bid in G["ents"]:
            bp[bid] = bpos_series(G, bid)
        p = bp.get(bid, {}).get(hr - 1)
        n_e = sum(1 for s in esp if lr.alive(s, hr) and lr.cheb1((s["x"], s["y"]), (tx, ty)))
        inr = p is not None and any(lr.alive(s, hr) and max(abs(s["x"] - p[0]), abs(s["y"] - p[1])) <= 1 for s in esp)
        if inr or n_e >= 2:
            out["keep_viol"].append((hr, (tx, ty), "in reach" if inr else "n_e %d" % n_e))
    out["task_stops"] = len(events(L, "raid stop"))
    return out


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


def core_hp(G, us):
    cid = next(i for i, e in G["ents"].items() if e["kind"] == "core" and e["team"] == us)
    out = []
    h = 500
    ch = {}
    for r, d, after in G["hp"].get(cid, ()):
        ch[r] = after
    for r in range(G["turns"]):
        if r in ch:
            h = ch[r]
        out.append(h)
    return out


def main():
    rows = [json.loads(l) for f in sys.argv[1:] for l in open(f)]
    S = collections.Counter()
    maxus = 0
    T = collections.defaultdict(collections.Counter)
    lev = collections.defaultdict(collections.Counter)
    for row in rows:
        S["games"] += 1
        S["exit!=0"] += row["exit"] != 0
        S["caught"] += row["report"]["A"]["caught_errors"] + row["report"]["B"]["caught_errors"]
        S["tb"] += len(row.get("stderr_tb", []))
        rpd = row.get("replay", {})
        S["tle"] += sum((rpd.get("tle_turns") or {}).values())
        S["stdout_err"] += rpd.get("stdout_errors", 0)
        us = "A" if row["a"].startswith("bots/v13/") else "B"
        them = "B" if us == "A" else "A"
        ent = (row["a"] if us == "A" else row["b"]).split("/")[-1]
        opp = "/".join((row["b"] if us == "A" else row["a"]).split("/")[-2:])
        S["tle_v13"] += (rpd.get("tle_turns") or {}).get(us, 0)
        maxus = max(maxus, (rpd.get("max_exec_us") or {}).get(us, 0))
        rp = row.get("replay_path")
        if not rp or not os.path.exists(rp):
            S["no_replay"] += 1
            continue
        G = lr.read(rp)
        G["hpcore"] = core_hp(G, us)
        L = lr.read_log(rp + ".err")
        C = clog(rp + ".err")
        st = row.get("c3c6", {}).get(us, {})
        tag = "%s vs %s %s seat %s" % (ent, opp, row["map"], us)
        X = T[ent]
        X["games"] += 1
        a = a_scene(G, L, C, us, them)
        for k in ("close", "reroute", "replan", "gone_rep", "exempt_named", "placed_in_reach", "died_under"):
            X["a_" + k] += a[k]
        X["a_reopen"] += len(a["reopen"])
        X["A1_refuter"] += len(a["viol"])
        X["A1_exempt_period"] += len(a["viol_exempt"])
        X["A2_refuter"] += len(a["reopen_viol"])
        X["a_exempt_rounds(bot)"] += st.get("av_exempt_rounds", 0)
        if a["viol"]:
            print("A1 %s: %s%s" % (tag, a["viol"][:6], " ..." if len(a["viol"]) > 6 else ""))
        if a["viol_exempt"] and ent != "c_log_base.py":
            print("A1x %s (exempt period): %s" % (tag, a["viol_exempt"][:4]))
        if a["reopen_viol"]:
            print("A2 %s: %s" % (tag, a["reopen_viol"]))
        if a["reopen"] and ent != "c_log_base.py":
            print("A3 reopen %s: %s" % (tag, a["reopen"][:6]))
        d = d_scene(G, L, us, them)
        sp = d["spikes"]
        X["d_touch_out"] += d["touch_out"]
        X["d_opportunities"] += d["opportunities"]
        X["d_reports"] += d["reports"]
        X["d_spikes"] += len(sp)
        X["D_a_in_core_vision"] += sum(1 for x in sp if x["in_core_vis"])
        X["D_b_ne2"] += sum(1 for x in sp if x["n_e"] >= 2)
        X["d_same_round_enemy"] += sum(1 for x in sp if x["same_round"])
        X["D_c_again"] += d["again"]
        X["D_d_unreported_or_via"] += sum(1 for x in sp if not (x["reported"] and x["via_ok"]))
        X["d_clock_releases"] += d["clock_releases"]
        un = [x for x in sp if x["enemy_heals14"] == 0]
        X["d_unhealed"] += len(un)
        X["d_unhealed_gone14"] += sum(1 for x in un if x["gone"] is not None and x["gone"] <= 14)
        for x in sp:
            print("D3 %s: r%d ours %s enemy %s n_e %d core-vis %s reported %s via %s gone %s enemy heals(14) %s" % (
                tag, x["r"], x["ours"], x["enemy"], x["n_e"], x["in_core_vis"], x["reported"], x["via_ok"], x["gone"],
                x["enemy_heals14"]))
        if d["again"] and ent != "c_log_base.py":
            print("D3 AGAIN %s: %d targets" % (tag, d["again"]))
        c = c_scene(G, C, us)
        X["c_holds"] += c["holds"]
        X["c_departs"] += c["departs"]
        X["C_a_departed_inequality"] += len(c["viol_a"])
        X["C_b_held_without"] += len(c["viol_b"])
        X["c_rho_agree"] += c["rho_agree"][0]
        X["c_rho_lines"] += c["rho_agree"][1]
        X["c_keep_departs"] += len(c["keep_departs"])
        for k in ("clock_keep", "clock_shrunk", "clock_keep_wait", "clock_hold"):
            X["c_%s(bot)" % k] += st.get(k, 0)
        if c["holds"] or c["keep_departs"] or c["viol_a"] or c["viol_b"]:
            print("C %s: holds %d at %s, departs with rho>0 (r, squad, cands, rho) %s, refuters %s %s, rho agree %s, won %s" % (
                tag, c["holds"], c["hold_rounds"][:8], c["keep_departs"], c["viol_a"], c["viol_b"], c["rho_agree"],
                row["res"]["winner"] == us))
        if ent.startswith("c_log_raid"):
            rs = r_scene(G, L, C, us, them)
            X["r_trigger_rounds(bot)"] += st.get("raid_dry_rounds", 0)
            X["r_trigger_games"] += st.get("raid_dry_rounds", 0) > 0
            X["r_named_games"] += rs["names"] > 0
            X["r_spike_games"] += rs["spikes"] > 0
            X["r_names"] += rs["names"]
            X["r_spikes"] += rs["spikes"]
            X["r_task_stops"] += rs["task_stops"]
            X["r_died(bot)"] += st.get("raid_died", 0)
            X["r_end_nocand(bot)"] += st.get("raid_end_nocand", 0)
            X["r_ref_pay(bot)"] += st.get("raid_ref_pay", 0)
            X["R1_name_viol"] += len(rs["name_viol"])
            X["R1_name_viol_ext"] += len(rs["name_viol_ext"])
            X["R2_spike_viol"] += len(rs["spike_viol"])
            X["R3_two_named"] += rs["two_named"]
            X["R4_renamed_no_reopen"] += rs["renamed_no_reopen"]
            X["RK_keep_viol"] += len(rs["keep_viol"])
            X["rk_keep_rounds(bot)"] += st.get("raid_keep_rounds", 0)
            for kk in ("name_viol", "name_viol_ext", "spike_viol", "keep_viol"):
                if rs[kk]:
                    print("R %s %s: %s" % (kk, tag, rs[kk][:5]))
            if rs["names"] or st.get("raid_dry_rounds", 0):
                print("R %s: trigger rounds %d, names %d, spikes %d, task stops %d, won %s" % (
                    tag, st.get("raid_dry_rounds", 0), rs["names"], rs["spikes"], rs["task_stops"],
                    row["res"]["winner"] == us))
        k = k_scene(G, L, us, them)
        X["k_spikes"] += len(k)
        X["K_a_not_corner"] += sum(1 for x in k if not x["corner"])
        X["K_b_no_d2_before"] += sum(1 for x in k if not x["d2_before"])
        X["K_c_corner_again"] += sum(1 for x in k if x["earlier_here"])
        X["K_d_ne2"] += sum(1 for x in k if x["n_e"] >= 2)
        for x in k:
            print("K %s: %s" % (tag, x))
        if opp == "v4d/c_report.py":
            lev[ent]["games"] += 1
            lev[ent]["gunner_kills"] += l1(G, us, them)
            lev[ent]["won"] += row["res"]["winner"] == us
    print()
    print("safety: %s; max v13 unit-turn %d us (two games at a time)" % (dict(S), maxus))
    for ent in sorted(T):
        print("%s: %s" % (ent, ", ".join("%s %s" % kv for kv in sorted(T[ent].items()))))
    print("Leviathan guard stand-in (against bots/v4d, both seats, all scene maps):")
    for ent in sorted(lev):
        print("  %s: %s" % (ent, dict(lev[ent])))


if __name__ == "__main__":
    main()
