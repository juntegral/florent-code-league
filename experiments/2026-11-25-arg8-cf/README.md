# 논증 8 반사실 짝 측정 (1단계 기계 일, 판정 없음)

만든 날 2026-11-25. 근거 계획: `docs/selection-argument-8.md` 14절(이 절이 앞 절을 이긴다), 3.1(마), 6.3, 13 R2·R3·R5. 아래는 잰 사실이고 적중·빗나감·채택은 적지 않았다. 판단은 메인 세션이 한다. 모든 명령 줄과 출력은 이 폴더의 `*_log.txt`에 있다(실패한 명령은 `EXIT n`, 이번 실행에서는 0건).

## 0. 한눈에

- 반사실 바탕 판 44개(hold 14, ring 9, risk 21) 모두 돌렸고 r_div를 얻었다(`base 판이 서버 팔 판과 끝까지 같은` 판 0). 로컬 재현의 확인: 팔 로그판 44/44 + 안 켜진 61판 모두 `fidelity first_divergence null`(서버 판과 같음), 반사실 로그판 44/44가 반사실 바탕 판과 같음.
- 우리 첫 갈림이 '수'가 아니라 코어 저장소(store) 쓰기뿐인 판 9개(hold 4, risk 5): 아래 2절.
- A: r_div 얻음 hold 14/14, ring 9/9, risk 21/21. B: hold 켜짐 43번 중 ① 실패 0, ② 실패 0, ③ no 9, ④ 실패 1; ring 켜짐 14번 중 ① (c)아님 5(=팀 첫 티타늄 하베스터 칸이 아닌 광석), ② 실패 0, ③ 실패 5, ④ 0; risk 켜짐 90번 중 ①②③ 실패 0·0·0. C: hold 켜짐 없이 끝난 장면 에피소드 27(덮이지 않은 것 23), ring 평가된 장면 중 빠짐 후보 20/33, risk 장면 plan 중 detour 없음 44/134. D: 아래 5절 표. E: 그림 36장.

## 1. 방법 (모든 절 공통)

- **반사실 바탕**(`cf.py`): 켜진 팔 판마다 (1) 서버 팔 리플레이에서 `branch.build_script`(상대 팀 id로 따로 둔 판 거름)로 상대의 수를 되찾아 기록 인형(record)을 만들고, (2) 바탕 올린 폴더 `up15/ship3d`를 우리 자리에서 그 인형과 그 판의 mapSeed로 `fcode run --tle 10`으로 둔다(우리 자리는 서버와 같음). (3) `branch.fidelity(서버 팔 판, 이 로컬 판)`의 첫 갈림이 r_div. (4) 상대 인형을 react 꼴로 바꾸고 환경 변수 `PUPPET_REACT_FROM = r_div − 1`로 같은 판을 다시 두어 반사실 바탕을 얻는다. `branch.py`의 인형 코드는 `REACT_FROM = int(os.environ['PUPPET_REACT_FROM'])`(script.json mode가 react일 때)를 읽고 `if REACT_FROM is not None and r > REACT_FROM: self.react(...)`로 쓴다. 그래서 값 r_div−1은 반응이 라운드 r_div부터 시작함을 뜻한다(라운드 r = 리플레이 turn 번호 r, `dl_decode`가 `line_round_eq_turn`로 확인하는 것과 같음).
- **팔 판의 로컬 재현**: `fires.py`가 만든 `WORK/<판>/local.replay26`(105판 모두 서버와 같음, `fires_log.txt`)을 쓴다. 이 판 위의 측정에는 `armlog.py`가 같은 판을 진단 복사본(`ship3d_{hold,ring,risk}_log`, 위 폴더에서 `main.py` 한 줄만 `debug.log` 켬 + risk는 `lim`을 찍음 + ring은 `ringdiag`를 찍음; 이 로그 줄 말고는 같은 코드)으로 다시 두어 봇 자신의 `V3LOG`(stderr)를 얻는다. 105판 모두 서버 판과 `fidelity null`로 같다(`armlog_log.txt`, `armlog_all_log.txt`, `armlog_ring2_log.txt`). 반사실 바탕의 plan은 같은 꼴로 `ship3d_log`를 `cflog.py`로 돌려 읽는다(44판 모두 반사실 바탕 판과 같음, `cflog_log.txt`).
- 따로 둔 판 거름: `common.load()`가 두 팀 id로 `Holdout.why`를 먼저 부르고(따로 둔 판 0), `branch.build_script`가 한 번 더 부른다. 금지 맵 여덟은 assert로 막았다(나타나지 않음). 리플레이는 모두 `$FLORENT_SCRATCH` 아래다. `render.py`는 자체 거름이 이름으로 작동하도록 `<판>.replay26` 이름의 심볼릭 링크로 읽었다.
- 라운드·상태 읽기: `scene.py`가 리플레이 turn마다 개체 표(종류, 칸, hp, 팀, 방향)와 이벤트(고침·공격·발사·hp·제거·놓음·지음·걸음)를 쌓는다(상태 r = turn r까지 적용한 뒤). 제거 원인은 그 turn의 이벤트만으로 가른다(`removal_cause`).

## 2. A. 반사실 바탕: r_div, r_fire, 첫 갈림 수

정의: r_div = `branch.fidelity(서버 팔 리플레이, 로컬 바탕 기록 인형 판).first_divergence`(상태 = 팀 자원·유닛·건물·코어 hp·탄약·개체 집합·store 중 처음 다른 라운드). 반사실 바탕 = 같은 seed·자리·상대 인형(react, `PUPPET_REACT_FROM = r_div - 1`, 코드 `r > REACT_FROM`이므로 반응은 라운드 r_div부터)으로 `ship3d` 폴더를 다시 둔 판. r_fire = `fires/*.json`의 첫 켜짐 라운드. '첫 갈림 수' = 라운드 r_div에서 우리 팀 유닛 중 수 묶음이 다른 유닛(바탕 | 팔). `react_vs_record` = react 판이 기록 판과 처음 갈리는 라운드(상대 인형의 반응이 처음 효과를 낸 때, 없으면 None).

| 팔 | 상대 | 맵 | 자리 | r_fire | r_div | r_div−r_fire | 첫 갈림 수: 유닛(태어난 라운드) 바탕 ∣ 팔 | 갈린 유닛 수 | 종류(3.2 (라) 기계 맞대기) | r_div 전 켜짐 수 | react_vs_record |
|---|---|---|---|---|---|---|---|---|---|---|---|
| hold | EMPEROR | fano | B | 13 | 14 | 1 | 39797(@0) move 8 7 | - | 1 | other (arm idle vs move) | 1 | 26 |
| hold | Erebus | senja | B | 31 | 37 | 6 | - | 0 | store only (slot 13) | 1 | 135 |
| hold | Erebus | fano | B | 21 | 23 | 2 | 29321(@3) build spike 6 14 0 | move 7 15 | 1 | match: move to orth neighbour of H | 1 | 26 |
| hold | Erebus | dovre | B | 132 | 132 | 0 | 30230(@3) move 14 17 | move 14 19 | 1 | other (move vs move) | 0 | 151 |
| hold | Erebus | hallands | B | 45 | 48 | 3 | 76040(@2) move 23 25 | - | 1 | other (arm idle vs move) | 1 | 58 |
| hold | Erebus | tjorn | B | 33 | 33 | 0 | 32949(@0) move 12 17 | heal 12 15 | 1 | match: heal H | 0 | 88 |
| hold | Pantheon | fano | B | 19 | 19 | 0 | 54089(@0) - | move 7 9 | 1 | match: move to orth neighbour of H | 0 | 33 |
| hold | Pantheon | tjorn | B | 38 | 42 | 4 | - | 0 | store only (slot 13) | 2 | 50 |
| hold | Cookie | senja | A | 70 | 73 | 3 | - | 0 | store only (slot 12) | 2 | 88 |
| hold | Cookie | fano | A | 16 | 17 | 1 | 83978(@0) move 7 8 | heal 6 7 | 1 | match: heal H | 1 | 39 |
| hold | Cookie | hallands | A | 179 | 179 | 0 | 21350(@2) move 19 12 | move 20 11 | 1 | other (move vs move) | 0 | 195 |
| hold | Cookie | tjorn | A | 180 | 181 | 1 | 51514(@2) move 7 15 | heal 9 15 | 1 | match: heal H | 1 | 190 |
| hold | Cookie | heimaey | A | 55 | 56 | 1 | 7171(@3) move 12 3 | move 10 3 | 1 | match: move to orth neighbour of H | 1 | 94 |
| hold | Torsko | fano | A | 48 | 54 | 6 | - | 0 | store only (slot 12) | 1 | None |
| ring | EMPEROR | dovre | B | 1 | 6 | 5 | 48534(@0) - | move 29 23 | 1 | match: step to the ring area (Chebyshev 2 of the ore) | 1 | 43 |
| ring | Erebus | senja | A | 17 | 34 | 17 | 35577(@1) - | move 21 3 | 1 | match: step to the ring area (Chebyshev 2 of the ore) | 1 | 41 |
| ring | Erebus | dovre | A | 1 | 6 | 5 | 72508(@0) - | move 4 0 | 1 | match: step to the ring area (Chebyshev 1 of the ore) | 1 | 21 |
| ring | Pantheon | senja | A | 17 | 22 | 5 | 57620(@1) - | move 24 2 | 1 | match: step to the ring area (Chebyshev 1 of the ore) | 1 | 32 |
| ring | Pantheon | dovre | A | 1 | 6 | 5 | 77063(@0) - | move 4 0 | 1 | match: step to the ring area (Chebyshev 1 of the ore) | 1 | 50 |
| ring | Cookie | senja | A | 17 | 22 | 5 | 96701(@1) - | move 24 2 | 1 | match: step to the ring area (Chebyshev 1 of the ore) | 1 | 31 |
| ring | Cookie | dovre | A | 1 | 6 | 5 | 99824(@0) - | move 4 0 | 1 | match: step to the ring area (Chebyshev 1 of the ore) | 1 | 43 |
| ring | Torsko | senja | A | 17 | 22 | 5 | 99081(@1) - | move 24 2 | 1 | match: step to the ring area (Chebyshev 1 of the ore) | 1 | 60 |
| ring | Torsko | dovre | A | 1 | 6 | 5 | 28379(@0) - | move 4 0 | 1 | match: step to the ring area (Chebyshev 1 of the ore) | 1 | 56 |
| risk | EMPEROR | senja | A | 27 | 27 | 0 | 97254(@2) move 21 4 | move 20 5 | 1 | other (move vs move) | 0 | 50 |
| risk | EMPEROR | fano | A | 57 | 61 | 4 | - | 0 | store only (slot 13) | 2 | 82 |
| risk | EMPEROR | hallands | A | 232 | 232 | 0 | 31361(@1) move 17 6 | move 19 6 | 1 | other (move vs move) | 0 | None |
| risk | EMPEROR | heimaey | A | 38 | 41 | 3 | 2660(@0) move 8 3 | build conveyor 7 2 7 | 1 | match: arm-only conveyor/splitter build | 1 | 81 |
| risk | Erebus | senja | A | 42 | 42 | 0 | 49089(@1) move 17 1 | build conveyor 18 2 5 | 1 | match: arm-only conveyor/splitter build | 0 | 56 |
| risk | Erebus | fano | A | 20 | 20 | 0 | 98781(@0) move 7 11 | move 8 10 | 1 | other (move vs move) | 0 | 52 |
| risk | Erebus | hallands | A | 71 | 87 | 16 | 74660(@0) - | move 5 6 | 2 | other (move vs base idle) | 1 | 89 |
| risk | Erebus | tjorn | A | 43 | 43 | 0 | - | 0 | store only (slot 13) | 0 | 55 |
| risk | Erebus | heimaey | A | 24 | 24 | 0 | 65177(@1) move 4 7 | move 5 6 | 1 | other (move vs move) | 0 | 60 |
| risk | Pantheon | senja | A | 88 | 92 | 4 | - | 0 | store only (slot 12) | 1 | None |
| risk | Pantheon | fano | A | 18 | 85 | 67 | 73097(@0) build conveyor 7 2 1 | build conveyor 7 0 5 | 1 | other: both build, different tile/kind | 3 | 109 |
| risk | Pantheon | tjorn | A | 34 | 35 | 1 | 64632(@0) heal 6 14 | move 5 13 | 1 | other (move vs heal) | 1 | 51 |
| risk | Pantheon | heimaey | A | 99 | 100 | 1 | - | 0 | store only (slot 13) | 1 | None |
| risk | Cookie | senja | B | 27 | 27 | 0 | - | 0 | store only (slot 12) | 0 | 39 |
| risk | Cookie | fano | B | 44 | 44 | 0 | 4376(@3) move 12 9 | build conveyor 12 9 5 | 1 | match: arm-only conveyor/splitter build | 0 | 50 |
| risk | Cookie | dovre | B | 191 | 191 | 0 | 18628(@155) move 9 21 | move 9 23 | 1 | other (move vs move) | 0 | 197 |
| risk | Cookie | hallands | B | 135 | 138 | 3 | 90708(@2) move 25 20 | build conveyor 26 19 5 | 1 | match: arm-only conveyor/splitter build | 1 | 139 |
| risk | Cookie | tjorn | B | 17 | 19 | 2 | 32810(@0) move 15 15 | move 15 13 | 1 | other (move vs move) | 2 | 23 |
| risk | Cookie | heimaey | B | 35 | 35 | 0 | 10694(@2) move 18 14 | move 19 13 | 1 | other (move vs move) | 0 | 53 |
| risk | Torsko | dovre | B | 130 | 138 | 8 | 32990(@2) move 15 21 | move 17 21 | 1 | other (move vs move) | 1 | 149 |
| risk | Torsko | hallands | B | 141 | 153 | 12 | 70805(@1) move 17 21 | move 16 22 | 1 | other (move vs move) | 1 | 188 |

