# 고른 7판 (select_games.py 출력, 판 내용은 열지 않음)

명령: `python3 -I experiments/2026-12-10-trigger-vs-baseline-fair/select_games.py <scratchpad>/florent/replays > games.json` (EXIT 0).
결과: 판 v112(= `bots/v16 @ 37186ce`), 규칙 1–7로 고를 수 있는 판 10개 가운데 7판, 한 매치 최대 3판 규칙 지킴(8번 규칙 안 씀).
자리 A는 고를 수 있는 판이 1개뿐이었다(Fable 8eecc810 g1). 그래서 A 1판, B 6판이다. gg wp와 Merch Trader는 남은 v112 진 판이 없었다(Merch 넷은 앞 트리거 실험이 씀).

| # | 판 | 상대 | 우리 자리 | 지도 | 끝 |
|---|---|---|---|---|---|
| 1 | 13186980-ffe2-49b3-970a-79e8f18fd86b game5 | Clankers | B | inari | Ti 판정 r1000 |
| 2 | 13186980 game4 | Clankers | B | fano | Ti 판정 r1000 |
| 3 | 13186980 game3 | Clankers | B | aland | Ti 판정 r1000 |
| 4 | dbd5a2ec-3ded-4905-8b3e-f727c32e01b3 game6 | TF | B | sognefjord | 코어 파괴 r164 |
| 5 | dbd5a2ec game5 | TF | B | samso | 코어 파괴 r176 |
| 6 | dbd5a2ec game3 | TF | B | varanger | Ti 판정 r1000 |
| 7 | 8eecc810-c5f4-480c-bed6-6791d493e339 game1 | Fable Maximus | A | varanger | Ti 판정 r1000 |

참고: 13186980(Clankers)의 다른 판 g6·g7은 앞 기준 실험이 읽었다. 같은 매치라 상대 전략이 겹칠 수 있다(판은 다름).
