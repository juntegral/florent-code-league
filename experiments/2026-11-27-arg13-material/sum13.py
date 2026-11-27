"""Tables of the arg13 material (items 2, 3 (ㄴ), 5, 6, 7) from game13_rows.json, cf13_rows.json, pre13_rows.json, lever13.json: counts and the rules' conditions
as the argument wrote them (docs/selection-argument-13.md 7 as amended by 12, 13, 14), no verdict. Games per opponent: 12 non-oresund (+ 2 oresund) of the
70 PKG4 server games (two tickets per opponent).
  python3 -I experiments/2026-11-27-arg13-material/sum13.py > experiments/2026-11-27-arg13-material/tables13.md"""
import json, os, sys
from collections import Counter, defaultdict
from math import comb
HERE = os.path.dirname(os.path.abspath(__file__))
OPP = ["EMPEROR", "Pantheon", "Torsko", "Cookie", "Erebus"]
BRIEF = os.environ.get("SUM13_BRIEF") == "1"      # README: aggregate tables only; tables13.md keeps the per-game and per-scene lines


def dprint(*a, **k):
    if not BRIEF:
        print(*a, **k)


def table(header, rows):
    out = ["| " + " | ".join(str(h) for h in header) + " |", "|" + "---|" * len(header)]
    for r in rows:
        out.append("| " + " | ".join(str(c) for c in r) + " |")
    return "\n".join(out)


def med(xs):
    xs = sorted(xs)
    n = len(xs)
    if not n:
        return None
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2.0


def tail(n, p, k):
    """P(X >= k), X ~ Bin(n, p)."""
    return sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1))


def load(name):
    p = os.path.join(HERE, name)
    return json.load(open(p)) if os.path.isfile(p) else None


def per_opp(rows, f, opps=OPP):
    out = {}
    for o in opps:
        out[o] = f([r for r in rows if r["opp"] == o])
    out["all"] = f(rows)
    return out


def row(label, d, opps=OPP):
    return [label] + [d[o] for o in opps] + [d["all"]]


