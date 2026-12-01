# v111: hallands 가운데·가까운 광석 여는 수 (2026-12-01)

**동작 변화 1개(`bots/v15`, 올리지 않음): hallands 자리 A(코어 (1,1))의 여는 수 = Clankers 자리 B 순서(서버 89cd9dda g4)의 점대칭, 경제 빌더 셋만, 상한 r40, 한 라운드에 걸음+짓기(`both`).** 자리 B는 문턱(RUSHT·CUTT·거울 새 패 0)은 넘었지만 r60 연결이 늘지 않고 SPIKER·SENTRY 앞에서 r60–r100 연결이 3 → 0으로 무너져 넣지 않았다. fano 팔은 RUSHT·CUTT에 모두 져서 버렸고, heimaey는 손대지 않았다.

| hallands A (씨앗 1–12, us-W/L) | 바탕 v75 | **HA40x** |
|---|---|---|
| 충실 인형 clk68_hallands_A | 0/11 (r200 Ti 590) | **11/11** (r200 Ti 1,730) |
| 거울 | 0/12 | **5/12** (L→W 5, W→L 0) |
| RUSHT / CUTT | 12/12 / 12/12 | 12/12 / 12/12 |
| SPIKER (SENTRY와 판까지 같음) | 3/9 (같은 판 셋: r976에 상대 코어를 깸) | **0/9** (W→L 3) |
| r60 연결 하베스터(RUSHT·CUTT·인형) | 2 · 1 · 4 | 3 · 3 · 3 |

## 0. 맡은 일과 출처

- 사용자 리뷰 #4(`docs/RULINGS.md` 2026-12-01 16:1x, 6ffd100a hallands B 대 Clankers): "중앙에 있는 자원은 위치가 고정이니까 빨리 줄 이어서 하비스터 깔고 수급한 원으로 그냥 수비에 전념".
- `docs/trunk-line-design-2026-12-01.md` 1.1·3절: hallands·heimaey·fano에서 r60 연결 하베스터가 우리 0–1, 이긴 팀 2–4. 지는 판이 여는 수에서 시작한다.
- 목표: hallands 두 자리(시간이 되면 heimaey·fano)에서 r60 연결 하베스터를 이긴 팀의 2–4 이상으로, 그 뒤 수비. 여는 수는 러시에 안전해야 한다(v103 HA5·v107: 빌더를 여는 수에서 빼낸 팔은 RUSHT·CUTT에 짐).

## 1. 서버에서 가장 빠른 경제 여는 수

자료: `experiments/2026-12-01-trunk/lines.jsonl`(서버 319쪽, 이긴 넷 팀 + 우리; `lines.py`의 `conn` = 하베스터 → 벨트 → 코어 연결 수). hallands 중앙값과 가장 빠른 쪽(우리 = meowsaurus):

| 지도·자리 | 팀(판) | r60 연결 | r100 연결 | 모은 Ti r100 / r200 |
|---|---|---|---|---|
| hallands A | Clankers 6ffd100a g6 | 4 | 4 | 390 / 1,480 |
| hallands A | Clankers f0ce15d1 g4 | 3 | 4 | 390 / 1,410 |
| hallands A | Merch a3025e1b g2 | 3 | 4 | 470 / 1,470 |
| hallands A | 우리 패 13판 | 0–4(중앙 1) | 0 | 60–300 / 60–370 |
| hallands B | **Clankers 89cd9dda g4** | 3 | 4 | **570 / 1,910** |
| hallands B | Clankers 6f866e8f g2 | 2 | 4 | 440 / 1,650 |
| hallands B | Merch 5f8de857 g2 | 2 | 4 | 410 / 1,380 |
| hallands B | 우리 패 14판 | 0–3(중앙 0) | 0–1 | 70–440 / 70–440 |

`extract_sched.py`(v105가 고친 판)로 Clankers 여섯 판의 순서를 뽑았다(재현은 7절). 모양:

- **Clankers 자리 B(89cd9dda g4)**: r0–3에 빌더 넷. b1은 r2부터 우리 쪽으로 걸어가 r54–98에 가시 다섯(습격). b0·b2·b3이 경제: 하베스터 (25,21) **r8**, (25,17) r13, (21,21) r27, (21,25) r43; 줄 둘 — (28,21)→(28,27) 남쪽 줄기(b2 r9–17, b3 r9–15)와 (27,24)→(21,24) 동쪽 줄(b3 r21–33). r50 모은 Ti 160.
- **Clankers 자리 A(6ffd100a·f0ce15d1·98e5aa8e)**: 첫 하베스터 r32–44, r50 Ti 10–20. 자리 B 순서보다 늦다. 지도는 점대칭(p → 30 − p)이라 **두 자리 모두 89cd9dda g4 자리 B 순서를 씀**(자리 A는 점대칭).
- 지금 우리 순서: 자리 A = v62 정석(96f7bef4 g6, r10에서 끝), 자리 B = 새 TF 자리 A 순서의 점대칭(f6a1591d g4, r14에서 끝, 거의 걷기만 함). 그 뒤는 `race.adopt` 보통 놀이(+ v88 지뢰, v101 고리, v103 HB5 걷는 포위).

