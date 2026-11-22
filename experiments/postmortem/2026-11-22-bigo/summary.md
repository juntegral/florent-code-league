> 에이전트가 돌려준 보고를 메인 세션이 옮겼다(하네스가 쓰기를 막았다).

# 복기 묶음: ladder_check의 Big O 경기 (2026-11-22)

- 방법: `docs/postmortem-method.md`의 여섯 단계, 판마다. 첫 복기다.
- 대상: 경기 3b57d336-c513-47ed-97f9-efbf655a8048(ladder_check, `ops/challenges.jsonl:239`). 우리 = 서버 판 12 = `bots/v13` SHIP3, 일곱 판 모두 자리 A. Big O = 판 25(래더 경기 2229ec7f에 고정). 우리 2승 5패(`games.txt`).
  - 진 판 다섯: 1 fano, 2 tjorn, 4 heimaey, 5 dovre, 6 hallands. 모두 판정(모은 티타늄)으로 졌다.
  - 짝: 7 oresund(판정승). 3 senja(코어 파괴 승)는 리플레이를 받지 않았고 짝은 하나만 넣었다.
- 판 노트: `3b57d336-c513-47ed-97f9-efbf655a8048_1.md`, `_2.md`, `_4.md`, `_5.md`, `_6.md`, `_7.md`.
- 지킨 것: 이 경기의 판만 열었다. 해독 전에 각 판의 지도 헤더를 ladder_check 맵 일곱의 파일과 맞췄다(`verify_maps.py` → `verify_maps.txt`, 봉한 맵 파일은 열지 않음). 판 목록은 `ops/challenge.py`의 `Ops.games()`를 이 경기로 거른 것이고, 봉한 맵·따로 둔 판이면 멈춘다(`games.py`). `ops/cache/match_info`는 출력하지 않았다(`games.py`가 seed만 읽어 `games.json`에 적음). 다시 두기의 상대 인형은 `branch.build_script`가 `graphfeat.refuse_holdout`을 먼저 돈다. 서버 호출 0. 동시 프로세스 둘 이하. `bots/`는 고치지 않았다(다시 두기는 scratch의 `bots/v13` 사본 + `branch/main_pm.py`).
- 스크립트와 출력: `games.py`, `verify_maps.py`, `read_pm.py`(→ `read_pm.txt`, `read_pm.json`), `curves.py`, `turning.py`, `tie.py`, `leak.py`, `actions.py`, `window.py`, 그림 `frames/`, 다시 두기 `branch/pm_branch.py`·`branch/main_pm.py`(→ `branch/branch_*.txt`, `branch/branch.jsonl`), 봇 기록 `branch/*_v13log*.txt`, `branch/ore_owner.py`. 명령 순서는 `record.json`. 실패한 명령은 없다(`EXIT` 줄 0).

## 1. 갈린 곳: 다섯 판 모두 처음 75라운드 안, 접촉에서

| 판 | 갈린 곳 | 무엇이 | 근거 |
|---|---|---|---|
| 1 fano | r16–r20 | Big O 일꾼이 우리 티타늄 광석 (8,1)에 몸으로 서고, 둘이 우리 컨베이어를 친다. 우리 일꾼 둘이 고침에 묶임 | `_1.md` 2절, `frames/g1_fano_20-330.png` |
| 2 tjorn | r17 | 집 곁 하나뿐인 티타늄 광석 (8,16)을 Big O가 차지 | `_2.md` 2절 |
| 4 heimaey | r30 | 북쪽 하베스터 셋이 지나는 이음목 (9,5)을 Big O 일꾼 둘이 5라운드에 깸(3 → 1) | `_4.md` 2절 |
| 5 dovre | r60–r65 | 접촉 전 경주: Big O 일꾼 7과 짧은 줄 대 우리 일꾼 4와 긴 줄(이어진 5 대 2) | `_5.md` 2절 |
| 6 hallands | r60–r74 | Big O 일꾼 둘이 우리 일꾼 둘을 고침에 묶고, 가운데 광석을 먼저 차지 | `_6.md` 2절 |

