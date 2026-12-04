# v16 CPU 최적화와 H3 (2026-12-04 20:4x–21:3x UTC)

사용자(2026-12-04 20:4x): "3번 빌드하되, 뭔가 최대한 라운드 손실 없이 하도록. 그리고 기존 코드를 효율적으로 개선하는게 제일 베스트긴해 … 주석이랑 전체 구조는 절대 건드리지 말고."

## 도구

| 파일 | 하는 일 |
|---|---|
| `perfwrap.py SRC DST` | 봇을 scratch로 베끼고 `main.Player.run`을 감싼다(레포 봇은 그대로). `PERF_OUT`에 유닛·라운드별 CPU(µs, `ct.get_cpu_time_elapsed()`), `PERF_DL=1`이면 결정 표시(log.dl), `PERF_PROF=<µs>`면 그보다 긴 턴만 cProfile로 모음 |
| `run_prof.py BOT OPP OUT [PROF_US] [-P n] [--maps a,b]` | 큰 지도(hallands, lofoten, dovre, aland, inari) × 두 자리, v75 상대 |
| `summ.py OUT [--top N]` | 종류별 턴 수, 평균, p50, p99, p999, 최대, 10 ms·7 ms 넘은 턴, 게임별 표, 느린 턴의 함수 순위 |
| `eqcheck.py NEW OLD` | 바꾼 탐색 함수(walk_dist_field, _walk, wallsite._bfs, ledger._upstream)를 무작위 판 300개에서 옛 판과 같은지(결과·순서) 대조하고 시간을 잰다 |
| `pair.py NEW_LOG HEAD_LOG` | 두 62판 기록을 게임 이름으로 짝지어 W-L, 뒤집힌 판, TLE·ERR |

## 1. 프로필 (HEAD 6c8dd76, feed_detour 고침 포함)

cProfile을 켠 8판(hallands, lofoten, dovre, aland × A/B, v75, seed 1, `--tle` 없음). 프로필을 켜면 함수 호출이 많은 코드는 약 2배 느려지므로 4 ms(프로필 시간)를 넘은 턴만 모았다: 빌더 1,788턴, 52.6 s.

| 함수 | 느린 턴에서의 몫(누적) | 메모 |
|---|---|---|
| standmine.s_standmine → threat_map | 21% (threat_map 10%) | threat_map은 빌더마다 THREAT_EVERY(5) 라운드에 한 번 다시 셈. 안에서 _wl_value → ledger._upstream |
| wallsite.s_wallsite | 17% | _wl_hard_ok 11%, 그 안의 feeds_into → feed_detour 10% |
| econ.s_econ | 14% | pick_ore, lay_chain, plan_chain |
| nav.walk_dist_field | 12% (자체 9.5%) | 칸마다 cd4 네 방향을 경계 검사하며 돎 |
| raid.s_raid | 11% | raid_reroute는 0.6%뿐(163회 0.32 s) |
| mem.nb4 / nb8 | 9% / 5.5% | 571k / 187k 호출, 매번 리스트를 새로 만듦 |
| nav._walk | 5.7% | |
| wallsite._bfs | 3.4% | |
| mem.spike_danger | 3.4% | 고치지 않음(아래) |

inari(44×24, seed 1, A/B, 8 ms 넘은 턴): **standmine.threat_map이 느린 턴의 51%**(131회 1.27 s, 한 번에 ~10 ms 프로필 시간). raid_reroute는 inari의 느린 턴에 나타나지 않았다.

### 멈춤(stall)의 구조 (추론, 코드로 확인)

threat_map, feed_detour의 기반 walk, expose_ctx의 walk field처럼 "계산을 마친 뒤 캐시에 넣는" 계산은 한도에서 잘리면 캐시에 들어가지 못한다. 다음 라운드에 처음부터 다시 하고 또 잘린다. 그래서 한 번 한도를 넘는 계산은 그 유닛을 매 라운드 묶는다(Erebus inari r108–r1000, 892라운드). 이것은 원인과 무관하게 막아야 하므로 H3를 먼저 넣었다.

## 2. 행동을 바꾸지 않는 최적화 (커밋 하나에 한 곳)

