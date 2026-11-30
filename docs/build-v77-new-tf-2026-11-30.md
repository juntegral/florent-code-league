# v77 짓기: 새 TF(11-29 22:58 UTC 이후) 상대 경주 지도·gotland·heimaey (2026-11-30)

올리지 않음. 활성 입구 그대로(`main_v75.py`, V75 + MAPCFG); 바뀐 것은 MAPCFG·`race_sched_data.py`·스위치 둘. `mkup.py --src bots/v15`의 v75 폴더 hash `ca062f99a61cf8d3`(전: v57 `5f961543971a0761`).

## 결과 한 줄

**동작 변화 4개: gotland TF 새 순서(두 자리), heimaey 자리 A 지뢰, inari·oresund TF 새 순서 + `race.die_now`.** 새 TF 인형 24판(12칸 × 시드 2): V75 10승 → **22승**. 확정 승으로 바뀐 칸: gotland A·B(45,550 대 44,810 / 44,530), heimaey A(r135 코어 파괴; 전 r152 패). inari A·B·oresund A·B는 확정 패(모은 Ti −10 / 재고 −5)에서 **세 기준 모두 같음 = 동전**(서버 TF 수치 기준, 아래 3절). hallands B는 못 고침(여전히 패). varanger·heimaey B·hallands A는 전부터 이김(그대로). 예외·Traceback·시간 초과 0.

## 1. 새 TF 판 해독 (`newtf_games.py`, `mkpup_new.py`, `extract_all.py`)

- 고른 판: `ops/scoreboard_rows.jsonl`의 TF 판 중 `match_info`의 `completedAt` ≥ 2026-11-29T22:58(값은 출력하지 않음), holdout 거름(`tools/replay/holdout.py`; 걸린 판 0). 6개 지도 35판(우리 v49–v54).
- 인형: (지도, 우리 자리)마다 가장 새 판을 인형 관문의 `mkpup.script`로 대본화 → `experiments/2026-11-30-v77-newtf/puppets/tf_<지도>_<자리>.json.gz`(12칸, 80 KB). 관문 `run.py`에 `--pupdir`와 결과 줄의 재고(`st_*`)·살아 있는 하베스터(`hv_*`)를 더함.

| 지도 자리 | 서버(새 TF) | 우리 모은 Ti / 재고 / 하베스터 | TF | 진 까닭 |
|---|---|---|---|---|
| inari A·B | 패 titanium_collected | 75,260 / 73,048 / 50 | 75,270 / 73,197 / 50 | TF가 r100 근처 한 덩이 먼저(r107부터 차 −10 고정, 그 뒤 둘 다 라운드당 80 상한) |
| oresund A·B | 패 titanium_stored | 25,330 / 226 / 8 | 25,330 / 231 / 8 | TF 일꾼 0이 마지막 짓기 라운드(r13)에 자폭, 우리 사본은 한 라운드 더 삶 → 뒤의 모든 값 +20% 축척 |
| varanger A·B | 패 harvesters | 64,430 / 438 / 24 | 64,430 / 310 / 25 | v55 `end.dump`가 이미 고침(로컬 26 대 25) |
| gotland A | 패 Ti | 40,650 / 8,181 / 28 | 44,810 / 193 / 17 | 우리 줄이 포화(라운드당 42.5, 펄스 334번이 0을 더함), 재고 22k를 r600에 쌓아 둠. TF는 하베스터 17 + 펄스(라운드당 48.4) |
| gotland B | 패 Ti | 41,020 / 25,675 / 28 | 44,540 / 266 / 17 | 같음 |
| heimaey A | 패 r152 | 코어 | | TF 일꾼 2·4가 (10,3)–(10,4)–(9,4)–(8,4)를 r26–31에 지나 (8,6) 센티넬 r47, (7,9) r61 |
| hallands B | 패 r217 | 코어 | | TF 일꾼 2가 x=26을 따라 내려와 (25,19) r44–68, (26,20)–(26,24) r69–73, 센티넬 (24,24) r85 |
| heimaey B, hallands A | 이김 | | | — |

