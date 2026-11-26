# R1 스위치 정리의 짓기 (2026-11-26)

판정표는 `docs/cleanup-r1-2026-11-26.md`(메인 세션)이고 재료는 `docs/switch-inventory-2026-11-26.md`다. 이 문서는 그 판정을 코드에 옮긴 일의 기록이다. 판정은 다시 정하지 않았다. 서버 행동 없음(올림·활성·티켓 없음). 코드는 두 커밋이다: `375b861`(정리), `0bab963`(raid의 죽은 풀림 한 줄). 점검은 `0bab963`으로 다시 돌렸다. 명령과 출력은 `experiments/2026-11-26-build-r1clean/`에 있고 리플레이는 레포 밖 스크래치에 있다. 실패한 명령은 `EXIT n`을 찍는다(아래 한 건, 이 일과 무관).

## 1. 결과 한눈에

| 점검 | 결과 | 기록 |
|---|---|---|
| 같음, 격자 48짝(기준 = v20 나무 e24130f의 `id_v20`, 후보 = `id_base26`, `--tle 0`, `cpu.soft_us` 10^9) | **48/48 SAME**, 나쁜 실행 0, 시간 초과 0 | `identity.txt` |
| 서버 판 다시 두기(v20 holdn 창의 서버 판 35, 올림 꼴 폴더, `--tle 10`) | **35/35** 서버와 같음(첫 갈림 없음, 결과·라운드 같음), 시간 초과 0, V3ERR 0 | `runss_log.txt`, `runs/` |
| `params_lint` (owners 8) | 0건 (읽는 곳 없는 정리 대상 키 0) | `params_lint.txt` |
| `shadow_lint` | 0건 | `shadow_lint.txt` |
| `upload_lint` (새 올림 폴더) | 0건 | `upload_lint.txt` |
| `loop/tests` | 95개 통과 | `tests_loop.txt` |
| `ops/test_*.py` | `test_challenge` 29, `test_deep_queue` 8, `test_intel` 9 통과. **`test_process_losses`는 8개 가운데 1개 실패**(`test_holdout_games_are_not_read`: `skipped_holdout=3`을 기대하나 1) | `tests_ops.txt` |
| CPU, 격자 같은 부하로 나란히(전 163,877 유닛 턴) | p50 106 대 106, p99 497 대 490, p99.9 919 대 901, 최대 2686 대 2252 µs(기준 대 후보). 판별 p99의 후보 − 기준: 중앙 −5, 최소 −123, 최대 +84 µs | `cpu_grid.txt` |

- `test_process_losses`의 실패는 이 정리와 무관하다. 그 시험과 `ops/process_losses.py`는 `bots/`를 읽지 않는다(코드에서 `bots/v1`을 가리키는 주석 한 줄뿐). 실패는 검증 맵 셋을 센 도구(`1c4f74f` "verdict maps counted only")와 시험이 어긋난 것으로 읽힌다(추론, 이 일에서는 고치지 않음). 알림만 한다.
- 서버 판 35의 CPU: 판별 p99의 최대 802 µs, 유닛 턴 최대 4045 µs, 시간 초과 0(`runs/*.json`).
- 같음의 방법은 `experiments/2026-11-26-build-stateslot/identity.txt`와 같다: 기준 행은 그 폴더의 `rows_idref.jsonl`(v20 나무 e24130f, `id_v20.py` = SHIP3D+HOLDN+MARK, 리플레이는 스크래치 `replays_idref`)을 그대로 쓰고, 후보는 새 나무의 `id_base26.py` = BASE26+MARK(`mkbots.txt`: 나무 해시 `df67ac4a4666a796`)를 같은 러너 `rungames15.py`로 돌렸다. CPU 쌍은 시간 부하를 같게 하려고 기준과 후보를 나란히 다시 돌렸다(`rows_idref2`, `rows_idcand26b`; 그 쌍도 48/48 SAME, `identity_cpupair.txt`).
- 새 올림 폴더는 `mkup.py`로 만든다: 27개 파일, 해시 `2b00becd9bc6388d`(`mkup.txt`).

## 2. 새 기준 입구

- `entries.BASE26 = {}` (params 기본값이 v20의 설정이다). `bots/v15/main_base26.py` = `as_cfg(BASE26, MARK)`가 올림 입구다. 결정 기록(`MARK`)은 v20처럼 켠다.
- 이름 바꿈: `SHIP3D = BASE26`, `BASE20 = BASE26`(옛 이름이 입구 파일과 `RING20` 등에 쓰여 남김). `HOLDN`은 지움(굳어서).
- 기본값 판은 이제 v20의 설정과 같다. 그래서 `params.py` 머리글의 "값은 SHIP3의 것"을 고치고, 굳힌 네 값의 자리에 메모를 남겼다(2.1).

