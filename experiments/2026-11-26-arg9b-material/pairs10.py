"""Between-game pairs: each arm server game against the v20 "holdn" window server game (BASE20-equivalent, previous batch) of the same cell
(opponent, map), SAME SEAT ONLY (docs/selection-argument-9.md 16). For ring a v19 ("base") window game of the same cell and seat is the fallback
comparison (16.2); reported separately. our / opponent first divergence by units matched on (kind, birth tile, birth order), spike shots left out
(experiments/2026-11-25-arg8-material/pairdiff.py compare, reused as is). Answer pair = same seat, our r_div not None, opponent r_opp not None and
r_opp >= r_div. The mapSeed differs between games of a cell, which the compare reports (seed_equal).
  python3 -I experiments/2026-11-26-arg9b-material/pairs10.py"""
import json, os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common10 as common
import branch
sys.argv = [sys.argv[0]]
src = open(os.path.join(common.HERE8, "pairdiff.py")).read().split("\ndef main():")[0]
ns = {"__name__": "pairdiff_lib", "__file__": os.path.join(common.HERE8, "pairdiff.py")}
exec(compile(src, "pairdiff.py", "exec"), ns)
compare = ns["compare"]
gs, _ = common.load10(); base = common.load_base()
assert all(not g["holdout"] and g["map"] not in common.SEEN_FORBID for g in gs + base)
byb = {(g["arm"], g["team"], g["map"]): g for g in base}
rows = []
print("$ python3 -I experiments/2026-11-26-arg9b-material/pairs10.py", flush=True)
for g in sorted(gs, key=lambda g: (g["arm"], g["team"], g["map"])):
    for ref_arm in ("holdn", "base"):
        b = byb[(ref_arm, g["team"], g["map"])]
        if ref_arm == "base" and g["arm"] != "ring":
            continue
        r = compare(g, b)
        r.update({"arm": g["arm"], "ref": ref_arm, "team": g["team"], "map": g["map"], "seat_arm": g["seat"], "seat_ref": b["seat"], "gid": g["gid"], "gid_ref": b["gid"]})
        rows.append(r)
json.dump(rows, open(os.path.join(common.HERE, "pairs10.json"), "w"), indent=1)
out = []
P = out.append
P("| 팔 | 비교 | 같은 자리 칸 | 자리 다름 | 우리 r_div 있음 | 답 짝(r_opp >= r_div) | 상대 먼저(r_opp < r_div) | 상대 안 갈림 | 답 짝의 상대 | r_div 없음 |")
P("|---|---|---|---|---|---|---|---|---|---|")
for arm in ("ring", "fold", "relay"):
    for ref in ("holdn", "base"):
        rs = [r for r in rows if r["arm"] == arm and r["ref"] == ref]
        if not rs:
            continue
        same = [r for r in rs if not r.get("seat_mismatch")]
        has = [r for r in same if r["r_div"] is not None]
        ans = [r for r in has if r["r_opp"] is not None and r["r_opp"] >= r["r_div"]]
        oppf = [r for r in has if r["r_opp"] is not None and r["r_opp"] < r["r_div"]]
        nop = [r for r in has if r["r_opp"] is None]
        P("| %s | v20 holdn 창 | %d | %d | %d | %d | %d | %d | %d (%s) | %d |" % (arm, len(same), len(rs) - len(same), len(has), len(ans), len(oppf), len(nop), len({r["team"] for r in ans}), ", ".join(sorted({r["team"] for r in ans})), len(same) - len(has)) if ref == "holdn" else
          "| %s | v19 base 창(대체) | %d | %d | %d | %d | %d | %d | %d (%s) | %d |" % (arm, len(same), len(rs) - len(same), len(has), len(ans), len(oppf), len(nop), len({r["team"] for r in ans}), ", ".join(sorted({r["team"] for r in ans})), len(same) - len(has)))
P("\n칸별 (같은 자리만): 우리 r_div, 상대 r_opp, 먼저, 씨 같음\n")
P("| 팔 | 비교 | 상대 | 맵 | 자리(팔/비교) | r_div | r_opp | 먼저 | 씨 같음 |")
P("|---|---|---|---|---|---|---|---|---|")
for r in rows:
    if r.get("seat_mismatch"):
        continue
    P("| %s | %s | %s | %s | %s/%s | %s | %s | %s | %s |" % (r["arm"], r["ref"], r["team"], r["map"], r["seat_arm"], r["seat_ref"], r["r_div"], r["r_opp"], r["first"], r["seed_equal"]))
open(os.path.join(common.HERE, "pairs10.md"), "w").write("\n".join(out) + "\n")
print("\n".join(out[:12]))