종류의 기계 규칙: hold = 팔의 수가 켜짐 H를 고침(`heal`), 또는 H의 가로세로 이웃으로 걷기이면 match. ring = 팔의 첫 수가 켜짐 광석 체비쇼프 2 안의 장벽 짓기이거나 그 안으로 걷는 걸음이면 match(걷기가 광석에서 3 넘게 떨어진 칸이면 'move only'). risk = 팔에만 있는 컨베이어·스플리터 짓기이면 match. 갈린 유닛이 둘 이상이면 첫 유닛(id 순)을 적었다. '종류' 칸은 우리 팀의 라운드 r_div 수만 본다(상대 인형은 r_div 전에는 기록 그대로).

- hold: 판 14, r_div−r_fire 최소 0, 중앙 1, 최대 6, r_div < r_fire인 판 0, 같은 라운드(0) 4, 종류 {'store only': 4, 'match': 6, 'other': 4}
- ring: 판 9, r_div−r_fire 최소 5, 중앙 5, 최대 17, r_div < r_fire인 판 0, 같은 라운드(0) 0, 종류 {'match': 9}
- risk: 판 21, r_div−r_fire 최소 0, 중앙 1, 최대 67, r_div < r_fire인 판 0, 같은 라운드(0) 10, 종류 {'store only': 5, 'other': 12, 'match': 4}

**store만 다른 9판**(수 묶음은 같고 라운드 r_div에서 우리 코어 store 슬롯만 다름, 상대 store는 같음; 슬롯 12·13은 빌더가 쓰는 보고 칸 — 확인: `storediff.json`, 값의 뜻은 풀지 않았다):

| 판 | r_fire | r_div | 다른 슬롯 | 팔 값 | 바탕 값 |
|---|---|---|---|---|---|
| risk Pantheon senja g1 | 88 | 92 | [12] | ['0xb984b057'] | ['0xb844a057'] |
| risk Pantheon heimaey g7 | 99 | 100 | [13] | ['0xc883a280'] | ['0xc903a280'] |
| hold Torsko fano g3 | 48 | 54 | [12] | ['0xed806048'] | ['0x8d800109'] |
| risk EMPEROR fano g3 | 57 | 61 | [13] | ['0xfa43b189'] | ['0xfac3b189'] |
| hold Cookie senja g1 | 70 | 73 | [12] | ['0x93826057'] | ['0x92420019'] |
| hold Erebus senja g1 | 31 | 37 | [13] | ['0xcb836497'] | ['0x8943e456'] |
| risk Erebus tjorn g6 | 43 | 43 | [13] | ['0xd6c3a005'] | ['0xd783b005'] |
| risk Cookie senja g1 | 27 | 27 | [12] | ['0xb6c0a297'] | ['0xb680a297'] |
| hold Pantheon tjorn g6 | 38 | 42 | [13] | ['0xd58163cc'] | ['0xd501640b'] |

## 3. B. 잘못 켜짐 점검 (3.1 (마)), 팔 로컬 재현판 기준

### 3.1 hold (C1)

정의(전부 서버와 같은 로컬 재현 리플레이 + 봇 자신의 로그 `V3LOG`, 진단용 `_log` 폴더: main.py에 `debug.log` 켬 한 줄만 다름, 행동은 같음을 105판에서 확인):
- 켜짐 한 번(take) = fires의 `heal` 줄(= 봇 로그 `ld hold take`와 같은 라운드·유닛, 로그 take 수와 켜짐 수가 모든 hold 판에서 같음). `keep` 줄 18개는 따로(아래).
- ① 그 라운드 H 곁(체비쇼프 1, H 자신 제외)에 적 가시가 있음: 라운드 r0−1 끝 또는 r0 끝 상태의 적 가시(참 값). '아는'(근사) = 우리 유닛(빌더 r² 20, 코어 r² 36)의 시야에 그 가시가 산 채 들어온 적이 r0 끝까지 있음(코어 보고·빌더 기억 공유는 모형에 없음).
- ② 가시 둘 이상: ①의 집합 크기 2 이상(참 값, 아는 값 따로).
- ③ 서는 칸 = H의 가로세로 이웃 중 걸을 수 있고 모든 적 가시의 체비쇼프 1 밖(참 값). m_walk = r0−1 끝 위치에서 서는 칸까지 4방향 걸음 최단(막힘: 벽·void·건물(컨베이어·스플리터 제외)·코어). 마감 = r0 + m + 2(m은 봇 로그 값). 판정: 마감 안에 그 빌더가 H를 고쳤으면 yes; 그동안 H hp가 최대−4(=26)를 넘었으면 '고칠 일 없음'; 마감 전에 에피소드가 끝났으면 n/a; 아니면 no. 고친 라운드의 위치가 H의 직교 이웃이고 가시와 체비쇼프 ≥ 2인지도 본다.
- ④ 가시가 사라지거나 H가 사라진 라운드 rc(참 값) 뒤 5라운드(rc+1..rc+5) 동안 그 빌더가 같은 칸에서 아무 수도 안 하고 봇 로그의 해제(`ld release`)도 rc+5까지 없음.
- 끝(에피소드) = 첫 번째로 오는 것: 봇 로그 해제(이유 문구 그대로), H 사라짐, 가시 사라짐(H 곁에 적 가시 0), 빌더 죽음. 가시 사라진 방식 = 그 라운드 이벤트에서 hp 감소와 공격 출처(builder_attack/fire_turret).
- 줄 이어짐(R3 (나)) = H 하베스터에서 출발해 인접(4방향) 컨베이어·스플리터를 따라(컨베이어: 앞칸으로, 앞을 보는 입력 거부; 스플리터: 뒤에서만 받고 앞+옆 둘로) 우리 코어 칸에 닿는 물리적 경로가 그 라운드 끝 상태에 있음. 봇 `world_home`의 '막힘/흐름' 정의가 아니라 리플레이 상태에서 직접 센 것이다. 끊어져 있던 줄(짓는 중)과 끊긴 줄을 나누려고 '켜졌을 때 이어짐'과 '처음 끊긴 라운드'를 같이 적는다.

켜짐 43번(판 14개). ① 실패(참 값으로 곁 가시 없음) 0, 아는 값으로 없음 0. ② 가시 둘 이상(참) 0, 아는 값 0. ③ {'n/a': 16, 'no': 9, 'yes': 17, 'not due': 1}, 고친 칸이 가시와 체비쇼프 1 이내 0. ④ 실패 1.

| 상대 | 맵 | r0 | 빌더 | H | 곁 가시 참 전/후/아는 | m_walk | m_bot | ③ | 첫 고침 | 끝 | 끝 라운드 | 붙든 라운드 | ④ | 줄 이어진/본 라운드 | 켜질 때 이어짐 | 처음 끊김 | H 고침 수(=Ti) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| EMPEROR | fano | 13 | b0@1 | (9, 8) | 0/1/1 | 1 | 1 | yes | 15 | spikes_gone | 25 | 12 | - | 5/13 | True | 18 | 9 |
| EMPEROR | fano | 18 | b3@4 | (9, 8) | 1/1/1 | 4 | 4 | n/a | None | released:hold covered | 19 | 1 | - | 0/2 | False | 18 | 0 |
| EMPEROR | fano | 24 | b3@4 | (9, 8) | 1/1/1 | 5 | 5 | n/a | None | spikes_gone | 25 | 1 | - | 0/2 | False | 24 | 2 |
| EMPEROR | fano | 44 | b1@2 | (8, 8) | 0/1/1 | 3 | 3 | n/a | None | released:hold covered | 48 | 4 | - | 0/5 | False | 44 | 0 |
| EMPEROR | fano | 44 | b2@3 | (8, 8) | 0/1/1 | 3 | 3 | n/a | None | released:hold covered | 48 | 4 | - | 0/5 | False | 44 | 0 |
| EMPEROR | fano | 65 | b0@1 | (11, 5) | 1/1/1 | 6 | 6 | n/a | None | H_gone | 73 | 8 | - | 0/8 | False | 65 | 0 |
| Erebus | senja | 31 | b3@4 | (23, 18) | 0/1/1 | 2 | 2 | no | None | H_gone | 40 | 9 | - | 5/9 | True | 36 | 0 |
| Erebus | fano | 21 | b3@4 | (7, 14) | 1/1/1 | 3 | 3 | yes | 24 | spikes_gone | 71 | 50 | - | 0/51 | False | 21 | 39 |
| Erebus | fano | 25 | b0@1 | (9, 8) | 1/1/1 | 0 | 0 | not due | None | spikes_gone | 26 | 1 | - | 0/2 | False | 25 | 0 |
| Erebus | fano | 26 | b2@3 | (14, 7) | 1/1/1 | 4 | 4 | yes | 30 | spikes_gone | 47 | 21 | - | 4/22 | True | 30 | 16 |
| Erebus | fano | 49 | b2@3 | (9, 8) | 1/1/1 | 7 | 7 | yes | 56 | H_gone | 185 | 136 | - | 0/136 | False | 49 | 96 |
| Erebus | fano | 74 | b3@4 | (7, 14) | 0/1/1 | 1 | 1 | yes | 75 | H_gone | 175 | 101 | - | 0/101 | False | 74 | 72 |
| Erebus | fano | 155 | b1@2 | (7, 14) | 1/1/1 | 7 | 7 | no | None | H_gone | 175 | 20 | - | 0/20 | False | 155 | 9 |
| Erebus | dovre | 132 | b3@4 | (17, 16) | 1/1/1 | 6 | 6 | n/a | None | H_gone | 137 | 5 | - | 0/5 | False | 132 | 0 |
| Erebus | hallands | 45 | b2@3 | (21, 25) | 0/1/1 | 3 | 5 | no | None | H_gone | 54 | 9 | - | 5/9 | True | 50 | 0 |
| Erebus | hallands | 57 | b2@3 | (25, 21) | 0/1/1 | 2 | 2 | n/a | None | released:hold covered | 58 | 1 | - | 0/2 | False | 57 | 0 |
| Erebus | tjorn | 33 | b0@1 | (12, 15) | 1/1/1 | 0 | 0 | yes | 33 | spikes_gone | 46 | 13 | - | 0/14 | False | 33 | 13 |
| Pantheon | fano | 19 | b0@1 | (8, 8) | 1/1/1 | 2 | 2 | yes | 21 | released:hold nostand | 26 | 7 | - | 0/8 | False | 19 | 6 |
| Pantheon | fano | 293 | b2@285 | (7, 8) | 0/1/1 | 2 | 2 | yes | 295 | u_dead | 301 | 8 | - | 0/9 | False | 293 | 5 |
| Pantheon | tjorn | 38 | b1@2 | (12, 15) | 0/1/1 | 3 | 3 | no | None | H_gone | 47 | 9 | - | 9/9 | True | None | 0 |
| Pantheon | tjorn | 39 | b0@1 | (12, 15) | 1/1/1 | 2 | 2 | no | None | H_gone | 47 | 8 | - | 8/8 | True | None | 0 |
| Pantheon | tjorn | 48 | b2@3 | (0, 1) | 0/1/1 | 2 | 2 | yes | 50 | released:hold nostand | 123 | 75 | - | 0/76 | False | 48 | 56 |
| Cookie | senja | 70 | b2@3 | (23, 1) | 1/1/1 | 6 | 6 | n/a | None | H_gone | 78 | 8 | - | 0/8 | False | 70 | 0 |
| Cookie | senja | 131 | b4@40 | (15, 5) | 0/1/1 | 1 | 1 | no | None | H_gone | 140 | 9 | - | 0/9 | False | 131 | 0 |
| Cookie | fano | 16 | b0@1 | (6, 7) | 1/1/1 | 0 | 0 | yes | 17 | spikes_gone | 32 | 16 | - | 4/17 | True | 20 | 12 |
| Cookie | fano | 19 | b3@4 | (6, 7) | 1/1/1 | 5 | 5 | n/a | 35 | released:hold covered | 20 | 1 | - | 1/2 | True | 20 | 1 |
| Cookie | fano | 28 | b3@4 | (6, 7) | 1/1/1 | 7 | 7 | yes | 35 | released:hold covered | 29 | 1 | - | 0/2 | False | 28 | 1 |
| Cookie | fano | 47 | b2@3 | (6, 7) | 0/1/1 | 4 | 4 | n/a | None | released:hold covered | 48 | 1 | - | 0/2 | False | 47 | 0 |
| Cookie | fano | 47 | b3@4 | (6, 7) | 0/1/1 | 1 | 1 | yes | 49 | H_gone | 112 | 65 | - | 2/65 | False | 47 | 41 |
| Cookie | fano | 54 | b2@3 | (6, 7) | 1/1/1 | 7 | 7 | n/a | None | released:hold covered | 55 | 1 | - | 0/2 | False | 54 | 1 |
| Cookie | fano | 107 | b5@104 | (1, 8) | 0/1/1 | 4 | 4 | no | None | H_gone | 116 | 9 | - | 5/9 | True | 112 | 0 |
| Cookie | fano | 108 | b1@2 | (1, 8) | 1/1/1 | 5 | 5 | n/a | None | u_dead | 112 | 4 | - | 4/5 | True | 112 | 0 |
| Cookie | fano | 108 | b4@62 | (1, 8) | 1/1/1 | 3 | 3 | no | None | H_gone | 116 | 8 | - | 4/8 | True | 112 | 0 |
| Cookie | hallands | 179 | b2@3 | (17, 9) | 1/1/1 | 5 | 5 | n/a | None | H_gone | 183 | 4 | - | 4/4 | True | None | 0 |
| Cookie | hallands | 278 | b4@182 | (5, 13) | 1/1/1 | 1 | 1 | yes | 279 | ongoing at game end | 426 | 148 | - | 0/149 | False | 278 | 114 |
| Cookie | tjorn | 180 | b2@3 | (9, 15) | 1/1/1 | 0 | 0 | yes | 180 | released:hold nostand | 205 | 25 | - | 26/26 | True | None | 20 |
| Cookie | heimaey | 55 | b3@4 | (9, 2) | 0/1/1 | 2 | 2 | yes | 58 | H_gone | 120 | 65 | - | 0/65 | False | 55 | 41 |
| Cookie | heimaey | 56 | b0@1 | (10, 2) | 1/1/1 | 0 | 0 | yes | 57 | H_gone | 184 | 128 | - | 0/128 | False | 56 | 90 |
| Cookie | heimaey | 83 | b1@2 | (10, 2) | 1/1/1 | 5 | 5 | n/a | None | released:hold covered | 84 | 1 | - | 0/2 | False | 83 | 1 |
| Cookie | heimaey | 95 | b1@2 | (10, 2) | 1/1/1 | 5 | 5 | n/a | None | released:hold covered | 96 | 1 | - | 0/2 | False | 95 | 1 |
| Cookie | heimaey | 161 | b1@2 | (10, 2) | 1/1/1 | 4 | 4 | no | None | H_gone | 184 | 23 | - | 0/23 | False | 161 | 12 |
| Cookie | heimaey | 320 | b1@2 | (6, 17) | 1/1/1 | 1 | 1 | yes | 321 | ongoing at game end | 535 | 215 | - | 0/216 | False | 320 | 162 |
| Torsko | fano | 48 | b0@1 | (8, 1) | 1/1/1 | 6 | 6 | n/a | None | H_gone | 56 | 8 | 예 | 4/8 | True | 52 | 0 |

