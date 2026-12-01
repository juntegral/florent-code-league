# v85 짓기: R* 새는 곳 막기와 위협 크기별 R* (2026-12-01)

출발: `docs/alext-decision-study-2026-12-01.md` 7.1(1위)·7.3(3위), `docs/build-v80-tjorn-2026-11-30.md` "v81 다시 잡기".
실험 폴더 `experiments/2026-12-01-v85-rstar/`(`run85.py` 판 돌리기, `summ85.py` 같은 시드 짝 표).

## 1. Ti를 쓰는 곳과 R*를 지키나 (전 = V75 활성, v85 = `lam.hold_all`)

`grep -n "ct\.build_\|spawn_builder\|ct\.heal\|ct\.fire" bots/v15/*.py`로 센 곳 전부(포탑 쏘기·지뢰 터뜨리기는 탄약이라 Ti가 아님).

| 지출 | 곳 | 위협의 답인가 | 전(V75) | v85 `lam.hold_all` |
|---|---|---|---|---|
| 과제 짓기: 하베스터·컨베이어·장벽 | `builder.do_task` | 경제(λ를 정하는 쪽) | **지킴**(`world_econ.b_reserve`) | 지킴(`lam.size`면 크기를 위협으로) |
| 빌더 다시 뽑기 | `core_unit.spawn` | 최소 위 | **지킴**(코어 위협 비트의 R*만) | + 가시 등급 R*(빌더 2명 이상일 때, `respawn`) |
| 습격 빌더 뽑기 | `core_unit.spawn(raid=…)` | 아님 | 안 지킴 | 지킴(`raid_spawn`; V75에서는 안 쓰임) |
| 습격 가시 | `spikes.raid`, `spikes._raid_off` | 아님 | 안 지킴 | 지킴(`raid`) |
| 습격 가시 치유(1 Ti) | `spikes.raid` | 아님 | 안 지킴 | 지킴(`raid_heal`) |
| 포위 가시·치유 | `spikes._siege_off`, `spikes._siege_heal` | 아님 | 안 지킴 | 지킴(`siege`, `siege_heal`) |
| 지나가며 가시(raid.pass) | `spikes.passing` | 아님 | 안 지킴 | 지킴(`passing`) |
| 끝내기 보초(strike.finish·tl.plan) | `spikes._finish_step` | 아님 | 안 지킴 | 지킴(`finish`) |
| 진격 보초 | `dec_strike.turn` | 아님 | 안 지킴 | 지킴(`strike`) |
| 던지기 습격: 뽑기·발사대·가시 | `throwraid` | 아님 | 안 지킴(`throw.keep`만) | 지킴(`throw_spawn`, `throw_lau`, `throw_spike`) |
| 발사대(ferry·snatch) | `lau.ferry_step`, `lau.snatch_step` | 아님 | 안 지킴(발사대+하베스터+reserve_ti) | 지킴(`ferry_lau`, `snatch_lau`) |
| 덮개 지뢰 | `dec_claim.mine_lay`, `dec_line.cover_respond` | 아님 | 안 지킴(λ 문 "cover") | 지킴(`cover_mine`) |
| 고리 장벽 | `dec_claim.ring_early` | 아님 | 안 지킴 | 지킴(`ring_barrier`) |
| 적 줄 공격(2 Ti) | `builder.sweep` | 아님 | 안 지킴 | 지킴(`sweep`) |
| unspike 가시 | `unspike.step` | 코어 근처(zone·ld, rush_r2 안)는 답, 일 막는 먼 가시(job)는 아님 | 안 지킴(`unspike.reserve`만) | 먼 것만 지킴(`unspike`) |
| unspike 치유 | `unspike.step` | 세운 가시 지키기 | 안 지킴 | 그대로 |
| 맞보초·러시 가시·포수·지킴 보초 | `defend.rush`, `defend.defend`, `defend.watch` | **답** | 안 지킴 | 그대로 |
| 반-발사대 보초 | `antilau.step` | **답** | 안 지킴 | 그대로 |
| 끊긴 줄 다시 잇기 | `dec_line` rebuild·_act_step·ring | **답** | 안 지킴 | 그대로 |
| 줄 결투 가시·치유 | `dec_line.duel` | **답**(줄을 막는 가시) | 안 지킴 | 그대로 |
| 정석 나무 맞가시·치유 | `race_tree._duel` | **답** | 안 지킴 | 그대로 |
| 코어 치유 | `builder.emergency`·`heal_adjacent`, `dec_line.hold`·`builder_respond` | **답** | λ 문 "heal" | 그대로 |
| 정석 뽑기·하베스터 | `race_sched.turn`, `core_unit.sched_spawn` | 정석(r≤70 근처) | 안 지킴 | 그대로 |
| 지도 지뢰(land.mines, choke.mines) | `landmine.step`, `choke.step` | 지도 정석 수비 | 안 지킴 | 그대로 |
| 펄스·동점 하베스터 | `builder.pulse`, `builder.tiebreak` | 경제 | λ 문 "pulse" | 그대로 |
| 끝 하베스터 덤프 | `enddump` | r900 뒤 | R*는 r990부터 0 | 그대로 |

