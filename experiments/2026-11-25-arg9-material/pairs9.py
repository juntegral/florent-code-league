"""Tasks 2 and 6: our / opponent first divergence between server replays of the same cell (team, map), same seat only.
  (2) new base window (v19) vs the argument-8 v15 base games (base1 and base5) of the cell: server CPU / determinism sameness check.
  (6) each arm window (holdn, ring, fold) vs the new base window, and for reference the argument-8 placebo (base5 vs base1).
Units matched by (kind, birth tile, birth order), spike shots left out (arg8-material/pairdiff.py keyed/first_div, reused as is).
Opponent answer pair = same seat, our r_div not None, opponent r_opp not None and r_opp >= r_div (the opponent diverged at or after us).
  python3 -I experiments/2026-11-25-arg9-material/pairs9.py"""
import json, os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common9 as common
import branch
sys.argv = [sys.argv[0]]
# reuse pairdiff's helpers without running its main(): exec the module source up to "def main"
src = open(os.path.join(common.HERE8, "pairdiff.py")).read().split("\ndef main():")[0]
ns = {"__name__": "pairdiff_lib", "__file__": os.path.join(common.HERE8, "pairdiff.py")}
exec(compile(src, "pairdiff.py", "exec"), ns)
compare = ns["compare"]

g9, _ = common.load9()
g8 = common.games8()
by9 = {(g["arm"], g["team"], g["map"]): g for g in g9}
by8 = {(g["arm"], g["team"], g["map"]): g for g in g8}
teams = sorted({g["team"] for g in g9})
rows = []
def add(kind, ga, gb):
    if ga["holdout"] or gb["holdout"]:
        rows.append({"kind": kind, "holdout": True}); return
    try:
        r = compare(ga, gb)
    except Exception as e:
        print("EXIT 1 compare %s %s %s: %r" % (kind, ga["gid"], gb["gid"], e)); return
    r.update({"kind": kind, "team": ga["team"], "map": ga["map"], "arm_a": ga["arm"], "arm_b": gb["arm"], "seat_a": ga["seat"], "seat_b": gb["seat"],
              "gid_a": ga["gid"], "gid_b": gb["gid"], "win_a": ga["d"], "win_b": gb["d"]})
    rows.append(r)
print("$ python3 -I experiments/2026-11-25-arg9-material/pairs9.py")
for t in teams:
    for m in common.MAPS:
        b9 = by9[("base", t, m)]
        for ref in ("base1", "base5"):
            add("base9_vs_v15_" + ref, b9, by8[(ref, t, m)])
        add("placebo8_base5_vs_base1", by8[("base5", t, m)], by8[("base1", t, m)])
        for arm in ("holdn", "ring", "fold"):
            add("arm_vs_base9:" + arm, by9[(arm, t, m)], b9)
    print("done", t, flush=True)
json.dump(rows, open(os.path.join(common.HERE, "pairs9.json"), "w"), indent=1)

def tab(kind):
    rs = [r for r in rows if r.get("kind") == kind]
    same = [r for r in rs if not r.get("seat_mismatch")]
    return rs, same
out = []
P = out.append
P("## 2. 새 바탕(v19) 대 논증 8 v15 바탕, 같은 칸(상대, 맵), 같은 자리만\n")
for ref in ("base1", "base5"):
    rs, same = tab("base9_vs_v15_" + ref)
    nn = [r for r in same if r["r_div"] is None]
    P("- 대 %s: 35칸, 같은 자리 %d, 자리 다름 %d. 우리 r_div 없음(끝까지 같음) %d, 있음 %d. 씨 같은 짝 %d." % (ref, len(same), len(rs) - len(same), len(nn), len(same) - len(nn), sum(1 for r in same if r["seed_equal"])))
    for k in ("us", "opp", "tie", "none"):
        P("  - 먼저 갈린 쪽 %s: %d" % (k, sum(1 for r in same if r["first"] == k)))
    c = collections.Counter()
    for r in same:
        if r["r_div"] is not None: c["r_div<30" if r["r_div"] < 30 else "r_div>=30"] += 1
    P("  - 우리 r_div 분포: %s" % dict(c))