**끝난 꼴**(켜짐 43번 기준; 봇 로그 해제와 참 값의 첫 번째):

| 끝 | 수 |
|---|---|
| H_gone | 19 |
| released:hold covered | 10 |
| spikes_gone | 7 |
| released:hold nostand | 3 |
| u_dead | 2 |
| ongoing at game end | 2 |

H 장면(같은 H에서 앞 켜짐 후 40라운드 넘게 새로 켜진 첫 켜짐) 29개 기준 가시가 사라진 방식과 줄 이어짐(R3 (나)):

| 가시 운명(곁 가시 각각) | 수 |
|---|---|
| damage: spike shot | 9 |
| alive at game end | 8 |
| damage: gunner shot | 6 |
| removed without damage (own destroy or self) | 6 |

| 줄(첫 켜짐 29개) | 수 |
|---|---|
| 켜질 때 이미 끊김(또는 짓는 중) | 19 |
| 켜질 때 이어졌다가 끊김 | 7 |
| 내내 이어짐 | 3 |

`keep` 줄(18개)은 '다른 알림이 오는데 내가 H를 쥐고 있어 놓지 않음'이다. 줄 칸 = 알림 칸(H가 아님)이고 H = 그 빌더의 앞 켜짐 H로 풀었다. H 상태:

| 판 | r | 빌더 | 알림 칸 | H | H 살아 있음 | H 곁 참 가시 수 |
|---|---|---|---|---|---|---|
| hold Cookie senja g1 | 72 | b2@3 | [22, 2] | [23, 1] | True | 1 |
| hold Cookie senja g1 | 133 | b4@40 | [15, 4] | [15, 5] | True | 1 |
| hold Cookie senja g1 | 170 | b4@40 | [23, 2] | [15, 5] | False | 2 |
| hold Cookie fano g3 | 109 | b4@62 | [2, 9] | [1, 8] | True | 1 |
| hold Cookie fano g3 | 118 | b4@62 | [3, 10] | [1, 8] | False | 1 |
| hold Cookie tjorn g6 | 188 | b2@3 | [10, 16] | [9, 15] | True | 1 |
| hold Cookie heimaey g7 | 59 | b0@1 | [9, 2] | [10, 2] | True | 1 |
| hold Cookie heimaey g7 | 220 | b3@4 | [9, 4] | [9, 2] | False | 1 |
| hold Cookie heimaey g7 | 245 | b3@4 | [6, 5] | [9, 2] | False | 1 |
| hold Erebus fano g3 | 23 | b3@4 | [7, 13] | [7, 14] | True | 1 |
| hold Erebus fano g3 | 29 | b2@3 | [13, 8] | [14, 7] | True | 1 |
| hold Erebus fano g3 | 50 | b2@3 | [10, 7] | [9, 8] | True | 1 |
| hold Erebus fano g3 | 76 | b3@4 | [8, 13] | [7, 14] | True | 1 |
| hold Pantheon fano g3 | 21 | b0@1 | [10, 9] | [8, 8] | True | 1 |
| hold Pantheon tjorn g6 | 42 | b1@2 | [12, 16] | [12, 15] | True | 1 |
| hold EMPEROR fano g3 | 15 | b0@1 | [10, 9] | [9, 8] | True | 1 |
| hold EMPEROR fano g3 | 47 | b1@2 | [9, 9] | [8, 8] | True | 1 |
| hold EMPEROR fano g3 | 68 | b0@1 | [12, 6] | [11, 5] | True | 1 |

### 3.2 ring (B1)

정의: ① = 켜진 광석이 (a) 그 판에서 봇 로그의 첫 티타늄 광석 `plan`의 광석(팀 전체에서 시간순 첫, 리플레이 환경 2)인가, (b) 그 빌더 자신의 첫 티타늄 plan 광석인가(`ring_first`는 빌더마다 읽는다: `dec_claim.py` ring_step), (c) 우리가 처음 지은 티타늄 하베스터 칸인가. 다시 켜짐은 그 광석에 앞서 선 우리 하베스터의 삶(태어남·죽음·원인)을 적는다. ② = 켜진 라운드 r0−1/r0 끝 상태의 광석 곁(체비쇼프 1) 적 가시 수(참 값; 아는 근사 따로). ③ = 켜진 plan의 장벽 일(`jobs`의 'b') k개 가운데 r0..r0+60에 우리 팀이 실제로 놓은 장벽 수(표에 적음). 판정: 창 끝(r0+60)에 계획 칸 가운데 **아무 건물도 없는 칸**이 남고(우리 컨베이어나 적 건물이 선 칸은 '덮임/막힘'으로 보고 남은 칸으로 세지 않음) 빌더가 창 안에 살아 있고 hp 감소가 없고 판이 안 끝났으면 실패. 장벽 수만 센 엄격판(`chk3_barriers_all_built_by_us`)도 JSON에 있다. ④ = 창 안 어느 라운드에서 그 빌더가 있는 연결 영역이 12칸 미만이고 코어 둘레(체비쇼프 2~3) 어디에도 걸어 못 닿는 라운드가 3개 이상. R3 (다) = 켜진 뒤 적 빌더/적 가시가 광석에서 체비쇼프 2·1 안에 처음 든 라운드와 그때 빈 고리 칸.

켜짐 14번(판 9개). ① (a)=아님 5, (b)=아님 5, (c)=아님 5, 다시 켜짐 5. ② 곁 가시 있음(참) 0. ③ 실패 5(+ 빌더 잃음·공격으로 면제 2; 장벽만 센 엄격판으로 모자란 켜짐 8). ④ 갇힘 0.

| 상대 | 맵 | 자리 | r0 | 광석 | ①a 팀 첫 plan | ①b 빌더 첫 plan | ①c 첫 하베스터 칸 | 다시 | 그 광석 하베스터(태어남→죽음(원인)) | ②곁 가시 참 전/후/아는 | 장벽 놓음/계획 k(60라운드) | 고리 완성 라운드 | ③ | 장벽을 못 놓은 칸의 주인(창 끝; null=빈 칸) | ④ | 최소 영역 | R3다 적 빌더 체2/체1 첫 라운드 | 적 가시 체2/체1 | 잃은 고리 장벽 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Erebus | senja | A | 17 | (23, 1) | 아니오 | 아니오 | 아니오 | - | 25→56(damage; spike shot by B) | 0/0/0 | 4/4 | 66 | - | - | - | 60 | 38/185 | 40/47 | 0 |
| Pantheon | senja | A | 17 | (23, 1) | 아니오 | 아니오 | 아니오 | - | 21→None(-) | 0/0/0 | 2/4 | None | 실패 | {"22,0": null, "24,2": ["conveyor", "A"]} | - | 60 | 63/None | None/None | 0 |
| Cookie | senja | A | 17 | (23, 1) | 아니오 | 아니오 | 아니오 | - | 21→104(damage; spike shot by B) | 0/0/0 | 2/4 | None | 실패 | {"24,0": null, "24,2": ["conveyor", "A"]} | - | 60 | 94/176 | 84/95 | 1 |
| Cookie | senja | A | 65 | (23, 1) | 아니오 | 예 | 아니오 | 다시 | 21→104(damage; spike shot by B) | 0/0/0 | 0/0 | None | - | - | - | 60 | 94/176 | 84/95 | 1 |
| Torsko | senja | A | 17 | (23, 1) | 아니오 | 아니오 | 아니오 | - | 21→None(-) | 0/0/0 | 2/4 | None | 실패 | {"22,0": null, "24,2": ["conveyor", "A"]} | - | 60 | None/None | None/None | 0 |
| EMPEROR | dovre | B | 1 | (29, 25) | 예 | 예 | 예 | - | 5→51(damage; spike shot by A);143→None(-) | 0/0/0 | 1/4 | None | 실패 | {"29,24": null, "28,25": ["spike", "A"], "30,26": null} | - | 60 | 39/None | 42/42 | 0 |
| Erebus | dovre | A | 1 | (5, 1) | 예 | 예 | 예 | - | 5→138(damage; builder_attack by B) | 0/0/0 | 4/4 | 34 | - | - | - | 60 | 70/73 | 99/None | 2 |
| Pantheon | dovre | A | 1 | (5, 1) | 예 | 예 | 예 | - | 5→None(-) | 0/0/0 | 4/4 | 34 | - | - | - | 60 | 66/None | None/None | 1 |
| Cookie | dovre | A | 1 | (5, 1) | 예 | 예 | 예 | - | 5→None(-) | 0/0/0 | 4/4 | 34 | - | - | - | 60 | None/None | None/None | 0 |
| Torsko | dovre | A | 1 | (5, 1) | 예 | 예 | 예 | - | 5→None(-) | 0/0/0 | 4/4 | 34 | - | - | - | 60 | 55/94 | 131/None | 1 |
| Torsko | dovre | A | 271 | (5, 1) | 예 | 아니오 | 예 | 다시 | 5→None(-) | 0/0/0 | 0/1 | None | 면제 | {"4,0": null} | - | 60 | 314/374 | 271/None | 0 |
| Torsko | dovre | A | 538 | (5, 1) | 예 | 예 | 예 | 다시 | 5→None(-) | 0/0/0 | 0/1 | None | 실패 | {"4,0": null} | - | 60 | 538/631 | 538/None | 0 |
| Torsko | dovre | A | 813 | (5, 1) | 예 | 예 | 예 | 다시 | 5→None(-) | 0/0/0 | 0/1 | None | 면제 | {"4,0": null} | - | 60 | 813/867 | 813/None | 0 |
| Torsko | dovre | A | 964 | (5, 1) | 예 | 예 | 예 | 다시 | 5→None(-) | 0/0/0 | 0/1 | None | - | {"4,0": null} | - | 60 | 964/None | 964/None | 0 |

### 3.3 risk (A2)

정의: ①②③은 봇 자신의 이벤트(`risk detour ore=.. len a -> b reach h -> h2 lim L`, 진단 복사본이 `lim`을 더 찍음)에서 읽는다: ① bfs 길의 사거리 칸 수 h > 0(봇이 아는 가시 기준), ② h2 < h(우회가 더 적음), ③ b ≤ lim. 이 셋은 코드가 켜짐의 조건으로 거는 것이라(`dec_claim.py:932-943`) 켜졌으면 모두 참이다. 따로 독립으로 센 값: 켜진 plan의 컨베이어 칸(우회 길) 가운데 plan 라운드 r−1/r 끝 상태의 적 가시 체비쇼프 1 안인 칸 수(참 값). 반사실 바탕이 같은 라운드에 같은 광석을 계획하면(r_fire < r_div일 때 같은 상태) 바탕의 bfs 길 칸 수와 그 가운데 참 사거리 칸 수를 4절 D에서 맞댄다.

켜짐 90번(판 21개; 봇 로그 detour 수 = 켜짐 수: 같음). ① 실패 0, ② 실패 0, ③ 실패 0, 로그와 못 맞춘 켜짐 0. 독립 셈: 우회 길의 칸 중 참 사거리에 든 칸이 있는 켜짐 53(전체 90), plan 줄을 못 찾음 0.