| 커밋 | 곳 | 방법 | 같음 확인 | 속도 |
|---|---|---|---|---|
| 02bcfa6 | mem.nb4 / nb8 | 판·자리 프레임(cd4, d8)마다 한 번 칸별 이웃 튜플 표를 만들어 공유(모듈 dict, 다 만든 뒤에만 넣음: 잘려도 반쪽 표가 남지 않음) | dovre·hallands A 전체 결정 표시가 HEAD와 같음(dovre 2,790줄 같은 집합, hallands 652줄 바이트 동일) | 호출당 리스트 만들기 → 표 읽기 |
| 92def4c | ledger._upstream | CD 순서 이웃 표 | eqcheck 0 불일치 | 1.6배 |
| 3aa5e00 | nav.walk_dist_field | mem.nb4 표로 돎(같은 순서) | eqcheck 0 불일치(dict 순서까지) | 1.5배 |
| 873c19c | nav._walk | mem.nb4 표 | eqcheck 0 불일치 | 1.5배 |
| e19176d | wallsite._bfs | mem.nb4 표 | eqcheck 0 불일치 | 1.3배 |
| 4534f5b | nav.chain_field | mem.nb4 표(같은 순서, 같은 card 번호) | dovre A·inari A 결정 표시 HEAD와 같음 | 따로 재지 않음(같은 꼴의 다른 고리는 1.3–1.5배) |
| 4649eb2 | nav.goal_field, nav.open_inlets | mem.nb4 표 | dovre A·inari A 결정 표시 HEAD와 같음 | 따로 재지 않음 |
| 1477eab | nav.seals | 우리 편 칸 표(core, 적 코어 추정)를 기억: 호출마다 지도 전체 × core_d2 2번을 없앰 | 순수 기하(core_d2는 순수 함수) | inari B 40 ms 턴의 원인(reaim → seals 10회) 제거 |

전체 경기 결정 표시 대조(H3 빼고: builder.py만 HEAD로 둔 판, seed 1, `--tle` 없음, v75): e19176d판은 dovre A·hallands A, a06c902판(seals 포함)은 dovre A·inari A, 4534f5b·4649eb2판(chain_field, goal_field, open_inlets 포함)은 dovre A·inari A에서 HEAD와 결정 표시가 **같은 집합**이었다(dovre 2,790줄, hallands 652줄, inari 431줄). 파일 안 줄 순서만 다를 때가 있는데 기록 버퍼 순서이고 라운드·유닛·내용은 같다. 경기 결과(승자, 양쪽 Ti)도 같았다.

반환값이 리스트에서 튜플로 바뀐 nb4/nb8: 모든 호출처(grep)가 순회·set()·update만 한다.

고치지 않은 것: mem.spike_danger의 집합 캐시. eturret이 한 턴 안에서 여러 곳(defense.py 705, 926, 1016, mem.py 438/442)에서 바뀌므로 정확히 같은 결과를 내는 싼 무효화 키가 없다. _wl_hard_ok의 검사 순서 바꾸기는 FEED.skip 표시가 달라지므로 하지 않았다. threat_map을 빌더 사이에 나누는 일은 빌더마다 Mem이 달라 같은 입력을 보장할 수 없어 하지 않았다.

## 3. H3: CPU 가드 (aed8eeb, builder.py 하나)

두 겹이다.

