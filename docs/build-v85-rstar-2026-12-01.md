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

## 2. 지은 것 (스위치 둘, 기본값 꺼짐)

(결과 뒤 채움)