| 상대 | 맵 | r0 | 광석 | len bfs | len 우회 | 사거리 bfs | 사거리 우회 | lim | plan 칸 수 | 그중 참 사거리 칸 | 실제 놓은 칸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| EMPEROR | senja | 27 | (22, 8) | 16 | 21 | 3 | 0 | 40 | 21 | 0 | 0 |
| EMPEROR | fano | 57 | (8, 1) | 5 | 7 | 3 | 0 | 40 | 7 | 0 | 7 |
| EMPEROR | fano | 59 | (9, 6) | 6 | 11 | 3 | 0 | 12 | 11 | 5 | 0 |
| EMPEROR | fano | 78 | (1, 8) | 4 | 4 | 2 | 0 | 40 | 4 | 0 | 4 |
| EMPEROR | fano | 154 | (1, 8) | 6 | 7 | 4 | 0 | 40 | 7 | 0 | 7 |
| EMPEROR | hallands | 232 | (17, 9) | 8 | 16 | 2 | 0 | 40 | 16 | 0 | 0 |
| EMPEROR | heimaey | 38 | (10, 2) | 6 | 7 | 1 | 0 | 40 | 7 | 0 | 7 |
| EMPEROR | heimaey | 81 | (6, 17) | 13 | 14 | 5 | 0 | 40 | 14 | 0 | 2 |
| Erebus | senja | 42 | (15, 5) | 3 | 16 | 2 | 0 | 40 | 16 | 0 | 10 |
| Erebus | senja | 145 | (3, 6) | 24 | 29 | 3 | 0 | 40 | 29 | 0 | 1 |
| Erebus | fano | 20 | (7, 7) | 5 | 5 | 4 | 1 | 40 | 5 | 3 | 0 |
| Erebus | fano | 63 | (8, 1) | 5 | 22 | 5 | 0 | 40 | 22 | 0 | 2 |
| Erebus | hallands | 71 | (5, 9) | 2 | 4 | 2 | 0 | 40 | 4 | 1 | 0 |
| Erebus | hallands | 87 | (5, 13) | 13 | 16 | 5 | 0 | 40 | 16 | 0 | 0 |
| Erebus | hallands | 93 | (14, 14) | 16 | 17 | 1 | 0 | 40 | 17 | 0 | 17 |
| Erebus | hallands | 98 | (5, 13) | 13 | 20 | 5 | 0 | 40 | 20 | 0 | 0 |
| Erebus | hallands | 182 | (14, 14) | 19 | 24 | 3 | 0 | 40 | 24 | 0 | 23 |
| Erebus | tjorn | 43 | (5, 0) | 16 | 17 | 3 | 0 | 40 | 17 | 0 | 10 |
| Erebus | heimaey | 24 | (12, 0) | 9 | 11 | 1 | 0 | 40 | 11 | 2 | 2 |
| Erebus | heimaey | 33 | (12, 0) | 9 | 11 | 3 | 0 | 40 | 11 | 0 | 9 |
| Erebus | heimaey | 34 | (10, 2) | 5 | 7 | 1 | 0 | 40 | 7 | 0 | 4 |
| Erebus | heimaey | 152 | (9, 2) | 8 | 13 | 3 | 1 | 40 | 13 | 1 | 3 |
| Pantheon | senja | 88 | (23, 1) | 12 | 40 | 4 | 0 | 40 | 40 | 0 | 0 |
| Pantheon | fano | 18 | (9, 6) | 6 | 6 | 2 | 0 | 12 | 6 | 0 | 0 |
| Pantheon | fano | 61 | (9, 6) | 8 | 8 | 3 | 0 | 12 | 8 | 0 | 0 |
| Pantheon | fano | 68 | (7, 7) | 7 | 13 | 3 | 2 | 40 | 13 | 2 | 13 |
| Pantheon | tjorn | 34 | (9, 16) | 6 | 8 | 4 | 1 | 40 | 8 | 2 | 6 |
| Pantheon | tjorn | 78 | (9, 15) | 6 | 6 | 4 | 3 | 40 | 6 | 0 | 6 |
| Pantheon | heimaey | 99 | (0, 10) | 4 | 15 | 1 | 0 | 40 | 15 | 0 | 0 |
| Cookie | senja | 27 | (23, 10) | 9 | 13 | 1 | 0 | 40 | 13 | 1 | 1 |
| Cookie | fano | 44 | (11, 5) | 5 | 15 | 2 | 0 | 40 | 15 | 0 | 9 |
| Cookie | fano | 214 | (9, 8) | 2 | 4 | 2 | 1 | 40 | 4 | 1 | 0 |
| Cookie | fano | 318 | (7, 14) | 5 | 7 | 3 | 2 | 40 | 7 | 2 | 7 |
| Cookie | fano | 371 | (9, 6) | 6 | 9 | 5 | 0 | 40 | 9 | 1 | 6 |
| Cookie | fano | 386 | (9, 6) | 16 | 18 | 11 | 8 | 40 | 18 | 8 | 3 |
| Cookie | fano | 415 | (9, 6) | 9 | 13 | 8 | 0 | 40 | 13 | 6 | 5 |
| Cookie | fano | 431 | (9, 6) | 10 | 12 | 10 | 3 | 40 | 12 | 8 | 4 |
| Cookie | fano | 473 | (7, 7) | 12 | 19 | 11 | 3 | 40 | 19 | 12 | 4 |
| Cookie | fano | 487 | (7, 7) | 12 | 16 | 11 | 4 | 40 | 16 | 12 | 0 |
| Cookie | dovre | 191 | (17, 16) | 13 | 16 | 2 | 0 | 40 | 16 | 4 | 0 |
| Cookie | dovre | 312 | (19, 29) | 8 | 29 | 2 | 0 | 40 | 29 | 12 | 2 |
| Cookie | dovre | 315 | (17, 16) | 23 | 28 | 11 | 0 | 40 | 28 | 3 | 0 |
| Cookie | dovre | 340 | (17, 16) | 11 | 27 | 5 | 2 | 40 | 27 | 5 | 4 |
| Cookie | dovre | 468 | (17, 14) | 13 | 13 | 3 | 0 | 40 | 13 | 1 | 2 |
| Cookie | dovre | 476 | (17, 14) | 11 | 14 | 2 | 0 | 40 | 14 | 5 | 4 |
| Cookie | dovre | 601 | (19, 29) | 23 | 33 | 16 | 2 | 40 | 33 | 15 | 2 |
| Cookie | dovre | 622 | (19, 29) | 23 | 27 | 15 | 3 | 40 | 27 | 12 | 4 |
| Cookie | dovre | 767 | (13, 16) | 14 | 26 | 10 | 7 | 40 | 26 | 15 | 0 |
| Cookie | dovre | 780 | (13, 16) | 14 | 16 | 11 | 9 | 40 | 16 | 9 | 0 |
| Cookie | hallands | 135 | (25, 17) | 2 | 3 | 2 | 0 | 40 | 3 | 0 | 3 |
| Cookie | tjorn | 17 | (12, 16) | 4 | 25 | 4 | 0 | 40 | 25 | 0 | 1 |
| Cookie | tjorn | 17 | (8, 16) | 8 | 27 | 4 | 0 | 40 | 27 | 0 | 0 |
| Cookie | tjorn | 54 | (12, 16) | 8 | 31 | 5 | 0 | 40 | 31 | 0 | 17 |
| Cookie | tjorn | 72 | (12, 16) | 8 | 32 | 8 | 0 | 40 | 32 | 0 | 20 |
| Cookie | tjorn | 80 | (12, 16) | 8 | 31 | 8 | 0 | 40 | 31 | 0 | 21 |
| Cookie | tjorn | 132 | (12, 16) | 8 | 27 | 7 | 0 | 40 | 27 | 3 | 6 |
| Cookie | tjorn | 151 | (12, 16) | 8 | 29 | 7 | 0 | 40 | 29 | 3 | 6 |
| Cookie | tjorn | 164 | (12, 16) | 8 | 8 | 8 | 5 | 40 | 8 | 1 | 0 |
| Cookie | tjorn | 178 | (12, 15) | 5 | 5 | 3 | 0 | 40 | 5 | 0 | 0 |
| Cookie | heimaey | 35 | (13, 19) | 11 | 12 | 2 | 0 | 40 | 12 | 0 | 7 |
| Cookie | heimaey | 55 | (13, 19) | 6 | 11 | 3 | 0 | 40 | 11 | 0 | 2 |
| Torsko | dovre | 130 | (16, 16) | 11 | 21 | 2 | 0 | 40 | 21 | 3 | 4 |
| Torsko | dovre | 518 | (15, 23) | 27 | 27 | 2 | 0 | 40 | 27 | 0 | 8 |
| Torsko | dovre | 563 | (15, 23) | 26 | 26 | 2 | 1 | 40 | 26 | 1 | 9 |
| Torsko | hallands | 141 | (15, 17) | 12 | 14 | 2 | 0 | 40 | 14 | 0 | 6 |
| Torsko | hallands | 154 | (21, 21) | 12 | 18 | 5 | 0 | 40 | 18 | 0 | 2 |
| Torsko | hallands | 162 | (9, 25) | 22 | 22 | 3 | 0 | 40 | 22 | 0 | 12 |
| Torsko | hallands | 182 | (15, 17) | 12 | 18 | 2 | 0 | 40 | 18 | 0 | 2 |
| Torsko | hallands | 293 | (15, 17) | 23 | 23 | 7 | 0 | 40 | 23 | 3 | 12 |
| Torsko | hallands | 489 | (16, 16) | 23 | 23 | 5 | 3 | 40 | 23 | 3 | 0 |
| Torsko | hallands | 523 | (16, 16) | 24 | 29 | 6 | 3 | 40 | 29 | 3 | 0 |
| Torsko | hallands | 651 | (15, 14) | 26 | 26 | 5 | 3 | 40 | 26 | 3 | 3 |
| Torsko | hallands | 710 | (25, 21) | 9 | 9 | 5 | 3 | 40 | 9 | 3 | 0 |
| Torsko | hallands | 770 | (17, 25) | 14 | 14 | 6 | 3 | 40 | 14 | 3 | 4 |
| Torsko | hallands | 797 | (17, 25) | 13 | 17 | 4 | 3 | 40 | 17 | 3 | 2 |
| Torsko | hallands | 822 | (17, 25) | 14 | 14 | 5 | 3 | 40 | 14 | 3 | 1 |
| Torsko | hallands | 867 | (25, 21) | 9 | 9 | 5 | 3 | 40 | 9 | 3 | 4 |
| Torsko | hallands | 893 | (17, 25) | 13 | 21 | 4 | 3 | 40 | 21 | 3 | 0 |
| Torsko | hallands | 906 | (9, 25) | 21 | 25 | 4 | 3 | 40 | 25 | 3 | 15 |
| Torsko | hallands | 916 | (17, 25) | 13 | 21 | 4 | 3 | 40 | 21 | 3 | 0 |
| Torsko | hallands | 923 | (17, 25) | 13 | 21 | 5 | 3 | 40 | 21 | 3 | 0 |
| Torsko | hallands | 930 | (17, 25) | 13 | 21 | 5 | 3 | 40 | 21 | 3 | 0 |
| Torsko | hallands | 941 | (17, 25) | 13 | 21 | 4 | 3 | 40 | 21 | 3 | 0 |
| Torsko | hallands | 944 | (17, 25) | 13 | 21 | 5 | 3 | 40 | 21 | 3 | 0 |
| Torsko | hallands | 957 | (9, 25) | 21 | 29 | 5 | 3 | 40 | 29 | 3 | 0 |
| Torsko | hallands | 959 | (9, 25) | 21 | 29 | 5 | 3 | 40 | 29 | 3 | 0 |
| Torsko | hallands | 962 | (9, 25) | 21 | 29 | 5 | 3 | 40 | 29 | 3 | 0 |
| Torsko | hallands | 965 | (9, 25) | 21 | 29 | 5 | 3 | 40 | 29 | 3 | 0 |
| Torsko | hallands | 968 | (9, 25) | 21 | 29 | 5 | 3 | 40 | 29 | 3 | 0 |
| Torsko | hallands | 971 | (9, 25) | 21 | 29 | 5 | 3 | 40 | 29 | 3 | 0 |

켜진 판 수 21 대 6.1의 95% 점 17: 위 표가 켜짐마다 ①②③을 본 결과다. 잘못 켜짐(조건 불성립) = ① 0, ② 0, ③ 0.

## 4. C. 켜짐 빠짐 훑기 (13 R2), 팔 105판

정의: 장면은 각 팔 자신의 스위치의 것만. '아는' = 위 3.1의 근사(우리 유닛 시야에 든 적 있고 산 가시). 이 훑기는 스위치가 실제로 켜지는 조건(빌더 한정 기억, 바쁜 빌더 `b.ld`, 해제 뒤 4라운드 대기 `ld_hold_bad`, 값 규칙, ring의 all-or-none·고리 끊김 검사, risk의 `lim` 안 더 적은 우회 존재)을 모두 모형으로 만들지 않았다. 그래서 '빠짐 장면' 수는 **상한**이다(조건을 모형이 덜 걸러서). 확인할 후보 목록이지 켜짐 빠짐 확정이 아니다.

### 4.1 hold

장면 라운드 r = 우리 하베스터 H가 있고, 곁(체비쇼프 1)에 '아는' 가시가 **정확히 하나**(r−1 또는 r 끝에 산 것)이고, 우리 빌더 하나가 서는 칸(가시 사거리 밖 직교 이웃)에 `hold_in_time`(봇 코드 산술 그대로, n_e = 1, H hp = r−1 끝 hp, 최대 30)으로 닿을 수 있음. 에피소드 = 같은 H의 이어진 장면 라운드(끊김 1라운드까지 허용). '덮임' = r−1 끝에 우리 다른 빌더가 서는 칸에 서 있음(봇은 이때 새로 안 든다: `_friends_on`). 켜짐이 끝난 뒤(봇 로그 take~release/빌더 죽음) 라운드는 '쥐고 있음'으로 세고 빠짐 라운드에서 뺀다. 빠짐 라운드 = 장면이고 쥐고 있지 않고 r..r+2에 그 H의 켜짐이 없는 라운드.

