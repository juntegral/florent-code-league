"""Items 2 and 3 of the arg11 material (docs/selection-argument-11.md 7.1, 12.4, 13.4, 13.6; docs/build-pkg2-2026-11-26.md 3): on the 35 PKG2 server games
(counted run = pkg2log record run stderr, identical to the server game; truth = the SERVER replay): ring starts and ends, games with a ring start, mines laid,
job rounds, pauses, wobble, abandoned `ring_early` rings (B7), misfires m1 m2 (builder sight / knowledge branch) m3 m4 e12 (build-blocked counts), rekill open /
skip lines and n1 n2 n3. The misfire definitions are those of experiments/2026-11-26-build-pkg2/count.py (same code path, per game here).
  python3 -I experiments/2026-11-27-arg11-material/count27.py > count27.md  (also count27.json)"""
import json, os, re, sys
from collections import Counter, defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common27 as common  # noqa: E402
import lib27 as L  # noqa: E402
import ni27  # noqa: E402

WORK = common.WORK27
TEAMS = ["EMPEROR Tung", "Pantheon", "Torsko", "Cookie SE", "Erebus"]


def replan_buildfail(err):
    replan7, bf = 0, []
    for l in err.splitlines():
        if l.startswith("V3LOG"):
            for mm in re.finditer(r"replan #\d+ ore=\(\d+,\d+\) tile k=7 e=(\d) job=(\w)", l):
                e, j = int(mm.group(1)), mm.group(2)
                if not (e in (2, 5) or (j == "c" and e in (3, 4)) or (j == "h" and e in (1, 2, 5))):
                    replan7 += 1
            if re.search(r"buildfail \(.(\w).?, (\d+)", l):
                bf.append(l)
    return replan7, bf