HDR = ["item"] + OPP + ["all"]
G = load("game13_rows.json")
if G:
    NON = [r for r in G if r["map"] != "oresund"]
    ORE = [r for r in G if r["map"] == "oresund"]
    print("$ python3 -I experiments/2026-11-27-arg13-material/sum13.py > experiments/2026-11-27-arg13-material/tables13.md\n")
    print("## T2a. Fired correctly: the bands (non-oresund games: %d; oresund games %d)\n" % (len(NON), len(ORE)))
    ex = [r for r in NON if not r["id_ok"]]
    print("games whose local re-run is not identical to the server game (DL lines not used for them): %d %s\n" % (len(ex), [r["gid"][:8] + r["gid"][-2:] for r in ex]))
    rows = []
    rows.append(row("games (non-oresund)", per_opp(NON, len)))
    rows.append(row("K1: games with a `cover mine` <= r150 (band >= 49 of 60)", per_opp(NON, lambda x: sum(1 for r in x if r["k1_mine150"]))))
    rows.append(row("K1: mines laid (all rounds)", per_opp(NON, lambda x: sum(len(r["k1_mines"]) for r in x))))
    rows.append(row("K1: mines <= r150", per_opp(NON, lambda x: sum(1 for r in x for m in r["k1_mines"] if m[0] <= 150))))
    rows.append(row("K1: first mine round (median)", per_opp(NON, lambda x: med([r["k1_first_r"] for r in x if r["k1_first_r"] is not None]))))
    rows.append(row("K1: mine Ti engine price sum / game (median, <= r300)", per_opp(NON, lambda x: med([sum(m[3] for m in r["k1_mines"] if m[0] <= 300) for r in x]))))
    rows.append(row("K1: builder job-window rounds <= r150 per game (median)", per_opp(NON, lambda x: med([r["k1_job_rounds150"] for r in x]))))
    rows.append(row("K1: `heard m=` (walk from the builder to the tile, median over all heard lines)", per_opp(NON, lambda x: med([m for r in x for m in r["walk_m"]]))))
    rows.append(row("K2: games with a live-upstream `relink alert` <= r150 (band >= 11 of 60)", per_opp(NON, lambda x: sum(1 for r in x if any(a["live"] for a in r["k2_alerts150"])))))
    rows.append(row("K2: games with any `relink alert` <= r150", per_opp(NON, lambda x: sum(1 for r in x if r["k2_alerts150"]))))
    rows.append(row("K2: alert tiles <= r150 (first alert per tile): live upstream", per_opp(NON, lambda x: sum(1 for r in x for a in r["k2_alerts150"] if a["live"]))))
    rows.append(row("K2: alert tiles <= r150: dead upstream (조건 밖 켜짐)", per_opp(NON, lambda x: sum(1 for r in x for a in r["k2_alerts150"] if not a["live"]))))
    rows.append(row("K2: dead-upstream alerts whose dead line ends in a voltium harvester", per_opp(NON, lambda x: sum(1 for r in x for a in r["k2_alerts150"] if not a["live"] and a["volt"]))))
    print(table(HDR, rows))
    # first alert of the game
    def first_alert(x):
        fa = [min(r["k2_alerts150"], key=lambda a: (a["r"], a["tile"])) for r in x if r["k2_alerts150"]]
        return "%d live / %d dead" % (sum(1 for a in fa if a["live"]), sum(1 for a in fa if not a["live"]))
    print("\nthe game's FIRST relink alert <= r150 (7.3 \"판마다 첫\"): " + "; ".join("%s %s" % (o, first_alert([r for r in NON if r["opp"] == o])) for o in OPP) + "; all %s" % first_alert(NON))
    print("\n## T2b. Wrong fires (0 expected), counts by opponent\n")
    rows = []
    rows.append(row("m1: mines not on a cover tile (d != 2 / in block / no delivering line beside in [r-8, r-1])", per_opp(NON, lambda x: sum(len(r["m1"]) for r in x))))
    rows.append(row("m2: our task_drop on a standing K1 mine tile", per_opp(NON, lambda x: sum(len(r["m2"]) for r in x))))
    rows.append(row("m3: K lines on oresund (all 10 oresund games)", {o: sum(r.get("ore_lines", 0) for r in ORE if r["opp"] == o) for o in OPP} | {"all": sum(r.get("ore_lines", 0) for r in ORE)}))
    rows.append(row("m4: `cover after` ti < hv", per_opp(NON, lambda x: sum(r["m4"] for r in x))))
    rows.append(row("m5: a mine laid with an enemy spike beside it at r-1 (spike tile in core vision)", per_opp(NON, lambda x: sum(1 for r in x for m in r["m5"] if any(m[3])))))
    rows.append(row("m5': the same with the spike tile outside the core vision", per_opp(NON, lambda x: sum(1 for r in x for m in r["m5"] if not any(m[3])))))
    rows.append(row("repeat: tiles mined twice or more (death cause of the earlier mine in the list below)", per_opp(NON, lambda x: sum(len(r["k1_repeat"]) for r in x))))
    rows.append(row("w1: relink alert with an enemy spike beside the tile at r-1 and the spike tile in core vision", per_opp(NON, lambda x: sum(1 for r in x for a in r["k2_alerts150"] if a["w1"]))))
    rows.append(row("w1': the same, spike tile outside the vision (앎 갈래)", per_opp(NON, lambda x: sum(1 for r in x for a in r["k2_alerts150"] if a["w1p"] and not a["w1"]))))
    rows.append(row("w2: a building on the tile at r-1", per_opp(NON, lambda x: sum(1 for r in x for a in r["k2_alerts150"] if a["w2"]))))
    rows.append(row("w3: a rebuilt conveyor's direction != the lost conveyor's (all `relink build` lines, each against the latest alert on its tile)", per_opp(NON, lambda x: sum(1 for r in x for b in r["w3_builds"] if b[3] and b[2] != b[3]))))
    rows.append(row("w3 compared (builds with a known lost direction)", per_opp(NON, lambda x: sum(1 for r in x for b in r["w3_builds"] if b[3]))))
    rows.append(row("w3 builds with no alert on the tile before them", per_opp(NON, lambda x: sum(1 for r in x for b in r["w3_builds"] if b[2] is None or b[4] is None))))
    rows.append(row("w4: K2 lines on oresund", {o: sum(r.get("ore_lines", 0) for r in ORE if r["opp"] == o) for o in OPP} | {"all": sum(r.get("ore_lines", 0) for r in ORE)}))
    print(table(HDR, rows))
    for r in NON:
        for k in ("m1", "m2", "m5", "k1_repeat"):
            if r[k]:
                dprint("- %s %s %s: %s = %s" % (r["gid"][:8] + r["gid"][-2:], r["opp"], r["map"], k, json.dumps(r[k])[:400]))
    for r in NON:
        for b in r["w3_builds"]:
            if b[3] and b[2] != b[3]:
                dprint("- K2 w3 candidate %s %s %s: build r%d tile %s dir %s, lost dir %s, alert dir %s" % (r["gid"][:8] + r["gid"][-2:], r["opp"], r["map"], b[0], tuple(b[1]), b[2], b[3], b[4]))
    for r in NON:
        for a in r["k2_alerts150"]:
            if a["w1"] or a["w2"]:
                dprint("- K2 wrong-fire candidate %s %s %s: %s" % (r["gid"][:8] + r["gid"][-2:], r["opp"], r["map"], json.dumps(a)))
    print("\n## T2c. `pkg4 ... skip why=` and the other DL reasons (all rounds, non-oresund games; the eight of 14.2: outranked spiked refuse queue noidle ti wait untarget)\n")
    EIGHT = {"outranked", "spiked", "refuse", "queue", "noidle", "ti", "wait", "untarget"}
    cnt = defaultdict(Counter)
    for r in NON:
        for k, v in r["skips"].items():
            cnt[("skip", k)][r["opp"]] += v
        for k, v in r["refuses"].items():
            cnt[("refuse", k)][r["opp"]] += v
        for k, v in r["ends"].items():
            cnt[("end", k)][r["opp"]] += v
        for k, v in r["waits"].items():
            cnt[("wait", k)][r["opp"]] += v
        for k, v in r["yields"].items():
            cnt[("yield", k)][r["opp"]] += v
    rows = []
    for (st, k), c in sorted(cnt.items()):
        why = k.split(" ")[1] if " " in k and len(k.split(" ")) > 1 else ""
        mark = ""
        if st == "skip":
            mark = "in the eight" if why in EIGHT else ("relink list of 12.5 / 12.10 5 (vision, spike, occupied, nofeed)" if k.startswith("relink") and why in ("vision", "spike", "occupied", "nofeed") else "OUTSIDE (unexplained)")
        rows.append((st, k) + tuple(c[o] for o in OPP) + (sum(c.values()), mark))
    print(table(("step", "kind why") + tuple(OPP) + ("all", "listed?"), rows))
    print("\n## T2d. K2 dead-upstream alerts: the Ti rebuilt (relink build lines of the tile after the alert), <= r150 first alerts\n")
    rows = []
    for o in OPP + ["all"]:
        x = [r for r in NON if (o == "all" or r["opp"] == o)]
        dead = [a for r in x for a in r["k2_alerts150"] if not a["live"]]
        live = [a for r in x for a in r["k2_alerts150"] if a["live"]]
        rows.append((o, len(dead), sum(1 for a in dead if a["built"]), sum(a["ti_spent"] for a in dead), len(live), sum(1 for a in live if a["built"]), sum(a["ti_spent"] for a in live)))
    print(table(("opponent", "dead-upstream alert tiles", "built", "Ti spent (sum)", "live-upstream alert tiles", "built", "Ti spent (sum)"), rows))
    dprint("\n## T2e. K1 / K2 per game (non-oresund)\n")
    rows = []
    for r in sorted(NON, key=lambda r: (OPP.index(r["opp"]), r["map"], r["gid"])):
        la = [a for a in r["k2_alerts150"] if a["live"]]
        rows.append((r["gid"][:8] + r["gid"][-2:], r["opp"], r["map"], "ok" if r["id_ok"] else "NOT identical", r["k1_first_r"], len(r["k1_mines"]), len(la), len(r["k2_alerts150"]) - len(la)))
    dprint(table(("game", "opp", "map", "identity", "first K1 mine r", "K1 mines", "K2 live alerts <= r150", "K2 dead alerts <= r150"), rows))