| 상대 | 판 | 장면 에피소드 | 장면 라운드 | 켜짐(take) | 켜짐 없이 끝난 에피소드 | 그중 덮이지 않은 라운드가 있는 것 | 그런 에피소드가 있는 판 | 빠짐 라운드 | 그중 덮이지 않음 | 장면 밖 켜짐 |
|---|---|---|---|---|---|---|---|---|---|---|
| EMPEROR | 7 | 7 | 33 | 6 | 4 | 4 | 3 | 13 | 13 | 0 |
| Erebus | 7 | 19 | 352 | 11 | 9 | 6 | 5 | 21 | 8 | 0 |
| Pantheon | 7 | 7 | 99 | 5 | 3 | 3 | 2 | 5 | 5 | 0 |
| Cookie | 7 | 19 | 688 | 20 | 8 | 7 | 3 | 14 | 13 | 0 |
| Torsko | 7 | 4 | 15 | 1 | 3 | 3 | 3 | 13 | 13 | 0 |
| 합 | 35 | 56 | 1187 | 43 | 27 | 23 | 16 | 66 | 52 | 0 |

켜짐 없이 끝난 에피소드 목록(덮이지 않은 라운드가 하나라도 있는 것):

| 상대 | 맵 | H | 시작 | 끝 | 장면 라운드 | 덮이지 않은 라운드 |
|---|---|---|---|---|---|---|
| Torsko | fano | (1, 8) | 67 | 68 | 2 | 2 |
| Torsko | dovre | (13, 14) | 136 | 141 | 6 | 6 |
| Torsko | hallands | (13, 5) | 163 | 167 | 5 | 5 |
| Cookie | senja | (23, 1) | 73 | 74 | 2 | 2 |
| Cookie | senja | (22, 1) | 70 | 70 | 1 | 1 |
| Cookie | senja | (22, 1) | 74 | 74 | 1 | 1 |
| Cookie | senja | (23, 7) | 83 | 84 | 2 | 2 |
| Cookie | senja | (14, 5) | 131 | 135 | 5 | 5 |
| Cookie | fano | (6, 7) | 108 | 108 | 1 | 1 |
| Cookie | fano | (8, 1) | 174 | 175 | 2 | 2 |
| Erebus | senja | (15, 20) | 74 | 74 | 1 | 1 |
| Erebus | fano | (14, 7) | 52 | 52 | 1 | 1 |
| Erebus | fano | (9, 8) | 63 | 181 | 119 | 3 |
| Erebus | dovre | (17, 16) | 135 | 136 | 2 | 2 |
| Erebus | hallands | (25, 17) | 153 | 162 | 10 | 3 |
| Erebus | heimaey | (16, 17) | 25 | 25 | 1 | 1 |
| Pantheon | fano | (14, 7) | 32 | 33 | 2 | 2 |
| Pantheon | fano | (7, 14) | 98 | 98 | 1 | 1 |
| Pantheon | heimaey | (16, 17) | 25 | 26 | 2 | 2 |
| EMPEROR | senja | (15, 20) | 37 | 38 | 2 | 2 |
| EMPEROR | fano | (9, 8) | 44 | 45 | 2 | 2 |
| EMPEROR | fano | (9, 8) | 48 | 49 | 2 | 2 |
| EMPEROR | hallands | (21, 25) | 57 | 62 | 6 | 6 |

### 4.2 ring

방법: 진단 복사본 `ship3d_ring_log`(행동 같음: 35판 모두 `fidelity null`)가 `ring_step`의 일찍 나가는 자리마다 이유를 `V3LOG`에 찍는다(`ringdiag`; 봇 규칙 그대로). 한 판의 티타늄 광석 plan(어느 빌더든, 리플레이 환경 2)마다 이유를 센다: fire(그 plan에 장벽 일이 있음), not-first(그 빌더의 `ring_first`가 다른 광석), late(광석 곁에 이미 적 가시 사거리), skip(고리 k = 0: 전부 덮기·서는 칸·고리 끊김·가격 규칙 중 하나에 걸림; 어느 것인지는 같은 줄에 안 나눠 찍힘), silent(`ring_done`, 경제 모드, 스위치 꺼짐 등 조용히 나감). **평가된 장면** = 이유가 fire·skip·late 중 하나이고(ring_step이 그 광석에 대해 끝까지 평가함) plan 때 그 광석 8칸 가운데 빈 고리 칸(환경 빈 칸, 건물 없음, 우리 코어 둘레 12칸 아님, 이 plan의 컨베이어 칸 아님)이 하나 이상. **빠짐 후보** = 평가된 장면인데 fire가 아님.

| 상대 | 맵 | Ti plan 수 | fire | not-first | late | skip | silent | 평가된 장면 | 빠짐 후보 | 빠짐 후보 목록(r 광석 빈 고리 칸 이유) |
|---|---|---|---|---|---|---|---|---|---|---|
| EMPEROR | senja | 9 | 0 | 5 | 0 | 1 | 3 | 1 | 1 | r18 (23, 18) free2 (ore=(23,18) k=0 barrier=6 harvester=42) |
| Erebus | senja | 12 | 1 | 6 | 0 | 0 | 5 | 1 | 0 |  |
| Pantheon | senja | 11 | 1 | 1 | 0 | 1 | 8 | 2 | 1 | r55 (23, 7) free3 (ore=(23,7) k=0 barrier=7 harvester=53) |
| Cookie | senja | 9 | 1 | 2 | 0 | 0 | 6 | 1 | 0 |  |
| Torsko | senja | 17 | 1 | 8 | 0 | 1 | 7 | 2 | 1 | r57 (22, 8) free2 (ore=(22,8) k=0 barrier=7 harvester=52) |
| EMPEROR | oresund | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |  |
| Erebus | oresund | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |  |
| Pantheon | oresund | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |  |
| Cookie | oresund | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |  |
| Torsko | oresund | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |  |
| EMPEROR | fano | 7 | 0 | 5 | 0 | 0 | 2 | 0 | 0 |  |
| Erebus | fano | 7 | 0 | 0 | 0 | 1 | 6 | 1 | 1 | r38 (8, 1) free5 (ore=(8,1) k=0 barrier=6 harvester=44) |
| Pantheon | fano | 9 | 0 | 1 | 0 | 2 | 6 | 2 | 2 | r31 (8, 1) free6 (ore=(8,1) k=0 barrier=6 harvester=43); r103 (8, 1) free2 (ore=(8,1) k=0 barrier=6 harvester=41) |
| Cookie | fano | 12 | 0 | 3 | 0 | 1 | 8 | 1 | 1 | r39 (8, 1) free6 (ore=(8,1) k=0 barrier=7 harvester=51) |
| Torsko | fano | 6 | 0 | 0 | 0 | 0 | 6 | 0 | 0 |  |
| EMPEROR | dovre | 10 | 1 | 3 | 0 | 0 | 6 | 1 | 0 |  |
| Erebus | dovre | 8 | 1 | 5 | 0 | 0 | 2 | 1 | 0 |  |
| Pantheon | dovre | 12 | 1 | 6 | 0 | 0 | 5 | 1 | 0 |  |
| Cookie | dovre | 12 | 1 | 6 | 0 | 0 | 5 | 1 | 0 |  |
| Torsko | dovre | 24 | 5 | 8 | 0 | 1 | 10 | 5 | 0 |  |
| EMPEROR | hallands | 21 | 0 | 8 | 0 | 3 | 10 | 3 | 3 | r57 (25, 17) free5 (ore=(25,17) k=0 barrier=6 harvester=45); r107 (21, 21) free4 (ore=(21,21) k=0 barrier=7 harvester=50); r299 (21, 21) free6 (ore=(21,21) k=0 barrier=8 harvester=56) |
| Erebus | hallands | 13 | 0 | 7 | 0 | 2 | 4 | 2 | 2 | r14 (9, 5) free7 (ore=(9,5) k=0 barrier=5 harvester=36); r62 (9, 5) free7 (ore=(9,5) k=0 barrier=6 harvester=46) |
| Pantheon | hallands | 21 | 0 | 9 | 0 | 2 | 10 | 2 | 2 | r14 (9, 5) free7 (ore=(9,5) k=0 barrier=5 harvester=36); r56 (9, 5) free6 (ore=(9,5) k=0 barrier=7 harvester=46) |
| Cookie | hallands | 12 | 0 | 6 | 0 | 1 | 5 | 1 | 1 | r14 (9, 5) free7 (ore=(9,5) k=0 barrier=5 harvester=36) |
| Torsko | hallands | 17 | 0 | 12 | 0 | 1 | 4 | 1 | 1 | r14 (9, 5) free7 (ore=(9,5) k=0 barrier=5 harvester=36) |
| EMPEROR | tjorn | 10 | 0 | 3 | 0 | 0 | 7 | 0 | 0 |  |
| Erebus | tjorn | 15 | 0 | 2 | 0 | 0 | 13 | 0 | 0 |  |
| Pantheon | tjorn | 17 | 0 | 6 | 0 | 0 | 11 | 0 | 0 |  |
| Cookie | tjorn | 10 | 0 | 2 | 1 | 0 | 7 | 1 | 1 | r605 (8, 16) free3 (ore=(8,16) enemy spike reach) |
| Torsko | tjorn | 7 | 0 | 2 | 0 | 1 | 4 | 0 | 0 |  |
| EMPEROR | heimaey | 7 | 0 | 4 | 0 | 2 | 1 | 2 | 2 | r2 (25, 9) free2 (ore=(25,9) k=0 barrier=4 harvester=32); r130 (16, 18) free3 (ore=(16,18) k=0 barrier=7 harvester=47) |
| Erebus | heimaey | 8 | 0 | 2 | 0 | 1 | 5 | 0 | 0 |  |
| Pantheon | heimaey | 12 | 0 | 8 | 0 | 0 | 4 | 0 | 0 |  |
| Cookie | heimaey | 12 | 0 | 4 | 0 | 0 | 8 | 0 | 0 |  |
| Torsko | heimaey | 10 | 0 | 5 | 0 | 1 | 4 | 1 | 1 | r35 (9, 1) free3 (ore=(9,1) k=0 barrier=6 harvester=42) |

| 상대 | 평가된 장면이 있는 판 | 평가된 장면 수 | 그중 켜짐 | 빠짐 후보 |
|---|---|---|---|---|
| EMPEROR | 4 | 7 | 1 | 6 |
| Erebus | 4 | 5 | 2 | 3 |
| Pantheon | 4 | 7 | 2 | 5 |
| Cookie | 5 | 5 | 2 | 3 |
| Torsko | 4 | 9 | 6 | 3 |
| 합 | 21 | 33 | 13 | 20 |

### 4.3 risk

장면 = 그 판의 봇 로그 `plan`(컨베이어 일이 있는 것) 가운데 (가) 같은 라운드·빌더·광석의 detour 켜짐이 있거나 (나) 최종 길의 컨베이어 칸 가운데 '아는' 가시의 체비쇼프 1 안인 칸이 있는 것. 빠짐 후보 = 장면인데 detour가 없는 plan. bfs 길이 사거리를 지나도 `lim` 안의 더 적은 우회가 없으면 정상적으로 안 켜지므로 후보 수는 상한이다(우회 존재 여부는 재지 않았다: 봇의 `chain_risk`를 오프라인으로 돌리지 않음).

| 상대 | 판 | plan 수 | 장면 plan | 그중 켜짐 | 빠짐 후보 | 빠짐 후보가 있는 판 | 켜짐(fires) 수 |
|---|---|---|---|---|---|---|---|
| EMPEROR | 7 | 83 | 12 | 8 | 4 | 2 | 8 |
| Erebus | 7 | 81 | 24 | 14 | 10 | 4 | 14 |
| Pantheon | 7 | 92 | 13 | 7 | 6 | 4 | 7 |
| Cookie | 7 | 133 | 49 | 32 | 17 | 4 | 32 |
| Torsko | 7 | 114 | 36 | 29 | 7 | 2 | 29 |
| 합 | 35 | 503 | 134 | 90 | 44 | 16 | 90 |

## 5. D. 국소 장면 (6.3), 반사실 바탕과 맞댐

반사실 바탕 판의 상대는 r_div 뒤 인형(react)이다. 14절에 따라 승패·모은 티타늄에는 쓰지 않는다. 아래 Ti 값은 6.3 비용 칸(ring r100 차이)이 요구해서 적었을 뿐이다.

### 5.1 hold: s, r = max(s+9, r_fire)+4에서 H가 팔/바탕에서 살아 있나

s = r0 곁에 있던 가시 중 가장 일찍 태어난 가시의 라운드. H 살아 있음 = 그 칸에 우리 하베스터가 r 끝 상태에 있음(타일 기준). 바탕에서 r이 판 끝을 넘으면 판 끝 라운드를 썼다('바탕 판 끝' 칸). Ti = 켜진 때부터 팔의 끝 라운드까지 우리 빌더가 그 H를 고친 횟수(치유 1회 1 Ti, R-HEAL-01; 근거: `rules/register.jsonl` 아닌 규칙 문서 doc:1028). 붙든 라운드 = 팔 끝 라운드 − r0. '첫 켜짐' = 같은 H에서 앞 켜짐 40라운드 안이 아닌 켜짐.

