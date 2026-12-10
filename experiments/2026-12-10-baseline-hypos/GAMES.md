# 고른 판과 고른 방법 (baseline-hypos)

1. 8강(potionarcher 0-7, 2026-12-05/06): 판 id가 저장소 기록에 없다(`docs/decisions.md` 3103, `docs/transcripts/2026-12-06.md`는 결과만).
   서버 리플레이 모음(`.../scratchpad/florent/replays/`)의 마지막 파일은 12-04 16:10이고, 동결 뒤 파일은 `scratchpad/gg/` 7개(gg wp 매치)뿐이다. → 8강 리플레이 없음.
2. 마지막 활성판 v161(12-04 22:33 활성)의 potionarcher 패배: 모음에 v161 판이 하나도 없다. → 없음.
   (모음 안의 potionarcher 판은 모두 우리 v30 시절 11-28 판 4패뿐이다: 245cd6b3 g2·g6, d53fe60a g2·g4. v30은 bots/v16과 다른 옛 봇이라 코드 추적이 안 돼 쓰지 않았다.)
3. v161의 상위 3팀(gg wp, Clankers, Merch Trader; `docs/transcripts/2026-12-06.md` 순위) 패배: 역시 없음.
4. 판단(규칙 밖, 기록): 3번 규칙을 "모음에 있는 가장 새 판"으로 넓혔다. 상위 3팀 패배를 새 것부터 7판.
   팀·판·결과는 `ops/cache/match_info`와 `scratchpad/gg/info.json`에서 팀 이름·판 번호·지도·승패만 뽑아 정했다(내용은 출력하지 않음).

| # | 매치 | 판 | 상대 | 우리 판(서버) | 코드 | 지도 | 자리 | 결과 |
|---|---|---|---|---|---|---|---|---|
| 1 | 7c8d4c9a-50f5-45eb-aae8-2dcdc6b9bde1 | g1 | gg wp | v153 | cf629ad bots/v16 | andoya | A | 짐, core_destroyed r150 |
| 2 | 7c8d4c9a | g2 | gg wp | v153 | cf629ad | hallands | A | 짐, core_destroyed r785 |
| 3 | 7c8d4c9a | g4 | gg wp | v153 | cf629ad | inari | A | 짐, titanium r1000 |
| 4 | 7c8d4c9a | g5 | gg wp | v153 | cf629ad | varanger | A | 짐, titanium r1000 |
| 5 | 7c8d4c9a | g7 | gg wp | v153 | cf629ad | senja | A | 짐, core_destroyed r199 |
| 6 | 13186980-ffe2-49b3-970a-79e8f18fd86b | g7 | Clankers | v112 | bots/v16 @37186ce+묶음 I | dovre | ? | 짐, titanium r1000 |
| 7 | 13186980 | g6 | Clankers | v112 | 같음 | varanger | ? | 짐, titanium r1000 |

gg 매치는 2-5(g3 tjorn, g6 fano는 이김). v153 → v161 사이 변화(v154–v161)는 RESULT.md에서 해당 가설마다 따로 확인한다.