1. **단계 가드.** `turn`의 단계 고리(s_safety … s_explore)에서 단계마다 자기 CPU 비용을 잰다(`ct.get_cpu_time_elapsed()` 차이). 추정은 최근 `CPU_WIN`=8번 잰 값의 최대다. 지금 쓴 시간 + 추정 > `CPU_LIMIT_US`=9,000 µs(한도 10 ms, docs 874; 나머지는 s_idle·claim 몫)면 이번 라운드에는 건너뛰고 `CPU.skip <step> us=<elapsed> need=<est>`를 남긴다. 건너뛴 단계가 지난 라운드에 행동한 단계면 그 걸음(gwant의 목표)으로 `go()`하고 지난 claim을 그대로 쓴다(일을 이어감, 다른 빌더가 일을 뺏지 않음). 아니면 아래 단계들이 그대로 돈다(s_explore, s_idle까지). 2라운드 연속 건너뛴 단계는 다음 라운드에 추정과 무관하게 돈다. 그 단계 안에서 턴이 잘리면(`_cpu_in`이 남음) 그 추정을 10,000으로 두고, 연속으로 잘릴 때마다 강제 실행 간격을 2배로 늘린다(최대 64). 끝까지 돈 실행이 하나 나오면 간격은 2로 돌아온다.
2. **잘린 턴 밸브(CPU.cut).** 턴 시작에 `_cpu_turn`을 세우고 턴 끝에서 지운다(엔진이 `finally`를 막으므로 끝의 두 return 길에서 지움). 시작할 때 서 있으면 지난 턴이 잘린 것이다. 잘린 것이 온전한 턴이었으면 2, 4, 8, …, 64라운드 동안 짧은 턴만 한다: 감지·위험 지대 계산 뒤 s_safety → 지난 걸음(gwant)으로 한 걸음 → 없으면 s_idle, claim은 지난 값. 넓은 계산(report, prune, ore_hint, 모든 단계: feed_detour, cuts, raid reroute, wallsite 점수, ledger walk, standmine top-N)은 하지 않는다. 기간이 끝나고 온전한 턴이 한도 안에 끝나면 곧바로 정상이며, 또 잘리면 기간이 2배가 된다(고정 20라운드가 아님).

검증(로컬, inari seed 1, v75; `tlecheck.py`로 셈):

| 판 | `--tle` | 우리 TLE 턴 | 한 유닛 최대 | 한 유닛 최장 연속 | CPU.cut | CPU.skip | V16ERR |
|---|---|---|---|---|---|---|---|
| b_fb (HEAD + feed_detour 고침, 조정자) | 5 | — | 822 (370780532) | — | — | — | — |
| aed8eeb | 5 | 111 | 42 | **2** | 292 | 1,255 | 0 |
| aed8eeb | 3 | 92 | 30 | 2 | 220 | 436 | 0 |
| ec4a3f9 | 5 | 132 | 50 | 2 | 298 | 322 | 0 |
| ec4a3f9 | 10 | 2 | 1 | 1 | 4 | 17 | 0 |
| a06c902 | 5 | 71 | 23 | **1** | 166 | 279 | 0 |
| a06c902 | 10 | 2 | 1 | 1 | 4 | 10 | 0 |

표시로 보면 잘린 뒤 라운드에도 유닛이 움직인다(예: `--tle 3`의 906681840 (4,11)→(5,11)→(4,12)…).

조정(a06c902): 처음 62판(aed8eeb, 한도 9,000 µs, 창 8)에서 aland A의 첫 빌더가 r10–r14에 s_econ을 건너뛰었다(`us=1043 need=8211`: s_econ 첫 실행의 한 번뿐인 캐시 만들기 비용). 그 판은 r255에 코어를 잃었고 HEAD는 같은 판을 이겼다(11,390 대 9,700). 한도를 9,500 µs(10 ms에서 끝의 claim 몫만 남김)로, 창을 4로 줄였다. 1043 + 8211 = 9,254 < 9,500이라 이제 돈다. dovre B의 뒤집힘(같은 62판)은 CPU 표시가 하나도 없어 H3와 무관하다: hop.py가 CPU 시간(5,000 / 6,500 µs)으로 뛰기를 정하므로 빨라진 코드와 기계 부하가 갈림을 만든다.

## 4. 턴당 CPU, 전/후 (`--tle` 없음, 프로필 없음, v75, seed 1)

inari, aland, dovre × A/B 6판씩. `ct.get_cpu_time_elapsed()`를 턴 끝에서 읽음(로컬, 다른 실험과 기계를 나눠 씀 → 절대값보다 비교를 봄).

