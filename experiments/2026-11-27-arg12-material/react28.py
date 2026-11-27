"""Item 7 (docs/selection-argument-12.md 7.5, 12.9) and the C1 reach (12.8) over the 70 server games of window v28 = PKG3, from the record run rec_pkg3log (record puppet; the server game
unless a divergence is listed: DL lines and facts before it only) and its replay truth:
  R1 spike lifetimes of our raid/pass spikes (b <= 150), enemy heals on K tiles in [b, b + 9] (all spikes), our spikes killed by what;
  R2 raiders (builders that placed a C1/C2 spike or are named by `raid start`): death round and cause (thrown mine / walked mine / spike / turret / builder / other), enemy launchers born
     within Chebyshev 2 of the raider's tile at the round before, the raider's attacks on enemy mines (mine clearing);
  R3 enemy offensive spikes against us (<= r150, the arg12-fix definition: our chain building beside it at b - 1) per game, against the v20 holdn window (pinned five, same maps);
  R4 rebuild gap: rounds from the death of a K building (killed by our spike) to the first new building of the same kind on the same tile (none by game end counted apart);
  12.9 tests: named games whose raider ended `dead` before r150 with a `raid target` in the 10 rounds before; `kind=cut|ring` gain per spike (from cf28.json); the raider death causes.
  C1 reach: named games, first raid spike, name -> first spike rounds, end reason before the first spike, `ti` pause rounds.
  FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-arg12-material/react28.py > experiments/2026-11-27-arg12-material/react28_log.txt  (react28.json)"""
import collections, json, os, sys
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib28 as L  # noqa: E402
ROOT = L.common.ROOT
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-26-arg11-count"))
import graphfeat as G  # noqa: E402
import spike_count as SC  # noqa: E402

SC.RMAX = 1000
cheb = SC.cheb
CHAIN = ("harvester", "conveyor", "splitter")


def off_spikes(g, S, E, rmax=150):
    """Offensive spikes of E against S (S chain building at Chebyshev 1 at b - 1), born <= rmax."""
    out = []
    for sp in g.life:
        if sp["team"] != E or sp["kind"] != "spike" or sp["born"] > rmax:
            continue
        t, b = (sp["x"], sp["y"]), sp["born"]
        K = [l for l in g.life if l["team"] == S and l["kind"] in CHAIN and g.alive(l, b - 1) and cheb((l["x"], l["y"]), t) == 1]
        if K:
            out.append((b, t))
    return out


def death_cause(g, l, S, E):
    d = l["died"]
    if d is None:
        return None
    pos = g.bpos.get(l["id"], {})
    mr = g.mine_v.get(l["id"])
    if mr is not None and d - 1 <= mr <= d:
        prev = pos.get(d - 1)
        mv = [e for e in g.ev if e[1] == "mine" and e[3] == l["id"]]
        if mv and prev is not None and abs(prev[0] - mv[0][4]) + abs(prev[1] - mv[0][5]) > 1:
            return "mine_thrown"
        return "mine_walked"
    if l["id"] in g.pit:
        return "pit"
    p = pos.get(d - 1) or (pos[max(pos)] if pos else (l["x"], l["y"]))
    return g.cause(d, l["id"], S, p[0], p[1])


