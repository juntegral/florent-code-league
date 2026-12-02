#!/usr/bin/env python3
"""Summary of pattern.py rows (docs/build-v130-side-spike-2026-12-02.md 1).
  python3 -I summ_pattern.py pattern_all.jsonl [--maxc 8] [--heal 1]
An episode counts when the enemy builder stood >= 5 rounds next to its own spike on our side, the spike within Chebyshev
--maxc of our core block, and (--heal 1) it healed that spike at least once. Per opponent and per (map, seat): games,
our losses, games with an episode (in losses / wins), episodes, rounds held (median, sum), heals, our spikes built beside
(S only / B only / both), our heals on them, our buildings lost beside the spike, how the episodes ended."""
import json
import sys
from collections import defaultdict

P = sys.argv[1]
MAXC = int(sys.argv[sys.argv.index("--maxc") + 1]) if "--maxc" in sys.argv else 8
HEAL = int(sys.argv[sys.argv.index("--heal") + 1]) if "--heal" in sys.argv else 1
rows = [json.loads(l) for l in open(P)]
games = {}
eps = defaultdict(list)
for r in rows:
    if "err" in r:
        continue
    games[r["gid"]] = r
    if r.get("none"):
        continue
    if r["cS"] <= MAXC and r["heals"] >= HEAL:
        eps[r["gid"]].append(r)


def med(v):
    v = sorted(v)
    return v[len(v) // 2] if v else 0


def line(key, gids):
    L = [g for g in gids if games[g]["result"] == 0.0]
    E = [g for g in gids if eps.get(g)]
    EL = [g for g in E if games[g]["result"] == 0.0]
    es = [e for g in E for e in eps[g]]
    lens = [e["len"] for e in es]
    sp = {"S": 0, "B": 0, "both": 0}
    lost = defaultdict(int)
    ends = defaultdict(int)
    for e in es:
        for k in sp:
            sp[k] += e["our_spikes"][k]
        for k, v in e["lost"].items():
            lost[k] += v
        ends[e["end"]] += 1
    return "| %s | %d | %d | %d (%d L) | %d | %d / %d | %d | %d / %d / %d | %d | %s | %s |" % (
        key, len(gids), len(L), len(E), len(EL), len(es), med(lens), sum(lens), sum(e["heals"] for e in es),
        sp["S"], sp["B"], sp["both"], sum(e["our_heals"] for e in es),
        ", ".join("%s %d" % kv for kv in sorted(lost.items(), key=lambda kv: -kv[1])),
        ", ".join("%s %d" % kv for kv in sorted(ends.items(), key=lambda kv: -kv[1])))


H = ("| 칸 | 판 | 우리 패 | 꼴 있는 판 (패) | 꼴 수 | 길이 중앙 / 합 | 적 치유 | 우리 가시 S만 / B만 / 둘 다 | 우리 치유 | "
     "곁에서 잃은 우리 건물 | 끝 |")
SEP = "|" + "---|" * 12
print("기준: 길이 >= 5, 적 가시가 우리 코어 블록에서 체비셰프 <= %d, 적 치유 >= %d\n" % (MAXC, HEAL))
print("## 상대별\n")
print(H)
print(SEP)
by = defaultdict(list)
for g, r in games.items():
    by[r["opp"]].append(g)
for k in sorted(by, key=lambda k: -len(by[k])):
    print(line(k, by[k]))
print(line("all", list(games)))
print("\n## TF: 지도 × 우리 자리\n")
print(H)
print(SEP)
by = defaultdict(list)
for g, r in games.items():
    if r["opp"] == "TF":
        by["%s %s" % (r["map"], r["seat"])].append(g)
for k in sorted(by, key=lambda k: (-sum(1 for g in by[k] if eps.get(g)), k)):
    print(line(k, by[k]))
print("\n## Clankers: 지도 × 우리 자리 (꼴 있는 칸만)\n")
print(H)
print(SEP)
by = defaultdict(list)
for g, r in games.items():
    if r["opp"] == "Clankers":
        by["%s %s" % (r["map"], r["seat"])].append(g)
for k in sorted(by, key=lambda k: (-sum(1 for g in by[k] if eps.get(g)), k)):
    if any(eps.get(g) for g in by[k]):
        print(line(k, by[k]))
