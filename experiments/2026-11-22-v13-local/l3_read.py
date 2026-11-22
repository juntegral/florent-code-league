#!/usr/bin/env python3
"""Read the layer-3 branches (layer3.py rows; behaviour scenes only: argument 5 7, argument 6 7). Rules fixed before reading:
  prefix     the branch's first divergence from the server game must be until + 1 (the record replays exactly up to the
             branch round); otherwise the branch is "prefix broken" and set apart
  puppet     a branch whose opponent puppet failed more than 0.10 of its recorded actions after until is dropped
             (experiments/2026-11-20-replay-reading/report.md, the limit both arguments name); counts are printed for all
             branches and for the kept ones
  REACH      (FIRST) after until: A1 refuters (scene13.a_scene, plan builds only: the end-game tiebreak harvesters of
             r >= 990 are listed apart), duel3 refuters (scene13.d_scene), duel3 spikes and targets gone within 16 rounds;
             prediction (argument 5 7): A1 refuters 0; out-of-vision targets get a duel3 spike and are released by the
             14-round clock or are gone
  CLOCK      (FIRST + gate.clock) holds and passes (scene13.c_scene), the inequality refuters, departs with rho > 0;
             prediction: the won we-eat-rocks tjorn game (left at HP 500) still leaves; the Flotte games (HP 110, 290,
             352) do not leave while the inequality holds; the 5m r829 game is the end-game pump, listed apart
  RAID       (FIRST + raid.dry) per game: trigger rounds (core report line raid_dry_rounds), raider named, raid spikes;
             rule (argument 6 7): build-up only if in more than half of the games whose trigger stood a spike went up
  PROTECT    (FIRST + raid.dry) raider names before the first FIRE round of our store phase (rr.phases); prediction 0;
             a branch where the trigger stood although the record did not dry up is "cannot judge" and listed apart
  python3 -I l3_read.py l3_reach.jsonl l3_clock.jsonl l3_raid.jsonl l3_protect.jsonl > l3_read.txt"""
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-22-selection-5"))
import lr  # noqa: E402
import scene13  # noqa: E402
import scan5  # noqa: E402


def core_stats(err, team):
    """Sum over units of team of the stats in each unit's last V3 report line (as rungames.py c3c6; dead units' lines
    are the last they printed: lower bounds)."""
    last = {}
    for ln in open(err):
        if ln.startswith("V3 "):
            try:
                d = json.loads(ln[3:])
            except ValueError:
                continue
            if d.get("team") == team and d.get("stats"):
                last[d["id"]] = d["stats"]
    tot = collections.Counter()
    for st in last.values():
        for k, v in st.items():
            if isinstance(v, (int, float)):
                tot[k] += v
    return tot


