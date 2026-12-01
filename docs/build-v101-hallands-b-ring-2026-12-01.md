# v101 짓기: hallands 자리 B 코어 모서리 고리(land.ring)에 문 달기 (2026-12-01)

실험 폴더 `experiments/2026-12-01-v101-hallands-b-ring/`. 올리지 않음(메인 세션이 정함). 앞 짓기: `docs/build-v94-ring-intercept-2026-12-01.md` 2절(hallands B 고리 R: TF·Clankers 인형 L→W, 그러나 RUSHT 2/2 → 0/2, V75 거울 2/2 → 0/2).

## 결과 한 줄

**동작 변화 1개(hallands 자리 B만, 올리지 않음): `land.ring`을 문(`gate_tur` (3, 4), `gate_by` 150) 뒤에 둠 + 대각 짓기 결함 고침(`orth`).** `MAPCFG["hallands"]["land.ring"] = (1000, ((28, 28), ((27,27),(30,27),(27,30),(24,25,"m")), {"orth": True, "gate_tur": (3, 4), "gate_by": 150}))`. 표시 `DL land.ring gate / spike / mine`.
짝 씨앗 1–6: **SPIKER 0/6 → 4/6**(L→W 4), tf70 인형 씨앗 1 L→W, SENTRY 3/3 = 3/3, tf67·clk69 인형 0/3 = 0/3. **RUSHT·CUTT·V75 거울 18/18 = 18/18, 문 0번**. 새 씨앗 7–12: SPIKER 0/6 → 2/6, RUSHT·CUTT·거울 18/18(문 0). 자리 A·다른 지도 8칸 같은 판. 서버 hallands B 진 66판 중 63판에서 이 문이 열릴 짓기가 r53–150에 있음(5절). 오류 0, 시간 초과: SPIKER 새 씨앗 8의 T 판 1턴(부하 큼, 저부하 재확인 진행 중 — 인계).

## 1. 왜 지나 — 고리 패 해독 (RUSHT 씨앗 1, V75 거울 씨앗 1, 자리 B)

`diag101.py`, `path101.py`로 같은 씨앗의 v75 판과 R 판을 견줌(리플레이 `KEEPREP=1`).

| 판 | 끝 | Ti 수집 r60 · r100 · r200 · 끝 | 하베스터 r100 | 고리 짓기 |
|---|---|---|---|---|
| RUSHT v75 | W r584 코어 | 130 · 330 · 830 · 3,500 | 2 | – |
| RUSHT R | **L r277 코어** | 90 · **130 · 130 · 130** | 1 | (27,27) 가시 r16 하나, 나머지는 rest ×4 |
| 거울 v75 | W r366 코어 | 130 · 330 · 870 · 2,920 | 2 | – |
| 거울 R | **L r263 코어** | 90 · **200 · 200** · 200 | 1 | (27,27) r16, (24,25) 지뢰 r89 |

원인은 셋이고, 셋 다 Ti가 아니라 **빌더와 길**이다(첫 가시 값은 재고 470 → 338, 그 뒤 고리는 거의 짓지 못함):

1. **고리 빌더가 r17–r120을 헛걸음으로 쓴다 (ring.py 결함).** 엔진은 가시·지뢰를 **직교로 맞닿은 칸에만** 짓는다(`fcode/_types.py` `can_build_spike`/`can_build_mine`: "orthogonally adjacent ... not diagonal"). `ring.py`는 Chebyshev 1(대각 포함)에서 지으려 하고 대각 칸에도 선다. 대각에 서면 `can_build_*`가 거짓 → 다른 설 칸으로 한 걸음 → 다시 대각… RUSHT R 판 빌더 0의 길: r17–38 (25,26)↔(25,27)(목표 (24,25)), r39–60 (26,28)↔(26,29)(목표 (27,30)), r61–84 (30,27) 쪽, r109 다시 (24,25). `TRY` 20라운드마다 `rest` 표시만 남는다. 그동안 빌더 0은 경제 일(끊긴 줄 다시 잇기)을 하지 않는다. v75 판에서는 r81–94에 끊긴 줄을 r127–137에 다시 잇고 (26,25) 맞가시를 r76에 세운다; R 판은 끊긴 줄 (25,24) r67·(25,25)(25,26)(24,26) r86 뒤로 다시 잇지 못하고 하베스터 1개로 수집이 130에서 멈춘다.
2. **(27,27)은 우리 둘째 줄의 입구다.** v75는 r51–68에 (26,25)→(26,26)→(26,27)→(27,27)→(28,27)(코어 북쪽 입구)로 둘째 줄을 놓는다(RUSHT·거울 판 모두). r16의 (27,27) 가시가 이 길을 막는다.
3. 위 둘로 r100 뒤 수입이 0이 되고, 상대 보초 분대(r239–276 (29,23)(28,23)(28,24)(29,24))가 코어를 깬다. v75 판은 같은 분대를 수입으로 버틴다.

