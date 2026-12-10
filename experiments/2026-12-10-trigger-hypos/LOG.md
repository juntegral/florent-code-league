# 명령 기록

모든 명령은 `/home/user/wt/trigger-hypos`에서, 리플레이 S=`<scratchpad>/florent/replays`(커밋하지 않음).

1. 트리거 줄 작성·커밋: `triggers.md` → 커밋 1346c52 (판을 열기 전 푸시).
2. 판 고르기: `ops/scoreboard_rows.jsonl`, `ops/challenges.jsonl`(메인 체크아웃) → `games.md`.
3. v112 원본: `git archive 37186ce bots/v16 | tar -x -C <scratchpad>/trigger-hypos/src`.
4. 탐지: `python3 -I detect.py --us A <7 replays> --out alarms.json` → `detect_out.txt` (13초, 오류 0; 513 경보, 우리 318/상대 195).
5. 줄 요약: `python3 -I summarize.py alarms.json > summary.md`.
6. 순위: `python3 -I rank.py alarms.json` → `ranked_us.txt`(183), `ranked_them.txt`(90).
7. 창 읽기: `tools/replay/textgrid.py --us A` 로 8eecc810 game2 r36,67,107,116,187,188,226,300,305,321,340; 64b6a277 game4 r141,157,301,320,329,346,356; 8eecc810 game3 r188,254; 64b6a277 game1 r302,344 를 봄.
8. 곁 셈: `python3 -I churn.py A <7 replays>` → `churn_us.txt`, `churn_them.txt`.
9. 카드 근거 셈: `python3 -I evidence.py A <7 replays>` → `evidence_out.txt`.
10. 코드 확인: `defense.py:14–55,78–85,108–155,159–205,233–271,273–334`, `econ.py:224–227,264–266,286,291–296,310–320,379`, `builder.py:96`, `mem.py:21` (모두 37186ce).

비용: 벽시계 약 2시간, 셈 스크립트 실행은 모두 1분 안. 토큰 사용은 `ops/agent_cost.py`로 재지 않음.