결론(셈): 전에는 R*를 지키는 곳이 둘(과제 짓기, 보통 다시 뽑기)뿐이고, 답이 아닌 지출 16곳이 R*를 보지 않았다. 과제 짓기 중 R*에 걸리는 것은 사실상 하베스터·줄이다.

**결론: 활성 봇의 동작 변화 1개 — `lam.size`를 tjorn에서만 켬(`MAPCFG["tjorn"]`, V75 그대로).** `lam.hold_all`은 지었지만 CUTT를 잃어 꺼 둔다. 새 입구(`V76`, `main_v76.py`)는 만들지 않았다(지도 하나라 MAPCFG가 더 단순).

## 2. 지은 것 (스위치 둘, 기본값 꺼짐)

| 스위치 | 내용 | 표시 |
|---|---|---|
| `lam.hold_all` (True 또는 종류 묶음) | 위협이 보이는 동안 1절의 "아님" 지출은 `재고 − 값 ≥ R*`일 때만 쓴다(`world_econ.hold`). 빌더는 자기 위협 등급의 R*, 코어는 `LamState`의 R*, 다른 유닛은 S_CTRL 위협 비트(가시 2개). 다시 뽑기는 빌더 2명 이상일 때만 막음. | `rstar-hold <kind> b<k> r<R> ti=.. R*=.. c=<등급>`(종류마다 10라운드에 한 번) |
| `lam.size` (spk_n, r2_on, r2_off, off_spike, off_core) | 위협 등급(`world_econ.b_threat_cls`): 2 = 코어를 칠 수 있는 것(코어 위협 비트, rush_seen 고정, 기억 속 코어 r² 64 안 적 보초·포수, 본 뒤 100라운드) → 가시 2개, 1 = 적 가시만(가시는 코어를 못 침, R-SPK-02) → 가시 spk_n개, 0 = 없음. 켜기 r² 64, 켠 동안 유지 r² 100, 마지막 가시 뒤 40라운드에 끔(켜고 끄는 문턱이 다름). `b_reserve`에서 `defense.bank`의 "포탑 하나면 가시 2개"를 대신한다. | `rstar-cls b<k> r<R> c=<전>-><후> R*=..` |

V75 값: `(1, 64, 100, 40, 100)`. 둘 다 끈 상태의 코드는 활성 판과 같은 판을 둔다(끈 상태에서 바뀌는 계산 없음; 맞춤 판 6쌍에서 승자·라운드·Ti 같음).

## 3. 시험 (같은 시드 짝, `--tle 10`)

- 상대: 거울(활성 v64 = git `70a351b`의 V75, 해시 `6a688e961afa9922`), RUSHT, CUTT, 인형(v81 tjorn A 셋 + 게이트릿 인형: tjorn·heimaey·hallands·senja·andoya·varanger·oresund).
- 핵심 칸 tjorn 자리 A: 시드 1–6(CUTT·RUSHT·거울·clankers_tjorn_A·o1_tjorn_A), 나머지 시드 1–2.
- `lam.size`만 켠 판은 빌더 등급이 바뀌지 않으면(`rstar-cls` 없음) 기준과 같은 판이라 놓고 기준을 따로 돌리지 않았다(`merge85.py`). 실측 확인: 그런 판 9쌍 중 7쌍 같음, andoya B 거울 2쌍은 달랐다(`cpu.hard_us` 시간 의존 걷기 탓으로 봄, 추론). 그래서 거울 칸 결론은 실제 기준 판(시드 3–8)으로만 냈다.

