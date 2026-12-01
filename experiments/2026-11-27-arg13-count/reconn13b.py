"""reconn13b: for first spike cuts <= r150 whose cutting spike died while the harvester still stood cut (reconn13.md), the state of
the removed path tiles the round after the spike died: empty / ours / enemy building; other enemy spikes still on their 8 neighbours;
in our core's vision (r2 36); our builder within Chebyshev 2 in [sd, sd+20]; our rebuilds there in (sd, sd+40]. Same game list and
guards as cover13.py.  FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-arg13-count/reconn13b.py > .../reconn13b.md"""
import gzip, json, os, sys, statistics as stt
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cover13 as C  # noqa: E402
G, cutlib, common, c9 = C.G, C.cutlib, C.common, C.c9
cheb = cutlib.cheb
OPP = ["EMPEROR Tung", "Pantheon", "Torsko", "Cookie SE", "Erebus"]
short = lambda t: next((o for o in OPP if t.startswith(o.split()[0])), t)


def main():
    print("$ FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-arg13-count/reconn13b.py > experiments/2026-11-27-arg13-count/reconn13b.md\n")
    g13 = {g["gid"]: g for g in (json.loads(l) for l in gzip.open(os.path.join(HERE, "rows13.jsonl.gz"), "rt"))}
    cut = [json.loads(l) for l in gzip.open(os.path.join(C.CUT, "rows_ours.jsonl.gz"), "rt")]
    cut = {r["gid"]: r for r in cut if r["is_us"] and r["map"] != "oresund"}
    p13 = {}
    for l in gzip.open(os.path.join(HERE, "rows13p.jsonl.gz"), "rt"):
        x = json.loads(l)
        p13[x["gid"]] = x["pol"]["pre2"]["mined"]
    gs27, _ = common.load27()
    gs20, _ = c9.load9()
    gs = {g["gid"]: g for g in gs27 + gs20 if g["gid"] in cut}
    out = []
    for gid, r in sorted(cut.items()):
        g = gs[gid]
        assert g["map"] not in common.SEEN_FORBID and not g["holdout"]
        G.refuse_holdout(g["path"], g["map"], g["team_id"])
        G.refuse_holdout(g["path"], g["map"], common.OUR_ID)
        sp = {s["id"]: s for s in g13[gid]["spikes"]}
        cases = []
        for h in r["res"]["harv"]:
            if not h["cuts"]:
                continue
            cu = h["cuts"][0]
            if cu.get("cause") != "spike" or cu["r"] > 150 or not cu.get("spike"):
                continue
            s = sp[cu["spike"]["id"]]
            if s["died"] is None or s["died"] > h["r_last"]:
                continue
            cases.append((h, cu, s))
        if not cases:
            continue
        S = g["seat"]
        O = cutlib.other(S)
        ctx = cutlib.Ctx(g["path"])
        need = set()
        for h, cu, s in cases:
            need |= {cu["r"] - 1, cu["r"], s["died"] + 1}
        states = {}
        for st in G.iter_states(g["path"]):
            if st.r in need:
                states[st.r] = st
            if st.r > max(need):
                break
        for h, cu, s in cases:
            st0, st1, st2 = states.get(cu["r"] - 1), states.get(cu["r"]), states.get(s["died"] + 1)
            if not (st0 and st1 and st2):
                continue
            g0 = G.flow_graph(st0, S)
            reach0 = G._reach_core(g0)
            P, dist, dcore = cutlib.path_info(g0, reach0, (h["x"], h["y"]))
            removed = [t for t in P if t != (h["x"], h["y"]) and (st1.bld.get(t) is None or st1.bld[t]["id"] != st0.bld[t]["id"])]
            cls = []
            for t in removed:
                b = st2.bld.get(t)
                c = "empty" if b is None else ("ours_" + b["kind"]) if b["team"] == S else ("enemy_" + b["kind"])
                other = any(e["team"] == O and e["kind"] == "spike" and cheb((e["x"], e["y"]), t) <= 1 for e in st2.ents)
                vis = any((q[0] - t[0]) ** 2 + (q[1] - t[1]) ** 2 <= cutlib.CORE_VIS for q in ctx.core[S])
                cls.append((c, other, vis))
            sd = s["died"]
            near = any(any(ctx.alive(l, rr) and ctx.bpos[l["id"]].get(rr) and min(cheb(ctx.bpos[l["id"]][rr], t) for t in removed) <= 2
                           for rr in range(sd, sd + 21)) for l in ctx.bots[S]) if removed else False
            rebuilt = sum(1 for t in removed if any(l["team"] == S and (l["x"], l["y"]) == t and sd < l["born"] <= sd + 40 for l in ctx.life))
            mv = None
            if removed:
                stands = [(t[0] + dx, t[1] + dy) for t in removed for dx, dy in C.N4 if ctx.env((t[0] + dx, t[1] + dy)) not in (None, G.WALL, G.VOID)]
                ds = [min(abs(p[0] - q[0]) + abs(p[1] - q[1]) for q in stands) for p in (e2 for e2 in ((e["x"], e["y"]) for e in st2.bots[S]))]
                mv = min(ds) if ds else None
            pre2 = p13.get(gid, {}).get("%d,%d" % (s["x"], s["y"]))
            out.append(dict(gid=gid, arm=g["arm"], opp=short(g["team"]), n_removed=len(removed), cls=cls, near=near, rebuilt=rebuilt,
                            reconn=cu.get("reconn_r") is not None and cu["reconn_r"] >= sd, moves=mv, sd=sd, h_after=h["r_last"] - sd,
                            pre2_blocks=(pre2 is not None and pre2 <= s["rp"] - 1)))
    n = len(out)
    print("cases (cutting spike died while the cut harvester stood):", n)
    allt = [c for o in out for c in o["cls"]]
    print("removed path tiles:", len(allt), "| per case median", stt.median([o["n_removed"] for o in out]))
    from collections import Counter
    print("state of removed tiles the round after the spike died:", dict(Counter(c[0] for c in allt)))
    print("  another enemy spike on its 8 neighbours then:", sum(1 for c in allt if c[1]), "| tile in our core's vision:", sum(1 for c in allt if c[2]))
    ok = [o for o in out if o["cls"] and all(c[0] == "empty" and not c[1] for c in o["cls"])]
    print("cases where every removed tile was empty and free of enemy spikes:", len(ok), "| all those tiles in core vision:", sum(1 for o in ok if all(c[2] for c in o["cls"])))
    print("  of them: our builder within Chebyshev 2 in [sd, sd+20]:", sum(1 for o in ok if o["near"]), "| we rebuilt >= 1 removed tile in (sd, sd+40]:", sum(1 for o in ok if o["rebuilt"]),
          "| reconnected after sd:", sum(1 for o in ok if o["reconn"]))
    print("  free cases: moves of our nearest builder to a build stand at sd+1, median (Q1-Q3):", stt.median([o["moves"] for o in ok if o["moves"] is not None]),
          stt.quantiles([o["moves"] for o in ok if o["moves"] is not None], n=4))
    print("  free cases: the harvester stood after the spike died, median rounds:", stt.median([o["h_after"] for o in ok]))
    print("  free cases whose cutting spike pre2 would have blocked (so K2 would not fire there under K1):", sum(1 for o in ok if o["pre2_blocks"]))
    rest = [o for o in ok if not o["pre2_blocks"]]
    print("  free cases left under pre2: %d, in %d games (pkg2 %d, v20holdn %d), opponents %s" % (len(rest), len(set(o["gid"] for o in rest)),
          len(set(o["gid"] for o in rest if o["arm"] == "pkg2")), len(set(o["gid"] for o in rest if o["arm"] == "holdn")), sorted(set(o["opp"] for o in rest))))
    print("  free cases (all): in %d games (pkg2 %d, v20holdn %d)" % (len(set(o["gid"] for o in ok)), len(set(o["gid"] for o in ok if o["arm"] == "pkg2")),
          len(set(o["gid"] for o in ok if o["arm"] == "holdn"))))
    for o_ in OPP:
        v = [o for o in ok if o["opp"] == o_]
        print("  %-13s free cases %d, builder near %d, rebuilt %d, reconnected %d" % (o_, len(v), sum(1 for o in v if o["near"]), sum(1 for o in v if o["rebuilt"]), sum(1 for o in v if o["reconn"])))


if __name__ == "__main__":
    main()
