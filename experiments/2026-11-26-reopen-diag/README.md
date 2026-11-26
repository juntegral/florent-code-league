# 다시 연 광석을 왜 아무도 다시 잡지 않나 (2026-11-26, 진단: 세기와 까닭, 판정 없음)

물음: v20 holdn 창 서버 35판(상대 다섯)에서 H가 서 있고 코어에서 끊긴 광석을 빌더가 R_REOPEN으로 내고 코어가 그 광석을 다시 보드에 올려도(53건,
`docs/review-arg10-2026-11-26.md` R1, `experiments/2026-11-26-arg10-count/review_relink_fate.py`), 40라운드 안에 다시 이어진 것은 1, 어느 빌더든 그 광석을 계획한
것은 4/53이었다. 왜 아무도 다시 잡지 않나. 봇은 바꾸지 않았다(`bots/`는 건드리지 않음, 계측본은 스크래치에만 있고 `instr.diff`로 남김).

## 1. 동일성 확인 (계측본을 믿어도 되는 근거)

- 바탕 폴더: `mkup.py`(build-r1clean)를 HEAD(695667c)에서 돌렸다. 해시 `2b00becd9bc6388d`로 build-r1clean의 `mkup.txt`와 같다(`bots/v15`는 0bab963 이후 커밋이 없다).
- 계측본 = 그 폴더 + `instr.diff`(새 파일 `dg.py`, 고친 파일 `builder.py`·`core_unit.py`·`dec_claim.py`·`dec_line.py`, 입구 `main.py` = BASE26 + MARK + `debug.log`).
  고친 곳은 `DIAG ...` stderr 줄과 읽는 곳 없는 속성(`Builder.cur_r`, `CoreUnit._dg`)뿐이고, 모든 로그 함수는 `try/except`로 감쌌다. `patch -p1`로 base26에서 계측본이 그대로 다시 만들어짐을 확인했다.
- 35판을 서버의 상대 인형(record), 서버 자리, mapSeed, `--tle 10`으로 `plain`과 `instr` 두 번씩 돌렸다(`run_diag.py`, build-r1clean `runss.py`의 방법. 서버 판 그대로의 재현이므로 `--tle 10`).
  **서버 대비 first_divergence null 35/35(plain), 35/35(instr), instr 대 plain null 35/35**, `V3ERR` 0(`run_diag_log.txt`). 그래서 행동은 같다.
- 사례 재현: 계측본 stderr의 `ld reopen`은 66개(판 23), 그 가운데 H가 서 있고 끊긴 것 **53**, 결말 분포 still_cut 27, died 24, game_end 1, reconnected 1로 R1 로그(`review_relink_fate_log.txt`)와 같다.
  같은 정의로 더 찾은 사례는 없다(나머지 13은 다시 엶 라운드에 H가 이미 없음 11, 이미 이어짐 2라 정의 밖이고 분석하지 않았다).
- 열 수 있는 판만 썼다(`c10.holdn()`: 따로 둔 판 거부, 봉인 맵·판정 맵 이름 assert). 리플레이와 stderr는 레포 밖 스크래치에 있다. `match_info`는 출력하지 않았다.

## 2. 고리와 방법

고리: 빌더가 큐에 넣음 → 슬롯에 씀 → 코어가 받음 → 광석이 CLOSED에서 OPEN으로 → assign이 고려함 → 배정됨(CLAIMED) → 빌더가 일로 잡음 → 계획 → 지음 → 이어짐(참값).
각 사례의 [r0, r0+40]에서 `DIAG` 줄(코어 `core_reopen`, 보드 상태 바뀜 `board`, `assign_skip`/`assign_ore`, `assign_sum`, 빌더 `b_reopen_*`, `b_task_new`, `b_skip_finished`, `b_plan`)과 `DL task_drop`을 잇고, 처음 실패한 고리를 정했다(`classify.py`). 참값은 graphfeat 흐름 그래프(R1과 같음).

## 3. 결과: 처음 실패한 고리의 분포 (53건, `classify_log.txt`)