if G:
    # ------------------------------------------------------------------ item 3 (ㄴ)
    P0 = {"EMPEROR": 0.30, "Pantheon": 0.07, "Torsko": 0.70, "Cookie": 0.33, "Erebus": 0.42}   # 14.1
    B_II = 0.47                                                                              # 12.4 (라): any1 base share of the (ii) fact (9/19); + 0.25
    print("\n## T3a. (ㄴ) the facts of the PKG4 server games: enemy spikes born <= r150 touching a live tile of ours at rp - 1 (non-oresund games)\n")
    sp = lambda x: [s for r in x for s in r["spikes"]]
    rows = []
    rows.append(row("spikes touching a live tile (all)", per_opp(NON, lambda x: len(sp(x)))))
    rows.append(row("  d = 2", per_opp(NON, lambda x: sum(1 for s in sp(x) if s["d"] == 2))))
    rows.append(row("  d = 3-4", per_opp(NON, lambda x: sum(1 for s in sp(x) if s["d"] in (3, 4)))))
    rows.append(row("  d > 4", per_opp(NON, lambda x: sum(1 for s in sp(x) if s["d"] > 4))))
    for c in ("n1", "n2", "n3", "n4_notbeside_delivering"):
        rows.append(row("  d = 2: class %s" % c, per_opp(NON, lambda x, c=c: sum(1 for s in sp(x) if s["cls"] == c))))
    rows.append(row("spikes with a cut of a Ti harvester <= 9 rounds after birth", per_opp(NON, lambda x: sum(1 for s in sp(x) if s["cuts"]))))
    rows.append(row("  d = 2 and cutting", per_opp(NON, lambda x: sum(1 for s in sp(x) if s["cuts"] and s["d"] == 2))))
    print(table(HDR, rows))
    print("\nn1 = a K1 mine on the tile earlier, erased by an enemy builder attack or spike hit (ctx.cause), then the spike; n2 = tile a cover tile >= 8 rounds before rp (no n1); n3 = a cover tile < 8 rounds; n4 = d != 2, or the tile no cover tile of the delivering line at rp - 1.\n")
    print("### n2 / n3 branches (the explained list of 12.6 (나); anything starting with U_ is unexplained)\n")
    br = defaultdict(Counter)
    for r in NON:
        for s in r["spikes"]:
            if s["cls"] in ("n2", "n3"):
                br[s["cls"] + " " + s["branch"]][r["opp"]] += 1
    print(table(("class branch",) + tuple(OPP) + ("all",), [(k,) + tuple(c[o] for o in OPP) + (sum(c.values()),) for k, c in sorted(br.items())]))
    for r in NON:
        for s in r["spikes"]:
            if s["cls"] in ("n2", "n3"):
                dprint("- %s %s %s: rp=%d tile=%s cls=%s branch=%s window=%s heard=%s skips=%s waits=%s alert_in_window=%s mines_before=%s" % (
                    r["gid"][:8] + r["gid"][-2:], r["opp"], r["map"], s["rp"], tuple(s["tile"]), s["cls"], s["branch"], s["window"], s["heard"], s["skips"], s["waits"],
                    s["alert_in_window"], s["mines_before"]))
    print("\n## T3b. (ㄴ) scenes, mine kills, conditions (i) and (ii), the n6 check of 14.1 (non-oresund games)\n")
    sc = lambda x: [s for r in x for s in r["scenes"]]
    ap_ = lambda x: [s for s in sc(x) if s["appr"] and s["ents"]]
    rows = []
    rows.append(row("scenes (an enemy builder ends a turn orthogonally beside a standing K1 mine <= r150)", per_opp(NON, lambda x: len(sc(x)))))
    rows.append(row("approach form (>= 5 rounds within Chebyshev 3 ending at s) and beside live tiles (n)", per_opp(NON, lambda x: len(ap_(x)))))
    rows.append(row("  n5 (same builder, a spike on another tile cutting the same entry <= 9 rounds, in (s, s+10])", per_opp(NON, lambda x: sum(1 for s in ap_(x) if s["n5"]))))
    rows.append(row("  n6 (any builder, spike in (s, s+40], same entry, cut <= 9 rounds) (k)", per_opp(NON, lambda x: sum(1 for s in ap_(x) if s["n6"]))))
    rows.append(row("  (ii) fact: no spike cutting that entry in (s, s+10]", per_opp(NON, lambda x: sum(1 for s in ap_(x) if not s["cut10"]))))
    rows.append(row("n1 spike scenes (class n1 of T3a)", per_opp(NON, lambda x: sum(1 for s in sp(x) if s["cls"] == "n1"))))
    rows.append(row("n1 + n5", per_opp(NON, lambda x: sum(1 for s in sp(x) if s["cls"] == "n1") + sum(1 for s in ap_(x) if s["n5"]))))
    rows.append(row("K1 mine killed an enemy builder (R-MIN-08): events", per_opp(NON, lambda x: sum(len(r["mine_kills"]) for r in x))))
    rows.append(row("  games with such a kill (R3: 15 of 60)", per_opp(NON, lambda x: sum(1 for r in x if r["mine_kills"]))))
    rows.append(row("(i) games with a round <= r150 where a K1 mine stands at Chebyshev 2 and no cover tile is uncovered", per_opp(NON, lambda x: sum(1 for r in x if r["all_covered_rounds"] > 0))))
    print(table(HDR, rows))
    print("\n### the n6 check (14.1): the void rule needs n6 >= 2 and P(X >= k | n, p0) < 0.05; p0 = EMPEROR 0.30, Pantheon 0.07, Torsko 0.70, Cookie SE 0.33 (pooled), Erebus 0.42\n")
    rows = []
    for o in OPP:
        x = [r for r in NON if r["opp"] == o]
        n = len(ap_(x))
        k = sum(1 for s in ap_(x) if s["n6"])
        pt = tail(n, P0[o], k) if n else None
        n1n5 = sum(1 for s in sp(x) if s["cls"] == "n1") + sum(1 for s in ap_(x) if s["n5"])
        ii = sum(1 for s in ap_(x) if not s["cut10"])
        rows.append((o, n, k, P0[o], "%.4f" % pt if pt is not None else "-", "yes" if (k >= 2 and pt is not None and pt < 0.05) else "no",
                     n1n5, "yes" if n1n5 >= 2 else "no", "%d / %d" % (ii, n), "%.2f" % (ii / n) if n else "-", "%.2f" % (B_II + 0.25),
                     sum(len(r["mine_kills"]) for r in x), sum(1 for r in x if r["all_covered_rounds"] > 0)))
    print(table(("opponent", "n (approach scenes)", "k = n6", "p0", "P(X >= k)", "n6 void condition holds", "n1 + n5", "n1 + n5 >= 2 void condition holds",
                 "(ii) facts / n", "share", "threshold b + 0.25 (b = 0.47)", "mine kills", "(i) games"), rows))
    dprint("\nper scene (approach form, beside live tiles):")
    for r in NON:
        for s in ap_([r]):
            dprint("- %s %s %s: mine %s s=%d builder %d entries=%s n5=%s n6=%s cut10=%s" % (r["gid"][:8] + r["gid"][-2:], r["opp"], r["map"], tuple(s["q"]), s["s"], s["b"], s["ents"], s["n5"], s["n6"], s["cut10"]))
    for r in NON:
        if r["mine_kills"]:
            dprint("- mine kill %s %s %s: %s" % (r["gid"][:8] + r["gid"][-2:], r["opp"], r["map"], r["mine_kills"]))

