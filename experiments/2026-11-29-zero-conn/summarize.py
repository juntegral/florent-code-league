"""raw2.json -> tables.md (counts). python3 -I experiments/2026-11-29-zero-conn/summarize.py > experiments/2026-11-29-zero-conn/tables.md"""
import json, os, collections
HERE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(HERE, "raw2.json")))
def fate(h):
    if h["died"] is not None: return "dead_" + str(h["dcause"])
    if h["first_conn"] is None: return "alive_never_connected"
    if h["cuts"] and h["cuts"][-1]["reconn"] is None: return "alive_cut_not_relinked"
    return "alive_other"
tot = collections.Counter(); per = {}
for g in d:
    c = collections.Counter(fate(h) for h in g["harv"]); per[g["gid"]] = c; tot.update(c)
print("## 1. 판마다 하베스터 r150 운명 (건 수 / 판)\n")
print("| 판 | 버전 | 상대 | 맵 | 하베스터(≤r150) | 운명 |\n|---|---|---|---|---|---|")
for g in d:
    print("| %s | v%d | %s | %s | %d | %s |" % (g["gid"][-12:], g["v"], g["opp"], g["map"], len(g["harv"]), ", ".join("%s %d" % kv for kv in sorted(per[g["gid"]].items()))))
print("\n합계: " + ", ".join("%s %d" % kv for kv in sorted(tot.items())) + " (하베스터 %d)" % sum(tot.values()))
# first-ever connected (distinct physical ore tile)
print("\n## 2. 사슬 상태별 하베스터 (r150 시점 이어지지 않음, 판 9개)\n")
n_conn = sum(1 for g in d for h in g["harv"] if h["first_conn"] is not None)
print("한 번이라도 이어졌던 하베스터 %d / %d; 이어진 적 없음 %d" % (n_conn, sum(len(g["harv"]) for g in d), sum(1 for g in d for h in g["harv"] if h["first_conn"] is None)))
# cuts
cuts = [(g, h, c) for g in d for h in g["harv"] for c in h["cuts"]]
print("\n## 3. 사슬 끊김 (하베스터별 사건 %d; 같은 끊김이 하베스터 둘에 겹치면 둘로 센다)\n" % len(cuts))
print("원인:", dict(collections.Counter(c["cause"] for _, _, c in cuts)))
print("끊긴 칸 종류:", dict(collections.Counter(c["kind"] for _, _, c in cuts)))
print("끊긴 칸의 우리 코어까지 체비쇼프 거리:", dict(sorted(collections.Counter(c["d_core"] for _, _, c in cuts).items())))
print("끊긴 칸의 하베스터까지 거리:", dict(sorted(collections.Counter(c["d_harv"] for _, _, c in cuts).items())))
print("재연결(r150 이내):", sum(1 for _, _, c in cuts if c["reconn"] is not None and c["reconn"] <= 150), "/", len(cuts))
print("끊긴 뒤 재연결 안 됨:", sum(1 for _, _, c in cuts if c["reconn"] is None or c["reconn"] > 150))
print("\n| 판 | 하베스터 | 끊김 r | 원인 | 칸 d_core | 스파이크 생→끊김 | 스파이크 죽음 | 이후 근처 우리 벨트 | 그중 재손실 | 빌더 근처(≤6) | r150 살아있는 적 스파이크(≤2) |\n|---|---|---|---|---|---|---|---|---|---|---|")
for g, h, c in cuts:
    sp = c.get("spike") or {}
    print("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (g["gid"][-8:], tuple(h["xy"]), c["r"], c["cause"], c["d_core"], "%s→%s" % (sp.get("born"), c["r"]) if sp else "-",
          ("%s(%s)" % (sp.get("died"), sp.get("death_cause")) if sp else "-"), c.get("relink_belts"), c.get("relink_lost"), c.get("our_builders_within6_after"), c.get("enemy_spikes_within2_alive150")))
# first relink delay
print("\n끊김(재연결 안 됨) 중 첫 재링크 벨트가 한 개도 없던 것:", sum(1 for _, _, c in cuts if (c["reconn"] is None) and not c.get("relink_belts")), "/", sum(1 for _, _, c in cuts if c["reconn"] is None))
# builders
print("\n## 4. 빌더 (≤r150)\n")
bd = collections.Counter(); nb = 0
for g in d:
    for b in g["builders"]:
        nb += 1
        if b["died"] is not None: bd[b["cause"]] += 1
print("빌더 %d, r150 전에 죽음 %d: %s" % (nb, sum(bd.values()), dict(bd)))
print("\n| 판 | 빌더(r150 전 죽음/전체) | 죽음 원인 | 50라운드 창 일 분류(창 수) |\n|---|---|---|---|")
def lab(w):
    k = w["builds"]
    keys = set(x.split("/")[0] + "/" + x.split("/")[1] for x in k)
    if not k:
        return "idle_home" if w["mean_core_d"] <= 6 else ("walk_enemy_side" if w["min_enemy_core_d"] <= 10 else "walk_away_no_build")
    if any(x.startswith("spike/far") for x in k): return "raid_spike"
    if any(x.startswith("conveyor") or x.startswith("harvester") for x in k): return "chain_econ"
    if any(x.startswith("mine") for x in k): return "K1_mine"
    return "defend_home(gunner/spike)"
tw = collections.Counter()
for g in d:
    c = collections.Counter()
    for b in g["builders"]:
        for a, w in b["win"].items():
            c[lab(w)] += 1
    tw.update(c)
    nd = [b for b in g["builders"] if b["died"] is not None]
    print("| %s | %d/%d | %s | %s |" % (g["gid"][-12:], len(nd), len(g["builders"]), ", ".join("%s@%d" % (b["cause"], b["died"]) for b in nd) or "-", ", ".join("%s %d" % kv for kv in sorted(c.items()))))
print("\n전체 창 분류:", dict(tw), "(창=빌더×50라운드 구간)")
