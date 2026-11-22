# rng 시험 보고 (기계 단계, 사실만)

질문: 같은 상대 제출·같은 맵·같은 자리에서 서버 v10 판과 v11/v12 판의 우리 쪽이 1–3라운드에 갈렸다(첫 컨베이어 칸이 다름, `experiments/2026-11-22-switch-diag/pairs_result.jsonl`). 이유는 무엇인가. 로컬 `fcode run --tle 10`만 썼다(서버 명령 없음, 봉인·판정 맵 없음). 우리 쪽은 A, 상대는 결정적 탐침 `bots/_probe/early_sentinel.py`(B). 우리 행동은 로컬 리플레이에서 `branch.build_script`로 읽고, 유닛은 id가 아니라 (종류, 태어난 칸, 그 칸에서 태어난 순서)로 맞췄다(`action_diff.py`와 같은 방식).

명령: `python3 -I experiments/2026-11-22-rng-test/run_rng.py --jobs 2`(출력 `run_rng.txt`, 판별 `results.json`), `first_conv.py`(`first_conv.txt`), `cfg_diff.py`(`cfg_diff.txt`), `run_code.py`(`run_code.txt`). 실패한 명령은 `EXIT n`으로 찍히며 이 폴더의 출력에는 없다. 진단 입구(`bots/v14/`): `c_diag_cpu.py`(= c_report_base + `cpu.soft_us` 10**9), `c_diag_seed.py`(= c_diag_cpu + 빌더·코어 rng를 (라운드, 태어난 칸, 맵 가로·세로)에서 시드), `c_diag_noyield.py`(= c_diag_seed + 걷기 양보 비교 `bot < ct.get_id()`(builder.py:476)가 id를 못 보게 함; 그 줄에서만 get_id()가 0, 다른 곳은 실제 id; 비교 호출 수는 stderr `YIELDCMP`, fano seed 1에서 39회).

## 사실 1: 엔진의 유닛 id는 match seed가 정한다
- 같은 seed면 맵이 달라도 우리 첫 빌더 id가 같고(seed 1: 906681840, seed 2: 72230980, seed 3: 56591859; senja·fano·dovre·hallands 모두), 두 팀이 태어나는 순서대로 한 수열에서 나눠 받는다(예: seed 1 fano 우리 3번째 = 439589518, hallands에서는 그 값이 상대 3번째). 코어 id는 1.
- 턴 순서는 id가 아니라 (A코어, B코어, A빌더 0, B빌더 0, A빌더 1, ...)의 태어난 순서다(seed 1·2·3, fano 2·3라운드의 `bot_output` 순서가 같음).

## 시험 1: 같은 봇, match seed 1·2·3 (우리 행동이 처음 갈리는 라운드; 상대 early_sentinel)
같은 seed를 두 번 돌린 대조(1↔1b)는 모든 입구에서 전 라운드 같다.

**c_report_base (SHIP3)**

| 맵 | 1↔2 | 1↔3 | 1↔1b(같은 seed 반복) | ids 같음(1↔2) |
|---|---|---|---|---|
| senja | 4 | 1 | 같음(전 라운드) | False |
| fano | 3 | 1 | 같음(전 라운드) | False |
| dovre | 2 | 2 | 같음(전 라운드) | False |
| hallands | 4 | 9 | 같음(전 라운드) | False |

**c_diag_cpu (soft_us 10**9, 위와 같은 판정이 나오면 CPU 가지는 원인이 아님)**

| 맵 | 1↔2 | 1↔3 | 1↔1b(같은 seed 반복) | ids 같음(1↔2) |
|---|---|---|---|---|
| senja | 4 | 1 | 같음(전 라운드) | False |
| fano | 3 | 1 | 같음(전 라운드) | False |
| dovre | 2 | 2 | 같음(전 라운드) | False |
| hallands | 4 | 9 | 같음(전 라운드) | False |

위 두 표의 갈림 라운드와 그때의 차이가 칸 단위로 같다(`run_rng.txt`). 로컬 최대 CPU는 판당 1.4 ms 안팎이고(`V3` 줄의 max_us) 어느 판도 5 ms 가지(`soft_us`)에 닿지 않았다.

첫 컨베이어(라운드, 칸 x y, 방향)(`first_conv.txt`):