### 3.1 `lam.hold_all` — 버림 (tjorn A 대 CUTT, 시드 6쌍)

| 판 | 승 | 끝 Ti(평균) | 막힌 표시 |
|---|---|---|---|
| 기준(V75) | 6/6 | 4,170 | — |
| hold 전부 + size | **0/6** | 883 | passing 14, respawn 62, snatch_lau 12, unspike 6, raid 2 |
| hold 전부 | 3/6 | 2,217 | cover_mine 15, passing 15, snatch_lau 12, unspike 12 |
| hold − 습격 가시 − 다시 뽑기 | 5/6 | 3,797 | cover_mine 10, unspike 14 |
| size만 | **6/6** | **7,193** | — |

- 원인(해독, 시드 1): 기준은 지나가며·습격 가시로 r100–150에 CUTT 컨베이어를 30 → 14로 끊는다(우리 가시 4 → 7–10). hold를 켜면 그 가시가 R*에 막혀 CUTT가 컨베이어 28–34를 지키고 r450까지 보초 4개를 세워 r388부터 코어를 친다.
- AlexT 7.1의 전제 "답이 아닌 지출은 예약 아래 값"이 tjorn·CUTT에서 서지 않는다: 줄을 끊는 습격 가시는 R*보다 값이 크다. 습격을 빼도 5/6이라 남는 종류(덮개 지뢰·unspike)도 이득이 없다.
- 문제였던 tjorn 인형(Coreflood·Clankers v61)의 굶주림은 v84 정석 나무가 이미 풀었다: 기준이 r200 Ti 170·325, 끝 2,940·2,725로 이긴다. hold는 여기서 켜지지 않거나(Coreflood, 등급 바뀜 0) 끝 Ti를 줄였다(Clankers 2,725 → 1,615–1,875).

### 3.2 `lam.size` — 모든 지도 전/후 (178쌍, `summ_v76s.md`)

| 칸 (등급이 바뀐 칸만) | 시드 | 승 전 → 후 | r200 Ti 전 → 후 | 끝 Ti 전 → 후 |
|---|---|---|---|---|
| tjorn A CUTT | 6 | 6 → 6 | 380 → 380 | **4,170 → 7,193** |
| tjorn A clankers_tjorn_A | 6 | **5 → 6** | 40 → 0 | 2,775 → 2,922 |
| tjorn A o1_tjorn_A | 6 | 6 → 6 | 317 → 317 | 3,405 → 2,408 |
| tjorn A RUSHT | 6 | 0 → 0 | 0 → 0 | 0 → 0 |
| tjorn A 거울 | 6 | 5 → 5 | 1,700 → 1,700 | 같음 |
| tjorn A clankers61·coreflood61 | 2 | 2 → 2 | 같음 | 같음 |
| tjorn B 거울·tf_tjorn_B | 2 | 같음 | 같음 | 같음 |
| hallands A CUTT | 2 | 2 → 2 | 1,470 → 1,330 | 4,120 → 8,375 |
| hallands B CUTT·merch·RUSHT | 2 | 같음 | +90–220 | +200–1,150 |
| **hallands B 거울** | 6(시드 3–8) | **6 → 0** | 1,090 → 790 | 2,090 → 2,413 |
| **andoya B 거울** | 6(시드 3–8) | **2 → 0** | 1,717 → 1,733 | 10,303 → 7,872 |
| andoya A·B 인형 5칸 | 2 | 같음(모두 승) | −205 – +445 | −4,180 – +1,140 |
| heimaey A·B (RUSHT·CUTT·인형·거울) | 2 | 같음 | 같음 – +145 | 같음 – +180 |