- 결정타(코어 사격)로 갈린 판은 없다. 우리 GO는 fano 한 판(r58)뿐이고 Big O 코어 피해는 0이다(`read_pm.txt:5`, `:114`).
- 갈린 곳의 셈(`turning.txt`): 20라운드 모은 양에서 우리가 Big O를 따라잡은 적이 r25 뒤로 없는 판이 셋(fano, tjorn, heimaey), r65(dovre), r713(hallands, 그 전에 이미 차가 섬).

## 2. Big O가 지금 우리를 이기는 수

이 경기의 Big O는 판 25다. v11이 이기던 해부 경기의 Big O도 판 25였다(`experiments/2026-11-21-v11-server/bigo_dissect.md` 머리말). 상대가 바뀐 것이 아니다.

1. **일꾼을 6–7로 연다**(우리 4). 다섯 판 모두 r0–r49 평균 5.7–6.0 대 3.7–3.9다(`tie.txt` 각 판 첫 줄).
2. **그 가운데 2–4를 처음 15–40라운드 안에 우리 집으로 보낸다.** 우리 코어 4칸 안: fano r12, tjorn r13, heimaey r22. hallands와 dovre는 가운데 광석으로 먼저 간다(`read_pm.txt`의 "O builder first within" 줄).
3. **우리 쪽 광석을 차지한다.** 다섯 판 합 26칸, 처음은 r17(tjorn), r37(hallands), r39(heimaey), r89(dovre), r272(fano)(`tie.txt`의 "Big O harvesters on ore of our half"). 우리는 Big O 쪽 광석을 하나도 차지하지 않았다.
4. **공격 하나로 우리 일꾼 하나를 묶는다.** Big O는 공격 1478–2266번에 2956–4532 Ti를 썼다. 우리는 고침 901–1932번에 901–1932 Ti를 썼다(`actions.txt`). 판정은 배달만 센다(R-TIE-01). 그래서 Big O가 공격에 쓴 티타늄은 점수에서 빠지지 않고, 우리가 이긴 티타늄 교환비도 점수가 되지 않는다. 남는 것은 일꾼 턴의 1:1 교환이고, 일꾼은 Big O가 더 많다.
5. **누수.** 우리 하베스터 곁에 컨베이어를 붙여 몫을 가져간다(R-HAR-04): fano 127, tjorn 82, heimaey 114더미(`leak.txt`). hallands에서는 우리가 365더미를 가져왔다. 판을 가른 크기는 아니다.

**v11이 Big O에 0.68이던 것과 무엇이 다른가.** 이 경기만으로는 가를 수 없다(미확인). 다른 경기의 판은 이번 범위 밖이라 열지 않았다. 앞선 해부에서 v11은 hallands 두 판을 코어 사격으로 이겼다(`bigo_dissect.md` 1절 표 D1, D4). 이번 hallands에서 우리는 볼티움을 한 번도 캐지 않았다(탄약 0, `curves.txt:73-90`). 우리 봇의 기록에서 r60부터 볼티움 광석 둘이 허락돼 있었지만(`va=[(14, 14), (15, 13)]`), 일꾼 넷 가운데 셋이 같은 자리에 묶여 있었다(`branch/hallands_v13log.txt` r100–r250). v12·v13에서 더한 스위치(`turret.hold`, `line.duel2`, `line.duel3`)가 일꾼을 더 붙드는지는 확인하지 않았다(가설, 다음 일).

## 3. 교훈 (순위: 다섯 판에서 본 횟수 × 다시 두기에서 움직인 크기)

