# v32 서버 진 판 분해 (2026-11-29, 기계 일, 사실만)

표본: `ops/results.jsonl`의 `our_version==32` 23매치(래더 8 + 정찰표 15) = 161판 (`ops/intel.py`를 한 번 돌려 갱신). 읽을 수 있는 맵이고 따로 둔 판이 아닌 132판만 해독(`holdout.py`를 두 팀 id로 거침, 금지 맵 0). 나머지 29판(채점·판정 맵)은 승패만. 승 115 패 46 (해독 대상 99-33). 같은 시드의 판이 두 매치에서 되풀이된 쌍이 4개 있다(Juusto dovre 래더와 표 등, 봇이 결정적이라 같은 결과). 리플레이는 스크래치에만 있다. 활성 판·봇·표는 건드리지 않았다.

실행: `python3 -I measure.py` (rows.jsonl, 내려받기 포함) → `python3 -I detail.py` (loss_detail.json) → `python3 -I summarize.py > tables.md`. 정의는 `../2026-11-29-server-v31v32/README.md`와 같다(measure.py를 가져다 씀). 상대별 승패와 진 판 33개 목록은 `tables.md`.

## 진 판 33 (해독 대상): 승리 조건과 메커니즘
조건: core_destroyed 13, Ti 동점 가름(r1000) 19, harvesters 1. 이긴 판 99는 core_destroyed 79, Ti 20(그중 oresund 17).

**M1. 센티널 돌진으로 코어가 죽음: 13판(39%).** 적 센티널·거너가 우리 코어 가장자리에서 2-5칸에 지어져(적 첫 포탑이 코어 12칸 안에 선 때 r8-69, 한 판 r132), 첫 코어 피해 r16-279, 코어 죽음 r91-858(중앙 약 r210). 코어를 친 발사 100%가 센티널(거너 섞임 3판), 빌더 공격 0. 방어 대응: 우리 첫 포탑 r16-169(2판은 끝까지 0, 7판은 최종 Ti 400 이하라 살 돈이 없었다). 대응이 있던 Cookie SE senja(거너 8, 7 잃음), O(1) senja(9, 6 잃음), O(1) tjorn(10, 7 잃음)도 진 것은 센티널 수(판당 평균 약 4)를 못 눌렀기 때문. 상대 센티널 총 54 대비 우리 방어 거너 `max_gunners=2`.
- 상대: AlphaDuck 4, Coreflood 2, Chikibamboy 2, O(1) 2, Cookie SE, Lorem Ipsum, The Flotte 각 1.
- 이 묶음에서 r150 이어진 Ti 하베스터 우리/적 중앙 1/3, 4판은 0. 첫 끊김 중앙 r48(까닭 가시 3, 빌더 1).
- 코드: `bots/v15/defend.py:262`(`b.eco`이면 방어 안 함), `:265`(그 빌더가 적 포탑을 못 봤으면 안 함), `:296`+`params.py:820`(`max_gunners=2`, `ammo_reserve=24`: `params.py:817`; 거너 비용을 못 대면 방어 불가), `defend.py:114`(`core_sentinel`). 경제가 먼저 끊긴 판은 아래 M2와 같은 뿌리(첫 끊김 r16-81 가시).

**M2. Ti 경제가 서버에서 굶음, 동점 가름 패: 16판(48%).** Ti 우리 ≤ 적의 35%. 최종 Ti 중앙 우리 400 / 적 6560. r150·r500 이어진 하베스터 중앙 0 / 2 (16판 중 c150=0이 12판; 이긴 판은 99판 중 3). 하베스터는 지었다(r150까지 판당 중앙 3 지음). 첫 끊김은 판당 r64 중앙, 까닭 가시 11/빌더 1(나머지는 끊김 기록 없이 아예 안 이어짐). 우리 빌더 죽음 까닭: 적 가시 63, 지뢰 5, 적 포탑 3, 자멸/구덩이 6. 적 가시 판당 약 22(합 345 건물 종류 가시). 우리 포탑은 12판에서 끝까지 0. 우리 원정 가시 설치(원정꾼) 판당 중앙 6, 원정꾼 25명 중 11이 가시로 죽음(대부분 r300 이후, 지은 직후 즉사 0), 11 생존, 원정 가시가 죽인 적 건물 298(M2 합)이어도 적 Ti가 6배 많았다 = 원정이 적 경제를 못 꺾음.
- 상대: jazz 2 3, Coreflood 2, O(1) 2, The Flotte 2, kladde 2, Juusto 2(같은 시드 래더+표 중복), Sheeesh--- 1, Torsko 1, AlphaDuck 1.
- 코드: 하베스터 사슬 잇기·다시 잇기 `dec_line.py:1464`(`relink_respond`), `:1575`(`rebuild`), 적 가시 회피 `:1667`(`_live_enemy_spikes`), `world_threat.py`/`mapmem.py:357`(위험 칸), 원정 `spikes.py:161`(`raid`), `core_unit.py:486`(`raid_step`).

**M3. 경제 평형인데 근소 패: 3판(9%).** Coreflood oresund(Ti 25080 대 25100), Torsko senja(14250 대 18320, r500 이어진 7 대 9), Sheeesh--- dovre(480 대 670). 동점 가름의 잔차에 가깝다.

**M4. 기타 1판(3%).** Cookie SE dovre, 승리 조건 harvesters(양쪽 Ti 3600 동점, 가시 37 설치, 빌더 12 가시로 죽음).

## 상대 (v32 전체 161판, 승-패)
The Flotte 8-6, Coreflood 2-5, AlphaDuck 2-5, O(1) 3-4, kladde 10-4, Juusto 10-4, jazz 2 4-3, Sheeesh--- 4-3, Focalground 4-3, Cookie SE 5-2, Torsko 5-2, Big O 5-2, Chikibamboy 5-2, Lorem Ipsum 6-1, Askar City 14-0, DAO·StinkyBinky·5m·HTTP 418 각 7-0. 진 판의 첫째 원인: AlphaDuck·Coreflood는 M1, jazz·Sheeesh·kladde·Torsko는 M2.

## 한계
- 분류 기준은 `summarize.py`(코어 죽음/Ti 35%). M1을 "방어 늦음·없음"과 "방어 있음"으로 나눈 값은 10-3이지만 경계(우리 첫 포탑이 적 첫 포탑보다 30라운드 넘게 늦음, 또는 Ti 400 이하)가 임의다.
- 같은 시드·같은 상대가 래더와 표에 겹친 판이 4쌍.
- 봇 안의 DL 로그는 서버 리플레이에 없어 `def_*` 카운터(왜 방어하지 않았나)는 못 읽었다.
- oresund는 판마다 같은 Ti(25080) 평형이라 승패가 가름 잔차(상대 Ti)로 정해진다: v32는 oresund 15-1.
