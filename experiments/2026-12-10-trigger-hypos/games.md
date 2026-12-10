# 고른 판과 고른 방법 (2026-12-10)

트리거 줄(`triggers.md`, 커밋 1346c52)을 커밋한 **뒤에** 정했다.

## 차례대로 본 것

1. 8강 potionarcher 판: 서버 리플레이 모음(`…/scratchpad/florent/replays/`, 4,586 파일, 마지막 파일 12-04 16:10)에 없다. 모음은 동결(12-04 22:59) 전에 멈췄고 8강은 그 뒤다. `experiments/2026-12-10-defense-losses/README.md`도 같은 말을 한다.
2. 마지막 활성 판(v161)의 potionarcher 진 판: 없다. 우리 대 potionarcher 판은 `ops/features/`에 45개(v5–v12, 11-20–11-24) 있지만 리플레이 파일은 모음에 하나도 없다. `experiments/2026-12-04-weak/allgames.jsonl`의 v124 대 potionarcher 7판(975f110e)도 파일이 없다.
3. 마지막 활성 판(v161)의 상위 3팀 진 판: v161 판도 모음에 없다(v161은 12-04 22:33부터 활성).
4. 그래서 가장 가까운 결정적 확장을 썼다: **모음에 리플레이가 있는 가장 새 우리 판(서버 v112, 12-02 20:37–20:39)의 상위 3팀 진 판, 새 것부터 7판.**
   - 우리 판·자리·결과: `ops/scoreboard_rows.jsonl`(12-05 00:44 생성, 우리 판 5,896줄). 모음에 파일이 있는 줄의 가장 높은 판이 112다.
   - 상위 3팀 = TF, Fable Maximus, Merch Trader(12-04 22:01 메인 세션이 "가장 센 세 팀"으로 정한 셋, `docs/transcripts/2026-12-04.md` 8243).
   - 새 것부터: 매치 보낸 시각(`ops/challenges.jsonl`) 역순, 같은 매치 안에서는 판 번호 역순.
   - v112 = `bots/v16 @ 37186ce`(`ops/our_versions.json` "v17-bundleI", 비공식 판만, 활성은 v110). 활성 판이 아니었다는 점이 한계다.

## 고른 7판

| # | 판 | 지도 | 상대 | 우리 자리 | 결과 | 끝 |
|---|---|---|---|---|---|---|
| 1 | 64b6a277-9478-49d7-ab35-16bf3b368b06 game4 | dovre | Merch Trader | A | 짐 | 코어 파괴 r356 |
| 2 | 64b6a277-… game3 | varanger | Merch Trader | A | 짐 | Ti 판정 r1000 |
| 3 | 64b6a277-… game2 | fano | Merch Trader | A | 짐 | 코어 파괴 r659 |
| 4 | 64b6a277-… game1 | aland | Merch Trader | A | 짐 | Ti 판정 r1000 |
| 5 | 8eecc810-c5f4-480c-bed6-6791d493e339 game5 | tjorn | Fable Maximus | A | 짐 | 코어 파괴 r163 |
| 6 | 8eecc810-… game3 | sognefjord | Fable Maximus | A | 짐 | Ti 판정 r1000 |
| 7 | 8eecc810-… game2 | dovre | Fable Maximus | A | 짐 | Ti 판정 r1000 |

(TF dbd5a2ec의 진 판 넷은 7판 뒤라 빠졌다.)

## 오염 점검

- 트리거 줄의 출처 가운데 이 7판에서 나온 것은 없다(확인한 것: 사용자 리뷰는 12-02 19:45 Merch·Fable 판과 12-04 3dab1b16, 이 판들보다 이르거나 다른 매치. defense-losses는 v130–v149 판).
- **미확인:** 12-04 20:10 센티넬 분석(서버 42판)이 이 7판을 포함했는지는 기록에 판 목록이 없어 확인하지 못했다. 그 분석을 출처로 쓴 줄(배치.코어-사선-빈칸, 정보.다가오는-적, 수비.헛된-수리)은 이 판들에서 켜져도 "표본 안일 수 있음"으로 적는다.
