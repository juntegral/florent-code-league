#!/usr/bin/env python3
"""Step 0-1 of docs/replay-reading-draft.md for the v10 server deep reads: the selection rule and the expectation of each
selected game, written before the game is read in depth.

Selection rule (fixed here, before any per-game reading): in the order the v10 games finished (scene_server.games()),
  D1 the first loss to The Flotte Experience, D2 the first loss to Pantheon, D3 the first Lorem Ipsum game, D4 the first
  Big O game, D5 the first win against 5m or Leviathan; each on a combat map not already taken by an earlier pick (D1..D5
  in that order). Economy map oresund is excluded (our strike and the builder answers do not run there).
Expectation per game: (1) the plan's steps (bots/v10 = bots/v4d when cls is INTACT: docs/selection-argument-homecut.md
5.4) with deadlines = the 80th percentile of the step's round over the reference plan wins on that map (version 5 band
games on the map, won by core_destroyed after FIRE; rr.milestones), as docs/replay-reading-draft.md step 1; (2) the
pre-registered v10 scenes (section 7) that should appear if the opponent touches our home; (3) the v4d results on the
same (opponent submission, map) block (baseline only).
  python3 -I experiments/2026-11-21-v10-server/expect_deep.py      (writes deep_expect.md, deep_selection.json)"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-20-replay-reading"))
sys.path.insert(0, HERE)
import rr  # noqa: E402
import scene_server  # noqa: E402

KEYS = ("v_conn", "stock60", "go", "stock140", "place", "fire", "enemy_core_hit", "end")


def pctl(xs, p=0.8):
    xs = sorted(xs)
    if not xs:
        return None
    i = min(len(xs) - 1, max(0, int(round(p * (len(xs) - 1)))))
    return xs[i]


def main():
    G = scene_server.games()
    v10 = [g for g in G if g["version"] == 9 and g["map"] != "oresund"]
    v4d = [g for g in G if g["version"] == 5]
    picks = []
    used = set()
    rules = (("D1", lambda g: g["opponent"] == "The Flotte Experience" and not g["won"]),
             ("D2", lambda g: g["opponent"] == "Pantheon" and not g["won"]),
             ("D3", lambda g: g["opponent"] == "Lorem Ipsum"),
             ("D4", lambda g: g["opponent"] == "Big O"),
             ("D5", lambda g: g["opponent"] in ("5m", "Leviathan") and g["won"]))
    for lab, f in rules:
        g = next(g for g in v10 if f(g) and g["map"] not in used)
        used.add(g["map"])
        picks.append((lab, g))
    out = ["# v10 서버 깊게 읽기: 고름과 기대 (읽기 전에 씀)", "",
           "> `expect_deep.py`가 썼다. 고르는 규칙은 그 스크립트 머리말에 있다. 이 판들은 집계 스크립트(`scene_server.py`, `verdict_server.py`)로는 이미 지나갔고 "
           "`verdict_tables.txt`에 몇 줄이 찍혔다. 판 하나를 시간순으로 읽는 일(4단계)은 이 파일을 커밋한 뒤에 한다.", ""]
    sel = []
    for lab, g in picks:
        refs = [x for x in v4d if x["map"] == g["map"] and x["won"] and x["win_condition"] == "core_destroyed"]
        ms = []
        for x in refs:
            s = rr.cached_series(x)
            m = rr.milestones(s)
            if m["fire"] is not None:
                ms.append(m)
        block = [x for x in v4d if x["map"] == g["map"] and x["opponent"] == g["opponent"]]
        sel.append({"label": lab, "gid": g["gid"], "opponent": g["opponent"], "map": g["map"], "us": g["us"], "won": g["won"]})
        out += ["## %s: %s, %s, 우리 자리 %s, 결과 %s (`%s`)" % (lab, g["opponent"], g["map"], g["us"], "승" if g["won"] else "패", g["gid"]), "",
                "**1. 계획의 기한** (같은 맵 v4d 계획 승리 %d판의 80백분위; 본진이 INTACT이면 v10은 v4d와 같은 결정을 낸다: 설계 5.4)" % len(ms), "",
                "| 단계 | 기한 | 중앙값 |", "|---|---|---|"]
        for k in KEYS:
            xs = [m[k] for m in ms if m[k] is not None]
            out.append("| %s | %s | %s |" % (k, pctl(xs), pctl(xs, 0.5)))
        out += ["", "**2. v10 장면의 기대** (설계 7절). 상대가 코어 시야 안의 우리 줄 칸을 치면: 2라운드 안에 머리 낱말 `cls`가 PRESSED, 알림 칸이 실림(여럿이면 돌려 실음)."
                " 닿을 수 있으면(걸음 + 지연 ≤ 체력 ÷ 2k) 이름 받은 빌더가 걸음 + 2라운드 안에 직교로 붙어 치료하고, 붙은 칸은 k ≤ 2에서 버틴다."
                " 받던 칸이 깨지면 2라운드 안에 다시 짓되 살아 있는 적 가시의 범위 안에는 짓지 않는다. 하베스터가 끊기면 `R_REOPEN`."
                " cls ≠ INTACT일 때 떠나면 알림 받은 빌더는 남는다. 가시 옆 칸은 알림에서 빠진다(맞가시 `line.duel`은 1차 후보에서 꺼짐)."
                " 장벽 고리에는 1차 후보의 답이 없다(`ring.hold` 꺼짐).", "",
                "**3. 같은 블록의 v4d(기준, 선택에 쓴 판이라 평가가 아님)**: %s" % ", ".join(
                    "%s#%s %s" % (x["match_id"][:8], x["n"], "승" if x["won"] else "패") for x in block), ""]
    with open(os.path.join(HERE, "deep_expect.md"), "w") as fh:
        fh.write("\n".join(out) + "\n")
    json.dump({"rule": "see expect_deep.py docstring", "games": sel}, open(os.path.join(HERE, "deep_selection.json"), "w"), indent=1)
    for x in sel:
        print(x)


if __name__ == "__main__":
    main()
