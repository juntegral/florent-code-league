#!/usr/bin/env python3
"""plan.md 근거: 이 폴더의 losstag 출력(네 팀 폴더의 tags/, losstag/)에서 v4d 전투 판의 사격 단계 시점을 모아
GO->PLACE 간격, PLACE->FIRE 간격, 승패를 센다. 새 판을 돌리지 않고 리플레이도 열지 않는다(이미 있는 꼬리표만 읽는다).
Usage: python3 -I experiments/2026-11-20-band-anatomy/plan_strike_gaps.py"""
import glob
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DIRS = [("pantheon", "tags"), ("the-flotte-experience", "losstag"), ("lorem-ipsum", "losstag"), ("big-o", "tags")]
rows = []
for team, sub in DIRS:
    for f in sorted(glob.glob(os.path.join(HERE, team, sub, "*.json"))):
        d = json.load(open(f, encoding="utf-8"))
        m = d["metrics"]
        s = m["strike"]
        if s.get("mode") != "war":
            continue
        us = m["us"]
        rows.append({"team": team, "game": os.path.basename(f)[:-5], "win": m["winner"] == us, "end": m["end_round"],
                     "wc": m["win_condition"], "go": s["go"], "place": s["place"], "fire": s["fire"], "max": s["max_phase"],
                     "changes": s["changes"], "tags": d["tags"],
                     "volt100": m["sides"]["us"]["volt_collected"].get("100"), "ti100": m["sides"]["us"]["ti_collected"].get("100")})
print("war games", len(rows), "wins", sum(r["win"] for r in rows))
for r in rows:
    gp = None if r["go"] is None or r["place"] is None else r["place"] - r["go"]
    print("%-22s %-22s %s end=%4d %-18s go=%s place=%s fire=%s go->place=%s volt100=%s ti100=%s changes=%s" % (
        r["team"], r["game"], "W" if r["win"] else "L", r["end"], r["wc"], r["go"], r["place"], r["fire"], gp,
        r["volt100"], r["ti100"], r["changes"]))
print()
for lab, sel in (("wins", [r for r in rows if r["win"]]), ("losses", [r for r in rows if not r["win"]])):
    n = len(sel)
    go = [r for r in sel if r["go"] is not None]
    pl = [r for r in sel if r["place"] is not None]
    fi = [r for r in sel if r["fire"] is not None]
    gaps = sorted(r["place"] - r["go"] for r in pl if r["go"] is not None)
    print("%s n=%d  never GO=%d  GO=%d  GO but no PLACE=%d  PLACE=%d  FIRE=%d  go->place gaps=%s" % (
        lab, n, n - len(go), len(go), len(go) - len(pl), len(pl), len(fi), gaps))
# losses that reached GO but not PLACE: how long did the game go on after GO?
print()
for r in rows:
    if not r["win"] and r["go"] is not None and r["place"] is None:
        print("GO-no-PLACE %-22s %-22s go=%d end=%d rounds_after_go=%d wc=%s volt100=%s ti100=%s" % (
            r["team"], r["game"], r["go"], r["end"], r["end"] - r["go"], r["wc"], r["volt100"], r["ti100"]))