### 2.1 굳힌 넷 (기본 동작, 키가 없다)

| 스위치 | v20 값 | 지운 갈래와 위치(정리 전 `8f7c12e`의 줄) | 지금 코드 |
|---|---|---|---|
| `rng.seed` | `"spawn"` | `builder.py:50-56`의 `id` 갈래(`random.Random(unit id)`), `:56` `yield_tile` | `Builder.__init__`이 늘 맵 크기, 태어난 칸, 태어난 라운드로 씨를 만든다 |
| `rng.yield` | `"tile"` | `builder.py:524`의 `bot < ct.get_id()` 갈래와 주석 | `nxt < i`만 |
| `line.hold` | `"chain"` | `dec_line.py:71,90-91` (`hold`, `hold_chain` 슬롯과 `True`(C1) 길), `:442`, `:539`의 `hold_chain` 조건, `:249`, `:1532`, `:1570`, `:1719`의 `p.hold` 조건, `:100` `builder_on`의 `p.hold` | C1n의 길만. `_line_clear`가 늘 take와 hold의 조건이다 |
| `line.duel.in_vision` | `"clocked"` | `dec_line.py:62` `IN_VISION`, `:80,86,88` (`in_vision`, `in_clocked`, `duel` 슬롯), `:1139`의 `duel off`, `:1332-1336`, `:1341`의 `duel2` 변수와 `if duel2` 다섯 곳(`v10` 규칙의 갈래), `:1554`, `:1578`, `:1689-1691`의 `in_vision off`·`in_clocked` 조건, `:98-100` `builder_on` | 시야 안 결투가 늘 clocked 규칙(n_e = 1, 14라운드 시계, 한 가시당 한 번)이다 |

- `params.py`: 네 키의 `_p` 줄을 지우고 같은 자리에 "baked in" 메모 블록(왜, 출처, 상태 default)을 남겼다. `CFG_LAYOUT`에서 키를 뺐고(`rng`는 `ties`만, `line`은 `heal rebuild duel.out_vision duel.guard relay`), v14 결투 이름을 3개 키에 깔던 `ALIAS`, `DUEL_KEYS`, `duel_from_v14`와 `as_cfg`의 그 처리를 지웠다(`in_vision`이 없어 뜻이 없다, 쓰던 곳은 지운 입구 둘뿐).
- `line.duel.in_vision`은 "지금 기본값을 굳힘"이지 다른 값이 나쁘다는 판정이 아니다(판정표 1절). `params.py`의 메모에도 그렇게 적었다.

## 3. 뺀 열셋

값은 모두 v20에서 꺼져 있었다(`line.duel.in_vision`처럼 v20 값 그대로 남기는 일은 없다). 위치는 정리 전 `8f7c12e`의 줄이다.