| 입구 | 맵 | seed 1 | seed 2 | seed 3 |
|---|---|---|---|---|
| base | senja | r1 17 4 3 | r1 17 4 3 | r1 18 5 1 |
| base | fano | r1 5 4 7 | r1 5 4 7 | r1 4 5 1 |
| base | dovre | r1 3 1 5 | r1 3 1 5 | r1 3 1 5 |
| base | hallands | r21 3 2 7 | r21 3 2 7 | r23 2 3 1 |
| cpu | senja | r1 17 4 3 | r1 17 4 3 | r1 18 5 1 |
| cpu | fano | r1 5 4 7 | r1 5 4 7 | r1 4 5 1 |
| cpu | dovre | r1 3 1 5 | r1 3 1 5 | r1 3 1 5 |
| cpu | hallands | r21 3 2 7 | r21 3 2 7 | r23 2 3 1 |
| seed | senja | r1 18 5 1 | r1 18 5 1 | r1 18 5 1 |
| seed | fano | r1 4 5 1 | r1 4 5 1 | r1 4 5 1 |
| seed | dovre | r1 3 1 5 | r1 3 1 5 | r1 3 1 5 |
| seed | hallands | r21 3 2 7 | r21 3 2 7 | r21 3 2 7 |
| noyield | senja | r1 18 5 1 | r1 18 5 1 | r1 18 5 1 |
| noyield | fano | r1 4 5 1 | r1 4 5 1 | r1 4 5 1 |
| noyield | dovre | r1 3 1 5 | r1 3 1 5 | r1 3 1 5 |
| noyield | hallands | r21 3 2 7 | r21 3 2 7 | r21 3 2 7 |

## 시험 2: id 대신 (태어난 칸, 라운드, 맵 크기)로 시드
**c_diag_seed (rng만 바꿈)**

| 맵 | 1↔2 | 1↔3 | 1↔1b(같은 seed 반복) | ids 같음(1↔2) |
|---|---|---|---|---|
| senja | 4 | 4 | 같음(전 라운드) | False |
| fano | 3 | 3 | 같음(전 라운드) | False |
| dovre | 4 | 28 | 같음(전 라운드) | False |
| hallands | 4 | 9 | 같음(전 라운드) | False |

첫 컨베이어는 모든 맵에서 seed 사이에 같아졌다(위 표). 그러나 3–28라운드에 여전히 갈린다. 갈림 지점을 보면 태어난 칸·라운드는 같고(코어가 스폰하는 칸과 때도 같음), 같은 유닛이 이동하거나 쉬는 점만 다르다(fano 3라운드: seed 1은 `(4,5)#0 move 4 6`, seed 2는 `(5,5)#0 move 6 5`). 코드에서 id를 읽는 곳을 모두 찾으면(`grep get_id bots/v14`) rng 시드 말고 하나가 더 있다: `builder.py:476` `bot < ct.get_id()`, 두 빌더가 마주 보면 id가 큰 쪽이 기다린다(걷기 양보). 나머지(`builder.py:228` S_NEWID 일치, `linedef.py:77` 자기 id 제외)는 같음 비교라서 id 값에 따라 행동이 달라지지 않는다.

**c_diag_noyield (rng 시드 + 양보 비교에서 id 제거)**

| 맵 | 1↔2 | 1↔3 | 1↔1b(같은 seed 반복) | ids 같음(1↔2) |
|---|---|---|---|---|
| senja | 같음(전 라운드) | 같음(전 라운드) | 같음(전 라운드) | False |
| fano | 같음(전 라운드) | 같음(전 라운드) | 같음(전 라운드) | False |
| dovre | 같음(전 라운드) | 같음(전 라운드) | 같음(전 라운드) | False |
| hallands | 같음(전 라운드) | 같음(전 라운드) | 같음(전 라운드) | False |

네 맵 모두, seed 1·2·3에서 우리 행동이 마지막 라운드까지 완전히 같다(hallands는 1000라운드까지). id는 seed마다 다르다(ids 같음 = False). 곧 **id를 보는 곳은 rng 시드와 걷기 양보 비교, 둘이었고 그 둘을 없애면 match seed는 우리 행동에 영향이 없다.**

