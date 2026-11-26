"""Check 3 and check 5 of docs/build-pkg2-2026-11-26.md (counts only, no verdict): on the counted PKG2 run of each of the 35
games (run2.py pair "p": the pkg2log react run from FROM, or the record run when neither arm left the server game).
  check 3: r_part (the first round PKG2 and PKG2_BASE differ before the same puppet) against the first `DL pkg2` line of the
           arm run (any kind; and the first that acts: ring mine / ring job / mine_yield / rekill open);
  check 5: ring starts and ends by reason, mines laid (early ones apart), job rounds by kind (13.5: the turns the ring took,
           walking and ring_early included, pauses not), pause rounds by branch, mine_yield, gun_blocked, rekill open / skip
           by reason, abandoned early rings (13.4 B7: ended with the harvester never seen and >= 1 early mine), rings open at
           the game's end; and the misfires of argument 11 7.1 against the replay truth (truth.py):
    m1  a mine of ours placed on a tile that is not on the 8-ring of the ore of a live `DL pkg2 ring` of that builder (or
        with no `ring mine` line for it; or that ore is not titanium on the map)
    m2  a ring mine placed while the ring's harvester had stood in truth and stood no more, the ore in the placer's vision
        (r^2 <= 20, docs/florent-docs.md:1366); early mines of a harvester never built are B7, not m2
    m3  our build blocked by our own mine: a V3LOG `replan` with `tile k=7` that the terrain does not explain (a conveyor job on
        ore, a harvester job off ore, a wall: those replan in every arm), or a `buildfail` on a tile holding our mine in
        truth; e12 apart: a `mine_yield` whose tile holds no building of ours at the end of that round
    m4  a `ring start` whose ore is not titanium on the map
    n1  a `rekill open` while an enemy spike stood on the tile's 8 neighbours (truth at r-1 and at r: strict = both, loose =
        either)
    n2  a `rekill open` while our harvester or an enemy building stood on the tile (same two states)
    n3  two `rekill open` lines (any builders) for one tile with no harvester of ours placed there in between
  exceptions: V3ERR lines and the V3 `errors` field (debug.report) of the counted run and of the PKG2_BASE run beside it.
  python3 -I experiments/2026-11-26-build-pkg2/count.py > experiments/2026-11-26-build-pkg2/count.md"""
import glob, json, os, re, sys
from collections import Counter, defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import truth  # noqa: E402

SCR = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/pkg2/srv"
RX = re.compile(r"^DL pkg2 (ring \w+|mine_yield|rekill \w+) r(\d+) b(\S+)@(\d+) u(\d+) (\d+),(\d+) ?(.*)$")
RXG = re.compile(r"^DL pkg2 gun_blocked r(\d+) t u(\d+) ")
KV = re.compile(r"(\w+)=(\S+)")
ACTS = ("ring mine", "ring job", "mine_yield", "rekill open")


def kv(s):
    return dict(KV.findall(s))


def parse(err):
    L, gun, v3err, rep_err, replan7, buildfail = [], 0, 0, 0, 0, []
    for l in err.splitlines():
        m = RX.match(l)
        if m:
            L.append({"what": m.group(1), "r": int(m.group(2)), "b": m.group(3), "u": int(m.group(5)),
                      "xy": (int(m.group(6)), int(m.group(7))), "kv": kv(m.group(8))})
            continue
        if RXG.match(l):
            gun += 1
        elif l.startswith("V3ERR"):
            v3err += 1
        elif l.startswith("V3 "):
            try:
                rep_err = max(rep_err, json.loads(l[3:]).get("errors", 0))
            except ValueError:
                pass
        elif l.startswith("V3LOG"):
            for mm in re.finditer(r"replan #\d+ ore=\(\d+,\d+\) tile k=7 e=(\d) job=(\w)", l):
                e, j = int(mm.group(1)), mm.group(2)
                # a replan that the tile's terrain makes in any arm (a conveyor on ore, a harvester off ore, a wall) is not
                # a block by my mine; only the ones the mine alone makes count
                if not (e in (2, 5) or (j == "c" and e in (3, 4)) or (j == "h" and e in (1, 2, 5))):
                    replan7 += 1
            for mm in re.finditer(r"buildfail \(.(\w).?, (\d+)", l):
                buildfail.append(l)
    return L, gun, v3err, rep_err, replan7, buildfail