| 스위치 | 지운 코드 |
|---|---|
| `chain.avoid` | `dec_claim.py`: `core_wants_reach`(:114), `core_report`(:137), `av_close`(:354), `av_gone`(:389), `av_exempt_check`(:410), `core_writes_newnum`(:218), `core_exempt_bits`(:223), `report_status`(:567), `builder_pre_sense`(:580), `builder_spikes_gone`(:586), `avoid_active`(:615), `avoid_close`(:625), `plan`의 `avoid_active` 두 곳과 `avoidable` 표시(:704, :749)와 reroute 블록, `pick_task`의 `av_fin`(:1170), `core_init`/`builder_init`의 `av_*`, `builder_read`의 exempt, `volt_allowed`의 `av_closed`. `builder.py`: `:831`의 `avoid replan`, `:316`의 `report_status`, `:1332`, `:1335`의 두 호출, `bclosed` 인자(`builder_read`). `core_unit.py`: `:270-278`(reach_on, spikes_gone → `av_gone`), `:401`의 `core_report`, `:771-776`(S_NEWNUM의 exempt 비트), `:797`, `:473`의 `av_closed`. `mapmem.py`: `reach_on`, `reach`, `reach_r`, `spikes_gone`, `live_spikes`(:335), `rebuild_reach`(:341), `:268`과 `:288`의 `reach_on`. `nav.py`: `chain_bfs`의 `avoid` 인자(:58). `comms.py`: `AV_EXPO_MAX`, `AV_LINK`, `AV_GONE`, `pack_exempt`, `unpack_exempt`(S_NEWNUM 8-20 비트는 비게 됨, 주석에 적음) |
| `chain.duel_pay` | `dec_claim.py`: `duel_pay_on`(:599), `duel_pay_wait`(:604), 슬롯과 `bind`. `dec_line.py`: `_duel_pay`의 대기 갈래(:144-155), `:1412`의 `duel_pay_on` 조건 |
| `turret.verify` | `defend.py`: `:275`의 분기와 `:385`부터 파일 끝(`_spikes_beside`, `_live_spikes_beside`, `_enemy_bot_on`, `_healers`, `answer_state`, `_choose`, `defend_v`, `beside_clock_out`; 316줄). `answer.py`: `cheb1`, `stand_tiles`, `second_score`와 쓰던 상수 임포트(`gun_clock`, `spike_clock`은 `turret.py`, `dec_line.py`가 써서 남김). `params.py`: 상수 `MAX_SPIKES`, `HEALERS_NO_GUN`, `D4` (읽는 곳 없어짐) |
| `gate.reserve` | `dec_strike.py`: `home_keep`의 `g_need` 갈래(:215), `reserve = pressed and (gate.reserve or r2)` → `r2`만(:364), 그 안의 `r2` 조건 |
| `salvo.reserve` | `dec_strike.py`: `claim_reserve_on`(:136), `funded`(:142), `gate_ti`(:152), `pay_ok`(:159), `spawn_held`(:219), `BUILDER_SCALE_TI`·`HARV_OUT` 임포트. `dec_claim.py`: `ore_ok`(:422), `assign_greedy`의 `rsv` 블록(:497). `core_unit.py`: `:586`의 `spawn_held`, `entr_dist`(:537, `ore_ok`만 부름). `params.py`: 상수 `BUILDER_SCALE_TI` |
| `salvo.first4` | `dec_strike.py`: `:449-475`(PLACE 갈래 둘)와 `all_in` 필드(:191) |
| `home.replace` | `core_unit.py`: `target_builders`의 `pin` 인자와 `p`(:567), `spawn`의 `rep_*`(:638), `control`의 `rep_cull20`(:739), `turn`의 `pin_now` 블록(:857)과 `dem`·`rep_streak` 통계 블록(:872-890), `rep_born`·`rep_streak` 필드. `world_home.py`: `pinned`(:185), `pin_now`(:130), `hits`의 `kadj`·`since`(:307, `pinned`만 읽음) |
| `spike.home_clear` | `spikes.py`: `home_clear`(:79). `turret.py`: `spike_turn`의 분기(:44)와 `cfg` 인자. `builder.py`: `:1397`의 분기, 상태 이름 `home_clear`, `hc`, `mine_forget`(:109, :1336. 이 블록만 쓴 것) |
| `spike.forward` | `spikes.py`: `forward`(:168). `builder.py`: `:1439`의 분기, 상태 이름 `forward`, `stats`의 `home_spikes`·`forward_spikes`. `spikes.py`의 임포트 `dec_strike`, `K_HARV` |
| `open.launcher`, `open.home_spikes`, `mines.lay_home`, `mines.lay_lane` | 읽는 모듈 없음. `params.py` 줄과 `CFG_LAYOUT`의 `open` 구역, `mines`의 두 키만 지움 |

- 쓰는 곳이 이 스위치뿐이던 조정 상수도 함께 지웠다: `spike.home_r`, `spike.reach`, `spike.reserve`, `spike.guard_rounds`, `spike.forward_min`, `spike.forward_per_builder`, `spike.forward_gap`, `spike.forward_nums`(그룹 `dec_spike_home`, `dec_spike_forward`). 같이 `CFG_LAYOUT`의 `spike`, `salvo`, `open` 구역을 뺐다. `params_lint`: 설정 139 → 114(굳힌 4 + 뺀 13 + 위의 조정 상수 8), 상수 26 → 22.
- 줄 수는 4절.

## 4. 줄 수 (`bots/v15/*.py`, `wc -l`, `linecounts.txt`)

