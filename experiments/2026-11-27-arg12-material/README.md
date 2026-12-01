# 논증 12 서버 판 자료 (묶음 3 "공격 가시", PKG3 = v28)

2026-11-27. 기계 일(Sonnet), **사실과 수만** 적는다. 적중·빗나감·넣음의 판정은 하지 않았다(메인 세션 몫). `bots/`, 서버, 티켓, 활성 판은 건드리지 않았다. 규칙은 `docs/selection-argument-12.md` §7, §12, §13, §14(뒤 절이 앞 절을 이김)다. 문서는 한국어, 식별자·명령은 영어. 실패한 명령(`EXIT n`) 0건. 명령 줄은 각 `*_log.txt`·`*.md` 맨 위와 스크립트 머리말에 있다.

## 0. 표본과 방법

- **표본**: 티켓 열 장(`ops/challenges.jsonl`의 `our_version_at_send` 28, `expect_path` = `docs/selection-argument-12.md`, 2026-11-27 18:46–19:09 UTC) × 읽을 수 있는 맵 일곱(senja, oresund, fano, dovre, hallands, tjorn, heimaey) = **70판**(지시문의 64는 옛 값으로 읽음, 방법 1). 고정 다섯(EMPEROR Tung, Pantheon, Torsko, Cookie SE, Erebus: 같은 PIN)과 다른 다섯(Merch Trader, TF, O(1), The Flotte Experience, AlphaDuck: 최신 제출)이다. 판은 모두 서버에서 끝났고 리플레이를 받았다(`dl28_log.txt`: 70판, 실패 0, 따로 둔 판 0, 금지 맵 0).
- **금지·따로 둔 판**: 채점 맵 다섯과 판정 맵 셋(lofoten, samso, inari)은 열지도 돌리지도 해독하지도 않았다. `common28.py`가 맵을 단정하고(`SEEN_FORBID`), 두 팀 id로 `tools/replay/holdout.py`와 `graphfeat.refuse_holdout`를 거친다(따로 둔 판 0). `ops/cache/match_info`의 내용은 출력하지 않았다(mapSeed는 프로그램 안에서만 읽음). 이 폴더를 위해 티켓 열 장의 `match info`만 받았다(리플레이를 해독하는 `collect`는 쓰지 않음). 리플레이는 레포 밖 스크래치(`$FLORENT_SCRATCH` = `/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent`, 그 옆 `arg12mat/`)에 있다.
- **올림 폴더**: `mkup28.py`(= `experiments/2026-11-27-build-pkg3/mkup.py` 사본)로 코드 9c3b0b9에서 다시 만들었다: **pkg3 `3cb0dfb6a75c2a8e`**(28파일, 올린 것과 같은 해시), off `68b5bbd540bdd7cb`, 로그 사본 pkg3log `b381ea44d9b8594f`, noc1log `77fbbcda6ba0e007`(C1 끔), noc2log `ef889e57e9dfa96d`(C2 끔), baselog `bfe57b769d33b4e2`, c3log `563da8e5354d166d`(base26 + C3)(`mkup28_log.txt`). 작업 트리의 `bots/`는 쓰지 않았다.
- **같은 인형 앞**: 서버 판의 상대 기록 인형(record)에 서버 자리와 mapSeed, `--tle 10`. 반사실 쌍은 두 팔 기록 판의 서버 판과의 첫 갈림 가운데 이른 쪽 − 1부터 둘 다 react 인형이다(`PUPPET_REACT_FROM`).
- **도구**(새 폴더, 낡은 폴더는 안 고침): `common28.py`, `dl28.py`, `mkup28.py`, `run28.py`(70판 다시 두기: 올림 사본 동일성, 로그 사본, C1·C2 반사실 쌍), `lib28.py`, `ident28.py`, `fired28.py`, `cf28.py`+`cfsum28.py`, `c3n28.py`, `c3a28.py`(select/run/analyze), `lausum28.py`, `react28.py`, `lever28.py`, `readme28.py`. 아래 표는 그 로그(`*_log.txt`)와 `*.md`·`*.json`의 값이다.

## 1. 동일성 (항목 1)

올림 폴더 pkg3를 서버 자리·mapSeed·상대 기록 인형으로 다시 돌려 서버 리플레이와 견줬다(`run28.py`, `run28_log.txt`, `runs/*.json`; 판별 표는 `ident28_log.txt`).

server games (tickets with our_version_at_send 28): 70; runs recorded 70; refused as held out 0; on a forbidden map 0; run errors 0
| group | games | pkg3 first divergence none (1st run) | reruns needed | pkg3 first divergence none (final) | result and rounds same | pkg3log = server | pkg3log = pkg3 | timed-out turns | V3ERR lines | per-game p99 us median | p99 max | single turn max us |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pinned five | 35 | 35 | 0 | 35 | 35 | 35 | 35 | 0 | 0 | 505 | 853 | 3889 |
| other five | 35 | 35 | 0 | 35 | 35 | 35 | 35 | 0 | 0 | 572 | 973 | 2630 |
| all ten | 70 | 70 | 0 | 70 | 70 | 70 | 70 | 0 | 0 | 558.5 | 973 | 3889 |
| EMPEROR Tung | 7 | 7 | 0 | 7 | 7 | 7 | 7 | 0 | 0 | 589 | 853 | 1841 |
| Pantheon | 7 | 7 | 0 | 7 | 7 | 7 | 7 | 0 | 0 | 522 | 720 | 1796 |
| Torsko | 7 | 7 | 0 | 7 | 7 | 7 | 7 | 0 | 0 | 603 | 647 | 1530 |
| Cookie SE | 7 | 7 | 0 | 7 | 7 | 7 | 7 | 0 | 0 | 505 | 676 | 3889 |
| Erebus | 7 | 7 | 0 | 7 | 7 | 7 | 7 | 0 | 0 | 412 | 692 | 1777 |
| Merch Trader | 7 | 7 | 0 | 7 | 7 | 7 | 7 | 0 | 0 | 626 | 841 | 2630 |
| TF | 7 | 7 | 0 | 7 | 7 | 7 | 7 | 0 | 0 | 582 | 700 | 1659 |
| O(1) | 7 | 7 | 0 | 7 | 7 | 7 | 7 | 0 | 0 | 545 | 700 | 1767 |
| The Flotte Experience | 7 | 7 | 0 | 7 | 7 | 7 | 7 | 0 | 0 | 572 | 895 | 1822 |
| AlphaDuck | 7 | 7 | 0 | 7 | 7 | 7 | 7 | 0 | 0 | 560 | 973 | 1633 |

games with any divergence: 0

따로 둔 판·금지 맵: 다시 두기 전에 맵 단정과 `Holdout.why`(두 팀 id)로 걸렀고 걸린 판은 0, 해독 전에 거부된 판은 0이다. 서버 판 70판의 해독은 모두 읽을 수 있는 맵 일곱에서다.

## 2. 맞게 켜졌나 (항목 2)

한 판 수: 비-oresund 판(상대마다 6판, 고정 다섯 30판, 다른 다섯 30판, 합 60판). 띠(12.8, n = 30): C1 `raid name`이 있는 판 ≥ 21, C2 `pass spike`(≤ r300)가 있는 판 ≥ 19, C3 `lau avoid`·`stepoff`·`stand_drop` 가운데 하나가 있는 판 ≥ 5. 띠는 고정 다섯에만 쓰고, 다른 다섯은 서술이다(방법 3).


### pinned five: 35 games, 30 non-oresund

| opponent | non-oresund games | C1 `raid name` (any round) | C1 name <= r150 | C1 raid spike <= r150 | C2 `pass spike` <= r300 | C2 pass spike <= r150 | C3 avoid/stepoff/stand_drop | C3 `lau known` games |
|---|---|---|---|---|---|---|---|---|
| total | 30 | 30 | 30 | 23 | 18 | 12 | 14 | 15 |
| EMPEROR Tung | 6 | 6 | 6 | 4 | 4 | 2 | 2 | 2 |
| Pantheon | 6 | 6 | 6 | 3 | 2 | 2 | 3 | 3 |
| Torsko | 6 | 6 | 6 | 5 | 4 | 4 | 3 | 4 |
| Cookie SE | 6 | 6 | 6 | 6 | 4 | 3 | 0 | 0 |
| Erebus | 6 | 6 | 6 | 5 | 4 | 1 | 6 | 6 |

### other five: 35 games, 30 non-oresund

| opponent | non-oresund games | C1 `raid name` (any round) | C1 name <= r150 | C1 raid spike <= r150 | C2 `pass spike` <= r300 | C2 pass spike <= r150 | C3 avoid/stepoff/stand_drop | C3 `lau known` games |
|---|---|---|---|---|---|---|---|---|
| total | 30 | 29 | 29 | 23 | 14 | 9 | 4 | 4 |
| Merch Trader | 6 | 6 | 6 | 4 | 3 | 1 | 2 | 2 |
| TF | 6 | 5 | 5 | 4 | 4 | 2 | 0 | 0 |
| O(1) | 6 | 6 | 6 | 6 | 4 | 3 | 0 | 0 |
| The Flotte Experience | 6 | 6 | 6 | 5 | 2 | 2 | 2 | 2 |
| AlphaDuck | 6 | 6 | 6 | 4 | 1 | 1 | 0 | 0 |

### all ten: 70 games, 60 non-oresund