def game_counts(g):
    G = L.Game(g, g["path"], os.path.join(WORK, g["gid"], "rec_pkg2log.err"))
    T, us, them = G.T, G.us, G.them
    err = open(os.path.join(WORK, g["gid"], "rec_pkg2log.err"), errors="replace").read()
    c = Counter()
    det = defaultdict(list)
    starts = [d for d in G.L if d["what"] == "ring start"]
    c["ring_starts"] = len(starts)
    c["ring_starts_k0"] = sum(1 for d in starts if d["kv"].get("k") == "0")
    c["ring_starts_k1plus"] = c["ring_starts"] - c["ring_starts_k0"]
    for rg in G.rings:
        if T.env(*rg["O"]) != "ore_titanium":
            c["m4"] += 1
            det["m4"].append((rg["r0"], rg["O"]))
        c["end_" + str(rg["why"] if rg["end_r"] is not None else "open")] += 1
        if rg["end_r"] is None:
            gone = G.T.bot_gone.get(rg["u"])
            c["open_dead" if gone is not None and gone < T.turns - 1 else "open_game_end"] += 1
        if rg["end_r"] is not None and rg.get("h") == 0 and rg.get("early", 0) > 0:
            c["ring_early_abandoned_end_" + rg["why"]] += 1
            c["ring_early_abandoned"] += 1
        if rg["why"] == "done" and rg.get("early", 0) > 0 and rg.get("h") == 0:
            pass
    c["mines_laid"] = sum(1 for d in G.L if d["what"] == "ring mine")
    c["mines_early"] = sum(1 for d in G.L if d["what"] == "ring mine" and d["kv"].get("early") == "1")
    c["job_rounds"] = sum(1 for d in G.L if d["what"] == "ring job")
    for d in G.L:
        if d["what"] == "ring job":
            c["job_" + str(d["kv"].get("kind"))] += 1
        elif d["what"] == "ring pause":
            c["pause_rounds"] += 1
            c["pause_" + str(d["kv"].get("why"))] += 1
        elif d["what"] in ("mine_yield", "mine yield"):
            c["mine_yield"] += 1
        elif d["what"] == "rekill skip":
            c["rekill_skip_" + str(d["kv"].get("why"))] += 1
    c["gun_blocked"] = G.gun
    c["v3err"] = G.v3err
    c["report_errors"] = G.rep_err
    # wobble
    so = Counter(rg["O"] for rg in G.rings)
    c["ores_with_2plus_starts"] = sum(1 for v in so.values() if v > 1)
    insts = ni27.assign(G)
    c["harvester_with_2plus_ring_starts"] = sum(1 for it in insts if it["rec"] is not None and len(it["rings"]) >= 2)
    c["harvester_with_2plus_ring_starts_k1plus"] = sum(1 for it in insts if it["rec"] is not None and sum(1 for r in it["rings"] if r["k"] >= 1) >= 2)
    # m1, m2, e12
    mine_lines = {(d["r"], tuple(int(a) for a in d["kv"]["at"].split(","))): d for d in G.L if d["what"] == "ring mine"}
    ring_by_u = defaultdict(list)
    for rg in G.rings:
        ring_by_u[rg["u"]].append((rg["r0"], rg["end_r"], rg["O"]))
    for (x, y), recs in T.blds.items():
        for r0, rr, kind, team, i in recs:
            if kind != "mine" or team != us:
                continue
            d = mine_lines.get((r0, (x, y)))
            if d is None:
                c["m1"] += 1; det["m1"].append((r0, (x, y), "no line")); continue
            O = d["xy"]
            if max(abs(O[0] - x), abs(O[1] - y)) != 1 or T.env(*O) != "ore_titanium" or \
                    not any((a is None or a <= r0) and (e is None or e >= r0) and o == O for a, e, o in ring_by_u[d["u"]]):
                c["m1"] += 1; det["m1"].append((r0, (x, y), "ring %s" % (O,)))
            hs = [h for h in T.blds.get(O, ()) if h[2] == "harvester" and h[3] == us and h[0] < r0]
            if d["kv"].get("early") != "1" or hs:
                alive = T.at(O[0], O[1], r0 - 1)
                if hs and not (alive and alive[0] == "harvester" and alive[1] == us):
                    p = T.bot_at(d["u"], r0 - 1)
                    if p is not None and (p[0] - O[0]) ** 2 + (p[1] - O[1]) ** 2 <= 20:
                        c["m2_sight"] += 1; det["m2_sight"].append((r0, (x, y), O))
                        if d["kv"].get("early") == "1":
                            fol = any(h[2] == "harvester" and h[3] == us and r0 <= h[0] <= r0 + 40 for h in T.blds.get(O, ()))
                            c["m2_sight_early_h0_followed_by_harvester_40"] += 1 if fol else 0
                            c["m2_sight_early_h0_abandoned_40"] += 0 if fol else 1
                        else:
                            c["m2_sight_not_early"] += 1
                    else:
                        c["m2_knowledge_branch"] += 1; det["m2_knowledge_branch"].append((r0, (x, y), O))
    for d in G.L:
        if d["what"] in ("mine_yield", "mine yield"):
            b = T.at(d["xy"][0], d["xy"][1], d["r"])
            if not b or b[1] != us:
                c["e12_yield_unbuilt"] += 1; det["e12_yield_unbuilt"].append((d["r"], d["xy"]))
    r7, bf = replan_buildfail(err)
    c["m3_replan_k7"] = r7
    for l in bf:
        mm = re.search(r"buildfail \('(\w)', (\d+)", l)
        if mm:
            i = int(mm.group(2)); xx, yy = i % T.W, i // T.W
            rr = int(re.search(r"r=(\d+)", l).group(1))
            b = T.at(xx, yy, rr - 1)
            if b and b[0] == "mine" and b[1] == us:
                c["m3_buildfail_own_mine"] += 1; det["m3_buildfail_own_mine"].append((rr, (xx, yy)))
    # M2
    opens = [d for d in G.L if d["what"] == "rekill open"]
    c["rekill_open"] = len(opens)
    last_open = {}
    for d in opens:
        x, y = d["xy"]; r = d["r"]
        sp = [bool(T.spikes_near(x, y, q, them)) for q in (r - 1, r)]
        bs = []
        for q in (r - 1, r):
            b = T.at(x, y, q)
            bs.append(bool(b and ((b[0] == "harvester" and b[1] == us) or b[1] == them)))
        if all(sp): c["n1_strict"] += 1; det["n1_strict"].append((r, (x, y)))
        if any(sp): c["n1_loose"] += 1
        if all(bs): c["n2_strict"] += 1; det["n2_strict"].append((r, (x, y)))
        if any(bs): c["n2_loose"] += 1
        if (x, y) in last_open:
            r1 = last_open[(x, y)]
            if not any(h[2] == "harvester" and h[3] == us and r1 <= h[0] <= r for h in T.blds.get((x, y), ())):
                c["n3"] += 1; det["n3"].append((r1, r, (x, y)))
        last_open[(x, y)] = r
    return c, det, [d for d in opens]