rs, same = tab("placebo8_base5_vs_base1")
P("- 참고, 논증 8 위약(v15 base5 대 base1, 같은 칸): 같은 자리 %d, 우리 r_div 없음 %d, 우리 먼저 %d, 상대 먼저 %d." % (len(same), sum(r["r_div"] is None for r in same), sum(r["first"] == "us" for r in same), sum(r["first"] == "opp" for r in same)))
P("\n### 칸별 (우리 r_div / 상대 r_opp / 먼저 / 씨 같음)\n")
P("| 상대 | 맵 | 자리 v19 | 자리 b1 | 자리 b5 | v19 대 b1 (r_div, r_opp, 먼저) | v19 대 b5 | b5 대 b1 (위약) |")
P("|---|---|---|---|---|---|---|---|")
idx = {(r["kind"], r["team"], r["map"]): r for r in rows if r.get("team")}
for t in teams:
    for m in common.MAPS:
        def f(kind):
            r = idx.get((kind, t, m))
            if r is None: return "-"
            if r.get("seat_mismatch"): return "자리 다름"
            return "%s, %s, %s" % (r["r_div"], r["r_opp"], r["first"])
        P("| %s | %s | %s | %s | %s | %s | %s | %s |" % (t, m, by9[("base", t, m)]["seat"], by8[("base1", t, m)]["seat"], by8[("base5", t, m)]["seat"],
          f("base9_vs_v15_base1"), f("base9_vs_v15_base5"), f("placebo8_base5_vs_base1")))
P("\n## 6. 상대의 답: 같은 자리 경기 사이 짝 (팔 대 새 바탕 v19), r_opp >= r_div\n")
P("| 팔 | 같은 자리 칸 | 자리 다름 | 우리 r_div 있음 | 답 짝(r_opp >= r_div, r_opp 있음) | 상대 먼저(r_opp < r_div) | 상대 안 갈림(r_opp 없음, r_div 있음) | 답 짝의 상대 수 | r_div 없음 |")
P("|---|---|---|---|---|---|---|---|---|")
for arm in ("holdn", "ring", "fold"):
    rs, same = tab("arm_vs_base9:" + arm)
    has = [r for r in same if r["r_div"] is not None]
    ans = [r for r in has if r["r_opp"] is not None and r["r_opp"] >= r["r_div"]]
    oppf = [r for r in has if r["r_opp"] is not None and r["r_opp"] < r["r_div"]]
    nop = [r for r in has if r["r_opp"] is None]
    P("| %s | %d | %d | %d | %d | %d | %d | %d (%s) | %d |" % (arm, len(same), len(rs) - len(same), len(has), len(ans), len(oppf), len(nop), len({r["team"] for r in ans}), ", ".join(sorted({r["team"] for r in ans})), len(same) - len(has)))
P("\n칸별 (팔 대 v19): 우리 r_div, 상대 r_opp, 먼저, 씨 같음\n")
P("| 상대 | 맵 | 자리 v19 | holdn | ring | fold |")
P("|---|---|---|---|---|---|")
for t in teams:
    for m in common.MAPS:
        def f(arm):
            r = idx.get(("arm_vs_base9:" + arm, t, m))
            if r is None: return "-"
            if r.get("seat_mismatch"): return "자리 다름(%s)" % r["seat_a"]
            return "%s, %s, %s%s" % (r["r_div"], r["r_opp"], r["first"], " *" if (r["r_div"] is not None and r["r_opp"] is not None and r["r_opp"] >= r["r_div"]) else "")
        P("| %s | %s | %s | %s | %s | %s |" % (t, m, by9[("base", t, m)]["seat"], f("holdn"), f("ring"), f("fold")))
P("\n(* = 답 짝.) 씨(mapSeed)는 경기마다 다르다: 같은 칸 짝 중 씨 같은 짝 %d / %d." % (sum(1 for r in rows if r.get("seed_equal")), sum(1 for r in rows if "seed_equal" in r)))
open(os.path.join(common.HERE, "pairs9.md"), "w").write("\n".join(out) + "\n")
print("\n".join(out))