인형 충실도(V75 대 새 인형, 서버와 견줌): inari 모은 Ti 75,270 = 서버(재고는 72,517 대 서버 73,197로 다름), gotland A·B 44,810 / 44,530 = 서버, heimaey A r152 = 서버, varanger = 서버, oresund 인형은 24,980(서버 25,330; 관문 README의 알려진 결함) — oresund 판정은 인형이 아니라 서버 수치와 우리 로컬 수치로 한다.

## 2. 넣은 것

| 곳 | 내용 | 켜졌나(표시·확인) |
|---|---|---|
| `params.py` `race.die_now`(스위치, 기본 False) · `race_sched.py` | 경주 일꾼이 제 순서를 끝낸 그 턴에 죽는 라운드가 왔으면 그 턴에 자폭(전: 다음 턴). TF 모방 | oresund TF 순서 재생: 재고 225 → **231 = 서버 TF** |
| `params.py` `end.sched_blk`(스위치, 기본 False) · `enddump.py` | 경주 모드에서 끝 쏟기 판이 두 자리 순서의 막는 건물(장벽·가시·포탑·하베스터)을 미리 벽으로 셈 | gotland: r900 계획이 장벽에 막혀 (7,0)에서 멈추던 것이 "닿는 광석 없음"으로 바뀜(봉인 안 광석은 모두 순서가 씀) — 결과에는 영향 없음, 헛걸음만 없앰 |
| `race_sched_data.py` inari·oresund | 새 TF의 두 자리 순서(`extract_all.py` → v61 `make_data.py`, `apply_v77.py`) | `race inari/oresund` 표시, 모은 Ti 75,270 / 25,330 |
| `race_sched_data.py` gotland | TF 자리 B 순서(44,810; 자리 A 순서는 44,540이라 버림), 자리 A는 점대칭(지도 36×36 점대칭 확인), 놀던 일꾼 1·2·4–7과 봉인꾼 3은 마지막 수 다음 라운드에 죽음(TF는 r140–651까지 살려 둠: 그동안의 모든 값 +20%씩), r400 뒤 펄스 구간을 예산 펄스 `("q", r0, 998, x, y, 50)` 하나로(`mkgot.py`) | 로컬 대 새 TF 인형 45,550, 재고 185, 하베스터 17 |
| `mapcfg.py` gotland | `{"race.sched": "gotland", "race.sched_fallback": "end", "race.sched_hold": 100, "race.die_now": True, "end.sched_blk": True}` — v71 자리 A 봉인(land.mines)을 대신함(TF 순서에 제 봉인이 있음) | |
| `mapcfg.py` heimaey | 자리 A(코어 (3,5)) `land.mines` (10,4) (9,4) (10,3) (8,4) (8,6) (8,7), 일꾼 1 | 지뢰 r13–26에 놓이고 r26 (10,3)·r30 (10,4)에서 TF 일꾼 2·4가 죽음(인형 판 리플레이 `mine` 사건) |
| `mapcfg.py` inari·oresund | `race.die_now: True` | |

## 3. 지도·자리별 전 → 후 (로컬 `--tle 10`, 시드 1–2 같은 수)

| 지도 자리 | 상대 | V75(v57) | v77 |
|---|---|---|---|
| gotland A | 새 TF 인형 | 패 40,650 / 44,810 | **승 45,550 / 44,810** (2/2) |
| gotland B | 새 TF 인형 | 패 40,920–41,020 / 44,530 | **승 45,550 / 44,530** (2/2) |
| heimaey A | 새 TF 인형 | 패 r152 | **승 r135 코어 파괴** (2/2) |
| inari A·B | 새 TF 인형 | 패 75,260 / 75,270 | 75,270 / 75,270, 하베스터 50 / 50, 재고 73,197 / 인형 72,517 → 로컬은 승(재고). **서버 TF 재고 73,197 = 우리 → 서버에서는 동전**(추론: 같은 수열이면 같은 수) |
| oresund A·B | 새 TF 인형 | 승(인형 결함 24,980) | 25,330 / 231. **서버 TF 25,330 / 231 / 8 = 우리 → 동전**(전: 재고 226으로 확정 패) |
| varanger A·B | 새 TF 인형 | 승 하베스터 26 / 25 | 같음 |
| heimaey B, hallands A | 새 TF 인형 | 승 | 같음 |
| hallands B | 새 TF 인형 | 패 r506(서버 r217) | 같음(못 고침, 4절) |

