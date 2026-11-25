# 논증 8 서버 시험 재료 (1단계 기계 일, 판정 없음)

만든 날 2026-11-25. 판단은 메인 세션이 한다. 아래는 세고 읽은 것뿐이다. 근거 계획: `docs/selection-argument-8.md` 3.2, 6.1, 6.2, 13 R1·R2·R5.

## 무엇을 돌렸나

| 일 | 명령 | 결과 파일 |
|---|---|---|
| 1 서버 리플레이 175판 받기 | `python3 -I experiments/2026-11-25-arg8-material/dl.py` | `dl.txt`(175판, 이미 있던 73, 새로 받음 102, 실패 0, 따로 둔 판 0) |
| 2·4 짝 비교(위약 base1 대 base5, 팔 대 base1, 팔 대 base5) | `python3 -I experiments/2026-11-25-arg8-material/pairdiff.py` | `pairdiff.txt`, `pairs.jsonl`(245줄) |
| 3 팔 켜진 자리 따뜻한 다시 두기 105판 | `python3 -I experiments/2026-11-25-arg8-material/fires.py --jobs 4` | `fires/<판>.json`, `fires_log.txt` |
| 2·4·5 표 | `python3 -I experiments/2026-11-25-arg8-material/summarize.py > summary.md` | `summary.md`, `pairs_flagged.json` |
| 6 그림 | `python3 -I experiments/2026-11-25-arg8-material/frames.py --cap 40` | `frames/`, `frames_index.json`, `frames.txt` |

공통 도우미 `common.py`: 25 경기 175판의 팔 이름(base1 = v15 처음 5경기, base5 = 나머지 5, `tally.py`와 같은 규칙), 자리, 씨(`mapSeed`, 프로그램 안에서만 읽음), 따로 둔 판 거름(두 팀 id로 `Holdout.why`). 금지 맵 여덟은 assert로 막았고 나타나지 않았다. 리플레이는 레포 밖(`$FLORENT_SCRATCH`)에 있다.

올린 폴더 해시 확인(모든 .py 이어 붙인 sha256 앞 16자): ship3d d48d25f09fe1dcc7, ship3d_hold 4d07fa0ac2721c88, ship3d_ring d85a7a04f6302897, ship3d_risk cc980e704cf5554f. `upload.md`와 모두 같다.

다시 두기 방법(R1): 서버 팔 리플레이에서 `branch.build_script`(상대 팀 id로 따로 둔 판 거름) → 상대 자리의 기록 인형(`branch.write_puppet` mode record, until 없음) → `fcode run <우리 팔 업로드 폴더 또는 인형> ... maps/<맵>.map26 --seed <그 판 mapSeed> --tle 10 --json --replay <scratch>`, 우리 자리는 서버 자리 그대로 → `branch.fidelity(서버, 로컬)` → `dl_decode.read(로컬, bots/v15/params.py, 우리 자리)`. 팔의 방법: hold = (`line.heal`, `harvester_hold`) 줄의 heal·keep, ring = (`chain.plan`, `ring`) barrier, risk = (`chain.plan`, `risk`) detour(`params.py` DL_COLOURS, `dec_line.py:217,409`, `dec_claim.py:848,941`). 시험 두 판(hold EMPEROR fano, ring EMPEROR dovre)을 먼저 돌려 first_divergence null, DL 줄을 읽음을 확인한 뒤 105판 모두 돌렸다.

## 주요 수치

- **fidelity**: 105판 모두 first_divergence null(서버 판과 같음). "켜진 자리 못 찾음" 0판. 오류로 못 돈 판 0.
- **켜진 판 수**(팔의 방법 DL 줄이 하나 이상, 35판 중): hold 14, ring 9, risk 21. 기대 20.4(16..25), 6.7(5..8), 12.1(8..17)는 6.1의 숫자이고 비교 판단은 하지 않았다. 상대별은 아래 5절 표.
- **위약**(28칸 비교 가능, 7칸 자리 다름): 먼저 갈린 쪽 상대 15, 우리 7, 끝까지 같음 6. r30 전에 갈린 칸 12/28(우리 쪽 6, 상대 쪽 12). 위약에서 우리가 먼저 갈린 칸이 7(6.2 읽는 법 "SHIP3D가 서버에서 결정적이지 않다" 꼴에 해당하는 재료).

## 이상한 점 (확인된 사실, 읽는 법은 메인 세션)

1. **자리가 팔마다 다르다.** 같은 상대와 맵에서 팔 판과 바탕 판이 서로 다른 자리(A/B)인 짝이 많다. 자리가 다르면 유닛이 태어난 칸이 달라 (종류, 태어난 칸, 차례) 맞춤이 안 되어 r_div를 셀 수 없다(표에 "자리 다름"). 자리 표:

| 상대 | base1 | base5 | hold | ring | risk |
|---|---|---|---|---|---|
| Cookie SE | B | B | A | A | B |
| EMPEROR Tung | B | B | B | B | A |
| Erebus | B | B | B | A | A |
| Pantheon | B | B | B | A | A |
| Torsko | B | A | A | A | B |

   같은 자리 짝 수: hold 대 base1 21/35, 대 base5 28/35, ring 7/35, 14/35, risk 14/35, 7/35, 위약 28/35.