## 2. 지은 것 (코드)

- `bots/v15/race_sched_v111.py`: `SCHEDS_V111`(지도 하나의 두 자리를 한 항목에; 바꾸지 않는 자리는 지금 항목을 그대로 복사). `race_sched.py`가 `SCHEDS.update(SCHEDS_V111)`. 빈 사전이면 아무것도 바뀌지 않는다.
- `race_sched.py` 자리 옵션 둘(자리 항목에 있을 때만 켜짐, 다른 지도·자리의 순서에는 없음):
  - `"both": True` — 한 라운드에 걸음 하나와 짓기 하나(엔진은 이동·행동 쿨다운이 따로다: fcode `_types.py` `get_move_cooldown`·`get_action_cooldown`). 지금 실행기는 한 라운드에 둘 중 하나만 해서(v105 4절) 베낀 순서가 밀린다. 밀린 빌더가 다른 빌더가 이미 선 칸을 기다리다 막힌다.
  - `"free": (k, ...)` — 순서가 낳지만 태어날 때부터 보통 놀이(`race-drop … free`). 첫 시험(HA60·HB60)에서 이 빌더가 순서의 칸 (26,18)에 r17부터 서서 b0이 막혔다(우리 리플레이를 `extract_sched.py`로 다시 뽑아 확인) → 받아들인 팔에서는 쓰지 않음(습격 빌더를 아예 낳지 않음, 팔 이름의 `x`).
- 표시: `race hallands core r0 src=v111 89cd9dda B seat B …`(켜짐), `race-drop hallands core rNN cap|enemy`, `race-drop … bK … i=a/b`(순서를 어디까지 했나).
- 만들기·시험: `experiments/2026-12-01-v111-centre-opening/` — `mk111.py`(팔: 뽑은 순서 → 빌더 고르기·습격 빌더 빼기·경제 짓기만·점대칭·상한), `run111.py`(짝 판 + r60/r100 연결·Ti r100/r200/끝·표시), `summ111.py`(us-W/L 표와 뒤집힘), `mkjobs.py`.

## 3. 시험 방법

- 바탕 `v75` = 지금 `bots/v15`(서버 v80 + 끈 스위치들; `mkup.py`의 v75 입구). 거울 상대도 이것.
- 상대: RUSHT·CUTT·거울·SPIKER·SENTRY(`bots/arch/mk.py`), 충실 인형 clk68_hallands_A(자리 A)·clk69_hallands_B(자리 B) — v103 4절에서 충실도 확인(clk68: 바탕이 서버처럼 짐; clk69: v78 바탕이 서버처럼 짐, HB5가 들어간 지금 바탕은 이김).
- 짝 씨앗 1–3(가려내기) → 고른 팔 씨앗 4–6 → 고를 때 안 쓴 씨앗 7–12. 동시 판 2개(기계 부하 14–17).
- 잰 것(우리 쪽): r60·r100 연결 하베스터(`graphfeat.flow_graph`, trunk `lines.py`의 `conn`과 같음), 모은 Ti r100·r200·끝, 첫 하베스터 라운드. 리플레이는 읽고 바로 지움.
- 받아들임: 그 자리에서 RUSHT·CUTT·거울 새 패 0, 다른 지도 판까지 같음, 예외 0, 시간 초과 0, 두 lint 0.

## 4. 결과 (hallands, us-W/L, 씨앗 1–12; 평균)

판은 씨앗이 달라도 거의 같은 판이 된다(예: HA40x 대 RUSHT 12판 모두 Ti 350 / 750 / 910). 그래서 12판은 독립 표본 12개가 아니다. 결과 파일은 `experiments/2026-12-01-v111-centre-opening/res/`의 `res_screen.jsonl`·`res_fresh.jsonl`·`res_rerun.jsonl`·`res_spk.jsonl`(같은 판이 둘 이상이면 뒤 파일이 이김)이고, 표는 `summ111.py`로 만들었다.

