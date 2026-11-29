"""Item 6 (ㄴ): C3 on the 70 server games of window v28 = PKG3 (docs/selection-argument-12.md 12.4, 12.5, 13.2): the thrown mine deaths of our builders,
the exposure and the known-launcher facts, read from the record run rec_pkg3log (identical to the server game unless a divergence is listed; DL lines before
the divergence only) with the replay truth of that run; and, for the base, the same counts on the v20 holdn window (base26 = v20; replays from the server).
  known (DL)    a builder u knows launcher L from its `DL pkg3 lau known` line (round r_k, tile of L): known at every turn r >= r_k (v28 only);
  known (truth) the 12.5 definition: L alive at r, born <= r - 2, inside u's own vision (r2 20) after one of u's turns in [born, r - 1] (both samples);
  A   builder-rounds that end at Chebyshev 1 of a known launcher; A1 followed by a throw next round; X exposure (ends within Chebyshev 3 of a known launcher);
  T_all / T_known   thrown mine deaths (a mine victim that jumped more than one step); with a known launcher beside the tile at r - 1;
  classes       new (every launcher beside at r - 1 born >= r - 2), known, unseen, none (nothing beside at r - 1; y3 candidate: a launcher born after u at Chebyshev 2
                of u's tile at r - 1), and the builder-older-than-all-launchers flag; y4 (`lau noexit` of u in r - 1), y5 (`lau forced`, split by mandatory / optional branch).
Counts only. Non-oresund games only (as the base counts). Held-out and forbidden maps refused before decoding.
  FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-arg12-material/c3n28.py > experiments/2026-11-27-arg12-material/c3n28_log.txt"""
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
MANDATORY = ("task", "defend", "emergency", "ld", "hold", "squad")


def counts(path, S, E, known_dl=None, dl_lines=None):
    """known_dl: {(u, launcher xy): r_k} (v28) or None (truth only)."""
    g = SC.Game(path)
    R = g.R
    lau = [l for l in g.life if l["team"] == E and l["kind"] == "launcher"]
    seen_by = {}     # (u, launcher id) -> first round the launcher was inside u's vision

    def kn_truth(u, l, r):
        return l["born"] <= r - 2 and seen_by.get((u, l["id"]), 10 ** 9) <= r - 1

    def kn_dl(u, l, r):
        if known_dl is None:
            return None
        rk = known_dl.get((u, (l["x"], l["y"])))
        return rk is not None and rk <= r
    out = collections.Counter()
    brs = collections.defaultdict(list)
    A_rows = []
    for u in g.bots[S]:
        uid = u["id"]
        pos = g.bpos.get(uid, {})
        for r in sorted(pos):
            if r > R:
                break
            p = pos[r]
            # vision update after this turn (a turn's end position)
            for l in lau:
                if g.alive(l, r) and (l["x"] - p[0]) ** 2 + (l["y"] - p[1]) ** 2 <= 20:
                    seen_by.setdefault((uid, l["id"]), r)
            for l in lau:
                if not g.alive(l, r):
                    continue
                q = (l["x"], l["y"])
                d = cheb(p, q)
                for tag, fn in (("truth", kn_truth), ("dl", kn_dl)):
                    k = fn(uid, l, r)
                    if not k:
                        continue
                    if d <= 3:
                        out["X_" + tag] += 1
                        out["X150_" + tag] += r <= 150
                    if d == 1:
                        out["A_" + tag] += 1
                        out["A150_" + tag] += r <= 150
                        nx = pos.get(r + 1)
                        thrown = (nx is not None and abs(nx[0] - p[0]) + abs(nx[1] - p[1]) > 1) or u["died"] == r + 1
                        out["A1_" + tag] += thrown
                        if tag == "dl":
                            A_rows.append((uid, r, q, thrown))
    # thrown mine deaths
    deaths = []
    for e in g.ev:
        if e[1] != "mine":
            continue
        r, vid, mp_ = e[0], e[3], (e[4], e[5])
        v = g.byid.get(vid)
        if not v or v["team"] != S or v["kind"] != "builder_bot":
            continue
        pos = g.bpos[vid]
        prev = pos.get(r - 1)
        if prev is None or abs(prev[0] - mp_[0]) + abs(prev[1] - mp_[1]) <= 1:
            continue
        side = [l for l in lau if g.alive(l, r - 1) and cheb((l["x"], l["y"]), prev) <= 1]
        d = {"r": r, "u": vid, "prev": list(prev)}
        if not side:
            d["cls"] = "none"
            younger = [l for l in lau if g.alive(l, r) and cheb((l["x"], l["y"]), prev) == 2 and l["born"] > v["born"]]
            d["y3_candidate"] = bool(younger)
            d["known_truth"] = d["known_dl"] = False
        else:
            d["older"] = all(v["born"] < l["born"] for l in side)
            if all(l["born"] >= r - 2 for l in side):
                d["cls"] = "new"
            else:
                kt = any(kn_truth_at(g, lau, vid, l, r) for l in side if l["born"] <= r - 2)
                d["cls"] = "known" if kt else "unseen"
            d["known_truth"] = any(kn_truth_at(g, lau, vid, l, r) for l in side)
            d["known_dl"] = bool(known_dl is not None and any(kn_dl(vid, l, r - 1) for l in side))
        deaths.append(d)
    return out, deaths, A_rows


