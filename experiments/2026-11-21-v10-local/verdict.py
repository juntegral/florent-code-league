#!/usr/bin/env python3
"""Section 7/8 scene readings of docs/selection-argument-homecut.md, counted from scene.jsonl (scene.py) in the order the
games finished (the "first N games" of section 8). Local games against threat probes and v4d: a mechanism check, not an
evaluation (section 11 item 3); the win rate is reported only.
  python3 -I verdict.py scene.jsonl > verdict.txt"""
import json
import sys

rows = [json.loads(l) for l in open(sys.argv[1])]


def of(entry):
    return [s for s in rows if s["entry"] == entry]


def sw_on(entry, name):
    on = {"c_report.py": {"sense", "heal", "rebuild", "reserve"}, "c_report_all.py": {"sense", "heal", "rebuild", "reserve",
          "duel", "ring", "flow"}, "c_report_duel.py": {"sense", "heal", "rebuild", "reserve", "duel"},
          "c_report_ring.py": {"sense", "heal", "rebuild", "reserve", "ring"},
          "c_report_flow.py": {"sense", "heal", "rebuild", "reserve", "flow"}}
    return name in on.get(entry.split("/")[-1], set()) and entry.startswith("bots/v10/")


ENTRIES = sorted(set(s["entry"] for s in rows))
print("entries: %s" % ", ".join(ENTRIES))

print("\n== home.sense (행동: 코어 시야 안의 첫 타격 뒤 2라운드 안에 cls != INTACT, 알림 칸이 실림)")
for ent in ENTRIES:
    G = [s for s in of(ent) if any(e["vis"] and not e["spike"] for e in s["hits"])]
    six = G[:6]
    hv = [e for s in six for e in s["hits"] if e["vis"] and not e["spike"]]
    cls2 = sum(1 for e in hv if e["cls_delay"] is not None and e["cls_delay"] <= 2)
    al = [e["alert_delay"] for e in hv]
    al3 = sum(1 for d in al if d is not None and d <= 3)
    quiet = [s for s in of(ent) if s["alert_rounds"] and not s["hits"] and not s["duel"] and s["ring_barrier_first"] is None
             and not s["kills"]]
    print("  %-30s games with such hits %d; first six: hits %d, cls<=2r %d, alert carried <=3r %d (any delay %d); "
          "alerts in a game with no enemy hit, kill, ring building or duel: %d game(s) %s" % (
              ent, len(G), len(hv), cls2, al3, sum(1 for d in al if d is not None),
              len(quiet), [(s["opp"].split("/")[-1], s["map"], s["seat"]) for s in quiet][:4]))

print("\n== line.heal (행동: 닿을 수 있고 보인 k=1 타격 절반 이상을 치료한 판, 첫 여섯 판: 4 이상 적중, 1 이하 빗나감)")
for ent in ENTRIES:
    G = []
    for s in of(ent):
        rk = [e for e in s["hits"] if e["reachable"] and e["k0"] <= 1 and not e["spike"] and e["vis"]]
        if rk:
            G.append((s, rk))
    six = G[:6]
    half = sum(1 for s, rk in six if sum(1 for e in rk if e["heals"]) * 2 >= len(rk))
    allk = [e for s, rk in G for e in rk]
    healed = [e for e in allk if e["heals"]]
    held = [e for e in healed if e["held"]]
    unreach = [e for s in of(ent) for e in s["hits"] if not e["reachable"] and not e["spike"]]
    k3 = [e for s in of(ent) for e in s["hits"] if e["kmax"] >= 3]
    verdict = "적중" if half >= 4 else ("빗나감" if half <= 1 else "판정 불가")
    if len(six) < 6:
        verdict += " (여섯 판 미만: %d)" % len(six)
    print("  %-30s games %d, first six with >= half healed: %d -> %s; all such episodes %d, healed %d, held among healed %d;"
          " unreachable episodes %d (healed %d, held %d); k>=3 episodes %d" % (
              ent, len(G), half, verdict if sw_on(ent, "heal") else "(switch off: baseline)", len(allk), len(healed),
              len(held), len(unreach), sum(1 for e in unreach if e["heals"]), sum(1 for e in unreach if e["held"]), len(k3)))
    for s, rk in G:
        for e in rk:
            if e["heals"] and not e["held"]:
                print("     healed but lost: %s %s seat %s tile (%d,%d) r0 %d first heal %d heals %d hits %d killed %d (%s)" % (
                    s["opp"].split("/")[-1], s["map"], s["seat"], e["x"], e["y"], e["r0"], e["heal_first"], e["heals"], e["n"],
                    e["killed"], s["replay"]))