### 4.1 자리 A — HA40x (받아들임)

| 상대 | W/n 바탕 → 팔 | r60 연결 | r100 연결 | Ti r100 | Ti r200 | Ti 끝 |
|---|---|---|---|---|---|---|
| RUSHT | 12/12 → 12/12 | 2 → 3 | 0 → 1 | 170 → 350 | 170 → 750 | 3,887 → 910 (팔은 r225에 상대 코어를 깸) |
| CUTT | 12/12 → 12/12 | 1.0 → 3.0 | 3.4 → 3.0 | 260 → 528 | 1,340 → 1,079 | 3,667 → 3,032 |
| 거울 | **0/12 → 5/12** | 3 → 0 | 0 → 1 | 130 → 240 | 346 → 623 | 573 → 3,558 |
| 충실 인형 clk68_hallands_A | **0/11 → 11/11** | 4 → 3 | 4 → 4 | 460 → 580 | **590 → 1,730** | 2,012 → 2,362 |
| SPIKER | **3/9 → 0/9** | 2 → 0 | 0 → 0 | 130 → 220 | 130 → 220 | 1,939 → 1,098 |
| SENTRY (씨앗 4–6) | 1/3 → 0/3 | 2 → 0 | 0 → 0 | 130 → 220 | 130 → 220 | 2,433 → 1,300 |

- 뒤집힘(같은 상대·자리·씨앗): 인형 L→W 11, 거울 L→W 5(씨앗 2·3·4·5·9), **SPIKER W→L 3(씨앗 4·10·11 — 바탕이 r976에 상대 코어를 깨는 같은 판, 씨앗 4는 다시 돌려도 L), SENTRY W→L 1(씨앗 4)**. RUSHT·CUTT·거울의 W→L 0.
- 켜졌나: 모든 HA40x 판에 `race hallands core r0 src=v111 89cd9dda …`, 세 빌더 모두 `race-drop … r41 end i=n/n`(순서를 끝까지 함, 첫 하베스터 r8). 거울·SPIKER에서도 r41 cap(적 빌더를 순서 안에서 못 봄).
- 노린 숫자: r60 연결이 RUSHT·CUTT에서 2·1 → 3·3(이긴 팀 hallands A r60 2–4 안). 인형 판에서 r200 모은 Ti가 590 → 1,730(서버 Clankers r200 1,410–1,480 위). 거울·SPIKER에서는 r60 연결 0 — HB5 걷는 포위·가시가 코어 곁 줄을 끊는다. 이것이 SPIKER 새 패의 길로 보인다(추론, 리플레이 해독 안 함).
- 왜 인형을 이기나(추론): 바탕은 인형 판에서 r100–r200에 모은 Ti가 460 → 590으로 멈춘다(서버의 우리 v78 판과 같은 꼴: r100 100–300 뒤 정체). 팔은 r40까지 하베스터 셋((5,9) r8, (5,13) r13, (9,9) r27; 순서의 넷째 (9,5) r43은 상한 뒤라 보통 놀이 몫)과 코어로 가는 줄 둘((2,9)→(2,3) 줄기, 그 줄기로 드는 (9,6)→(3,6) 줄)을 깔고, 인형 판에서는 그 줄이 r200까지 산다.

### 4.2 자리 B — HB60x (넣지 않음)

| 상대 | W/n 바탕 → 팔 | r60 연결 | r100 연결 | Ti r100 | Ti r200 |
|---|---|---|---|---|---|
| RUSHT | 12/12 → 12/12 | 2 → 1 | 2 → 1 | 330 → 350 | 1,190 → 900 |
| CUTT | 12/12 → 12/12 | 2 → 2 | 2 → 3 | 330 → 470 | 983 → 1,428 |
| 거울 | 12/12 → 12/12 | 2 → 2 | 2 → 3 | 330 → 480 | 1,000 → 1,412 |
| 충실 인형 clk69_hallands_B | 11/11 → 11/11 | 3 → 3 | 1 → 3 | 370 → 580 | 620 → 1,470 |
| SPIKER (씨앗 4–9) | 6/6 → 6/6 | 3 → 0 | 3 → 0 | 430 → 220 | 1,307 → 383 |
| SENTRY | 3/3 → 3/3 | 3 → 0 | 3 → 0 | 430 → 220 | 1,300 → 383 |