| 상대 | 맵 | r_fire | 빌더 | H | s | r | 첫 켜짐 | r_fire<r_div | 팔 H(r) | 바탕 H(r) | 곁 가시 팔/바탕(r) | 팔 H 처음 사라짐 | 바탕 H 처음 사라짐 | 팔 Ti(고침) | 바탕 고침 | 붙든 라운드 | 끝 | 다름 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| EMPEROR | fano | 13 | b0@1 | (9, 8) | 13 | 26 | 예 | 예 | 산 hp30 | 없음 hpNone | 0/1 | 53 | 22 | 9 | 0 | 12 | spikes_gone | 예 |
| EMPEROR | fano | 18 | b3@4 | (9, 8) | 13 | 26 | - | 아니오 | 산 hp30 | 없음 hpNone | 0/1 | 53 | 22 | 0 | 0 | 1 | released:hold covered | 예 |
| EMPEROR | fano | 24 | b3@4 | (9, 8) | 13 | 28 | - | 아니오 | 산 hp30 | 없음 hpNone | 0/1 | 53 | 24 | 2 | 0 | 1 | spikes_gone | 예 |
| EMPEROR | fano | 44 | b1@2 | (8, 8) | 44 | 57 | 예 | 아니오 | 없음 hpNone | 산 hp6 | 1/0 | 53 | 44 | 0 | 0 | 4 | released:hold covered | 예 |
| EMPEROR | fano | 44 | b2@3 | (8, 8) | 44 | 57 | - | 아니오 | 없음 hpNone | 산 hp6 | 1/0 | 53 | 44 | 0 | 0 | 4 | released:hold covered | 예 |
| EMPEROR | fano | 65 | b0@1 | (11, 5) | 64 | 77 | 예 | 아니오 | 없음 hpNone | 산 hp30 | 1/0 | 73 | None | 0 | 0 | 8 | H_gone | 예 |
| Erebus | senja | 31 | b3@4 | (23, 18) | 31 | 44 | 예 | 예 | 없음 hpNone | 없음 hpNone | 0/0 | 40 | 40 | 0 | 0 | 9 | H_gone | - |
| Erebus | fano | 21 | b3@4 | (7, 14) | 18 | 31 | 예 | 예 | 산 hp14 | 없음 hpNone | 1/1 | 175 | 27 | 39 | 0 | 50 | spikes_gone | 예 |
| Erebus | fano | 25 | b0@1 | (9, 8) | 10 | 29 | 예 | 아니오 | 산 hp30 | 산 hp30 | 0/0 | 185 | 62 | 0 | 0 | 1 | spikes_gone | - |
| Erebus | fano | 26 | b2@3 | (14, 7) | 25 | 38 | 예 | 아니오 | 산 hp18 | 없음 hpNone | 1/1 | 57 | 34 | 16 | 0 | 21 | spikes_gone | 예 |
| Erebus | fano | 49 | b2@3 | (9, 8) | 48 | 61 | - | 아니오 | 산 hp6 | 산 hp6 | 1/1 | 185 | 62 | 96 | 0 | 136 | H_gone | 예 |
| Erebus | fano | 74 | b3@4 | (7, 14) | 74 | 87 | 예 | 아니오 | 산 hp18 | 없음 hpNone | 1/0 | 175 | 74 | 72 | 0 | 101 | H_gone | 예 |
| Erebus | fano | 155 | b1@2 | (7, 14) | 74 | 159 | 예 | 아니오 | 산 hp18 | 없음 hpNone | 1/0 | 175 | 155 | 9 | 0 | 20 | H_gone | 예 |
| Erebus | dovre | 132 | b3@4 | (17, 16) | 131 | 144 | 예 | 아니오 | 없음 hpNone | 없음 hpNone | 1/1 | 137 | 137 | 0 | 0 | 5 | H_gone | - |
| Erebus | hallands | 45 | b2@3 | (21, 25) | 45 | 58 | 예 | 예 | 없음 hpNone | 없음 hpNone | 1/1 | 54 | 54 | 0 | 0 | 9 | H_gone | - |
| Erebus | hallands | 57 | b2@3 | (25, 21) | 57 | 70 | 예 | 아니오 | 없음 hpNone | 없음 hpNone | 1/1 | 62 | 62 | 0 | 0 | 1 | released:hold covered | - |
| Erebus | tjorn | 33 | b0@1 | (12, 15) | 26 | 39 | 예 | 아니오 | 산 hp18 | 없음 hpNone | 1/1 | 276 | 39 | 13 | 0 | 13 | spikes_gone | 예 |
| Pantheon | fano | 19 | b0@1 | (8, 8) | 18 | 31 | 예 | 아니오 | 없음 hpNone | 없음 hpNone | 2/2 | 31 | 27 | 6 | 1 | 7 | released:hold nostand | 예 |
| Pantheon | fano | 293 | b2@285 | (7, 8) | 293 | 306 | 예 | 아니오 | 산 hp6 | 산 hp30 | 1/0 | 310 | None | 5 | 0 | 8 | u_dead | 예 |
| Pantheon | tjorn | 38 | b1@2 | (12, 15) | 38 | 51 | 예 | 예 | 없음 hpNone | 없음 hpNone | 1/0 | 47 | 47 | 0 | 0 | 9 | H_gone | - |
| Pantheon | tjorn | 39 | b0@1 | (12, 15) | 38 | 51 | - | 예 | 없음 hpNone | 없음 hpNone | 1/0 | 47 | 47 | 0 | 0 | 8 | H_gone | - |
| Pantheon | tjorn | 48 | b2@3 | (0, 1) | 48 | 61 | 예 | 아니오 | 산 hp18 | 없음 hpNone | 1/1 | 128 | 48 | 56 | 0 | 75 | released:hold nostand | 예 |
| Cookie | senja | 70 | b2@3 | (23, 1) | 69 | 82 | 예 | 예 | 없음 hpNone | 없음 hpNone | 1/1 | 78 | 78 | 0 | 0 | 8 | H_gone | - |
| Cookie | senja | 131 | b4@40 | (15, 5) | 131 | 144 | 예 | 아니오 | 없음 hpNone | 산 hp30 | 1/0 | 140 | None | 0 | 0 | 9 | H_gone | 예 |
| Cookie | fano | 16 | b0@1 | (6, 7) | 15 | 28 | 예 | 예 | 산 hp18 | 없음 hpNone | 1/1 | 112 | 24 | 12 | 0 | 16 | spikes_gone | 예 |
| Cookie | fano | 19 | b3@4 | (6, 7) | 15 | 28 | - | 아니오 | 산 hp18 | 없음 hpNone | 1/1 | 112 | 24 | 1 | 0 | 1 | released:hold covered | 예 |
| Cookie | fano | 28 | b3@4 | (6, 7) | 15 | 32 | - | 아니오 | 산 hp18 | 없음 hpNone | 0/0 | 112 | 28 | 1 | 0 | 1 | released:hold covered | 예 |
| Cookie | fano | 47 | b2@3 | (6, 7) | 47 | 60 | - | 아니오 | 산 hp18 | 없음 hpNone | 1/1 | 112 | 47 | 0 | 0 | 1 | released:hold covered | 예 |
| Cookie | fano | 47 | b3@4 | (6, 7) | 47 | 60 | - | 아니오 | 산 hp18 | 없음 hpNone | 1/1 | 112 | 47 | 41 | 0 | 65 | H_gone | 예 |
| Cookie | fano | 54 | b2@3 | (6, 7) | 47 | 60 | - | 아니오 | 산 hp18 | 없음 hpNone | 1/1 | 112 | 54 | 1 | 0 | 1 | released:hold covered | 예 |
| Cookie | fano | 107 | b5@104 | (1, 8) | 107 | 120 | 예 | 아니오 | 없음 hpNone | 없음 hpNone | 1/1 | 116 | 117 | 0 | 0 | 9 | H_gone | - |
| Cookie | fano | 108 | b1@2 | (1, 8) | 107 | 120 | - | 아니오 | 없음 hpNone | 없음 hpNone | 1/1 | 116 | 117 | 0 | 0 | 4 | u_dead | - |
| Cookie | fano | 108 | b4@62 | (1, 8) | 107 | 120 | - | 아니오 | 없음 hpNone | 없음 hpNone | 1/1 | 116 | 117 | 0 | 0 | 8 | H_gone | - |
| Cookie | hallands | 179 | b2@3 | (17, 9) | 178 | 191 | 예 | 아니오 | 없음 hpNone | 없음 hpNone | 1/1 | 183 | 183 | 0 | 0 | 4 | H_gone | - |
| Cookie | hallands | 278 | b4@182 | (5, 13) | 273 | 286 | 예 | 아니오 | 산 hp14 | 없음 hpNone | 1/1 | None | 282 | 114 | 0 | 148 | ongoing at game end | 예 |
| Cookie | tjorn | 180 | b2@3 | (9, 15) | 159 | 184 | 예 | 예 | 산 hp22 | 산 hp10 | 1/1 | 257 | 187 | 20 | 1 | 25 | released:hold nostand | 예 |
| Cookie | heimaey | 55 | b3@4 | (9, 2) | 55 | 68 | 예 | 예 | 산 hp18 | 없음 hpNone | 1/1 | 120 | 64 | 41 | 1 | 65 | H_gone | 예 |
| Cookie | heimaey | 56 | b0@1 | (10, 2) | 55 | 68 | 예 | 아니오 | 산 hp18 | 없음 hpNone | 1/1 | 184 | 64 | 90 | 0 | 128 | H_gone | 예 |
| Cookie | heimaey | 83 | b1@2 | (10, 2) | 55 | 87 | - | 아니오 | 산 hp30 | 없음 hpNone | 1/1 | 184 | 83 | 1 | 0 | 1 | released:hold covered | 예 |
| Cookie | heimaey | 95 | b1@2 | (10, 2) | 55 | 99 | - | 아니오 | 산 hp30 | 없음 hpNone | 1/0 | 184 | 95 | 1 | 0 | 1 | released:hold covered | 예 |
| Cookie | heimaey | 161 | b1@2 | (10, 2) | 55 | 165 | 예 | 아니오 | 산 hp22 | 없음 hpNone | 1/0 | 184 | 161 | 12 | 0 | 23 | H_gone | 예 |
| Cookie | heimaey | 320 | b1@2 | (6, 17) | 319 | 332 | 예 | 아니오 | 산 hp18 | 산 hp30 | 1/0 | None | None | 162 | 0 | 215 | ongoing at game end | 예 |
| Torsko | fano | 48 | b0@1 | (8, 1) | 47 | 60 | 예 | 예 | 없음 hpNone | 없음 hpNone | 0/0 | 56 | 56 | 0 | 0 | 8 | H_gone | - |

### 5.2 ring

바탕이 그 H를 잃은 첫 라운드(그 광석 칸의 우리 하베스터가 제거된 첫 라운드)와 팔의 H가 그때 살아 있나, 두 판에서 H 곁(체비쇼프 1)에 적 가시가 선 적 있나(태어난 라운드), r100의 Ti(저장 `titanium`)와 모은 Ti(`titanium_collected`) 차이(팔 − 바탕). 바탕 반사실은 r_div 뒤 인형이라 B1의 이 장면은 '약함'(14절).

| 상대 | 맵 | 자리 | 광석 | r_div | 팔 H 첫 손실 라운드(원인) | 바탕 H 첫 손실 라운드(원인) | 바탕 손실 때 팔 H 삶 | 곁 가시 태어남 팔/바탕 | Ti r100 팔/바탕 | Ti 차 | 모은 Ti 차 | 다름 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Erebus | senja | A | (23, 1) | 34 | 56 (damage; spike shot by B) | 56 (damage; spike shot by B) | False | [47, 101]/[47] | 15/37 | -22 | 0 | 예 |
| Pantheon | senja | A | (23, 1) | 22 | None (-) | None (-) | - | []/[] | 163/227 | -64 | 0 | 예 |
| Cookie | senja | A | (23, 1) | 22 | 104 (damage; spike shot by B) | None (-) | - | [95]/[95] | 335/388 | -53 | -80 | 예 |
| Torsko | senja | A | (23, 1) | 22 | None (-) | None (-) | - | []/[] | 356/540 | -184 | -170 | 예 |
| EMPEROR | dovre | B | (29, 25) | 6 | 51 (damage; spike shot by A) | 51 (damage; spike shot by A) | False | [42]/[42] | 335/420 | -85 | 0 | 예 |
| Erebus | dovre | A | (5, 1) | 6 | 138 (damage; builder_attack by B) | None (-) | - | []/[] | 454/492 | -38 | -130 | 예 |
| Pantheon | dovre | A | (5, 1) | 6 | None (-) | None (-) | - | []/[] | 486/424 | 62 | 0 | 예 |
| Cookie | dovre | A | (5, 1) | 6 | None (-) | None (-) | - | []/[] | 553/457 | 96 | 0 | 예 |
| Torsko | dovre | A | (5, 1) | 6 | None (-) | None (-) | - | []/[] | 554/477 | 77 | -60 | 예 |

### 5.3 risk

그 광석의 줄 = 봇 로그 plan 이벤트의 컨베이어 일 칸(길). 놓은 칸 중 놓은 때부터 마지막 놓음 + 8라운드 안에 제거된 것의 원인을 그 라운드 이벤트로 가른다(가시 발사 대상 칸이 같으면 'spike'). 첫 이어짐 = 그 광석의 하베스터가 우리 코어까지 이어진 물리 경로가 처음 생긴 라운드(max(plan, 마지막 놓음) 이상; 하베스터가 없으면 None) — 첫 배달 라운드의 대리량이다(배달은 이어진 뒤 길이만큼 더 걸린다). 바탕의 plan은 `ship3d_log` 반사실 로그판에서 읽었다. 'r_fire<r_div'가 예인 줄만 같은 상태에서 계획한 짝이다(아니오는 바탕 판이 이미 달라져 참고용).