CF = load("cf13_rows.json")
if CF:
    CN = [r for r in CF if r["map"] != "oresund"]
    print("\n## T5. K2 same-game counterfactual (non-oresund games %d; arm pkg4log vs K2 off nok2log, react puppet from the earlier divergence - 1)\n" % len(CN))
    k2 = lambda x: [r["k2"] for r in x if r.get("k2")]
    rows = []
    rows.append(row("games", per_opp(CN, len)))
    rows.append(row("games where K2 off leaves the server game (a K2 action)", per_opp(CN, lambda x: sum(1 for r in x if "never leaves" not in r["k2"].get("note", "")))))
    rows.append(row("games with a live-upstream first scene (alert <= r150)", per_opp(CN, lambda x: sum(1 for k in k2(x) if k.get("r_a") is not None))))
    rows.append(row("  fidelity ok (arm's H-connected series = server's over [r_a, r_a+40])", per_opp(CN, lambda x: sum(1 for k in k2(x) if k.get("r_a") is not None and k["fidelity"]))))
    rows.append(row("  hit facts, all H (arm sustained > 4 rounds, cf never connected)", per_opp(CN, lambda x: sum(1 for k in k2(x) if k.get("hit_all")))))
    rows.append(row("  hit facts, any H", per_opp(CN, lambda x: sum(1 for k in k2(x) if k.get("hit_any")))))
    rows.append(row("  undistinguishable (the counterfactual connects H too)", per_opp(CN, lambda x: sum(1 for k in k2(x) if k.get("undist")))))
    rows.append(row("  miss (arm does not hold H connected > 4 rounds in the window)", per_opp(CN, lambda x: sum(1 for k in k2(x) if k.get("branch")))))
    print(table(HDR, rows))
    br = defaultdict(Counter)
    for r in CN:
        k = r["k2"]
        if k.get("branch"):
            br[k["branch"]][r["opp"]] += 1
    print("\nmiss branches:\n")
    print(table(("branch",) + tuple(OPP) + ("all",), [(b,) + tuple(c[o] for o in OPP) + (sum(c.values()),) for b, c in sorted(br.items())]))
    print("\nnotes of games without a scene: " + "; ".join("%s %s" % (r["gid"][:8] + r["gid"][-2:], r["k2"].get("note")) for r in CN if r["k2"].get("r_a") is None))
    dprint("\nper scene (first live-upstream alert of the game):\n")
    rows = []
    for r in sorted(CN, key=lambda r: (OPP.index(r["opp"]), r["map"], r["gid"])):
        k = r["k2"]
        if k.get("r_a") is None:
            continue
        rows.append((r["gid"][:8] + r["gid"][-2:], r["opp"], r["map"], "ok" if r["id_ok"] else "id!", k["r_a"], tuple(k["tile"]), k["H"], k["window_complete"], k["fidelity"],
                     "hit" if k["hit_all"] else ("undist" if k["undist"] else k.get("branch")), k["gain"], k["cost"], "cost-miss" if k["cost_miss"] else "", k["live_alerts"], k["dead_alerts"]))
    dprint(table(("game", "opp", "map", "id", "r_a", "tile T", "H", "window complete", "fidelity", "result", "gain (Ti)", "cost (Ti)", "cost rule", "live alerts <= r150", "dead alerts"), rows))
    dprint("\nmiss branches with their DL lines (design-allowed ones: skip / heard / wait; `heard m=` = walk):\n")
    for r in CN:
        k = r["k2"]
        if k.get("branch"):
            mf = k["miss_facts"]
            dprint("- %s %s %s r_a=%s T=%s H=%s branch=%s fidelity=%s recut=%s H_died=%s refuse=%s skips=%s waits=%s heard=%s builds=%s\n    DL: %s" % (
                r["gid"][:8] + r["gid"][-2:], r["opp"], r["map"], k["r_a"], tuple(k["tile"]), k["H"], k["branch"], k["fidelity"], mf["recut"], mf["H_died"], mf["refuse"], mf["skips"],
                mf["waits"], mf["heard"], mf["builds"], " | ".join(mf["dl_lines_tile"][:12])) + "\n    line end at the window's last round: " + json.dumps(mf.get("line_end")))
    print("\n## T5h. Harm cells (7.5, 12.8), non-oresund games with a part action (arm = PKG4 react, cf = the part off, same puppet)\n")
    for name, nm in (("K1harm", "K1 (cf = PKG4_NOK1 = K2 only)"), ("K2harm", "K2 (cf = PKG4_NOK2 = K1 only)")):
        hs = [(r, r[name]) for r in CN if r.get(name) and r[name].get("conn150")]
        print("### %s: games with a divergence %d\n" % (nm, len(hs)))
        rows = []
        for o in OPP + ["all"]:
            x = [h for r, h in hs if (o == "all" or r["opp"] == o)]
            rows.append((o, len(x), sum(1 for h in x if h["conn150"][0] < h["conn150"][1]), sum(1 for h in x if h["conn150"][0] > h["conn150"][1]),
                         sum(1 for h in x if h["conn150"][0] == h["conn150"][1]), sum(1 for h in x if h["fewer"] and h["first_div_is_part"]),
                         sum(1 for h in x if h["fewer"] and h["n1"]), sum(1 for h in x if h["fewer"] and h["n2"]), sum(1 for h in x if h["harm_cell"]),
                         sum(h["conn150"][0] for h in x), sum(h["conn150"][1] for h in x)))
        print(table(("opponent", "games", "arm < cf at r150", "arm > cf", "equal", "fewer and first divergence = part", "fewer and (나1)", "fewer and (나2)", "harm cell (fewer, first div, (나1) or (나2))", "arm sum r150 conn Ti", "cf sum"), rows))
        print()
        for r, h in hs:
            if h["fewer"]:
                dprint("- %s %s %s fewer: conn150 %s r_part=%s first_part_line=%s first_div_is_part=%s earlier=%s n1=%s n2=%s" % (
                    r["gid"][:8] + r["gid"][-2:], r["opp"], r["map"], h["conn150"], h["r_part"], h["first_part_line"], h["first_div_is_part"], json.dumps(h["earlier"]), h["n1"], h["n2"]))
        print()

