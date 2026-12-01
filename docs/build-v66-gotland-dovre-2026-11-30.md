# v66 짓기: gotland·dovre 접촉 경제 (2026-11-30) — 활성 봇 동작 변화 0

목표(메인 세션 지시): gotland Ti@1000 ≥ 40k(두 자리), dovre r200 연결 Ti ≥ 4와 승 늘리기. Clankers(gotland)·Merch(dovre) 승리 판을 해독해 접촉 뒤에도 경제가 사는 까닭을 옮긴다. 지도 전용 덮어쓰기, 벗어남·이어받기 포함. 올리지 않음.

## 결과 한 줄

**MAPCFG 변화 0, 활성 봇 동작 변화 0.** 시험한 덮어쓰기 14개 팔 중 gotland·dovre에서 기준(V65)을 넘는 것이 없어 하나도 켜지 않았다. 목표 숫자(gotland 40k, dovre r200 연결 4)는 어느 팔도 두 자리 모두 닿지 못했다. 들어간 코드는 모두 꺼진 스위치나 지금 MAPCFG에서 일어나지 않는 경로다(같은 판 14개가 V65와 한 자리까지 같은 수, 아래 "안전").

## 해독: 상위 팀이 접촉 뒤에도 경제를 지키는 꼴

도구 `experiments/2026-11-30-v66-gotland-dovre/analyze.py`(holdout 거름 `tools/replay/holdout.py`, 걸린 판 0), 결과 `decode_clankers_gotland.txt`(8판), `decode_merch_dovre.txt`(10판). 거리 d = 그 팀 코어에서 체비셰프.

**Clankers, gotland**(재현, 위 파일)
- 일꾼 4명(r0–3) → r200까지 4–5명, 끝까지 6명. r50 하베스터 11–13, r100 12–17, r150 이후 16–20을 유지.
- 하베스터는 d3–7의 Ti 17개(코어 곁 묶음)에 먼저, 그 뒤 d9–10(r108–248), d22(r212–362)만 더한다 = r150 무렵 확장을 멈춘다.
- 접촉: 적 가시가 r51–107에 d2–8에 선다. 죽은 하베스터는 **같은 칸에 7–15라운드 뒤 다시 짓는다**(474eafe6: r198 죽은 4개 → r207–225에 같은 칸; ef4abc4d: r731–905 죽음 → r811–942 같은 칸).
- 가시는 두 무리: 자기 코어 곁 d1–7(맞받이, r58–394)과 **적 코어 곁 d28–32(적 줄 끊기, r58부터 한 판에 10–25개)**. 지뢰·방벽은 거의 없다(0–6).
- 무접촉 판(상대 TF, 적 가시 2) 45,950 / 46,910. 접촉 판 28,200–41,590(5판). 즉 Clankers도 접촉하면 40k 아래가 흔하다.

**Merch, dovre**(재현)
- 일꾼 5명(r0–4). 두 판의 순서가 거의 같다(4231ff29·153bbfff 자리 A, 28458930·e6c78a13 자리 B).
  - 일꾼 0: r1·r3 발사대 둘로 자기를 미로 너머로 던져 r35–56에 적 코어 곁 하베스터 옆에 가시.
  - 일꾼 1–3: d2 Ti 둘(r8·r10), d12(r37–45), d8(r71–83), d12(r89–101). 자리 A는 r89에 6개.
  - 일꾼 4: r13–23 미로 목 세 칸에 지뢰, 그다음 적 쪽 줄 옆 가시(r64–121).
  - 자리 A 일꾼 2: r104–138 코어 둘레 d0–2에 지뢰 고리 17개.
- r200 하베스터 5–6(Ti@200 1,040–2,080). 끝 1,000라운드 무렵 하베스터를 매 라운드 부수고 다시 짓는다(펄스).

**우리 V65**(로컬 `res_base.jsonl`, `ana.py`)
- gotland 자리 B 자기대전: r75에 17(정석 그대로), r190–230 적 포위 가시(d3–8)에 9개를 잃고 r421–464에야 다시 짓는다. 그동안 재고 3,500–4,100이 논다. 로그 판(V3CLOG) 원인: 정석이 지은 하베스터의 광석은 보통 놀이 코어의 판에 없어(`race.adopt` 꺼짐) "give ore"가 r272·275 뒤 r383까지 없다. 일꾼은 8–9명(정석 4 + 보통 코어가 새로 낳은 4–5).
- dovre 자리 B: 하베스터 r5·r6(d2)·r65 다음 r206까지 없다. 자리 A는 r72·r90·r140–168.

## 시험한 덮어쓰기 (gotland·dovre, seed 1, 상대 V65·RUSHT·CUTT, 두 자리; 우리 Ti)

기준 V65(`res_base.jsonl`, seed 1·2 거의 같은 수):

