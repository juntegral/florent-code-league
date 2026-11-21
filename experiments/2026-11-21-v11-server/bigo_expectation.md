# Big O 다시 재기 계획과 기대 (v11, 보내지 않음)

> 상태(2026-11-21): 계획. **티켓은 보내지 않았다.** 보내는 것은 메인 세션이 정한다. 이 파일은 `ops/challenge.py dissect --expect`의 기대 파일이다. 커밋된 뒤에만 보낼 수 있다(`ops/challenge.py` 머리말).
> 왜 필요한가: `compare 5 10 --set band`가 Big O를 "확실히 나빠진 상대"로 찍었다(dd −0.200, SE 0.098: `compare_5_10.txt`). 이것은 S1 멈춤 조건의 셋째 줄에 글자 그대로 걸린다(`docs/decisions.md:355-359`). 사전 등록은 이 깃발을 `docs/ticket-method.md` 2.1의 5번으로 다룬다(`docs/selection-argument-2.md` 8절 끝: "깃발은 한 번 다시 잰다"). 장면은 읽었다(`verdict.md` 3절). 엄격하게 읽으면 한 번 다시 재기가 남는다.

## 1. 보낼 것

| 항목 | 값 | 근거 |
|---|---|---|
| 상대 | Big O, team id `f3362833-2d7a-4636-9a3c-e4f10fcebdc1` | `ops/gauntlets.json` band 항목 |
| 상대 판 | 제출 버전 25. 지금 본 가장 최근 판이다(`ops/opponents/Big_O.json`: versions에 25만 있다, last_updated 2026-11-21T01:33:56Z). 짝을 지키려고 band의 고정 경기 `5f410d70-4391-49c4-8f1e-658aba37b506`으로 고정한다 | `docs/ticket-method.md` 2.1의 3번(짝을 지킨다) |
| 맵 | hallands, tjorn, heimaey | 아래 2절 |
| 장수 | 2장(한 장에 세 맵, 모두 6판) | 2.1의 5번: "한 번, 미리 정한 크기(2장)" |
| 우리 판 | 지금 활성인 v11(서버 버전 10, SHIP) | `ops/state.json` candidate_version |
| 명령(보내지 않음) | `python3 -I ops/challenge.py dissect --team-id f3362833-2d7a-4636-9a3c-e4f10fcebdc1 --team "Big O" --match 5f410d70-4391-49c4-8f1e-658aba37b506 --maps hallands,tjorn,heimaey --expect experiments/2026-11-21-v11-server/bigo_expectation.md` 를 두 번 | `ops/challenge.py` 머리말 |

## 2. 왜 이 세 맵인가

- **새 블록이 없다.** 2.1의 5번은 "새 블록"을 말한다. Big O의 봉인되지 않은 맵 열 가운데 일곱은 band이고, 셋(lofoten, samso, inari)은 보류 쌍이다(`tools/replay/holdout.py`로 확인: `(Big O, inari|lofoten|samso)`가 held-out pair). 다섯은 봉인 맵이다. 그래서 band 블록을 다시 둔다(2.1의 2번: 블록 풀이 바닥나면 반복). 보류 세트는 열지 않는다(2.1의 7번: 통과한 후보만).
- **바닥·천장 블록은 승수로 말하지 않는다(2.1의 6번).** Big O의 dovre·fano는 v4d 0/5, v10 0/1, v11 0/1이고 senja·oresund는 모두 이겼다(`bigo_blocks.txt`). 남는 블록은 hallands(v4d 2/5), tjorn(2/5), heimaey(3/5)이고, v11과 v4d의 차이는 모두 이 셋에서 났다(`compare_5_10.txt`의 Big O 줄).

## 3. 판정 규칙 (보기 전에 적음)

- **통계.** 다시 둔 6판만 쓴다(2.1의 5번: "판정은 다시 잰 것만으로"). 귀무 모형 = "v11은 그 블록에서 v4d처럼 둔다": 판마다 v4d의 블록 승률(0.4, 0.4, 0.6)을 두 번씩 쓴다. v11의 승수 W에 대해 P(W ≤ w)를 정확히 센다(`bigo_noise.py`의 pb_le와 같은 셈).
  - W = 0이면 P = 0.6² × 0.6² × 0.4² = 0.021이다. 한쪽 2 SE(0.023) 아래이므로 **깃발 확인**이다.
  - W ≥ 1이면 P(W ≤ 1) = 0.138 이상이므로 **깃발을 내린다**.
  - 검정력은 낮다(계산: v11의 참 승률이 세 블록 모두 0.2이면 P(W = 0) = 0.26, 0.1이면 0.53). 2장으로는 큰 차이만 확인된다. 2.2의 3번과 `power.txt` I절(한 상대, 2장: MDE80 0.327)과 같은 말이다.