전체 10,911 → 9,518(−1,393). 파일별 큰 변화: `defend.py` 693 → 377(−316), `dec_claim.py` 1,191 → 909(−282), `spikes.py` 400 → 231(−169), `params.py` 1,042 → 897(−145), `dec_strike.py` 709 → 628(−81), `core_unit.py` 893 → 832(−61), `dec_line.py` 1,787 → 1,744(−43), `builder.py` 1,532 → 1,501(−31), `mapmem.py` −30, `answer.py` −27, `world_home.py` −15, `comms.py` −14. 지운 입구 파일 17개(−180줄), 새 입구 `main_base26.py` +12.

## 5. 지운 파일 (판정표 4절)

`c_log_armC`, `c_log_base`, `c_log_duel_off`, `c_log_first`, `c_log_noduel2`, `c_report_armA`, `c_report_armC`, `c_report_base`, `c_report_first`, `c_report_ship3d`, `main_armA`, `main_armC`, `main_ship3d_r3shadow`, `main_ship3d_relay`, `main_ship3d_sentinel`, `ref_A`, `ref_C`의 `.py` 17개. 지운 스위치를 켜던 입구는 그 가운데 `c_log_duel_off`와 `c_log_noduel2`(`in_vision`의 `off`와 `v10`)뿐이었다. `entries.py`에서는 지운 스위치만 켜던 집합(`HOLD`, `HOLDN`, `FIRST4`, `REPLACE`, `AVOID`, `VERIFY`, `SALVO_RESERVE`, `NODUEL2`, `DUEL_CLEAN_OFF`)을 뺐다. 남긴 스위치를 켜는 집합(`RAID`, `KEEP`, `RECALL`, `CLOCK`, `CORNERS`, `HOLD2`, `RING`, `RISK`, `FOLD`, `RELAY`, `RELAY_SHADOW`, `SENTINEL`, `FIRSTONLY`, `CLAIM`/`ARMA`, `TIDEF2`/`ARMC`)은 남겼다(`ARMC`을 쓰던 입구는 지웠지만 켜는 스위치는 남아 있다). 남긴 입구: `main.py`, `c_report.py`, `c_log.py`, `diag_placebo.py`, `main_base.py`, `main_ship3d.py`, `main_ship3d_base20.py`, 올린 판의 입구 9개.

## 6. 같이 고친 어긋남 (판정표 5절, 목록 5절 8)

- `docs/verdict-arg9.md`의 B1 "넣음" 문장 세 곳(0절 표 B1 줄, 0절 아래 "다음 판은 SHIP3D + C1n + B1", 1절 "다음 판 SHIP3D + C1n + B1을 짓는다")에 정정 표시를 달았다: 뒤의 독립 검토 줄(77줄 "B1은 넣지 않음(다름)", W1, `docs/decisions.md:1283`)이 이긴다, B1은 v20에 없다.
- `params.py`: `chain.path`와 `strike.depart`의 상태를 `default`에서 `switch`로 고치고 "판정 보류"와 출처(`docs/verdict-arg8.md:19`, `docs/verdict-arg9b.md` 3절)를 달았다. `chain.ring`, `line.relay`, `defense.sentinel_first`, `strike.depart`의 입구 가리킴을 남은 입구로 고쳤다(`entries.RING20`/`main_ship3d_ring20.py` 등). 지운 스위치를 가리키던 주석(`gate.reserve2`, `claim.assign`, `strike.depart`, `MAX_HP`)을 고쳤다.
- 낡은 docstring: `main_ship3d_holdn.py`("not an upload entry until judged" → v20, `main_base26.py`와 같이 논다), `main_ship3d.py`, `main_ship3d_mark.py`, `main_ship3d_base20.py`, `main_ship3d_ring.py`, `main_ship3d_fold.py`, `main_ship3d_risk.py`, `main_ship3d_tasklog20.py`, `main.py`("v14 upload entry (arm A)" → `bots/v15`에서는 올린 적 없음), `main_base.py`, `c_report.py`, `entries.py` 머리글.
- 하지 않은 것: `docs/decisions.md` 2026-11-26 00:20 항목의 "미정 76, 진입 30"(75와 34)은 다음 `decisions.md` 항목에서 고치기로 한 것이라 건드리지 않았다.

## 7. 깨끗이 가르지 못했거나 일부러 남긴 곳