2. **경기마다 mapSeed가 다르다.** 짝 245개 중 씨가 같은 짝 0개. 따라서 팔과 바탕은 같은 칸이어도 같은 씨의 판이 아니다. 위약에서 우리가 갈린 칸이 22/28(그중 r30 전 6)이다. 원인(씨가 봇의 난수나 상대에 닿는지)은 확인하지 않았다.
3. **상대가 먼저 갈린 짝이 많다**(위약 15/28). 상대 r_opp가 3(Cookie SE)인 칸이 여럿이다.
4. **hold 켜짐 가운데 DL 줄은 heal과 keep 둘이다.** 켜진 판 수는 둘 중 하나라도 있는 판이다.
5. **ring은 dovre에서 다섯 상대 모두 r1에 켜졌다**(자리는 EMPEROR B, 나머지 넷 A). 자리 A인 네 상대는 senja에서도 r17에 켜졌고, 자리 B인 EMPEROR는 dovre만 켜졌다. 6.1이 자리 B와 자리 A에 각각 적어 둔 예측 꼴과 같다. 그 밖의 맵에서는 안 켜졌다. Torsko dovre는 barrier 줄이 5개(r1, 271, 538, 813, 964).
6. **팔이 지고 base1이 이긴 칸**(arm 0, base1 1)과 짝의 사정:

- hold Cookie SE hallands: 자리 A/B (자리 다름: r_div 없음, 그림 못 뽑음)
- ring Cookie SE hallands: 자리 A/B (자리 다름: r_div 없음, 그림 못 뽑음)
- hold Cookie SE heimaey: 자리 A/B (자리 다름: r_div 없음, 그림 못 뽑음)
- ring Cookie SE heimaey: 자리 A/B (자리 다름: r_div 없음, 그림 못 뽑음)
- risk Cookie SE heimaey: 자리 B/B (r_div 27, r_opp 3)
- ring Erebus senja: 자리 A/B (자리 다름: r_div 없음, 그림 못 뽑음)
- risk Erebus senja: 자리 A/B (자리 다름: r_div 없음, 그림 못 뽑음)
- ring Torsko fano: 자리 A/B (자리 다름: r_div 없음, 그림 못 뽑음)
- hold Torsko tjorn: 자리 A/B (자리 다름: r_div 없음, 그림 못 뽑음)
- hold Torsko heimaey: 자리 A/B (자리 다름: r_div 없음, 그림 못 뽑음)
- ring Torsko heimaey: 자리 A/B (자리 다름: r_div 없음, 그림 못 뽑음)

   자리가 같아 r_div가 있는 것만 r_div, r_div+15 그림을 뽑았다(1칸).
7. 그림의 바탕1 판이 자리가 다른 판이면 같은 칸의 다른 자리 판이다(내용: 우리 쪽이 반대 시작 위치).
8. 그림 한 칸은 라운드가 판 끝을 넘으면 마지막 라운드로 줄였다(`frames.txt`의 clamped 줄).
9. "kind" 열(3.2 4 (라))은 기계 맞대기다: hold = 우리만 한 수가 H 곁 직교 이웃으로 걷기 또는 H 고치기, ring = H 근처(체비쇼프 2) barrier, risk = 팔에만 있는 컨베이어·스플리터 짓기. 걷기만 달라진 ring의 갈림은 "other"로 적혔다(고리로 가는 걸음인지는 안 봤다). "arm has no action there"는 우리 팔 쪽에 갈림 수가 없고 기준 쪽에만 있다는 뜻이다.

## 표 (summarize.py 출력 그대로)

## 위약 짝 (base1 대 base5, 35칸)

| 상대 | 맵 | 자리 b1/b5 | r_div(우리) | r_opp(상대) | 먼저 | 승(b5/b1) | 끝 라운드(b5/b1) |
|---|---|---|---|---|---|---|---|
| Cookie SE | senja | B | 24 | 3 | opp | 0/0 | 328/323 |
| Cookie SE | oresund | B | - | - | none | 1/1 | 1000/1000 |
| Cookie SE | fano | B | 13 | 3 | opp | 0/0 | 159/507 |
| Cookie SE | dovre | B | 40 | 3 | opp | 0/0 | 354/1000 |
| Cookie SE | hallands | B | 73 | 3 | opp | 1/1 | 233/236 |
| Cookie SE | tjorn | B | 11 | 3 | opp | 0/0 | 742/376 |
| Cookie SE | heimaey | B | 38 | 5 | opp | 1/1 | 202/180 |
| EMPEROR Tung | senja | B | - | - | none | 0/0 | 135/135 |
| EMPEROR Tung | oresund | B | - | - | none | 0/0 | 1000/1000 |
| EMPEROR Tung | fano | B | 49 | 171 | us | 0/0 | 253/234 |
| EMPEROR Tung | dovre | B | 107 | 167 | us | 0/0 | 332/949 |
| EMPEROR Tung | hallands | B | 161 | 122 | opp | 0/0 | 1000/1000 |
| EMPEROR Tung | tjorn | B | 161 | 147 | opp | 1/1 | 263/261 |
| EMPEROR Tung | heimaey | B | - | - | none | 0/0 | 168/168 |
| Erebus | senja | B | 95 | 76 | opp | 0/1 (다름) | 859/144 |
| Erebus | oresund | B | - | - | none | 0/0 | 1000/1000 |
| Erebus | fano | B | 89 | 125 | us | 0/0 | 373/914 |
| Erebus | dovre | B | 186 | 368 | us | 0/0 | 1000/1000 |
| Erebus | hallands | B | 53 | 51 | opp | 0/0 | 440/678 |
| Erebus | tjorn | B | 23 | 29 | us | 0/0 | 1000/1000 |
| Erebus | heimaey | B | 36 | 70 | us | 0/0 | 160/170 |
| Pantheon | senja | B | 39 | 41 | us | 0/0 | 329/156 |
| Pantheon | oresund | B | - | - | none | 1/1 | 1000/1000 |
| Pantheon | fano | B | 9 | 7 | opp | 0/0 | 672/321 |
| Pantheon | dovre | B | 136 | 13 | opp | 0/0 | 655/1000 |
| Pantheon | hallands | B | 66 | 8 | opp | 0/0 | 1000/1000 |
| Pantheon | tjorn | B | 25 | 6 | opp | 0/0 | 1000/1000 |
| Pantheon | heimaey | B | 31 | 15 | opp | 0/0 | 165/180 |
| Torsko | senja | B/A | 자리 다름: 비교 안 함 | | | 1/1 | 146/132 |
| Torsko | oresund | B/A | 자리 다름: 비교 안 함 | | | 1/1 | 1000/1000 |
| Torsko | fano | B/A | 자리 다름: 비교 안 함 | | | 0/1 | 1000/81 |
| Torsko | dovre | B/A | 자리 다름: 비교 안 함 | | | 0/0 | 1000/1000 |
| Torsko | hallands | B/A | 자리 다름: 비교 안 함 | | | 0/0 | 1000/1000 |
| Torsko | tjorn | B/A | 자리 다름: 비교 안 함 | | | 0/1 | 1000/375 |
| Torsko | heimaey | B/A | 자리 다름: 비교 안 함 | | | 0/1 | 1000/189 |