| 지도 | 자리 | vs V65 | vs RUSHT | vs CUTT |
|---|---|---|---|---|
| gotland | A | 32,500 W | 24,080 W | 23,410 W |
| gotland | B | 24,550 L (s2 16,860) | 32,020 W | 31,880 W (s2 11,710 코어로 W) |
| dovre | A | 4,480 W(코어 r567) | 6,940 W | 1,370 W(코어 r244) |
| dovre | B | 1,590 L(코어) | 1,320 W(코어 r265) | 6,610 W |

gotland 팔(`arms.txt`, `res_g*.jsonl`, `res_k*.jsonl`, `res_n.jsonl`; A: V65/RUSHT/CUTT, B: 같음):

| 팔 | 덮어쓰기 | A | B | 6판 평균 |
|---|---|---|---|---|
| 기준 | — | 32.5 / 24.1 / 23.4 | 24.6 / 32.0 / 31.9 | 28.1k |
| g1 | regrow.cap 20 | 기준과 같은 수 6/6 | | 28.1k |
| g2 | + regrow.reopen 10, bots.n_max 7 | 22.9 / 25.7 / 27.1 | 20.6 / 33.8 / 21.4 | 25.3k |
| g3 | race.adopt (아래 고침 포함) | 19.2 / 28.8 / 12.1 | 31.2 / 22.9 / 17.2 | 21.9k |
| g4 | g3 + regrow.cap 20 | 19.2 / 28.9 / 12.1 | 31.2 / 22.9 / 17.2 | 21.9k |
| k3 | race.keep (아래) | 29.6 / 24.2 / 28.6 | 30.4 / 20.3 / 21.1 | 25.7k |
| n1 | bots.n_open 2, n_max 2 | 18.5 / 24.8 / 24.7 | 10.9 / 22.7 / 19.8 | 20.2k |
| n2 | n1 + race.keep | 25.8 / 19.3 / 27.6 | 13.8 / 12.6 / 9.5 | 18.1k |

dovre 팔(`res_d.jsonl`, `res_k*.jsonl`; Merch 순서 r140까지, 일꾼 0 뺌, `race.sched_hold 140`, `race.adopt`; r100/r200 연결 Ti):

| 팔 | 자리 A vs V65 / RUSHT / CUTT | 자리 B vs V65 / RUSHT / CUTT |
|---|---|---|
| 기준 | 4,480 W (4/5) / 6,940 W / 1,370 W | 1,590 L (2/2) / 1,320 W / 6,610 W (4/4) |
| d1 | 10,220 W (6/4) / 5,450 W / 5,000 L | 3,160 W(코어) (1/1) / 840 L(코어 r211) / 5,510 L |
| d2 (hold 없음) | 7,120 L (3/3) / 2,350 W / 6,370 W | 7,520 W / 1,250 L / 4,900 L |
| dk3 (자리 A만 순서 + race.keep) | 6,600 W (6/2) / 7,070 W (6/3) / 5,550 L (6/1) | (보통 놀이, 기준과 같음) |

- 자리 B의 Merch 순서(두 출처 모두)는 r100 연결 1이다: 순서대로 하베스터 4개를 r57까지 짓지만 줄이 r50–100에 끊긴다. 그래서 dk3은 자리 A에만 순서를 두었다.
- dk3 자리 A는 r100 연결 6(기준 4)으로 Merch의 r89 6개를 따라가지만 r200에 1–3으로 떨어진다(기준 vs V65 5). CUTT 상대로 새 손실(기준 W). **넣지 않음.**

### 왜 켜지 않았나 (판정)

- 판정 규칙(LOOP: 노린 숫자 + 새 손실 0)으로 보면 모든 팔이 노린 숫자에서 기준 이하이거나 새 손실이 있다. 로컬 승패는 자리와 상호작용이 정하는 일이 많아(같은 덮어쓰기가 한 판에서 +8k, 다른 판에서 −10k) 판 1개씩의 차는 약하다. 평균으로도 기준(28.1k)을 넘는 gotland 팔은 없다.
- `race.keep`의 다시 짓기는 켜졌지만(마크 `race-keep ... rebuild`, 6판에 1–13개) 양이 적고, 줄을 오가는 일꾼 곁에 적 가시가 더 선다(gotland B vs RUSHT: 상대 가시 r400 20 대 기준 8, 잃은 컨베이어 r300–400 45 대 0; 추론 — 가시가 일꾼을 먼저 친다, `docs/florent-docs.md:1121`).
- 일꾼 수 줄이기(n1)는 크게 나쁘다: 보통 일꾼이 맞받이·줄 다시 잇기를 한다.

## 넣은 코드 (모두 꺼짐 또는 지금 MAPCFG에서 안 지나는 길)

