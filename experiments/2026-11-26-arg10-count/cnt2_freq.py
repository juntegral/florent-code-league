"""Count 2 (selection-argument-10 stage 2): firing frequency of each candidate part against the five strong opponents of the
v20 holdn window (35 server games, server replays; the task_drop lines come from the build-stateslot reruns, which are the
server games: c10.task_drops asserts it).
 (a) harvester-only / plan_far harvesters left unconnected: task_drop lines h=1 conn=0 with why finish_done:claim_only or
     finish_blocked:plan_far; per game and opponent; and for each, the first round (checked every 5 rounds from the drop
     while it stands unconnected) at which a chain within plan()'s limit exists in the replay's truth (c10.chain_len,
     limit 12 on the enemy's side of the map, 40 else; Voltium the same, since plan() takes min(40, volt.max_chain 60) before the
     far rule) = the round a commitment that re-plans could act.
 (b) cut episodes: a harvester of mine that reached the core at turn r-1 and stands at r without reaching it (graphfeat flow
     graph, every turn). Events per game; episode = the turns with >= 1 cut, events of one turn together. Fate within 40
     turns: reconnected (same harvester), died unconnected, still cut.
 (c) the base re-link path's firings in these games: `ld reopen` events (dec_line.reopen_check) and `ld take` events
     (dec_line.builder_respond) in the debug.log stderr of the reruns (V3LOG lines). R3 is off in base26, so R3 collisions
     are counted in cnt3_r3.py on the RELAY20 window.
 (d) assignment switches: task_drop pick_board_gone / pick_board_other lines (the board no longer gives me the ore / gives
     me another), with the work already done on the dropped task (jobs - left) and a harvester standing (h).
  python3 -I experiments/2026-11-26-arg10-count/cnt2_freq.py > experiments/2026-11-26-arg10-count/cnt2_freq_log.txt"""
import collections, json, os, re, sys
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import c10  # noqa: E402
G = c10.G
LEFT = ("finish_done:claim_only", "finish_blocked:plan_far")


def work(g):
    seat, en = g["seat"], c10.other(g["seat"])
    tds = c10.task_drops(g["gid"])
    left = [dict(d) for d in tds if d["why"] in LEFT and d["h"] == "1" and d["conn"] == "0"]
    for d in left:
        d.update(x=int(d["x"]), y=int(d["y"]), r=int(d["r"]), hid=None, opp_round=None, opp_len=None, end=None)
    prev = {}
    cuts = []
    open_cuts = []
    for st in G.iter_states(g["path"]):
        r = st.r
        conn, gr = c10.connected_ids(st, seat)
        hv = c10.harvester_ids(st, seat)
        for h, p in hv.items():
            if h in prev and h not in conn:
                cuts.append({"r": r, "h": h, "tile": p, "fate": None})
                open_cuts.append(cuts[-1])
        for c in open_cuts:
            if c["fate"] is not None:
                continue
            if c["h"] in conn and r > c["r"]:
                c["fate"] = "reconnected"; c["fate_r"] = r
            elif c["h"] not in hv:
                c["fate"] = "died"; c["fate_r"] = r
            elif r - c["r"] >= 40:
                c["fate"] = "still_cut"; c["fate_r"] = r
        open_cuts = [c for c in open_cuts if c["fate"] is None]
        prev = conn
        for d in left:
            if d["end"] is not None:
                continue
            p = (d["x"], d["y"])
            b = st.bld.get(p)
            if d["hid"] is None:
                if abs(r - d["r"]) <= 1 and b is not None and b["kind"] == "harvester" and b["team"] == seat:
                    d["hid"] = b["id"]
                    d["env"] = st.env(*p)
                elif r > d["r"] + 1:
                    d["end"] = "no_match"
                continue
            if b is None or b["id"] != d["hid"]:
                d["end"] = "died"; d["end_r"] = r
                continue
            if b["id"] in conn:
                d["end"] = "connected"; d["end_r"] = r
                continue
            if d["opp_round"] is None and (r - d["r"]) % 5 == 0:
                du, de = c10.core_dist(st, seat, *p), c10.core_dist(st, en, *p)
                if du is None or de is None:      # a core is gone (the game's last turns)
                    continue
                lim = c10.LIM_FAR if du > de else c10.LIM_NEAR     # Voltium: min(40, volt.max_chain 60) = 40, then far 12 (plan)
                L = c10.chain_len(st, seat, p)
                if L is not None and L <= lim:
                    d["opp_round"] = r; d["opp_len"] = L; d["opp_lim"] = lim
        last = r
    for c in open_cuts:
        if c["fate"] is None:
            c["fate"] = "game_end"
    for d in left:
        if d["end"] is None:
            d["end"] = "game_end"
    # (c) the base re-link path in the debug.log stderr
    err = os.path.join(c10.SS, g["gid"], "tasklog.err")
    ld = collections.Counter()
    for line in open(err):
        if line.startswith("V3LOG"):
            for k in ("ld reopen", "ld take", "ld release", "ld hold", "ld rebuild"):
                ld[k] += line.count(k)
    sw = [d for d in tds if d["why"] in ("pick_board_gone", "pick_board_other")]
    return {"gid": g["gid"], "team": g["team"], "map": g["map"], "seat": seat, "rounds": last, "left": left, "cuts": cuts,
            "ld": dict(ld), "switch": sw}


