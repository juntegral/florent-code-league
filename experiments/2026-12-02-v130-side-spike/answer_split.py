#!/usr/bin/env python3
"""How the posted episodes of pattern.py ended by the answer my base gave (docs/build-v130-side-spike-2026-12-02.md 1.3):
none of my spikes beside, beside S only, beside B only, beside both (the user's side tile). Same filter as summ_pattern.py.
  python3 -I answer_split.py pattern_all.jsonl [--maxc 8] [--heal 1] [--opp TF,Clankers]"""
import json
import sys
from collections import defaultdict

P = sys.argv[1]
MAXC = int(sys.argv[sys.argv.index("--maxc") + 1]) if "--maxc" in sys.argv else 8
HEAL = int(sys.argv[sys.argv.index("--heal") + 1]) if "--heal" in sys.argv else 1
OPP = set(sys.argv[sys.argv.index("--opp") + 1].split(",")) if "--opp" in sys.argv else None
g = defaultdict(list)
for l in open(P):
    r = json.loads(l)
    if r.get("none") or "err" in r or r["cS"] > MAXC or r["heals"] < HEAL or (OPP and r["opp"] not in OPP):
        continue
    s = r["our_spikes"]
    k = "both" if s["both"] else ("S" if s["S"] and not s["B"] else ("B" if s["B"] and not s["S"] else
                                                                       ("S+B" if s["S"] else "none")))
    g[k].append(r)
print("| 우리 답 | 꼴 | 길이 중앙 | 적 일꾼 죽음 | 적 가시 죽음 | 떠남 | 판 끝 | 적 치유 / 꼴 | 우리 치유 / 꼴 | 곁에서 잃은 우리 컨베이어 / 꼴 |")
print("|---|---|---|---|---|---|---|---|---|---|")
for k in ("none", "S", "B", "S+B", "both"):
    v = g.get(k, [])
    if not v:
        continue
    e = defaultdict(int)
    for r in v:
        e[r["end"]] += 1
    L = sorted(r["len"] for r in v)
    n = len(v)
    print("| %s | %d | %d | %d (%.0f%%) | %d (%.0f%%) | %d | %d | %.1f | %.1f | %.2f |" % (
        k, n, L[n // 2], e["builder_dead"], 100.0 * e["builder_dead"] / n, e["spike_dead"], 100.0 * e["spike_dead"] / n,
        e["left"], e["game_over"], sum(r["heals"] for r in v) / n, sum(r["our_heals"] for r in v) / n,
        sum(r["lost"].get("conveyor", 0) for r in v) / n))