def one(args):
    gid, cut = args
    g0 = L.games()[gid]
    G.refuse_holdout(g0["path"], g0["map"], g0["team_id"])
    G.refuse_holdout(g0["path"], g0["map"], L.common.OUR_ID)
    assert g0["map"] not in L.common.SEEN_FORBID
    w = L.wdir(gid)
    ls = L.dl(os.path.join(w, "rec_pkg3log.err"), cut)
    g = SC.Game(os.path.join(w, "rec_pkg3log.replay26"))
    S, E = g0["seat"], g0["opp_side"]
    R = g.R if cut is None else min(g.R, cut)
    out = {"gid": gid, "team": g0["team"], "map": g0["map"], "cut": cut}
    # off spikes of the opponent against us (<= r150)
    out["enemy_off_spikes_150"] = len(off_spikes(g, E, E, 0)) if False else len(off_spikes(g, S, E, 150))
    # our spikes
    sp_rows = []
    for k, rr, who, u, xy, kv, rest in ls:
        if k in ("raid spike", "pass spike") and rr <= 150:
            sp_rows.append((("C1" if k == "raid spike" else "C2"), rr, xy, u, kv.get("kind")))
    spk = []
    heal_k = collections.Counter()
    gaps = []
    for part, b, t, u, kind in sp_rows:
        sl = [s for s in g.life if s["team"] == S and s["kind"] == "spike" and (s["x"], s["y"]) == t and s["born"] == b]
        l = sl[0] if sl else None
        life = None if l is None or l["died"] is None else l["died"] - b
        cause = None
        if l is not None and l["died"] is not None:
            cause = g.cause(l["died"], l["id"], S, l["x"], l["y"])
        K = [m for m in g.life if m["team"] == E and m["kind"] in CHAIN and g.alive(m, b - 1) and cheb((m["x"], m["y"]), t) == 1]
        nh = sum(1 for r in range(b, min(R, b + 9) + 1) for (ht, hx, hy, hid) in g.heals.get(r, []) if ht == E and any((m["x"], m["y"]) == (hx, hy) for m in K))
        heal_k[part] += nh
        for m in K:
            if m["died"] is not None and b <= m["died"] <= b + 9 and g.cause(m["died"], m["id"], E, m["x"], m["y"]) == "spike":
                rb = [x["born"] for x in g.life if x["team"] == E and x["kind"] == m["kind"] and (x["x"], x["y"]) == (m["x"], m["y"]) and x["born"] >= m["died"]]
                gaps.append((part, (min(rb) - m["died"]) if rb else None))
        spk.append({"part": part, "b": b, "t": list(t), "kind": kind, "life": life, "died": l["died"] if l else None, "cause": cause, "heal_K_b_b9": nh, "u": u})
    out["spikes"] = spk
    out["rebuild_gaps"] = gaps
    out["heal_K"] = dict(heal_k)
    # raiders
    raiders = {}
    for k, rr, who, u, xy, kv, rest in ls:
        if k == "raid start" and u not in raiders:
            raiders[u] = "C1"
    for part, b, t, u, kind in sp_rows:
        raiders.setdefault(u, part)
    rr_rows = []
    for u, part in raiders.items():
        l = g.byid.get(u)
        if l is None:
            continue
        cause = death_cause(g, l, S, E)
        d = l["died"]
        pos = g.bpos.get(u, {})
        lau_new = 0
        if d is not None:
            for q in range(max(0, d - 4), d + 1):
                p = pos.get(q - 1)
                if p is None:
                    continue
                for m in g.life:
                    if m["team"] == E and m["kind"] == "launcher" and m["born"] == q and cheb((m["x"], m["y"]), p) <= 2:
                        lau_new += 1
        mine_attacks = 0
        for r in range(l["born"], (d if d is not None else R) + 1):
            for (at, tx, ty, aid) in g.attacks.get(r, []):
                if aid == u:
                    b_ = g.bld((tx, ty), r)
                    if b_ is not None and b_["kind"] == "mine" and b_["team"] == E:
                        mine_attacks += 1
        rr_rows.append({"u": u, "part": part, "born": l["born"], "died": d, "cause": cause, "launcher_born_beside_last4": lau_new, "mine_attacks": mine_attacks})
    out["raiders"] = rr_rows
    # C1 reach
    names = [(rr, kv.get("n")) for k, rr, who, u, xy, kv, rest in ls if k == "raid name"]
    first_sp = min((rr for k, rr, who, u, xy, kv, rest in ls if k == "raid spike"), default=None)
    ends = [(k, rr, kv.get("why")) for k, rr, who, u, xy, kv, rest in ls if k in ("raid end", "raid closed", "raid stop")]
    out["c1"] = {"name": names[0][0] if names else None, "first_spike": first_sp, "ends": ends,
                 "ti_pauses": [rr for k, rr, who, u, xy, kv, rest in ls if k == "raid pause" and kv.get("why") == "ti"],
                 "targets_rounds": [rr for k, rr, who, u, xy, kv, rest in ls if k == "raid target"]}
    # dead before r150 with a target in the 10 rounds before
    dead = [rr for (k, rr, why) in ends if k == "raid end" and why == "dead"]
    dead_rows = [x for x in rr_rows if x["part"] == "C1" and x["died"] is not None and x["died"] <= 150]
    out["c1"]["dead_lt150"] = bool(dead_rows)
    out["c1"]["dead_round"] = dead_rows[0]["died"] if dead_rows else None
    out["c1"]["target_within10"] = bool(dead_rows and any(dead_rows[0]["died"] - 10 <= t_ <= dead_rows[0]["died"] for t_ in out["c1"]["targets_rounds"]))
    out["c1"]["end_reason_before_first_spike"] = [(k, rr, why) for (k, rr, why) in ends if first_sp is None or rr <= first_sp][:3]
    return out