def kn_truth_at(g, lau, uid, l, r):
    """The 12.5 definition at the turn r - 1 (the throw is in round r): born <= r - 2 and inside u's vision after a turn in [born, r - 2]."""
    if l["born"] > r - 2:
        return False
    pos = g.bpos.get(uid, {})
    for q in range(l["born"], r - 1):
        p = pos.get(q)
        if p is not None and (l["x"] - p[0]) ** 2 + (l["y"] - p[1]) ** 2 <= 20 and g.alive(l, q):
            return True
    return False


def one_v28(gid):
    g0 = L.games()[gid]
    G.refuse_holdout(g0["path"], g0["map"], g0["team_id"])
    G.refuse_holdout(g0["path"], g0["map"], L.common.OUR_ID)
    assert g0["map"] not in L.common.SEEN_FORBID
    r = L.runs()[gid]
    cut = r["identity_pkg3log"]["first_divergence_vs_server"]
    w = L.wdir(gid)
    ls = L.dl(os.path.join(w, "rec_pkg3log.err"), cut)
    kd = {}
    for k, rr, who, u, xy, kv, rest in ls:
        if k == "lau known":
            kd.setdefault((u, xy), rr)
    c, deaths, A_rows = counts(os.path.join(w, "rec_pkg3log.replay26"), g0["seat"], g0["opp_side"], kd)
    noexit = {(u, rr) for k, rr, who, u, xy, kv, rest in ls if k == "lau noexit"}
    forced = collections.defaultdict(list)
    for k, rr, who, u, xy, kv, rest in ls:
        if k == "lau forced":
            forced[(u, rr)].append(kv.get("br"))
    # explained / unexplained known-launcher-adjacent builder-rounds
    A_unexp = []
    for (uid, rr, q, thrown) in A_rows:
        if (uid, rr) in noexit:
            lab = "y4"
        elif any(b in MANDATORY or b is None for b in forced.get((uid, rr), [])):
            lab = "y5_mandatory"
        elif forced.get((uid, rr)):
            lab = "y5_optional"
        else:
            lab = None
        if lab is None or lab == "y5_optional":
            A_unexp.append((uid, rr, list(q), thrown, lab))
        c["A_lab_" + (lab or "none")] += 1
    for d in deaths:
        u, rr = d["u"], d["r"]
        d["y4"] = (u, rr - 1) in noexit or (u, rr) in noexit
        fb = forced.get((u, rr - 1), []) + forced.get((u, rr), [])
        d["y5"] = ("mandatory" if any(b in MANDATORY or b is None for b in fb) else "optional") if fb else None
    return {"gid": gid, "team": g0["team"], "map": g0["map"], "cut": cut, "counts": dict(c), "deaths": deaths, "A_unexplained": A_unexp,
            "lau_lines": dict(collections.Counter(k for k, *_ in ls if k.startswith("lau "))),
            "forced_br": dict(collections.Counter(b for v in forced.values() for b in v))}