| opponent | non-oresund games | C1 `raid name` (any round) | C1 name <= r150 | C1 raid spike <= r150 | C2 `pass spike` <= r300 | C2 pass spike <= r150 | C3 avoid/stepoff/stand_drop | C3 `lau known` games |
|---|---|---|---|---|---|---|---|---|
| total | 60 | 59 | 59 | 46 | 32 | 21 | 18 | 19 |
| EMPEROR Tung | 6 | 6 | 6 | 4 | 4 | 2 | 2 | 2 |
| Pantheon | 6 | 6 | 6 | 3 | 2 | 2 | 3 | 3 |
| Torsko | 6 | 6 | 6 | 5 | 4 | 4 | 3 | 4 |
| Cookie SE | 6 | 6 | 6 | 6 | 4 | 3 | 0 | 0 |
| Erebus | 6 | 6 | 6 | 5 | 4 | 1 | 6 | 6 |
| Merch Trader | 6 | 6 | 6 | 4 | 3 | 1 | 2 | 2 |
| TF | 6 | 5 | 5 | 4 | 4 | 2 | 0 | 0 |
| O(1) | 6 | 6 | 6 | 6 | 4 | 3 | 0 | 0 |
| The Flotte Experience | 6 | 6 | 6 | 5 | 2 | 2 | 2 | 2 |
| AlphaDuck | 6 | 6 | 6 | 4 | 1 | 1 | 0 | 0 |

**고정 다섯 30판의 띠 비교(사실)**: C1 이름 30 (띠 ≥ 21), C2 pass spike ≤ r300 18 (띠 ≥ 19), C3 avoid/stepoff/stand_drop 14 (띠 ≥ 5).


### 띠 아래의 이유 줄

C1: 고정 다섯 30판은 모두 이름이 섰다(띠 아래 판 없음). 이름이 없는 판은 다른 다섯의 1판이다(아래, `[other]`).

```
### games with no C1 name (non-oresund): last `raid waitsum`, first `raid wait` reasons
[other] TF fano f52210c0_3 waitsum={'noidle': '100', 'hit': '38', 'noenemy': '0'} waits=[(0, 'noidle', '0')]
```

C2: `pass spike` ≤ r300이 없는 판(비-oresund, `[pinned]` = 띠를 쓰는 고정 다섯, 12판; `[other]` = 서술). `skip` = 규칙 칸 곁에 섰지만 그 턴이 의무 갈래였던 첫 라운드, `none reach` = 적 쪽 반에 든 빌더-라운드(r150, 판 끝 줄 등), `enter` = 적 쪽 반에 처음 든 빌더 라운드.

```
### games with no C2 `pass spike` <= r300 (non-oresund): `pass skip` (first), `pass none reach`, `pass enter` (first), C1 name round
[pinned] Erebus senja 0509df49_1 skip=[] none=[(150, '0'), (150, '0'), (150, '19'), (157, '0'), (307, '0'), (450, '0'), (477, '0')] enter=[29] first pass spike (any round)=None
[pinned] Erebus hallands 0509df49_5 skip=[] none=[(150, '0'), (150, '9'), (150, '0'), (150, '13')] enter=[36] first pass spike (any round)=463
[pinned] Torsko dovre 197b9976_4 skip=[] none=[(150, '0'), (150, '0'), (150, '0'), (150, '0'), (337, '0')] enter=[160] first pass spike (any round)=None
[pinned] Torsko heimaey 197b9976_7 skip=[] none=[(150, '6'), (150, '26'), (150, '0'), (150, '55')] enter=[22] first pass spike (any round)=None
[pinned] EMPEROR Tung senja 5ef186c0_1 skip=[] none=[] enter=[] first pass spike (any round)=None
[pinned] EMPEROR Tung hallands 5ef186c0_5 skip=[] none=[(150, '0'), (150, '6'), (150, '0'), (150, '16')] enter=[115] first pass spike (any round)=None
[other] O(1) hallands 70340610_5 skip=[] none=[(150, '0'), (150, '0'), (150, '0'), (150, '0')] enter=[222] first pass spike (any round)=None
[other] O(1) heimaey 70340610_7 skip=[(630, 'defend')] none=[(150, '0'), (150, '0'), (150, '19'), (165, '0'), (209, '0'), (253, '0'), (307, '0'), (373, '0'), (401, '0'), (421, '0'), (444, '0'), (461, '0'), (481, '0'), (501, '0'), (521, '0'), (545, '0'), (561, '0'), (581, '0'), (603, '0')] enter=[22] first pass spike (any round)=None
[other] AlphaDuck senja a2a1a6f3_1 skip=[] none=[(150, '0'), (150, '29'), (150, '27'), (150, '0'), (150, '0')] enter=[29] first pass spike (any round)=None
[other] AlphaDuck fano a2a1a6f3_3 skip=[] none=[(150, '19'), (150, '1'), (150, '36'), (150, '8'), (265, '0')] enter=[13] first pass spike (any round)=None
[other] AlphaDuck dovre a2a1a6f3_4 skip=[] none=[(150, '11'), (150, '13'), (150, '0'), (150, '4'), (437, '0'), (677, '0'), (733, '0')] enter=[77] first pass spike (any round)=481
[other] AlphaDuck hallands a2a1a6f3_5 skip=[] none=[(150, '0'), (150, '9'), (150, '0'), (150, '13')] enter=[36] first pass spike (any round)=360
[other] AlphaDuck heimaey a2a1a6f3_7 skip=[] none=[(150, '0'), (150, '0'), (150, '0'), (150, '0')] enter=[197] first pass spike (any round)=359
[other] Merch Trader senja ab2423cc_1 skip=[] none=[(150, '0'), (150, '0'), (150, '0'), (150, '0')] enter=[194] first pass spike (any round)=None
[other] Merch Trader hallands ab2423cc_5 skip=[] none=[(150, '0'), (150, '62'), (150, '0'), (150, '0'), (237, '0'), (285, '0'), (377, '0'), (405, '0'), (450, '0'), (505, '0'), (663, '0')] enter=[89] first pass spike (any round)=316
[other] Merch Trader tjorn ab2423cc_6 skip=[(22, 'ld')] none=[(150, '31'), (150, '0'), (150, '64'), (165, '0'), (193, '0'), (213, '0'), (229, '0'), (249, '0')] enter=[22] first pass spike (any round)=None
[other] The Flotte Experience senja c639f412_1 skip=[(75, 'task')] none=[] enter=[74] first pass spike (any round)=None
[other] The Flotte Experience dovre c639f412_4 skip=[] none=[(150, '0'), (150, '15'), (150, '0'), (150, '0')] enter=[126] first pass spike (any round)=None
[other] The Flotte Experience hallands c639f412_5 skip=[] none=[(150, '0'), (150, '9'), (150, '19'), (150, '14')] enter=[99] first pass spike (any round)=None
[other] The Flotte Experience heimaey c639f412_7 skip=[] none=[(150, '0'), (150, '0'), (150, '14'), (150, '18'), (150, '0'), (150, '0')] enter=[22] first pass spike (any round)=None
[pinned] Pantheon senja d0f00702_1 skip=[] none=[(150, '58'), (150, '36'), (150, '0'), (150, '47'), (150, '0'), (150, '0')] enter=[81] first pass spike (any round)=None
[pinned] Pantheon hallands d0f00702_5 skip=[] none=[(150, '0'), (150, '0'), (150, '0'), (150, '0'), (306, '0')] enter=[202] first pass spike (any round)=570
[pinned] Pantheon tjorn d0f00702_6 skip=[(50, 'ld')] none=[(150, '42'), (150, '0'), (150, '68'), (150, '18'), (197, '0')] enter=[48] first pass spike (any round)=None
[pinned] Pantheon heimaey d0f00702_7 skip=[] none=[(150, '0'), (150, '0'), (150, '30'), (150, '2')] enter=[22] first pass spike (any round)=None
[pinned] Cookie SE hallands e27ffc35_5 skip=[(301, 'task')] none=[(150, '0'), (150, '9'), (150, '0'), (150, '13')] enter=[36] first pass spike (any round)=None
[pinned] Cookie SE heimaey e27ffc35_7 skip=[] none=[(150, '0'), (150, '0'), (150, '0'), (150, '0'), (449, '0'), (541, '0'), (589, '0'), (641, '0'), (693, '0'), (737, '0'), (781, '0'), (821, '0'), (861, '0'), (901, '0'), (937, '0'), (977, '0')] enter=[210] first pass spike (any round)=None
[other] TF fano f52210c0_3 skip=[] none=[] enter=[31] first pass spike (any round)=None
[other] TF heimaey f52210c0_7 skip=[] none=[(150, '0'), (150, '0'), (150, '17')] enter=[36] first pass spike (any round)=None
```

C3: 고정 다섯 30판에서 14판이 켜져 띠(≥ 5)를 넘었다. C3 줄이 없는 판의 `lau` 줄(`lau known` 유무)은 `fired28_log.txt`의 "games with no C3" 절과 `fired28.json`에 있다(`[pinned]`/`[other]` 표시).

### C1 이름 라운드와 `raid roam` (§14.1)

| 그룹 | 이름 판 | 이름 라운드 최소 | 중앙 | 최대 | roam=1로 이름(HB_ROAM) | `raid roam` 줄이 있는 판 | 이름이 둘 이상(흔들림) |
|---|---|---|---|---|---|---|---|
| 고정 다섯 | 30 | 4 | 5.0 | 71 | 30 | 30 | 0 |
| 다른 다섯 | 29 | 4 | 5 | 83 | 29 | 29 | 0 |
| 열 | 59 | 4 | 5 | 83 | 59 | 59 | 0 |

판마다 이름 라운드·`roam`·`claimed`·`en`은 `fired28.json`의 `names`, 첫 `raid roam` 라운드는 `roams`에 있다.

