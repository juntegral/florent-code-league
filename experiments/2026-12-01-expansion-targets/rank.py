"""python3 -I rank.py > rank.out: one line per (map, team) cell (their loss rate to us, order, targets) and the overall
priority list. priority = target score x (games the opponent won against us / games against us): a cell we already win
needs no target. Also writes the markdown tables used in docs/expansion-targets-2026-12-01.md (tables.md)."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
T = json.load(open(os.path.join(HERE, "targets.json")))["cells"]
KO = {"deny": "광석 막기", "choke": "길목 막기", "spike": "줄 끊기"}
md = []
allt = []
for key in sorted(T, key=lambda k: (T[k]["map"], k)):
    c = T[key]
    lr = c["won_vs_us"] / c["n_vs_us"] if c["n_vs_us"] else None
    md.append("\n### %s × %s — n %d (우리와 %d, 그쪽 승 %s), r<200 수입 %d Ti" % (
        c["map"], c["team"], c["n"], c["n_vs_us"], "%d" % c["won_vs_us"] if c["n_vs_us"] else "-", c["intake200_ti"]))
    md.append("순서(하베스터, 중앙 라운드/되풀이): " + ", ".join(
        "%s(%d,%d) r%s/%d%%" % ((o["res"] or "?")[0].upper(), o["tile"][0], o["tile"][1], int(o["r_med"]), round(100 * o["rep"]))
        for o in c["order"][:8]) + ". 코어 입구: " + ", ".join("(%d,%d) %d%%" % (e["tile"][0], e["tile"][1], round(100 * e["rep"])) for e in c["entrances"][:3]))
    md.append("")
    md.append("| # | 종류 | 칸 (우리 B / 우리 A) | 마감 r(p25) | 우리 도착 r | 막는 양 Ti (우리판/남판) | 수입 몫 | 근거 | 제때 | 점수 | 덮는 칸·우회 |")
    md.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for i, t in enumerate(c["targets"], 1):
        b, a = t["seats"]["B"], t["seats"]["A"]
        ext = (" ".join("%s+%s" % (k, v) for k, v in t["detour"].items()) if t["detour"] else
               " ".join("(%d,%d)" % tuple(x) for x in b["cover"][:4]))
        md.append("| %d | %s %s | (%d,%d) / (%d,%d) | %s | %d | %d (%s/%s) | %d%% | %s | %s | %.1f | %s |" % (
            i, KO[t["kind"]], t["struct"], b["tile"][0], b["tile"][1], a["tile"][0], a["tile"][1],
            "%g" % t["deadline"] if t["deadline"] is not None else "-", t["arrival"], t["value_ti"],
            "-" if t["value_vs_us"] is None else "%d" % t["value_vs_us"], "-" if t["value_vs_others"] is None else "%d" % t["value_vs_others"],
            round(100 * (t["share_of_intake200"] or 0)), t["evidence"], t["in_time"], t["score"], ext))
        allt.append((t["score"] * (lr or 0), lr, c, t))
allt.sort(key=lambda x: -x[0])
print("overall (priority = score x loss rate to them):")
seen = set()
k = 0
for p, lr, c, t in allt:
    if (c["map"], c["team"]) in seen:
        continue
    seen.add((c["map"], c["team"]))
    k += 1
    b, a = t["seats"]["B"], t["seats"]["A"]
    print("%2d %-10s %-8s loss %d/%d  %s %s B(%d,%d) A(%d,%d) dl %s arr %d value %d (%d%%) ev %s in_time %s score %.1f prio %.1f" % (
        k, c["map"], c["team"], c["won_vs_us"], c["n_vs_us"], t["kind"], t["struct"], b["tile"][0], b["tile"][1],
        a["tile"][0], a["tile"][1], t["deadline"], t["arrival"], t["value_ti"], round(100 * (t["share_of_intake200"] or 0)),
        t["evidence"], t["in_time"], t["score"], p))
    if k >= 25:
        break
open(os.path.join(HERE, "tables.md"), "w").write("\n".join(md) + "\n")
