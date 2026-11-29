"""Ti-tiebreak losses of v32 and v35 (ops/scoreboard_rows.jsonl: decoded rows only, readable maps, not held out):
where the Ti-collected gap opens and what we were doing. python3 -I tb_count.py > tb_count_log.txt"""
import json, os, sys, collections
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa
SCR = os.environ.get("FLORENT_SCRATCH") or "/tmp/claude-0/-home-user-florent-code-league/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent"
FORBID = {"lofoten", "samso", "inari", "sognefjord", "aland", "andoya", "gotland", "varanger"}
rows = [json.loads(l) for l in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl"))]
rows = [r for r in rows if r.get("ver") in (32, 35) and r["cond"] == "titanium_collected" and r["result"] == 0]
CH = (100, 200, 300, 400, 500, 600, 700, 800, 900, 999)
agg = collections.defaultdict(list)
print("ver map opp | coll us/them at", CH, "| gap50_r | stock us at 500/800/950 | harv us/them 500,800,999 | builders us 800 | late builds us(r>=600) | late builds them")
for r in rows:
    assert r["map"] not in FORBID
    p = os.path.join(SCR, "replays", r["gid"] + ".replay26")
    if not os.path.exists(p):
        print("MISSING", r["gid"]); continue
    D = decode.decode(p, True)
    S = r["seat"]; E = "B" if S == "A" else "A"
    rd = D["rounds"]; N = len(rd)
    def at(k, t, key):
        k = min(k, N - 1); return rd[k][t][key]
    cu = [at(k, S, "titanium_collected") for k in CH]; ce = [at(k, E, "titanium_collected") for k in CH]
    gap = ce[-1] - cu[-1]
    g50 = next((k for k in range(N) if rd[k][E]["titanium_collected"] - rd[k][S]["titanium_collected"] >= gap / 2), None)
    hv = lambda k, t: rd[min(k, N - 1)][t]["kinds"].get("harvester", 0)
    lb = collections.Counter(l["kind"] for l in D["lifetimes"] if l["team"] == S and l["born"] >= 600 and l["kind"] != "core")
    lbe = collections.Counter(l["kind"] for l in D["lifetimes"] if l["team"] == E and l["born"] >= 600 and l["kind"] != "core")
    print(r["ver"], r["map"], r["opp"][:12], "|", "/".join(map(str, cu)), "vs", "/".join(map(str, ce)), "| g50", g50,
          "| stock", at(500, S, "titanium"), at(800, S, "titanium"), at(950, S, "titanium"),
          "| harv", hv(500, S), hv(800, S), hv(999, S), "/", hv(500, E), hv(800, E), hv(999, E),
          "| bots", rd[min(800, N - 1)][S]["kinds"].get("builder_bot", 0),
          "|", dict(lb.most_common(6)), "|", dict(lbe.most_common(6)))
    agg["gap"].append(gap); agg["g50"].append(g50)
    for i, k in enumerate(CH):
        agg["d%d" % k].append(ce[i] - cu[i])
    agg["late_share"].append((gap - (ce[CH.index(600)] - cu[CH.index(600)])) / gap if gap else 0)
    agg["stock800"].append(at(800, S, "titanium")); agg["stock950"].append(at(950, S, "titanium"))
med = lambda a: sorted(a)[len(a) // 2]
print("n", len(agg["gap"]), "median final gap", med(agg["gap"]), "median g50 round", med(agg["g50"]))
print("median gap at", {k: med(agg["d%d" % k]) for k in CH})
print("median share of the final gap opened after r600", round(med(agg["late_share"]), 2))
print("games with share after r600 >= 0.5:", sum(1 for x in agg["late_share"] if x >= 0.5), "of", len(agg["late_share"]))
print("our stock median r800", med(agg["stock800"]), "r950", med(agg["stock950"]))
