"""Zero-connected games: per harvester / builder facts up to r150. Run from repo root: python3 -I experiments/2026-11-29-zero-conn/zc.py > out.json"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-29-server-v31v32"))
import common  # noqa
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-27-cut-count"))
import cutlib as CL  # noqa
cheb = CL.cheb
rows = [json.loads(l) for l in open(os.path.join(ROOT, "experiments/2026-11-29-server-v31v32/rows.jsonl"))]
sel = [r for r in rows if r["version"] in (31, 32) and r["ti_harv_built150"] >= 3 and not r["c150"] and r["map"] in common.MAPS]
FORBID = common.FORBID
out = []
for r in sel:
    assert r["map"] not in FORBID
    path = os.path.join(common.REPLAYS, r["gid"] + ".replay26")
    S = r["seat"]; E = CL.other(S)
    ctx = CL.Ctx(path)
    an = CL.analyze(path, S)
    core = ctx.core[S]
    cd = lambda p: min(cheb(p, q) for q in core)
    ecore = ctx.core[E]
    # builds per builder with kind
    kinds = {}
    for (rr, tx, ty), lst in ctx.build_at.items():
        for (bid, team, bx, by) in lst:
            if team == S and rr <= 150:
                kinds.setdefault(bid, []).append((rr, tx, ty, CL.ctx_kind_at(ctx, (tx, ty), rr, S)))
    G = {"gid": r["gid"], "v": r["version"], "opp": r["opp"] if "opp" in r else "", "map": r["map"], "seat": S, "rounds": ctx.N, "core": sorted(core)[0], "ecore": sorted(ecore)[0],
         "core_dist_enemy": cheb(sorted(core)[0], sorted(ecore)[0])}
    H = []
    for h in an["harv"]:
        if h["born"] > 150: continue
        nv = h.get("never") or {}
        H.append({"id": h["id"], "xy": (h["x"], h["y"]), "born": h["born"], "died": h["died"], "death_cause": h.get("death_cause"), "core_d": h["core_d"],
                  "first_conn": h["first_conn"], "conn_rounds": h["conn_rounds"], "cuts": [(c["r"], c.get("cause"), c.get("d_core"), c.get("d_harv"), c.get("reconn_r")) for c in h["cuts"]],
                  "never": {k: nv.get(k) for k in ("label", "n_fwd", "term", "term_dist_core", "enemy_belt_losses_near", "belts_built_near2", "belts_built_near6", "builder", "builder_died_after", "builder_builds_30", "builder_builds_30_near", "builder_builds_30_belts", "builder_dist_10", "builder_dist_30", "builder_first_build_after")} if nv else None})
    G["harv"] = H
    B = []
    for l in ctx.bots[S]:
        bid = l["id"]
        pos = ctx.bpos[bid]
        bl = kinds.get(bid, [])
        died = l["died"]
        dc = None
        if died is not None and died <= 150:
            dc = measure_cause = None
        B.append({"id": bid, "born": l["born"], "died": died, "pos": {rr: pos[rr] for rr in range(l["born"], min(150, max(pos)) + 1, 25) if rr in pos}, "builds": [(a, k) for (a, x, y, k) in bl],
                  "build_xy_cd": [(a, k, cd((x, y)), cheb((x, y), sorted(ecore)[0])) for (a, x, y, k) in bl]})
    G["builders"] = B
    out.append(G)
json.dump(out, open("/dev/null","w"))
print(len(out))