| 처음 실패한 고리 | 건 | 코드 |
|---|---|---|
| 빌더가 큐에 넣음, 코어가 받음 | 0 (53/53 받음, 지연 0–9라운드, 가운데값 2) | `dec_line.py:576-606`, `builder.py` `send_report`, `core_unit.py:415` |
| CLOSED에서 OPEN, 보드에 오름 | 0 (53/53 받은 때 CLOSED였고 OPEN으로 바뀜. 보드 용량(14칸)에 잘린 OPEN 광석 0건) | `core_unit.py:415-421`, `core_unit.py` `write_all` |
| **assign이 배정하지 못함: 빈 일꾼 없음** | **24** | `dec_claim.py:312-316` |
| assign: Voltium `volt_allowed`에서 걸림 | 1 | `dec_claim.py:279-320`, `core_unit.py:404-407`(`volt_blocked`은 R_REOPEN이 비우지 않음, `core_unit.py:760`의 `volt_retry`만 비움) |
| assign: 2칸 안에 이미 claim된 광석이 있어 기다림 | 1 | `dec_claim.py:357` |
| **배정됐으나 빌더가 거절: 끝낸 광석(`Builder.finished`)** | **13** | `dec_claim.py:893`(보드 줄기, 같은 검사가 `:862`에도 있음), `builder.py:760`, 배정 쪽 `dec_claim.py:362-363` |
| 배정됐으나 빌더가 아무 일도 안 잡음(이유 미확인) | 2 | (아래 5절) |
| 일로 잡았으나 계획이 `plan_far`로 R_BLOCKED | 3 | `dec_claim.py:476-480` (`econ.max_chain`/`max_chain_far` 초과) |
| 일로 잡았으나 계획이 harvester만(`claim_only`) | 2 | `dec_claim.py:476-478` (`econ.far_ore`) |
| 일로 잡았으나 계획이 `direct`(빌더는 이미 이어졌다고 믿음, 참값은 끊김 2·H 없음 1) | 3 | `dec_claim.py:441-455`, `builder.py:813-814`, `connected` `builder.py:596` |
| 계획이 길을 냄(컨베이어 작업), 그 뒤 이어지지 않음 | 4 | 첫 실패는 지음·이어짐 쪽(H 사라짐 등, 아래) |

합 53. 결말 대비 표와 사례별 줄(고리 사슬 포함)은 `classify_log.txt`, 53행 표는 `table.md`, 사례별 `DIAG` 시간표는 `diag_cases_log.txt`.

### 3.1 "빈 일꾼 없음" 24건의 속

- 코어의 빈 일꾼 목록이 빈 라운드는 창 안에서 서로 다른 (판, 라운드) 849개다. 그 라운드마다 일꾼이 무엇을 하고 있었나(일꾼 라운드 3503):
  일하는 중 54.6%, 분대(squad) 18.9%, **끝낸 광석을 배정받아 거절 중인 일꾼 15.5% + 3.2%(코어에는 idle로 보고하는데도 busy)**, 벌칙(penalty) 3.8%, 끝냄 보고가 코어에 닿기 전 2.6%, 응답 없는 배정 1.4%.
- 빈 일꾼 없음 24건 가운데 그 라운드에 끝낸-광석 거절 일꾼이 1라운드라도 있던 것 8건(매 라운드 5건), 없던 것 16건. 16건은 4 빌더 모두 정말 일하거나 분대·벌칙이었다(설계의 자원 한계).
- 배정 단계에서 막힌 L4 26건 가운데 H가 창 안에서 사라진 것이 11건이다. 코어가 받기 전에 H가 이미 사라진 것은 53건 가운데 11건이고, 그 가운데 6건이 빈 일꾼 없음, 4건이 거절 배정, 1건이 `direct`다.

### 3.2 거절 배정(끝낸 광석) 13건과 판 전체의 크기

- 코드: `Builder.pick_task`는 코어가 나에게 준 광석이 `b.finished`에 있으면 건너뛴다(`dec_claim.py:893`). `b.finished`는 `Builder.finish`가 넣고(`builder.py:760`) 비우는 곳은 claim.contest의 다시 받음 하나뿐이다(`dec_claim.py:887`).
  코어의 `assign_greedy`는 광석에 "마지막 광석이 가장 가까운 일꾼"을 주는데(`dec_claim.py:362-363`, 배정받은 일꾼의 마지막 광석과의 거리 d: 0이 2건, 1이 5건, 2 이상이 6건), 가까운 일꾼은 그 근처 광석을 끝낸 일꾼일 확률이 높다. 그 claim은 `econ.assign_timeout` 150라운드가 지나야(`params.py:320`, `dec_claim.py:304`) 열린 상태로 돌아가고, 살아 있는 일꾼이면 벌칙 100라운드가 붙는다(`dec_claim.py:305-306`). 일꾼이 죽으면 `core_unit.py:512`의 `dead_after`에서 풀린다.
- 판 35개 전체의 모든 claim(모든 광석) 752개 가운데 이런 거절 claim이 53개(16판)이고, 잡힌 일꾼 라운드는 합 5755, 가운데값 151라운드(= 타임아웃)다. 끝난 방식: 타임아웃 32, 일꾼 죽음 7, 다른 보고 10, 기타 4(`classify_log.txt`).
- 13건 가운데 4건은 H가 코어가 받기 전에 이미 사라졌다. 나머지 9건은 H가 선 채 거절 claim이 몇십–150라운드 걸렸다.

## 4. 가장 큰 원인과 코드 자리, 버그인가 설계인가

처음 실패한 고리로는 **assign의 빈 일꾼 없음(24/53, `dec_claim.py:312-316`)**이 가장 크다. 그러나 그 안에서 16건은 설계대로의 한계(빌더 4, 분대, 벌칙)다. 이것을 설계 선택으로 읽는다. 코드가 자기 설계와 어긋나게 움직이는 곳은 **끝낸 광석 거절**이다.

