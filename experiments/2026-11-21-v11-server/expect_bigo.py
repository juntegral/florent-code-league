#!/usr/bin/env python3
"""Step 0-1 of docs/replay-reading-draft.md for the v11 Big O deep reads: the selection rule and the expectation of each
selected game, written and committed before the game is read in time order (deepread_v11.py refuses a game without it).

What was already seen before this file (stated, not hidden): the aggregate tables switch_scenes.txt, bigo_blocks.txt,
bigo_prep.txt and verdict_tables.txt (per game: plan rounds, departures, builders, titanium, first round with stock >= 60,
hit and kill counts). No Big O game of v11 has been read in time order.

Selection rule (fixed here): in the order the v11 games finished, every Big O combat game whose v11 result is worse than
v10's game on the same (opponent submission, map) block: v10 won and v11 lost, or v10 lasted to r1000 and v11's core was
destroyed before r1000. Labels B1, B2, ... in that order. (By bigo_blocks.txt this is hallands, tjorn, heimaey; fano and
dovre are left out because both lost there at r1000 (and v4d lost 5/5); senja and oresund were won by both.) For each selected game the v10 game
of the same block is read beside it as the reference (it is a selection game: baseline only, never an evaluation).

Expectation per game: (1) the plan's deadlines = the 80th percentile of each step's round over the v4d plan wins on that
map (version 5 band games, won by core_destroyed after FIRE: rr.milestones), as in the v10 verdict (expect_deep.py);
(2) what v11's switches should do there, from the code (bots/v11): spawn.safe acts only when a live enemy spike's reach
covers a ring tile (core_unit.py spawn: the reach set is empty otherwise, so the spawn is v10's); gate.reserve2 acts at a
departure with cls != INTACT (strike.py PREP: holders stay, k = min(3, cands - max(1, min(g_need, 2)), free), k < 1 waits)
and in the core's alert books (homestate.make_alerts: every live reporter of a remote tile keeps it); BASE as v10;
(3) the hypotheses for the Big O drop that the reading must confirm or reject, each with what would show it;
(4) the v10 and v4d results on the block.
  python3 -I experiments/2026-11-21-v11-server/expect_bigo.py      (writes bigo_deep_expect.md, bigo_deep_selection.json)"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import games_v11  # noqa: E402
import rr  # noqa: E402

KEYS = ("v_conn", "stock60", "go", "stock140", "place", "fire", "enemy_core_hit", "end")


def pctl(xs, p=0.8):
    xs = sorted(xs)
    if not xs:
        return None
    i = min(len(xs) - 1, max(0, int(round(p * (len(xs) - 1)))))
    return xs[i]


def main():
    G = games_v11.games()
    v11 = [g for g in G if g["version"] == 10 and g["opponent"] == "Big O" and g["map"] != "oresund"]
    v10 = {g["map"]: g for g in G if g["version"] == 9 and g["opponent"] == "Big O"}
    v4d = [g for g in G if g["version"] == 5]
    picks = []
    for g in v11:
        ref = v10.get(g["map"])
        if ref is None or g["won"]:
            continue
        if ref["won"] or ((ref.get("rounds") or 0) >= 1000 and (g.get("rounds") or 0) < 1000):
            picks.append(g)
    out = ["# v11 Big O 깊게 읽기: 고름과 기대 (시간순으로 읽기 전에 씀)", "",
           "> `expect_bigo.py`가 썼다. 고르는 규칙은 그 스크립트 머리말에 있다. 이 판들은 집계 표(`switch_scenes.txt`, `bigo_blocks.txt`, "
           "`bigo_prep.txt`, `verdict_tables.txt`)로는 이미 지나갔다. 판 하나를 시간순으로 읽는 일(4단계)은 이 파일을 커밋한 뒤에 한다.", "",
           "## 공통 기대 (코드에서)", "",
           "- **`spawn.safe`**: 살아 있는 적 가시의 둘레 8칸이 고리 칸을 덮을 때만 소환 칸을 바꾸거나 그 라운드 소환을 막는다(`bots/v11/core_unit.py` spawn의 reach). "
           "덮지 않으면 reach가 비어 v10과 같은 소환이다. 그래서 Big O가 코어 둘레에 가시를 두지 않으면 이 스위치는 판에 아무것도 바꾸지 않는다.",
           "- **`gate.reserve2`**: (가) cls ≠ INTACT 출발에서 붙든 빌더를 모두 남긴다. 남는 수는 v10과 같다(max(1, min(g_need, 2))). "
           "출격조 k = min(3, 후보 − 남는 수, 붙들지 않은 후보)이고 k < 1이면 그 라운드 떠나지 않는다(`bots/v11/strike.py` PREP). "
           "(나) 출발과 무관하게, 코어 시야 밖 칸(remote)을 보고한 빌더가 놓기 전까지 모두 그 칸의 응답자로 남는다(`homestate.make_alerts`의 remote 갈래). "
           "v10은 마지막 보고자 하나만 남겼다.",
           "- **바탕**: v10과 같다. v10 판정 D4(Big O hallands)에서 본 것: 한 빌더가 줄 칸을 오래 치고 우리 빌더 둘이 그 칸에 묶였다. 거너가 치료 중인 칸을 쏜다.",
           "",
           "## 확인할 가설 (읽기가 가르는 것)", "",
           "- **H1 (gate.reserve2 출발)**: 압박 출발에서 붙든 빌더를 남겨 출격조가 줄거나 출발이 늦었다. 보일 것: 출발 라운드의 붙든 빌더, 출격조 수가 v10 바탕 규칙(min(3, 후보 − 1))보다 작음, 또는 재고 ≥ 60, 티타늄 ≥ need_ti인데 PREP에 머문 라운드.",
           "- **H2 (gate.reserve2 원격 응답자)**: 코어 시야 밖 칸에 보고자 여럿이 묶여, 볼티움 줄을 지을 빌더가 모자랐다. 보일 것: 같은 remote 칸에 R_THREAT 상태 1을 보낸 빌더가 둘 이상이고 그동안 볼티움 하베스터·줄이 서지 않음.",
           "- **H3 (spawn.safe)**: 소환을 막아 빌더가 덜 늘었다. 보일 것: 코어 둘레 고리를 덮는 적 가시, 그동안 빌더 수가 v10보다 적음. 코드로는 가시가 없으면 일어날 수 없다.",
           "- **H0 (바탕·잡음)**: v10에도 있던 길(빌더 타격으로 볼티움 줄이 끊김, 묶인 치료)이고 v11의 새 스위치와 무관하다. 보일 것: 첫 끊김과 그 뒤의 수가 v10의 같은 블록 판과 같은 꼴이고, 갈림이 상대의 수(어디를 언제 쳤나)에서 난다.",
           ""]
    sel = []
    for i, g in enumerate(picks, 1):
        lab = "B%d" % i
        refs = [x for x in v4d if x["map"] == g["map"] and x["won"] and x["win_condition"] == "core_destroyed"]
        ms = []
        for x in refs:
            s = rr.cached_series(x)
            m = rr.milestones(s)
            if m["fire"] is not None:
                ms.append(m)
        ref = v10[g["map"]]
        block = [x for x in v4d if x["map"] == g["map"] and x["opponent"] == g["opponent"]]
        sel.append({"label": lab, "gid": g["gid"], "ref_gid": ref["gid"], "opponent": g["opponent"], "map": g["map"],
                    "us": g["us"], "won": g["won"]})
        out += ["## %s: Big O, %s, 우리 자리 %s, 결과 %s (`%s`); 기준 v10 `%s` (%s)" % (
            lab, g["map"], g["us"], "승" if g["won"] else "패", g["gid"], ref["gid"], "승" if ref["won"] else "패"), "",
                "**1. 계획의 기한** (같은 맵 v4d 계획 승리 %d판의 80백분위)" % len(ms), "", "| 단계 | 기한 | 중앙값 |", "|---|---|---|"]
        for k in KEYS:
            xs = [m[k] for m in ms if m[k] is not None]
            out.append("| %s | %s | %s |" % (k, pctl(xs), pctl(xs, 0.5)))
        out += ["", "**2. 이 판에서의 기대.** 상대가 우리 볼티움 줄을 치기 전에 재고 60(출발 관문)에 닿고, 그 뒤 기한 안에 GO·PLACE·FIRE가 난다. "
                "치면 바탕의 장면(알림, 닿으면 치료, 받던 칸이 깨지면 2라운드 안 다시 짓기)이 나온다. 적 가시가 고리를 덮지 않으면 `spawn.safe`는 아무것도 바꾸지 않는다. "
                "압박 중 출발이면 붙든 빌더는 남는다.", "",
                "**3. 같은 블록의 기준(선택에 쓴 판이라 평가가 아님)**: v10 %s; v4d %s" % (
                    "%s#%s %s r%s" % (ref["match_id"][:8], ref["n"], "승" if ref["won"] else "패", ref.get("rounds")),
                    ", ".join("%s#%s %s" % (x["match_id"][:8], x["n"], "승" if x["won"] else "패") for x in block)), ""]
    with open(os.path.join(HERE, "bigo_deep_expect.md"), "w") as fh:
        fh.write("\n".join(out) + "\n")
    json.dump({"rule": "see expect_bigo.py docstring", "games": sel}, open(os.path.join(HERE, "bigo_deep_selection.json"), "w"),
              indent=1)
    for x in sel:
        print(x)


if __name__ == "__main__":
    main()