| 판 | 빌더 턴 | 평균 µs | p50 | p99 | p999 | 최대 | >10 ms | >7 ms | 코어 최대 |
|---|---|---|---|---|---|---|---|---|---|
| HEAD 6c8dd76 (`tm_base`) | 25,318 | 1,668 | 1,345 | 6,255 | 8,812 | 29,691 | 6 | 130 | 687 |
| 3aa5e00 (nb·H3·_upstream·walk_dist_field, `tm_new`) | 26,663 | 1,628 | 1,354 | 5,422 | 7,844 | 40,364 | 9 | 57 | 1,209 |
| 1477eab (+_walk·_bfs·seals, `tm_fin`) | 26,038 | 1,556 | 1,299 | **5,135** | **7,190** | **22,476** | **3** | **34** | 1,322 |

게임별 빌더 p99(HEAD → 1477eab): aland A 6,841 → 5,277, aland B 4,775 → 4,548, dovre A 5,175 → 4,214, dovre B 5,127 → 4,977, inari A 7,668 → 5,982, inari B 7,127 → 5,594.
코어 최대가 0.7 → 1.3 ms로 오른 것은 첫 nb4/nb8 표를 만드는 한 턴이다(게임·자리 프레임마다 한 번, 판 전체에서 공유).

3aa5e00의 inari B 40 ms 턴(빌더 82106500 r306)은 프로필로 econ.reaim → nav.seals 10회(호출마다 지도 전체 × core_d2 2번)였고 1477eab에서 표 하나로 바꿨다(그 판 최대 9.3 ms).

남은 큰 단일 턴(1477eab, inari A r87–r146, 15–22 ms): 프로필(15 ms 넘는 턴 10개)로 econ.plan_chain → nav.chain_field(호출당 ~19 ms 프로필 시간), expose_ctx의 walk_dist_field 두 개(50라운드마다), standmine.threat_map. 이것들은 한 번에 지도 전체를 도는 계산이라 정확히 같은 결과를 지키며 더 줄이려면 구조를 바꿔야 한다(이번에는 하지 않음). 잘리면 H3가 다음 턴을 지킨다.

## 5. 로컬 62판 (31지도 × 2자리, v75, `--tle 10`)

명령: `python3 -I experiments/2026-12-02-v16/run_set.py <bot> <out> <rr>/maps.txt "v75=<opp>/v75" -P 3`(-P 2 대신 3: 시간; 다른 실험과 같은 4코어 기계). 21:29 UTC 기준 **끝나지 않음**: 기록은 그때까지의 부분이다(계속 돌고 있고, 끝난 기록은 scratchpad `perf/set62f.log`, `perf/set62_head.log`).

| 판 | 끝난 판 | W-L | TLE | ERR(tb) |
|---|---|---|---|---|
| HEAD 6c8dd76 (`set62_head_6c8dd76.log`) | 48 | 24-24 | 0 | 0 |
| aed8eeb (H3 첫판, 한도 9,000, 창 8; 멈춤) (`set62_aed8eeb.log`) | 27 | 11-16 | 0 | 0 |
| a06c902 (H3 조정 + 최적화 1477eab까지) (`set62_a06c902.log`) | 25 | 12-13 | 0 | 0 |

짝 비교(`pair.py`, 같은 게임 이름):
- a06c902 대 HEAD, 25판: **12-13 대 12-13, 뒤집힌 판 0**.
- aed8eeb 대 HEAD, 27판: 11-16 대 13-14, 뒤집힘 2(aland A: H3의 s_econ 건너뛰기, 위 3절; dovre B: CPU 표시 없음, 시간 갈림).

4534f5b·4649eb2(chain_field, goal_field, open_inlets)는 62판에 들지 않았다. 결정 표시가 HEAD와 같으므로(2절) 결과도 같다고 본다(추론).

## 남은 것

- inari에서 한 턴 20–40 ms짜리 단일 턴이 남는다(가드는 한 단계가 처음부터 한도보다 큰 것을 막지 못함; 잘리면 밸브가 다음 턴을 지킨다).
- 서버는 로컬보다 느리다. H3의 추정은 서버에서 잰 값이라 그대로 맞지만, 빠른 로컬에서 본 줄어든 몫(p99 −18%)이 서버에서 같은 비율인지는 미확인.
- spike_danger, threat_map 공유, _wl_hard_ok 순서는 행동을 바꾸지 않고는 줄일 수 없어 하지 않았다(2절).