**지킴(그 지도의 다른 상대):**
- 옛 인형(관문 `puppets/`, 6개 지도 20칸 × 시드 2): V75 30/40 → **37/40**, 새로 진 판 0. 뒤집힌 것: clankers_gotland_B s1, tf_gotland_B(옛 대본) 2, tf_heimaey_A 2, tf_oresund_A 2(재고 231 > 226).
- V75 거울·RUSHT·CUTT(inari, oresund, gotland, heimaey, varanger, hallands × 두 자리 × 시드 1–2, 60판 짝): V75 53/60 → **59/60**, 새로 진 판 0. 뒤집힘: heimaey A 거울 2(r257–258 우리가 코어 파괴), inari A 거울 2(75,270 대 75,260), oresund A 거울 2(재고). gotland: 거울 4/4(전 2/4), RUSHT 4/4, CUTT 4/4. varanger·hallands는 같은 판(바뀐 것 없음).
- 다른 9개 지도: 바뀐 코드는 모두 스위치(기본 꺼짐)와 그 6개 지도의 MAPCFG·순서 자료뿐이라 같은 판(구조상; 이번에 따로 돌리지 않음).
- 안전: 위 모든 판 우리 Traceback 0, 시간 초과(tled) 0, 인형 오류 0. 검사 `tools/upload_lint.py` 0 문제, `tools/params_lint.py` 0 위반.

## 4. 해 본 것과 안 된 것

- **inari·oresund를 넘기(동전 → 승):** `opt2.py`(TF 순서에서 시작, 목적 (모은 Ti, 재고) 사전식, 변이: 컨베이어·스플리터 하나 빼기, 꼬리 1–3라운드 앞·뒤, 펄스 끝 ±1, 죽음 1–3라운드 앞, 소환 ±1–10). oresund 자리 (3,9) 323개·29개, inari 자리 (2,11) 521개·34개 변이 — 하나도 (75,270, 73,197) / (25,330, 231)를 넘지 못함. inari는 r107부터 두 팀 모두 라운드당 80(코어 옆 8칸 상한)이고 빈 광석 0, 너비 6 구덩이(던지기 한계 2)라 상대 하베스터도 못 건드림; 센티넬 사거리(r² 32)로 가장 가까운 TF 하베스터(x=25)까지 dx 7. oresund는 펄스 값 36 = floor(20 × 1.84)라 축척을 0.05 내려야 1 Ti씩 아끼는데 지울 수 있는 건물이 없음(v74 문서와 같음). 둘 다 **동전에서 멈춤**.
- **gotland 펄스 전체를 예산 펄스로:** r104부터 하나로 접으면 36,890(keep 0)·44,380(keep 100) — 초반 짓기가 굶음. r200부터 44,940–44,950, **r400부터 45,100–45,110**; 봉인꾼 3도 죽이면 45,550(넣은 것).
- **gotland 되돌림 방식:** `fallback "enemy"`(hold 0 / 1000)과 `"end"` + hold 1000은 RUSHT 자리 A에 0/2(34,020–34,050 대 36,670, 또는 r514 코어). `"end"` + hold 100은 2/2(RUSHT 판에서는 봉인꾼이 끝난 r399에 팀 전체가 보통 놀이로 돌아감, 39,630 / 36,820 대 36,670; 시드 2는 +150로 얇음). 다만 그 꼴 그대로면 새 TF 상대에서도 r399에 펄스꾼까지 돌아가 42,650으로 짐 → 봉인꾼 3을 r400에 죽여 펄스꾼만 남김: TF 상대 45,550, RUSHT 판은 같음(RUSHT를 보고 돌아감).
- **hallands 자리 B 앞당긴 지뢰(못 넣음):** TF 일꾼 2의 길 (26,21) (25,20) (26,22) (26,23)을 v57 목록 앞에 둔 셋(`mkvars.py` hB1–hB3)은 새·옛 인형 셋(tf, clankers, merch hallands_B)을 6/6씩 이겼으나, RUSHT·CUTT·거울 9판에서 V57 4/9 대비 0/9, 1/9, 3/9로 더 짐 → 규칙대로 버림. v57 목록 그대로 새 TF 인형에 r506 패(서버 r217에서 늦춤).
- heimaey 자리 A 일꾼 0·2·3(hA0, hA2, hA3): 인형 판에서 hA3은 이기나 clankers 인형 1판·RUSHT 1판을 짐, hA0·hA2는 TF 인형에 짐 → 일꾼 1(hA1).

