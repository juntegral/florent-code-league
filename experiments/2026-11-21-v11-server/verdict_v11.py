#!/usr/bin/env python3
"""Section 8 readings of docs/selection-argument-homecut.md (the BASE switches home.sense, line.heal, line.rebuild) for v11's
server games (version 10, scene_v11.jsonl), with v10's band games (version 9) and v4d's band games (version 5) of
experiments/2026-11-21-v10-server/scene_server.jsonl as baselines (same opponent submissions). A copy of
experiments/2026-11-21-v10-server/verdict_server.py with the names changed and the v10 baseline added (no definition changed).
The gate.reserve block keeps v10's local definition for reference; gate.reserve2's pre-registered reading is switch_scenes.py.
  python3 -I experiments/2026-11-21-v11-server/verdict_v11.py scene_v11.jsonl go_home_v11.jsonl > verdict_tables.txt"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASEROWS = os.path.join(HERE, "..", "2026-11-21-v10-server", "scene_server.jsonl")

ECO = "oresund"
rows = [json.loads(l) for l in open(sys.argv[1])]
base = [json.loads(l) for l in open(BASEROWS)]
v11 = [s for s in rows if s["meta"]["version"] == 10]
v10b = [s for s in base if s["meta"]["version"] == 9 and s["meta"]["kind"] == "unrated"]
v4d = [s for s in base if s["meta"]["version"] == 5]
gh = {}
if len(sys.argv) > 2:
    for l in open(sys.argv[2]):
        x = json.loads(l)
        gh[x["gid"]] = x


def tag(s):
    m = s["meta"]
    return "%s %s %s#%s %s %s" % (m["opponent"][:9], m["map"], m["match_id"][:8], m["n"], m["us"], "W" if m["won"] else "L")


def combat(S):
    return [s for s in S if s["meta"]["map"] != ECO]


def pct(a, b):
    return "%d/%d" % (a, b)


print("v11 games %d (combat %d), v10 baseline games %d, v4d baseline games %d (combat %d)" % (len(v11), len(combat(v11)), len(v10b), len(v4d), len(combat(v4d))))

# ------------------------------------------------------------------ home.sense
print("\n== home.sense (행동). 반증: 코어 시야 안 타격이 있는 첫 여섯 판에서 알림이 절반 미만의 타격에만 뜸; 적의 손이 안 닿은 판에서 알림")
for name, S in (("v11", v11), ("v10", v10b), ("v4d", v4d)):
    G = [s for s in S if any(e["vis"] and not e["spike"] for e in s["hits"])]
    six = G[:6]
    hv = [e for s in six for e in s["hits"] if e["vis"] and not e["spike"]]
    hv_all = [e for s in G for e in s["hits"] if e["vis"] and not e["spike"]]

    def cnt(H):
        c2 = sum(1 for e in H if e["cls_delay"] is not None and e["cls_delay"] <= 2)
        a3 = sum(1 for e in H if e["alert_delay"] is not None and e["alert_delay"] <= 3)
        aany = sum(1 for e in H if e["alert_delay"] is not None and (e["killed"] is None or e["r0"] + e["alert_delay"] <= e["killed"]))
        both = sum(1 for e in H if e["cls_delay"] is not None and e["cls_delay"] <= 2 and e["alert_delay"] is not None
                   and e["alert_delay"] <= 3)
        return c2, a3, aany, both
    c2, a3, aany, both = cnt(hv)
    C2, A3, AANY, BOTH = cnt(hv_all)
    print("  %s: games with such hits %d; first six: hits %d, cls<=2r %d, alert carried <=3r %d, alert carried before the kill %d,"
          " both (cls<=2r and alert<=3r) %d; all games: hits %d, cls<=2r %d, alert<=3r %d, before kill %d, both %d" % (
              name, len(G), len(hv), c2, a3, aany, both, len(hv_all), C2, A3, AANY, BOTH))
    if name == "v11":
        print("    first six: %s" % [tag(s) for s in six])
        miss = [(tag(s), e["x"], e["y"], e["r0"], e["cls_delay"], e["alert_delay"], e["killed"], e["k0"], e["kind"])
                for s in G for e in s["hits"] if e["vis"] and not e["spike"] and (e["alert_delay"] is None or e["alert_delay"] > 3)]
        print("    hits in core vision with no alert within 3r (all games): %d %s" % (len(miss), miss[:20]))
    quiet = [s for s in S if s["touched"] is None]
    qa = [s for s in quiet if s["alert_eps"]]
    print("  %s: games never touched %d, of which with an alert %d %s" % (name, len(quiet), len(qa), [tag(s) for s in qa]))
    eps = [(tag(s), a) for s in S for a in s["alert_eps"]]
    nocause = [(t, a["r"], a["tile"], a["cause"]) for t, a in eps if a["cause"] == ["none"]]
    own = [(t, a["r"], a["tile"], a["cause"]) for t, a in eps if any(c.endswith("own") for c in a["cause"])
           and not any(c in ("attack",) or c.startswith("fire") or c.endswith("enemy") for c in a["cause"])]
    print("  %s: alert episodes %d; with no enemy cause found on the tile in [ra-4, ra] %d %s; caused only by our own spike %d %s" % (
        name, len(eps), len(nocause), nocause[:12], len(own), own[:8]))
    if name == "v11":
        from collections import Counter
        print("    alert episode causes: %s" % Counter(tuple(a["cause"]) for t, a in eps).most_common(12))

# ------------------------------------------------------------------ line.heal
print("\n== line.heal (행동). 닿을 수 있고 보인 k=1 타격이 있는 첫 여섯 판 가운데 그런 타격 절반 이상을 치료한 판: 4 이상 적중, 1 이하 빗나감, 2-3 판정 불가")
VAR = (("seen=core|builder, latency 2 (scene.py)", lambda e: e["seen"] and e["reachable"]),
       ("seen=core|builder, latency 1 (P5)", lambda e: e["seen"] and e["reach1"]),
       ("seen=core only, latency 2 (local verdict.py)", lambda e: e["vis"] and e["reachable"]),
       ("seen=core only, latency 1", lambda e: e["vis"] and e["reach1"]))
for vname, f in VAR:
    for name, S in (("v11", combat(v11)), ("v10", combat(v10b)), ("v4d", combat(v4d))):
        G = []
        for s in S:
            rk = [e for e in s["hits"] if f(e) and e["k0"] <= 1 and not e["spike"]]
            if rk:
                G.append((s, rk))
        six = G[:6]
        half = [s for s, rk in six if sum(1 for e in rk if e["heals"]) * 2 >= len(rk)]
        allk = [e for s, rk in G for e in rk]
        healed = [e for e in allk if e["heals"]]
        held = [e for e in healed if e["held"]]
        allhalf = sum(1 for s, rk in G if sum(1 for e in rk if e["heals"]) * 2 >= len(rk))
        v = "적중" if len(half) >= 4 else ("빗나감" if len(half) <= 1 else "판정 불가")
        if len(six) < 6:
            v += " (여섯 판 미만)"
        print("  [%s] %s: games %d; first six >= half healed %d -> %s; all games >= half healed %d/%d; episodes %d, healed %d (%.3f),"
              " held among healed %d, held among not healed %d/%d" % (
                  vname, name, len(G), len(half), v if name == "v11" else "(기준)", allhalf, len(G), len(allk), len(healed),
                  len(healed) / float(len(allk)) if allk else 0, len(held), sum(1 for e in allk if not e["heals"] and e["held"]),
                  sum(1 for e in allk if not e["heals"])))
        if name == "v11" and vname.startswith("seen=core|builder, latency 2"):
            for s, rk in six:
                print("     %s: such hits %d, healed %d %s" % (tag(s), len(rk), sum(1 for e in rk if e["heals"]),
                                                            [(e["x"], e["y"], e["r0"], e["heals"], e["killed"], e["d_near"], e["hp0"]) for e in rk]))
print("\n== line.heal (결과: 치료자가 붙은 칸이 k<=2에서 버팀; g명이 매 라운드 치료했는데 깨짐 -> 규칙 탐침)")
for name, S in (("v11", combat(v11)), ("v10", combat(v10b)), ("v4d", combat(v4d))):
    H = [(s, e) for s in S for e in s["hits"] if e["heals"]]
    lost = [(s, e) for s, e in H if not e["held"]]
    print("  %s: healed hit episodes %d, held %d, killed %d" % (name, len(H), len(H) - len(lost), len(lost)))
    if name == "v11":
        for s, e in lost:
            print("     killed after heal: %s tile (%d,%d) %s r0 %d heal_first %s killed %d heals %d hits %d kmax %d spike %s detail %s" % (
                tag(s), e["x"], e["y"], e["kind"], e["r0"], e["heal_first"], e["killed"], e["heals"], e["n"], e["kmax"], e["spike"],
                e.get("heal_detail")))
print("\n== line.heal (카드에만 있는 예측, 재료로만: 닿을 수 없는 타격과 k>=3에서는 치료가 칸을 못 구함)")
for name, S in (("v11", combat(v11)), ("v10", combat(v10b)), ("v4d", combat(v4d))):
    un = [e for s in S for e in s["hits"] if not e["reachable"] and not e["spike"]]
    k3 = [e for s in S for e in s["hits"] if e["kmax"] >= 3]
    print("  %s: unreachable (latency 2) episodes %d: healed %d, held %d (held and healed %d); k>=3 episodes %d: held %d, healed %d" % (
        name, len(un), sum(1 for e in un if e["heals"]), sum(1 for e in un if e["held"]),
        sum(1 for e in un if e["held"] and e["heals"]), len(k3), sum(1 for e in k3 if e["held"]), sum(1 for e in k3 if e["heals"])))
    if name == "v11":
        print("     unreachable but healed and held: %s" % [(tag(s), e["x"], e["y"], e["r0"], e["d_near"], e["hp0"], e["k0"])
                                                         for s in combat(v11) for e in s["hits"]
                                                         if not e["reachable"] and not e["spike"] and e["heals"] and e["held"]][:10])

# ------------------------------------------------------------------ line.rebuild
print("\n== line.rebuild (행동). 반증: 끊는 손실이 난 첫 여섯 판에서 다시 열림이 한 번도 없음; 살아 있는 적 가시 범위 안에 다시 지음(한 번이라도)")
for name, S in (("v11", combat(v11)), ("v10", combat(v10b)), ("v4d", combat(v4d))):
    G = [s for s in S if any(k["hit"] for k in s["kills"])]
    six = G[:6]

    def reo(s):
        first = min(k["r"] for k in s["kills"] if k["hit"])
        return [x for x in s["reopen"] if x[0] >= first]
    print("  %s: games with a hit-kill %d; first six: board CLOSED->OPEN after the first hit-kill %d games, any CLOSED->OPEN %d games,"
          " R_REOPEN(ld) report seen %d games; all such games: reopen after hit-kill %d/%d, ld reports %d/%d" % (
              name, len(G), sum(1 for s in six if reo(s)), sum(1 for s in six if s["reopen"]),
              sum(1 for s in six if any(p["kind"] == "ld" for p in s["reopen_reports"])),
              sum(1 for s in G if reo(s)), len(G), sum(1 for s in G if any(p["kind"] == "ld" for p in s["reopen_reports"])), len(G)))
    from collections import Counter
    print("     R_REOPEN reports by kind (all combat games): %s; board CLOSED->OPEN total %d (with a line kill in the 40r before %d,"
          " with an R_REOPEN report on the tile in the 6r before %d)" % (
              dict(Counter(p["kind"] for s in S for p in s["reopen_reports"])), sum(len(s["reopen"]) for s in S),
              sum(1 for s in S for x in s["reopen_cut"] if x["kill_before"]), sum(1 for s in S for x in s["reopen_cut"] if x["report_before"])))
    if name == "v11":
        print("     first six: %s" % [(tag(s), len(reo(s)), [p for p in s["reopen_reports"] if p["kind"] == "ld"][:3]) for s in six])
    kh = [(s, k) for s in S for k in s["rebuild2"] if k["healed_before"]]
    print("  %s: kills of a tile we had healed in the 20r before %d; rebuilt on the tile within 2r %d (by a builder that healed it %d)" % (
        name, len(kh), sum(1 for s, k in kh if k["rebuilt2"]), sum(1 for s, k in kh if k["rebuilt2"] and k.get("by_healer"))))
    allk = [(s, k) for s in S for k in s["rebuild2"]]
    print("  %s: all line kills %d (hit %d, in spike reach %d); rebuilt within 2r %d; rebuilt within 10r %d" % (
        name, len(allk), sum(1 for s, k in allk if k["hit"]), sum(1 for s, k in allk if k["spike"]),
        sum(1 for s, k in allk if k["rebuilt2"]), sum(len(s["rebuilds"]) for s in S)))
    sp = [(tag(s), d) for s in S for d in s["rebuild_in_spike_detail"]]
    print("  %s: rebuilds (<=10r) inside a live enemy spike's reach %d, by a builder that had healed the tile %d %s" % (
        name, len(sp), sum(1 for t, d in sp if d["by_healer"]), sp[:8]))

# ------------------------------------------------------------------ gate.reserve
print("\n== gate.reserve (행동). cls != INTACT 출발에서 알림 받은 빌더가 출격조에 없고 떠난 뒤에도 알림 칸 옆에 있다. 반증: 알림 받은 빌더가 출격조로 떠남(한 번이라도)")
D = [(s, d) for s in combat(v11) for d in s["departures"]]
P = [(s, d) for s, d in D if d["cls"]]
print("  v11: departures %d, under cls != INTACT %d (PRESSED %d, CUT %d)" % (len(D), len(P), sum(1 for s, d in P if d["cls"] == 1),
                                                                           sum(1 for s, d in P if d["cls"] == 2)))
viol = sum(len(d["violation"]) for s, d in P)
strict = [(tag(s), d["r"], i["num"]) for s, d in P for i in d["resp_info"] if i["in_squad_r_r3"]]
print("  v11: responder carried in the departure round and in that round's squad mask (scene.py) %d; any responder carried in [r-4, r]"
      " found in the squad mask in [r, r+3] %d %s" % (viol, len(strict), strict))
print("  v11: INTACT departures that took the responder carried that round %d" % sum(len(d["intact_took_responder"]) for s, d in D))
for s, d in P:
    print("     %s dep r%d cls %d squad %s responders %s" % (tag(s), d["r"], d["cls"], d["squad"],
                                                         [(i["num"], i["tile"], i["dist"], i["tile_still_carried"]) for i in d["resp_info"]]))
stay = [i for s, d in P for i in d["resp_info"]]
print("  v11: responders at cls != INTACT departures %d; Manhattan distance to the alert tile <= 2 at r %d, r+5 %d, r+10 %d (alive at r+10 %d)" % (
    len(stay), sum(1 for i in stay if i["dist"]["0"] is not None and i["dist"]["0"] <= 2),
    sum(1 for i in stay if i["dist"]["5"] is not None and i["dist"]["5"] <= 2),
    sum(1 for i in stay if i["dist"]["10"] is not None and i["dist"]["10"] <= 2), sum(1 for i in stay if i["dist"]["10"] is not None)))
nores = [(tag(s), d["r"], d["cls"]) for s, d in P if not d["resp_info"]]
print("  v11: cls != INTACT departures with no responder carried in [r-4, r] %d %s" % (len(nores), nores))
print("\n== gate.reserve (결과, 재료로만): 압박·끊김 출발(분석용 정의, experiments/2026-11-21-homecut-why/go_home.py) 뒤 30라운드에 이어진 하베스터가 준 판."
      " 기준 v4d(선택에 쓴 판): 0.595(25/42, WHY/go_home.txt)")
if gh:
    F = []
    for s in combat(v11):
        x = gh.get(s["meta"]["gid"])
        if x and x.get("deps"):
            F.append((s, x["deps"][0]))
    for cls in ("INTACT", "PRESSED", "CUT"):
        R = [(s, d) for s, d in F if d["class"] == cls]
        print("  v11 first departure %-8s %d: lower %d / same %d / higher %d; PLACE %d, FIRE %d, won %d" % (
            cls, len(R), sum(1 for s, d in R if d["conn_d30"] < 0), sum(1 for s, d in R if d["conn_d30"] == 0),
            sum(1 for s, d in R if d["conn_d30"] > 0), sum(1 for s, d in R if d["place"]), sum(1 for s, d in R if d["fire"]),
            sum(1 for s, d in R if s["meta"]["won"])))
    nod = [s for s in combat(v11) if not (gh.get(s["meta"]["gid"]) or {}).get("deps")]
    print("  v11 combat games with no departure %d: won %d %s" % (len(nod), sum(1 for s in nod if s["meta"]["won"]), [tag(s) for s in nod]))
    agree = [(d["class"], s["departures"][0]["cls"]) for s, d in F if s["departures"]]
    from collections import Counter
    print("  bot cls at the first departure vs analysis class: %s" % dict(Counter(agree)))