- 문턱은 넘는다(새 패 0). 그러나 노린 r60 연결은 어디서도 바탕보다 높지 않고(RUSHT 2 → 1, SPIKER·SENTRY 3 → 0), 승패가 바뀐 칸이 없다. 바탕(HB5 + 고리)은 이미 이 인형을 이긴다. 가시를 놓는 상대 앞에서 경제가 무너지는 것은 Clankers의 습격 빌더(서버 r48–55에 (23,25)·(24,24)·(22,26)·(24,26) 가시, 6ffd100a)와 같은 꼴이라 서버에서 해가 될 수 있다. 판정: 넣지 않음(이득 미증명, 해의 징후).
- 첫 시험의 교훈: `free` 빌더(보통 놀이)를 함께 낳은 HB60은 그 빌더가 (26,18)에 서서 b0을 막아 r60 연결 1이었다. 습격 빌더를 빼고(x) 나서야 순서가 끝까지 돈다.

### 4.3 버린 팔

| 팔 | 까닭 |
|---|---|
| HA60 / HA60x (자리 A, 상한 60) | RUSHT 씨앗 1 W→L(둘 다, 모은 Ti 1,020·1,230 대 상대 4,490·2,910). 순서가 r46까지 빌더를 묶어 둔다 |
| HB60 (free 빌더) | 위 4.2 |
| FA40x·FA40f·FB40x·FB40f (fano) | 씨앗 1에서 RUSHT·CUTT에 모두 짐(바탕 W 3/4 → 팔 0/8). fano 바탕은 로컬에서 이미 r60 연결 4–5 |
| HA30·HA40 (free 빌더) | 스모크 1판씩만(RUSHT W). free 빌더의 막힘 때문에 x 꼴로 옮김 |

### 4.4 다른 지도·자리가 같은가

- 코드 바꾸기 전 바탕(`race_sched.py` HEAD + v111 파일 없음)과 바꾼 바탕(빈 `SCHEDS_V111`): varanger A 거울, gotland B RUSHT, sognefjord A CUTT, heimaey A 거울 — 4판 모두 턴·Ti(r100/r200/끝)·연결 수까지 같음(`res_ident.jsonl`).
- 넣은 판(`SCHEDS_V111` hallands): 자리 B 항목은 v78 항목과 같음(`==` 확인). 마지막 폴더(`mkup.py`로 만든 지금 `bots/v15`)는 자리 A에서 HA40x와(RUSHT s1, CUTT s2), 자리 B에서 바탕과(RUSHT s1, 거울 s1), varanger A 거울 s1에서 바탕과 Ti·연결 수까지 같음(`res/res_final.jsonl`).
- 예외(Traceback) 0. 시간 초과: 씨앗 6–8을 돌린 동안(기계 부하 16–17, 다른 에이전트 판 10개) 바탕 10판·팔 9판에 1–3턴씩. 바탕에도 같은 만큼 나와 부하 탓으로 읽는다. SPIKER B 씨앗 6의 HB60x L(시간 초과 2)은 다시 돌리니 W.
- `tools/upload_lint.py`(마지막 폴더) 0 문제, `tools/params_lint.py` 0 위반.

## 5. 판정과 K5

- 받아들임: hallands 자리 A HA40x(`bots/v15/race_sched_v111.py`, `mk111.py --write HA40x`). 자리 B·fano·heimaey는 그대로.
- 남은 위험: SPIKER 3/9 → 0/9, SENTRY 1/3 → 0/3(문턱 밖 상대라 판정을 막지 않지만 가장 큰 해의 징후). 가시를 우리 줄 곁에 일찍 놓는 상대에게는 r40까지 줄을 넓게 깐 것이 그대로 표적이 된다. 사용자 말의 뒷부분("수급한 원으로 그냥 수비에 전념")은 이번에 짓지 않았다 — r41 뒤의 수비는 지금 보통 놀이(v88 지뢰 등)다.

| 노린 칸 | 서버 지금 | p(서버 6판 안에 우리 승 ≥ 1) | 근거 |
|---|---|---|---|
| hallands A 대 Clankers | v78 0-4(모두 r1000 Ti 패, 우리 r100 100–300 뒤 정체) | **0.35** | 충실 인형 0/11 → 11/11, r200 Ti 590 → 1,730. 깎는 것: 인형은 반응하지 않고 판이 씨앗마다 같음(사실상 1–2 표본), Clankers 습격 빌더의 가시는 SPIKER 꼴(여기서 W→L 3) |
| hallands A 대 O(1)·Merch(코어 패) | v28–61 대부분 패 | 0.1 | 거울 0/12 → 5/12뿐, 그 팀들의 충실 인형 없음 |
| hallands A 대 지금 이기는 상대 | – | p(서버 6판 안에 새 패 ≥ 1) 0.2 | SPIKER 3/9 → 0/9(한 판 꼴), SENTRY 1/3 → 0/3 |

