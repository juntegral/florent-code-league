"""Per-game facts of the 70 PKG4 server games (window v29; docs/selection-argument-13.md 7.1 as amended by 12.8, 12.9, 14.2, 7.2 (ㄴ), 12.4, 14.1,
7.6): one pass per game over the server replay (truth, lib13.truth) and the DL lines of the log copy's record run (pkg4log on the record puppet:
the identical game when the identity check is None). No verdict. Per game:
  K1   `cover mine` lines (round, tile, ti0, mc, hv), the first <= r150; m1 (tile no cover tile at Chebyshev 2 of a delivering line in [r-8, r-1]),
       m2 (a `DL task_drop` of ours on a tile with a standing K1 mine at that round, reasons listed), m3 (oresund K lines), m4 (`cover after` ti < hv),
       m5 (an enemy spike beside the mine tile at r-1 with the spike tile in core vision), repeated mines on one tile (and the death cause of the first
       mine's lifetime), `skip why=` values, `heard m=` (walk), `wait st=`;
  K2   `relink alert` lines, per first alert of a tile <= r150: live or dead upstream (count4.live_upstream), w1 (an enemy spike beside the tile at
       r-1 with the spike tile in core vision), w1' (the spike outside the vision), w2 (a building on the tile at r-1), w3 (the direction of a rebuilt
       conveyor against the lost one), `relink build` lines (ti0, ti), skip / refuse / end reasons;
  spikes   every enemy spike born <= r150 touching a live tile at rp - 1: tile, d = Chebyshev to our core, cover state, K1 mine history on the tile,
       cut facts (cutlib cuts with that spike), class n1 / n2 / n3 / n4 (7.2 (ㄴ), 12.6, the explained branches q ni ti sp rf wt as pre4.py), placer;
  scenes   (12.4) an enemy builder ends a turn orthogonally beside a standing K1 mine at s <= r150 after >= 5 rounds within Chebyshev 3 (one per builder
       and tile), n5 (same builder, a spike cutting the same entry <= 9 rounds after birth in (s, s+10]), n6 (any builder in (s, s+40], tile with no
       standing mine, entry meets), the (ii) fact (no spike cutting that entry in (s, s+10]); mine kills of enemy builders (R-MIN-08).
  FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-arg13-material/game13.py [--jobs 3] -> game13_rows.json, game13_log.txt"""
import argparse, json, os, sys
from collections import Counter
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib13 as L  # noqa: E402
common, G, cutlib, cheb, C = L.common, L.G, L.cutlib, L.cheb, L.C
W_LATE = 8


