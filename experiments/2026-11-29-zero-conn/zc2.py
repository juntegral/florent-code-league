"""Second pass: per harvester chain/cut/relink facts, per builder death cause and task windows <= r150. Run from repo root."""
import json, os, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-29-server-v31v32"))
import common, measure as M  # noqa
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-27-cut-count"))
import cutlib as CL  # noqa
import graphfeat as G  # noqa
cheb = CL.cheb
rows = [json.loads(l) for l in open(os.path.join(ROOT, "experiments/2026-11-29-server-v31v32/rows.jsonl"))]
sel = [r for r in rows if r["version"] in (31, 32) and r["ti_harv_built150"] >= 3 and not r["c150"] and r["rounds"] >= 150]
res = []
for r in sel:
    assert r["map"] in common.MAPS and r["map"] not in common.FORBID
    path = os.path.join(common.REPLAYS, r["gid"] + ".replay26")
    S = r["seat"]; E = CL.other(S)
    ctx = CL.Ctx(path); an = CL.analyze(path, S)
    core = ctx.core[S]; ecore = sorted(ctx.core[E])[0]
    cd = lambda p: min(cheb(p, q) for q in core)
    belts = [l for l in ctx.life if l["team"] == S and l["kind"] in CL.BELTS]
    hs = []
    for h in an["harv"]:
        if h["born"] > 150: continue
        p = (h["x"], h["y"])
        rec = {"id": h["id"], "xy": p, "born": h["born"], "cd": h["core_d"], "first_conn": h["first_conn"],
               "died": h["died"] if h["died"] and h["died"] <= 150 else None, "dcause": h.get("death_cause") if h["died"] and h["died"] <= 150 else None,
               "belts_near3": sum(1 for l in belts if cheb((l["x"], l["y"]), p) <= 3 and h["born"] - 5 <= l["born"] <= 150),
               "cuts": []}
        # who built the harvester
        bb = [b for b in ctx.build_at.get((h["born"], p[0], p[1]), []) if b[1] == S]
        rec["builder"] = bb[0][0] if bb else None
        for c in h["cuts"]:
            if c["r"] > 150: continue
            t = c.get("tile")
            cc = {"r": c["r"], "cause": c.get("cause"), "tile": t, "d_core": c.get("d_core"), "d_harv": c.get("d_harv"), "reconn": c.get("reconn_r"), "kind": c.get("kind")}
            sp = c.get("spike")
            if sp:
                spl = ctx.byid.get(sp["id"])
                cc["spike"] = {"born": sp["born"], "died": spl["died"] if spl else None, "d_core": sp["d_core"], "placer_seen_before": sp.get("seen_before_any"), "to_cut": sp.get("spike_to_cut")}
                if spl and spl["died"] is not None:
                    cc["spike"]["death_cause"] = ctx.cause(spl["died"], spl["id"], E, spl["x"], spl["y"])
            if t:
                # relink attempts: our belts born within cheb 2 of tile after the cut, until 150 and how many of those were then lost to enemy
                att = [l for l in belts if cheb((l["x"], l["y"]), t) <= 2 and c["r"] < l["born"] <= 150]
                cc["relink_belts"] = len(att)
                cc["relink_lost"] = sum(1 for l in att if l["died"] is not None and l["died"] <= 150 and ctx.cause(l["died"], l["id"], S, l["x"], l["y"]) != "self_removed")
                cc["first_relink_r"] = min((l["born"] for l in att), default=None)
                near = set()
                for l in ctx.bots[S]:
                    for rr in range(c["r"], 151):
                        q = ctx.bpos[l["id"]].get(rr)
                        if q and cheb(q, t) <= 6: near.add(l["id"]); break
                cc["our_builders_within6_after"] = len(near)
                # enemy spikes within 2 of tile alive at 150
                cc["enemy_spikes_within2_alive150"] = sum(1 for l in ctx.spikes[E] if cheb((l["x"], l["y"]), t) <= 2 and l["born"] <= 150 and (l["died"] is None or l["died"] > 150))
                cc["enemy_spikes_within2_ever"] = sum(1 for l in ctx.spikes[E] if cheb((l["x"], l["y"]), t) <= 2 and l["born"] <= 150)
            rec["cuts"].append(cc)
        hs.append(rec)
    # builders
    bs = []
    for l in ctx.bots[S]:
        if l["born"] > 150: continue
        bid = l["id"]
        died = l["died"] if l["died"] is not None and l["died"] <= 150 else None
        dc = M.bot_cause(ctx, S, bid, l["died"])[0] if died is not None else None
        pos = ctx.bpos[bid]
        win = {}
        for a, b in ((0, 50), (50, 100), (100, 151)):
            rr = [x for x in range(max(a, l["born"]), min(b, (l["died"] or 999))) if x in pos]
            if not rr: continue
            ds = [cd(pos[x]) for x in rr]; de = [cheb(pos[x], ecore) for x in rr]
            bl = collections.Counter()
            for (x, y, k) in [(tx, ty, CL.ctx_kind_at(ctx, (tx, ty), r2, S)) for (r2, tx, ty), lst in ctx.build_at.items() if a <= r2 < b for (bid2, tm, bx, by) in lst if bid2 == bid]:
                band = "far" if cd((x, y)) > 6 else "home"
                bl[(k, band)] += 1
            win[a] = {"mean_core_d": round(sum(ds) / len(ds), 1), "min_enemy_core_d": min(de), "builds": {"%s/%s" % k: v for k, v in bl.items()}}
        bs.append({"id": bid, "born": l["born"], "died": died, "cause": dc, "death_xy": pos.get((died - 1) if died else 0) if died else None, "win": win})
    res.append({"gid": r["gid"], "v": r["version"], "opp": r["opp"], "map": r["map"], "seat": S, "rounds": ctx.N, "core": sorted(core)[0], "ecore": ecore, "harv": hs, "builders": bs})
json.dump(res, open(os.path.join(HERE, "raw2.json"), "w"), default=str, indent=0)
print(len(res))