## 6. heimaey·fano (이번에 넣지 않음)

- **fano**: 서버에서 가장 빠른 경제는 Clankers — 자리 B 8ee99da6 g5(r60 연결 5, r100 Ti 980; 하베스터 (14,7) r10, (11,5) r13, (7,14) r24, (8,1) r28, (4,10) r40), 자리 A 2f87da7b g3(r60 4, r100 850; (8,1) r10, (1,8) r16, (11,5) r28, (14,7) r50). 둘 다 b0이 r8부터 상대 코어 곁에 가시를 놓는 습격 빌더다. 팔 `FA40x/FB40x`(습격 빌더 뺌)·`FA40f/FB40f`(b0을 보통 놀이로)·`FA60x/FB60x`를 `mk111.py`에 만들어 두었다. fano는 지금 경주 지도가 아니므로 팔이 `race.sched "fano"`·`race.adopt`를 켜고, 바꾸지 않는 자리는 항목이 없어(순서 없음) 보통 놀이 그대로다. 씨앗 1에서 RUSHT·CUTT 두 자리 12판: 바탕 W 3/4, 팔 0/8(4.3절) → 버림. fano 바탕은 로컬에서 이미 r60 연결 4–5라, 서버에서 지는 까닭은 여는 수보다 그 뒤(상대 가시·습격)로 보인다(추론).
  - 주의: fano의 `choke.mines`·`land.mines`(v96 RGS, v86)는 빌더 0이 보통 놀이로 한다. 경주 순서 동안 빌더 0은 순서를 따르므로 이 지뢰·가시가 상한 뒤로 밀린다. `f` 팔(빌더 0 = 보통 놀이)이 이것을 지키려는 꼴이지만, hallands에서 본 것처럼 보통 놀이 빌더가 순서의 칸을 막을 수 있다.
- **heimaey**: 디스크에 있는 Clankers 자리 A 판(0ae3c9bb g5·5fae7dea g6·0534fa59 g6)은 r60 연결 1–2이고, 가장 빠른 판(c5cc7c50·de905b34·d2f9df9e, r60 4)은 리플레이가 없다(받아야 함). 지도가 점대칭이 아니다(`MAPN` None). 자리 A는 빌더 0의 이른 고리(v94 `land.ring`)에 승이 걸려 있어 순서를 얹으면 그 빌더가 바뀐다. 손대지 않음.

## 7. 재현

```
S=<scratch>/v111; E=experiments/2026-12-01-v111-centre-opening; PY=/home/user/florent-code-league/.venv/bin/python
R=<server replay cache>   # 89cd9dda-bce6-435a-89f9-4f6092312410_game_4.replay26 등
$PY -I experiments/2026-11-29-v61-race/extract_sched.py $R/89cd9dda-bce6-435a-89f9-4f6092312410_game_4.replay26 B $S/ext/89cd9dda_B.json
$PY -I experiments/2026-11-29-v37/mkup.py $S/up --src bots/v15 ; $PY -I bots/arch/mk.py $S/arch
#   (바탕 v75 = race_sched_v111.py를 빈 사전으로 둔 bots/v15; 팔은 그 위에 만듦)
$PY -I $E/mk111.py $S/ext $S/up/v75 $S/up HA40x HB60x
$PY -I $E/mkjobs.py screen2 > $E/jobs_screen2.txt          # 이어서 full:HA40x,HB60x:4-6, full:HA40x,HB60x:7-12(SPIKER·SENTRY 줄은 grep -v로 뺌), jobs_spk*.txt
$PY -I $E/run111.py $S $E/jobs_screen2.txt $S/res_screen.jsonl --par 2
$PY -I $E/summ111.py $S/res_*.jsonl
$PY -I $E/mk111.py $E/res --write HA40x                    # bots/v15/race_sched_v111.py ($E/res에 뽑은 순서 셋: 89cd9dda_B, fano 2f87da7b_A·8ee99da6g5_B)
```

## 8. 합친 뒤 확인

`claude/vibrant-noether-frsy52`를 합친 뒤(v106 hallands B `unspike.trunk` 등 다른 짓기 포함) 다시 만든 폴더: `upload_lint` 0, `params_lint` 0 위반. 자리 A RUSHT s1·clk68 s1·CUTT s2는 합치기 전 HA40x와 같은 판(Ti 350/750/910, 580/1,730/2,370, 530/660/2,680), 거울 s2 W(`res/res_merged.jsonl`, 거울 상대는 합치기 전 바탕).