## 2. 인형에서 고리가 이긴 까닭 (tf67, clk69 씨앗 1)

인형 판에서도 R이 지은 고리는 r16의 (27,27) 가시 하나뿐이고(나머지는 r89 뒤, 또는 rest), 그 가시가 적 빌더를 친 일은 없다. 이긴 까닭은 **우리 줄 모양이 바뀐 것**이다(추론, 아래 숫자):

- tf67: (27,27)이 막혀 둘째 줄이 북쪽 입구 대신 남쪽 (27,29)→(26,29)… r70–76으로 간다. 우리 수집은 오히려 적다(r500 v75 2,070 / R 1,290). 그런데 TF 인형의 대본 짓기가 크게 줄어(가시 28 → 7, 센티넬 14 → 3; 인형은 대본 칸이 막히거나 바뀌면 그 짓기를 건너뜀) 하베스터가 r249–318에 우리 가시 (13,15)(15,12)에 죽고(7 → 1), 우리가 r853에 코어를 깬다.
- clk69: 대본 가시 (24,29) r95–100·(26,30) r99–104·(25,28) r101–106은 두 판 모두 선다. v75는 r100 뒤 수집이 370에서 900라운드 멈추고(하베스터 1), R은 r150 뒤 다시 늘어 r618에 코어 승.
- 그러니 인형 이득은 "가시가 침입자를 막아서"가 아니라 "(27,27)이 막혀 줄이 남쪽으로 가서, 대본 가시·센티넬 칸이 빗나감"이다. 대본은 반응하지 않으므로 이것은 **약한 증거**다(LOOP.md "인형 충실도"). 그래서 반응하는 꼴 봇 SPIKER(Clankers 꼴, hallands B 서버 승자 재현 3/3, `docs/archetypes-2026-12-01.md`)·SENTRY(TF 꼴)도 함께 본다.

## 3. 고친 것 (`bots/v15/ring.py`, 자리 옵션 넷 — 모두 기본 꺼짐)

| 옵션 | 뜻 | 왜 |
|---|---|---|
| `"orth": True` | 직교로 맞닿은 칸에서만 짓고, 직교 이웃에만 선다 | 1절 1번 결함. 켜면 고리 네 칸이 r16·r20·r27·r38에 다 선다(RO 대 tf67; 끄면 r16 하나 뒤 r175) |
| `"gate_tur": (k_any, k_gun)` | 고리 빌더가 아는 적 포탑(`mapmem.eturrets`)이 내 코어 블록 Chebyshev `k_any` 안에 있거나, 센티넬·거너가 `k_gun` 안에 있을 때 연다 | 침입자가 이미 코어 곁에 짓고 있다는 신호. 빌더 하나가 코어 r² 50에 보이는 것(v94 `gate`)은 RUSHT·거울도 r49–56에 한다(아래 G50O) |
| `"gate_by": R` | R라운드까지 문이 안 열리면 그 판은 끝까지 끔 | 늦은 보초 분대(RUSHT·거울 r190–276)에 열리지 않게 |
| `"from": R` | 그 라운드 전에는 고리 빌더가 움직이지 않음 | (시험용; 채택 팔에서 안 씀) |