print("\n== line.rebuild (행동: 끊는 손실이 난 첫 여섯 판에서 다시 열림; 결과는 여섯 판으로 못 가름)")
for ent in ENTRIES:
    G = [s for s in of(ent) if any(k["hit"] for k in s["kills"])]
    six = G[:6]
    with_reopen = sum(1 for s in six if (s["bot_stats"].get("ld_reopen") or 0) > 0)
    board = sum(1 for s in six if s["reopen"])
    print("  %-30s games with a hit-kill %d; first six: with R_REOPEN sent %d, with a board CLOSED->OPEN %d; logged rebuilds"
          " (bot) %d" % (ent, len(G), with_reopen, board, sum(s["bot_stats"].get("ld_rebuilds") or 0 for s in of(ent))))

print("\n== gate.reserve (행동: cls != INTACT 출발에서 알림 받은 빌더가 출격조에 없다)")
for ent in ENTRIES:
    D = [d for s in of(ent) for d in s["departures"]]
    pr = [d for d in D if d["cls"]]
    print("  %-30s departures %d, under cls != INTACT %d, responder in squad then %d; INTACT departures that took the "
          "builder carried as responder %d" % (ent, len(D), len(pr), sum(len(d["violation"]) for d in pr),
                                                 sum(len(d.get("intact_took_responder", [])) for d in D)))

print("\n== line.duel (행동·결과: 맞댄 적 가시가 16라운드 안에 없어짐; 첫 네 번 가운데 절반 이상이 살아 있으면 빗나감."
      " 카드 예측: 그 옆 손실은 줄지 않음, 기준 717칸 / 191개 = 3.75)")
for ent in ENTRIES:
    du = [d for s in of(ent) for d in s["duel"]]
    four = du[:4]
    alive = sum(1 for d in four if d["gone"] is None or d["gone"] > 16)
    gone = [d["gone"] for d in du if d["gone"] is not None]
    lost = [d.get("line_lost_beside", 0) for d in du]
    print("  %-30s duel spikes %d (bot %d); first four still standing after 16r: %d -> %s; gone <=16r %d / %d, median rounds"
          " to gone %s; our line lost beside the dueled spike per duel: mean %.2f" % (
              ent, len(du), sum(s["bot_stats"].get("ld_duel_spikes") or 0 for s in of(ent)), alive,
              ("빗나감" if alive >= 2 else "적중") if sw_on(ent, "duel") and len(four) == 4 else "(switch off or < 4)",
              sum(1 for g in gone if g <= 16), len(du), sorted(gone)[len(gone) // 2] if gone else None,
              (sum(lost) / float(len(lost))) if lost else 0.0))

print("\n== ring.hold (행동: 고리 장벽 또는 입구 손실 뒤 빈 입구에 코어를 향한 컨베이어; 결과: 적이 잡은 입구 최댓값,"
      " entrance_blocker 판 첫 네 판)")
for ent in ENTRIES:
    G = [s for s in of(ent) if s["opp"].endswith("entrance_blocker.py")]
    four = G[:4]
    mx = [s["max_entr_enemy"] for s in four]
    ok = sum(1 for m in mx if m <= 3)
    bad = sum(1 for m in mx if m >= 6)
    print("  %-30s entrance_blocker games %d; bot ring conveyors %d over all games; first four: max entrances held by the"
          " enemy %s (<=3: %d, >=6: %d)%s; all entrance_blocker games %s, wins %d/%d" % (
              ent, len(G), sum(s["bot_stats"].get("ld_ring_conv") or 0 for s in of(ent)), mx, ok, bad,
              (" -> " + ("적중" if ok >= 3 else ("빗나감" if bad >= 3 else "판정 불가"))) if sw_on(ent, "ring") and len(four) == 4 else "",
              [s["max_entr_enemy"] for s in G], sum(1 for s in G if s["winner"] == s["seat"]), len(G)))

print("\n== gate.flow (행동: cls != INTACT, 볼티움 유입 0, 재고 60-139이면 출발 없음; 반증: 붙잡힌 첫 네 판 가운데 둘 이상이 끝까지"
      " 출발 없이 끝남)")
for ent in ENTRIES:
    G = [s for s in of(ent) if (s["bot_stats"].get("flow_hold") or 0) > 0]
    four = G[:4]
    nodep = sum(1 for s in four if not s["departures"])
    print("  %-30s games with a hold %d; first four ending with no departure: %d%s; detail %s" % (
        ent, len(G), nodep, (" -> " + ("빗나감" if nodep >= 2 else "반증 없음")) if sw_on(ent, "flow") and len(four) == 4 else "",
        [(s["opp"].split("/")[-1], s["map"], s["seat"], s["bot_stats"].get("flow_hold"), len(s["departures"]),
          s["winner"] == s["seat"]) for s in G][:8]))