### 잘못 켜짐 (12.6 w1–w6, v1–v5, z1–z3; 참값 = 그 판 리플레이, 방법 5–8)

검사한 줄: `raid name` 59, C1 `raid spike` 323, C2 `pass spike` 195, `lau` 줄 183. 정의마다 센 수:

| 정의 | 수 (70판) |
|---|---|
| w1 | 0 |
| w2 | 0 |
| w3 | 0 |
| w4 | 0 |
| w5 | 0 |
| w6 | 0 |
| flicker | 0 |
| v1 | 0 |
| v2 | 0 |
| v3_w3 | 0 |
| v3_w4 | 0 |
| v3_w5 | 0 |
| v4 | 0 |
| v5 | 0 |
| z1 | 0 |
| z1_know | 4 |
| z2_stepoff_mine | 0 |
| z3_forced_sel | 0 |
| info_pass_outside_raid_interval | 12 |

`z1_know` = 지도에는 있고 참값에 없는 런처(그 칸에 전에 런처가 있었고 이미 없음: 앎 갈래). `info_pass_outside_raid_interval` = 원정꾼이었거나 될 빌더가 원정 기간 밖에서 C2로 놓은 것(v1이 아님, 방법 7). 정의별로 걸린 판과 값은 `fired28.json`의 `wrong`과 `fired28_log.txt` 끝에 있다.

### C3 줄 (켜진 판의 사실)

lines (games with the line), non-oresund games

| group | games | known | avoid | forced | refuse | stepoff | noexit | stand_drop | forced by branch |
|---|---|---|---|---|---|---|---|---|---|
| pinned five | 30 | 83 (15) | 17 (10) | 4 (2) | 10 (7) | 12 (8) | 6 (4) | 35 (8) | {'squad': 4} |
| other five | 30 | 8 (4) | 2 (1) | 0 (0) | 2 (1) | 4 (4) | 0 (0) | 0 (0) | {} |
| all ten | 60 | 91 (19) | 19 (11) | 4 (2) | 12 (8) | 16 (12) | 6 (4) | 35 (8) | {'squad': 4} |
| EMPEROR Tung | 6 | 10 (2) | 3 (2) | 0 (0) | 1 (1) | 1 (1) | 1 (1) | 0 (0) | {} |
| Pantheon | 6 | 15 (3) | 6 (3) | 0 (0) | 3 (2) | 4 (2) | 1 (1) | 14 (2) | {} |
| Torsko | 6 | 35 (4) | 5 (2) | 4 (2) | 4 (2) | 0 (0) | 0 (0) | 8 (3) | {'squad': 4} |
| Cookie SE | 6 | 0 (0) | 0 (0) | 0 (0) | 0 (0) | 0 (0) | 0 (0) | 0 (0) | {} |
| Erebus | 6 | 23 (6) | 3 (3) | 0 (0) | 2 (2) | 7 (5) | 4 (2) | 13 (3) | {} |
| Merch Trader | 6 | 3 (2) | 0 (0) | 0 (0) | 0 (0) | 2 (2) | 0 (0) | 0 (0) | {} |
| TF | 6 | 0 (0) | 0 (0) | 0 (0) | 0 (0) | 0 (0) | 0 (0) | 0 (0) | {} |
| O(1) | 6 | 0 (0) | 0 (0) | 0 (0) | 0 (0) | 0 (0) | 0 (0) | 0 (0) | {} |
| The Flotte Experience | 6 | 5 (2) | 2 (1) | 0 (0) | 2 (1) | 2 (2) | 0 (0) | 0 (0) | {} |
| AlphaDuck | 6 | 0 (0) | 0 (0) | 0 (0) | 0 (0) | 0 (0) | 0 (0) | 0 (0) | {} |


## 3. 제 몫 (항목 3: C1·C2, 같은 판 반사실)

판마다 첫 장면만 센다. 반사실 = 그 부품만 끈 판(noc1log / noc2log), 같은 react 인형, FROM부터. F1은 진짜 서버 판과 팔의 react 판의 첫 갈림이 없거나 b + 9보다 뒤, F2는 12.3 + 14.2 면제 뒤 남은 PUPPET 실패 줄이 0이다. 장면마다의 표는 `cf28_scenes.md`다.

### C1: scenes (first spike of the part per game, react arm vs the part off)

| group | games | non-oresund | games where the part-off run leaves the server game (pair exists) | scenes | F1 ok | F2 ok (14.2 exempt) | F2 ok (without 14.2) | fidelity out | hit | indistinct (cf also lost it) | indistinct x4 | indistinct x6 | miss explained | miss unexplained | F2 12.3-exempt lines | F2 14.2-exempt lines |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pinned five | 35 | 30 | 30 | 24 | 21 | 17 | 16 | 8 | 15 | 1 | 0 | 0 | 0 | 0 | 12 | 3 |
| other five | 35 | 30 | 29 | 24 | 24 | 10 | 10 | 14 | 9 | 1 | 0 | 0 | 0 | 0 | 15 | 7 |
| all ten | 70 | 60 | 59 | 48 | 45 | 27 | 26 | 22 | 24 | 2 | 0 | 0 | 0 | 0 | 27 | 10 |
| EMPEROR Tung | 7 | 6 | 6 | 4 | 3 | 2 | 2 | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 5 | 0 |
| Pantheon | 7 | 6 | 6 | 3 | 3 | 2 | 1 | 1 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| Torsko | 7 | 6 | 6 | 5 | 5 | 4 | 4 | 1 | 4 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| Cookie SE | 7 | 6 | 6 | 6 | 6 | 4 | 4 | 2 | 3 | 1 | 0 | 0 | 0 | 0 | 0 | 1 |
| Erebus | 7 | 6 | 6 | 6 | 4 | 5 | 5 | 2 | 4 | 0 | 0 | 0 | 0 | 0 | 6 | 1 |
| Merch Trader | 7 | 6 | 6 | 5 | 5 | 3 | 3 | 2 | 3 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| TF | 7 | 6 | 5 | 4 | 4 | 1 | 1 | 3 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 2 |
| O(1) | 7 | 6 | 6 | 6 | 6 | 4 | 4 | 2 | 3 | 1 | 0 | 0 | 0 | 0 | 6 | 0 |
| The Flotte Experience | 7 | 6 | 6 | 5 | 5 | 2 | 2 | 3 | 2 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| AlphaDuck | 7 | 6 | 6 | 4 | 4 | 0 | 0 | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 6 | 3 |

C1 pooled over the ten opponents: scenes 48, fidelity out 22 (share 0.458; the 1/3 line is 16.0), without the 14.2 exemption 23 (share 0.479)

miss branch labels over all scenes (multi-label; not only countable ones): {}


### C2: scenes (first spike of the part per game, react arm vs the part off)

| group | games | non-oresund | games where the part-off run leaves the server game (pair exists) | scenes | F1 ok | F2 ok (14.2 exempt) | F2 ok (without 14.2) | fidelity out | hit | indistinct (cf also lost it) | indistinct x4 | indistinct x6 | miss explained | miss unexplained | F2 12.3-exempt lines | F2 14.2-exempt lines |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pinned five | 35 | 30 | 20 | 20 | 20 | 13 | 13 | 7 | 12 | 0 | 0 | 1 | 0 | 0 | 4 | 9 |
| other five | 35 | 30 | 18 | 18 | 18 | 8 | 8 | 10 | 8 | 0 | 0 | 0 | 0 | 0 | 8 | 4 |
| all ten | 70 | 60 | 38 | 38 | 38 | 21 | 21 | 17 | 20 | 0 | 0 | 1 | 0 | 0 | 12 | 13 |
| EMPEROR Tung | 7 | 6 | 4 | 4 | 4 | 1 | 1 | 3 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 2 |
| Pantheon | 7 | 6 | 3 | 3 | 3 | 2 | 2 | 1 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 4 |
| Torsko | 7 | 6 | 4 | 4 | 4 | 2 | 2 | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 1 | 3 |
| Cookie SE | 7 | 6 | 4 | 4 | 4 | 4 | 4 | 0 | 3 | 0 | 0 | 1 | 0 | 0 | 2 | 0 |
| Erebus | 7 | 6 | 5 | 5 | 5 | 4 | 4 | 1 | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Merch Trader | 7 | 6 | 4 | 4 | 4 | 0 | 0 | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 2 |
| TF | 7 | 6 | 4 | 4 | 4 | 4 | 4 | 0 | 4 | 0 | 0 | 0 | 0 | 0 | 2 | 0 |
| O(1) | 7 | 6 | 4 | 4 | 4 | 2 | 2 | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| The Flotte Experience | 7 | 6 | 2 | 2 | 2 | 1 | 1 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| AlphaDuck | 7 | 6 | 4 | 4 | 4 | 1 | 1 | 3 | 1 | 0 | 0 | 0 | 0 | 0 | 4 | 1 |

C2 pooled over the ten opponents: scenes 38, fidelity out 17 (share 0.447; the 1/3 line is 12.7), without the 14.2 exemption 17 (share 0.447)

miss branch labels over all scenes (multi-label; not only countable ones): {'x6': 1}

## 4. 비용 (항목 4: C1·C2, 12.2 + 13.3)


C1, counted hits (gain = killed K buildings + 2.5 x interrupted rounds; spent = spike DL cost + scale term while the spike lives + 2.5 x delay; delay readings: lit = first arm give of the ore at a round >= a (none: r_close + 1); any = 0 when the arm gave the ore at or before a; occ = k-th give of the ore matched):