`gatecheck101.py`(리플레이의 실제 적 짓기로 본 문 열림, v75 판): RUSHT·V75 거울 씨앗 1–2 **4판 모두 안 열림**(Chebyshev 3 안 적 포탑 없음, Chebyshev 4 안 센티넬 없음), tf67 r80 센티넬 (24,24) d4, tf70 r80 같은 칸, clk69 r99 가시 (26,30) d2, pan68 r180·pan69 r204(가시 (27,26) d2 — `gate_by` 150 뒤라 안 열림). 문이 닫힌 판은 짓기에 손대지 않으므로 v75 판과 같다(고리 단계는 아무것도 하지 않고 `False`를 돌려줌).

## 4. 팔 고르기 (씨앗 1, 자리 B, us W/L, `mk101.py`)

팔: R = v94 고리 그대로(r16부터, 대각 결함 있음). 접미 O = `orth`. N = (27,27) 뺌((30,27)(27,30)+지뢰 (24,25)). K = `keep`(재고 바닥). N2 = 가시 둘만. R1 = (27,27) 가시 하나. M = 네 칸 모두 지뢰. G50 = v94 문(적 빌더 r² 50). T = `gate_tur` (3, 4) + `gate_by` 150 (+ orth, 네 칸 모두). TK = T + keep 100.

| 상대 | v75 | R | RO | NO | NOK | N2O | R1O | G50O | **T** | TN | TK |
|---|---|---|---|---|---|---|---|---|---|---|---|
| RUSHT | W r584 | L r277 | L r209 | L r218 | L r218 | L r217 | L r267 | W r546 | **W r584 (같은 판)** | W (같음) | – |
| V75 거울 | W r366 | L r263 | L r310 | L r218 | L r218 | L r359 | L r318 | L r644 | **W r366 (같은 판)** | W (같음) | – |
| CUTT | W r491 | – | – | – | – | – | – | – | **W r491 (같은 판)** | W (같음) | – |
| SPIKER(Clankers 꼴, 서버 재현) | **L Ti** (1,290) | – | L Ti | – | – | – | – | – | **W r542 코어** | W r554 | L Ti |
| SENTRY(TF 꼴) | W r392 | – | W r337 | – | – | – | – | – | W r450 | W r323 | W r473 |
| tf67 인형 | L Ti | W r853 | W r441 | W r351 | W r351 | W Ti | – | L Ti | L 코어 r816 | L 코어 r816 | – |
| tf70 인형 | L Ti | W r823 | W r252 | W r377 | – | – | – | W r764 | **W r764** | L Ti | – |
| clk69 인형 | L Ti | W r618 | W r713 | L Ti | W r482 | W r352 | – | L Ti | L Ti | L Ti | L Ti |

읽기:
- **r16–40에 고리를 짓는 팔은 모두 RUSHT·거울에 진다**(R, RO, NO, NOK, N2O, R1O: 12판 12패). 가시 하나(R1O)도, (27,27)을 빼도(NO), 지뢰로 바꿔도(MO: 시간 안에 못 돌림) 아니다. 공통은 r40–100의 재고: RUSHT의 습격 가시(26,22) r51·(24,25) r81가 우리 줄을 끊을 때 v75는 맞가시 (27,22) r63·(26,25) r76·(25,24) r95와 다시 잇기(r127–137)를 살 돈이 있고(r60 재고 263), 고리 팔은 없다(NO r60 재고 25). 그래서 이른 고리는 RUSHT·거울 꼴(r49–56에 오는 습격자)과 함께 설 수 없다 → **문이 꼭 필요하다**.
- v94 문(G50O, 적 빌더 r² 50)은 RUSHT·거울에서도 r71–77에 열린다(그들의 습격자도 북쪽 (26,22)–(28,22)에 온다) → 거울 W→L.
- **T의 문은 RUSHT·CUTT·거울에서 열리지 않는다**(gate 0, 판·라운드·Ti까지 v75와 같음). TF·Clankers 꼴에서는 열린다: tf67·tf70 r104(센티넬 (24,24) d4), clk69 r100(가시 (26,30) d2), SPIKER r69(가시 (28,26) d2), SENTRY r105(가시 (28,26) d2).
- 늦게(r69–105) 연 고리는 이른 고리만큼 인형을 뒤집지 못한다(tf67·clk69 그대로 짐). 뒤집은 것: **SPIKER L→W**(반응하는 상대, hallands B 서버 승자 재현 꼴), **tf70 L→W**. tf67은 지는 꼴이 Ti 패 → r816 코어 패로 바뀌었다(둘 다 패).
- TN((27,27) 뺌)은 tf70을 놓친다. TK(keep 100)는 재고가 모자라 고리를 r676까지 못 지어 SPIKER를 놓친다. → **T를 고른다.**
- 이른 고리(RO)는 SPIKER도 뒤집지 못한다(L Ti). SPIKER를 뒤집은 것은 문 뒤의 고리(T, TN)뿐이다 — 반응하는 Clankers 꼴이 코어 곁(Chebyshev 2)에 가시를 세운 뒤에 짓는 고리.
- R1O·TK는 씨앗 1만(R1O RUSHT L r267·거울 L r318, TK SPIKER L Ti·SENTRY W r473·clk69 L Ti). MO(지뢰 넷)는 시간 부족으로 돌리지 않았다.