한계(사실): 탐침 `bots/v4d/c_report.py`는 빌더 rng를 id에서 시드하므로(`bots/v4d/builder.py:22`) seed마다 상대 행동이 달라진다. 그 상대에 대한 표(`run_rng.txt`의 v4d 줄)는 접촉 뒤(27라운드 이후)의 갈림에 상대 쪽 원인이 섞여, 시험 판정에는 쓰지 않았다. base·cpu 입구의 v4d 상대 줄은 sentinel 상대 줄과 같은 라운드·같은 차이이고, seed 입구는 같은 라운드에 일부 다른 차이다. noyield만 v4d 상대에서 27라운드 이후 갈린다(상대가 비결정적).

## 시험 3: v10(bots/v11 SHIP) / v11(bots/v12 SHIP2) / v12(bots/v13 SHIP3) 라운드 0–3 경로
서버 버전 대응은 `ops/our_versions.json`(서버 10 = bots/v11, 11 = bots/v12 SHIP2, 12 = bots/v13 SHIP3).
- 설정 차이(`cfg_diff.txt`): v12 SHIP2는 v11 SHIP에 `turret.hold`, `line.duel2`를 켠 것뿐이고, v13 SHIP3는 거기에 `line.duel3`를 더 켠 것이다(`chain.avoid`, `chain.duel_pay`, `gate.clock`, `ring.corners`, `raid.*`는 꺼짐).
- 코드 차이(`diff bots/v11 bots/v13`): `nav.py`는 `chain_bfs`에 `avoid` 인자(기본 None)와 그 가지만 늘었고 rng 호출(`shuffle`, `randrange`) 순서는 같다. `builder.py`의 rng 관련 새 줄은 `chain_bfs(..., avoid=reach)`(chain.avoid 꺼짐일 때 닿지 않음)와 `debug.placebo_from` 재시드(기본 None, 꺼짐)뿐이다. `duel`, `turret.hold`는 스파이크·터렛 행동이다.
- 같은 seed·같은 맵 실행(`run_code.txt`, 상대 sentinel, 맵 4 × seed 1·2): v11/v12/v13의 우리 행동은 **모든 판에서 전 라운드 같다**(첫 컨베이어도 같음: senja r1 (17,4), fano r1 (5,4), dovre r1 (3,1), hallands r21 (3,2)).

## 결론 (사실)
- **H(id에서 시드한 rng가 갈림을 만든다): 부분 확인.** id 시드를 (태어난 칸, 라운드, 맵 크기)로 바꾸면 모든 맵의 첫 컨베이어가 seed와 무관해진다. 같은 match seed를 반복하면 id가 같고 행동도 전 라운드 같다. 서버에서 상대·판이 다르면 id 수열이 다르므로, 첫 컨베이어 칸이 갈리는 것과 맞는다. 그러나 rng 시드만으로는 3–28라운드 갈림이 남는다.
- **남은 갈림의 원인은 id를 보는 두 번째 곳, 걷기 양보 `builder.py:476` (id가 큰 쪽이 기다린다)**. 이 비교와 rng 시드를 함께 id에서 떼면 네 맵·세 seed에서 우리 행동이 끝까지 같다.
- (a) match seed가 다른 것(유닛 순서, 맵)을 바꾼다: 기각. 턴 순서는 태어난 순서이고, noyield에서는 seed만 다르고 행동이 전 라운드 같다. noyield에서는 스폰 칸·라운드도 seed 사이에 같다. base에서는 4번째 빌더의 스폰 칸이 seed 3에서만 달랐다(fano: (4,5) 대 (3,5); 원인은 확인하지 않음, 빌더 이동이 seed마다 달랐던 뒤의 일).
- (b) CPU 시간 가지: 기각. `soft_us` 10**9와 5000의 결과가 모든 판에서 같고 로컬 최대 CPU는 5 ms에 닿지 않는다(서버 CPU 한도 아래 환경은 시험하지 않음).
- (c) v11/v13 코드 차이: 기각(적어도 sentinel 상대에서). 같은 seed에서 세 입구의 우리 행동이 전 라운드 같고, 설정·코드 차이는 켜진 스위치(turret.hold, line.duel2/3)와 꺼진 가지뿐이다.
- 시험하지 않은 것: 실제 상대 제출과의 서버 판(이 시험은 sentinel 한 상대, 맵 4개), 서버의 id 수열이 로컬과 같은 방식인지(로컬만 관측).
