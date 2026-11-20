#!/usr/bin/env python3
"""plan.md 근거: v4d의 사격이 GO에 간 판에서 PLACE 관문(bots/v4d/strike.py:99-105)의 세 조건 가운데 무엇이 안 섰는지 센다.
  ready  = 도착 보고 수 >= 묶음 인원, 또는 (도착 >= 1 이고 GO 뒤 arrive_wait 60 라운드 초과)   (strike.py:100-101)
  volt   = ammo // 2 + voltium >= fire_volt 140                                              (strike.py:67, :102)
  ti     = titanium >= min(fire_ti 420, need_ti)  -> 여기서는 need_ti를 모르므로 두 문턱으로 센다: 420(위쪽 한계), 그리고
           '센티넬 2대 값'의 대용 150 (scale 2.2-2.5에서 30*(s)+30*(s+0.2)=138-156, [모형])
읽는 것: 우리 store 슬롯 0(머리: phase)과 슬롯 11(묶음: mask, built, arrived; bots/v4d/comms.py:143-150), 라운드별 titanium,
ammo, voltium(해독기의 JS 칸, tools/replay/schema.md:83-87). 이미 받은 리플레이만 읽는다(네 팀 폴더의 games.json; 봉한 맵은 그 목록에 없다).
Usage: python3 -I experiments/2026-11-20-band-anatomy/plan_place_gate.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402

ARRIVE_WAIT, FIRE_VOLT, FIRE_TI, LEAN_TI = 60, 140, 420, 150


def games():
    for team in ("pantheon", "the-flotte-experience", "lorem-ipsum", "big-o"):
        g = json.load(open(os.path.join(HERE, team, "games.json"), encoding="utf-8"))
        if isinstance(g, dict):
            g = g["games"]
        for x in g:
            n = x.get("game", x.get("n"))
            us = x.get("seat", x.get("us"))
            won = x.get("we_won", x.get("won"))
            yield team, "%s_%d_%s" % (x["match_id"][:8], n, x["map"]), us, won, x["replay"]


def series(path, us):
    rp = decode.read_replay(path)
    key = "a" if us == "A" else "b"
    out = []
    cur = None
    for turn in rp.get("turns", []):
        for u in turn.get("updates", []):
            if "update_players" in u:
                p = u["update_players"].get("players", {}).get(key)
                if p and p.get("communication"):
                    cur = [v & 0xFFFFFFFF for v in p["communication"]]
        out.append(cur)
    return out


def popcount(x):
    return bin(x).count("1")


tot = {"go": 0, "placed": 0, "noplace": 0}
why = {}
print("team game W/L go place | rounds in GO | never-ready/never-volt/never-ti420 | first round all three hold with ti>=150 | binding")
for team, gid, us, won, path in games():
    if not os.path.exists(path):
        print("%s %s replay missing" % (team, gid))
        continue
    comm = series(path, us)
    D = decode.decode(path, True)
    rows = D["rounds"]
    go = place = None
    stat = {"n": 0, "ready": 0, "volt": 0, "ti420": 0, "ti150": 0, "all420": 0, "arr_max": 0, "squad": 0}
    lean_first = None
    for r, c in enumerate(comm):
        if c is None or not (c[0] >> 24) & 1 or (c[0] >> 14) & 7 != 0:
            continue
        ph = (c[0] >> 18) & 7
        if ph >= 1 and go is None:
            go = r
        if ph >= 2 and place is None:
            place = r
        if ph != 1 or place is not None or r >= len(rows):
            continue
        sq = c[11]
        n_sq = popcount(sq & 127)
        arrived = (sq >> 16) & 7
        me = rows[r][us]
        stock = me.get("ammo", 0) // 2 + me.get("voltium", 0)
        ti = me.get("titanium", 0)
        ready = n_sq > 0 and (arrived >= n_sq or (arrived >= 1 and r - go > ARRIVE_WAIT))
        ready_lean = arrived >= 1
        stat["n"] += 1
        stat["ready"] += ready
        stat["volt"] += stock >= FIRE_VOLT
        stat["ti420"] += ti >= FIRE_TI
        stat["ti150"] += ti >= LEAN_TI
        stat["all420"] += ready and stock >= FIRE_VOLT and ti >= FIRE_TI
        stat["arr_max"] = max(stat["arr_max"], arrived)
        stat["squad"] = max(stat["squad"], n_sq)
        if lean_first is None and ready_lean and stock >= FIRE_VOLT and ti >= LEAN_TI:
            lean_first = r
    if go is None:
        continue
    tot["go"] += 1
    tot["placed" if place is not None else "noplace"] += 1
    n = max(stat["n"], 1)
    bind = []
    if stat["ready"] == 0:
        bind.append("no_arrival" if stat["arr_max"] == 0 else "ready_never")
    if stat["volt"] == 0:
        bind.append("volt_never")
    if stat["ti420"] == 0:
        bind.append("ti420_never")
    if not bind:
        bind.append("each_held_sometime")
    lab = "W" if won else "L"
    if place is None:
        for b in bind:
            why[b] = why.get(b, 0) + 1
        why["lean_possible"] = why.get("lean_possible", 0) + (lean_first is not None)
    print("%-22s %-26s %s go=%s place=%s | GO rounds %d squad %d arrived_max %d | ready %d volt %d ti420 %d ti150 %d | lean_first=%s | %s" % (
        team, gid, lab, go, place, stat["n"], stat["squad"], stat["arr_max"], stat["ready"], stat["volt"], stat["ti420"],
        stat["ti150"], lean_first, ",".join(bind)))
print()
print("games that reached GO: %d, placed %d, never placed %d" % (tot["go"], tot["placed"], tot["noplace"]))
print("never placed, by condition that never held (a game can count in several):", json.dumps(why, sort_keys=True))