## 5. 명령 (레포 뿌리에서; S = 스크래치)

```
E=experiments/2026-11-30-v77-newtf; G=experiments/2026-11-30-gauntlet
python3 -I $E/newtf_games.py                                     # 새 TF 판 목록(시각은 내부에서만 씀)
python3 -I $E/mkpup_new.py                                       # 새 TF 인형 12칸 + 서버 끝 수치
python3 -I $E/extract_all.py $S/x inari:A inari:B oresund:A oresund:B gotland:A gotland:B
python3 -I $E/mkgot.py $S/x/gotland_A_tf_data.py $S/got          # gotland 변형(plain, q, d1, d2, d3q400_50 …)
python3 -I $E/apply_v77.py $S/x/inari_A_tf_data.py $S/x/inari_B_tf_data.py $S/x/oresund_A_tf_data.py $S/x/oresund_B_tf_data.py $S/got/got_d3q400_50.py
python3 -I experiments/2026-11-29-v37/mkup.py $S/fin --src bots/v15
python3 -I $G/run.py $S/fin v75 $S/gF --base v75 --pupdir $E/puppets --seeds 1 2      # res_newtf_fin.jsonl (전: res_newtf_v75.jsonl)
python3 -I $G/run.py $S/fin v75 $S/gO --base v75 --maps inari oresund gotland heimaey varanger hallands --seeds 1 2   # res_oldpup_*.jsonl
PAR=2 python3 -I experiments/2026-11-30-v74-enddump/rungames.py $S $S/gj/repF JOBS > res_safety_fin.jsonl            # 거울·RUSHT·CUTT
python3 -I $E/flips.py $E/res_safety_v75.jsonl $E/res_safety_fin.jsonl --us-base cur/v75 --us-new fin/v75
python3 -I $E/opt2.py MAP BASE SCR OUT.json DATA.py ... [--only spawn death] [--later]   # 순서 오르기(opt_*.log)
python3 -I $E/mkvars.py SRC UPDIR hA1 hB1 ...                    # 해 본 MAPCFG 변형
```

결과 파일: `res_newtf_{v75,fin}.jsonl`, `res_oldpup_{v75,fin}.jsonl`, `res_safety_{v75,fin}.jsonl`, `res_race_safety.jsonl`, `res_gotland_{vars,safety}.jsonl`, `res_heimaey_{vars,safety}.jsonl`, `res_hallandsB_vars.jsonl`(hallands B의 RUSHT·CUTT·거울 36판은 화면 출력만, 위 4절 수). 리플레이는 스크래치에만.

## 6. 남은 일 (제안)

- inari·oresund는 서버에서 동전이다. 넘으려면 r0–107 구간의 다른 짓기 순서(두 변이 이상 묶음 탐색)가 필요 — 이번 단일 변이 탐색으로는 없음.
- hallands B: RUSHT·CUTT를 잃지 않는 TF 일꾼 2 길목 대응(지뢰 일꾼의 일을 줄이지 않는 시점·일꾼)이 남음.
- gotland 새 순서는 TF·Clankers·Fable·O(1) 인형과 합성 상대만 거쳤다. 서버 첫 판에서 `race gotland` 표시와 `race-drop`(되돌림) 라운드, r1000 모은 Ti를 본다.