## 5. 서버 판에서 문이 열리나 (`srvgate101.py` → `srvgate.txt`)

`ops/scoreboard_rows.jsonl`의 hallands 우리 자리 B, v55 이상 69판(상위 팀; 리플레이는 정찰 폴더)에서, 리플레이의 실제 적 짓기로 본 T의 문(Chebyshev 3 안 적 포탑, 또는 4 안 센티넬·거너, r150까지):

| | 문 열림 | 닫힘 |
|---|---|---|
| 우리가 진 66판 | **63** | 3 (Clankers 2판은 r210·r301에야, Fable v61 1판) |
| 우리가 이긴 3판 | 1 (Merch v61 r784) | 2 (Fable v58, TF v61) |

- 열리는 라운드: 가장 이른 r53, 가운데 r80, 가장 늦은 r150. TF 판은 거의 모두 r80(센티넬 (24,24); v61–v71 r264·r502 코어 패가 되풀이), Clankers r60–150, Coreflood r66–91, Pantheon r90–146, Merch 전부.
- 즉 서버의 진 판은 거의 모두 "r60–150에 적이 코어 곁에 포탑을 세우는" 판이고, 이 신호는 RUSHT·CUTT·거울(로컬 v75 판에서 한 번도 안 열림, 6절)에는 없다. 이것이 이 신호를 문으로 고른 근거다.
- 주의: 이것은 리플레이의 실제 짓기다. 실제로 문이 열리려면 고리 빌더(빌더 0)가 그것을 봐야 한다(시야 r² 20, 본 것은 `mapmem.eturrets`에 남음). 로컬 TF 인형에서는 r80 센티넬을 r104에 봤다(24라운드 늦음). 서버에서 빌더 0이 언제 보는지는 미확인.

## 6. 고른 팔 T — 짝 씨앗 1–6과 새 씨앗 7–12 (자리 B, us W/L)

`jobs101.py final T` / `fresh T`, `summ101.py`. "문"은 `DL land.ring gate`가 찍힌 판 수, "고리"는 `DL land.ring spike|mine`이 찍힌 판 수(켜졌나).

