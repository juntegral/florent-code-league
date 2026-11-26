"""P5 counts of the PKG1 build (docs/build-pkg1b-2026-11-26.md, check 3; machine work, no judgment), from runon.py's counted run per
game (pkg1log, react from r_div - 1 or the record run) and, for the harm check, cf.py's react runs of the pair PKG1 / PKG1_NOP5.
  skips  `DL commit claim ghost skip` lines (one per round the excluded worker is the nearest free one while the ore is open), and
         episodes = runs of consecutive rounds of the same (game, ore, worker) (games, opponents)
  (ga)  a skip whose (ore, worker) has no core mark line `V3CLOG ghost mark` before it, or whose mark's unit id has no builder-side
        `DL task_drop finish_done|finish_blocked` of that id on that ore at or before the mark round: the worker did not end the ore
        ("unconfirmed" when only the builder-side task_drop is missing: a scripted finish, which has no task_drop line)
  (na)  `ghost skip-detail` with others > 0 (a free worker not in the excluded set) and to=none: the ore went to nobody
  (da)  a skip whose current unit id differs from the unit id of the latest mark of that (ore, worker), or whose worker was born
        after that mark: a reused number kept being excluded
  harm  (cf.py runs of PKG1 vs PKG1_NOP5, the harm cell of docs/selection-argument-10.md 16): per skip of the arm, the counterfactual
        (P5 off) gave that ore to the same worker number within 150 rounds (`V3CLOG give`), that worker's task ended with
        `DL task_drop ... h=1 conn=1` (its H standing and connected), the replay truth (tools/replay/graphfeat.py flow graph) has that H (the ore tile)
        not in the reach of our core in the counterfactual just before that give and in the reach at some round r_g+5, r_g+10 .. r_g+150, while the
        arm has it out of reach at the same round and gave the ore to nobody up to then (per skip episode, not per skip line)
  python3 -I experiments/2026-11-26-build-pkg1b/count_p5.py > count_p5.md"""
import collections, glob, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import graphfeat as gf  # noqa: E402
SCR = os.path.dirname(os.environ.get("FLORENT_SCRATCH") or "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/florent")
WORK = os.path.join(SCR, "pkg1b", "srv")
R_SKIP = re.compile(r"^DL commit claim ghost skip ore=\((\d+),(\d+)\) w=(\d+) r=(\d+)")
R_DEFER = re.compile(r"^DL commit claim ghost defer ore=\((\d+),(\d+)\) r=(\d+)")
R_MARK = re.compile(r"^V3CLOG r=(\d+) ghost mark ore=\((\d+),(\d+)\) w=(\d+) typ=(\d+) id=(\S+)")
R_CLEAR = re.compile(r"^V3CLOG r=(\d+) ghost clear ore=\((\d+),(\d+)\) w=(\d+)")
R_DET = re.compile(r"^V3CLOG r=(\d+) ghost skip-detail ore=\((\d+),(\d+)\) w=(\d+) mr=(\d+) born=(\d+) id=(\S+) others=(\d+) to=(\S+)")
R_GIVE = re.compile(r"^V3CLOG r=(\d+) give ore=\((\d+),(\d+)\) w=(\d+)")
R_DROP = re.compile(r"^DL task_drop (\S+) r(\d+) b(\S+)@(\d+) u(-?\d+) (\d+),(\d+) st=\S+ h=(\d) conn=(\S)")


def reach_at(path, seat, rounds):
    need = set()
    for r in rounds:
        need.update((r - 1, r, r + 1))
    out = {}
    if not need:
        return out
    last = max(need)
    for st in gf.iter_states(path):
        if st.r in need:
            out[st.r] = gf._reach_core(gf.flow_graph(st, seat))
        if st.r >= last:
            break
    return out


def parse(path):
    d = {"skip": [], "defer": [], "mark": [], "clear": [], "det": [], "give": [], "drop": []}
    for l in open(path).read().splitlines():
        for k, rx in (("skip", R_SKIP), ("defer", R_DEFER), ("mark", R_MARK), ("clear", R_CLEAR), ("det", R_DET), ("give", R_GIVE), ("drop", R_DROP)):
            m = rx.match(l)
            if m:
                d[k].append(m.groups())
                break
    return d