| # | 교훈 | 판 | 카드 | 후보 | 다시 두기 |
|---|---|---|---|---|---|
| 1 | 이 상대 앞에서 묶이는 자원은 티타늄이 아니라 일꾼 턴이다. 우리는 재고가 쌓이고 열린 광석이 있는데도 일꾼 목표를 4로 둔다(`bots/v13/core_unit.py:617-639`; 코어가 맞을 때만 n_max, `:620-622`) | 5/5 | G8, I6 받은 재료 H1 (가), I8 H1·H6, E3 H1 | 일꾼 목표를 (묶인 일꾼 + 일할 곳 + 재고)에서 낸다. `home.replace`(`core_unit.py:632`)를 넓힌 꼴 | 일꾼만 늘림(nmax): fano +30, tjorn +30, heimaey +30, hallands −70, dovre 0(모은 Ti, 60–80라운드 창). 혼자서는 판을 바꾸지 않는다. 먼저 쥐기와 함께일 때 fano 470 대 480(기준 240 대 490) |
| 2 | 집 광석은 하베스터 먼저 쥔다. 줄부터 놓으면 그 사이 상대 일꾼이 그 칸에 서거나 짓는다. 받는 칸이 없는 하베스터는 잃는 것이 없다(R-HAR-03) | fano, tjorn, hallands, heimaey | I8 H1·H4·H6 | `econ.build_order` claim_first를 거리 조건 없이(지금은 상대 코어에 가까운 광석만, `bots/v13/builder.py:806-817`) + 붙은 광석 기다림 규칙(`core_unit.py:575-577`)에 다툼 조건 | fano r0: (8,1)을 r5에 쥠, 모은 Ti 400 대 530(기준 240 대 490), 이어진 5 대 2. hallands r30: 하베스터 7 대 4, 이어진 6 대 4. heimaey: 이어진 2 대 1. tjorn: 바뀌지 않음(기다림 규칙 때문, `_2.md` 4절) |
| 3 | 우리 줄을 치는 상대 일꾼은 그 곁의 가시로 지운다. 자리는 우리 광석·줄 칸을 피하고 흐름이 모이는 칸 곁을 고른다 | fano, heimaey, hallands (tjorn은 반례) | I6(끊는 유닛을 침), I6 H7(미리 하는 수단), I8 H3 | 이 묶음의 `spikebot` 규칙에 자리 조건을 더한 방법 | fano: Big O 일꾼 6 → 1, 이어진 4 대 2. heimaey: 이어진 3 대 1. hallands: 이어진 6 대 4, 고침 55 → 8. tjorn: 가시를 우리 티타늄 광석 위에 놓아 모은 Ti 0 |
| 4 | 쌓인 티타늄은 판정에서 0이다. 싸움 맵에서는 맥박이 서지 않았다: 맥박 일꾼을 줄 답을 쥔 일꾼에서 뽑고(`core_unit.py:779-780`), 줄 답이 맥박보다 먼저다(`builder.py:1444-1448`) | hallands(차 1080, 재고 8394), dovre(재고 5259) | G7, E3 따름 1e, G8 | 맥박 일꾼은 줄 답·방어 목표를 쥐지 않은 일꾼에서 고름. 그보다 앞서 교훈 1로 재고를 일꾼·하베스터로 씀 | 스위치(pulseall, noheal)로는 맥박이 서지 않아 보지 못했다. hallands r700 갈래 셋 모두 끝 차 그대로 |
| 5 | 미로 맵에서 광석 값을 거리로만 매기면 긴 줄에 일꾼 턴을 쓴다 | dovre | G5, E3 H2b | 광석 값 = 산출 ÷ (하베스터 + 줄 칸 값), 규칙의 값(`docs/florent-docs.md:1701-1703`)으로 | 시험 안 함(코드가 필요). noheal 갈래에서 풀린 일꾼이 하베스터 셋을 더 지었다(6 대 3) |

- 수치는 Big O 판에서 옮기지 않았다. "6"은 우리 설정의 n_max다(`bots/v13/config.py:17`). 가시·고침·공격의 수는 규칙 장부와 문서에서 왔다.
- 모두 1단계 가설 카드(I6, I7, I8)와 빈 곳(G5, G7, G8)의 재료다. 이론 적용의 적중·빗나감으로 세지 않는다.