| 상대 | 맵 | r_fire | 광석 | r_fire<r_div | 줄 칸 팔 | 줄 칸 바탕 | 우회가 늘린 칸 | 참 사거리 칸 팔 | 참 사거리 칸 바탕 | 놓은 칸 팔/바탕 | 가시에 죽은 컨베이어 팔/바탕 | 첫 이어짐 팔/바탕 | 다름 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| EMPEROR | senja | 27 | (22, 8) | 아니오 | 21 | 16 | 5 | 0 | 3 | 0/0 | 0/0 | None/None | - |
| EMPEROR | fano | 57 | (8, 1) | 예 | 7 | 5 | 2 | 0 | 3 | 7/5 | 0/0 | 82/77 | 예 |
| EMPEROR | fano | 59 | (9, 6) | 예 | 11 | 6 | 5 | 5 | 0 | 0/0 | 0/0 | None/None | - |
| EMPEROR | fano | 78 | (1, 8) | 아니오 | 4 | 4 | 0 | 0 | 2 | 4/4 | 3/3 | 165/144 | 예 |
| EMPEROR | fano | 154 | (1, 8) | 아니오 | 7 | None | None | 0 | None | 7/None | 0/None | 172/None | 예 |
| EMPEROR | hallands | 232 | (17, 9) | 아니오 | 16 | 8 | 8 | 0 | 2 | 0/0 | 0/0 | None/None | - |
| EMPEROR | heimaey | 38 | (10, 2) | 예 | 7 | 6 | 1 | 0 | 1 | 7/6 | 0/0 | 79/78 | 예 |
| EMPEROR | heimaey | 81 | (6, 17) | 아니오 | 14 | 13 | 1 | 0 | 5 | 2/4 | 0/4 | None/None | 예 |
| Erebus | senja | 42 | (15, 5) | 아니오 | 16 | 3 | 13 | 0 | 2 | 10/0 | 7/0 | None/None | 예 |
| Erebus | senja | 145 | (3, 6) | 아니오 | 29 | 25 | 4 | 0 | 3 | 1/0 | 0/0 | None/None | 예 |
| Erebus | fano | 20 | (7, 7) | 아니오 | 5 | 5 | 0 | 3 | 4 | 0/0 | 0/0 | None/None | - |
| Erebus | fano | 63 | (8, 1) | 아니오 | 22 | 3 | 19 | 0 | 0 | 2/3 | 0/0 | 116/89 | 예 |
| Erebus | hallands | 71 | (5, 9) | 예 | 4 | 2 | 2 | 1 | 1 | 0/0 | 0/0 | None/None | - |
| Erebus | hallands | 87 | (5, 13) | 아니오 | 16 | 13 | 3 | 0 | 5 | 0/0 | 0/0 | None/None | - |
| Erebus | hallands | 93 | (14, 14) | 아니오 | 17 | 16 | 1 | 0 | 0 | 17/16 | 8/0 | None/None | 예 |
| Erebus | hallands | 98 | (5, 13) | 아니오 | 20 | 16 | 4 | 0 | 5 | 0/0 | 0/0 | None/None | - |
| Erebus | hallands | 182 | (14, 14) | 아니오 | 24 | None | None | 0 | None | 23/None | 11/None | None/None | 예 |
| Erebus | tjorn | 43 | (5, 0) | 아니오 | 17 | 16 | 1 | 0 | 3 | 10/6 | 3/0 | None/None | 예 |
| Erebus | heimaey | 24 | (12, 0) | 아니오 | 11 | 9 | 2 | 2 | 1 | 2/9 | 0/0 | 61/89 | 예 |
| Erebus | heimaey | 33 | (12, 0) | 아니오 | 11 | 13 | -2 | 0 | 0 | 9/7 | 0/0 | 61/89 | 예 |
| Erebus | heimaey | 34 | (10, 2) | 아니오 | 7 | 6 | 1 | 0 | 0 | 4/6 | 0/0 | 48/88 | 예 |
| Erebus | heimaey | 152 | (9, 2) | 아니오 | 13 | None | None | 1 | None | 3/None | 0/None | None/None | 예 |
| Pantheon | senja | 88 | (23, 1) | 예 | 40 | 12 | 28 | 0 | 4 | 0/0 | 0/0 | None/None | - |
| Pantheon | fano | 18 | (9, 6) | 예 | 6 | 6 | 0 | 0 | 2 | 0/0 | 0/0 | None/None | - |
| Pantheon | fano | 61 | (9, 6) | 예 | 8 | 8 | 0 | 0 | 3 | 0/0 | 0/0 | None/None | - |
| Pantheon | fano | 68 | (7, 7) | 예 | 13 | 7 | 6 | 2 | 3 | 13/7 | 0/0 | None/None | 예 |
| Pantheon | tjorn | 34 | (9, 16) | 예 | 8 | 6 | 2 | 2 | 4 | 6/5 | 0/1 | 148/61 | 예 |
| Pantheon | tjorn | 78 | (9, 15) | 아니오 | 6 | 6 | 0 | 0 | 0 | 6/0 | 0/0 | 115/None | 예 |
| Pantheon | heimaey | 99 | (0, 10) | 예 | 15 | 4 | 11 | 0 | 0 | 0/0 | 0/0 | None/None | - |
| Cookie | senja | 27 | (23, 10) | 아니오 | 13 | 9 | 4 | 1 | 1 | 1/0 | 0/0 | None/None | 예 |
| Cookie | fano | 44 | (11, 5) | 아니오 | 15 | 5 | 10 | 0 | 2 | 9/5 | 0/1 | None/None | 예 |
| Cookie | fano | 214 | (9, 8) | 아니오 | 4 | None | None | 1 | None | 0/None | 0/None | None/None | 예 |
| Cookie | fano | 318 | (7, 14) | 아니오 | 7 | None | None | 2 | None | 7/None | 2/None | None/None | 예 |
| Cookie | fano | 371 | (9, 6) | 아니오 | 9 | None | None | 1 | None | 6/None | 1/None | None/None | 예 |
| Cookie | fano | 386 | (9, 6) | 아니오 | 18 | None | None | 8 | None | 3/None | 2/None | None/None | 예 |
| Cookie | fano | 415 | (9, 6) | 아니오 | 13 | None | None | 6 | None | 5/None | 1/None | None/None | 예 |
| Cookie | fano | 431 | (9, 6) | 아니오 | 12 | None | None | 8 | None | 4/None | 4/None | None/None | 예 |
| Cookie | fano | 473 | (7, 7) | 아니오 | 19 | None | None | 12 | None | 4/None | 4/None | None/None | 예 |
| Cookie | fano | 487 | (7, 7) | 아니오 | 16 | None | None | 12 | None | 0/None | 0/None | None/None | 예 |
| Cookie | dovre | 191 | (17, 16) | 아니오 | 16 | 13 | 3 | 4 | 2 | 0/7 | 0/2 | None/None | 예 |
| Cookie | dovre | 312 | (19, 29) | 아니오 | 29 | None | None | 12 | None | 2/None | 2/None | None/None | 예 |
| Cookie | dovre | 315 | (17, 16) | 아니오 | 28 | None | None | 3 | None | 0/None | 0/None | None/None | 예 |
| Cookie | dovre | 340 | (17, 16) | 아니오 | 27 | None | None | 5 | None | 4/None | 2/None | None/None | 예 |
| Cookie | dovre | 468 | (17, 14) | 아니오 | 13 | None | None | 1 | None | 2/None | 1/None | None/None | 예 |
| Cookie | dovre | 476 | (17, 14) | 아니오 | 14 | None | None | 5 | None | 4/None | 3/None | None/None | 예 |
| Cookie | dovre | 601 | (19, 29) | 아니오 | 33 | None | None | 15 | None | 2/None | 2/None | None/None | 예 |
| Cookie | dovre | 622 | (19, 29) | 아니오 | 27 | None | None | 12 | None | 4/None | 1/None | None/None | 예 |
| Cookie | dovre | 767 | (13, 16) | 아니오 | 26 | None | None | 15 | None | 0/None | 0/None | None/None | 예 |
| Cookie | dovre | 780 | (13, 16) | 아니오 | 16 | None | None | 9 | None | 0/None | 0/None | None/None | 예 |
| Cookie | hallands | 135 | (25, 17) | 예 | 3 | 2 | 1 | 0 | 2 | 3/2 | 0/0 | 144/159 | 예 |
| Cookie | tjorn | 17 | (12, 16) | 예 | 25 | 4 | 21 | 0 | 4 | 1/3 | 0/1 | None/None | 예 |
| Cookie | tjorn | 17 | (8, 16) | 예 | 27 | 8 | 19 | 0 | 4 | 0/0 | 0/0 | None/None | - |
| Cookie | tjorn | 54 | (12, 16) | 아니오 | 31 | None | None | 0 | None | 17/None | 0/None | None/None | 예 |
| Cookie | tjorn | 72 | (12, 16) | 아니오 | 32 | None | None | 0 | None | 20/None | 0/None | None/None | 예 |
| Cookie | tjorn | 80 | (12, 16) | 아니오 | 31 | None | None | 0 | None | 21/None | 0/None | None/None | 예 |
| Cookie | tjorn | 132 | (12, 16) | 아니오 | 27 | None | None | 3 | None | 6/None | 0/None | None/None | 예 |
| Cookie | tjorn | 151 | (12, 16) | 아니오 | 29 | None | None | 3 | None | 6/None | 0/None | None/None | 예 |
| Cookie | tjorn | 164 | (12, 16) | 아니오 | 8 | None | None | 1 | None | 0/None | 0/None | None/None | 예 |
| Cookie | tjorn | 178 | (12, 15) | 아니오 | 5 | 3 | 2 | 0 | 0 | 0/0 | 0/0 | None/None | - |
| Cookie | heimaey | 35 | (13, 19) | 아니오 | 12 | 11 | 1 | 0 | 2 | 7/5 | 0/0 | 96/71 | 예 |
| Cookie | heimaey | 55 | (13, 19) | 아니오 | 11 | None | None | 0 | None | 2/None | 0/None | 96/None | 예 |
| Torsko | dovre | 130 | (16, 16) | 예 | 21 | 11 | 10 | 3 | 5 | 4/11 | 0/0 | None/None | 예 |
| Torsko | dovre | 518 | (15, 23) | 아니오 | 27 | None | None | 0 | None | 8/None | 0/None | None/None | 예 |
| Torsko | dovre | 563 | (15, 23) | 아니오 | 26 | None | None | 1 | None | 9/None | 1/None | None/None | 예 |
| Torsko | hallands | 141 | (15, 17) | 예 | 14 | 12 | 2 | 0 | 0 | 6/9 | 0/3 | None/None | 예 |
| Torsko | hallands | 154 | (21, 21) | 아니오 | 18 | 12 | 6 | 0 | 5 | 2/0 | 0/0 | None/None | 예 |
| Torsko | hallands | 162 | (9, 25) | 아니오 | 22 | 22 | 0 | 0 | 0 | 12/12 | 7/3 | None/None | 예 |
| Torsko | hallands | 182 | (15, 17) | 아니오 | 18 | None | None | 0 | None | 2/None | 0/None | None/None | 예 |
| Torsko | hallands | 293 | (15, 17) | 아니오 | 23 | None | None | 3 | None | 12/None | 10/None | None/None | 예 |
| Torsko | hallands | 489 | (16, 16) | 아니오 | 23 | None | None | 3 | None | 0/None | 0/None | None/None | 예 |
| Torsko | hallands | 523 | (16, 16) | 아니오 | 29 | None | None | 3 | None | 0/None | 0/None | None/None | 예 |
| Torsko | hallands | 651 | (15, 14) | 아니오 | 26 | None | None | 3 | None | 3/None | 2/None | None/None | 예 |
| Torsko | hallands | 710 | (25, 21) | 아니오 | 9 | None | None | 3 | None | 0/None | 0/None | None/None | 예 |
| Torsko | hallands | 770 | (17, 25) | 아니오 | 14 | None | None | 3 | None | 4/None | 3/None | None/None | 예 |
| Torsko | hallands | 797 | (17, 25) | 아니오 | 17 | None | None | 3 | None | 2/None | 1/None | None/None | 예 |
| Torsko | hallands | 822 | (17, 25) | 아니오 | 14 | None | None | 3 | None | 1/None | 1/None | None/None | 예 |
| Torsko | hallands | 867 | (25, 21) | 아니오 | 9 | None | None | 3 | None | 4/None | 3/None | None/None | 예 |
| Torsko | hallands | 893 | (17, 25) | 아니오 | 21 | None | None | 3 | None | 0/None | 0/None | None/None | 예 |
| Torsko | hallands | 906 | (9, 25) | 아니오 | 25 | None | None | 3 | None | 15/None | 3/None | None/None | 예 |
| Torsko | hallands | 916 | (17, 25) | 아니오 | 21 | None | None | 3 | None | 0/None | 0/None | None/None | 예 |
| Torsko | hallands | 923 | (17, 25) | 아니오 | 21 | None | None | 3 | None | 0/None | 0/None | None/None | 예 |
| Torsko | hallands | 930 | (17, 25) | 아니오 | 21 | None | None | 3 | None | 0/None | 0/None | None/None | 예 |
| Torsko | hallands | 941 | (17, 25) | 아니오 | 21 | None | None | 3 | None | 0/None | 0/None | None/None | 예 |
| Torsko | hallands | 944 | (17, 25) | 아니오 | 21 | None | None | 3 | None | 0/None | 0/None | None/None | 예 |
| Torsko | hallands | 957 | (9, 25) | 아니오 | 29 | None | None | 3 | None | 0/None | 0/None | None/None | 예 |
| Torsko | hallands | 959 | (9, 25) | 아니오 | 29 | None | None | 3 | None | 0/None | 0/None | None/None | 예 |
| Torsko | hallands | 962 | (9, 25) | 아니오 | 29 | None | None | 3 | None | 0/None | 0/None | None/None | 예 |
| Torsko | hallands | 965 | (9, 25) | 아니오 | 29 | None | None | 3 | None | 0/None | 0/None | None/None | 예 |
| Torsko | hallands | 968 | (9, 25) | 아니오 | 29 | None | None | 3 | None | 0/None | 0/None | None/None | 예 |
| Torsko | hallands | 971 | (9, 25) | 아니오 | 29 | None | None | 3 | None | 0/None | 0/None | None/None | 예 |

## 6. E. 그림

