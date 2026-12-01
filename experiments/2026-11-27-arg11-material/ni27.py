"""(ㄴ) real-opponent server facts for M1 (docs/selection-argument-11.md 12.1, 12.2, 13.1, 13.4, 14) on the 35 PKG2 server games. Counted run = the
pkg2log record run's stderr (identical to the server game, run27 identity), truth = the SERVER replay (truth.py).
Per our titanium harvester that had a `ring start` on its ore: the assigned rings (a ring belongs to the harvester alive on the ore at its start, or
the next one born there after the previous one's death), the ring's end reason, "complete" = an assigned ring ended `done` (r_done; r_c = max(r_done,
the harvester's birth), r_c <= its death), whether it died to a spike (truth.py losstag rule, the deciding spike = the first enemy spike that fired at
its tile), and the branch of the deciding spike (13.4 order; see README 방법과 해석):
  e7  spike placed before the ring was done and within 2k + paused rounds of ring start; e7x = same but beyond that window (unexplained)
  e1  tile held our non-mine building at ring start, which later vanished; e10 our non-mine building placed after ring start (cover), then vanished
  e8a our ring mine was used (mine_triggered), the tile became a hole, a spike stood; e8b the mine was erased by an enemy builder attack (R-MIN-02) or
      an enemy spike hit (R-MIN-03), then a spike stood; e9 we destroyed our own mine (mine_yield), built something, that died, a spike stood;
      e12 we destroyed our own mine and built nothing there before the spike; e11 an enemy building covered the tile at r_done and vanished without
      damage (R-DES-01), a spike stood; e13 the tile was empty in truth at r_done though the ring said done (knowledge branch);
      rule_break a spike stood while our mine stood (probe 1 failure); unlisted_* anything else.
  not complete: e3 end `ti`; e4 pauses (defend/emergency) before the spike and the ring not done; fail/nostand = unexplained; task / spiked / h_lost =
      explained ends; open_at_death = no end line before the spike (late, e7 window or unexplained); also reported.
  python3 -I experiments/2026-11-27-arg11-material/ni27.py > ni27.md  (also ni27.json)"""
import json, os, sys
from collections import Counter, defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common27 as common  # noqa: E402
import lib27 as L  # noqa: E402

WORK = common.WORK27


def assign(G):
    """Return list of harvester instances with their rings: [{O, rec, rings:[...]}] for titanium ores that had a ring start."""
    T = G.T
    byO = defaultdict(list)
    for rg in G.rings:
        byO[rg["O"]].append(rg)
    out = []
    for O, rgs in byO.items():
        if T.env(*O) != "ore_titanium":
            continue
        hs = sorted(G.harvesters(O), key=lambda h: h[0])
        insts = [{"O": O, "rec": h, "rings": []} for h in hs]
        orphan = []
        for rg in sorted(rgs, key=lambda x: x["r0"]):
            tgt = None
            prev_rr = -1
            for it in insts:
                h = it["rec"]
                if rg["r0"] >= h[0] and (h[1] is None or rg["r0"] <= h[1]):
                    tgt = it
                    break
                if rg["r0"] < h[0] and rg["r0"] >= prev_rr:
                    tgt = it
                    break
                prev_rr = h[1] if h[1] is not None else 10 ** 9
            if tgt is None:
                orphan.append(rg)
            else:
                tgt["rings"].append(rg)
        for it in insts:
            it["orphan"] = False
        if orphan:
            out.append({"O": O, "rec": None, "rings": orphan, "orphan": True})
        out.extend(it for it in insts if it["rings"])
    return out


def hole_branch(G, it, sd, ring):
    """Branch of a spike death of a COMPLETE ring."""
    T = G.T
    S, rp = sd["S"], sd["r_place"]
    r_done = ring["end_r"]
    if rp < r_done:
        win = ring["r0"] + 2 * ring["k"] + ring.get("paused", 0)
        return ("e7" if rp <= win else "e7x"), {"r_place": rp, "r_done": r_done, "window_end": win}
    recs = sorted(T.blds.get(S, ()), key=lambda x: x[0])
    X = None
    for r0, rr, kind, team, i in recs:
        if r0 <= r_done and (rr is None or rr > r_done):
            X = (r0, rr, kind, team, i)
    if X is None:
        # our non-mine building that covered the tile during the ring and vanished before r_done (the ring's own `done` then saw a hole): e1 / e10
        cov = [x for x in recs if x[3] == G.us and x[2] != "mine" and x[1] is not None and ring["r0"] <= x[1] <= r_done and x[0] <= r_done]
        if cov:
            x = max(cov, key=lambda y: y[1])
            return ("e1" if x[0] <= ring["r0"] else "e10"), {"bld": list(x), "note": "covered at ring start / during the ring, vanished before r_done"}
        return "e13", {"note": "tile empty at r_done"}
    r0x, rrx, kx, tx, ix = X
    if kx == "mine" and tx == G.us:
        if rrx is None or rrx > rp:
            return "rule_break", {"mine": list(X)}
        mr = G.mine_removal(X, S)
        w = mr["why"]
        if w == "used":
            return "e8a", mr
        if w in ("enemy_attack", "enemy_spike"):
            return "e8b", mr
        if w == "ours":
            later = [x for x in recs if x[3] == G.us and x[2] != "mine" and mr["r"] <= x[0] <= rp]
            if later:
                return "e9", dict(mr, built=list(later[0]))
            return "e12", mr
        return "unlisted_mine_removal", mr
    if tx == G.us:
        if r0x <= ring["r0"]:
            return "e1", {"bld": list(X)}
        return "e10", {"bld": list(X)}
    # an enemy building covered it
    if rrx is not None and rrx <= rp:
        dmg = G.hp.get(ix, set())
        if rrx in dmg or rrx - 1 in dmg:
            return "unlisted_enemy_cover_killed", {"bld": list(X)}
        return "e11", {"bld": list(X)}
    return "rule_break", {"enemy_bld": list(X)}