PR = load("pre13_rows.json")
if PR:
    rows_ = PR["rows"]
    print("\n## T3c. (ㄱ) on the fresh sample (14.4): inclusion and the classes\n")
    gl = defaultdict(Counter)
    for gid, v in PR["inclusion"].items():
        gl[v][gid] += 1
    print("inclusion (finished, readable map, held-out filter pass, identity of the local re-run = server): " + "; ".join("%s: %d" % (k, len(v)) for k, v in gl.items()) +
          "; scored frame = the identical, non-oresund games: %d\n" % len(rows_))
    cls = defaultdict(Counter)
    for x in rows_:
        d = x.get("div")
        cls[x["opp"]]["games"] += 1
        if d is None:
            cls[x["opp"]]["no dividing spike"] += 1
        else:
            cls[x["opp"]]["dividing spike"] += 1
            cls[x["opp"]][d["class"]] += 1
    names = sorted(set(k for c in cls.values() for k in c) - {"games", "dividing spike", "no dividing spike"})
    rows = []
    for k in ["games", "dividing spike", "no dividing spike"] + names:
        rows.append([k] + [cls[o][k] for o in OPP] + [sum(cls[o][k] for o in OPP)])
    print(table(HDR, rows))
    print("\nclasses: hit = no enemy spike on the tile in [r_p, r_p+9] in the arm and every H connected at r_p+9, the base not; undist = the base connects H too; gone_in_arm = the arm's play built other harvesters after the react round (not a scene); a1..a5, q_*, nt = explained misses (pre4.py docstring); U_* = unexplained; an `a1` = the arm's opponent puppet placed elsewhere.\n")
    dprint("per game with a dividing spike:\n")
    rows = []
    for x in sorted(rows_, key=lambda x: (OPP.index(x["opp"]), x["map"], x["gid"])):
        d = x.get("div")
        if not d:
            continue
        rows.append((x["gid"][:8] + x["gid"][-2:], x["opp"], x["map"], d["rp"], tuple(d["tile"]), len(d["H"]), len(d.get("H_arm", [])), d["class"], d.get("spike_in_arm"), d.get("H_conn_arm"), d.get("H_conn_base"),
                     d.get("mine_at_rp1"), d.get("placer_mine_killed"), x["react_from"],
                     "" if d["class"] in ("hit", "undist") else "window=%s heard=%s skips=%s waits=%s retry=%d" % (d.get("window"), d.get("heard"), d.get("skips"), d.get("waits"), len(d.get("retry") or []))))
    dprint(table(("game", "opp", "map", "r_p", "tile", "H", "H in arm", "class", "spike in arm", "H conn arm", "H conn base", "mine on tile at r_p-1", "placer killed by mine", "react from", "window / DL"), rows))
    print("\n## T4. K1 cost rule (FIRST, r300, 12.2, 12.7) on the fresh sample's hit games; gain = 2.5 x (arm - base connected rounds of the dividing spike's harvesters in [r_p, 300]); cost = arm K1 mines <= r300 (engine price + 0.01 x base price of our builds after the mine)\n")
    rows = []
    for o in OPP + ["all"]:
        x = [r for r in rows_ if (o == "all" or r["opp"] == o) and r.get("div") and r["div"]["class"] == "hit"]
        rows.append((o, len(x), sum(1 for r in x if r["div"]["gain"] < r["cost"]), sum(r["div"]["gain"] for r in x), round(sum(r["cost"] for r in x), 1)))
    print(table(("opponent", "hit games", "gain < cost", "gain sum (Ti)", "cost sum (Ti)"), rows))
    dprint("\nper hit game:\n")
    dprint(table(("game", "opp", "map", "gain", "cost", "mines <= r300", "last round of the arm"),
                [(x["gid"][:8] + x["gid"][-2:], x["opp"], x["map"], x["div"]["gain"], x["cost"], x["mines300"], x["div"]["last_r"]) for x in rows_ if x.get("div") and x["div"]["class"] == "hit"]))
    mc = [r["cost"] for r in rows_]
    print("\nK1 value per game over the %d scored games (all, <= r300): median %s Ti (prediction 14.3: 72.6), mines median %s" % (len(rows_), med(mc), med([r["mines300"] for r in rows_])))
    print("\n(ㄱ)-frame precision/recall of the arm's alerts (12.6 (마)): precision %d / %d, recall16 %d / %d; m4 %d" % (
        sum(r["precision"][0] for r in rows_), sum(r["precision"][2] for r in rows_), sum(r["recall16"][0] for r in rows_), sum(r["recall16"][1] for r in rows_), sum(r["m4"] for r in rows_)))
    print("\nthe frame's r150 connected Ti harvesters, arm (PKG4_K1B26) vs base (BASE26), games with a K1 divergence: ")
    rows = []
    for o in OPP + ["all"]:
        x = [r for r in rows_ if (o == "all" or r["opp"] == o) and r["react_from"] is not None]
        rows.append((o, len(x), sum(1 for r in x if r["conn150"][0] < r["conn150"][1]), sum(1 for r in x if r["conn150"][0] > r["conn150"][1]), sum(1 for r in x if r["conn150"][0] == r["conn150"][1]),
                     sum(r["conn150"][0] for r in x), sum(r["conn150"][1] for r in x)))
    print(table(("opponent", "games", "arm < base", "arm > base", "equal", "arm sum", "base sum"), rows))