## 4. 다시 두기가 보인 것

| 판, 가름 | 가장 크게 움직인 수 | 창 안의 결과 | 못 봄 |
|---|---|---|---|
| fano r0, 80라운드 | tifirst+claimfirst (+nmax) | 모은 Ti 400(470) 대 기준 240, 이어진 5 대 2 | 광석을 잃은 Big O의 다음 계획 |
| fano r12, 60 | spikebot | Big O 일꾼 6 → 1, 이어진 4 대 2, 모은 Ti 240 대 220 | 새 일꾼을 보내는지(인형은 기록대로만 낳음) |
| tjorn r0, 80 / r10, 60 | 없음 | (8,16)은 어느 갈래에서도 Big O r17 | 우리가 (8,16)을 쥔 판(코드가 필요) |
| heimaey r25, 60 | spikebot | 이어진 3 대 1, 모은 Ti 150 대 120 | 가시를 피해 다른 이음목을 치는지 |
| dovre r55, 60 | noheal | 하베스터 6 대 3, 이어진 5 대 3 | 더 지은 하베스터를 끊으러 오는지 |
| hallands r30, 60 | claimfirst, spikebot | 이어진 6 대 4 | 다른 광석으로 옮기는지 |
| hallands r700, 끝 | 없음 | 끝 차 1080 그대로 | 맥박이 선 판(코드가 필요) |
| oresund(짝) r250, 끝 | 없음 | 같음 | 맥박의 몫(이 스위치가 그 길을 끄지 못함) |

- 공통의 한계: 60–80라운드 창은 판 1000라운드의 6–8%라 모은 양의 차가 작다. 먼저 움직이는 것은 이어진 하베스터 수다. 그 차가 판 끝까지 가는지는 인형이 보여 주지 못한다(제 계획이 없음).

### 4.1 측정의 주의

- **우리 봇은 CPU 시간을 읽는다**(`cpu.soft_us`, `bots/v13/config.py`). 첫 실행에서 fano 기준이 r4부터 서버 판과 갈렸다(`branch/branch_a.txt`). 같은 명령을 혼자 두 번 돌리니 둘 다 r37까지 같았다. 그래서 갈래마다 기준과 같은 설정("ctl")을 일꾼 풀 안에서 함께 돌렸다. 기록된 모든 묶음에서 ctl은 기준과 같았다.
- **인형 실패 몫**은 죽은 Big O 일꾼의 기록된 행동이 버려진 것(dropped)이 대부분이다. spikebot 갈래의 0.2–0.33이 그 꼴이다(`branch/branch.jsonl`의 puppet 칸).
- **인형의 이상**: fano r0 tifirst+claimfirst 80라운드 갈래가 r78에 "Big O 코어 파괴"로 끝났다. 그 창의 그림에 Big O 코어 피해가 없다(`frames/branch_g1_R0_tifirst+claimfirst_20-40.png`). 인형의 정체 맞추기가 꼬인 것으로 본다(추론). 승패로 세지 않았다.

## 5. 다음 (하지 않은 것)

1. 교훈 1·2·3을 한 후보로 묶을지, 따로 둘지는 다음 선택 논증에서 정한다. 이 복기는 후보 방향만 낸다. 교훈 2(하베스터 먼저)는 코드 한 줄짜리 설정이고 다시 두기에서 가장 크게 움직였다.
2. tjorn의 붙은 광석 기다림 규칙(`core_unit.py:575-577`)을 바꾼 갈래, 맥박 일꾼 고르기를 바꾼 갈래는 코드가 필요해 두지 않았다.
3. v13에서 더한 스위치가 일꾼을 더 붙드는지(2절 끝): v11 SHIP과 v13 SHIP3을 같은 Big O 판에서 다시 두어 볼 수 있다. 이번 범위 밖이다.
4. 3번 판(senja, 코어 파괴 승)의 리플레이는 받지 않았다.