def open_branch(G, it, sd, ring):
    """Branch of a spike death when the harvester's ring is not complete (last assigned ring `ring`, or None)."""
    S, rp = sd["S"], sd["r_place"]
    if ring is None:
        return "no_ring_before", {}
    if ring["r0"] > rp:
        return "spike_before_ring_start", {}
    why = ring["why"]
    pz = [p for p in ring["pause_rounds"] if p[0] <= rp]
    if why is None or ring["end_r"] is None or ring["end_r"] > rp or why == "spiked":
        win = ring["r0"] + 2 * ring["k"] + (ring["paused"] if ring.get("paused") is not None else len(ring["pause_rounds"]))
        if pz and any(w in ("defend", "emergency") for _, w in pz):
            return "e4_open", {"pauses": pz[:3]}
        return ("e7_open" if rp <= win else "e7x_open"), {"window_end": win}
    return {"ti": "e3", "fail": "fail_unexplained", "nostand": "nostand_unexplained", "task": "task_end", "spiked": "spiked_end",
            "h_lost": "h_lost_end", "dead": "dead_end"}.get(why, "unlisted_end_" + str(why)), {"why": why, "end_r": ring["end_r"]}


EXPL = {"e1", "e3", "e4_open", "e6", "e7", "e7_open", "e8a", "e8b", "e9", "e10", "e11", "task_end", "spiked_end", "h_lost_end", "dead_end"}


def analyse(g, G):
    T = G.T
    rows = []
    for it in assign(G):
        O = it["O"]
        rec = it["rec"]
        row = {"gid": g["gid"], "team": g["team"], "map": g["map"], "O": list(O), "orphan": it["orphan"],
               "rings": [{"r0": r["r0"], "end_r": r["end_r"], "why": r["why"], "k": r["k"], "h": r.get("h"), "paused": r.get("paused")} for r in it["rings"]]}
        if rec is None:
            row["note"] = "ring(s) with no harvester ever built after them (abandoned)"
            rows.append(row)
            continue
        row.update(r_h=rec[0], r_death=rec[1], hid=rec[4])
        done = [r for r in it["rings"] if r["why"] == "done"]
        r_c = None
        if done:
            d = min(done, key=lambda r: r["end_r"])
            r_c = max(d["end_r"], rec[0])
            if rec[1] is not None and r_c > rec[1]:
                r_c = None
        row["complete"] = r_c is not None
        row["r_c"] = r_c
        sd = G.spike_death(rec, O)
        row["spike_death"] = sd is not None
        row["death_other"] = rec[1] is not None and sd is None
        if rec[1] is not None and sd is None:
            row["death_cause"] = G.death_cause(rec, O)
        if sd is not None:
            row["S"] = list(sd["S"]); row["r_place"] = sd["r_place"]; row["r_shot"] = sd["r_shot"]
            ring_done = min(done, key=lambda r: r["end_r"]) if done else None
            if r_c is not None:
                b, info = hole_branch(G, it, sd, ring_done)
                row["complete_branch"] = b
                row["branch_info"] = info
            last = sorted(it["rings"], key=lambda r: r["r0"])
            prior = [r for r in last if r["r0"] <= sd["r_place"]]
            b2, info2 = open_branch(G, it, sd, prior[-1] if prior else None)
            row["last_ring_branch"] = b2
            row["last_ring_info"] = info2
            row["last_ring_end"] = prior[-1]["why"] if prior else None
        # facts of 13.1 (ii), complete rings only
        if r_c is not None:
            ring8 = L.ring8(O)
            kills = []
            for (x, y), recs in T.blds.items():
                if (x, y) in ring8:
                    for m in recs:
                        if m[2] == "mine" and m[3] == G.us:
                            for e in G.mine_trig.get(m[4], ()):
                                if T.bot_team.get(e[3]) == G.them and (rec[1] is None or e[0] <= rec[1] + 1):
                                    kills.append([e[0], [x, y]])
            row["ring_mine_kills"] = kills
            stood = []
            last = T.turns - 1
            hi = (rec[1] if rec[1] is not None else last)
            for r in range(r_c, hi + 1):
                for bi, p in G.enemy_bots(r).items():
                    c = L.cheb(p, O)
                    if 1 <= c <= 2:
                        alive = T.at(O[0], O[1], r + 9)
                        stood.append((r, bi, c, bool(r + 9 <= last and alive and alive[0] == "harvester" and alive[1] == G.us)))
            row["enemy_near_rounds"] = len(stood)
            ok2 = [s for s in stood if s[3]]
            row["stood_alive9_c2"] = len({s[1] for s in ok2}) if ok2 else 0           # builders (any ring-tile-neighbour = cheb <= 2 of H)
            row["stood_alive9_first"] = list(ok2[0]) if ok2 else None
            ok1 = [s for s in ok2 if s[2] == 1]
            row["stood_ring_tile_alive9"] = len(ok1)
            row["stood_ring_tile_first"] = list(ok1[0]) if ok1 else None
        rows.append(row)
    return rows