def main():
    print("$ python3 -I experiments/2026-11-26-build-pkg2/count.py > experiments/2026-11-26-build-pkg2/count.md\n")
    runs = sorted(f for f in glob.glob(os.path.join(HERE, "runs", "*_game_*.json")))
    tot = Counter()
    ends = Counter()
    jobk = Counter()
    pausek = Counter()
    skipk = Counter()
    mis = Counter()
    misd = defaultdict(list)
    c3 = Counter()
    c3list = []
    dup = Counter()
    rows = []
    for f in runs:
        g = json.load(open(f))
        if "pairs" not in g:
            print("- %s: %s" % (g["gid"], g.get("refused") or g.get("error")))
            continue
        pp = g["pairs"]["p"]
        work = os.path.join(SCR, g["gid"])
        arm = os.path.join(work, pp["arm_run"])
        ref = os.path.join(work, pp["ref_run"])
        err = open(arm + ".err").read()
        L, gun, v3e, repe, replan7, bfail = parse(err)
        _, _, v3e_b, repe_b, _, _ = parse(open(ref + ".err").read())
        T = truth.Truth(arm + ".replay26")
        us = 0 if g["seat"] == "A" else 1
        them = 1 - us
        # ---- check 3
        fa = pp["arm_first"]
        rp = pp["r_part"]
        c3["games"] += 1
        rec = g["rec"]
        da, db = rec["pkg2log"]["r_div"], rec["baselog"]["r_div"]
        if da is not None and (db is None or da < db):
            # the record run of PKG2 left the server game before PKG2_BASE did: that must come from a package-2 line
            c3["rec_pkg2_first"] += 1
            fr = rec["pkg2log"]["first"]
            if fr["any"] is None or da < fr["any"][0]:
                c3["rec_r_div_before_first_line"] += 1
            if fr["act"] is None or da < fr["act"][0]:
                c3["rec_r_div_before_first_act"] += 1
        if rp is not None and fa["act"] is not None and rp > fa["act"][0]:
            c3list.append((g["gid"][:8] + g["gid"][-2:], rp, fa["act"]))
        if rp is not None:
            c3["diverged"] += 1
            if fa["any"] is None or rp < fa["any"][0]:
                c3["r_part_before_first_line"] += 1
            if fa["act"] is None or rp < fa["act"][0]:
                c3["r_part_before_first_act"] += 1
            if fa["act"] is not None and rp == fa["act"][0]:
                c3["r_part_eq_first_act"] += 1
        # ---- check 5: DL counts
        st = {}
        live = {}        # builder u -> current ring (start line)
        n_start = n_end = n_mine = n_early = n_job = n_pause = n_yield = n_open = 0
        early_abandoned = 0
        open_at_end = 0
        mine_lines = {}
        ring_by_u = defaultdict(list)    # u -> [(r0, r_end, O)]
        opens = []
        for d in L:
            w = d["what"]
            if w == "ring start":
                n_start += 1
                live[d["u"]] = d
                if T.env(*d["xy"]) != "ore_titanium":
                    mis["m4"] += 1
                    misd["m4"].append((g["gid"], d["r"], d["xy"]))
            elif w == "ring end":
                n_end += 1
                why = d["kv"].get("why")
                ends[why] += 1
                s = live.pop(d["u"], None)
                ring_by_u[d["u"]].append((s["r"] if s else None, d["r"], d["xy"]))
                if d["kv"].get("h") == "0" and int(d["kv"].get("early", 0)) > 0:
                    early_abandoned += 1
            elif w == "ring mine":
                n_mine += 1
                if d["kv"].get("early") == "1":
                    n_early += 1
                at = tuple(int(v) for v in d["kv"]["at"].split(","))
                mine_lines[(d["r"], at)] = d
            elif w == "ring job":
                n_job += 1
                jobk[d["kv"].get("kind")] += 1
            elif w == "ring pause":
                n_pause += 1
                pausek[d["kv"].get("why")] += 1
            elif w == "mine_yield":
                n_yield += 1
                b = T.at(d["xy"][0], d["xy"][1], d["r"])
                if not b or b[1] != us:
                    mis["e12_yield_unbuilt"] += 1
                    misd["e12_yield_unbuilt"].append((g["gid"], d["r"], d["xy"]))
            elif w == "rekill open":
                n_open += 1
                opens.append(d)
            elif w == "rekill skip":
                skipk[d["kv"].get("why")] += 1
        for u, s in live.items():
            ring_by_u[u].append((s["r"], None, s["xy"]))
            open_at_end += 1
            gone = T.bot_gone.get(u)
            tot["open_dead" if gone is not None and gone < T.turns - 1 else "open_game_end"] += 1
        so = Counter(d["xy"] for d in L if d["what"] == "ring start")
        dup["ores_with_2plus_starts"] += sum(1 for v in so.values() if v > 1)
        dup["extra_starts"] += sum(v - 1 for v in so.values() if v > 1)
        # m1, m2 from truth: every mine of ours
        for (x, y), recs in T.blds.items():
            for r0, rr, kind, team, i in recs:
                if kind != "mine" or team != us:
                    continue
                d = mine_lines.get((r0, (x, y)))
                if d is None:
                    mis["m1"] += 1
                    misd["m1"].append((g["gid"], r0, (x, y), "no line"))
                    continue
                O = d["xy"]
                if max(abs(O[0] - x), abs(O[1] - y)) != 1 or T.env(*O) != "ore_titanium" or \
                        not any((a is None or a <= r0) and (e is None or e >= r0) and o == O for a, e, o in ring_by_u[d["u"]]):
                    mis["m1"] += 1
                    misd["m1"].append((g["gid"], r0, (x, y), "ring %s" % (O,)))
                # m2: the ring's harvester had stood and stands no more, the ore in the placer's vision
                hs = [h for h in T.blds.get(O, ()) if h[2] == "harvester" and h[3] == us and h[0] < r0]
                if d["kv"].get("early") != "1" or hs:
                    alive = T.at(O[0], O[1], r0 - 1)
                    if hs and not (alive and alive[0] == "harvester" and alive[1] == us):
                        p = T.bot_at(d["u"], r0 - 1)
                        if p is not None and (p[0] - O[0]) ** 2 + (p[1] - O[1]) ** 2 <= 20:
                            mis["m2"] += 1
                            misd["m2"].append((g["gid"], r0, (x, y), O))
                        else:
                            mis["m2_unseen"] += 1
        mis["m3_replan_k7"] += replan7
        for l in bfail:
            mm = re.search(r"buildfail \('(\w)', (\d+)", l)
            if mm:
                i = int(mm.group(2))
                xx, yy = i % T.W, i // T.W
                rr = int(re.search(r"r=(\d+)", l).group(1))
                b = T.at(xx, yy, rr - 1)
                if b and b[0] == "mine" and b[1] == us:
                    mis["m3_buildfail_own_mine"] += 1
                    misd["m3_buildfail_own_mine"].append((g["gid"], rr, (xx, yy)))
        # M2 misfires
        last_open = {}
        for d in opens:
            x, y = d["xy"]
            r = d["r"]
            sp = [bool(T.spikes_near(x, y, q, them)) for q in (r - 1, r)]
            if all(sp):
                mis["n1_strict"] += 1
                misd["n1_strict"].append((g["gid"], r, (x, y)))
            if any(sp):
                mis["n1_loose"] += 1
            bs = []
            for q in (r - 1, r):
                b = T.at(x, y, q)
                bs.append(bool(b and ((b[0] == "harvester" and b[1] == us) or b[1] == them)))
            if all(bs):
                mis["n2_strict"] += 1
                misd["n2_strict"].append((g["gid"], r, (x, y)))
            if any(bs):
                mis["n2_loose"] += 1
            if (x, y) in last_open:
                r1 = last_open[(x, y)]
                if not any(h[2] == "harvester" and h[3] == us and r1 <= h[0] <= r for h in T.blds.get((x, y), ())):
                    mis["n3"] += 1
                    misd["n3"].append((g["gid"], r1, r, (x, y)))
            last_open[(x, y)] = r
        row = {"gid": g["gid"], "team": g["team"], "map": g["map"], "r_part": rp, "first": fa, "starts": n_start, "ends": n_end,
               "mines": n_mine, "early": n_early, "job": n_job, "pause": n_pause, "yield": n_yield, "gun": gun, "open": n_open,
               "early_abandoned": early_abandoned, "open_at_end": open_at_end, "v3err": v3e, "rep_err": repe,
               "v3err_base": v3e_b, "rep_err_base": repe_b}
        rows.append(row)
        for k in ("starts", "ends", "mines", "early", "job", "pause", "yield", "gun", "open", "early_abandoned", "open_at_end",
                  "v3err", "rep_err", "v3err_base", "rep_err_base"):
            tot[k] += row[k]
        if n_start:
            tot["games_with_ring"] += 1
        if n_open:
            tot["games_with_open"] += 1
    print("## check 3 (first divergence PKG2 vs PKG2_BASE before the same puppet)\n")
    print(dict(c3))
    print("games where r_part is after the first acting line (the act changed nothing seen yet):", c3list)
    print("\n## per game\n")
    print("| game | opponent | map | r_part | first DL pkg2 (any / act) | starts | ends | mines (early) | job rounds | pause rounds | yield | gun_blocked | rekill open | early abandoned | open at end | V3ERR / errors (arm; base) |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        print("| %s | %s | %s | %s | %s / %s | %d | %d | %d (%d) | %d | %d | %d | %d | %d | %d | %d | %d/%d; %d/%d |" % (
            r["gid"][:8] + r["gid"][-2:], r["team"], r["map"], r["r_part"], r["first"]["any"], r["first"]["act"], r["starts"],
            r["ends"], r["mines"], r["early"], r["job"], r["pause"], r["yield"], r["gun"], r["open"], r["early_abandoned"],
            r["open_at_end"], r["v3err"], r["rep_err"], r["v3err_base"], r["rep_err_base"]))
    print("\n## totals\n")
    print(dict(tot))
    print("ring ends by reason:", dict(ends))
    print("job rounds by kind:", dict(jobk))
    print("pause rounds by branch:", dict(pausek))
    print("rekill skip lines by reason:", dict(skipk))
    print("ring starts on one ore more than once (a task given again after its ring ended; 7.1 흔들림):", dict(dup))
    print("\n## misfires (each must be 0; m2_unseen is the knowledge branch, counted apart)\n")
    for k in ("m1", "m2", "m2_unseen", "m3_replan_k7", "m3_buildfail_own_mine", "e12_yield_unbuilt", "m4", "n1_strict", "n1_loose",
              "n2_strict", "n2_loose", "n3"):
        print("- %s: %d %s" % (k, mis[k], misd[k][:6] if misd[k] else ""))
    print("EXIT 0")


if __name__ == "__main__":
    main()
