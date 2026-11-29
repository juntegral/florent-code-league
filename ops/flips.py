"""Per opponent x map results across our versions (user 2026-11-29: progress = a map we lost to an opponent before now won).
Reads ops/scoreboard_rows.jsonl (made by ops/scoreboard.py). Writes ops/flips.md and ops/rechallenge.txt
(opponents whose latest game against us on some map is a loss: the scout loop plays them first)."""
import json, collections
rows = [json.loads(l) for l in open("ops/scoreboard_rows.jsonl")]
cell = collections.defaultdict(dict)   # opp_id -> {map: [(ver, result)]}
names = {}
for r in rows:
    v = r.get("ver") or r.get("version")
    if v is None or r.get("opp_id") is None or r.get("result") is None:
        continue
    if r.get("opp"):
        names[r["opp_id"]] = r["opp"]
    res = "W" if float(r["result"]) > 0.5 else "L" if float(r["result"]) < 0.5 else "T"
    cell[r["opp_id"]].setdefault(r["map"], []).append((int(v), res))
out = ["# 지도별 뒤집힘 (생성: `ops/flips.py`; 손으로 고치지 않음)", "",
       "칸: 우리 판 번호와 결과(W/L)를 시간 순으로. **L→W** = 전에 진 지도를 이긴 것, *W→L* = 전에 이긴 지도를 진 것.", ""]
flips_up = flips_down = 0
recheck = []
for oid, maps in sorted(cell.items(), key=lambda x: names.get(x[0], x[0]).lower()):
    name = names.get(oid, oid)
    line, open_loss = [], False
    for m in sorted(maps):
        seq = sorted(maps[m])
        s = " ".join("v%d%s" % x for x in seq)
        for a, b in zip(seq, seq[1:]):
            if a[1] == "L" and b[1] == "W": flips_up += 1; s += " **L→W**"
            if a[1] == "W" and b[1] == "L": flips_down += 1; s += " *W→L*"
        if seq[-1][1] == "L": open_loss = True
        line.append("%s: %s" % (m, s))
    out.append("- **%s**: %s" % (name, "; ".join(line)))
    if open_loss: recheck.append("%s|%s" % (oid, name.replace("|", "/")))
out[3:3] = ["합계: L→W %d, W→L %d. 다시 붙일 상대(마지막 판이 진 지도가 있음): %d팀." % (flips_up, flips_down, len(recheck)), ""]
open("ops/flips.md", "w").write("\n".join(out) + "\n")
# User 2026-11-29: a map we used to win against an opponent and now lose deserves attention (not panic):
# list the latest W->L per opponent x map, newest first, for the next build's priority.
reg = []
for oid, maps in cell.items():
    for m, seq in maps.items():
        seq = sorted(seq)
        if len(seq) >= 2 and seq[-1][1] == "L" and seq[-2][1] == "W":
            reg.append((seq[-1][0], names.get(oid, oid), m, seq[-2][0]))
reg.sort(reverse=True)
R = ["# 내준 지도 (W→L, 생성: `ops/flips.py`)", "",
     "최근 판에서 전에 이기던 상대·지도를 진 것. 상대도 판을 바꿨을 수 있으니 원인부터 가린다(`ops/LOOP.md`).", "",
     "| 우리 판(진) | 상대 | 지도 | 전에 이긴 판 |", "|---|---|---|---|"]
R += ["| v%d | %s | %s | v%d |" % x for x in reg]
open("ops/regressions.md", "w").write("\n".join(R) + "\n")
open("ops/rechallenge.txt", "w").write("\n".join(recheck) + ("\n" if recheck else ""))
print(out[3])