| 파일 | 내용 |
|---|---|
| `bots/v15/core_unit.py` `CoreUnit.adopt` | **`race.adopt` + `race.sched_hold` 겹침 고침.** 원인(코드로 확인): hold 동안 경주 일꾼은 제 수를 두며 보고를 보내지 않는다 → `liveness`가 `dead_after`(4P+6) 뒤 그 번호를 지움 → 코어가 같은 번호로 새 일꾼을 낳음 → r hold 뒤 경주 일꾼이 `Builder.adopt`로 같은 번호를 다시 가짐(한 번호에 일꾼 둘). 또 코어가 아직 수를 두는 일꾼 번호에 광석을 줘(`give`) `assign_timeout` 150 동안 묶는다. 고침: hold 라운드까지 그 일꾼을 산 것으로 두고(`last = hold + 2`), 그때까지 광석을 주지 않는다(`penalty = hold + 1`). hold 0이면 예전과 같다 |
| `bots/v15/race_sched.py` | `race.keep` 지킴이(`Keeper`): 정석이 끝난(다 함·접촉·hold) 경주 일꾼이 제가 선 칸들(고리 뺀 길)을 오가며 제가 지은 하베스터·컨베이어·스플리터가 없어지면 같은 칸·종류·방향으로 다시 짓는다(재고가 될 때, 한 라운드 하나). 막히면 6라운드 뒤 시야 안 길찾기로 돌아가고, 80라운드 내리 막히면 보통 놀이로 넘김(벗어남). 표시 `race-keep <지도> b<k> r<라운드> pieces=…`, `… rebuild <종류> x,y`, `… stop rebuilt=n`. 또 keep이 켜지면 보통 코어가 낳은 일꾼은(`S_NEWID`) 경주 번호를 가로채지 않음(전: gotland r70–101에 새 일꾼이 b2의 수를 처음부터 다시 둠, 마크 `race-drop gotland b2 r101 enemy i=0/326`) |
| `bots/v15/race_sched_v66.py` | 생성 파일(`make_v66.py`): Merch dovre 자리 A 순서 r140까지(4231ff29 g1, 일꾼 0 뺌). `race_sched.SCHEDS`에 합침(dovre는 v62 OPENS보다 앞섬). MAPCFG에 dovre `race.sched`가 없으므로 쓰이지 않음 |
| `bots/v15/params.py` | `race.keep`(SWITCH, False), 값 목록에 `race.keep` False/True, `race.sched_hold` 140 |
| `experiments/2026-11-30-v66-gotland-dovre/` | `analyze.py`(상위 팀 승리 판 해독, holdout 거름), `ana.py`(리플레이 한 판·한 팀), `make_v66.py`, `mkarm.py`(팔 = 봇 사본 + MAPCFG 한 줄), `run66.py`(v63 러너 + conn_ti를 정수 라운드로 읽음 — v63 `run_adopt.py`는 문자열 키로 읽어 conn이 늘 null이었다, 고치지 않고 사본에서만 고침; + r200 하베스터, race-keep 수), `summ.py`, `marks.py`, `showsched.py`, 결과 `res_*.jsonl`, 팔 `arms.txt`, 작업 `jobs_*.txt` |

## 안전

- 이 짓기의 판 120개(`res_*.jsonl`): 예외 0(V3 errors 0, Traceback 0), 시간 초과 0(tled 0). over10 1턴(n1 팔 gotland A vs RUSHT, 넣지 않은 팔) — 같은 판을 다시 돌리니 over10 0, Ti 같은 수(24,830 / 16,400, `res_rerun_over10.jsonl`) → 기계 잡음.
- 같은 수 확인(`res_identity.jsonl`, `jobs_identity.txt`): 지금 `bots/v15` 대 V65가 gotland·dovre 두 자리, hallands·aland(adopt 켠 지도) 두 자리, inari에서 V65 대 V65와 Ti·승자·턴이 한 자리까지 같다(32,500/24,550, 4,480/1,590, 1,820/500, 1,650/2,360, 75,260).
- `tools/upload_lint.py` 0 문제, `tools/params_lint.py` 위반 0.

## 다음에 볼 것 (가설)

- gotland 40k의 걸림은 r150–400 하베스터 14–16(Clankers 16–20)과 r100에 잘리는 먼 광석 순서(자리 B의 r108·209·238·362 하베스터)다. Clankers의 차이는 다시 짓기보다 **적 코어 곁 d28–32 가시 10–25개(적 포위꾼을 그쪽에서 묶음)**일 수 있다 — 미시험.
- dovre 자리 B는 순서를 따라 지어도 r50–100에 줄이 끊긴다. Merch의 일꾼 0(발사대로 던져 적 d2 하베스터를 r35–56에 끊음)을 옮기려면 발사대가 정석 일꾼을 던지는 op가 필요하다(미구현).
- 판정을 위해서는 seed를 늘려야 한다: 한 판짜리 차가 ±10k다.

명령: 레포 뿌리에서 `python3 -I experiments/2026-11-29-v37/mkup.py SCR/up/cur --src bots/v15`(기준은 고치기 전 판), `… SCR/up/new --src bots/v15`, `python3 -I experiments/2026-11-30-v66-gotland-dovre/mkarm.py SCR/up k3 new gotland '{"race.keep": true}'`, `python3 -I experiments/2026-11-30-v66-gotland-dovre/run66.py SCR/up SCR/rep JOBS 3`, 해독 `python3 -I experiments/2026-11-30-v66-gotland-dovre/analyze.py . gotland Clank SCR/dec 8`.