| group | raids | spikes | gain median | spike cost median | scale term median | delay median (lit) | delay median (any) | delay median (occ) | spent median (lit) | cost miss (lit) | cost miss (lit, capped at r_close+1) | cost miss (any) | cost miss (occ) | cost miss (no delay) | scale-term share of spent (with delay lit) | scale-term share (spike + scale only) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pinned five | 15 | 53 | 223.0 | 124.0 | 16.6 | 98 | 16 | 16 | 391.5 | 11 | 11 | 11 | 11 | 8 | 0.061 | 0.188 |
| other five | 8 | 23 | 145.0 | 92.5 | 23.95 | 75.5 | 70.5 | 70.5 | 400.3 | 8 | 7 | 8 | 8 | 1 | 0.050 | 0.171 |
| all ten | 23 | 76 | 165.0 | 106.0 | 18.5 | 98 | 21 | 21 | 391.5 | 19 | 18 | 19 | 19 | 9 | 0.058 | 0.183 |

C1, all raids with a spike <= r150 (gain = killed K buildings + 2.5 x interrupted rounds; spent = spike DL cost + scale term while the spike lives + 2.5 x delay; delay readings: lit = first arm give of the ore at a round >= a (none: r_close + 1); any = 0 when the arm gave the ore at or before a; occ = k-th give of the ore matched):

| group | raids | spikes | gain median | spike cost median | scale term median | delay median (lit) | delay median (any) | delay median (occ) | spent median (lit) | cost miss (lit) | cost miss (lit, capped at r_close+1) | cost miss (any) | cost miss (occ) | cost miss (no delay) | scale-term share of spent (with delay lit) | scale-term share (spike + scale only) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pinned five | 23 | 88 | 165.0 | 157.0 | 16.6 | 163 | 14 | 16 | 622.4 | 17 | 17 | 17 | 17 | 13 | 0.042 | 0.162 |
| other five | 23 | 87 | 160.0 | 183.0 | 29.4 | 197 | 46 | 95 | 716.3 | 23 | 22 | 23 | 23 | 10 | 0.037 | 0.167 |
| all ten | 46 | 175 | 162.5 | 165.0 | 19.049999999999997 | 180.0 | 19.0 | 37.5 | 669.3499999999999 | 40 | 39 | 40 | 40 | 23 | 0.040 | 0.165 |

C2, counted hits (gain = killed K buildings + 2.5 x interrupted rounds; spent = spike DL cost + scale term while the spike lives + 2.5 x delay; delay readings: lit = first arm give of the ore at a round >= a (none: r_close + 1); any = 0 when the arm gave the ore at or before a; occ = k-th give of the ore matched):

| group | raids | spikes | gain median | spike cost median | scale term median | delay median (lit) | delay median (any) | delay median (occ) | spent median (lit) | cost miss (lit) | cost miss (lit, capped at r_close+1) | cost miss (any) | cost miss (occ) | cost miss (no delay) | scale-term share of spent (with delay lit) | scale-term share (spike + scale only) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pinned five | 6 | 7 | 106.0 | 50.5 | 8.399999999999999 | 0.0 | 0.0 | 0.0 | 57.900000000000006 | 2 | 2 | 2 | 2 | 2 | 0.130 | 0.130 |
| other five | 5 | 8 | 18.0 | 46.0 | 13.2 | 0 | 0 | 0 | 56.7 | 4 | 4 | 4 | 4 | 4 | 0.227 | 0.227 |
| all ten | 11 | 15 | 57.0 | 48.0 | 10.7 | 0 | 0 | 0 | 56.7 | 6 | 6 | 6 | 6 | 6 | 0.179 | 0.179 |

C2, all raids with a spike <= r150 (gain = killed K buildings + 2.5 x interrupted rounds; spent = spike DL cost + scale term while the spike lives + 2.5 x delay; delay readings: lit = first arm give of the ore at a round >= a (none: r_close + 1); any = 0 when the arm gave the ore at or before a; occ = k-th give of the ore matched):

| group | raids | spikes | gain median | spike cost median | scale term median | delay median (lit) | delay median (any) | delay median (occ) | spent median (lit) | cost miss (lit) | cost miss (lit, capped at r_close+1) | cost miss (any) | cost miss (occ) | cost miss (no delay) | scale-term share of spent (with delay lit) | scale-term share (spike + scale only) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pinned five | 12 | 18 | 57.5 | 74.5 | 10.95 | 0.0 | 0.0 | 0.0 | 88.5 | 6 | 6 | 6 | 6 | 6 | 0.150 | 0.150 |
| other five | 9 | 16 | 68.0 | 53.0 | 14.3 | 0 | 0 | 0 | 69.4 | 6 | 6 | 6 | 6 | 6 | 0.192 | 0.192 |
| all ten | 21 | 34 | 58.0 | 71.0 | 13.2 | 0 | 0 | 0 | 80.2 | 12 | 12 | 12 | 12 | 12 | 0.169 | 0.169 |

## 5. 해로움 칸 (항목 5)


C1: (a) less = arm r150 connected Ti < raid-off; filter = (n1) an ore the raider got in the part-off run is a connected Ti harvester there and not in the arm, or (n2) the raider spent a turn on ld/hold/defend in [r_name, 150] in the part-off run (`pkg3 turn`)

| group | games with a pair | counted-hit games | less (a) | less and a filter | harm cells | less and (n1) | less and (n2) |
|---|---|---|---|---|---|---|---|
| pinned five | 30 | 15 | 11 | 8 | 8 | 4 | 5 |
| other five | 29 | 9 | 15 | 12 | 12 | 8 | 12 |
| all ten | 59 | 24 | 26 | 20 | 20 | 12 | 17 |

C2: less = arm r150 connected Ti < part-off; first divergence = the first C2 placement (r_part in {r_pass, r_pass - 1}); builder deaths equal in [r_part, r150]

| group | games with a pair | counted-hit games | less | less and first divergence is the placement | harm cells | less and equal deaths | - |
|---|---|---|---|---|---|---|---|
| pinned five | 20 | 12 | 0 | 0 | 0 | 0 | - |
| other five | 18 | 8 | 2 | 2 | 2 | 2 | - |
| all ten | 38 | 20 | 2 | 2 | 2 | 2 | - |

장면별·판별 표(해로움의 판마다 값, 필터 값)는 `cf28_scenes.md` 끝에 있다.


## 6. C3 (항목 6)

### (ㄴ) v28 서버 판과 v20 창 바탕 (12.5 + 13.2)


#### v28 (PKG3)
| opponent | games | A known-adjacent (truth) | A (DL) | A1 thrown next (DL) | X exposure (truth) | X (DL) | T_all | T_known (truth) | T_known (DL) | T_known/100X (truth) | T_known/100X (DL) | new | known | unseen | none | none y3-cand | older than all | <=r150 | y4 | y5 mand. | y5 opt. |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| total | 60 | 0 | 2 | 2 | 1683 | 1714 | 3 | 0 | 2 | 0.00 | 0.12 | 3 | 0 | 0 | 0 | 0 | 3 | 2 | 3 | 0 | 0 |
| EMPEROR Tung | 6 | 0 | 0 | 0 | 98 | 99 | 0 | 0 | 0 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Pantheon | 6 | 0 | 0 | 0 | 516 | 522 | 1 | 0 | 0 | 0.00 | 0.00 | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 0 | 0 |
| Torsko | 6 | 0 | 0 | 0 | 305 | 308 | 0 | 0 | 0 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Cookie SE | 6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | - | - | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Erebus | 6 | 0 | 2 | 2 | 704 | 718 | 2 | 0 | 2 | 0.00 | 0.28 | 2 | 0 | 0 | 0 | 0 | 2 | 2 | 2 | 0 | 0 |
| Merch Trader | 6 | 0 | 0 | 0 | 33 | 36 | 0 | 0 | 0 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| TF | 6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | - | - | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| O(1) | 6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | - | - | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| The Flotte Experience | 6 | 0 | 0 | 0 | 27 | 31 | 0 | 0 | 0 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| AlphaDuck | 6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | - | - | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

#### v20 holdn window (base26)
| opponent | games | A known-adjacent (truth) | A (DL) | A1 thrown next (DL) | X exposure (truth) | X (DL) | T_all | T_known (truth) | T_known (DL) | T_known/100X (truth) | T_known/100X (DL) | new | known | unseen | none | none y3-cand | older than all | <=r150 | y4 | y5 mand. | y5 opt. |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| total | 30 | 10 | 0 | 0 | 616 | 0 | 24 | 6 | 0 | 0.97 | - | 9 | 6 | 0 | 9 | 9 | 9 | 2 | 0 | 0 | 0 |
| EMPEROR Tung | 6 | 1 | 0 | 0 | 43 | 0 | 2 | 1 | 0 | 2.33 | - | 0 | 1 | 0 | 1 | 1 | 0 | 1 | 0 | 0 | 0 |
| Pantheon | 6 | 2 | 0 | 0 | 92 | 0 | 11 | 2 | 0 | 2.17 | - | 3 | 2 | 0 | 6 | 6 | 3 | 0 | 0 | 0 | 0 |
| Torsko | 6 | 4 | 0 | 0 | 392 | 0 | 0 | 0 | 0 | 0.00 | - | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Cookie SE | 6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | - | - | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Erebus | 6 | 3 | 0 | 0 | 89 | 0 | 11 | 3 | 0 | 3.37 | - | 6 | 3 | 0 | 2 | 2 | 6 | 1 | 0 | 0 | 0 |