def main():
    print("$ python3 -I experiments/2026-11-27-arg11-material/count27.py > experiments/2026-11-27-arg11-material/count27.md\n")
    gs, _ = common.load27()
    per, dets, opens_all = {}, {}, {}
    for g in gs:
        assert not g["holdout"] and g["map"] not in common.SEEN_FORBID
        c, det, opens = game_counts(g)
        per[g["gid"]] = c; dets[g["gid"]] = det; opens_all[g["gid"]] = [(d["r"], d["xy"], d["kv"]) for d in opens]
    T_ = {t: Counter() for t in TEAMS}
    games_with = {t: Counter() for t in TEAMS}
    for g in gs:
        c = per[g["gid"]]
        for k, v in c.items():
            T_[g["team"]][k] += v
        games_with[g["team"]]["games"] += 1
        if c["ring_starts"]:
            games_with[g["team"]]["with_ring_start"] += 1
        if c["ring_starts_k1plus"]:
            games_with[g["team"]]["with_ring_start_k1plus"] += 1
        if c["mines_laid"]:
            games_with[g["team"]]["with_mine_laid"] += 1
        if c["rekill_open"]:
            games_with[g["team"]]["with_rekill_open"] += 1
        if c["harvester_with_2plus_ring_starts"]:
            games_with[g["team"]]["with_wobble_harvester"] += 1
        if c["ring_early_abandoned"]:
            games_with[g["team"]]["with_ring_early_abandoned"] += 1
    keys = sorted({k for t in T_.values() for k in t})
    print("## games (7 per opponent; oresund is an economy map: no ring)\n")
    gk = ["games", "with_ring_start", "with_ring_start_k1plus", "with_mine_laid", "with_rekill_open", "with_wobble_harvester", "with_ring_early_abandoned"]
    print("| quantity | " + " | ".join(TEAMS) + " | all |")
    print("|---|" + "---|" * (len(TEAMS) + 1))
    for k in gk:
        print("| %s | %s | %d |" % (k, " | ".join(str(games_with[t][k]) for t in TEAMS), sum(games_with[t][k] for t in TEAMS)))
    print("\n## counts (sums over the games)\n")
    print("| quantity | " + " | ".join(TEAMS) + " | all |")
    print("|---|" + "---|" * (len(TEAMS) + 1))
    for k in keys:
        print("| %s | %s | %d |" % (k, " | ".join(str(T_[t][k]) for t in TEAMS), sum(T_[t][k] for t in TEAMS)))
    print("\n## misfire detail (each should be empty)\n")
    for k in ("m1", "m2_sight", "m2_knowledge_branch", "m3_replan_k7", "m3_buildfail_own_mine", "e12_yield_unbuilt", "m4", "n1_strict", "n1_loose", "n2_strict", "n2_loose", "n3"):
        lst = [(gid[:8] + gid[-2:], d[k]) for gid, d in dets.items() if d.get(k)]
        print("- %s: %d %s" % (k, sum(per[g][k] for g in per), lst[:8]))
    print("\n## per game\n")
    print("| game | opponent | map | starts (k=0) | ends | mines (early) | job rounds | pause rounds | yield | rekill open | skip | early abandoned | wobble harvesters |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for g in gs:
        c = per[g["gid"]]
        ends = {k[4:]: v for k, v in c.items() if k.startswith("end_")}
        print("| %s | %s | %s | %d (%d) | %s | %d (%d) | %d | %d | %d | %d | %s | %d | %d |" % (g["gid"][:8] + g["gid"][-2:], g["team"], g["map"], c["ring_starts"], c["ring_starts_k0"],
              ends, c["mines_laid"], c["mines_early"], c["job_rounds"], c["pause_rounds"], c["mine_yield"], c["rekill_open"],
              {k[12:]: v for k, v in c.items() if k.startswith("rekill_skip_")}, c["ring_early_abandoned"], c["harvester_with_2plus_ring_starts"]))
    json.dump({"per_game": {gid: dict(c) for gid, c in per.items()}, "per_opponent": {t: dict(T_[t]) for t in TEAMS}, "games_with": {t: dict(games_with[t]) for t in TEAMS},
               "rekill_opens": opens_all}, open(os.path.join(HERE, "count27.json"), "w"), indent=0, default=list)
    print("EXIT 0")


if __name__ == "__main__":
    main()