LV = load("lever13.json")
LVH = load("lever13_holdn.json")
if LV and G:
    print("\n## T7. Lever narrative (descriptive): our r150 connected Ti harvesters (flow_features connected_ti) and the first spike cuts <= r150, v29 (PKG4) vs the fresh v20 tickets (same opponents)\n")
    SETS = (("v29", "pkg4"), ("fresh v20", "v20fresh"))
    rows = []
    for o in OPP + ["all"]:
        for ore in (True, False):
            for nm, key in SETS:
                xa = [r for r in LV if r["set"] == key and (o == "all" or r["opp"] == o) and (not ore or r["map"] != "oresund")]
                x = [r for r in xa if "150" in r["ours"]]
                if not xa:
                    continue
                ours = sum(r["ours"]["150"] for r in x)
                cuts = [c for r in xa for c in r["cuts"]]
                rows.append((o, "without oresund" if ore else "all maps", nm, len(xa), len(x), ours, "%.2f" % (ours / len(x)) if x else "-", len(cuts), "%.2f" % (len(cuts) / len(xa)),
                             sum(1 for c in cuts if c["cause"] == "spike"), sum(1 for c in cuts if c.get("band") == "2"), sum(1 for c in cuts if c.get("band") == "3-4"), sum(1 for c in cuts if c.get("band") == ">4")))
    print(table(("opponent", "maps", "window", "games", "games that reach r150", "sum r150 connected Ti", "mean (over the games that reach r150)", "first cuts <= r150 (connected Ti harvesters, all games)", "per game", "cause spike", "spike band d = 2", "d = 3-4", "d > 4"), rows))
    print("\n### same opponent and map (non-oresund) pairs, v29 vs fresh v20 (seats may differ): sums over the pairs\n")
    by = defaultdict(list)
    for r in LV:
        by[(r["set"], r["opp"], r["map"])].append(r)
    rows = []
    for o in OPP:
        a = b = c = d = n = 0
        for m in sorted(set(r["map"] for r in LV if r["map"] != "oresund")):
            x29, xf = by.get(("pkg4", o, m)), by.get(("v20fresh", o, m))
            if not x29 or not xf:
                continue
            for u in x29:
                for v in xf:
                    n += 1
                    a += u["ours"].get("150", 0); b += v["ours"].get("150", 0)
                    c += len(u["cuts"]); d += len(v["cuts"])
        rows.append((o, n, a, b, c, d))
    print(table(("opponent", "pairs (each v29 game x each fresh game of the same map)", "v29 r150 conn Ti sum", "fresh sum", "v29 first cuts", "fresh first cuts"), rows))
    print("\n## T6. Opponent reaction (7.6; the per-opponent predictions of 12.3 (다), 14.3)\n")
    print("### R1 target move: spikes <= r150 touching a live tile of ours, by Chebyshev band of the spike tile to our core (non-oresund games); windows: v29 (PKG4), fresh v20 (14.4), v20 holdn (argument 9, the selection window)\n")
    rows = []
    for o in OPP + ["all"]:
        for nm, key in SETS + (("v20 holdn", "holdn"),):
            x = [r for r in (LV + (LVH or [])) if r["set"] == key and (o == "all" or r["opp"] == o) and r["map"] != "oresund"]
            if not x:
                continue
            sp_ = [s for r in x for s in r["spikes"]]
            b2, b34, b5 = (sum(1 for s in sp_ if s["band"] == k) for k in ("2", "3-4", ">4"))
            rows.append((o, nm, len(x), len(sp_), b2, b34, b5, "%.2f" % (b34 / len(sp_)) if sp_ else "-", "%.2f" % (b2 / len(sp_)) if sp_ else "-"))
    print(table(("opponent", "window", "games", "spikes", "d = 2", "d = 3-4", "d > 4", "share d 3-4", "share d = 2"), rows))
    print("\n### R2 clear and place (n1 spikes per opponent), R3 mine deaths, R4 re-cut of the relinked line, R5 delay (n6)\n")
    rows = []
    for o in OPP + ["all"]:
        x = [r for r in NON if (o == "all" or r["opp"] == o)]
        rb = [b for r in x for b in r["relink_recut40"]]
        n_ap = len([s for r in x for s in r["scenes"] if s["appr"] and s["ents"]])
        k6 = len([s for r in x for s in r["scenes"] if s["appr"] and s["ents"] and s["n6"]])
        rows.append((o, sum(1 for r in x for s in r["spikes"] if s["cls"] == "n1"), sum(1 for r in x if r["mine_kills"]), len(x),
                     "%d / %d" % (sum(1 for b in rb if b[2]), len(rb)), "%d / %d" % (k6, n_ap)))
    print(table(("opponent", "R2: n1 spikes", "R3: games with a mine kill", "of games", "R4: relinked tiles with a new spike beside <= 40 rounds / tiles rebuilt (all builds, live and dead upstream)", "R5: n6 / approach scenes"), rows))