| 상대 (씨앗) | v75 | T | 뒤집힘 | 문 / 고리 (T) | 비고 |
|---|---|---|---|---|---|
| RUSHT (1–6) | 6/6 | 6/6 | L→W 0, W→L 0 | 0 / 0 | 씨앗 5만 Ti·라운드가 다름(둘 다 W, 문 닫힘: 같은 씨앗도 돌릴 때마다 다를 수 있음) |
| CUTT (1–6) | 6/6 | 6/6 | 0 / 0 | 0 / 0 | 판까지 같음 |
| V75 거울 (1–6) | 6/6 | 6/6 | 0 / 0 | 0 / 0 | 판까지 같음 |
| **SPIKER** (1–6) | **0/6** (Ti 790–1,290) | **4/6** (r542 코어 승 ×4) | **L→W 4**, W→L 0 | 6 / 6 (문 r69) | 진 2판(씨앗 2·3)은 우리 Ti 520, SPIKER 13,430 |
| SENTRY (1–3) | 3/3 | 3/3 | 0 / 0 | 3 / 3 (문 r105) | |
| tf67 인형 (1–3) | 0/3 | 0/3 | 0 / 0 | 3 / 3 (r104) | 진 꼴이 Ti 패 → 코어 패(r816, r508 ×2) |
| tf70 인형 (1–3) | 0/1 (씨앗 1) | 1/1 (씨앗 1; 2–3 돌리는 중) | L→W 1 | 1 / 1 (r104) | |
| clk69 인형 (1–3) | 0/3 | 0/3 | 0 / 0 | 3 / 3 (r100) | 우리 수집 680 → 370 |
| v88 인형 tf63·mer61k·clk60 (씨앗 1) | 돌리는 중 | 돌리는 중 | – | – | 인계 참고 |
| **새 씨앗 7–12** RUSHT / CUTT / 거울 | – | 6/6 · 6/6 · 6/6 | – | 0 / 0 | 문이 한 번도 안 열림 |
| **새 씨앗 7–12** SPIKER | 0/6 | **2/6** | **L→W 2**, W→L 0 | 6 / 6 | 씨앗 8의 T 판에 우리 시간 초과 1턴(아래) |

- 받는 조건: RUSHT·CUTT·거울 새 패 0 — **씨앗 1–12 모두 0**(문이 한 번도 열리지 않음). 자리 A·다른 지도 같은 판(7절).
- 켜졌나 → 노린 일을 했나: 문은 TF·Clankers 꼴 판에서 모두 열렸고(SPIKER 12/12, SENTRY 3/3, 인형 7/7), RUSHT·CUTT·거울에서 0/36. 고리는 문이 열린 판에서 모두 섰다(첫 짓기 r70–r110). SPIKER 판에서 고리가 이긴 판과 진 판을 가르는 것은 미확인(진 판의 리플레이는 남기지 않음).

## 7. 같은 판 확인 (자리 A·다른 지도)

`jobs101.py ident T`, 씨앗 1, 합치기 전 판(`up5`): hallands A 대 RUSHT·V75·CUTT, heimaey A(살아 있는 `land.ring`, 옵션 없음) 대 RUSHT·V75, fano A·samso B·sognefjord A 대 RUSHT — **8칸 모두 승자·끝 조건·라운드·Ti 수집까지 같음**. 자리 B의 MAPCFG 줄은 코어 (28,28)만 적고, `ring.py`의 새 옵션은 모두 기본 꺼짐이라 옵션 없는 heimaey A는 v94 코드와 같은 길을 간다.

## 8. K5 예측 (서버 6판 뒤 채점)

| 노린 칸 | 서버 지금 | 뒤집힐 확률 p | 근거 |
|---|---|---|---|
| hallands B 대 TF (r264·r502 코어 패, 센티넬 (24,24) r80) | v55 이상 TF 판 거의 모두 패(같은 판 되풀이) | **0.15** | 서버 판에서 문이 r80에 열림(실제 짓기 기준). tf70 인형 L→W, tf67 인형 L 그대로(패 꼴만 Ti → r816 코어), SENTRY 같음. 깎는 것: 빌더 0이 센티넬을 늦게 봄(로컬 +24라운드), 인형은 반응하지 않음 |
| hallands B 대 Clankers (Ti 패, 수입 0) | 26판 중 24판에서 문 열림 | **0.15** | SPIKER(서버 승자 재현 꼴) 짝 씨앗 0/6 → 4/6, 새 씨앗 0/6 → 2/6(W→L 0). clk69 인형 L 그대로. 고리는 코어 곁만 지키고 Clankers가 끊는 긴 줄(바닥·오른쪽)은 지키지 않음 |
| hallands B 대 Merch·Coreflood·Pantheon | 문 열림(Merch 전부, Coreflood r66–91, Pantheon r90–146) | 0.05 | 이 셋의 충실한 인형으로 T를 보지 못함(v88 인형 tf63·mer61k·clk60 판은 인계 때 아직 돌리는 중). 이득 미증명 |
| hallands B 대 RUSHT·거울 꼴 상대 | – | 해 0 | 로컬에서 문이 한 번도 안 열림 → 판까지 같음 |

## 9. 남은 위험