1. **`main_ship3d_hold.py`(v16 기록)**: 판정표는 입구 9개를 둔다고 했으나 `line.hold = True`(C1) 길을 지웠으므로 이 입구는 만들 수 없다. 파일을 남기되 본문을 기록 설명 한 줄과 `raise ImportError(...)`로 바꿨다(조용히 다른 봇이 되는 것보다 낫다고 봄). v16의 나무는 git 기록에 있다.
2. **올린 입구의 뜻이 바뀜**: `SHIP3D = BASE26`이 되었으므로 `main_ship3d_mark.py`(v15, v19), `main_ship3d_ring.py`(v17, v21), `main_ship3d_fold.py`(v22), `main_ship3d_risk.py`(v18)는 올렸을 때(`line.hold` 끔)와 달리 `line.hold = chain`이 켜진 채 논다. 이 입구들은 기록용이고 올린 바이트는 `ops/our_versions.json`과 git 기록이 가린다. 각 파일 docstring에 적었다. `main_ship3d_holdn.py`, `main_ship3d_base20.py`는 v20의 설정이라 같게 논다.
3. **`main_base.py`(`SHIP`)**: v13의 SHIP3은 `rng.seed = id`, `line.hold` 끔이었다. 굳힌 뒤 이 입구는 BASE26에서 `MARK`만 뺀 것으로 논다(v13을 되살리지 않는다). `loop/selfplay_filter.py`의 사용 예(`--base main_base.py`)는 그대로 돌지만 기준이 바뀐다.
4. **`line.hold`의 `_line_clear` 기록 줄**: `hold_sense`의 `b.logon` 블록이 take 때 `_line_clear`를 한 번 더 불러 `ld hold take` 줄에 적는다. 결정에는 쓰이지 않고 `debug.log`에서만 닿으므로 남겼다(주석만 고침).
5. **`comms`의 `R_ESPIKE`**: 빌더가 가시를 볼 때 `R_ESPIKE`를 보낸다(`builder.py:1243`). `chain.avoid`가 이 보고를 읽던 갈래(`core_report`)는 지웠고 보내는 쪽은 `chain.avoid`와 무관하게 그대로다(상태 비트 0). 코어는 이 보고를 읽지 않던 것과 같다.
6. **`raid.dry`와 `chain.avoid`가 얽힌 한 줄**: `core_unit.raid_step`이 "닫힌 광석이 다시 열림"(`stats["av_reopened"]`, `chain.avoid`만 쓰던 통계)으로 `raid_block`을 풀었다. v20에서는 그 통계가 늘 0이라 풀림이 닿은 적이 없으므로(`raid.dry`는 v20에서 꺼져 있어 `raid_step`이 처음부터 돌지 않는다) 풀림과 `raid_block_at`을 지웠다(`0bab963`). `raid.dry`를 켜는 판에서는 행동이 같다(풀리지 않음).
7. **`MapMem.tur_seen`, `c3.age`**: `chain.avoid`가 같이 쓰던 것이지만 `c3.narrow`(`rebuild_blocked`)와 `Builder.turn`의 `blocked_age`가 읽어 남겼다. `S_NEWNUM`의 8-20 비트는 비었다(레이아웃 주석에 적음).
8. **로그 이름**: 결정 기록의 `("line.duel", "in_vision.clocked")` 이름과 색(`DL_COLOURS`)은 그대로다(리플레이 읽는 도구가 이름으로 읽는다). 이름에 `in_vision`이 남지만 키는 없다.
9. **`gate.reserve2`와 `gate.reserve`**: 출발 때 집에 남기는 갈래는 `gate.reserve or gate.reserve2`로 켜졌고, `gate.reserve`를 뺀 뒤에는 `gate.reserve2`(기본 켬, 상태 default)만 켠다. 그 갈래 안에서 `reserve2`가 늘 참이므로 `hs.alerted`로 가던 옛 길만 지웠다. `hs.alerted` 필드는 `world_home.holders`가 읽어 남겼다.

## 8. 점검 목록

| 파일 | 내용 |
|---|---|
| `run.sh`, `mkbots.txt` | 격자 나무와 러너(후보 `id_base26`, CPU 쌍 `idref2`/`idcand26b`) |
| `rows_idcand26.jsonl`, `run_idcand26.log`, `identity.txt` | 같음 48짝 |
| `rows_idref2.jsonl`, `rows_idcand26b.jsonl`, `identity_cpupair.txt`, `cpu_grid.py`, `cpu_grid.txt` | CPU 쌍 |
| `mkup.py`, `mkup.txt`, `runss.py`, `runss_log.txt`, `runs/` | 올림 꼴 폴더와 서버 판 35 다시 두기 |
| `params_lint.txt`, `shadow_lint.txt`, `upload_lint.txt`, `tests_loop.txt`, `tests_ops.txt`, `linecounts.txt` | 린트, 시험, 줄 수 |
