#!/usr/bin/env python3
"""Step 2: write the EXPECTATION of each selected game before that game is read (rule.py part A).

For a selected game G on map M: from bots/v4d code and config (file:line in the text) and from the reference plan wins
on M (rule.py: version-5 band games on M, allowed, not selected, won by core_destroyed after FIRE), write
expect/<label>.md and expect/<label>.json (bounds used by read_game.py to find the first departure).
Refuses a game whose series is already cached or whose reading output exists (the expectation must come first).

Usage: python3 -I experiments/2026-11-20-replay-reading/expect.py            (all 8)"""
import json
import os
import statistics
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rr  # noqa: E402
import rule  # noqa: E402

KEYS = ("v_conn", "stock60", "go", "stock140", "place", "fire", "enemy_core_hit", "end")


def refs_of(map_name, sel):
    out = []
    for g in rr.band_games():
        if g["map"] != map_name or g["gid"] in sel or g["held_out"] or not g["won"] or g["win_condition"] != "core_destroyed":
            continue
        s = rr.cached_series(g, compute=False)
        if s is None:
            continue
        ms = rr.milestones(s)
        if ms["fire"] is None:
            continue
        ev = rule.events(s, ms)
        out.append({"g": g, "ms": ms, "ev": ev, "cores": s["cores"],
                    "core_at_fire": s["rows"][ms["fire"]]["us"]["core"],
                    "conn_at_go": s["rows"][ms["go"]]["us"]["conn"] if ms["go"] is not None else None})
    return out


def fmt(v):
    return "-" if v is None else str(v)