- 늦은 고리(r69–105)는 재고를 쓴다. SPIKER 씨앗 2처럼 문이 열린 뒤 우리 수집이 줄고 상대가 커진 판이 있다(520 / 13,430 대 v75 980 / 1,770). 문이 열린 판에서 이길지 질지는 상대에 따라 갈린다.
- 문은 빌더 0의 눈(시야 r² 20 + 기억)에 기댄다. 빌더 0이 먼 곳에서 일하면 늦게 열린다. 코어가 본 것을 쓰는 길(comms)은 짓지 않았다.
- `gate_by` 150은 서버 열림 라운드 최대값(r150)에 맞춘 값이다(서버 69판에서 셈). r150 뒤에 처음 오는 침입(Clankers v61·v71 r210·r301)에는 열리지 않는다.
- heimaey A의 살아 있는 고리(v94)도 같은 대각 결함을 가진다(v94 문서: (2,7) r170, (5,7) r273로 늦게 섬). 여기서는 heimaey A를 바꾸지 않았다(`orth` 기본 꺼짐) — 다음 짓기 후보: heimaey A에 `"orth": True`를 켜고 pan67 인형·RUSHT·거울로 다시 잼.
- 시험 중 기계 부하 18–22(4코어). 시간 초과 0이지만, 메인의 올리기 전 안전 점검(`--tle 10`, 두 자리)에서 다시 봐야 한다.

## 10. 명령 (레포 뿌리, E = experiments/2026-12-01-v101-hallands-b-ring, W = 스크래치)

```
python3 -I experiments/2026-11-29-v37/mkup.py $W/up --src bots/v15      # v75 (= 이 짓기 전 bots/v15), rusht, cutt
python3 -I bots/arch/mk.py $W/arch && cp -r $W/arch/spiker $W/arch/sentry $W/up/
python3 -I $E/mk101.py $W/up/v75 $W/up T                                # arms (R, RO, NO, ..., T, TN, TK)
python3 -I $E/jobs101.py final T > $W/j.txt                             # also: fresh / ident / tle
KEEPREP=1 python3 -I $E/run101.py $W/up $W/r $W/j.txt 6 > $W/r.jsonl    # us W/L, ring / gate / mines marks (uncapped stdout)
python3 -I $E/summ101.py $W/r*.jsonl                                    # per cell and arm, paired flips, fires, errors
python3 -I $E/diag101.py REPLAY B 20                                    # loss diagnosis (Ti, harvesters, near-core builds, marks)
python3 -I $E/path101.py REPLAY BUILDER_ID R0 R1                        # one builder's path and DL lines
python3 -I $E/gatecheck101.py B 3 4 REPLAY ...                          # when T's gate would open (local)
python3 -I $E/srvgate101.py 55 SCOUT_REPLAY_DIR                         # the same on server hallands B games -> srvgate.txt
```

## 인계(handoff) (12:21 UTC, 사용량 한도로 끊김 대비)