A (DL) labels in v28 (builder-rounds at Chebyshev 1 of a known launcher): {'A_lab_y4': 2}
unexplained A rounds (no y4/y5-mandatory label): []
divergent record runs (cut): []


v28 서버 판의 던짐 죽음 전부(우리 빌더가 지뢰 위로 던져져 죽음, 비-oresund):

| 상대 | 맵 | 판 | 라운드 | 갈래(new/known/unseen/none) | 빌더가 곁 런처 모두보다 먼저 태어남 | 알던(truth) | 알던(DL) | y4 noexit | y5 forced | y3 후보 |
|---|---|---|---|---|---|---|---|---|---|---|
| Erebus | senja | 0509df49_1 | 137 | new | True | False | True | True | None | None |
| Erebus | dovre | 0509df49_4 | 75 | new | True | False | True | True | None | None |
| Pantheon | tjorn | d0f00702_6 | 167 | new | True | False | False | True | None | None |

P46 결과(`docs/build-pkg3-2026-11-27.md` 1.1: 지은 라운드의 런처는 그 라운드에 던지지 않고, 먼저 태어난 빌더는 런처의 첫 턴 전에 비켜설 수 있음)에 따라 y1(새 런처) 던짐 죽음은 "설명되지 않음"의 후보다(판정은 메인 세션). 이 표본의 y1은 3건, 그 가운데 같은 빌더에 `lau noexit`(y4)가 있는 것 3건이다.


### (ㄱ) 바탕 기록 위의 켬 (7.2, 12.3, 12.5, 12.7)

| opponent | base games with a throw | dropped (reference != base game) | scenes | fidelity ok | fidelity out | hit | indistinct | miss | harm: arm Ti < reference | harm cells |
|---|---|---|---|---|---|---|---|---|---|---|
| EMPEROR Tung | 2 | 0 | 2 | 1 | 1 | 1 | 0 | 0 | 0 | 0 |
| Erebus | 11 | 0 | 11 | 10 | 1 | 10 | 0 | 0 | 0 | 0 |
| Pantheon | 6 | 0 | 6 | 5 | 1 | 4 | 0 | 1 | 0 | 0 |
| all | 19 | 0 | 19 | 16 | 3 | 15 | 0 | 1 | 0 | 0 |

### C3 (ㄱ)의 판마다 줄

| 상대 | 판 | 맵 | 출처 | 장면 | (ㄱ) 사실 |  | F1 | F2 | r300 Ti | 해로움 서술(r_part 뒤 우리 빌더 죽음 팔/참조, stand_drop, defend 줄 수 팔/참조) |
|---|---|---|---|---|---|---|---|---|---|---|
| Erebus | ee861731_3 | fano | window | r27 | hit |  | True | True | arm Ti 0 / ref 0 (r300) | deaths 0/1; stand_drop arm 0; defend lines 13/57 |
| Erebus | ee861731_5 | hallands | window | r209 | hit |  | True | True | arm Ti 0 / ref 0 (r300) | deaths 0/1; stand_drop arm 0; defend lines 5/8 |
| EMPEROR Tung | 539a6e1a_4 | dovre | window | r123 | hit |  | True | True | arm Ti 0 / ref 0 (r300) | deaths 0/2; stand_drop arm 1; defend lines 35/41 |
| Erebus | ee861731_4 | dovre | window | r165 | hit |  | True | True | arm Ti 0 / ref 0 (r300) | deaths 0/2; stand_drop arm 0; defend lines 16/7 |
| Pantheon | 1304b08d_3 | fano | window | r188 | hit |  | True | True | arm Ti 0 / ref 0 (r290) | deaths 0/5; stand_drop arm 3; defend lines 70/26 |
| Erebus | ee861731_6 | tjorn | window | r265 | hit |  | True | False | arm Ti 0 / ref 0 (r300) | deaths 0/2; stand_drop arm 0; defend lines 7/7 |
| Pantheon | 1304b08d_4 | dovre | window | r416 | hit |  | True | True | arm Ti 2 / ref 2 (r300) | deaths 0/0; stand_drop arm 8; defend lines 192/152 |
| Pantheon | 1304b08d_6 | tjorn | window | r157 | miss |  | True | True | arm Ti 0 / ref 0 (r300) | deaths 0/2; stand_drop arm 0; defend lines 92/55 |
| Pantheon | a9d83e7c_1 | senja | P | r204 | hit |  | True | True | arm Ti 0 / ref 0 (r270) | deaths 1/3; stand_drop arm 1; defend lines 622/9 |
| Erebus | 1bcaa315_5 | dovre | P | r162 | hit |  | True | True | arm Ti 0 / ref 0 (r300) | deaths 0/2; stand_drop arm 0; defend lines 5/12 |
| Pantheon | a9d83e7c_3 | fano | P | r52 | hit |  | True | False | arm Ti 2 / ref 0 (r283) | deaths 0/9; stand_drop arm 1; defend lines 18/25 |
| Erebus | 1bcaa315_3 | hallands | P | r125 | hit |  | True | True | arm Ti 0 / ref 0 (r300) | deaths 0/3; stand_drop arm 7; defend lines 55/29 |
| Pantheon | a9d83e7c_6 | tjorn | P | r53 | hit |  | True | True | arm Ti 0 / ref 0 (r226) | deaths 2/5; stand_drop arm 0; defend lines 44/19 |
| Erebus | bb838015_3 | fano | P | r46 | hit |  | True | True | arm Ti 0 / ref 0 (r300) | deaths 1/1; stand_drop arm 8; defend lines 10/32 |
| Erebus | bb838015_4 | dovre | P | r162 | hit |  | True | True | arm Ti 0 / ref 0 (r300) | deaths 0/2; stand_drop arm 0; defend lines 17/23 |
| Erebus | bb838015_6 | tjorn | P | r99 | hit |  | True | True | arm Ti 0 / ref 0 (r300) | deaths 1/4; stand_drop arm 0; defend lines 63/60 |
| Erebus | bb838015_5 | hallands | P | r125 | hit |  | True | True | arm Ti 0 / ref 0 (r300) | deaths 0/2; stand_drop arm 0; defend lines 16/15 |
| Erebus | bb838015_7 | heimaey | P | r200 | hit |  | True | True | arm Ti 0 / ref 0 (r273) | deaths 0/2; stand_drop arm 0; defend lines 11/9 |
| EMPEROR Tung | 89fcd6c2_7 | senja | P | r555 | hit |  | False | True | arm Ti 0 / ref 0 (r300) | deaths 0/3; stand_drop arm 0; defend lines 30/19 |

(ㄱ)의 "잴 수 없음" 몫(F1 또는 F2가 서지 않은 장면 / 장면): 부품이 하나이므로 상대를 합쳐 3 / 19다.


판마다 줄은 `c3a28_log.txt`와 `c3a28.json`에 있다.


## 7. 상대의 반응 (§7.5)와 §12.9 사전 등록 시험 (항목 7)


### R3: enemy offensive spikes against us (<= r150) per game, non-oresund
| opponent | v28 games | v28 spikes | v28 per game | v28 games with >=1 | v20 games | v20 spikes | v20 per game | v20 games with >=1 |
|---|---|---|---|---|---|---|---|---|
| EMPEROR Tung | 6 | 21 | 3.50 | 5 | 6 | 31 | 5.17 | 6 |
| Pantheon | 6 | 21 | 3.50 | 6 | 6 | 30 | 5.00 | 4 |
| Torsko | 6 | 9 | 1.50 | 3 | 6 | 17 | 2.83 | 4 |
| Cookie SE | 6 | 28 | 4.67 | 6 | 6 | 27 | 4.50 | 6 |
| Erebus | 6 | 46 | 7.67 | 6 | 6 | 50 | 8.33 | 6 |
| Merch Trader | 6 | 36 | 6.00 | 6 | - | - | - | - |
| TF | 6 | 24 | 4.00 | 6 | - | - | - | - |
| O(1) | 6 | 29 | 4.83 | 6 | - | - | - | - |
| The Flotte Experience | 6 | 9 | 1.50 | 3 | - | - | - | - |
| AlphaDuck | 6 | 32 | 5.33 | 6 | - | - | - | - |
| pinned five | 30 | 125 | 4.17 | 26 | 30 | 155 | 5.17 | 26 |
| other five | 30 | 130 | 4.33 | 27 | - | - | - | - |

### R1/R4 C1 spikes (b <= 150), all ten opponents
| group | spikes | died | life median (rounds, died only) | life < 40 | alive at end | enemy heals on K tiles [b,b+9] | games with a heal | death causes | K killed | rebuilt | rebuild gap median |
|---|---|---|---|---|---|---|---|---|---|---|---|
| pinned five | 88 | 52 | 41.5 | 24 | 36 | 28 | 6 | {'spike': 48, 'builder': 4} | 263 | 86 | 45.5 |
| other five | 87 | 71 | 35 | 39 | 16 | 45 | 9 | {'spike': 63, 'turret': 2, 'builder': 6} | 261 | 193 | 72 |
| all | 175 | 123 | 39 | 63 | 52 | 73 | 15 | {'spike': 111, 'builder': 10, 'turret': 2} | 524 | 279 | 65 |