위약 요약: 35칸 중 자리가 같아 비교할 수 있는 칸 28, 자리 다른 칸 7(비교 안 함).
- 비교 가능 28칸의 '먼저'(처음 갈린 쪽): {'opp': 15, 'none': 6, 'us': 7}
- 우리가 갈린 칸(r_div 있음) 22, 상대가 갈린 칸(r_opp 있음) 22, 둘 다 같음 6
- r30 전에 갈린 칸: 어느 쪽이든 12/28, 우리 6, 상대 12 (35칸 전체 분모면 12/35)
- 승자가 다른 칸: 비교 가능 28칸 중 1, 자리 다른 칸 포함 35칸 중 4
- 모든 짝에서 mapSeed 같은 짝 수: 0 / 245 (경기마다 씨가 다름)
- 위약에서 끝 라운드가 서로 다른 칸: 21

## 팔별 켜짐 (국지 따뜻한 다시 두기, 팔 업로드 폴더 + 상대 인형 + 서버 씨)

fidelity: 105판 중 first_divergence null 105, 갈림 0

| 팔 | Cookie SE | EMPEROR Tung | Erebus | Pantheon | Torsko | 합(켜진 판) | 기대(5%..95%) |
|---|---|---|---|---|---|---|---|
| hold | 5/7 | 1/7 | 5/7 | 2/7 | 1/7 | 14/35 | 20.4 (16..25) |
| ring | 2/7 | 1/7 | 2/7 | 2/7 | 2/7 | 9/35 | 6.7 (5..8) |
| risk | 6/7 | 4/7 | 5/7 | 4/7 | 2/7 | 21/35 | 12.1 (8..17) |

켜진 판 수 = 팔의 방법 DL 줄이 하나 이상인 판. hold의 DL 줄에는 heal(켬)과 keep(지킴)이 있다.

| 팔 | 상대 | 맵 | 자리 | 줄 수 | heal/keep 또는 chosen | 첫 라운드 | 첫 켜짐 유닛·칸 |
|---|---|---|---|---|---|---|---|
| hold | Cookie SE | senja | A | 5 | {'heal': 2, 'keep': 3} | 70 | b2@3 (23, 1) |
| hold | Cookie SE | fano | A | 11 | {'heal': 9, 'keep': 2} | 16 | b0@1 (6, 7) |
| hold | Cookie SE | hallands | A | 2 | {'heal': 2} | 179 | b2@3 (17, 9) |
| hold | Cookie SE | tjorn | A | 2 | {'heal': 1, 'keep': 1} | 180 | b2@3 (9, 15) |
| hold | Cookie SE | heimaey | A | 9 | {'heal': 6, 'keep': 3} | 55 | b3@4 (9, 2) |
| hold | EMPEROR Tung | fano | B | 9 | {'heal': 6, 'keep': 3} | 13 | b0@1 (9, 8) |
| hold | Erebus | senja | B | 1 | {'heal': 1} | 31 | b3@4 (23, 18) |
| hold | Erebus | fano | B | 10 | {'heal': 6, 'keep': 4} | 21 | b3@4 (7, 14) |
| hold | Erebus | dovre | B | 1 | {'heal': 1} | 132 | b3@4 (17, 16) |
| hold | Erebus | hallands | B | 2 | {'heal': 2} | 45 | b2@3 (21, 25) |
| hold | Erebus | tjorn | B | 1 | {'heal': 1} | 33 | b0@1 (12, 15) |
| hold | Pantheon | fano | B | 3 | {'heal': 2, 'keep': 1} | 19 | b0@1 (8, 8) |
| hold | Pantheon | tjorn | B | 4 | {'heal': 3, 'keep': 1} | 38 | b1@2 (12, 15) |
| hold | Torsko | fano | A | 1 | {'heal': 1} | 48 | b0@1 (8, 1) |
| ring | Cookie SE | senja | A | 2 | {'barrier': 2} | 17 | b1@2 (23, 1) |
| ring | Cookie SE | dovre | A | 1 | {'barrier': 1} | 1 | b0@1 (5, 1) |
| ring | EMPEROR Tung | dovre | B | 1 | {'barrier': 1} | 1 | b0@1 (29, 25) |
| ring | Erebus | senja | A | 1 | {'barrier': 1} | 17 | b1@2 (23, 1) |
| ring | Erebus | dovre | A | 1 | {'barrier': 1} | 1 | b0@1 (5, 1) |
| ring | Pantheon | senja | A | 1 | {'barrier': 1} | 17 | b1@2 (23, 1) |
| ring | Pantheon | dovre | A | 1 | {'barrier': 1} | 1 | b0@1 (5, 1) |
| ring | Torsko | senja | A | 1 | {'barrier': 1} | 17 | b1@2 (23, 1) |
| ring | Torsko | dovre | A | 5 | {'barrier': 5} | 1 | b0@1 (5, 1) |
| risk | Cookie SE | senja | B | 1 | {'detour': 1} | 27 | b0@1 (23, 10) |
| risk | Cookie SE | fano | B | 9 | {'detour': 9} | 44 | b3@4 (11, 5) |
| risk | Cookie SE | dovre | B | 10 | {'detour': 10} | 191 | b0@156 (17, 16) |
| risk | Cookie SE | hallands | B | 1 | {'detour': 1} | 135 | b2@3 (25, 17) |
| risk | Cookie SE | tjorn | B | 9 | {'detour': 9} | 17 | b0@1 (12, 16) |
| risk | Cookie SE | heimaey | B | 2 | {'detour': 2} | 35 | b2@3 (13, 19) |
| risk | EMPEROR Tung | senja | A | 1 | {'detour': 1} | 27 | b2@3 (22, 8) |
| risk | EMPEROR Tung | fano | A | 4 | {'detour': 4} | 57 | b2@3 (8, 1) |
| risk | EMPEROR Tung | hallands | A | 1 | {'detour': 1} | 232 | b1@2 (17, 9) |
| risk | EMPEROR Tung | heimaey | A | 2 | {'detour': 2} | 38 | b0@1 (10, 2) |
| risk | Erebus | senja | A | 2 | {'detour': 2} | 42 | b1@2 (15, 5) |
| risk | Erebus | fano | A | 2 | {'detour': 2} | 20 | b0@1 (7, 7) |
| risk | Erebus | hallands | A | 5 | {'detour': 5} | 71 | b3@4 (5, 9) |
| risk | Erebus | tjorn | A | 1 | {'detour': 1} | 43 | b3@4 (5, 0) |
| risk | Erebus | heimaey | A | 4 | {'detour': 4} | 24 | b1@2 (12, 0) |
| risk | Pantheon | senja | A | 1 | {'detour': 1} | 88 | b4@35 (23, 1) |
| risk | Pantheon | fano | A | 3 | {'detour': 3} | 18 | b3@4 (9, 6) |
| risk | Pantheon | tjorn | A | 2 | {'detour': 2} | 34 | b0@1 (9, 16) |
| risk | Pantheon | heimaey | A | 1 | {'detour': 1} | 99 | b3@4 (0, 10) |
| risk | Torsko | dovre | B | 3 | {'detour': 3} | 130 | b2@3 (16, 16) |
| risk | Torsko | hallands | B | 26 | {'detour': 26} | 141 | b1@2 (15, 17) |