**된 것:** 해독(1절: 대각 짓기 결함·(27,27) 줄 막힘·r40–100 재고), `ring.py` 옵션 `orth`/`gate_tur`/`gate_by`/`from`(기본 꺼짐), 팔 고르기(4절), 서버 문 열림 표(5절), 고른 팔 T를 `bots/v15/mapcfg.py` 끝에 넣음(커밋됨), 짝 씨앗 1–6(RUSHT·CUTT·거울·SPIKER), SENTRY·인형 씨앗 1–3 대부분, 새 씨앗 7–12 전부, 같은 판 확인(7절), `upload_lint` 0·`params_lint` 0(합치기 전 T 폴더).
**us W/L 지금:** RUSHT 6/6=6/6, CUTT 6/6=6/6, 거울 6/6=6/6, SPIKER 0/6→4/6, SENTRY 3/3=3/3, tf67 0/3=0/3, clk69 0/3=0/3, tf70 0/1→1/1; 새 씨앗 RUSHT·CUTT·거울 T 18/18, SPIKER 0/6→2/6. 오류·예외 0, 시간 초과 1턴(SPIKER 씨앗 8 T, 짝·새 씨앗 합 13판이 동시에 돌던 때).
**반쯤 된 것:** (a) tf70 인형 씨앗 2–3, v88 인형 tf63·mer61k·clk60 씨앗 1(v75·T) — 스크래치 `r7.jsonl`에 쓰는 중. (b) 합친 뒤(merge) 빌드 `upM`의 저부하(병렬 1) `--tle 10` 재확인 4판(RUSHT B, SPIKER B, hallands A RUSHT, 거울 B) — `r9.jsonl`.
**다음 할 일 (레포 뿌리, E = experiments/2026-12-01-v101-hallands-b-ring, W = 스크래치):**
```
python3 -I experiments/2026-11-29-v37/mkup.py $W/upM --src bots/v15        # 합친 bots/v15 = 활성 + T
python3 -I bots/arch/mk.py $W/archM && cp -r $W/archM/spiker $W/upM/ && cp -r $W/upM/v75 $W/upM/T
python3 -I $E/jobs101.py tle T > $W/j9.txt                                 # + "vs hallands B 1 v75 T"
KEEPREP=1 python3 -I $E/run101.py $W/upM $W/r9 $W/j9.txt 1 > $W/r9.jsonl  # 병렬 1: tle 0, tb 0 확인
printf 'pup tf70_hallands_B 2 v75\npup tf70_hallands_B 2 T\npup tf70_hallands_B 3 v75\npup tf70_hallands_B 3 T\n' > $W/j10.txt
for p in tf63 mer61k clk60; do for a in v75 T; do echo "pup ${p}_hallands_B 1 $a"; done; done >> $W/j10.txt
python3 -I $E/run101.py $W/up5 $W/r10 $W/j10.txt 4 > $W/r10.jsonl && python3 -I $E/summ101.py $W/r10.jsonl
python3 -I tools/upload_lint.py $W/upM/T && python3 -I tools/params_lint.py
```
합친 뒤 hallands 기반 판이 바뀌었는지(v100 `landmine.py` "post"/"spawn" 옵션은 hallands에 없음 — 바뀌지 않을 것으로 봄, 미확인): r9의 RUSHT B 씨앗 1이 W r584 / Ti 3,500이면 같음.

### 인계 갱신 (12:22 UTC): 저부하 `--tle 10` 재확인 끝

합친 빌드 `upM`(첫 합치기 c4d942d 뒤, 둘째 합치기 전)에서 병렬 1, 기계 부하 31–32: hallands B 대 RUSHT W r584 Ti 3,500(합치기 전과 같음, 문 닫힘), 대 SPIKER W r542(문 r69, 고리 4), 대 V75 거울 W r366(같음), hallands A 대 RUSHT W r833(같음). **시간 초과 0, 예외 0.** 둘째 합치기(icpt.py v104)의 영향은 미확인. 남은 일: tf70 씨앗 2–3, v88 인형 3칸(위 명령).

### 인계 갱신 2 (12:3x UTC): 남은 인형 판 끝

- tf70 인형 씨앗 1–3: v75 1/3 → T **3/3** (L→W 2, W→L 0; 문 3/3).
- v88 인형 씨앗 1: tf63(서버 판을 라운드·Ti까지 재현하던 인형) L Ti → L r816 코어(둘 다 패, 문 열림), mer61k W r558 = W r558(문 닫힘, 같은 판), clk60 L = L(문 열림). 오류 0.
- 남은 일: 둘째 합치기(icpt.py v104)의 hallands B 영향 확인뿐(위 명령의 r9 재확인을 지금 bots/v15로 다시).

### v105 (2026-12-01 16:0x UTC): heimaey A `orth` 후보 시험 — 받지 않음

`docs/build-v105-heimaey-orth-sogn-h-2026-12-01.md` 1절: `orth`를 켠 여섯 팔(재고·문·`then` 갈래 포함)이 모두 heimaey A 대 RUSHT 씨앗 1을 Ti 0으로 짐(바탕 W r537). 고리를 끄면(NR) RUSHT·거울은 이기지만 pan67에 짐. heimaey A의 지금 승리는 대각 결함의 부수 효과(빌더 0이 r3–31 코어 곁에 묶임)에 기댄다 — heimaey A를 같은 판 확인 칸에 넣을 것.
