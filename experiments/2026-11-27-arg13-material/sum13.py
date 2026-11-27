"""Tables of the arg13 material (items 2, 3 (ㄴ), 5, 6, 7) from game13_rows.json, cf13_rows.json, pre13_rows.json, lever13.json: counts and the rules' conditions
as the argument wrote them (docs/selection-argument-13.md 7 as amended by 12, 13, 14), no verdict. Games per opponent: 12 non-oresund (+ 2 oresund) of the
70 PKG4 server games (two tickets per opponent).
  python3 -I experiments/2026-11-27-arg13-material/sum13.py > experiments/2026-11-27-arg13-material/tables13.md"""
import json, os, sys
from collections import Counter, defaultdict
from math import comb
HERE = os.path.dirname(os.path.abspath(__file__))
OPP = ["EMPEROR", "Pantheon", "Torsko", "Cookie", "Erebus"]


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
    rows.append(row("w3: rebuilt conveyor direction != lost one (of alerts built)", per_opp(NON, lambda x: sum(1 for r in x for a in r["k2_alerts150"] if a["dir_built_vs_lost"] and a["dir_built_vs_lost"][0] != a["dir_built_vs_lost"][1]))))
    rows.append(row("w3 compared (alerts with a build and a known lost direction)", per_opp(NON, lambda x: sum(1 for r in x for a in r["k2_alerts150"] if a["dir_built_vs_lost"] and a["dir_built_vs_lost"][1]))))
    rows.append(row("w4: K2 lines on oresund", {o: sum(r.get("ore_lines", 0) for r in ORE if r["opp"] == o) for o in OPP} | {"all": sum(r.get("ore_lines", 0) for r in ORE)}))
    print(table(HDR, rows))
    for r in NON:
        for k in ("m1", "m2", "m5", "k1_repeat"):
            if r[k]:
                print("- %s %s %s: %s = %s" % (r["gid"][:8] + r["gid"][-2:], r["opp"], r["map"], k, json.dumps(r[k])[:400]))
    for r in NON:
        for a in r["k2_alerts150"]:
            if a["w1"] or a["w2"] or (a["dir_built_vs_lost"] and a["dir_built_vs_lost"][1] and a["dir_built_vs_lost"][0] != a["dir_built_vs_lost"][1]):
                print("- K2 wrong-fire candidate %s %s %s: %s" % (r["gid"][:8] + r["gid"][-2:], r["opp"], r["map"], json.dumps(a)))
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
    print("\n## T2e. K1 / K2 per game (non-oresund)\n")
    rows = []
    for r in sorted(NON, key=lambda r: (OPP.index(r["opp"]), r["map"], r["gid"])):
        la = [a for a in r["k2_alerts150"] if a["live"]]
        rows.append((r["gid"][:8] + r["gid"][-2:], r["opp"], r["map"], "ok" if r["id_ok"] else "NOT identical", r["k1_first_r"], len(r["k1_mines"]), len(la), len(r["k2_alerts150"]) - len(la)))
    print(table(("game", "opp", "map", "identity", "first K1 mine r", "K1 mines", "K2 live alerts <= r150", "K2 dead alerts <= r150"), rows))
