# 정찰 S3 층 2 판 고르기 (2026-11-22, 판을 읽기 전)

- 질문 S3: "티타늄 판정(win condition `titanium_collected`)으로 끝난 판에서 이긴 쪽과 진 쪽을 가르는 것은 무엇이고, 언제 갈리나."
- 규칙과 동점 깨기는 `select_s3.py` 머리말(1–47줄)에 먼저 적고 돌렸다. 본 것은 `ti_table.txt`의 셈뿐이다. 어느 판도 깊게 읽지 않았다. 예상은 쓰지 않았다(층 2에서 판을 열기 전에 따로 쓴다, `docs/scout-method.md` 3절).
- 출력: `selection.txt`, `selection.json`. 명령: `python3 -I experiments/scout/2026-11-22-S3-layer01/select_s3.py > experiments/scout/2026-11-22-S3-layer01/selection.txt`.

## 1. 규칙 (적용한 그대로)

- 팀: 래더 스냅숏 1–8위를 순위대로 본다. 그 판의 버전이 디스크에 셋 이상 있어야 한다(`select_s3.py` M3, 층 0–1 `select.py` R3와 같은 규칙).
- 판: 우리가 없는 상위 8 대 상위 8 판이다. 그래서 상대는 늘 센 쪽이다. 판정은 `titanium_collected`이고, 두 팀 어느 쪽으로도 거르기에 걸리지 않았다. S1·S2에서 고른 16판(본판·예비판)은 뺀다.
- **oresund는 뺀다(M5).** 그 맵에서는 자리 대부분이 하베스터를 거의 라운드마다 다시 짓는다. 상위 8 판의 oresund 자리 8개 가운데 7개가 하베스터를 700번 넘게 지었다(`ti_table.txt:37`). 차는 20 Ti다(`ti_table.txt:308`). 상위 8 판 109판 가운데 4판뿐이고, 묻는 것이 다르다(펌프, R-CLM-05). 우리 봇에는 이미 펌프가 있다(`bots/v11/config.py:43`, 맵 대본 `:58`).
- 한 팀에서 이긴 판 하나와 진 판 하나를 고른다. 본판 넷은 서로 다른 맵 넷에 둔다. 동점 깨기는 이 차례다.
  - T1: 같은 버전.
  - T2: 상대 순위의 합이 낮은 쪽.
  - T3: 더 최근 판.
  - T4: gid.
- 예비판: 본판에 뽑히지 않은 팀으로 같은 절차를 두 쌍 더 돈다. 예비판 넷도 서로 다른 맵에 둔다. 본판 맵과는 겹치지 않게 하되, 그런 쌍이 없으면 겹침을 허락하고 표시한다. 상위 8 티타늄 판에 oresund 아닌 맵은 여섯뿐이라(`ti_table.txt:36`) 여덟 판을 모두 다른 맵에 둘 수는 없다.
- 견줌 묶음(우리 판): 상위 8과 둔 우리 판에서 티타늄 승 둘, 티타늄 패 둘을 고른다. 버전은 v4d(서버 5) 또는 v11(서버 10)이고, 맵 넷은 서로 다르다. 기댈 길은 미리 정해 둔 차례대로만 쓴다.
  - F1: 이긴 판 자리에 v4d/v11 후보가 비어 있는 맵에 없으면, 디스크에 셋 이상 있는 우리 다른 버전으로 채운다.
  - F2: 그래도 없으면 맵 겹침을 허락한다.
  - 자리마다 oresund 아닌 판을 먼저 뽑는다.

## 2. 고른 판

본판(`selection.txt` "== main"):

| | gid | 맵 | 팀(버전) | 상대 | 결과 | decided | 끝 차 |
|---|---|---|---|---|---|---|---|
| M1 | `4b577b7d…_7` | hallands | we eat rocks (v508) | Merch Trader (2위) | 이김 | r27 | +15950 |
| M2 | `4b577b7d…_3` | tjorn | we eat rocks (v508) | Merch Trader (2위) | 짐 | r26 | −8510 |
| M3 | `456fab5c…_6` | heimaey | Merch Trader (v169) | we eat rocks (1위) | 이김 | r98 | +16460 |
| M4 | `456fab5c…_1` | senja | Merch Trader (v169) | we eat rocks (1위) | 짐 | r745 | −1160 |

예비판(`selection.txt` "== reserve"):

| | gid | 맵 | 팀(버전) | 상대 | 결과 | decided | 끝 차 | 표시 |
|---|---|---|---|---|---|---|---|---|
| R1 | `bc34e95b…_6` | fano | Pantheon (v23) | we eat rocks | 이김 | r150 | +3900 | |
| R2 | `9e233b0c…_7` | dovre | Pantheon (v23) | we eat rocks | 짐 | r293 | −2180 | |
| R3 | `aa2fb0e3…_6` | tjorn | TF (v15) | we eat rocks | 이김 | r21 | +8870 | 본판 맵과 겹침 |
| R4 | `8e142fd2…_6` | hallands | TF (v15) | we eat rocks | 짐 | r51 | −13560 | 본판 맵과 겹침 |

견줌 묶음(우리 판, `selection.txt` "== comparison"):

| | gid | 맵 | 버전 | 상대 | 결과 | decided | 끝 차 | 표시 |
|---|---|---|---|---|---|---|---|---|
| C1 | `0510fcc6…_6` | oresund | v4d (5) | Merch Trader | 이김 | r1000 | +10 | oresund(펌프 맵) |
| C2 | `c6afcd29…_4` | dovre | v1 | O(1) | 이김 | r88 | +600 | F1: v4d/v11 아님 |
| C3 | `0510fcc6…_4` | fano | v4d (5) | Merch Trader | 짐 | r91 | −5010 | |
| C4 | `369006ef…_4` | hallands | v11 (10) | Pantheon | 짐 | r29 | −7280 | |

## 3. 규칙이 낸 한계 (고치지 않고 적는다)

- **본판 넷이 모두 we eat rocks 대 Merch Trader의 두 경기다.** 이것은 T2(센 상대 먼저)의 결과다. S2의 본판도 같은 두 팀이었다(`experiments/scout/2026-11-22-S2/summary.md:7-10`). 규칙은 판을 열기 전에 정했으므로 바꾸지 않는다. 다른 팀의 꼴은 예비판(Pantheon, TF)이 덮는다. 층 2에서 네 판으로 이유가 서지 않으면 예비판을 연다(`docs/scout-method.md` 3절 배분 규칙).
- **견줌 묶음의 이긴 판은 규칙대로 채울 수 없었다.** 상위 8에게 거둔 우리 v4d/v11 티타늄 승 9판은 모두 oresund다(`ti_table.txt:50` 행 v4d 8, v11 1). oresund 아닌 맵의 티타늄 승은 버전 1의 한 판뿐이다(`ti_table.txt:42`). 그래서 C1은 oresund 미러 판이고(차 10), C2는 F1로 들어온 옛 버전이다. 두 판 모두 "우리 봇이 상위 팀에게 티타늄으로 이기는 꼴"의 대표로 보기 어렵다(추론). 이것은 고른 판의 결함이 아니라 셈 자체가 말하는 사실이다(report.md 2절).
- M4(senja, decided r745, 차 −1160)만 결판이 늦은 판이다. 나머지 셋은 r100 안에 갈렸다. 상위 8 판 전체에서 decided의 중앙값은 r94이고 늦게 갈리는 판(r501 뒤)은 17/105다(`ti_table.txt:520`).