def main():
    gs = c10.holdn()
    with Pool(4) as pool:
        res = pool.map(work, gs)
    json.dump(res, open(os.path.join(HERE, "cnt2_rows.json"), "w"), default=list)
    print("cmd: python3 -I experiments/2026-11-26-arg10-count/cnt2_freq.py\n\ngames: %d (opponents %s)\n" % (
        len(res), sorted(set(x["team"] for x in res))))
    # (a)
    print("## (a) harvester-only / plan_far harvesters left unconnected (task_drop h=1 conn=0)\n")
    print("| opp | map | claim_only | plan_far | re-plan opportunity (chain within limit later, truth) | ends |")
    print("|---|---|---|---|---|---|")
    tot = collections.Counter()
    games_with = collections.Counter()
    opp_with = collections.defaultdict(set)
    opps = []
    for x in sorted(res, key=lambda x: (x["team"], x["map"])):
        co = [d for d in x["left"] if d["why"] == LEFT[0]]
        pf = [d for d in x["left"] if d["why"] == LEFT[1]]
        op = [d for d in x["left"] if d["opp_round"] is not None]
        opps += [dict(d, team=x["team"], map=x["map"]) for d in op]
        if x["left"]:
            print("| %s | %s | %d | %d | %d %s | %s |" % (x["team"], x["map"], len(co), len(pf), len(op),
                  ["%s r%d->r%d len %d/%d" % (d["why"].split(":")[1], d["r"], d["opp_round"], d["opp_len"], d["opp_lim"]) for d in op],
                  dict(collections.Counter(d["end"] for d in x["left"]))))
        for kind, ds in (("claim_only", co), ("plan_far", pf), ("any", x["left"]), ("opportunity", op)):
            tot[kind] += len(ds)
            if ds:
                games_with[kind] += 1
                opp_with[kind].add(x["team"])
            if x["map"] != "dovre":
                tot[kind + "_exdovre"] += len(ds)
                if ds:
                    games_with[kind + "_exdovre"] += 1
                    opp_with[kind + "_exdovre"].add(x["team"])
    print("\n| kind | lines | games with >= 1 / 35 | opponents |\n|---|---|---|---|")
    for k in ("claim_only", "plan_far", "any", "opportunity", "claim_only_exdovre", "plan_far_exdovre", "any_exdovre", "opportunity_exdovre"):
        print("| %s | %d | %d | %d |" % (k, tot[k], games_with[k], len(opp_with[k])))
    print("\nre-plan opportunities (rounds from drop to the first chain within the limit):",
          sorted(d["opp_round"] - d["r"] for d in opps))
    # (b)
    print("\n## (b) cut episodes on our lines (a harvester that reached the core at r-1 stands unconnected at r)\n")
    print("| opp | cut events | episodes (turns) | events r<=150 | events r<=300 | fate in 40: reconnected / died / still cut / end |")
    print("|---|---|---|---|---|---|")
    per_opp = collections.defaultdict(lambda: collections.Counter())
    for x in res:
        c = per_opp[x["team"]]
        c["games"] += 1
        c["events"] += len(x["cuts"])
        c["episodes"] += len(set(y["r"] for y in x["cuts"]))
        c["e150"] += sum(1 for y in x["cuts"] if y["r"] <= 150)
        c["e300"] += sum(1 for y in x["cuts"] if y["r"] <= 300)
        c["g_with"] += 1 if x["cuts"] else 0
        c["g_with150"] += 1 if any(y["r"] <= 150 for y in x["cuts"]) else 0
        for y in x["cuts"]:
            c["f_" + y["fate"]] += 1
    T = collections.Counter()
    for t in sorted(per_opp):
        c = per_opp[t]
        T.update(c)
        print("| %s | %d | %d | %d | %d | %d / %d / %d / %d |" % (t, c["events"], c["episodes"], c["e150"], c["e300"], c["f_reconnected"],
              c["f_died"], c["f_still_cut"], c["f_game_end"]))
    print("| total | %d | %d | %d | %d | %d / %d / %d / %d |" % (T["events"], T["episodes"], T["e150"], T["e300"], T["f_reconnected"],
          T["f_died"], T["f_still_cut"], T["f_game_end"]))
    print("\ngames with >= 1 cut event: %d / 35; with one at r<=150: %d / 35; episodes per game: %.2f; events per game: %.2f" % (
        T["g_with"], T["g_with150"], T["episodes"] / 35.0, T["events"] / 35.0))
    # (c)
    print("\n## (c) base re-link path (debug.log V3LOG events of the reruns)\n")
    L = collections.Counter()
    gw = collections.Counter()
    for x in res:
        L.update(x["ld"])
        for k, v in x["ld"].items():
            if v:
                gw[k] += 1
    print("| event | count | games with >= 1 |\n|---|---|---|")
    for k in ("ld reopen", "ld take", "ld release", "ld hold", "ld rebuild"):
        print("| %s | %d | %d |" % (k, L[k], gw[k]))
    # (d)
    print("\n## (d) assignment switches (task_drop pick_board_gone / pick_board_other)\n")
    sw = [dict(d, team=x["team"], map=x["map"]) for x in res for d in x["switch"]]
    print("lines: %d, games: %d, opponents: %d" % (len(sw), len({(d["team"], d["map"]) for d in sw}), len({d["team"] for d in sw})))
    print("| opp | map | r | why | h | jobs | left | work done (jobs-left) |\n|---|---|---|---|---|---|---|---|")
    for d in sorted(sw, key=lambda d: (d["team"], d["map"], int(d["r"]))):
        done = "-" if d["jobs"] == "-" else int(d["jobs"]) - int(d["left"])
        print("| %s | %s | %s | %s | %s | %s | %s | %s |" % (d["team"], d["map"], d["r"], d["why"], d["h"], d["jobs"], d["left"], done))
    nd = [d for d in sw if d["jobs"] != "-" and int(d["jobs"]) - int(d["left"]) > 0]
    print("\nswitches that drop work already done (jobs - left > 0): %d (games %d, opponents %d)" % (
        len(nd), len({(d["team"], d["map"]) for d in nd}), len({d["team"] for d in nd})))


if __name__ == "__main__":
    main()