def analyze(job):
    g, j = job
    S = g["seat"]
    O = cutlib.other(S)
    w = os.path.join(L.WORK, "v29", g["gid"])
    err = os.path.join(w, "rec_pkg4log.err")
    res = {"gid": g["gid"], "opp": common.short(g["team"]), "map": g["map"], "seat": S, "match": g["match_id"][:8], "game": g["game"]}
    idn = j["identity_pkg4"][-1]
    res["id_ok"] = bool(idn["first_divergence"] is None and idn["result"][0] == idn["result"][1] and idn["rounds"][0] == idn["rounds"][1]
                        and j["identity_pkg4log"]["first_divergence_vs_server"] is None)
    dls = L.dl_lines(err)
    res["n_dl"] = len(dls)
    res["dl_kinds"] = dict(Counter("%s %s" % (d["k"], d["s"]) for d in dls))
    if g["map"] == "oresund":
        res["ore_lines"] = len(dls)
        return res
    ctx, per = L.truth(g["path"], S)
    core, block = ctx.core[S], ctx.block[S]

    def core_d(p):
        return min(cheb(p, q) for q in core)
    drops = L.task_drops(err)
    # ---------------------------------------------------------------- K1
    mines = [d for d in dls if d["k"] == "cover" and d["s"] == "mine"]
    after = [d for d in dls if d["k"] == "cover" and d["s"] == "after"]
    res["k1_mines"] = [[m["r"], list(m["xy"]), int(m["kv"].get("ti0", -1)), int(m["kv"].get("mc", -1)), int(m["kv"].get("hv", -1))] for m in mines]
    res["k1_mine150"] = any(m["r"] <= 150 for m in mines)
    res["k1_first_r"] = min([m["r"] for m in mines], default=None)
    m1, m5, m4 = [], [], 0
    for m in mines:
        r, T = m["r"], m["xy"]
        if r > L.HMAX:
            continue
        ok = core_d(T) == 2 and T not in block and any(T in per.get(rr, {}).get("cov_ns", ()) for rr in range(max(0, r - W_LATE), r))
        if not ok:
            nl = any(cheb(t, T) == 1 for rr in range(max(0, r - W_LATE), r) for t in per.get(rr, {}).get("live", ()))
            m1.append([r, list(T), core_d(T), T in block, bool(nl)])
        sp = [s for s in per.get(r - 1, {}).get("esp", ()) if cheb(s, T) <= 1]
        if sp:
            m5.append([r, list(T), [list(s) for s in sp], [bool(L.vis6(core, s)) for s in sp]])
    res["m1"], res["m5"] = m1, m5
    res["m4"] = sum(1 for a in after if int(a["kv"]["ti"]) < int(a["kv"]["hv"]))
    minelife = [l for l in ctx.life if l["team"] == S and l["kind"] == "mine"]

    def standing(T, r):
        return any((l["x"], l["y"]) == T and ctx.alive(l, r) for l in minelife)
    m2 = [[d["r"], list(d["xy"]), d["why"]] for d in drops if standing(d["xy"], d["r"])]
    res["m2"] = m2
    bytile = {}
    for m in mines:
        bytile.setdefault(m["xy"], []).append(m["r"])
    rep = []
    for T, rs in bytile.items():
        if len(rs) >= 2:
            ls = sorted([l for l in minelife if (l["x"], l["y"]) == T], key=lambda l: l["born"])
            why = []
            for l in ls[:-1]:
                if l["died"] is None:
                    why.append("alive")
                    continue
                c = ctx.cause(l["died"], l["id"], S, T[0], T[1])
                nxt_ours = [x for x in ctx.life if x["team"] == S and (x["x"], x["y"]) == T and x["kind"] != "mine" and l["died"] - 1 <= x["born"] <= l["died"] + 2]
                why.append("%s%s" % (c, "+ours_built" if nxt_ours else ""))
            rep.append({"tile": list(T), "rounds": rs, "death": why})
    res["k1_repeat"] = rep
    res["skips"] = dict(Counter("%s %s" % (d["k"], d["kv"].get("why", "")) for d in dls if d["s"] == "skip"))
    res["refuses"] = dict(Counter("%s %s" % (d["k"], d["kv"].get("why", "")) for d in dls if d["s"] == "refuse"))
    res["ends"] = dict(Counter("%s %s %s" % (d["k"], d["kv"].get("why", ""), d["kv"].get("bld", "")) for d in dls if d["s"] == "end"))
    res["waits"] = dict(Counter("%s st=%s%s" % (d["k"], d["kv"].get("st"), (" kw=" + d["kv"]["kw"]) if "kw" in d["kv"] else "") for d in dls if d["s"] == "wait"))
    res["yields"] = dict(Counter("%s %s" % (d["k"], d["kv"].get("why", "")) for d in dls if d["s"] == "yield"))
    res["gun_blocked"] = sum(1 for l in open(err, errors="replace") if l.startswith("DL pkg4 gun_blocked"))
    res["walk_m"] = [int(d["kv"]["m"]) for d in dls if d["k"] == "cover" and d["s"] == "heard" and "m" in d["kv"]]
    wins = {}
    for d in dls:
        if d["k"] == "cover" and d["u"] != "c":
            a_ = wins.setdefault((d["u"], d["xy"]), [d["r"], d["r"]])
            if d["s"] == "heard":
                a_[0] = min(a_[0], d["r"])
            a_[1] = max(a_[1], d["r"])
    res["k1_job_windows"] = [[k[0], list(k[1]), v[0], v[1]] for k, v in wins.items()]
    res["k1_job_rounds150"] = sum(max(0, min(v[1], 150) - v[0] + 1) for v in wins.values() if v[0] <= 150)
    # ---------------------------------------------------------------- K2
    ra = [d for d in dls if d["k"] == "relink" and d["s"] == "alert" and d["u"] == "c"]
    rb = [d for d in dls if d["k"] == "relink" and d["s"] == "build"]
    res["relink_builds"] = [[d["r"], list(d["xy"]), d["kv"].get("dir"), int(d["kv"].get("ti0", -1)), int(d["kv"].get("ti", -1))] for d in rb]
    first = {}
    for d in ra:
        if d["r"] <= 150:
            first.setdefault(d["xy"], d)
    lu = L.live_upstream(g["path"], S, [(d["r"], t) for t, d in first.items()]) if first else {}
    alerts = []
    for t, d in sorted(first.items(), key=lambda x: x[1]["r"]):
        r = d["r"]
        live = lu.get((r, t))
        volt = L.VOLT.get((g["path"], r, t), False)
        sp = [s for s in per.get(r - 1, {}).get("esp", ()) if cheb(s, t) <= 1]
        sp_r = [s for s in per.get(r, {}).get("esp", ()) if cheb(s, t) <= 1]
        w1 = [s for s in sp if L.vis6(core, s)]
        w1p = [s for s in sp if not L.vis6(core, s)]
        w2 = t in per.get(r - 1, {}).get("bld", ())
        lostdir = None
        cl = [l for l in ctx.life if l["team"] == S and l["kind"] == "conveyor" and (l["x"], l["y"]) == t and l["died"] is not None and l["died"] <= r]
        if cl:
            lostdir = max(cl, key=lambda l: l["died"]).get("dir")
        builds = [b for b in rb if b["xy"] == t and b["r"] >= r]
        w3 = None
        ti_spent = 0
        if builds:
            b0 = min(builds, key=lambda b: b["r"])
            w3 = [{"0": "north", "1": "east", "2": "south", "3": "west"}.get(b0["kv"].get("dir")), lostdir]
            ti_spent = sum(int(b["kv"].get("ti0", 0)) - int(b["kv"].get("ti", 0)) for b in builds)
        alerts.append({"r": r, "tile": list(t), "live": bool(live), "volt": bool(volt), "lost_r": d["kv"].get("lost_r"), "n": d["kv"].get("n"),
                       "w1": [list(s) for s in w1], "w1p": [list(s) for s in w1p], "spike_at_r": [list(s) for s in sp_r], "w2": bool(w2),
                       "dir_built_vs_lost": w3, "built": bool(builds), "ti_spent": ti_spent})
    res["k2_alerts150"] = alerts
    # w3 over every build: the build's direction against the lost conveyor of the latest alert on the tile at or before the build (truth: the last conveyor
    # of ours that died there at or before that alert)
    w3b = []
    for b in rb:
        T = b["xy"]
        al = [d for d in ra if d["xy"] == T and d["r"] <= b["r"]]
        if not al:
            w3b.append([b["r"], list(T), None, None, None])
            continue
        a_ = max(al, key=lambda d: d["r"])
        cl = [l for l in ctx.life if l["team"] == S and l["kind"] == "conveyor" and (l["x"], l["y"]) == T and l["died"] is not None and l["died"] <= a_["r"]]
        lostdir = max(cl, key=lambda l: l["died"]).get("dir") if cl else None
        bd = {"0": "north", "1": "east", "2": "south", "3": "west"}.get(b["kv"].get("dir"))
        w3b.append([b["r"], list(T), bd, lostdir, {"0": "north", "1": "east", "2": "south", "3": "west"}.get(a_["kv"].get("dir"))])
    res["w3_builds"] = w3b
    # R4 (7.6): every `relink build` tile: a new enemy spike born in (b, b+40] on its 8 neighbours
    r4 = []
    for b in rb:
        T = b["xy"]
        new = [l["born"] for l in ctx.spikes[O] if b["r"] < l["born"] <= b["r"] + 40 and cheb((l["x"], l["y"]), T) <= 1]
        r4.append([b["r"], list(T), bool(new), min(new) if new else None, b["kv"].get("lost_r") if False else None])
    res["relink_recut40"] = r4
    res["k2_alert_any"] = len(ra)
    # ---------------------------------------------------------------- spikes (12.4, 7.2 (ㄴ))
    recs = cutlib.analyze(g["path"], S)
    cuts_of = {}
    for rec in recs["harv"]:
        for cu in rec["cuts"]:
            sp = cu.get("spike")
            if cu.get("cause") == "spike" and sp:
                cuts_of.setdefault(sp["id"], []).append({"r": cu["r"], "h": [rec["x"], rec["y"]], "first": cu is rec["cuts"][0]})
    ours_first_cut = {}
    spikes = []
    for l in ctx.spikes[O]:
        rp = l["born"]
        if rp > 150 or rp - 1 not in per:
            continue
        T = (l["x"], l["y"])
        pe = per[rp - 1]
        touch = [t for t in pe["live"] if cheb(t, T) == 1]
        if not touch:
            continue
        ba = [b for b in ctx.build_at.get((rp, T[0], T[1]), []) if b[1] == O]
        placer = ba[0][0] if ba else None
        ents = set()
        for t in touch:
            ents |= pe["ent"].get(t, frozenset())
        ml = sorted([x for x in minelife if (x["x"], x["y"]) == T], key=lambda x: x["born"])
        run = 0
        while rp - 1 - run in per and T in per[rp - 1 - run]["cov_ns"]:
            run += 1
        cuts = [c for c in cuts_of.get(l["id"], []) if c["r"] <= rp + 9]
        rec = {"id": l["id"], "rp": rp, "tile": list(T), "d": core_d(T), "placer": placer, "ents": sorted(ents), "cov_ns_run": run,
               "in_cov_ns": T in pe["cov_ns"], "cuts": [c["r"] for c in cuts], "cut_first": any(c["first"] for c in cuts), "died": l["died"],
               "mines_before": [[x["born"], x["died"], ctx.cause(x["died"], x["id"], S, T[0], T[1]) if x["died"] is not None else None] for x in ml if x["born"] < rp]}
        # class
        if rec["d"] != 2:
            rec["cls"] = "n4_d%s" % ("3_4" if rec["d"] in (3, 4) else ">4")
        elif not rec["in_cov_ns"]:
            erased = [m for m in rec["mines_before"] if m[1] is not None and m[2] in ("builder", "spike")]
            rec["cls"] = "n1" if erased else "n4_notbeside_delivering"
        else:
            erased = [m for m in rec["mines_before"] if m[1] is not None and m[2] in ("builder", "spike")]
            if erased:
                rec["cls"] = "n1"
            elif run >= W_LATE:
                rec["cls"] = "n2"
            else:
                rec["cls"] = "n3"
        if rec["cls"] in ("n2", "n3"):
            r0 = rp - run
            tl = [d for d in dls if d["xy"] == T and d["k"] == "cover" and r0 - 1 <= d["r"] <= rp - 1]
            heard = [d for d in tl if d["s"] == "heard"]
            skips = [d["kv"].get("why") for d in tl if d["s"] == "skip"]
            waits = [(d["kv"].get("st"), d["kv"].get("kw")) for d in tl if d["s"] == "wait"]
            alerts_ = [d for d in tl if d["s"] == "alert"]
            rec["window"] = [r0, rp - 1]
            rec["heard"] = [[d["r"], d["kv"].get("m")] for d in heard]
            rec["skips"] = skips
            rec["waits"] = waits
            rec["alert_in_window"] = bool(alerts_)
            if heard and rp - 1 < heard[0]["r"] + int(heard[0]["kv"].get("m", 0)) + 2:
                rec["branch"] = "a2_late"
            elif any(s in ("ti", "wait") for s in skips) or any(k == "ti" for st, k in waits):
                rec["branch"] = "a3_ti"
            elif any(st in ("defend", "emergency", "hold", "squad") for st, k in waits):
                rec["branch"] = "a4_wait"
            elif any(s in ("queue", "noidle", "outranked", "spiked", "refuse", "untarget") for s in skips):
                rec["branch"] = "q_" + next(s for s in skips if s in ("queue", "noidle", "outranked", "spiked", "refuse", "untarget"))
            elif heard:
                rec["branch"] = "U_heard_no_mine" + ("[wait kw=bot]" if any(k == "bot" for st, k in waits) else "")
            elif alerts_:
                rec["branch"] = "U_alert_no_heard"
            else:
                rec["branch"] = "U_no_reason"
        spikes.append(rec)
    res["spikes"] = spikes
    # mine kills (R-MIN-08)
    ours_mines = set(l["id"] for l in minelife)
    kills = []
    for e in ctx.D["events"]:
        if e[1] == "mine" and e[2] in ours_mines and e[0] <= L.HMAX:
            vic = ctx.byid.get(e[3])
            if vic is not None and vic["team"] == O:
                kills.append([e[0], [e[4], e[5]], vic["kind"]])
    res["mine_kills"] = kills
    # scenes (12.4)
    scenes = []
    runs, seen = {}, set()
    spk = [(s["id"], s["rp"], s["placer"], set(s["ents"]), s["cuts"], tuple(s["tile"])) for s in spikes]
    for r in range(0, 151):
        if r not in per:
            continue
        pe = per[r]
        eb = pe["eb"]
        standing_mines = [T for T in pe["mine"]]
        for bid, p in eb.items():
            for q in standing_mines:
                k = (bid, q)
                runs[k] = runs.get(k, 0) + 1 if cheb(p, q) <= 3 else 0
                if abs(p[0] - q[0]) + abs(p[1] - q[1]) == 1 and k not in seen:
                    seen.add(k)
                    ents = set()
                    for dx, dy in C.N8:
                        t = (q[0] + dx, q[1] + dy)
                        if t in pe["live"]:
                            ents |= pe["ent"].get(t, frozenset())
                    scenes.append({"b": bid, "q": list(q), "s": r, "appr": runs[k] >= 5, "ents": sorted(ents)})
        for k in [k for k in runs if k[0] not in eb]:
            runs[k] = 0
    for sc in scenes:
        s = sc["s"]
        ents = set(sc["ents"])
        # n5: the same builder placed a spike on ANOTHER tile in (s, s+10] that cut the same entry within 9 rounds
        sc["n5"] = any(pl == sc["b"] and s < rp <= s + 10 and (e & ents) and cs and tl != tuple(sc["q"]) for (sid, rp, pl, e, cs, tl) in spk)
        # n6: any builder, spike born in (s, s+40], no standing K1 mine on its tile (a spike stands there), the same entry, cut within 9 rounds
        sc["n6"] = any(s < rp <= s + 40 and (e & ents) and cs for (sid, rp, pl, e, cs, tl) in spk)
        # (ii) fact: no spike cutting that entry within 9 rounds born in (s, s+10]
        sc["cut10"] = any(s < rp <= s + 10 and (e & ents) and cs for (sid, rp, pl, e, cs, tl) in spk)
    res["scenes"] = scenes
    # (i): a round <= r150 with a standing K1 mine at Chebyshev 2 and no uncovered cover tile
    allc = [r for r in range(10, 151) if r in per and per[r]["mine"] and not per[r]["cov"]
            and any(core_d(T) == 2 for T in per[r]["mine"])]
    res["all_covered_rounds"] = len(allc)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=3)
    a = ap.parse_args()
    gs, _ = common.load13("v29")
    runs = {}
    for g in gs:
        p = os.path.join(HERE, "runs_v29", g["gid"] + ".json")
        if os.path.isfile(p):
            runs[g["gid"]] = json.load(open(p))
    jobs = [(g, runs[g["gid"]]) for g in gs if g["gid"] in runs and not runs[g["gid"]].get("error")]
    for g, j in jobs:
        assert g["map"] not in common.SEEN_FORBID and not g["holdout"]
    print("$ FLORENT_SCRATCH=$F python3 -I experiments/2026-11-27-arg13-material/game13.py --jobs %d (%d games)" % (a.jobs, len(jobs)), flush=True)
    with Pool(a.jobs) as pool:
        rows = []
        for r in pool.imap_unordered(analyze, jobs):
            rows.append(r)
            print("%s %-8s %-8s id_ok=%s k1_mines=%s k2_alerts150=%s spikes=%s scenes=%s" % (
                r["gid"][:8] + r["gid"][-2:], r["opp"], r["map"], r["id_ok"], len(r.get("k1_mines", [])), len(r.get("k2_alerts150", [])),
                len(r.get("spikes", [])), len(r.get("scenes", []))), flush=True)
    rows.sort(key=lambda r: r["gid"])
    json.dump(rows, open(os.path.join(HERE, "game13_rows.json"), "w"), indent=1, default=list)


if __name__ == "__main__":
    main()