def main():
    rows = [json.loads(l) for f in sys.argv[1:] for l in open(f)]
    by = collections.defaultdict(list)
    for r in rows:
        by[r["list"]].append(r)
    for lst in ("REACH", "CLOCK", "RAID", "PROTECT"):
        R = by.get(lst, [])
        if not R:
            continue
        print("== %s (%d branches)" % (lst, len(R)))
        agg = collections.Counter()
        for r in R:
            rp = r.get("replay_path")
            ok_prefix = r.get("fidelity_first_divergence") == r["until"] + 1
            rate = r["puppet_fail"] / float(max(1, r["puppet_acts_after"]))
            kept = ok_prefix and rate <= 0.10
            agg["branches"] += 1
            agg["prefix_ok"] += ok_prefix
            agg["kept(puppet fail <= 0.10)"] += kept
            agg["exit!=0"] += r["exit"] != 0
            agg["v3err"] += r.get("v3err", 0)
            agg["tb"] += r.get("tb", 0)
            us = r["us"]
            them = "B" if us == "A" else "A"
            G = lr.read(rp)
            G["hpcore"] = scene13.core_hp(G, us)
            L = [x for x in lr.read_log(rp + ".err") if x[0] > r["until"]]
            C = [x for x in scene13.clog(rp + ".err") if x[0] > r["until"]]
            tag = "%s %s %s until %d fid %s fail %.3f%s" % (r["gid"], r["map"], r["opp"], r["until"],
                                                            r.get("fidelity_first_divergence"), rate,
                                                            "" if kept else " DROPPED")
            if lst == "REACH":
                a = scene13.a_scene(G, L, C, us, them)
                viol = [v for v in a["viol"] if v[0] > r["until"]]
                plan = [v for v in viol if not (v[0] >= 990 and v[1] == "harvester")]
                d = scene13.d_scene(G, L, us, them)
                sp = [x for x in d["spikes"] if x["r"] > r["until"]]
                bad = [x for x in sp if x["in_core_vis"] or x["n_e"] >= 2 or not (x["reported"] and x["via_ok"])]
                gone16 = sum(1 for x in sp if x["gone"] is not None and x["gone"] <= 16)
                for k, v in (("A1_plan", len(plan)), ("A1_tiebreak", len(viol) - len(plan)), ("close", a["close"]),
                             ("reroute", a["reroute"]), ("reopen", len(a["reopen"])), ("A2", len(a["reopen_viol"])),
                             ("d3_spikes", len(sp)), ("d3_refuters", len(bad)), ("d3_again", d["again"]),
                             ("d3_gone16", gone16), ("d3_clock_releases", d["clock_releases"])):
                    agg[k] += v
                    if kept:
                        agg["kept_" + k] += v
                print("  %s: A1 plan %d (tiebreak %d) close %d reroute %d reopen %d A2 %d | duel3 spikes %d refuters %d "
                      "again %d gone<=16 %d clock releases %d | winner %s" % (
                          tag, len(plan), len(viol) - len(plan), a["close"], a["reroute"], len(a["reopen"]),
                          len(a["reopen_viol"]), len(sp), len(bad), d["again"], gone16, d["clock_releases"],
                          (r["res"] or {}).get("winner") == us))
                if plan:
                    print("    A1 %s" % plan[:5])
            elif lst == "CLOCK":
                c = scene13.c_scene(G, C, us)
                for k in ("holds", "passes", "departs"):
                    agg[k] += c[k]
                agg["viol_a"] += len(c["viol_a"])
                agg["viol_b"] += len(c["viol_b"])
                print("  %s: holds %d at %s passes %d departs %d keep-departs %s refuters %s %s rho agree %s | "
                      "core lived %s winner us %s" % (tag, c["holds"], c["hold_rounds"][:6], c["passes"], c["departs"],
                                                       c["keep_departs"], c["viol_a"], c["viol_b"], c["rho_agree"],
                                                       G["hpcore"][-1] > 0, (r["res"] or {}).get("winner") == us))
                for x in C:
                    if x[1].startswith(("clock", "depart")):
                        print("      r%d %s" % x)
            else:
                st = core_stats(rp + ".err", us)
                rs = scene13.r_scene(G, L, C, us, them)
                trig = st.get("raid_dry_rounds", 0)
                core = G["cores"][us]
                ph, layout, mode = scan5.rr.phases(rp, us, tuple(core))
                fire = next((q for q in range(len(ph)) if (ph[q] or 0) >= 3), None)
                names = [x[0] for x in C if x[1].startswith("raid name")]
                pre = [q for q in names if fire is None or q < fire]
                if lst == "RAID":
                    agg["trigger_games"] += trig > 0
                    agg["named_games"] += bool(names)
                    agg["spike_games"] += rs["spikes"] > 0
                    agg["spike_games_of_trigger"] += trig > 0 and rs["spikes"] > 0
                    if kept:
                        agg["kept_trigger_games"] += trig > 0
                        agg["kept_spike_games_of_trigger"] += trig > 0 and rs["spikes"] > 0
                    for k in ("name_viol", "name_viol_ext", "spike_viol", "keep_viol"):
                        agg["R_" + k] += len(rs[k])
                    agg["R_two_named"] += rs["two_named"]
                    agg["R_renamed_no_reopen"] += rs["renamed_no_reopen"]
                    print("  %s: trigger rounds %d named %d spikes %d ref_pay %d died %d task stops %d end_nocand %d "
                          "refuters %s | winner us %s" % (
                              tag, trig, len(names), rs["spikes"], st.get("raid_ref_pay", 0),
                              st.get("raid_died", 0), rs["task_stops"], st.get("raid_end_nocand", 0),
                              [(k, rs[k][:2]) for k in ("name_viol", "name_viol_ext", "spike_viol") if rs[k]],
                              (r["res"] or {}).get("winner") == us))
                else:
                    agg["games_with_raider_before_fire"] += bool(pre)
                    agg["trigger_games"] += trig > 0
                    print("  %s: fire %s trigger rounds %d raider names %s (before FIRE %d) | winner us %s" % (
                        tag, fire, trig, names, len(pre), (r["res"] or {}).get("winner") == us))
        print("  totals: %s" % ", ".join("%s %s" % kv for kv in sorted(agg.items())))
        if lst == "RAID":
            t = agg["trigger_games"]
            s = agg["spike_games_of_trigger"]
            print("  rule (argument 6 7): spike in more than half of the trigger games: %d of %d -> %s" % (
                s, t, "MET" if t and s * 2 > t else "NOT MET"))
            tk = agg["kept_trigger_games"]
            sk = agg["kept_spike_games_of_trigger"]
            print("  the same on the kept branches only: %d of %d -> %s" % (sk, tk, "MET" if tk and sk * 2 > tk else
                                                                             "NOT MET (or none kept)"))
    print("EXIT lines: none")


if __name__ == "__main__":
    main()