B1(ring) dovre 상대 5팀 예측과 일어난 일(자리, 켜짐 라운드):
- Cookie SE: 자리 A, 켜짐 [(1, 'barrier')]
- EMPEROR Tung: 자리 B, 켜짐 [(1, 'barrier')]
- Erebus: 자리 A, 켜짐 [(1, 'barrier')]
- Pantheon: 자리 A, 켜짐 [(1, 'barrier')]
- Torsko: 자리 A, 켜짐 [(1, 'barrier'), (271, 'barrier'), (538, 'barrier'), (813, 'barrier'), (964, 'barrier')]
ring이 dovre 밖에서 켜진 판: [('Cookie SE', 'senja', 17), ('Erebus', 'senja', 17), ('Pantheon', 'senja', 17), ('Torsko', 'senja', 17)]

## 팔 대 바탕 짝

자리가 같은 짝만 갈림을 센다(자리가 다르면 유닛 태어난 칸이 달라 맞출 수 없다). 씨(mapSeed)는 모든 짝에서 다르다.

| 팔 | 기준 | 짝 수 | 같은 자리 | 팔 켜짐 & 같은 자리 | 그 중 r_div≥첫 켜짐 | r_opp≥r_div(또는 갈림 없음) | 끝까지 같음 |
|---|---|---|---|---|---|---|---|
| hold | base1 | 35 | 21 | 8 | 6 | 5 | 4 |
| hold | base5 | 35 | 28 | 9 | 7 | 5 | 7 |
| ring | base1 | 35 | 7 | 1 | 1 | 1 | 2 |
| ring | base5 | 35 | 14 | 3 | 3 | 3 | 4 |
| risk | base1 | 35 | 14 | 8 | 2 | 2 | 2 |
| risk | base5 | 35 | 7 | 6 | 2 | 0 | 1 |

켜진 판(팔 DL 줄 있음)의 짝 상세. 열: r_div, r_opp = 같은 칸 기준 판과의 첫 갈림(우리/상대), 첫 켜짐 = 팔 DL 첫 줄 라운드, 승 = 팔/기준(1 이김), kind = 우리 첫 갈림 수의 종류(3.2 4(라) 맞대기, 판정 아님).