- **확인되면.** S1이 선다. 되돌릴 곳은 메인 세션이 정한다. 이 판정의 읽기로는 Big O 블록의 하락이 v10에도 있었다(v10 + v11 3/12, v4d 12/30: `bigo_noise.txt`). 그래서 v10으로 되돌리는 것은 답이 되지 않는다. 바탕의 묶인 치료(아래 E2)를 Big O 꼴에서 다시 보는 논증이 먼저다(추론).
- **Big O의 판이 바뀌었으면.** 고정 경기로 보내므로 25를 만난다. 결과의 `opp_version`이 25가 아니면 짝이 깨진 것이다. 그 판들은 장면에만 쓰고 승수에는 쓰지 않는다.

## 4. 기대하는 장면 (해부의 물음)

v11의 판정 읽기(`verdict.md` 3·4절)에서 나온 가설을 시험한다. 각 줄은 그 판에서 볼 것과 그것이 어느 가설로 돌아가는지다.

| | 기대 | 근거(본 판) | 빗나감이면 |
|---|---|---|---|
| E1 | Big O 빌더가 우리 줄 칸을 처음 치는 라운드: hallands r46–r53, tjorn r17–r78, heimaey r24–r39 | 세 블록 21판의 범위(`bigo_blocks.txt`의 1st hit) | 상대가 판을 바꿨다(3절 끝) |
| E2 | hallands·heimaey에서 r0–r300 빌더 라운드의 치료 몫이 0.15 이상 | v10 0.20–0.39, v11 0.32–0.33, v4d 0.00–0.06(`tied.txt`) | 묶인 치료가 이 꼴의 몫이 아니다 |
| E3 | E2가 선 판에서 첫 타격이 재고 60보다 앞서면, 재고 60이 v4d 계획 승리의 80백분위(hallands r160, heimaey r51, tjorn r39)를 넘기거나 끝까지 없다 | B1, B3(`bigo_deep_expect.md`, `deep/B1.txt`, `deep/B3.txt`) | 묶인 치료가 출발을 늦추지 않는다 → 원인은 상대의 빌더 수(6–15 대 4–6)와 시점이다 |
| E4 | `spawn.safe`는 아무것도 바꾸지 않는다: 적 가시가 고리를 덮는 라운드 0 | Big O band 판 49판에서 0(`switch_scenes.txt`) | 가시가 나오면 그 판은 `spawn.safe`의 장면으로 따로 읽는다 |
| E5 | `gate.reserve2`는 출발을 늦추지 않는다: 재고 ≥ 60이고 티타늄 ≥ need_ti(모형)인데 PREP에 2라운드 넘게 머문 압박 라운드 0. 압박 출발의 출격조는 min(3, 후보 − 1)과 같거나, 다르면 붙든 빌더 때문이다 | `bigo_prep.txt`, `switch_scenes.txt` | 다르면 `gate.reserve2`의 Big O 장면으로 기록하고 거둘지 따진다 |
| E6 | tjorn에서 우리 PLACE 전에 상대 거너가 코어 3칸 안에 서면, 우리 거너가 세 번 이상 다시 서고 탄약이 140 재고 전에 40 아래로 떨어진다 | B2(`deep/B2.txt` r59–r116) | 거너 다시 세우기 고리는 그 판 하나의 일이다 |

**해부의 결론이 가는 곳.** E2·E3이 서면 다음 선택 논증의 입력 (가)(v10 판정 7절: 공격자가 붙어 있는 동안 끝없이 묶이는 치료)의 근거가 Big O에서도 선다. E6이 서면 거너 경로가 새 입력이다. 모두 카드 I6의 1단계 재료이고 확립에 세지 않는다.

## 5. 지키는 것

- 서버 행동은 메인 세션만 한다. 이 파일을 쓰면서 티켓을 보내지 않았다.
- 봉인 맵(sognefjord, aland, andoya, gotland, varanger)과 보류 쌍(Big O × lofoten, samso, inari)은 맵 목록에 없다.
