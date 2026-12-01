"""count4: the identity checks, errors, CPU and smoke facts of the package-4 build from run4.py's runs (docs/build-pkg4-2026-11-27.md;
docs/selection-argument-13.md 12.10 10-11, 12.9, 14.3). No verdict.
  S1   off (BASE26 + MARK) and baselog (+ LOG) on the record puppet = the server game (first divergence None, result, rounds)
  S2   one part alone (record puppet): k1b26log (BASE26 + K1, = PKG4_NOK2's settings) r_div None or >= its first
       `DL pkg4 cover alert`; nok1log (BASE26 + K2) r_div None or >= its first `relink alert`; pkg4log r_div None or >= the earlier
       of its first cover / relink alert
  S3   k1b26log: as S2 (the (ㄱ) arm stands on the v20 records)
  ON3  this tree's pkg3log = the PKG3 build's record run of the same game (9c3b0b9); pkg4on3log against pkg3log: first
       divergence None or >= its own first K alert
  smoke (the counted PKG4 runs: react puppet from r_div - 1; 30 non-oresund games, per opponent): games with a `cover mine`
       <= r150 (band 12.9 / 14.3: 49 of 60), games with a `relink alert` <= r150 whose tile has a live Ti harvester up its line
       in the replay at that round (band 11 of 60, K1 "mine_any" world), the other relink alerts (dead upstream: "조건 밖 켜짐"),
       mines, relink builds, DL refuse / skip reasons, oresund K lines (0)
  FLORENT_SCRATCH=<scratch>/florent python3 -I experiments/2026-11-27-build-pkg4/count4.py > experiments/2026-11-27-build-pkg4/count.md"""
import glob, json, os, re, sys
from collections import Counter, defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-27-arg13-count"))
os.environ.setdefault("ARG13_H", "150")
import cover13 as C  # noqa: E402
G, cutlib = C.G, C.cutlib
import common9 as c9  # noqa: E402
WORK = os.path.join(c9.SCRATCH, "pkg4", "srv")
OPP = ["EMPEROR", "Pantheon", "Torsko", "Cookie", "Erebus"]
short = lambda t: next(o for o in OPP if t.startswith(o))
DLX = re.compile(r"^DL pkg4 (\S+) (\S+) r(\d+) (\S+) u(\d+) (-?\d+),(-?\d+) ?(.*)$")


def dl_lines(err):
    out = []
    for l in open(err, errors="replace"):
        m = DLX.match(l.rstrip("\n"))
        if m:
            kv = dict(x.split("=", 1) for x in m.group(8).split() if "=" in x)
            out.append((m.group(1), m.group(2), int(m.group(3)), m.group(4), (int(m.group(6)), int(m.group(7))), kv))
    return out


VOLT = {}                               # (path, round, tile) -> no Ti harvester but a voltium one up the line


def live_upstream(path, S, asks):
    """asks: [(round, tile)] -> {(round, tile): True when a Ti harvester of S stands up the line of the tile at that round}.
    In the state after round - 1, walk up from the tile: a neighbour u feeds the current tile when it holds a conveyor of S
    facing it, a splitter or a harvester of S, or (a lost tile of the line) u is empty and the last conveyor of S that stood
    there (died before the round) faced the current tile. True when the walk meets a harvester of S on Ti ore."""
    if not asks:
        return {}
    ctx = cutlib.Ctx(path)
    DV = {"north": (0, -1), "east": (1, 0), "south": (0, 1), "west": (-1, 0)}
    dead = defaultdict(list)            # tile -> [(died, dir)] of our conveyors
    for l in ctx.life:
        if l["team"] == S and l["kind"] == "conveyor" and l["died"] is not None:
            dead[(l["x"], l["y"])].append((l["died"], l.get("dir")))
    want = defaultdict(list)
    for r, t in asks:
        want[r - 1].append(t)
    out = {}
    for st in G.iter_states(path):
        if st.r not in want:
            continue

        def feeds(u, cur):
            dx, dy = cur[0] - u[0], cur[1] - u[1]
            b = st.bld.get(u)
            if b is not None:
                if b["team"] != S:
                    return False
                return b["kind"] in ("harvester", "splitter") or (b["kind"] == "conveyor" and DV.get(b.get("dir")) == (dx, dy))
            ds = [x for x in dead.get(u, ()) if x[0] <= st.r]
            return bool(ds) and DV.get(max(ds)[1]) == (dx, dy)
        for t in want[st.r]:
            seen = {t}
            stack = [t]
            live = False
            volt = False
            while stack and not live and len(seen) < 200:
                cur = stack.pop()
                for dx, dy in G.N4:
                    u = (cur[0] + dx, cur[1] + dy)
                    if u in seen or not feeds(u, cur):
                        continue
                    seen.add(u)
                    b = st.bld.get(u)
                    if b is not None and b["kind"] == "harvester":
                        if ctx.env(u) == G.ORE_TI:
                            live = True
                            break
                        volt = True
                        continue
                    stack.append(u)
            out[(st.r + 1, t)] = live
            VOLT[(path, st.r + 1, t)] = volt and not live
    return out