| 팔 | 상대 | 맵 | 기준 | 자리 팔/기준 | 첫 켜짐 | r_div | r_opp | r_div≥켜짐 | r_opp≥r_div | 승 팔/기준 | 끝 팔/기준 | kind |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| hold | Cookie SE | senja | base1 | A/B | 70 | 자리 다름 | | | | 0/0 | 210/323 | |
| hold | Cookie SE | senja | base5 | A/B | 70 | 자리 다름 | | | | 0/0 | 210/328 | |
| hold | Cookie SE | fano | base1 | A/B | 16 | 자리 다름 | | | | 0/0 | 262/507 | |
| hold | Cookie SE | fano | base5 | A/B | 16 | 자리 다름 | | | | 0/0 | 262/159 | |
| hold | Cookie SE | hallands | base1 | A/B | 179 | 자리 다름 | | | | 0/1 | 427/236 | |
| hold | Cookie SE | hallands | base5 | A/B | 179 | 자리 다름 | | | | 0/1 | 427/233 | |
| hold | Cookie SE | tjorn | base1 | A/B | 180 | 자리 다름 | | | | 0/0 | 505/376 | |
| hold | Cookie SE | tjorn | base5 | A/B | 180 | 자리 다름 | | | | 0/0 | 505/742 | |
| hold | Cookie SE | heimaey | base1 | A/B | 55 | 자리 다름 | | | | 0/1 | 536/180 | |
| hold | Cookie SE | heimaey | base5 | A/B | 55 | 자리 다름 | | | | 0/1 | 536/202 | |
| hold | EMPEROR Tung | fano | base1 | B/B | 13 | 14 | 34 | 예 | 예 | 0/0 | 229/234 | arm has no action there (ref-only: builder_bot@(10,10)#0 move 8 7) |
| hold | EMPEROR Tung | fano | base5 | B/B | 13 | 14 | 34 | 예 | 예 | 0/0 | 229/253 | arm has no action there (ref-only: builder_bot@(10,10)#0 move 8 7) |
| hold | Erebus | senja | base1 | B/B | 31 | 78 | 53 | 예 | 아니오 | 1/1 | 160/144 | hold: move to orthogonal neighbour of H |
| hold | Erebus | senja | base5 | B/B | 31 | 78 | 53 | 예 | 아니오 | 1/0 | 160/859 | hold: move to orthogonal neighbour of H |
| hold | Erebus | fano | base1 | B/B | 21 | 23 | 27 | 예 | 예 | 0/0 | 291/914 | hold: move to orthogonal neighbour of H |
| hold | Erebus | fano | base5 | B/B | 21 | 23 | 27 | 예 | 예 | 0/0 | 291/373 | hold: move to orthogonal neighbour of H |
| hold | Erebus | dovre | base1 | B/B | 132 | 132 | 176 | 예 | 예 | 0/0 | 1000/1000 | other: builder_bot@(26,27)#0 move 14 19 |
| hold | Erebus | dovre | base5 | B/B | 132 | 132 | 176 | 예 | 예 | 0/0 | 1000/1000 | other: builder_bot@(26,27)#0 move 14 19 |
| hold | Erebus | hallands | base1 | B/B | 45 | 48 | 48 | 예 | 예 | 0/0 | 740/678 | arm has no action there (ref-only: builder_bot@(27,27)#1 move 23 25) |
| hold | Erebus | hallands | base5 | B/B | 45 | 48 | 48 | 예 | 예 | 0/0 | 740/440 | arm has no action there (ref-only: builder_bot@(27,27)#1 move 23 25) |
| hold | Erebus | tjorn | base1 | B/B | 33 | 33 | 34 | 예 | 예 | 0/0 | 845/1000 | hold: heal on H |
| hold | Erebus | tjorn | base5 | B/B | 33 | 23 | 29 | 아니오 | 예 | 0/0 | 845/1000 | other: builder_bot@(16,15)#0 heal 11 16 |
| hold | Pantheon | fano | base1 | B/B | 19 | 9 | 7 | 아니오 | 아니오 | 0/0 | 470/321 | hold: move to orthogonal neighbour of H |
| hold | Pantheon | fano | base5 | B/B | 19 | 19 | 16 | 예 | 아니오 | 0/0 | 470/672 | hold: move to orthogonal neighbour of H |
| hold | Pantheon | tjorn | base1 | B/B | 38 | 22 | 6 | 아니오 | 아니오 | 0/0 | 750/1000 | other: builder_bot@(16,14)#0 move 6 13 |
| hold | Pantheon | tjorn | base5 | B/B | 38 | 22 | 8 | 아니오 | 아니오 | 0/0 | 750/1000 | other: builder_bot@(16,14)#0 move 6 13 |
| hold | Torsko | fano | base1 | A/B | 48 | 자리 다름 | | | | 1/1 | 113/81 | |
| hold | Torsko | fano | base5 | A/A | 48 | 74 | 63 | 예 | 아니오 | 1/0 | 113/1000 | other: builder_bot@(5,5)#1 heal 5 6 |
| ring | Cookie SE | senja | base1 | A/B | 17 | 자리 다름 | | | | 0/0 | 234/323 | |
| ring | Cookie SE | senja | base5 | A/B | 17 | 자리 다름 | | | | 0/0 | 234/328 | |
| ring | Cookie SE | dovre | base1 | A/B | 1 | 자리 다름 | | | | 0/0 | 1000/1000 | |
| ring | Cookie SE | dovre | base5 | A/B | 1 | 자리 다름 | | | | 0/0 | 1000/354 | |
| ring | EMPEROR Tung | dovre | base1 | B/B | 1 | 6 | 28 | 예 | 예 | 0/0 | 438/949 | other: builder_bot@(29,26)#0 move 29 23 |
| ring | EMPEROR Tung | dovre | base5 | B/B | 1 | 6 | 28 | 예 | 예 | 0/0 | 438/332 | other: builder_bot@(29,26)#0 move 29 23 |
| ring | Erebus | senja | base1 | A/B | 17 | 자리 다름 | | | | 0/1 | 195/144 | |
| ring | Erebus | senja | base5 | A/B | 17 | 자리 다름 | | | | 0/0 | 195/859 | |
| ring | Erebus | dovre | base1 | A/B | 1 | 자리 다름 | | | | 0/0 | 1000/1000 | |
| ring | Erebus | dovre | base5 | A/B | 1 | 자리 다름 | | | | 0/0 | 1000/1000 | |
| ring | Pantheon | senja | base1 | A/B | 17 | 자리 다름 | | | | 0/0 | 278/156 | |
| ring | Pantheon | senja | base5 | A/B | 17 | 자리 다름 | | | | 0/0 | 278/329 | |
| ring | Pantheon | dovre | base1 | A/B | 1 | 자리 다름 | | | | 0/0 | 1000/1000 | |
| ring | Pantheon | dovre | base5 | A/B | 1 | 자리 다름 | | | | 0/0 | 1000/655 | |
| ring | Torsko | senja | base1 | A/B | 17 | 자리 다름 | | | | 1/1 | 148/132 | |
| ring | Torsko | senja | base5 | A/A | 17 | 22 | 71 | 예 | 예 | 1/1 | 148/146 | other: builder_bot@(17,4)#0 move 24 2 |
| ring | Torsko | dovre | base1 | A/B | 1 | 자리 다름 | | | | 0/0 | 1000/1000 | |
| ring | Torsko | dovre | base5 | A/A | 1 | 6 | 49 | 예 | 예 | 0/0 | 1000/1000 | other: builder_bot@(4,1)#0 move 4 0 |
| risk | Cookie SE | senja | base1 | B/B | 27 | 24 | 7 | 아니오 | 아니오 | 0/0 | 335/323 | other: builder_bot@(17,20)#0 move 17 20 |
| risk | Cookie SE | senja | base5 | B/B | 27 | 33 | 3 | 예 | 아니오 | 0/0 | 335/328 | risk: conveyor/splitter build in arm only |
| risk | Cookie SE | fano | base1 | B/B | 44 | 13 | 5 | 아니오 | 아니오 | 0/0 | 1000/507 | arm has no action there (ref-only: builder_bot@(10,11)#0 move 11 6) |
| risk | Cookie SE | fano | base5 | B/B | 44 | 24 | 3 | 아니오 | 아니오 | 0/0 | 1000/159 | arm has no action there (ref-only: builder_bot@(10,10)#0 move 6 8) |
| risk | Cookie SE | dovre | base1 | B/B | 191 | 40 | 3 | 아니오 | 아니오 | 0/0 | 1000/1000 | arm has no action there (ref-only: builder_bot@(26,29)#0 move 23 21) |
| risk | Cookie SE | dovre | base5 | B/B | 191 | 56 | 3 | 아니오 | 아니오 | 0/0 | 1000/354 | arm has no action there (ref-only: builder_bot@(26,27)#0 move 15 9) |
| risk | Cookie SE | hallands | base1 | B/B | 135 | 44 | 3 | 아니오 | 아니오 | 1/1 | 243/236 | other: builder_bot@(27,28)#0 move 25 14 |
| risk | Cookie SE | hallands | base5 | B/B | 135 | 44 | 3 | 아니오 | 아니오 | 1/1 | 243/233 | other: builder_bot@(27,28)#0 move 25 14 |
| risk | Cookie SE | tjorn | base1 | B/B | 17 | 11 | 3 | 아니오 | 아니오 | 0/0 | 183/376 | arm has no action there (ref-only: builder_bot@(16,14)#0 move 10 16) |
| risk | Cookie SE | tjorn | base5 | B/B | 17 | 19 | 3 | 예 | 아니오 | 0/0 | 183/742 | other: builder_bot@(16,15)#0 move 15 13 |
| risk | Cookie SE | heimaey | base1 | B/B | 35 | 27 | 3 | 아니오 | 아니오 | 0/1 | 159/180 | other: builder_bot@(20,15)#0 move 17 10 |
| risk | Cookie SE | heimaey | base5 | B/B | 35 | 27 | 3 | 아니오 | 아니오 | 0/1 | 159/202 | other: builder_bot@(20,15)#0 move 17 10 |
| risk | EMPEROR Tung | senja | base1 | A/B | 27 | 자리 다름 | | | | 0/0 | 104/135 | |
| risk | EMPEROR Tung | senja | base5 | A/B | 27 | 자리 다름 | | | | 0/0 | 104/135 | |
| risk | EMPEROR Tung | fano | base1 | A/B | 57 | 자리 다름 | | | | 0/0 | 231/234 | |
| risk | EMPEROR Tung | fano | base5 | A/B | 57 | 자리 다름 | | | | 0/0 | 231/253 | |
| risk | EMPEROR Tung | hallands | base1 | A/B | 232 | 자리 다름 | | | | 0/0 | 241/1000 | |
| risk | EMPEROR Tung | hallands | base5 | A/B | 232 | 자리 다름 | | | | 0/0 | 241/1000 | |
| risk | EMPEROR Tung | heimaey | base1 | A/B | 38 | 자리 다름 | | | | 0/0 | 176/168 | |
| risk | EMPEROR Tung | heimaey | base5 | A/B | 38 | 자리 다름 | | | | 0/0 | 176/168 | |
| risk | Erebus | senja | base1 | A/B | 42 | 자리 다름 | | | | 0/1 | 178/144 | |
| risk | Erebus | senja | base5 | A/B | 42 | 자리 다름 | | | | 0/0 | 178/859 | |
| risk | Erebus | fano | base1 | A/B | 20 | 자리 다름 | | | | 0/0 | 366/914 | |
| risk | Erebus | fano | base5 | A/B | 20 | 자리 다름 | | | | 0/0 | 366/373 | |
| risk | Erebus | hallands | base1 | A/B | 71 | 자리 다름 | | | | 0/0 | 1000/678 | |
| risk | Erebus | hallands | base5 | A/B | 71 | 자리 다름 | | | | 0/0 | 1000/440 | |
| risk | Erebus | tjorn | base1 | A/B | 43 | 자리 다름 | | | | 0/0 | 1000/1000 | |
| risk | Erebus | tjorn | base5 | A/B | 43 | 자리 다름 | | | | 0/0 | 1000/1000 | |
| risk | Erebus | heimaey | base1 | A/B | 24 | 자리 다름 | | | | 0/0 | 258/170 | |
| risk | Erebus | heimaey | base5 | A/B | 24 | 자리 다름 | | | | 0/0 | 258/160 | |
| risk | Pantheon | senja | base1 | A/B | 88 | 자리 다름 | | | | 0/0 | 149/156 | |
| risk | Pantheon | senja | base5 | A/B | 88 | 자리 다름 | | | | 0/0 | 149/329 | |
| risk | Pantheon | fano | base1 | A/B | 18 | 자리 다름 | | | | 0/0 | 314/321 | |
| risk | Pantheon | fano | base5 | A/B | 18 | 자리 다름 | | | | 0/0 | 314/672 | |
| risk | Pantheon | tjorn | base1 | A/B | 34 | 자리 다름 | | | | 0/0 | 1000/1000 | |
| risk | Pantheon | tjorn | base5 | A/B | 34 | 자리 다름 | | | | 0/0 | 1000/1000 | |
| risk | Pantheon | heimaey | base1 | A/B | 99 | 자리 다름 | | | | 0/0 | 238/180 | |
| risk | Pantheon | heimaey | base5 | A/B | 99 | 자리 다름 | | | | 0/0 | 238/165 | |
| risk | Torsko | dovre | base1 | B/B | 130 | 138 | 181 | 예 | 예 | 0/0 | 1000/1000 | other: builder_bot@(26,26)#0 move 17 21 |
| risk | Torsko | dovre | base5 | B/A | 130 | 자리 다름 | | | | 0/0 | 1000/1000 | |
| risk | Torsko | hallands | base1 | B/B | 141 | 153 | 164 | 예 | 예 | 0/0 | 1000/1000 | other: builder_bot@(27,28)#0 move 16 22 |
| risk | Torsko | hallands | base5 | B/A | 141 | 자리 다름 | | | | 0/0 | 1000/1000 | |


## 그림 목록 (`frames/`)

켜진 판마다 서버 팔 리플레이와 짝 base1 리플레이를 r_fire, +5, +15, +30 한 장(가로로 이어 붙임)씩. 40판 상한: 팔×상대마다 하나를 먼저, 팔이 지고 base1이 이긴 칸 우선, 나머지는 맵 순. risk는 켜진 21판 가운데 17판만 그렸다.

- `frames/fire_ring_Erebus_senja_r17_arm.png` (arm), `frames/fire_ring_Erebus_senja_r17_base1.png` (base1): fire ring Erebus senja, 라운드 [17, 22, 32, 47] [팔 짐/바탕1 이김]
- `frames/fire_risk_Erebus_senja_r42_arm.png` (arm), `frames/fire_risk_Erebus_senja_r42_base1.png` (base1): fire risk Erebus senja, 라운드 [42, 47, 57, 72] [팔 짐/바탕1 이김]
- `frames/fire_hold_CookieSE_hallands_r179_arm.png` (arm), `frames/fire_hold_CookieSE_hallands_r179_base1.png` (base1): fire hold Cookie SE hallands, 라운드 [179, 184, 194, 209] [팔 짐/바탕1 이김]
- `frames/fire_risk_CookieSE_heimaey_r35_arm.png` (arm), `frames/fire_risk_CookieSE_heimaey_r35_base1.png` (base1): fire risk Cookie SE heimaey, 라운드 [35, 40, 50, 65] [팔 짐/바탕1 이김]
- `frames/fire_risk_Pantheon_senja_r88_arm.png` (arm), `frames/fire_risk_Pantheon_senja_r88_base1.png` (base1): fire risk Pantheon senja, 라운드 [88, 93, 103, 118]
- `frames/fire_risk_EMPERORTung_senja_r27_arm.png` (arm), `frames/fire_risk_EMPERORTung_senja_r27_base1.png` (base1): fire risk EMPEROR Tung senja, 라운드 [27, 32, 42, 57]
- `frames/fire_ring_Torsko_senja_r17_arm.png` (arm), `frames/fire_ring_Torsko_senja_r17_base1.png` (base1): fire ring Torsko senja, 라운드 [17, 22, 32, 47]
- `frames/fire_ring_CookieSE_senja_r17_arm.png` (arm), `frames/fire_ring_CookieSE_senja_r17_base1.png` (base1): fire ring Cookie SE senja, 라운드 [17, 22, 32, 47]
- `frames/fire_hold_Erebus_senja_r31_arm.png` (arm), `frames/fire_hold_Erebus_senja_r31_base1.png` (base1): fire hold Erebus senja, 라운드 [31, 36, 46, 61]
- `frames/fire_ring_Pantheon_senja_r17_arm.png` (arm), `frames/fire_ring_Pantheon_senja_r17_base1.png` (base1): fire ring Pantheon senja, 라운드 [17, 22, 32, 47]
- `frames/fire_hold_Torsko_fano_r48_arm.png` (arm), `frames/fire_hold_Torsko_fano_r48_base1.png` (base1): fire hold Torsko fano, 라운드 [48, 53, 63, 78]
- `frames/fire_hold_Pantheon_fano_r19_arm.png` (arm), `frames/fire_hold_Pantheon_fano_r19_base1.png` (base1): fire hold Pantheon fano, 라운드 [19, 24, 34, 49]
- `frames/fire_hold_EMPERORTung_fano_r13_arm.png` (arm), `frames/fire_hold_EMPERORTung_fano_r13_base1.png` (base1): fire hold EMPEROR Tung fano, 라운드 [13, 18, 28, 43]
- `frames/fire_risk_Torsko_dovre_r130_arm.png` (arm), `frames/fire_risk_Torsko_dovre_r130_base1.png` (base1): fire risk Torsko dovre, 라운드 [130, 135, 145, 160]
- `frames/fire_ring_EMPERORTung_dovre_r1_arm.png` (arm), `frames/fire_ring_EMPERORTung_dovre_r1_base1.png` (base1): fire ring EMPEROR Tung dovre, 라운드 [1, 6, 16, 31]
- `frames/fire_hold_CookieSE_heimaey_r55_arm.png` (arm), `frames/fire_hold_CookieSE_heimaey_r55_base1.png` (base1): fire hold Cookie SE heimaey, 라운드 [55, 60, 70, 85] [팔 짐/바탕1 이김]
- `frames/fire_hold_CookieSE_senja_r70_arm.png` (arm), `frames/fire_hold_CookieSE_senja_r70_base1.png` (base1): fire hold Cookie SE senja, 라운드 [70, 75, 85, 100]
- `frames/fire_risk_CookieSE_senja_r27_arm.png` (arm), `frames/fire_risk_CookieSE_senja_r27_base1.png` (base1): fire risk Cookie SE senja, 라운드 [27, 32, 42, 57]
- `frames/fire_hold_CookieSE_fano_r16_arm.png` (arm), `frames/fire_hold_CookieSE_fano_r16_base1.png` (base1): fire hold Cookie SE fano, 라운드 [16, 21, 31, 46]
- `frames/fire_hold_Erebus_fano_r21_arm.png` (arm), `frames/fire_hold_Erebus_fano_r21_base1.png` (base1): fire hold Erebus fano, 라운드 [21, 26, 36, 51]
- `frames/fire_risk_Pantheon_fano_r18_arm.png` (arm), `frames/fire_risk_Pantheon_fano_r18_base1.png` (base1): fire risk Pantheon fano, 라운드 [18, 23, 33, 48]
- `frames/fire_risk_EMPERORTung_fano_r57_arm.png` (arm), `frames/fire_risk_EMPERORTung_fano_r57_base1.png` (base1): fire risk EMPEROR Tung fano, 라운드 [57, 62, 72, 87]
- `frames/fire_risk_Erebus_fano_r20_arm.png` (arm), `frames/fire_risk_Erebus_fano_r20_base1.png` (base1): fire risk Erebus fano, 라운드 [20, 25, 35, 50]
- `frames/fire_risk_CookieSE_fano_r44_arm.png` (arm), `frames/fire_risk_CookieSE_fano_r44_base1.png` (base1): fire risk Cookie SE fano, 라운드 [44, 49, 59, 74]
- `frames/fire_hold_Erebus_dovre_r132_arm.png` (arm), `frames/fire_hold_Erebus_dovre_r132_base1.png` (base1): fire hold Erebus dovre, 라운드 [132, 137, 147, 162]
- `frames/fire_ring_Erebus_dovre_r1_arm.png` (arm), `frames/fire_ring_Erebus_dovre_r1_base1.png` (base1): fire ring Erebus dovre, 라운드 [1, 6, 16, 31]
- `frames/fire_ring_Torsko_dovre_r1_arm.png` (arm), `frames/fire_ring_Torsko_dovre_r1_base1.png` (base1): fire ring Torsko dovre, 라운드 [1, 6, 16, 31]
- `frames/fire_ring_CookieSE_dovre_r1_arm.png` (arm), `frames/fire_ring_CookieSE_dovre_r1_base1.png` (base1): fire ring Cookie SE dovre, 라운드 [1, 6, 16, 31]
- `frames/fire_ring_Pantheon_dovre_r1_arm.png` (arm), `frames/fire_ring_Pantheon_dovre_r1_base1.png` (base1): fire ring Pantheon dovre, 라운드 [1, 6, 16, 31]
- `frames/fire_risk_CookieSE_dovre_r191_arm.png` (arm), `frames/fire_risk_CookieSE_dovre_r191_base1.png` (base1): fire risk Cookie SE dovre, 라운드 [191, 196, 206, 221]
- `frames/fire_hold_Erebus_hallands_r45_arm.png` (arm), `frames/fire_hold_Erebus_hallands_r45_base1.png` (base1): fire hold Erebus hallands, 라운드 [45, 50, 60, 75]
- `frames/fire_risk_Torsko_hallands_r141_arm.png` (arm), `frames/fire_risk_Torsko_hallands_r141_base1.png` (base1): fire risk Torsko hallands, 라운드 [141, 146, 156, 171]
- `frames/fire_risk_EMPERORTung_hallands_r232_arm.png` (arm), `frames/fire_risk_EMPERORTung_hallands_r232_base1.png` (base1): fire risk EMPEROR Tung hallands, 라운드 [232, 237, 247, 262]
- `frames/fire_risk_Erebus_hallands_r71_arm.png` (arm), `frames/fire_risk_Erebus_hallands_r71_base1.png` (base1): fire risk Erebus hallands, 라운드 [71, 76, 86, 101]
- `frames/fire_risk_CookieSE_hallands_r135_arm.png` (arm), `frames/fire_risk_CookieSE_hallands_r135_base1.png` (base1): fire risk Cookie SE hallands, 라운드 [135, 140, 150, 165]
- `frames/fire_hold_CookieSE_tjorn_r180_arm.png` (arm), `frames/fire_hold_CookieSE_tjorn_r180_base1.png` (base1): fire hold Cookie SE tjorn, 라운드 [180, 185, 195, 210]
- `frames/fire_hold_Erebus_tjorn_r33_arm.png` (arm), `frames/fire_hold_Erebus_tjorn_r33_base1.png` (base1): fire hold Erebus tjorn, 라운드 [33, 38, 48, 63]
- `frames/fire_hold_Pantheon_tjorn_r38_arm.png` (arm), `frames/fire_hold_Pantheon_tjorn_r38_base1.png` (base1): fire hold Pantheon tjorn, 라운드 [38, 43, 53, 68]
- `frames/fire_risk_Pantheon_tjorn_r34_arm.png` (arm), `frames/fire_risk_Pantheon_tjorn_r34_base1.png` (base1): fire risk Pantheon tjorn, 라운드 [34, 39, 49, 64]
- `frames/fire_risk_Erebus_tjorn_r43_arm.png` (arm), `frames/fire_risk_Erebus_tjorn_r43_base1.png` (base1): fire risk Erebus tjorn, 라운드 [43, 48, 58, 73]
- `frames/lost_risk_CookieSE_heimaey_rdiv27_arm.png` (arm), `frames/lost_risk_CookieSE_heimaey_rdiv27_base1.png` (base1): lost risk Cookie SE heimaey, 라운드 [27, 42]