def one_win(sel):
    G.refuse_holdout(sel["path"], sel["map"], sel["opp_id"])
    G.refuse_holdout(sel["path"], sel["map"], L.common.OUR_ID)
    assert sel["map"] not in L.common.SEEN_FORBID
    c, deaths, _ = counts(sel["path"], sel["seat"], SC.other(sel["seat"]), None)
    return {"team": sel["opp_name"], "map": sel["map"], "counts": dict(c), "deaths": deaths}


def agg(rows, teams):
    out = {}
    for t in ["total"] + list(teams):
        sel = [x for x in rows if t == "total" or x["team"] == t]
        c = collections.Counter()
        cls = collections.Counter()
        for x in sel:
            c.update(x["counts"])
            for d in x["deaths"]:
                cls[d["cls"]] += 1
                cls["T_known_truth"] += d["known_truth"]
                cls["T_known_dl"] += d.get("known_dl", False)
                cls["y4"] += d.get("y4", False)
                cls["y5_mandatory"] += d.get("y5") == "mandatory"
                cls["y5_optional"] += d.get("y5") == "optional"
                cls["y3_candidate"] += bool(d.get("y3_candidate"))
                cls["older_all"] += bool(d.get("older"))
                cls["le150"] += d["r"] <= 150
        out[t] = {"games": len(sel), "counts": dict(c), "T_all": sum(len(x["deaths"]) for x in sel), "classes": dict(cls)}
    return out


def main():
    rs = L.runs()
    ids = [gid for gid, r in sorted(rs.items()) if not r.get("refused") and not r.get("error") and r["map"] != "oresund"]
    print("$ FLORENT_SCRATCH=$F python3 -I experiments/2026-11-27-arg12-material/c3n28.py (%d v28 non-oresund games)" % len(ids), flush=True)
    with Pool(3) as p:
        v28 = p.map(one_v28, ids)
        wins = [s for s in json.load(open(os.path.join(ROOT, "experiments", "2026-11-27-arg12-review", "games_windows.json"))) if s["version"] == 20 and s["map"] != "oresund"]
        v20 = p.map(one_win, wins)
    json.dump({"v28": v28, "v20": v20}, open(os.path.join(HERE, "c3n28.json"), "w"), indent=1, default=list)
    for name, rows, teams in (("v28 (PKG3)", v28, L.common.TEN), ("v20 holdn window (base26)", v20, L.common.PINNED)):
        print("\n## %s" % name)
        ag = agg(rows, teams)
        hdr = ("opponent", "games", "A known-adjacent (truth)", "A (DL)", "A1 thrown next (DL)", "X exposure (truth)", "X (DL)", "T_all", "T_known (truth)", "T_known (DL)",
               "T_known/100X (truth)", "T_known/100X (DL)", "new", "known", "unseen", "none", "none y3-cand", "older than all", "<=r150", "y4", "y5 mand.", "y5 opt.")
        trs = []
        for t, a in ag.items():
            c, k = a["counts"], a["classes"]
            tk, xt = k.get("T_known_truth", 0), c.get("X_truth", 0)
            td, xd = k.get("T_known_dl", 0), c.get("X_dl", 0)
            trs.append((t, a["games"], c.get("A_truth", 0), c.get("A_dl", 0), c.get("A1_dl", 0), xt, xd, a["T_all"], tk, td,
                        "%.2f" % (100.0 * tk / xt) if xt else "-", "%.2f" % (100.0 * td / xd) if xd else "-", k.get("new", 0), k.get("known", 0), k.get("unseen", 0), k.get("none", 0),
                        k.get("y3_candidate", 0), k.get("older_all", 0), k.get("le150", 0), k.get("y4", 0), k.get("y5_mandatory", 0), k.get("y5_optional", 0)))
        print(L.table(hdr, trs))
    print("\nA (DL) labels in v28 (builder-rounds at Chebyshev 1 of a known launcher): %s" % dict(sum((collections.Counter({k: v for k, v in x["counts"].items() if k.startswith("A_lab_")}) for x in v28), collections.Counter())))
    print("unexplained A rounds (no y4/y5-mandatory label): %s" % [(x["gid"][:8] + x["gid"][-2:], x["team"], a) for x in v28 for a in x["A_unexplained"]])
    print("divergent record runs (cut): %s" % [(x["gid"][:8] + x["gid"][-2:], x["cut"]) for x in v28 if x["cut"] is not None])


if __name__ == "__main__":
    main()