def main():
    rs = L.runs()
    work = [(gid, r["identity_pkg3log"]["first_divergence_vs_server"]) for gid, r in sorted(rs.items()) if not r.get("refused") and not r.get("error")]
    print("$ FLORENT_SCRATCH=$F python3 -I experiments/2026-11-27-arg12-material/react28.py (%d games)" % len(work), flush=True)
    with Pool(3) as p:
        res = p.map(one, work)
        wins = [s for s in json.load(open(os.path.join(ROOT, "experiments", "2026-11-27-arg12-review", "games_windows.json"))) if s["version"] == 20 and s["map"] != "oresund"]
        v20 = p.map(win_one, wins)
    json.dump({"v28": res, "v20": v20}, open(os.path.join(HERE, "react28.json"), "w"), indent=1, default=list)
    print("\n## R3: enemy offensive spikes against us (<= r150) per game, non-oresund")
    rows = []
    for t in L.common.TEN:
        a = [x["enemy_off_spikes_150"] for x in res if x["team"] == t and x["map"] != "oresund"]
        b = [x["n"] for x in v20 if x["team"] == t]
        rows.append((t, len(a), sum(a), "%.2f" % (sum(a) / float(len(a))) if a else "-", len([1 for x in a if x]), len(b) or "-", sum(b) if b else "-", "%.2f" % (sum(b) / float(len(b))) if b else "-", len([1 for x in b if x]) if b else "-"))
    for lab, teams in (("pinned five", L.common.PINNED), ("other five", L.common.OTHERS)):
        a = [x["enemy_off_spikes_150"] for x in res if x["team"] in teams and x["map"] != "oresund"]
        b = [x["n"] for x in v20 if x["team"] in teams]
        rows.append((lab, len(a), sum(a), "%.2f" % (sum(a) / float(len(a))) if a else "-", len([1 for x in a if x]), len(b) or "-", sum(b) if b else "-", "%.2f" % (sum(b) / float(len(b))) if b else "-", len([1 for x in b if x]) if b else "-"))
    print(L.table(("opponent", "v28 games", "v28 spikes", "v28 per game", "v28 games with >=1", "v20 games", "v20 spikes", "v20 per game", "v20 games with >=1"), rows))
    for part in ("C1", "C2"):
        print("\n## R1/R4 %s spikes (b <= 150), all ten opponents" % part)
        rows = []
        for lab, teams in (("pinned five", L.common.PINNED), ("other five", L.common.OTHERS), ("all", L.common.TEN)):
            sp = [s for x in res if x["team"] in teams for s in x["spikes"] if s["part"] == part]
            lifes = [s["life"] for s in sp if s["life"] is not None]
            alive = [s for s in sp if s["life"] is None]
            gp = [g_ for x in res if x["team"] in teams for (p_, g_) in x["rebuild_gaps"] if p_ == part]
            gv = [g_ for g_ in gp if g_ is not None]
            causes = collections.Counter(s["cause"] for s in sp if s["life"] is not None)
            rows.append((lab, len(sp), len(lifes), L.med(lifes), len([1 for v in lifes if v < 40]), len(alive), sum(x["heal_K"].get(part, 0) for x in res if x["team"] in teams), len([1 for x in res if x["team"] in teams and x["heal_K"].get(part, 0)]),
                         dict(causes), len(gp), len(gv), L.med(gv)))
        print(L.table(("group", "spikes", "died", "life median (rounds, died only)", "life < 40", "alive at end", "enemy heals on K tiles [b,b+9]", "games with a heal", "death causes", "K killed", "rebuilt", "rebuild gap median"), rows))
        rows = []
        for t in L.common.TEN:
            sp = [s for x in res if x["team"] == t for s in x["spikes"] if s["part"] == part]
            lifes = [s["life"] for s in sp if s["life"] is not None]
            rows.append((t, len(sp), len(lifes), L.med(lifes), len([1 for v in lifes if v < 40]), sum(x["heal_K"].get(part, 0) for x in res if x["team"] == t), dict(collections.Counter(s["cause"] for s in sp if s["life"] is not None))))
        print("\nper opponent:\n" + L.table(("opponent", "spikes", "died", "life median", "life < 40", "heals", "causes"), rows))
    print("\n## R2 raiders (C1 and C2 builders)")
    rows = []
    for lab, teams in (("pinned five", L.common.PINNED), ("other five", L.common.OTHERS), ("all", L.common.TEN)):
        rr_ = [r_ for x in res if x["team"] in teams for r_ in x["raiders"]]
        c1 = [r_ for r_ in rr_ if r_["part"] == "C1"]
        rows.append((lab, len(c1), len([1 for r_ in c1 if r_["died"] is not None]), dict(collections.Counter(r_["cause"] for r_ in c1 if r_["died"] is not None)), sum(r_["launcher_born_beside_last4"] for r_ in c1), sum(r_["mine_attacks"] for r_ in c1),
                     len(rr_) - len(c1), len([1 for r_ in rr_ if r_["part"] == "C2" and r_["died"] is not None])))
    print(L.table(("group", "C1 raiders", "died", "death causes", "enemy launchers born beside in the last 4 rounds", "mine attacks of the raiders", "C2 builders", "C2 builders died"), rows))
    rows = []
    for t in L.common.TEN:
        rr_ = [r_ for x in res if x["team"] == t for r_ in x["raiders"]]
        c1 = [r_ for r_ in rr_ if r_["part"] == "C1"]
        rows.append((t, len(c1), dict(collections.Counter(r_["cause"] for r_ in c1 if r_["died"] is not None)), sum(r_["launcher_born_beside_last4"] for r_ in c1), sum(r_["mine_attacks"] for r_ in c1)))
    print("\nper opponent (C1 raiders):\n" + L.table(("opponent", "raiders", "death causes", "launchers born beside", "mine attacks"), rows))
    print("\n## 12.9 pre-registered tests")
    for lab, teams in (("pinned five", L.common.PINNED), ("other five", L.common.OTHERS), ("all", L.common.TEN)):
        sel = [x for x in res if x["team"] in teams and x["c1"]["name"] is not None]
        d = [x for x in sel if x["c1"]["dead_lt150"]]
        dt = [x for x in d if x["c1"]["target_within10"]]
        print("%s: named games %d; raider dead before r150 %d; and a `raid target` within the 10 rounds before %d (half of named: %.1f)" % (lab, len(sel), len(d), len(dt), len(sel) / 2.0))
    print("\n## C1 reach (named games, non-oresund)")
    rows = []
    for lab, teams in (("pinned five", L.common.PINNED), ("other five", L.common.OTHERS), ("all", L.common.TEN)):
        sel = [x for x in res if x["team"] in teams and x["map"] != "oresund" and x["c1"]["name"] is not None]
        fs = [x for x in sel if x["c1"]["first_spike"] is not None]
        reach = [x["c1"]["first_spike"] - x["c1"]["name"] for x in fs]
        sp150 = [x for x in fs if x["c1"]["first_spike"] <= 150]
        nofs = [x for x in sel if x["c1"]["first_spike"] is None]
        endr = collections.Counter(((e[0].split()[-1] + ":" + str(e[2])) if x["c1"]["ends"] else "-") for x in nofs for e in (x["c1"]["ends"][:1] or [("-", 0, "")]))
        rows.append((lab, len(sel), len(fs), len(sp150), L.med(reach), L.med([x["c1"]["name"] for x in sel]), dict(endr), sum(len(x["c1"]["ti_pauses"]) for x in sel)))
    print(L.table(("group", "named games", "with a first raid spike", "first spike <= r150", "name -> first spike median", "name round median", "first end among games with no spike", "ti-pause rounds (changes)"), rows))


def win_one(sel):
    G.refuse_holdout(sel["path"], sel["map"], sel["opp_id"])
    G.refuse_holdout(sel["path"], sel["map"], L.common.OUR_ID)
    assert sel["map"] not in L.common.SEEN_FORBID
    g = SC.Game(sel["path"])
    S = sel["seat"]
    E = SC.other(S)
    return {"team": sel["opp_name"], "map": sel["map"], "n": len(off_spikes(g, S, E, 150))}


if __name__ == "__main__":
    main()