`frames/*.png`: 위 = 팔 서버 판(로컬 재현), 아래 = 반사실 바탕. 라운드 r_div, r_div+5, r_div+15(판이 짧으면 끝 라운드로 줄임). 그림을 뽑은 기준: D의 '다름' 열이 예인 판(hold는 '첫 켜짐' 줄만). 36장. 렌더는 `tools/replay/render.py`(자체 따로 둔 판 거름 적용, 복사하지 않고 이름 붙인 심볼릭 링크로 읽음).

| 그림 | 팔 | 상대 | 맵 | 자리 | r_div | 팔 라운드 | 바탕 라운드 |
|---|---|---|---|---|---|---|---|
| frames/hold_CookieSE_fano_g3.png | hold | Cookie | fano | A | 17 | [17, 22, 32] | [17, 22, 32] |
| frames/hold_CookieSE_hallands_g5.png | hold | Cookie | hallands | A | 179 | [179, 184, 194] | [179, 184, 194] |
| frames/hold_CookieSE_heimaey_g7.png | hold | Cookie | heimaey | A | 56 | [56, 61, 71] | [56, 61, 71] |
| frames/hold_CookieSE_senja_g1.png | hold | Cookie | senja | A | 73 | [73, 78, 88] | [73, 78, 88] |
| frames/hold_CookieSE_tjorn_g6.png | hold | Cookie | tjorn | A | 181 | [181, 186, 196] | [181, 186, 196] |
| frames/hold_EMPERORTung_fano_g3.png | hold | EMPEROR | fano | B | 14 | [14, 19, 29] | [14, 19, 29] |
| frames/hold_Erebus_fano_g3.png | hold | Erebus | fano | B | 23 | [23, 28, 38] | [23, 28, 38] |
| frames/hold_Erebus_tjorn_g6.png | hold | Erebus | tjorn | B | 33 | [33, 38, 48] | [33, 38, 48] |
| frames/hold_Pantheon_fano_g3.png | hold | Pantheon | fano | B | 19 | [19, 24, 34] | [19, 24, 34] |
| frames/hold_Pantheon_tjorn_g6.png | hold | Pantheon | tjorn | B | 42 | [42, 47, 57] | [42, 47, 57] |
| frames/ring_CookieSE_dovre_g4.png | ring | Cookie | dovre | A | 6 | [6, 11, 21] | [6, 11, 21] |
| frames/ring_CookieSE_senja_g1.png | ring | Cookie | senja | A | 22 | [22, 27, 37] | [22, 27, 37] |
| frames/ring_EMPERORTung_dovre_g4.png | ring | EMPEROR | dovre | B | 6 | [6, 11, 21] | [6, 11, 21] |
| frames/ring_Erebus_dovre_g4.png | ring | Erebus | dovre | A | 6 | [6, 11, 21] | [6, 11, 21] |
| frames/ring_Erebus_senja_g1.png | ring | Erebus | senja | A | 34 | [34, 39, 49] | [34, 39, 49] |
| frames/ring_Pantheon_dovre_g4.png | ring | Pantheon | dovre | A | 6 | [6, 11, 21] | [6, 11, 21] |
| frames/ring_Pantheon_senja_g1.png | ring | Pantheon | senja | A | 22 | [22, 27, 37] | [22, 27, 37] |
| frames/ring_Torsko_dovre_g4.png | ring | Torsko | dovre | A | 6 | [6, 11, 21] | [6, 11, 21] |
| frames/ring_Torsko_senja_g1.png | ring | Torsko | senja | A | 22 | [22, 27, 37] | [22, 27, 37] |
| frames/risk_CookieSE_dovre_g4.png | risk | Cookie | dovre | B | 191 | [191, 196, 206] | [191, 196, 206] |
| frames/risk_CookieSE_fano_g3.png | risk | Cookie | fano | B | 44 | [44, 49, 59] | [44, 49, 59] |
| frames/risk_CookieSE_hallands_g5.png | risk | Cookie | hallands | B | 138 | [138, 143, 153] | [138, 143, 153] |
| frames/risk_CookieSE_heimaey_g7.png | risk | Cookie | heimaey | B | 35 | [35, 40, 50] | [35, 40, 50] |
| frames/risk_CookieSE_senja_g1.png | risk | Cookie | senja | B | 27 | [27, 32, 42] | [27, 32, 42] |
| frames/risk_CookieSE_tjorn_g6.png | risk | Cookie | tjorn | B | 19 | [19, 24, 34] | [19, 24, 34] |
| frames/risk_EMPERORTung_fano_g3.png | risk | EMPEROR | fano | A | 61 | [61, 66, 76] | [61, 66, 76] |
| frames/risk_EMPERORTung_heimaey_g7.png | risk | EMPEROR | heimaey | A | 41 | [41, 46, 56] | [41, 46, 56] |
| frames/risk_Erebus_fano_g3.png | risk | Erebus | fano | A | 20 | [20, 25, 35] | [20, 25, 35] |
| frames/risk_Erebus_hallands_g5.png | risk | Erebus | hallands | A | 87 | [87, 92, 102] | [87, 92, 102] |
| frames/risk_Erebus_heimaey_g7.png | risk | Erebus | heimaey | A | 24 | [24, 29, 39] | [24, 29, 39] |
| frames/risk_Erebus_senja_g1.png | risk | Erebus | senja | A | 42 | [42, 47, 57] | [42, 47, 57] |
| frames/risk_Erebus_tjorn_g6.png | risk | Erebus | tjorn | A | 43 | [43, 48, 58] | [43, 48, 58] |
| frames/risk_Pantheon_fano_g3.png | risk | Pantheon | fano | A | 85 | [85, 90, 100] | [85, 90, 100] |
| frames/risk_Pantheon_tjorn_g6.png | risk | Pantheon | tjorn | A | 35 | [35, 40, 50] | [35, 40, 50] |
| frames/risk_Torsko_dovre_g4.png | risk | Torsko | dovre | B | 138 | [138, 143, 153] | [138, 143, 153] |
| frames/risk_Torsko_hallands_g5.png | risk | Torsko | hallands | B | 153 | [153, 158, 168] | [153, 158, 168] |

## 7. 이상한 점과 모르는 점 (확인된 사실과 모형의 한계, 읽는 법은 메인 세션)

1. **우리 첫 갈림이 store 쓰기뿐인 판이 9개**(2절 표). 상대 store는 같고 우리 슬롯 12 또는 13만 다르다. 수 묶음(`build_script`)에는 store가 없어 '첫 갈림 수'가 비었다. r_div는 그 라운드(켜짐 뒤 0~6라운드)이다.
2. **r_div − r_fire가 큰 판**: risk Pantheon fano(18 → 85), ring Erebus senja(17 → 34), risk Erebus hallands(71 → 87), 그 밖 8–12라운드 몇 개. 첫 켜짐 뒤 한참 동안 상태가 바탕과 같았다는 뜻이다(R5 '켜짐, 수 안 바뀜' 후보: r_div 전 켜짐 수 열).
3. **hold 켜짐 43번 가운데 `released:hold covered` 10번**: 같은 H를 다른 빌더가 이미 쥐고 있어 1라운드 만에 놓음. 그래서 H 장면(같은 H에서 40라운드 안의 앞 켜짐이 없는 첫 켜짐) 29개와 켜짐 43번이 다르다. D 표의 '첫 켜짐' 열로 거를 수 있다.
4. **빌더가 서는 칸으로 가지 못한 켜짐**(③ no 9번): 봇 로그에 `go arrived at (9,4) cheb=7` 같은 줄이 있고 그 뒤 18라운드 동안 같은 칸에서 수가 없는 판이 있다(Torsko fano r48 빌더 b0@1: take 뒤 한 걸음 걷고 (9,4)에서 서는 칸에 닿지 못한 채 멈춤, 봇 로그 take 뒤 해제 없음). ④ 실패는 이 한 켜짐뿐이다. 이유는 파고들지 않았다(로그 줄만 확인).
5. **hold의 줄 이어짐(R3 (나))**: 정의는 3.1. 첫 켜짐 29개 가운데 켜질 때 이미 안 이어졌거나 짓는 중 19, 이어졌다가 끊김 7, 내내 이어짐 3. '켜질 때 안 이어짐'에는 하베스터가 먼저 서고 줄은 나중에 놓이는 순서(claim_first 등)로 짓는 중인 줄이 들어 있다(구분하지 않음).
6. **ring ①**: 5번 켜짐이 팀의 첫 티타늄 plan 광석도, 첫 티타늄 하베스터 칸도 아니다(모두 senja 광석 (23,1)): 이 판들의 첫 티타늄 plan은 (22,1)(r2). `ring_first`는 빌더마다 '그 빌더가 처음 plan할 때 판(board)의 첫 티타늄 광석'으로 읽고 판의 순서는 코어가 정한다(`dec_claim.py` ring_step, `core_unit.write_all`). 오프라인으로 board를 못 맞춰서 이 켜짐이 잘못 켜짐인지는 판단하지 않았다. 다시 켜짐 5번은 Torsko dovre 4번(r271, 538, 813, 964)과 Cookie senja 1번(r65). Torsko dovre 다시 켜짐의 그 광석 하베스터는 처음 하베스터가 r5에 서고 판 끝까지 살아 있었다(죽음 None): 다시 켜짐의 계획은 서 있는 하베스터에 대한 것(`harvester_on_O` 등은 `meas/*.json`의 `harvester_life_on_O`).
7. **ring ③**: 위 기준(창 끝에 계획 칸이 건물 없이 남음, 빌더 생존·무피격)으로 5번 실패다. 장벽만 센 엄격판으로는 8번이 모자란다(우리 컨베이어나 적 가시가 선 칸 포함). 표의 '못 놓은 칸의 주인'을 보면 EMPEROR dovre는 계획 칸에 적 가시가 섰다. 다시 켜짐은 k = 1 또는 0(이미 서 있는 하베스터 둘레).
8. **risk 독립 셈**: 우회 길의 칸 가운데 참 사거리에 든 칸이 있는 켜짐이 53/90이다. 봇 로그의 '사거리 칸 수 h2'는 봇이 아는 가시 기준이고 내 셈은 그때 있던 참 가시 기준이라 모르는 가시만큼 다르다(참 값 ≥ 봇 값을 기대했지만 2번은 거꾸로다: Cookie tjorn r164 봇 5 대 참 1, Pantheon tjorn r78 봇 3 대 참 0. 봇이 기억한 가시가 이미 사라졌거나 정의가 다른 것으로 보이며 파고들지 않았다). 켜진 판 수 21은 6.1의 95% 점 17을 넘었지만 켜짐 조건 ①②③은 코드가 거는 것이라 위 표에서 모두 참이었다(잘못 켜짐 0).
9. **모형의 한계(전부 확인 불가의 표시)**: (가) '아는 가시'는 시야 근사(코어 보고, 빌더 기억 공유 없음). (나) 줄 이어짐은 리플레이의 물리 경로로 센 것이라 봇 `world_home`의 CUT/PRESSED와 같다고 못 한다. (다) risk의 '첫 이어짐'은 첫 배달이 아니다(이어진 뒤 길이만큼 지나야 배달). (라) risk D에서 바탕의 plan은 `cflog.py`의 로그로 읽었고 같은 빌더·광석의 plan이 r_fire 이후 처음 나온 것을 썼다(r_fire ≥ r_div인 줄은 반사실의 상태가 이미 달라 참고용). (마) hold D의 Ti는 우리 빌더 모두의 그 H 고침 수(치유 1회 1 Ti, 문서 doc:1028 아래의 규칙)이고 팔의 끝 라운드까지다. (바) 반사실 바탕은 r_div 뒤 인형이므로 승패·Ti에는 쓰지 않는다(14절).
10. **C의 상한**: hold는 '빌더가 바쁜가'(`b.ld`), 해제 뒤 4라운드 대기, 빌더 개별 기억을 모형에 넣지 않았고 ring은 `skip`의 내부 이유(전부 덮기·서는 칸·끊김·가격)를 나누지 않았으며 risk는 우회 존재 여부를 오프라인으로 풀지 않았다. 빠짐 수는 후보의 상한이다.

## 8. 재현 명령

```
python3 -I experiments/2026-11-25-arg8-cf/cf.py --jobs 4            # A: cf/*.json, cf_log.txt (두 판은 먼저 시험으로 돌림)
python3 -I experiments/2026-11-25-arg8-cf/armlog.py                 # 팔 로그판 44, armlog_log.txt
python3 -I experiments/2026-11-25-arg8-cf/armlog.py --all           # 나머지 61판(+ ring 35판 재실행: ringdiag), armlog_all_log.txt, armlog_ring2_log.txt
python3 -I experiments/2026-11-25-arg8-cf/cflog.py                  # 반사실 로그판 44, cflog_log.txt
python3 -I experiments/2026-11-25-arg8-cf/storediff.py              # storediff.json
python3 -I experiments/2026-11-25-arg8-cf/measure.py                # B, D: meas/*.json, measure_log.txt
python3 -I experiments/2026-11-25-arg8-cf/scan.py                   # C: scan/*.json, scan_log.txt
python3 -I experiments/2026-11-25-arg8-cf/frames.py                 # E: frames/*.png, frames_index.json, frames_log.txt
python3 -I experiments/2026-11-25-arg8-cf/report.py                 # 이 README
```

진단 복사본의 위치(레포 밖): `$SCRATCH/up15/ship3d_{log,hold_log,ring_log,risk_log}`. 올린 폴더 `ship3d`, `ship3d_hold`, `ship3d_ring`, `ship3d_risk`와 `main.py`(한 줄)와 ring의 `dec_claim.py` 로그 3줄(+ risk의 `lim` 로그 1줄)만 다르다.