per opponent:
| opponent | spikes | died | life median | life < 40 | heals | causes |
|---|---|---|---|---|---|---|
| EMPEROR Tung | 15 | 8 | 33.5 | 5 | 5 | {'spike': 8} |
| Pantheon | 7 | 6 | 19.0 | 4 | 11 | {'spike': 6} |
| Torsko | 25 | 8 | 26.0 | 7 | 9 | {'spike': 8} |
| Cookie SE | 31 | 24 | 104.5 | 7 | 3 | {'spike': 24} |
| Erebus | 10 | 6 | 125.5 | 1 | 0 | {'spike': 2, 'builder': 4} |
| Merch Trader | 11 | 11 | 25 | 7 | 1 | {'spike': 11} |
| TF | 18 | 18 | 35.0 | 10 | 1 | {'spike': 17, 'builder': 1} |
| O(1) | 20 | 19 | 77 | 5 | 27 | {'spike': 17, 'turret': 2} |
| The Flotte Experience | 24 | 9 | 33 | 6 | 0 | {'spike': 7, 'builder': 2} |
| AlphaDuck | 14 | 14 | 19.0 | 11 | 16 | {'spike': 11, 'builder': 3} |

### R1/R4 C2 spikes (b <= 150), all ten opponents
| group | spikes | died | life median (rounds, died only) | life < 40 | alive at end | enemy heals on K tiles [b,b+9] | games with a heal | death causes | K killed | rebuilt | rebuild gap median |
|---|---|---|---|---|---|---|---|---|---|---|---|
| pinned five | 22 | 16 | 30.5 | 12 | 6 | 23 | 5 | {'spike': 15, 'turret': 1} | 58 | 17 | 40 |
| other five | 20 | 15 | 67 | 5 | 5 | 21 | 4 | {'spike': 14, 'turret': 1} | 41 | 31 | 90 |
| all | 42 | 31 | 37 | 17 | 11 | 44 | 9 | {'spike': 29, 'turret': 2} | 99 | 48 | 46.0 |

per opponent:
| opponent | spikes | died | life median | life < 40 | heals | causes |
|---|---|---|---|---|---|---|
| EMPEROR Tung | 4 | 3 | 24 | 3 | 3 | {'spike': 3} |
| Pantheon | 3 | 3 | 32 | 2 | 5 | {'turret': 1, 'spike': 2} |
| Torsko | 8 | 5 | 29 | 3 | 14 | {'spike': 5} |
| Cookie SE | 5 | 4 | 37.5 | 3 | 1 | {'spike': 4} |
| Erebus | 2 | 1 | 26 | 1 | 0 | {'spike': 1} |
| Merch Trader | 4 | 4 | 50.5 | 2 | 0 | {'spike': 4} |
| TF | 2 | 2 | 85.0 | 0 | 1 | {'spike': 2} |
| O(1) | 5 | 3 | 18 | 2 | 8 | {'spike': 2, 'turret': 1} |
| The Flotte Experience | 5 | 2 | 97.0 | 1 | 5 | {'spike': 2} |
| AlphaDuck | 4 | 4 | 407.0 | 0 | 7 | {'spike': 4} |

### R2 raiders (C1 and C2 builders)
| group | C1 raiders | died | death causes | enemy launchers born beside in the last 4 rounds | mine attacks of the raiders | C2 builders | C2 builders died |
|---|---|---|---|---|---|---|---|
| pinned five | 30 | 12 | {'mine_thrown': 2, 'self_removed': 1, 'spike': 4, 'other': 3, 'mine_walked': 1, 'turret': 1} | 3 | 191 | 15 | 2 |
| other five | 29 | 8 | {'turret': 1, 'self_removed': 1, 'spike': 3, 'other': 3} | 0 | 182 | 11 | 6 |
| all | 59 | 20 | {'mine_thrown': 2, 'self_removed': 2, 'spike': 7, 'other': 6, 'mine_walked': 1, 'turret': 2} | 3 | 373 | 26 | 8 |

per opponent (C1 raiders):
| opponent | raiders | death causes | launchers born beside | mine attacks |
|---|---|---|---|---|
| EMPEROR Tung | 6 | {'other': 2, 'mine_walked': 1} | 1 | 18 |
| Pantheon | 6 | {'turret': 1} | 0 | 52 |
| Torsko | 6 | {'spike': 1} | 0 | 0 |
| Cookie SE | 6 | {'spike': 3, 'other': 1} | 0 | 52 |
| Erebus | 6 | {'mine_thrown': 2, 'self_removed': 1} | 2 | 69 |
| Merch Trader | 6 | {'spike': 1, 'other': 3} | 0 | 8 |
| TF | 5 | {'spike': 1} | 0 | 10 |
| O(1) | 6 | {'turret': 1, 'self_removed': 1} | 0 | 13 |
| The Flotte Experience | 6 | {} | 0 | 15 |
| AlphaDuck | 6 | {'spike': 1} | 0 | 136 |

### 12.9 pre-registered tests
pinned five: named games 30; raider dead before r150 3; and a `raid target` within the 10 rounds before 3 (half of named: 15.0)
other five: named games 29; raider dead before r150 1; and a `raid target` within the 10 rounds before 0 (half of named: 14.5)
all: named games 59; raider dead before r150 4; and a `raid target` within the 10 rounds before 3 (half of named: 29.5)

### C1 reach (named games, non-oresund)
| group | named games | with a first raid spike | first spike <= r150 | name -> first spike median | name round median | first end among games with no spike | ti-pause rounds (changes) |
|---|---|---|---|---|---|---|---|
| pinned five | 30 | 24 | 23 | 50.0 | 5.0 | {'-': 1, 'end:hit': 5} | 105 |
| other five | 29 | 24 | 23 | 43.5 | 5 | {'end:hit': 4, 'end:nocand': 1} | 85 |
| all | 59 | 48 | 46 | 47.0 | 5 | {'-': 1, 'end:hit': 9, 'end:nocand': 1} | 190 |


(`kind=cut|ring` 가시당 이득 표는 §4 끝의 "12.9" 표다.)


## 8. 지렛대 서술 (항목 8)

| window | maps | opponent | games with r150 | opp sum connected_ti r150 | opp mean | ours sum | ours mean |
|---|---|---|---|---|---|---|---|
| v28 | all maps | all | 66 | 196 | 2.97 | 152 | 2.30 |
| v28 | all maps | EMPEROR Tung | 6 | 14 | 2.33 | 16 | 2.67 |
| v28 | all maps | Pantheon | 7 | 22 | 3.14 | 13 | 1.86 |
| v28 | all maps | Torsko | 6 | 14 | 2.33 | 26 | 4.33 |
| v28 | all maps | Cookie SE | 7 | 10 | 1.43 | 13 | 1.86 |
| v28 | all maps | Erebus | 7 | 17 | 2.43 | 10 | 1.43 |
| v28 | all maps | Merch Trader | 7 | 37 | 5.29 | 14 | 2.00 |
| v28 | all maps | TF | 6 | 26 | 4.33 | 16 | 2.67 |
| v28 | all maps | O(1) | 7 | 14 | 2.00 | 16 | 2.29 |
| v28 | all maps | The Flotte Experience | 6 | 11 | 1.83 | 20 | 3.33 |
| v28 | all maps | AlphaDuck | 7 | 31 | 4.43 | 8 | 1.14 |
| v28 | without oresund | all | 56 | 117 | 2.09 | 72 | 1.29 |
| v28 | without oresund | EMPEROR Tung | 5 | 6 | 1.20 | 8 | 1.60 |
| v28 | without oresund | Pantheon | 6 | 14 | 2.33 | 5 | 0.83 |
| v28 | without oresund | Torsko | 5 | 7 | 1.40 | 18 | 3.60 |
| v28 | without oresund | Cookie SE | 6 | 2 | 0.33 | 5 | 0.83 |
| v28 | without oresund | Erebus | 6 | 9 | 1.50 | 2 | 0.33 |
| v28 | without oresund | Merch Trader | 6 | 29 | 4.83 | 6 | 1.00 |
| v28 | without oresund | TF | 5 | 18 | 3.60 | 8 | 1.60 |
| v28 | without oresund | O(1) | 6 | 6 | 1.00 | 8 | 1.33 |
| v28 | without oresund | The Flotte Experience | 5 | 3 | 0.60 | 12 | 2.40 |
| v28 | without oresund | AlphaDuck | 6 | 23 | 3.83 | 0 | 0.00 |
| v20 holdn | all maps | all | 31 | 155 | 5.00 | 69 | 2.23 |
| v20 holdn | all maps | EMPEROR Tung | 6 | 30 | 5.00 | 9 | 1.50 |
| v20 holdn | all maps | Pantheon | 7 | 29 | 4.14 | 10 | 1.43 |
| v20 holdn | all maps | Torsko | 5 | 27 | 5.40 | 22 | 4.40 |
| v20 holdn | all maps | Cookie SE | 6 | 38 | 6.33 | 20 | 3.33 |
| v20 holdn | all maps | Erebus | 7 | 31 | 4.43 | 8 | 1.14 |
| v20 holdn | without oresund | all | 26 | 115 | 4.42 | 29 | 1.12 |
| v20 holdn | without oresund | EMPEROR Tung | 5 | 22 | 4.40 | 1 | 0.20 |
| v20 holdn | without oresund | Pantheon | 6 | 21 | 3.50 | 2 | 0.33 |
| v20 holdn | without oresund | Torsko | 4 | 19 | 4.75 | 14 | 3.50 |
| v20 holdn | without oresund | Cookie SE | 5 | 30 | 6.00 | 12 | 2.40 |
| v20 holdn | without oresund | Erebus | 6 | 23 | 3.83 | 0 | 0.00 |
v28 pinned five without oresund: games 28, opponent mean r150 connected_ti 1.36, ours 1.36
v28 other five without oresund: games 28, opponent mean r150 connected_ti 2.82, ours 1.21
v20 holdn pinned five without oresund: games 26, opponent mean r150 connected_ti 4.42, ours 1.12