def main():
    gs, _ = c9.load9()
    gs = {g["gid"]: g for g in gs if g["arm"] == "holdn"}
    rows = []
    for f in sorted(glob.glob(os.path.join(HERE, "runs", "*.json"))):
        j = json.load(open(f))
        g = gs[j["gid"]]
        assert g["map"] not in c9.FORBID and not g["holdout"]
        rows.append((g, j))
    print("$ FLORENT_SCRATCH=$F python3 -I experiments/2026-11-27-build-pkg4/count4.py   (%d games)\n" % len(rows))
    tot = Counter()
    s2v = []
    for g, j in rows:
        o, rec = j["off"], j["rec"]
        tot["s1_off"] += o["first_divergence"] is None and o["result"][0] == o["result"][1] and o["rounds"][0] == o["rounds"][1]
        tot["s1_baselog"] += rec["baselog"]["r_div"] is None
        for tag, first in (("k1b26log", ("cover alert",)), ("nok1log", ("relink alert",)), ("pkg4log", ("cover alert", "relink alert"))):
            rd = rec[tag]["r_div"]
            fs = [rec[tag]["first"][k] for k in first if k in rec[tag]["first"]]
            f0 = min(fs) if fs else None
            if rd is None:
                tot[tag + "_none"] += 1
            elif f0 is not None and rd >= f0:
                tot[tag + ("_eq" if rd == f0 else "_after")] += 1
            else:
                tot[tag + "_VIOL"] += 1
                s2v.append((g["gid"], tag, rd, f0))
        tot["pkg3_same_old"] += rec["pkg3log"].get("vs_old_tree", "x") is None
        tot["pkg3_old_missing"] += "vs_old_tree" not in rec["pkg3log"]
        r3 = rec["pkg4on3log"]["r_div_vs_pkg3"]
        fs = [rec["pkg4on3log"]["first"][k] for k in ("cover alert", "relink alert") if k in rec["pkg4on3log"]["first"]]
        f0 = min(fs) if fs else None
        if r3 is None:
            tot["on3_none"] += 1
        elif f0 is not None and r3 >= f0:
            tot["on3_ok"] += 1
        else:
            tot["on3_VIOL"] += 1
            s2v.append((g["gid"], "pkg4on3log", r3, f0))
        tot["plain_eq_log"] += j["on"]["plain_vs_log_first_divergence"] is None
        for k in ("v3err", "report_errors", "k_errors"):
            for tag in rec:
                tot["err_" + k] += rec[tag].get(k, 0) or 0
            tot["err_" + k] += (j.get("counted") or {}).get(k, 0) or 0
            tot["err_" + k] += (j.get("on3") or {}).get(k, 0) or 0
        tot["err_v3err"] += j["on"].get("v3err_plain", 0) + j["off"].get("v3err", 0)
    n = len(rows)
    print("## Identity\n")
    print("| check | count |\n|---|---|")
    print("| S1 off = server (first divergence None, result and rounds same) | %d / %d |" % (tot["s1_off"], n))
    print("| S1 baselog (+ LOG) = server | %d / %d |" % (tot["s1_baselog"], n))
    for tag, nm in (("k1b26log", "S2 K1 alone / S3 (k1b26log): r_div vs first `cover alert`"), ("nok1log", "S2 K2 alone (nok1log): r_div vs first `relink alert`"),
                    ("pkg4log", "S2 PKG4 (pkg4log): r_div vs the first K alert")):
        print("| %s | none %d, = first %d, after %d, violations %d |" % (nm, tot[tag + "_none"], tot[tag + "_eq"], tot[tag + "_after"], tot[tag + "_VIOL"]))
    print("| ON3: this tree's pkg3log = the PKG3 build's record run | %d / %d (old run missing %d) |" % (tot["pkg3_same_old"], n, tot["pkg3_old_missing"]))
    print("| ON3: pkg4on3log vs pkg3log, first divergence vs its first K alert | none %d, >= first %d, violations %d |" % (tot["on3_none"], tot["on3_ok"], tot["on3_VIOL"]))
    print("| log copy = upload copy (pkg4log vs pkg4 on the counted puppet) | %d / %d |" % (tot["plain_eq_log"], n))
    print("| caught exceptions: V3ERR / report `errors` / K errors (all runs) | %d / %d / %d |" % (tot["err_v3err"], tot["err_report_errors"], tot["err_k_errors"]))
    if s2v:
        print("\nviolations:", s2v)
    # CPU
    print("\n## CPU (35 server games, --tle 10, local machine, our units)\n")
    print("| run | per-game p99 median | max p99 | max turn | core p99 max | core max | TLE |\n|---|---|---|---|---|---|---|")
    for nm, get in (("off (record)", lambda j: j["off"]["cpu"]), ("pkg4 (counted)", lambda j: j["on"]["cpu"]),
                    ("pkg4on3log (counted)", lambda j: (j.get("on3") or {}).get("cpu"))):
        cs = [get(j) for g, j in rows if get(j)]
        if not cs:
            continue
        p99 = sorted(c["p99"] for c in cs)
        print("| %s | %d | %d | %d | %s | %s | %d |" % (nm, p99[len(p99) // 2], max(p99), max(c["max"] for c in cs),
                                                      max(c["core_p99"] or 0 for c in cs), max(c["core_max"] or 0 for c in cs),
                                                      sum(c["tle"] for c in cs)))
    # smoke
    print("\n## Smoke facts (counted PKG4 runs; 30 non-oresund games; no verdict)\n")
    per = defaultdict(Counter)
    reasons = Counter()
    ore = Counter()
    mines_per = []
    for g, j in rows:
        c = j["counted"]["run"]
        err = os.path.join(WORK, g["gid"], c + ".err")
        dls = dl_lines(err)
        o = short(g["team"])
        if g["map"] == "oresund":
            ore["lines"] += len(dls)
            continue
        per[o]["games"] += 1
        m150 = [d for d in dls if d[0] == "cover" and d[1] == "mine" and d[2] <= 150]
        per[o]["k1_mine150"] += bool(m150)
        mines_per.append(len([d for d in dls if d[0] == "cover" and d[1] == "mine"]))
        per[o]["mines"] += mines_per[-1]
        ra = [d for d in dls if d[0] == "relink" and d[1] == "alert" and d[2] <= 150]
        first = {}
        for d in ra:
            first.setdefault(d[4], d[2])
        lu = live_upstream(os.path.join(WORK, g["gid"], c + ".replay26"), g["seat"], [(r, t) for t, r in first.items()])
        live_a = [k for k, v in lu.items() if v]
        dead_a = [k for k, v in lu.items() if not v]
        per[o]["k2_live150"] += bool(live_a)
        per[o]["k2_alerts_live"] += len(live_a)
        per[o]["k2_alerts_dead"] += len(dead_a)
        per[o]["k2_dead_volt"] += sum(1 for k in dead_a if VOLT.get((os.path.join(WORK, g["gid"], c + ".replay26"),) + k))
        if lu:
            f1 = min(lu)                                  # the game's first relink alert <= r150 (7.3 "판마다 첫")
            per[o]["k2_first_dead"] += not lu[f1]
        per[o]["relink_build"] += sum(1 for d in dls if d[0] == "relink" and d[1] == "build")
        per[o]["relink_build150"] += sum(1 for d in dls if d[0] == "relink" and d[1] == "build" and d[2] <= 150)
        per[o]["after_ti_lt_hv"] += sum(1 for d in dls if d[0] == "cover" and d[1] == "after" and int(d[5]["ti"]) < int(d[5]["hv"]))
        per[o]["yield"] += sum(1 for d in dls if d[1] == "yield")
        for d in dls:
            if d[1] in ("skip", "refuse", "end"):
                reasons["%s %s %s" % (d[0], d[1], d[5].get("why", "").split()[0] if d[5].get("why") else "")] += 1
            if d[1] == "wait":
                reasons["%s wait st=%s%s" % (d[0], d[5].get("st"), (" kw=" + d[5]["kw"]) if "kw" in d[5] else "")] += 1
        gb = sum(1 for l in open(err, errors="replace") if l.startswith("DL pkg4 gun_blocked"))
        per[o]["gun_blocked"] += gb
    cols = ("games", "k1_mine150", "mines", "k2_live150", "k2_alerts_live", "k2_alerts_dead", "k2_dead_volt", "k2_first_dead", "relink_build150", "relink_build",
            "yield", "after_ti_lt_hv", "gun_blocked")
    print("| opponent | " + " | ".join(cols) + " |\n|---|" + "---|" * len(cols))
    S_ = Counter()
    for o in OPP:
        print("| %s | %s |" % (o, " | ".join(str(per[o][k]) for k in cols)))
        S_.update(per[o])
    print("| **sum** | %s |" % " | ".join(str(S_[k]) for k in cols))
    ng = S_["games"]
    print("\n- K1: games with a `cover mine` <= r150: %d / %d = %.2f (band 49 / 60 = 0.82, 14.3)" % (S_["k1_mine150"], ng, S_["k1_mine150"] / max(1, ng)))
    print("- K2: games with a live-upstream `relink alert` <= r150: %d / %d = %.2f (band 11 / 60 = 0.18, 12.9 K1 mine_any world)" % (
        S_["k2_live150"], ng, S_["k2_live150"] / max(1, ng)))
    print("- K2 alerts <= r150 with a dead upstream (조건 밖 켜짐), all tiles: %d; games whose first relink alert <= r150 has a dead upstream: %d (prediction 12.5: about 2 in 60; > 4 = a build-fault candidate of G1)" % (S_["k2_alerts_dead"], S_["k2_first_dead"]))
    print("- mines per game (all rounds): %s" % sorted(mines_per))
    print("- oresund K lines: %d (must be 0)" % ore["lines"])
    print("\nDL reasons (all rounds, 30 games):\n")
    for k, v in sorted(reasons.items()):
        print("- %s: %d" % (k, v))


if __name__ == "__main__":
    main()