- 판정은 아니고 읽기다. 코어는 R_REOPEN을 "H가 서 있고 줄이 끊긴 광석, line.rebuild의 일"로 읽어 열린 상태로 돌려 일꾼에게 주도록 짠다(`core_unit.py:415-421` 주석, `dec_line.py:576-578`). 같은 상황의 claim.contest 길에는 "코어가 다시 열어 같은 일꾼에게 다시 준" 때 `b.finished.discard(i)`가 명시돼 있다(`dec_claim.py:880-890`). 평범한 R_REOPEN 길에는 그 풀기가 없어서, 코어는 배정하고 일꾼은 영원히 거절하며 claim은 150라운드(+벌칙 100) 일꾼을 붙든다. `b.finished`의 본래 몫(R_DONE을 보낸 직후 보드에 내 claim이 남아 있는 동안 같은 일을 다시 시작하지 않기)은 맞지만, 만료가 없다. 그래서 의도한 설계(다시 열면 다시 잡힌다)와 어긋난 **버그**로 읽는다. `docs/selection-argument-9.md:368,480`(P2c)이 이미 5쌍으로 보았으나 미뤘다.
- 그 크기: 첫 실패로 직접 13/53(25%), 빈 일꾼 없음 24건 가운데 8건에 일꾼을 붙들어 간접으로 더한다(상한, 아래 5절의 반사실 미실행). 판 전체로는 53 claim·5755 일꾼 라운드.
- 나머지는 설계의 몫이다: 빈 일꾼 없음 16(일꾼 4명과 분대), `plan_far` 3과 `claim_only` 2(`econ.far_ore`와 사슬 길이 한도), Voltium 1(`volt_blocked`), 인접 대기 1.
- 눈에 띄는 별개 몫: 계획이 `direct`로 끝난 3건. 빌더 기억은 H가 이어져 있다고 말해 `finish_done:delivered`로 일을 끝냈고(`DL task_drop`, h=1 conn=1), 참값은 그 라운드에 끊김 2·H 없음 1이었다. 코어는 R_DONE으로 광석을 다시 닫는다. 이 가운데 2건은 같은 H가 뒤에 다시 R_REOPEN됐다(`EMPEROR fano (14,7)` r74, `Torsko hallands (5,9)` r263). 일을 잡은 빌더가 그 줄에서 멀어(예: 마지막 광석과 거리 32) 기억이 낡았을 것으로 보이나 빌더의 기억 상태는 찍지 않았다(미확인).

## 5. 정하지 못한 것

- 반사실(거절 claim이 없었다면 그 광석이 배정되었을까)을 돌리지 않았다(봇을 바꾸지 않는 진단). "빈 일꾼 없음 24 중 8"은 일꾼이 풀렸어도 이 광석이 배정되는지 모른 채 센 상한이다.
- 응답 없는 배정 2건(`Cookie SE hallands (21,21)`, `Torsko fano (8,1)`)과 판 전체 응답 없는 claim 41개: 일꾼이 죽었는지, 분대·펄스·다른 가지가 턴을 가져갔는지 찍지 않았다(미확인). 두 건 모두 그 판에서 분대가 일꾼 셋을 쥐고 있었다.
- "일하는 중" 일꾼이 실제로 쓸모 있는 일을 하는지(길 없음·다시 계획으로 서 있는 일은 아닌지)는 가르지 않았다.
- 참값(끊김, 이어짐)은 graphfeat의 흐름 그래프이고 그 규칙 일부는 탐침이 없다(R1과 같은 한계).
- 빈 일꾼 수 로그(`assign_sum`)는 코어가 R_REOPEN을 받은 뒤 70라운드 안에서만 찍힌다.
- 같은 광석의 같은 라운드를 여러 빌더가 낸 중복(예: 세 빌더가 동시에 큐에 넣음)은 한 사례로 센 R1 정의 그대로다.
- 데이터 한계: 한 라운드 안에서 상태가 CLAIMED로 바뀌고 같은 라운드에 다시 같은 일꾼에게 CLAIMED로 돌아오는 변화는 `board` 줄에 보이지 않는다(상태와 일꾼이 같으면 줄을 안 찍음).

## 6. 파일

- `run_diag.py`, `run.sh`: 서버 판 재현(plain, instr) 방법과 순서. `run_diag_log.txt`(명령, 판별 결과, `real 3m5s`), `runs/*.json`(판별 first divergence).
- `instr.diff`: 계측 패치(base26 폴더에 `patch -p1`). 계측본과 리플레이·stderr는 스크래치.
- `diag_cases.py` → `diag_cases_log.txt`(사례별 `DIAG` 시간표), `classify.py` → `classify_log.txt`(분포, 일꾼 상태, 사례별 줄), `make_table.py` → `table.md`.
- 실패한 명령 `EXIT` 0. 서버 행동 0, `bots/` 변경 0.