def main():
    sel = {g["gid"]: g for g in rr.selection()}
    os.makedirs(os.path.join(rr.HERE, "expect"), exist_ok=True)
    allg = rr.band_games()
    for g in sel.values():
        lab = g["label"]
        if os.path.isfile(os.path.join(rr.CACHE, g["gid"] + ".json")) or os.path.isdir(os.path.join(rr.HERE, "games", lab)):
            print("%s: already read; expectation not (re)written" % lab)
            continue
        refs = refs_of(g["map"], sel)
        n = len(refs)
        won_all = [x for x in allg if x["map"] == g["map"] and x["gid"] not in sel and x["won"] and not x["held_out"]]
        bounds = {k: rule.pctl([x["ms"][k] for x in refs]) for k in KEYS} if n else {k: None for k in KEYS}
        evshare = {e: (sum(1 for x in refs if x["ev"][e] is not None) / float(n) if n else None) for e in ("volt_cut", "core_hit_early")}
        evcount = {e: bool(n) and evshare[e] <= rule.EVENT_MAX_SHARE for e in evshare}
        cores = refs[0]["cores"] if refs else None
        dist = abs(cores["A"][0] - cores["B"][0]) + abs(cores["A"][1] - cores["B"][1]) if cores else None
        L = []
        L.append("# 기대: %s (%s, %s, 우리 자리 %s, 결과 %s)" % (lab, g["opponent"], g["map"], g["us"], "승" if g["won"] else "패"))
        L.append("")
        L.append("> 쓴 때: %s UTC. 이 판의 리플레이는 아직 열지 않았다(이 스크립트는 그 판의 시리즈 캐시가 있으면 쓰기를 거부한다). 아는 것은 `ops/results.jsonl`의 결과 줄(승패, 승리 조건 %s, %d라운드)뿐이다." % (
            time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()), g["win_condition"], g["rounds"]))
        L.append("")
        L.append("## 1. 코드가 말하는 계획 (bots/v4d)")
        L.append("")
        L.append("- 볼티움 먼저: `volt.first` True(`bots/v4d/config.py:19`)이고 광석 순서가 볼티움을 앞에 둔다(`bots/v4d/core_unit.py:124-125`). 볼티움 하베스터는 코어에 가까운 둘까지만 일한다(`config.py:19` `harvesters: 2`, `core_unit.py:128-138`).")
        L.append("- 하베스터 하나는 4라운드마다 10을 낸다(`docs/florent-docs.md:1219`). 볼티움 하베스터 둘이 이어지면 5/라운드: 재고 60까지 12라운드, 140까지 28라운드. 하나면 24, 56라운드(계산: 60/2.5, 140/2.5).")
        L.append("- GO 관문(`bots/v4d/strike.py:67-91`): stock = ammo // 2 + voltium ≥ 60(`config.py:21` `depart_volt`), 도착 때의 티타늄 전망 ≥ need_ti(`strike.py:74`), 후보 빌더 2 이상(`strike.py:80`).")
        L.append("- PLACE(`strike.py:100-104`): 분대 도착 + stock ≥ 140(`fire_volt`) + 티타늄 ≥ min(420, need_ti). FIRE(`strike.py:106-110`): 센티넬 4문을 지었거나 PLACE 뒤 8라운드(`hold_max`).")
        if dist is not None:
            L.append("- 이 맵의 코어 사이 맨해튼 거리는 %d(참조 판 머리의 코어 좌표 %s)이고, 봇이 어림하는 분대 이동은 max(5, %d − 7) = %d라운드다(`strike.py:51-56`)." % (
                dist, json.dumps(cores, sort_keys=True), dist, max(5, dist - 7)))
        L.append("- 볼티움 140 = 탄약 280 = 센티넬 28발 = 피해 504 ≥ 코어 500(`docs/selection-argument-trial.md` P4). 센티넬 4문이 2라운드마다 18씩 쏘면(`docs/florent-docs.md:1090`) 36/라운드, 코어 500은 14라운드쯤(계산 500/36; 치료가 없을 때).")
        L.append("")
        L.append("## 2. 같은 맵의 계획 승리가 보여 준 시각 (참조 %d판)" % n)
        L.append("")
        L.append("참조 = 버전 5, band, %s, held-out 아님, 고른 8판이 아님, 코어 파괴 승, FIRE 도달. 이 맵에서 고른 판을 뺀 승리는 %d판이고 그 가운데 %d판이 참조다(나머지는 타이브레이크 승이거나 FIRE 없는 승)." % (
            g["map"], len(won_all), n))
        if n < rule.MIN_REF:
            L.append("")
            L.append("**참조가 %d판(< %d)이라 이 기대는 약하다.**" % (n, rule.MIN_REF))
        L.append("")
        L.append("| 단계 | 최소 | 중앙값 | 80백분위(= 기한) | 최대 |")
        L.append("|---|---|---|---|---|")
        for k in KEYS:
            xs = [x["ms"][k] for x in refs]
            ys = [v for v in xs if v is not None]
            L.append("| %s | %s | %s | %s | %s |" % (k, fmt(min(ys)) if ys else "-", fmt(statistics.median(ys)) if ys else "-",
                                                 fmt(bounds[k]), fmt(max(ys)) if ys else "-"))
        L.append("")
        opp = {}
        for x in refs:
            opp[x["g"]["opponent"]] = opp.get(x["g"]["opponent"], 0) + 1
        L.append("참조 판의 상대: %s. 같은 상대(%s)에게 이 맵에서 계획대로 이긴 참조 판은 %d판이다." % (
            ", ".join("%s %d" % kv for kv in sorted(opp.items())), g["opponent"], opp.get(g["opponent"], 0)))
        for e, name in (("volt_cut", "볼티움 선이 140 전에 끊김"), ("core_hit_early", "FIRE 전에 우리 코어가 맞음")):
            if n:
                L.append("- %s: 참조 %d판 가운데 %d판(%.0f%%) → %s." % (name, n, sum(1 for x in refs if x["ev"][e] is not None), 100 * evshare[e],
                                                                 "이탈로 센다" if evcount[e] else "계획 승리에서도 흔하므로 이탈로 세지 않는다"))
        if n:
            L.append("- FIRE 때 우리 코어 HP: 중앙값 %s, 최소 %s. GO 때 이어진 하베스터 수: 중앙값 %s." % (
                fmt(statistics.median([x["core_at_fire"] for x in refs])), fmt(min(x["core_at_fire"] for x in refs)),
                fmt(statistics.median([x["conn_at_go"] for x in refs if x["conn_at_go"] is not None]))))
        L.append("")
        L.append("## 3. 이 판이 계획대로라면")
        L.append("")
        if n:
            L.append("r%s까지 볼티움 선이 이어지고, r%s까지 재고가 60을 넘고, r%s까지 GO, r%s까지 재고 140, r%s까지 PLACE, r%s까지 FIRE, r%s까지 적 코어가 맞기 시작하고, r%s쯤 끝난다(각각 참조의 80백분위)." % tuple(
                fmt(bounds[k]) for k in KEYS))
            L.append("")
            L.append("**첫 이탈의 정의(`rule.py` A)**: 위 기한을 넘긴 첫 단계의 (기한 + 1) 라운드, 또는 이탈로 세는 사건이 난 라운드 가운데 가장 이른 것.")
            if not g["won"]:
                L.append("")
                L.append("이 판은 졌다. 그래서 어느 단계에서든 이탈이 있을 것으로 본다. 어디인지는 결과 줄만으로는 모른다(추론: %d라운드에 %s로 끝났다는 것뿐)." % (g["rounds"], g["win_condition"]))
            else:
                L.append("")
                L.append("이 판은 이겼다. **계획된 승리**라면 이탈이 없고 FIRE 뒤에 적 코어가 부서진다. 이탈이 있는데 이겼거나 FIRE 없이 이겼으면 **운 좋은 승리**로 읽는다(무엇이 메웠는지 적는다).")
        else:
            L.append("참조가 없어 시각을 줄 수 없다. 코드의 순서(1절)만 기대로 둔다.")
        with open(os.path.join(rr.HERE, "expect", lab + ".md"), "w") as fh:
            fh.write("\n".join(L) + "\n")
        with open(os.path.join(rr.HERE, "expect", lab + ".json"), "w") as fh:
            json.dump({"label": lab, "gid": g["gid"], "map": g["map"], "n_ref": n, "bounds": {k: bounds[k] for k in KEYS if k != "end"},
                       "bound_end": bounds["end"], "events": evcount, "event_share": evshare,
                       "refs": [x["g"]["gid"] for x in refs], "weak": n < rule.MIN_REF,
                       "written": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}, fh, indent=1, sort_keys=True)
        print("%s %-8s refs %2d  bounds %s  events counted %s" % (lab, g["map"], n, {k: bounds[k] for k in KEYS}, evcount))


if __name__ == "__main__":
    main()