def main():
    print("$ python3 -I experiments/2026-11-27-arg11-material/ni27.py > experiments/2026-11-27-arg11-material/ni27.md\n")
    gs, _ = common.load27()
    allrows = []
    for g in gs:
        assert not g["holdout"] and g["map"] not in common.SEEN_FORBID
        G = L.Game(g, g["path"], os.path.join(WORK, g["gid"], "rec_pkg2log.err"))
        allrows.extend(analyse(g, G))
    json.dump(allrows, open(os.path.join(HERE, "ni27.json"), "w"), indent=0, default=list)
    teams = ["EMPEROR Tung", "Pantheon", "Torsko", "Cookie SE", "Erebus"]
    print("## per harvester (ring-having titanium harvesters; complete = a ring ended `done`)\n")
    print("| game | opponent | map | ore | born | death | rings (r0..end why) | complete r_c | spike death | S, placed | branch (complete) | branch (last ring) |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in allrows:
        rs = "; ".join("%d..%s %s" % (x["r0"], x["end_r"], x["why"]) for x in r["rings"])
        print("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (r["gid"][:8] + r["gid"][-2:], r["team"], r["map"], tuple(r["O"]),
              r.get("r_h"), r.get("r_death"), rs, r.get("r_c"), r.get("spike_death"), (tuple(r["S"]), r["r_place"]) if r.get("S") else "",
              r.get("complete_branch", ""), r.get("last_ring_branch", "")))
    C = defaultdict(Counter)
    for r in allrows:
        c = C[r["team"]]
        c["ring_harvesters_or_abandoned"] += 1
        if r["rec"] if False else r.get("hid") is None:
            c["abandoned_rings"] += 1
            continue
        c["ring_harvesters"] += 1
        if r["complete"]:
            c["complete"] += 1
            if r["spike_death"]:
                c["complete_spike_death"] += 1
                c["cb_" + r["complete_branch"]] += 1
                if r["complete_branch"] in ("e8b", "e11"):
                    c["e8b_plus_e11"] += 1
                if r["complete_branch"] not in EXPL and r["complete_branch"] != "e8a":
                    c["complete_unexplained"] += 1
            elif r["death_other"]:
                c["complete_death_other"] += 1
            else:
                c["complete_alive_at_end"] += 1
            if r.get("ring_mine_kills"):
                c["part_A_ringmine_killed_builder_H"] += 1
                c["ring_mine_kills_total"] += len(r["ring_mine_kills"])
            if r.get("stood_alive9_c2"):
                c["part_B_stood_cheb2_alive9_H"] += 1
            if r.get("stood_ring_tile_alive9"):
                c["part_B2_stood_ringtile_alive9_H"] += 1
        else:
            c["not_complete"] += 1
            if r["spike_death"]:
                c["notcomplete_spike_death"] += 1
                c["nb_" + r["last_ring_branch"]] += 1
        if r["spike_death"]:
            c["all_ring_spike_death"] += 1
            c["allb_" + (r["complete_branch"] if r["complete"] else r["last_ring_branch"])] += 1
    print("\n## per opponent\n")
    keys = sorted({k for c in C.values() for k in c})
    print("| quantity | " + " | ".join(teams) + " | all |")
    print("|---|" + "---|" * (len(teams) + 1))
    for k in keys:
        print("| %s | %s | %d |" % (k, " | ".join(str(C[t][k]) for t in teams), sum(C[t][k] for t in teams)))
    json.dump({t: dict(C[t]) for t in teams}, open(os.path.join(HERE, "ni27_counts.json"), "w"), indent=1)
    print("EXIT 0")


if __name__ == "__main__":
    main()