pairs (same opponent and map, without oresund; seat may differ: Cookie SE and Erebus sit on the other side in v20):
| opponent | pairs | opp v28 | opp v20 | ours v28 | ours v20 |
|---|---|---|---|---|---|
| Cookie SE | 5 | 2 | 30 | 4 | 12 |
| EMPEROR Tung | 5 | 6 | 22 | 8 | 1 |
| Erebus | 6 | 9 | 23 | 2 | 0 |
| Pantheon | 6 | 14 | 21 | 5 | 2 |
| Torsko | 4 | 2 | 19 | 11 | 14 |



## 방법과 해석 (규칙 글이 정하지 않은 곳, 이 자료가 고른 읽기)

판정은 하지 않았다. 아래는 모두 "글이 정하지 않아서 이렇게 읽고 셌다"는 목록이다. 다르게 읽으려면 해당 `*.json`에서 다시 셀 수 있다.

**표본과 거름**
1. 표본은 64판이 아니라 **70판**이다. 티켓 10장 × 읽을 수 있는 맵 일곱이 모두 끝났다(`dl28_log.txt`: 70/70, 따로 둔 판 0, 금지 맵 0). 지시문의 64는 끝난 판 수의 옛 값으로 읽었다.
2. 그 판들을 로컬에서 다시 둔 것은 기록 인형 판(`rec_pkg3log`)이다. 서버 판과 첫 갈림이 없으면 그 판의 DL 줄은 서버 판이 한 일이다(12.11). 갈린 판이 있으면 갈린 라운드 앞의 DL만 센다(`cut`). 이 폴더의 모든 "켜짐" 셈은 `rec_pkg3log`의 DL + 그 리플레이 참값이다.
3. 한 판 수: 켜짐 띠(12.8)와 같은 하나의 판 수로 **비-oresund 판**(상대마다 6판)을 쓴다. 고정 다섯 30판, 다른 다섯 30판(끝난 판 수대로), 합 60판. oresund는 경제 맵이라 C1·C2·C3가 서지 않게 짜여 있다(w1: oresund에서 이름 지음 0이어야 함). 그래도 oresund 판의 줄은 w1과 identity에서 본다.
4. "이름이 있는 판"은 판에 `raid name`이 하나라도 있는 것이다(라운드 제한 없음). §14.1 예측("r150 전")은 `name <= r150` 열로 따로 적었다. C2 띠는 `pass spike` ≤ r300이다. 띠 아래 판에 대한 거름 줄(`raid waitsum`, `raid wait`, `pass skip`, `pass none reach=`, `lau known`)은 `fired28.json`에 판마다 있다.

**켜짐과 잘못 켜짐 (12.6)**
5. w2는 글 그대로다: 이름 라운드 앞에 그 번호의 `give`가 있고 그 뒤 `task_drop b<n>@`이 이름 라운드 전에 없으면 일을 쥐고 있었다. 번호 n은 `raid name`의 `n=`이다. 로그의 `give`는 코어 로그의 `V3CLOG give`, `task_drop`은 빌더 로그다.
6. w3의 K는 b − 1에 산 적 하베스터·컨베이어·분배기가 t의 체비쇼프 1에 있는 것이다. w5는 "원정꾼 시야(r² 20)에 든 적이 있는 적 가시"를 그 가시가 산 라운드 q ∈ [태어남, b]에 원정꾼 칸(`bpos`)이 r² 20 안이었는지로 읽었다(b 자신 포함). 놓는 칸 t 자신은 뺀다.
7. v1은 "원정꾼이 C2 줄로 놓음"이다. 원정꾼은 `raid start` 줄부터 그 유닛 자신의 `raid end`/`raid stop` 줄까지다. 그 뒤 같은 빌더가 C2로 놓은 것은 보통 빌더의 일이라 v1에 세지 않고 `info_pass_by_former_raider`로 따로 적었다. v2는 놓은 라운드의 빌더 칸에서 맨해튼 거리가 "적 코어 블록까지 < 우리 코어 블록까지"가 아니면 우리 쪽 반이다. v4는 DL `st=`가 squad·explore·guard·sweep이 아니면 센다(`turn` 갈래를 따로 보지 않음; 짓기가 `st`를 그 네 곳에서만 찍는다). v5는 `salvo > 0`이고 `ti < salvo + hv`다.
8. z1은 `lau known/avoid/forced/refuse/stepoff/noexit/stand_drop`의 런처 칸에 그 라운드 산 적 런처가 참값에 없는 줄이다. 그 칸에 그 전에 런처가 있었다가 이미 없어진 것은 z1이 아니라 "앎 갈래"(`z1_know`)로 따로 센다. z2는 글이 "지뢰 검사 없이 걸음"인데 로그에서 검사 여부를 볼 수 없어, **대리량**으로 읽었다: 비켜서기의 도착 칸에서 같은 라운드에 그 빌더가 지뢰로 죽은 것. z3는 선택 갈래(raid·pass·explore·sweep·guard)의 `lau forced`다.
9. `raid wait`가 서지 않은 조건을 모두 찍는다(§13.3). 이 폴더는 `why=`의 값을 그대로 센다.

**제 몫 (12.3, 12.4, 13.3, 14.2)**
10. 장면은 두 로컬 팔(`react_pkg3log_<FROM>`, 부품 끈 `react_noc{1,2}log_<FROM>`)의 **팔** 쪽 첫 `raid spike`/`pass spike` 줄이다. FROM = 팔의 기록 판이 서버 판과 갈린 라운드와 부품 끈 기록 판이 서버 판과 갈린 라운드 가운데 이른 쪽 − 1이다. 팔은 서버 판과 늘 같았으므로 FROM은 곧 부품 끈 판의 첫 갈림 − 1이다. 갈림이 없으면(부품이 한 번도 서지 않음) 쌍이 없다.
11. F1은 **진짜 서버 판**(`g["path"]`)과 팔의 react 판에 `branch.fidelity`를 댄 것이다(짓기의 연기 시험은 기록 판을 서버 대신 썼다). F2는 `fid.f2`(12.3 면제 + 14.2 면제)다. 14.2 면제를 빼고 센 값(`F2 ok (without 14.2)`)과 면제로 뺀 줄 수는 따로 적었다.
12. (i) 귀속: K 건물이 죽은 라운드 d − 1에 그 건물 곁(체비쇼프 1)에 산 우리 가시 가운데 가장 먼저 태어난 것(같으면 id)이 t이면 t의 몫이다. 까닭은 `Game.cause`의 값이다(spike). (ii)는 "죽은 K 건물 가운데 하나라도 반사실에서 같은 칸·같은 종류가 b + 9에 살아 있음"이다. (i)이 서고 (ii)가 안 서면 "구분 안 됨(반사실도 잃음 또는 없음)"이다.
13. 빗나감 갈래는 한 장면에 여러 라벨이 붙을 수 있게 센다(x1 K 칸의 적 heal [b, b + 9], x2 우리 가시 t가 b + 9 전에 죽음, x3 [b + 1, b + 9]에 K 칸에 적 봇, x5 판이 b + 9 전에 끝남). x4는 K가 모두 self_removed, x6은 K가 죽었는데 귀속이 t가 아니거나 까닭이 우리 포탑·빌더인 것(구분 안 됨). K가 하나도 안 죽고 x1·x2·x3·x5가 없으면 "설명되지 않음"이고, 그 안에서 `no_fire`(t가 [b + 1, b + 9]에 한 번도 안 쏨)와 `other`를 가른다. 일부 K만 죽고 모두 우리 가시 밖이 아니며 spike 귀속이 아닌 것은 `other_deaths`로 남긴다.
14. "잴 수 없음" 몫은 부품마다, 상대를 합친 장면 수 대 (F1 또는 F2가 서지 않은 장면 수)다. 1/3 선은 장면 수 ÷ 3으로 적었다.

**비용 (12.2, 13.3)**
15. 원정 단위: C1은 그 판 팔의 `raid spike` 줄 가운데 b ≤ 150 전부, C2는 첫 `pass spike`를 놓은 빌더의 b ≤ 150 `pass spike` 전부다. 건물 가치는 (b_i − 1)이 아니라 b_i의 상대 배율, 한 건물은 한 번만 센다. 끊긴 흐름은 (하베스터, 라운드)를 원정에서 한 번만 센다. 하베스터 자리가 b_i − 1에 코어까지 이어졌고 하류가 K_i 칸을 지나는 것만 든다. 팔에서 "이어지지 않음"은 죽음도 포함한다(12.2 (나)).
16. 가시 값은 DL `ti0 − ti`(12.2 (다)); 모형값 `floor(20 × 우리 배율 / 100)`도 함께 적었다. 배율 값은 10 ÷ (b_i의 우리 배율) × (b_i, min(H_i, 그 가시의 죽음)]에 태어난 우리 건물·빌더의 값(`BASE × 태어난 때 배율 − 1`)이다(12.2 (다): "[b_i, …]"를 b_i 자신은 뺀 반열린 구간으로 읽음: b_i의 짓기는 가시를 놓은 같은 라운드라 아직 +10이 없다).
17. **지연(12.2 (라))의 글이 정하지 않은 곳**: a′ = "팔에서 그 광석을 누군가에게 준 첫 라운드"에서 팔의 give가 a **앞**에 있으면 어떻게 하나? 세 읽기를 다 적었다. `lit`(글 그대로: 팔의 give 가운데 a 이상인 첫 것, 없으면 r_close + 1), `any`(팔이 a 앞이나 같은 라운드에 그 광석을 준 적이 있으면 지연 0, 아니면 lit), `occ`(반사실의 k번째 give를 팔의 k번째 give와 맞춤). 비용 빗나감 몫은 읽기마다 따로 적었다. 어느 것이 규칙의 뜻인지는 정하지 않았다. 코어 `give` 줄은 그 판 로컬 로그에서 읽었다. r_close = min(판 끝, `raid end` 라운드, 190)이다. `raid end`가 없으면 판 끝이다. C2는 지연 0이다.
18. "비용 빗나감 판"은 첫 장면이 센 적중(충실도 통과)인 판의 원정만 센다(12.2 (가)). 이 폴더는 모든 원정의 값도 같이 적고, 센 적중 판의 부분집합을 따로 보인다. 비용 줄에는 판정 칸이 없다.
19. 배율 항 몫(§13.3, 서술): 쓴 것 가운데 배율 값의 몫을 두 꼴로 적었다. (지연 lit을 넣은 쓴 것 대비, 가시 + 배율만 대비).