def main():
    print("$ python3 -I experiments/2026-11-26-build-pkg1b/count_p5.py > count_p5.md\n")
    tot = collections.Counter()
    opp_sk, opp_df, g_sk, g_df = collections.Counter(), collections.Counter(), set(), set()
    rows, skips_all = [], []
    for f in sorted(f for f in glob.glob(os.path.join(HERE, "runs", "*_game_*.json")) if not os.path.basename(f).startswith("cf_")):
        g = json.load(open(f))
        if g.get("refused") or g.get("error"):
            continue
        base = os.path.join(WORK, g["gid"], g["counted"])
        d = parse(base + ".err")
        gid = g["gid"][:8] + g["gid"][-2:]
        # builder-side finishes: (unit id, ore) -> round
        fin = {}
        for why, r, num, birth, uid, x, y, h, conn in d["drop"]:
            if why.startswith(("finish_done", "finish_blocked")):
                fin.setdefault((int(uid), (int(x), int(y))), int(r))
        marks = collections.defaultdict(list)
        for r, x, y, w, typ, idv in d["mark"]:
            marks[((int(x), int(y)), int(w))].append((int(r), idv))
        det = {(int(r), (int(x), int(y)), int(w)): (int(mr), int(born), idv, int(oth), to) for r, x, y, w, mr, born, idv, oth, to in d["det"]}
        c = collections.Counter()
        for x, y, w, r in d["skip"]:
            ore, w, r = (int(x), int(y)), int(w), int(r)
            c["skip"] += 1
            dt = det.get((r, ore, w))
            ms = [m for m in marks.get((ore, w), []) if m[0] <= r]
            ga = "ok"
            if not ms or dt is None:
                ga = "MISFIRE(no mark)"
            else:
                mr, idv = ms[-1]
                u = int(idv) if idv.lstrip("-").isdigit() else None
                f0 = fin.get((u, ore))
                if f0 is None:
                    ga = "unconfirmed"
                elif f0 > mr:
                    ga = "MISFIRE(finish after mark)"
            na = dt is not None and dt[3] > 0 and dt[4] == "none"
            da = False
            if dt is not None and ms:
                da = dt[2] != ms[-1][1] or dt[1] > ms[-1][0]
            c["ga"] += ga.startswith("MISFIRE")
            c["ga_unconf"] += ga == "unconfirmed"
            c["na"] += bool(na)
            c["da"] += bool(da)
            skips_all.append((gid, g["team"], g["map"], ore, w, r, ga, na, da, dt))
        c["defer"] = len(d["defer"])
        for k in ("skip", "defer", "ga", "ga_unconf", "na", "da"):
            tot[k] += c[k]
        sr = sorted((s_[3], s_[4], s_[5]) for s_ in skips_all if s_[0] == gid)
        ep = 0
        prev = {}
        for ore_, w_, r_ in sr:
            if prev.get((ore_, w_)) is None or r_ > prev[(ore_, w_)] + 1:
                ep += 1
            prev[(ore_, w_)] = r_
        c["ep"] = ep
        tot["ep"] += ep
        if c["skip"]:
            g_sk.add(gid); opp_sk[g["team"]] += c["skip"]
        if c["defer"]:
            g_df.add(gid); opp_df[g["team"]] += c["defer"]
        rows.append((gid, g, c, len(d["mark"]), len(d["clear"])))
    print("## per game (counted run: pkg1log, react from r_div - 1, or the record run)\n")
    print("| game | opp | map | r_div | marks | clears | skips (episodes) | first skip r | defers | (ga) misfire / unconfirmed | (na) | (da) |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for gid, g, c, nm, nc in rows:
        print("| %s | %s | %s | %s | %d | %d | %d (%d) | %s | %d | %d / %d | %d | %d |" % (gid, g["team"][:14], g["map"], g["r_div"], nm, nc,
              c["skip"], c["ep"], min([s_[5] for s_ in skips_all if s_[0] == gid] or ["-"]), c["defer"], c["ga"], c["ga_unconf"], c["na"], c["da"]))
    print("\n## totals\n")
    print("games %d; skip lines %d, episodes %d, in %d games, opponents %d (%s)" % (len(rows), tot["skip"], tot["ep"], len(g_sk), len(opp_sk), ", ".join("%s %d" % x for x in sorted(opp_sk.items()))))
    print("defers %d in %d games, opponents %d (%s)" % (tot["defer"], len(g_df), len(opp_df), ", ".join("%s %d" % x for x in sorted(opp_df.items()))))
    print("misfire (ga) a worker that never ended that ore: %d (unconfirmed, no builder-side finish line: %d)" % (tot["ga"], tot["ga_unconf"]))
    print("misfire (na) skip, another free worker existed, ore given to nobody: %d" % tot["na"])
    print("misfire (da) a reused number kept being excluded: %d" % tot["da"])
    if skips_all:
        print("\n## skip episodes (the first line of each; detail = (mark round, born, unit id, other free workers, given to))\n")
        last = {}
        for gid, team, mp, ore, w, r, ga, na, da, dt in skips_all:
            if last.get((gid, ore, w)) is not None and r == last[(gid, ore, w)] + 1:
                last[(gid, ore, w)] = r
                continue            # only the first round of an episode is listed
            last[(gid, ore, w)] = r
            print("- %s %s %s ore %d,%d w=%d r=%d: ga=%s na=%s da=%s detail=%s" % (gid, team[:14], mp, ore[0], ore[1], w, r, ga, na, da, dt))
    # ---- harm: arm (pkg1log) vs the P5-off counterfactual (nop5log), cf.py's react runs
    print("\n## harm (cf.py: PKG1 vs PKG1_NOP5, same game, react from min r_div - 1; one line per skip episode)\n")
    harm = collections.Counter()
    for f in sorted(x for x in glob.glob(os.path.join(HERE, "runs", "cf_*.json"))):
        g = json.load(open(f))
        pr = (g.get("pairs") or {}).get("nop5")
        if not pr or pr.get("react_from") is None:
            continue
        gid = g["gid"][:8] + g["gid"][-2:]
        wk = os.path.join(WORK, g["gid"])
        pa, pb = os.path.join(wk, pr["arm_replay"]), os.path.join(wk, pr["cf_replay"])
        A, B = parse(pa[:-len(".replay26")] + ".err"), parse(pb[:-len(".replay26")] + ".err")
        eps, last = [], {}
        for x, y, w, r in sorted(A["skip"], key=lambda t: (int(t[3]))):
            k = ((int(x), int(y)), int(w))
            if last.get(k) is None or int(r) > last[k] + 1:
                eps.append((k[0], k[1], int(r)))
            last[k] = int(r)
        cands, need = [], set()
        for ore, w, r in eps:
            harm["episodes"] += 1
            gv = [int(gr) for gr, gx, gy, gw in B["give"] if (int(gx), int(gy)) == ore and int(gw) == w and r <= int(gr) <= r + 150]
            if not gv:
                print("- %s %s episode ore %d,%d w=%d from r%d: the counterfactual did not give the ore to that worker within 150 rounds" % (gid, g["team"][:14], ore[0], ore[1], w, r))
                continue
            harm["cf_gave_same_worker"] += 1
            rg = gv[0]
            ts = list(range(rg + 5, rg + 151, 5))
            cands.append((ore, w, r, rg, ts))
            need.update([rg - 1] + ts)
        if cands:
            ra, rb = reach_at(pa, g["seat"], sorted(need)), reach_at(pb, g["seat"], sorted(need))
            for ore, w, r, rg, ts in cands:
                if ore in rb.get(rg - 1, set()):
                    print("- %s %s episode ore %d,%d w=%d from r%d: cf gave r%d, the H was already connected then (no reconnect)" % (gid, g["team"][:14], ore[0], ore[1], w, r, rg))
                    continue
                gives_a = [int(gr) for gr, gx, gy, gw in A["give"] if (int(gx), int(gy)) == ore and int(gr) >= r]
                hit = [t for t in ts if t in rb and ore in rb[t] and ore not in ra.get(t, set()) and not any(ga <= t for ga in gives_a)]
                cf_conn = [t for t in ts if t in rb and ore in rb[t]]
                if cf_conn:
                    harm["cf_reconnected"] += 1
                if hit:
                    harm["HARM"] += 1
                print("- %s %s episode ore %d,%d w=%d from r%d: cf gave r%d; cf H connected at sampled rounds %s; arm gave the ore at %s; HARM=%s%s" % (
                    gid, g["team"][:14], ore[0], ore[1], w, r, rg, cf_conn[:3] or "none", gives_a[:2] or "never", bool(hit), (" first r%d" % hit[0]) if hit else ""))
    print("\nharm totals: " + ", ".join("%s %d" % x for x in sorted(harm.items())))


if __name__ == "__main__":
    main()