- 합: 등급이 바뀐 판 58/168. 전체 승 153 → 152, L→W 1(tjorn clankers), W→L 2(시드 1–2의 hallands B·andoya B 거울) → 시드를 6으로 늘려 확인하니 두 거울 칸은 진짜 손해.
- 그래서 tjorn에만 켠다. tjorn에서는 새 패배 0(CUTT·RUSHT·거울·인형 전부), CUTT 끝 Ti +3,000, Clankers 인형 1승 더. r200 Ti는 늘지 않았다(차이는 r250 뒤).

### 3.3 켜졌나 (스위치 작동 확인)

- tjorn A 대 CUTT: 매 판 `r76 c=0->2`(CUTT 포수 → 코어 위협 비트), `r164 c=0->1`(가시만), `r183 c=2->0`, `r250 c=1->0`. 가시만 남은 r164–250에 R*가 가시 2개 → 1개로 줄고, r183 뒤 기준은 `defense.bank`의 100라운드 꼬리로 R*를 계속 남기는 데 새 판은 40라운드 뒤 끔. 맞게 켜짐.
- 잘못 켜짐의 표지(위협 없는 판의 등급 바뀜): 등급이 바뀐 판은 모두 적 가시·포탑이 코어 r² 64 안에 선 판이었다(표시 좌표로 확인한 것은 tjorn CUTT 1판, 나머지는 미확인).
- `rstar-hold`는 `lam.hold_all`을 끈 지금 찍히지 않는다.

### 3.4 안전

- 최종 코드(`MAPCFG` tjorn, 폴더 해시 `cb7f96c0dd153f20`) 13판: tjorn A CUTT 2승(7,180·7,200), 거울 1승 1패(전과 같음), RUSHT 패(전과 같음), tjorn B RUSHT·CUTT 승, clankers_tjorn_A 2승, coreflood61 승, hallands B 거울 2승(꺼진 지도: 바뀌지 않음), heimaey A RUSHT 승. Traceback 0, 시간 초과 0.
- 짓는 중 모든 판(약 330판) Traceback 0. 시간 초과 1턴: `tjorn_A_s5_v76s_cutt` 한 판 — 같은 판을 다시 돌리니 0(기계 지연, `docs/build-v65-cpu-2026-11-29.md`와 같은 꼴, 추론).
- `tools/upload_lint.py` 0 문제, `tools/params_lint.py` 위반 0.

## 4. 남은 것 (추론)

- tjorn 인형의 r200 Ti는 이번 변화로 늘지 않았다. 굶주림은 v84 나무가 고쳤고, R*는 그 뒤 r250 이후의 재고 흐름에만 걸린다.
- hold의 쓸모는 "습격의 값이 R*보다 작을 때"뿐이다. 습격 가시의 값을 λ 표에 넣어(끊는 적 줄 수 × 남은 라운드) 비교하는 쪽이 다음 후보다. 종류 묶음으로 켤 수 있게 남겼다(`lam.hold_all` 튜플).
- hallands B·andoya B 거울에서 size가 지는 원인은 해독하지 않았다(시간).

## 5. 명령

```
python3 -I experiments/2026-11-29-v37/mkup.py $S/up --src bots/v15        # v75, v76s, v76h, v76n, v76r, rusht, cutt
python3 -I experiments/2026-11-29-v37/mkup.py $S/base 70a351b              # 기준 v75(활성 해시)
python3 -I experiments/2026-11-30-gauntlet/run.py $S/base v75 $S/g --base v75 --no-bot [--pupdir experiments/2026-11-30-v81-tjorn/puppets | --maps ...]
PAR=4 python3 -I experiments/2026-12-01-v85-rstar/run85.py $S/up $S/rep JOBS > res.jsonl
python3 -I experiments/2026-12-01-v85-rstar/merge85.py OUT v76s v75base res*.jsonl; python3 -I experiments/2026-12-01-v85-rstar/summ85.py OUT v76s v75base
```

결과 파일: `res1_v76full.jsonl`(hold+size, 멈춤), `res2_variants.jsonl`(변형 넷), `res4_v76s.jsonl`·`res5_base.jsonl`(size 전체), `res6_mirror.jsonl`(거울 시드 3–8), `res7_final.jsonl`(최종), `summ_v76s.md`(짝 표).