**해로움 (12.7, 13.1)**
20. 같은 r: 팔과 반사실 가운데 짧은 판의 끝과 150 가운데 작은 값이다. "이어진 Ti 하베스터"는 `graphfeat` 흐름 그래프에서 코어에 닿고 광석이 Ti인 하베스터 칸 수다. C1 (나1)은 반사실 코어 로그의 `give ore=(x,y) w=n`(n = 원정꾼 번호, [r_name, 150])의 광석 칸이 반사실 r150에 이어진 Ti이고 팔에는 그 칸에 이어진 우리 Ti가 없음이다(하베스터는 광석 칸 위에 선다고 읽음). (나2)는 반사실의 `pkg3 turn br=ld|hold|defend u=<n>` 줄이 [r_name, 150]에 하나 이상이다. C2는 (가) 팔이 적고, (나) r_part ∈ {첫 `pass spike` 라운드, 그 − 1}, (다) [r_part, r150]의 우리 빌더 죽음 수가 팔·반사실에서 같음이다.

**C3 (12.4, 12.5, 13.2)**
21. (ㄴ)에서 알던 런처는 두 정의를 나란히 적었다. truth = 12.5의 정의(런처가 r에 살고, r − 2 이전에 태어났고, [태어남, r − 1]의 어느 턴 끝에 그 빌더의 시야 r² 20에 듦). DL = 그 빌더의 `lau known` 줄(그 라운드 이후 알던 것; 런처의 나이를 묻지 않으므로 truth가 "새 런처"로 가르는 것과 겹칠 수 있다: 이 표본의 DL-알던 던짐 죽음 2건은 모두 y1 갈래(새 런처)이기도 하다). 분자 T는 던짐 죽음의 라운드 r에서 r − 1에 곁에 있던 런처 가운데 하나가 그 빌더에게 알던 런처였던 것이다. 분모 X는 알던 런처의 체비쇼프 3 안에서 턴을 끝낸 빌더-라운드다. v20 창(바탕)은 truth 정의로만 센다(DL이 없음).
22. y3는 몫이 "턴 순서를 정확히 모르면 가를 수 없다". 그래서 곁에 런처가 없던 던짐 죽음("none") 가운데 그 빌더보다 늦게 태어난 런처가 r − 1의 칸에서 체비쇼프 2에 있었던 것을 y3 후보로 셌다(한 걸음 들어서면 곁이 되는 것). y4는 그 빌더의 `lau noexit`가 r − 1 또는 r에 있음. y5는 `lau forced`가 r − 1 또는 r에 있음(의무 갈래 대 선택 갈래로 가름). y1(새 런처)은 P46이 "지은 라운드에 던지지 않는다"고 답했으므로 짓기 문서대로 비켜서기 결함(설명되지 않음)의 후보다. 이 폴더는 판정하지 않고 수만 적는다.
23. A(알던 런처 곁에서 턴을 끝낸 라운드)의 설명: 같은 라운드에 그 빌더의 `lau noexit`가 있으면 y4, 같은 라운드에 `lau forced` 의무 갈래가 있으면 y5-의무, 선택 갈래 `forced`는 y5-선택(설명되지 않음), 어느 줄도 없으면 설명 없음이다.
24. (ㄱ)의 바탕 판은 v20 holdn 창 35판 + 셈 표본 P의 v20 판 가운데 던짐 죽음(우리 빌더가 지뢰 위로 던져져 죽음)이 있는 비-oresund 판이다. P의 리플레이는 다른 세션 스크래치에 있어 읽기만 했다. 팔 = base26 + C3(`c3log` 폴더), 참조 = base26(`baselog`), 둘 다 + MARK + LOG이고 같은 기록 인형·같은 seed다. 참조가 바탕 판과 갈리면(identity) 그 판은 뺀다. 장면은 바탕 서버 판의 첫 던짐 죽음(라운드 r_t, 빌더 id u)이다. 팔에서 u는 같은 id의 빌더다(생성 차례가 같으면 id가 같음).
25. (ㄱ) "던져지지 않음"은 [r_t − 1, r_t]의 두 라운드에서 u의 칸이 한 걸음(맨해튼 1)을 넘게 옮겨지지 않음이다. "r_t + 20에 살아 있음"은 판이 더 일찍 끝나면 min(r_t + 20, 판 끝)에서 산 것이다. F1은 참조 react 판이 서버 판과 갈린 첫 라운드가 없거나 r_t보다 뒤임이다. F2는 팔 판의 [r_t − 2, r_t]에서 참조 판의 u 칸(r_t − 1)의 체비쇼프 2 안에 팔에서 선 상대 유닛의 PUPPET_FAIL/REPATH/RETRY 줄 수다. 기록된 `launch` 행동의 줄은 따로 뺐다(대상 u가 팔에서 곁에 없을 수 있어서: C3가 한 일).

**반응과 §12.9 (7.5)**
26. R1의 가시 수명은 우리 가시가 죽은 것만 중앙값을 냈다(살아 끝난 가시는 따로 "alive at end"). 40라운드 아래 수를 함께 적었다. x1의 heal은 b ≤ 150의 모든 원정·지나가며 가시 곁 K 칸에 대해 [b, b + 9]의 적 heal 이벤트 수다(첫 장면만이 아님).
27. R2: 원정꾼 = `raid start` 줄의 빌더 + C1·C2 가시를 놓은 빌더. 죽음 까닭은 지뢰(던짐: 죽기 전 라운드 위치에서 한 걸음 넘게 옮겨졌는지로 가름 / 걸어서)·spike·turret·builder·self_removed·other다. 빌더의 사망 칸이 없어 마지막 위치 `bpos[d − 1]`을 대어 `Game.cause`를 썼다. 지뢰 지우기 = 그 빌더가 적 지뢰 칸을 공격한 이벤트 수(`g.attacks`, 공격자 id가 그 빌더).
28. R3의 "상대의 우리에 대한 공격 가시(≤ r150)"는 arg12-fix의 정의(우리 사슬 건물이 b − 1에 체비쇼프 1)다. 바탕은 같은 고정 다섯의 v20 창이다.
29. R4의 다시 잇기 간격: 우리 가시가 죽인 K 건물이 죽은 라운드 d부터, 같은 칸에 같은 종류의 건물이 새로 태어난 첫 라운드까지의 라운드다. 끝까지 안 지어진 것은 따로 센다.
32. 장면마다 첫 가시만 센다는 규칙(F4)에 따라 `scene`은 팔의 첫 줄이고, 그 판의 둘째 가시부터는 비용·해로움에만 든다. 팔의 기록 판은 서버 판과 70/70 같았으므로(`r_div_arm` 모두 None) FROM은 부품 끈 판의 첫 갈림 − 1이다.
33. 해로움 칸은 부품마다 "팔 대 부품 끔" 쌍이 있는 판(부품이 한 번이라도 서서 반사실이 서버 판과 갈린 판)에서만 센다.
34. 하나의 건물(K)은 한 가시에만 귀속한다(가장 먼저 태어난 곁 가시). C1과 C2가 같은 칸 둘레를 쳤으면 먼저 놓은 쪽 장면의 K다(12.4 x6의 같은 뜻). 두 부품의 반사실은 각각 다른 부품을 켠 채이므로 "부품만 끈" 판이다.
30. §12.9 시험: "원정꾼이 r150 전에 `dead`로 끝남"은 core의 `raid end why=dead` 줄이 아니라 원정꾼 유닛의 리플레이 사망 라운드 ≤ 150으로 읽었다(`dead`는 core가 workers에서 빠진 것을 보고 찍어 늦을 수 있음). "그 전 10라운드 안의 `raid target`"은 그 사망 라운드 − 10 이상, 사망 이하의 `raid target` 줄이다. `kind=cut|ring`의 가시당 이득은 12.2의 이득(죽인 K의 값 + 끊긴 라운드 × 2.5)이고, 끊긴 라운드는 처음 세어진 가시에 붙는다(반사실이 있는 원정만).

**지렛대 (항목 8)**
31. lever-count의 정의를 그대로 썼다: `graphfeat.flow_features`의 `connected_ti`를 r150 턴 뒤 상태에서 센다. r150에 닿지 못한 판(그 전에 끝남)은 그 판 수에서 뺀다(표의 "games with r150"). 닿은 판이 달라 합은 판 수로 나눈 평균으로 견줬다. v20 창에서 같은 상대의 자리가 달라질 수 있는 두 팀(Cookie SE, Erebus)은 같은 자리 짝을 따로 만들지 않았고 "쌍(상대·맵)" 표에서 자리가 달라도 함께 묶었다.
