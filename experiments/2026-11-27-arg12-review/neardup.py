#!/usr/bin/env python3
"""arg12 review: near-duplicate games in the count sample P (experiments/2026-11-27-arg12-count/rows.jsonl.gz; committed rows, no
decode). Two games are near duplicates when opponent, our version, map, seat and game length match and our builders' death rounds
agree in >= 80% (Jaccard) - the same bots on the same map replaying almost the same game. Second test (prefix twins): the
same key, our builders' death rounds <= r300 identical and our Ti at r150 within 5 - the two games share their first ~150 rounds,
so every <= r150 count of the sample counts that prefix twice. Counts only.
Usage: python3 -I experiments/2026-11-27-arg12-review/neardup.py > experiments/2026-11-27-arg12-review/neardup_log.txt"""
import gzip
import json
import os
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
rows = [json.loads(l) for l in gzip.open(os.path.join(os.path.dirname(HERE), "2026-11-27-arg12-count", "rows.jsonl.gz"), "rt")]
print("$ python3 -I experiments/2026-11-27-arg12-review/neardup.py")
print("bot row keys:", sorted(rows[0]["bots"][0].keys()) if rows[0]["bots"] else None)


def deaths(r):
    return set((b.get("died"), b.get("born")) for b in r["bots"] if b.get("died") is not None)


grp = defaultdict(list)
for r in rows:
    grp[(r["opp_name"], r["version"], r["map"], r["seat"])].append(r)
pairs = []
for k, rs in grp.items():
    for i in range(len(rs)):
        for j in range(i + 1, len(rs)):
            a, b = deaths(rs[i]), deaths(rs[j])
            if not a and not b:
                continue
            jac = len(a & b) / float(len(a | b))
            if jac >= 0.8 and abs(rs[i]["rounds"] - rs[j]["rounds"]) <= 5:
                pairs.append((k, rs[i]["match_id"][:8], rs[i]["game"], rs[j]["match_id"][:8], rs[j]["game"], round(jac, 2)))
par = {}


def find(x):
    while par.get(x, x) != x:
        x = par[x]
    return x


for p in pairs:
    a, b = (p[1], p[2]), (p[3], p[4])
    par.setdefault(a, a)
    par.setdefault(b, b)
    par[find(a)] = find(b)
cl = defaultdict(set)
for x in par:
    cl[find(x)].add(x)
extra = sum(len(v) - 1 for v in cl.values())
print("near-duplicate pairs %d; clusters %d; games that are extra copies %d of %d" % (len(pairs), len(cl), extra, len(rows)))
by = defaultdict(int)
for p in pairs:
    by[p[0][0]] += 1
print("pairs by opponent:", dict(by))
for p in pairs:
    print("  ", p)


def d300(r):
    return sorted(b["died"] for b in r["bots"] if b.get("died") is not None and b["died"] <= 300)


def ti150(r):
    s = r["snaps"].get("150") or r["snaps"].get(150) or {}
    return s.get("ti")


tw = []
for k, rs in grp.items():
    for i in range(len(rs)):
        for j in range(i + 1, len(rs)):
            a, b = rs[i], rs[j]
            if ti150(a) is None or ti150(b) is None:
                continue
            if d300(a) == d300(b) and abs(ti150(a) - ti150(b)) <= 5 and (d300(a) or ti150(a) == ti150(b)):
                tw.append((k, a["match_id"][:8], a["game"], a["kind"], b["match_id"][:8], b["game"], b["kind"], d300(a)[:6]))
par2 = {}


def find2(x):
    while par2.get(x, x) != x:
        x = par2[x]
    return x


for p in tw:
    a, b = (p[1], p[2]), (p[4], p[5])
    par2.setdefault(a, a)
    par2.setdefault(b, b)
    par2[find2(a)] = find2(b)
cl2 = defaultdict(set)
for x in par2:
    cl2[find2(x)].add(x)
print("prefix-twin pairs %d; clusters %d; extra copies %d of %d games" % (len(tw), len(cl2), sum(len(v) - 1 for v in cl2.values()), len(rows)))
byo = defaultdict(int)
for v in cl2.values():
    k = [p[0] for p in tw if (p[1], p[2]) in v][0]
    byo[(k[0], k[1])] += len(v) - 1
print("extra copies by (opponent, version):", dict(byo))
for p in tw:
    print("  ", p)
