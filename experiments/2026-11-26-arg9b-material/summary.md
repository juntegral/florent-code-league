# arg9b 서버 판 사실 (1단계 기계 일, 판정 없음)

근거 규칙: `docs/selection-argument-9.md` §16, §16.2, §16.3(이 절이 앞선 절을 이김). 아래는 세고 읽은 것과 규칙이 정한 분류 칸뿐이다. 적중·빗나감·넣음은 적지 않았다. 판은 서버 리플레이(참값), 재현은 올린 폴더 그대로다.

## 0. 같음 (올린 폴더 로컬 재현 = 서버 판)

| 팔 | 판 | 올린 폴더 = 서버 | 진단 복사본 = 서버 | 판 결과(승자) 다른 판 | 우리 쪽 유닛 턴 최대 µs (올린 폴더, 로컬) |
|---|---|---|---|---|---|
| ring | 35 | 35 | 35 | 0 | 2855 |
| fold | 35 | 35 | 35 | 0 | 3423 |
| relay | 35 | 35 | 35 | 0 | 2802 |

## 1. 반사실 바탕: 필드 단위 r_div (§16.2 무시 목록만 무시)

| 팔 | 판 | r_div 없음(끝까지 같음) | r_div 있음 | 첫 갈림 종류: store만 | ents/team 포함 | 무시 전(raw)이 r_div보다 이른 판 | react 실행 오류 |
|---|---|---|---|---|---|---|---|
| ring | 35 | 30 | 5 | 0 | 5 | 5 | 0 |
| fold | 35 | 22 | 13 | 13 | 0 | 13 | 0 |
| relay | 35 | 14 | 21 | 18 | 3 | 18 | 0 |

## 2. RELAY20 (창 25)

### 2.1 켜짐

- 판 35. act가 있는 판 10, 붙듦이 있는 판 21, 붙듦만 있는 판 12, 움직인 판(act 또는 붙듦) 22. 서버 판 35에서 act 판 예측 9 안팎, 붙듦 판 17 안팎, act 5 아래면 켜짐 빠짐을 먼저 본다(§16.2).
- act 25번(서로 다른 (판, H) 15), 붙듦 85번(서로 다른 (판, H) 47). 결정 기록 점 교차 확인: DL `line relay` 25 (R3S act 25), DL `line relay_hold` 85 (R3S reopen-held 85).
- r_fire(첫 붙듦과 첫 act 가운데 이른 쪽) 50 (19-435, n=22). r_div − r_fire 2 (0-9, n=21).
- 붙듦이 끝난 까닭(R3S): {'reopen-sent/hgone': 29, 'reopen-sent/occ': 20, 'reopen-sent/cap': 16, 'reopen-drop/deliv': 6, 'reopen-drop/cap': 6, 'reopen-sent/nof1': 3, 'reopen-drop/hgone': 2, 'reopen-drop/nof1': 1, 'reopen-drop/alldone': 1, 'reopen-sent/spike': 1}

| 상대 | 판 | act 판 | 붙듦 판 | 붙듦만 판 | 움직인 판 | act | 붙듦 | (판,H) 붙듦 |
|---|---|---|---|---|---|---|---|---|
| Cookie SE | 7 | 1 | 5 | 4 | 5 | 3 | 26 | 15 |
| EMPEROR Tung | 7 | 2 | 4 | 3 | 5 | 4 | 16 | 7 |
| Erebus | 7 | 1 | 4 | 3 | 4 | 2 | 14 | 8 |
| Pantheon | 7 | 2 | 4 | 2 | 4 | 3 | 5 | 4 |
| Torsko | 7 | 4 | 4 | 0 | 4 | 13 | 24 | 13 |
| 합 | 35 | 10 | 21 | 12 | 22 | 25 | 85 | 47 |

판마다 (act, 붙듦, r_fire, r_div, 반사실 종류):

| 상대 | 맵 | 자리 | act | 붙듦 | (판,H) 붙듦 | 첫 붙듦 r | 첫 act r | r_fire | r_div (종류) | 반사실 |
|---|---|---|---|---|---|---|---|---|---|---|
| Cookie SE | senja | A | 0 | 5 | 4 | 27 | None | 27 | 32 (['store']) | react from r_div-1 |
| Cookie SE | oresund | A | 0 | 0 | 0 | None | None | None | None (None) | same_game (masked r_di |
| Cookie SE | fano | A | 3 | 11 | 4 | 23 | 36 | 23 | 29 (['store']) | react from r_div-1 |
| Cookie SE | dovre | A | 0 | 1 | 1 | 60 | None | 60 | 61 (['store']) | react from r_div-1 |
| Cookie SE | hallands | A | 0 | 7 | 5 | 64 | None | 64 | 73 (['store']) | react from r_div-1 |
| Cookie SE | tjorn | A | 0 | 2 | 1 | 23 | None | 23 | 25 (['store']) | react from r_div-1 |
| Cookie SE | heimaey | A | 0 | 0 | 0 | None | None | None | None (None) | same_game (masked r_di |
| EMPEROR Tung | senja | A | 0 | 1 | 1 | 33 | None | 33 | 37 (['store']) | react from r_div-1 |
| EMPEROR Tung | oresund | A | 0 | 0 | 0 | None | None | None | None (None) | same_game (masked r_di |
| EMPEROR Tung | fano | A | 3 | 11 | 3 | 19 | 32 | 19 | 20 (['store']) | react from r_div-1 |
| EMPEROR Tung | dovre | A | 0 | 1 | 1 | 79 | None | 79 | 83 (['store']) | react from r_div-1 |
| EMPEROR Tung | hallands | A | 1 | 0 | 0 | None | 155 | 155 | 155 (['ents']) | react from r_div-1 |
| EMPEROR Tung | tjorn | A | 0 | 0 | 0 | None | None | None | None (None) | same_game (masked r_di |
| EMPEROR Tung | heimaey | A | 0 | 3 | 2 | 24 | None | 24 | 28 (['store']) | react from r_div-1 |
| Erebus | senja | B | 0 | 4 | 2 | 37 | None | 37 | 38 (['store']) | react from r_div-1 |
| Erebus | oresund | B | 0 | 0 | 0 | None | None | None | None (None) | same_game (masked r_di |
| Erebus | fano | B | 2 | 5 | 2 | 31 | 85 | 31 | 34 (['store']) | react from r_div-1 |
| Erebus | dovre | B | 0 | 0 | 0 | None | None | None | None (None) | same_game (masked r_di |
| Erebus | hallands | B | 0 | 4 | 3 | 51 | None | 51 | 59 (['store']) | react from r_div-1 |
| Erebus | tjorn | B | 0 | 1 | 1 | 81 | None | 81 | 82 (['store']) | react from r_div-1 |
| Erebus | heimaey | B | 0 | 0 | 0 | None | None | None | None (None) | same_game (masked r_di |
| Pantheon | senja | A | 0 | 1 | 1 | 37 | None | 37 | 38 (['store']) | react from r_div-1 |
| Pantheon | oresund | A | 0 | 0 | 0 | None | None | None | None (None) | same_game (masked r_di |
| Pantheon | fano | A | 0 | 0 | 0 | None | None | None | None (None) | same_game (masked r_di |
| Pantheon | dovre | A | 0 | 0 | 0 | None | None | None | None (None) | same_game (masked r_di |
| Pantheon | hallands | A | 1 | 1 | 1 | 53 | 66 | 53 | 55 (['store']) | react from r_div-1 |
| Pantheon | tjorn | A | 0 | 2 | 1 | 34 | None | 34 | None (None) | same_game (masked r_di |
| Pantheon | heimaey | A | 2 | 1 | 1 | 29 | 40 | 29 | 31 (['store']) | react from r_div-1 |
| Torsko | senja | B | 1 | 6 | 6 | 435 | 491 | 435 | 440 (['store']) | react from r_div-1 |
| Torsko | oresund | B | 0 | 0 | 0 | None | None | None | None (None) | same_game (masked r_di |
| Torsko | fano | B | 8 | 15 | 5 | 50 | 75 | 50 | 53 (['store']) | react from r_div-1 |
| Torsko | dovre | B | 1 | 2 | 1 | 197 | 143 | 143 | 143 (['ents', 'team']) | react from r_div-1 |
| Torsko | hallands | B | 0 | 0 | 0 | None | None | None | None (None) | same_game (masked r_di |
| Torsko | tjorn | B | 0 | 0 | 0 | None | None | None | None (None) | same_game (masked r_di |
| Torsko | heimaey | B | 3 | 1 | 1 | 89 | 75 | 75 | 75 (['ents', 'team']) | react from r_div-1 |

### 2.2 판마다 첫 act만 (F4) 결과와 까닭 갈래

분류 칸: `code`(§16.3 3의 까닭 이름), `분류`(적중 후보 / 구분 안 됨 / 설명된 빗나감 / 설명되지 않은 빗나감). 분류는 기계가 규칙 목록으로 붙인 표시이고 판단이 아니다.

| 상대 | 맵 | 자리 | r_fire | 첫 act r0 | H | W | 끝(why/note) | code | r_c | 4유지 | 반사실 r_c+4 (H삶/이어짐) | 분류 | 같은 라운드 동시 act | 지은 칸/Ti/act 라운드 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Cookie SE | fano | A | 23 | 36 | (4, 10) | 12 | done/- | reconnected_stays | 40 | True | True/False | 적중 후보 (반사실: H 산 채 끊김) | 1 | 2/12/5 |
| EMPEROR Tung | fano | A | 19 | 32 | (4, 10) | 12 | done/- | reconnected_stays | 37 | True | True/True | 구분 안 됨 (반사실도 r_c+4에 이어짐) | 1 | 3/18/6 |
| EMPEROR Tung | hallands | A | 155 | 155 | (5, 13) | 13 | done/deliv | reconnected_stays | 159 | True | True/False | 적중 후보 (반사실: H 산 채 끊김) | 0 | 1/8/5 |
| Erebus | fano | B | 31 | 85 | (9, 8) | 16 | done/- | outside_missing | None | False | - | 설명된 빗나감 | 0 | 1/7/8 |
| Pantheon | hallands | A | 53 | 66 | (9, 5) | 13 | interrupted/ld | interrupted | None | False | - | 설명된 빗나감 | 0 | 0/0/1 |
| Pantheon | heimaey | A | 29 | 40 | (0, 10) | 16 | spike/tile | spike_new | None | False | - | 설명된 빗나감 | 0 | 0/0/1 |
| Torsko | senja | B | 435 | 491 | (14, 20) | 24 | interrupted/ld | interrupted | None | False | - | 설명된 빗나감 | 0 | 0/0/2 |
| Torsko | fano | B | 50 | 75 | (8, 8) | 12 | interrupted/ld | interrupted | None | False | - | 설명된 빗나감 | 0 | 1/6/2 |
| Torsko | dovre | B | 143 | 143 | (19, 19) | 17 | interrupted/ld | interrupted | None | False | - | 설명된 빗나감 | 0 | 5/40/13 |
| Torsko | heimaey | B | 75 | 75 | (23, 1) | 13 | interrupted/ld | reconnected_stays | 82 | True | True/False | 적중 후보 (반사실: H 산 채 끊김) | 1 | 1/8/5 |

- 첫 act가 있는 판 10: {'적중 후보 (반사실: H 산 채 끊김)': 3, '설명된 빗나감': 6, '구분 안 됨 (반사실도 r_c+4에 이어짐)': 1}
- code별: {'reconnected_stays': 4, 'interrupted': 4, 'outside_missing': 1, 'spike_new': 1}
- 상대별 (분류): 
  - Cookie SE: {'적중 후보 (반사실: H 산 채 끊김)': 1}
  - EMPEROR Tung: {'구분 안 됨 (반사실도 r_c+4에 이어짐)': 1, '적중 후보 (반사실: H 산 채 끊김)': 1}
  - Erebus: {'설명된 빗나감': 1}
  - Pantheon: {'설명된 빗나감': 2}
  - Torsko: {'설명된 빗나감': 3, '적중 후보 (반사실: H 산 채 끊김)': 1}
- 적중 후보(반사실 끊김)가 있는 서로 다른 상대: ['Cookie SE', 'EMPEROR Tung', 'Torsko']
- 설명되지 않은 빗나감 판: []
- 같은 H에 두 빌더가 같은 라운드에 시작한 판(동시 시작): [('Cookie SE', 'fano', [[50742972, [4, 10], 'reconnected_stays', 40], [453989449, [4, 10], 'reconnected_stays', 40]]), ('Torsko', 'heimaey', [[225013668, [23, 1], 'reconnected_stays', 82], [344725758, [22, 2], 'reconnected_stays', 82]]), ('EMPEROR Tung', 'fano', [[380108925, [4, 10], 'reconnected_stays', 37], [756259174, [4, 10], 'reconnected_stays', 37]])]
- 첫 act가 끊김/빗나감인데 같은 H가 W 안에 이어진 판(다른 act의 몫일 수 있음, 사실만): [('Torsko', 'heimaey', 'interrupted', 1, 82)]

### 2.3 모든 act (참고, 판마다 첫 act 아닌 것 포함)

| 상대 | 맵 | 빌더 | r0 | H | W | k | 끝 why/note | code | r_c | 4유지 | 동시 같은 H act | 지음 | Ti | 라운드 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Cookie SE | fano | 42972 | 36 | (4, 10) | 12 | 3 | done/- | reconnected_stays | 40 | True | 1 | 2 | 12 | 5 |
| Cookie SE | fano | 89449 | 36 | (4, 10) | 14 | 3 | done/- | reconnected_stays | 40 | True | 1 | 1 | 6 | 5 |
| Cookie SE | fano | 66933 | 80 | (4, 10) | 11 | 3 | done/deliv | reconnected_stays | 83 | True | 0 | 3 | 21 | 4 |
| EMPEROR Tung | fano | 08925 | 32 | (4, 10) | 12 | 3 | done/- | reconnected_stays | 37 | True | 1 | 3 | 18 | 6 |
| EMPEROR Tung | fano | 59174 | 32 | (4, 10) | 16 | 3 | done/- | reconnected_stays | 37 | True | 1 | 0 | 0 | 5 |
| EMPEROR Tung | fano | 62780 | 111 | (8, 1) | 23 | 4 | other-dir/6,1 | already_connected_at_start(other-dir) | None | False | 0 | 0 | 0 | 9 |
| EMPEROR Tung | hallands | 90647 | 155 | (5, 13) | 13 | 1 | done/deliv | reconnected_stays | 159 | True | 0 | 1 | 8 | 5 |
| Erebus | fano | 58940 | 85 | (9, 8) | 16 | 1 | done/- | outside_missing | None | False | 1 | 1 | 7 | 8 |
| Erebus | fano | 76372 | 93 | (9, 8) | 16 | 1 | done/deliv | outside_missing | None | False | 1 | 0 | 0 | 3 |
| Pantheon | hallands | 13056 | 66 | (9, 5) | 13 | 3 | interrupted/ld | interrupted | None | False | 0 | 0 | 0 | 1 |
| Pantheon | heimaey | 13726 | 40 | (0, 10) | 16 | 3 | spike/tile | spike_new | None | False | 0 | 0 | 0 | 1 |
| Pantheon | heimaey | 13711 | 67 | (0, 10) | 14 | 1 | done/- | outside_missing | None | False | 0 | 1 | 7 | 6 |
| Torsko | senja | 55233 | 491 | (14, 20) | 24 | 3 | interrupted/ld | interrupted | None | False | 0 | 0 | 0 | 2 |
| Torsko | fano | 23809 | 75 | (8, 8) | 12 | 4 | interrupted/ld | interrupted | None | False | 0 | 1 | 6 | 2 |
| Torsko | fano | 79104 | 76 | (11, 5) | 11 | 3 | done/- | reconnected_stays | 80 | True | 1 | 3 | 18 | 5 |
| Torsko | fano | 23809 | 79 | (11, 5) | 13 | 1 | done/- | reconnected_stays | 80 | True | 1 | 0 | 0 | 2 |
| Torsko | fano | 23809 | 81 | (9, 8) | 12 | 2 | spike/h | spike_new | None | False | 0 | 0 | 0 | 2 |
| Torsko | fano | 79104 | 81 | (8, 8) | 15 | 3 | interrupted/ld | interrupted | None | False | 0 | 0 | 0 | 3 |
| Torsko | fano | 23809 | 83 | (7, 14) | 11 | 1 | done/deliv | reconnected_stays | 83 | True | 0 | 0 | 0 | 1 |
| Torsko | fano | 79104 | 120 | (7, 14) | 15 | 3 | done/- | reconnected_stays | 124 | True | 1 | 0 | 0 | 5 |
| Torsko | fano | 55353 | 120 | (7, 14) | 11 | 3 | done/- | reconnected_stays | 124 | True | 1 | 3 | 24 | 5 |
| Torsko | dovre | 54634 | 143 | (19, 19) | 17 | 7 | interrupted/ld | interrupted | None | False | 0 | 5 | 40 | 13 |
| Torsko | heimaey | 13668 | 75 | (23, 1) | 13 | 3 | interrupted/ld | reconnected_stays | 82 | True | 0 | 1 | 8 | 5 |
| Torsko | heimaey | 25758 | 75 | (22, 2) | 15 | 3 | interrupted/defend | reconnected_stays | 82 | True | 0 | 2 | 16 | 8 |
| Torsko | heimaey | 13668 | 98 | (22, 2) | 11 | 3 | done/- | reconnected_stays | 102 | True | 0 | 3 | 27 | 5 |

### 2.4 잘못 켜짐 검사 (짓는 순간, 붙드는 순간)

- 짓기 30번(모든 act): H 죽음·산 가시(칸 또는 H 곁, 스냅숏 r−1)·점유 가운데 하나라도 선 짓기 0. 스냅숏 r에서만 새로 생긴 가시(칸·H 곁 가시가 r−1에는 없음) 짓기 0. 목록: []
- 붙듦 85번 가운데 H가 이미 죽은 것(스냅숏 r−1) 8: 시야 안(빌더 r² 20) 잘못 켜짐 0, 시야 밖 앎 갈래 8. (판, H) 단위: 시야 안 0, 앎 갈래 6.

| 상대 | 맵 | 붙듦 r | H | 빌더 위치 | H 마지막 산 라운드 | 시야 안 | 갈래 |
|---|---|---|---|---|---|---|---|
| Cookie SE | fano | 31 | (6, 7) | (0, 7) | 25 | False | knowledge_branch_out_of_vision |
| Cookie SE | hallands | 212 | (5, 13) | (8, 7) | 156 | False | knowledge_branch_out_of_vision |
| Cookie SE | hallands | 217 | (9, 9) | (4, 12) | 148 | False | knowledge_branch_out_of_vision |
| Cookie SE | hallands | 230 | (9, 9) | (5, 0) | 148 | False | knowledge_branch_out_of_vision |
| Cookie SE | hallands | 230 | (5, 13) | (5, 0) | 156 | False | knowledge_branch_out_of_vision |
| Cookie SE | hallands | 230 | (5, 9) | (5, 0) | 133 | False | knowledge_branch_out_of_vision |
| EMPEROR Tung | fano | 55 | (8, 1) | (7, 7) | 53 | False | knowledge_branch_out_of_vision |
| EMPEROR Tung | fano | 98 | (1, 8) | (7, 8) | 66 | False | knowledge_branch_out_of_vision |
- 붙듦이 있는 판의 상대: ['Cookie SE', 'EMPEROR Tung', 'Erebus', 'Pantheon', 'Torsko']

### 2.5 붙듦 빗나감 (§16.3 4: 반사실 바탕이 붙든 라운드 뒤 40라운드 안의 r_b에 H를 다시 잇고, 팔은 r_b+4에 끊긴 채)

- 붙듦 중 반사실이 40라운드 안에 H를 이은 것 19. 그 가운데 팔이 r_b+4에 이어져 있지 않음(문자 그대로) 12, H가 산 채 끊김 7. (판, H) 단위: 8 / 5.
- 한계: 반사실이 "붙든 라운드에 reopen을 보냈는지"는 저장 칸 낱말로만 볼 수 있다(칸에 옛 낱말이 남음). `base_word`가 그것이다.

| 상대 | 맵 | 붙듦 r | H | 끝 | 반사실 r_b | 팔 r_b+4 이어짐/H삶 | 팔이 40 안에 이음 | 반사실 낱말 | 팔 낱말 | H죽음@붙듦 |
|---|---|---|---|---|---|---|---|---|---|---|
| Cookie SE | hallands | 64 | (13, 5) | reopen-sent/hgone@68 | 98 | False/False | None | None | None | False |
| Cookie SE | hallands | 64 | (9, 5) | reopen-sent/cap@80 | 90 | False/True | 95 | None | None | False |
| Cookie SE | hallands | 212 | (5, 13) | reopen-sent/occ@219 | 213 | False/False | None | None | None | True |
| Cookie SE | hallands | 230 | (5, 13) | reopen-sent/nof1@233 | 231 | False/False | None | None | None | True |
| Cookie SE | senja | 32 | (15, 5) | reopen-sent/occ@34 | 45 | False/True | 55 | None | None | False |
| Cookie SE | senja | 32 | (14, 5) | reopen-sent/occ@33 | 47 | False/True | 60 | 34 | 34 | False |
| Cookie SE | senja | 32 | (15, 5) | reopen-sent/occ@33 | 45 | False/True | 55 | None | None | False |
| EMPEROR Tung | fano | 39 | (8, 1) | reopen-sent/cap@54 | 77 | False/False | None | 39 | 39 | False |
| EMPEROR Tung | fano | 55 | (8, 1) | reopen-drop/hgone@58 | 77 | False/False | 92 | None | 57 | True |
| Torsko | fano | 50 | (8, 8) | reopen-sent/cap@65 | 89 | False/True | None | 52 | 52 | False |
| Torsko | fano | 50 | (8, 8) | reopen-sent/cap@64 | 89 | False/True | None | 52 | 52 | False |
| Torsko | fano | 142 | (11, 5) | reopen-drop/cap@156 | 143 | False/True | None | None | 144 | False |

### 2.6 비용 (§16.3 5): 적중 후보마다

지평 = min(반사실이 다시 이음, H 죽음, r_div + 40, 판 끝). 다시 이은 배달 = 지평 안 연속 유지 라운드 × 2.5. 비용 = 쓴 Ti + 그 빌더의 act 라운드 × 2.5(그 빌더의 일 지연의 위 끝으로 읽음, 해석).

| 상대 | 맵 | r_c | 지평 | 지평 구성(cf이음/H죽음/r_div+40/끝) | 유지(연속) | 유지(합) | 배달 Ti | 쓴 Ti | act 라운드 | 비용 Ti | 비용 > 배달 | 분류 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Cookie SE | fano | 40 | 69 | 84/182/69/195 | 30 | 30 | 75.0 | 12 | 5 | 24.5 | False | 적중 후보 (반사실: H 산 채 끊김) |
| EMPEROR Tung | fano | 37 | 41 | 41/85/60/999 | 5 | 5 | 12.5 | 18 | 6 | 33.0 | True | 구분 안 됨 (반사실도 r_c+4에 이어짐) |
| EMPEROR Tung | hallands | 159 | 175 | None/175/195/999 | 12 | 12 | 30.0 | 8 | 5 | 20.5 | False | 적중 후보 (반사실: H 산 채 끊김) |
| Torsko | heimaey | 82 | 115 | None/166/115/224 | 6 | 20 | 15.0 | 8 | 5 | 20.5 | True | 적중 후보 (반사실: H 산 채 끊김) |

- 적중 후보(반사실 끊김) 3, 그 가운데 비용 > 배달 1.

### 2.7 상대의 답 (r_div 뒤 40라운드, 장면 근처; 사실만)

창 = (r_div, r_div+40]. `같은 줄` = 새 적 가시가 H 또는 옛 줄 칸의 체비쇼프 1, `다른 곳` = 그 밖 H에서 체비쇼프 6 안, `적 빌더` = 적 빌더가 H 체비쇼프 5 안에 선 라운드 수. cf = 반사실 바탕 판(상대는 react).

| 상대 | 맵 | 장면 | 팔: 같은 줄 / 다른 곳 / 적 빌더 라운드 | cf: 같은 줄 / 다른 곳 / 적 빌더 라운드 |
|---|---|---|---|---|
| Cookie SE | fano | 첫 act H (4, 10) (r_div 29) | 0 / 1 / 40 | 0 / 1 / 40 |
| EMPEROR Tung | fano | 첫 act H (4, 10) (r_div 20) | 0 / 1 / 20 | 0 / 1 / 20 |
| EMPEROR Tung | hallands | 첫 act H (5, 13) (r_div 155) | 3 / 0 / 34 | 3 / 0 / 34 |
| Erebus | fano | 첫 act H (9, 8) (r_div 34) | 1 / 0 / 40 | 1 / 0 / 40 |
| Pantheon | hallands | 첫 act H (9, 5) (r_div 55) | 2 / 0 / 25 | 1 / 1 / 24 |
| Pantheon | heimaey | 첫 act H (0, 10) (r_div 31) | 1 / 0 / 17 | 1 / 0 / 17 |
| Torsko | senja | 첫 act H (14, 20) (r_div 440) | 0 / 0 / 40 | 0 / 0 / 40 |
| Torsko | fano | 첫 act H (8, 8) (r_div 53) | 1 / 3 / 40 | 1 / 3 / 40 |
| Torsko | dovre | 첫 act H (19, 19) (r_div 143) | 3 / 1 / 14 | 3 / 1 / 14 |
| Torsko | heimaey | 첫 act H (23, 1) (r_div 75) | 2 / 1 / 10 | 2 / 1 / 11 |

붙듦만 있는 판의 장면(첫 붙듦마다):

| 상대 | 맵 | H | 붙듦 r | r_div | 팔: 같은 줄 / 다른 곳 / 적 빌더 | cf |
|---|---|---|---|---|---|---|
| Cookie SE | senja | (23, 7) | 27 | 32 | 0 / 1 / 40 | 0 / 1 / 40 |
| Cookie SE | senja | (15, 5) | 32 | 32 | 0 / 0 / 7 | 0 / 0 / 7 |
| Cookie SE | senja | (14, 5) | 32 | 32 | 0 / 0 / 1 | 0 / 0 / 1 |
| Cookie SE | senja | (23, 1) | 68 | 32 | 1 / 0 / 37 | 1 / 0 / 37 |
| Cookie SE | dovre | (5, 1) | 60 | 61 | 0 / 1 / 40 | 0 / 1 / 40 |
| Cookie SE | hallands | (13, 5) | 64 | 73 | 0 / 0 / 2 | 0 / 0 / 2 |
| Cookie SE | hallands | (9, 5) | 64 | 73 | 0 / 0 / 40 | 0 / 0 / 40 |
| Cookie SE | hallands | (5, 13) | 212 | 73 | 0 / 0 / 40 | 0 / 0 / 40 |
| Cookie SE | hallands | (9, 9) | 217 | 73 | 0 / 0 / 40 | 0 / 0 / 40 |
| Cookie SE | hallands | (5, 9) | 230 | 73 | 0 / 0 / 40 | 0 / 0 / 40 |
| Cookie SE | tjorn | (9, 15) | 23 | 25 | 0 / 0 / 26 | 0 / 0 / 26 |
| EMPEROR Tung | senja | (23, 7) | 33 | 37 | 0 / 1 / 15 | 0 / 1 / 15 |
| EMPEROR Tung | dovre | (5, 1) | 79 | 83 | 0 / 1 / 40 | 0 / 1 / 40 |
| EMPEROR Tung | heimaey | (9, 2) | 24 | 28 | 0 / 0 / 40 | 0 / 0 / 40 |
| EMPEROR Tung | heimaey | (0, 10) | 39 | 28 | 0 / 0 / 11 | 0 / 0 / 11 |
| Erebus | senja | (22, 17) | 37 | 38 | 1 / 2 / 35 | 1 / 1 / 35 |
| Erebus | senja | (23, 18) | 37 | 38 | 1 / 2 / 40 | 1 / 1 / 40 |
| Erebus | hallands | (21, 25) | 51 | 59 | 0 / 2 / 34 | 0 / 2 / 34 |
| Erebus | hallands | (25, 17) | 58 | 59 | 1 / 1 / 34 | 1 / 1 / 34 |
| Erebus | hallands | (25, 21) | 58 | 59 | 2 / 0 / 40 | 2 / 0 / 40 |
| Erebus | tjorn | (12, 16) | 81 | 82 | 0 / 0 / 9 | 0 / 0 / 9 |
| Pantheon | senja | (23, 7) | 37 | 38 | 2 / 0 / 40 | 2 / 0 / 40 |
| Pantheon | tjorn | (9, 15) | 34 | None | 0 / 0 / 40 | - |

## 3. RING20 (창 23)

- 판 35. 켜진 판(DL chain.plan/ring) 5: 맵 ['dovre']. 계획 라운드 [1], 고리 완성 라운드 [7] (≤ r20 5/5). dovre 밖 켜짐 0 (판 []).
- 첫 티타늄 계획 광석 = 고리 광석: [True, True, True, True, True]. 첫 티타늄 하베스터 칸 = 고리 광석: [False, False, False, False, False].
- 잘못 켜짐(고리 칸이 모두 선 채 H 곁 적 가시): 0. 고리 미완성 중 H 곁 가시: 1.

| 상대 | 맵 | 자리 | 계획 r | 칸 | 고리 완성 r | 적이 옴 (r, 종류, 거리) | H 잃음 (r, 까닭) | 고리 칸 첫 잃음 | 같은 자리 비교 판 | r_div (종류) |
|---|---|---|---|---|---|---|---|---|---|---|
| Cookie SE | dovre | A | 1 | 4 | 7 | [108, 'spike', 3] | 없음 | None | 없음 (자리: {'holdn': 'B', 'base': 'B'}) | 2 (['ents', 'team']) |
| EMPEROR Tung | dovre | A | 1 | 4 | 7 | [47, 'builder_bot', 2] | 없음 | [81, [4, 0]] | 없음 (자리: {'holdn': 'B', 'base': 'B'}) | 2 (['ents', 'team']) |
| Erebus | dovre | A | 1 | 4 | 7 | [54, 'builder_bot', 2] | 162 damage; builder_attack by B | [167, [4, 0]] | 없음 (자리: {'holdn': 'B', 'base': 'B'}) | 2 (['ents', 'team']) |
| Pantheon | dovre | A | 1 | 4 | 7 | [44, 'builder_bot', 2] | 없음 | [115, [5, 2]] | 없음 (자리: {'holdn': 'B', 'base': 'B'}) | 2 (['ents', 'team']) |
| Torsko | dovre | A | 1 | 4 | 7 | [54, 'builder_bot', 2] | 829 damage; spike shot by B | None | holdn | 2 (['ents', 'team']) |

### 3.1 §13′ 3 적중 사실: 같은 자리 dovre 바탕 판 대조 (v20 holdn 창 먼저, 없으면 v19 창)

같은 자리 바탕 판이 있는 dovre 판: ['Torsko']. 자리가 다른 바탕 판은 광석 칸·진영이 달라 잴 수 없어 재지 않았다(자리 표는 위). 판가름의 위 끝(§16.2 상대 셋)은 같은 자리일 때만 센다.

- Torsko dovre (자리 A, 바탕 holdn a5638776): 바탕 적이 옴 [57, 'builder_bot']; 바탕 H 잃음 r85 (damage; spike shot by B). 팔 적이 옴 [54, 'builder_bot', 2]. 팔 H는 바탕 잃음+9(r94)에 삶: True (판이 그 전에 끝남: False). 팔 H 잃음: (829, 'damage; spike shot by B').

### 3.2 상대의 답 (고리 광석 둘레, r_div 뒤; 사실만)

| 상대 | r_div | 팔 40: 같은 줄 / 다른 곳 / 적 빌더 | 팔 끝까지: 같은 줄 / 다른 곳 / 적 빌더 / 첫 같은 줄 가시 | cf 끝까지 |
|---|---|---|---|---|
| Cookie SE | 2 | 0 / 0 / 4 | 0 / 5 / 161 / None | 0 / 5 / 159 / None |
| EMPEROR Tung | 2 | 0 / 0 / 7 | 1 / 4 / 267 / 72 | 1 / 4 / 931 / 72 |
| Erebus | 2 | 0 / 0 / 0 | 1 / 6 / 563 / 81 | 1 / 4 / 427 / 81 |
| Pantheon | 2 | 0 / 0 / 4 | 0 / 3 / 942 / None | 0 / 2 / 935 / None |
| Torsko | 2 | 0 / 0 / 0 | 3 / 12 / 951 / 792 | 0 / 10 / 951 / None |

## 4. FOLD20 (창 24)

- 판 35. 접기 시작이 있는 판 18 (상대 ['Cookie SE', 'EMPEROR Tung', 'Erebus', 'Pantheon', 'Torsko']). 시작 24, 끝 12.
- 시작 잘못 켜짐(참값 내 ≥ 적, 스냅숏 r): 1 (r−1: 1); 엄격(내 > 적): 0.
- 기간 잘못 켜짐(접힌 채 참값 내 ≥ 적이 4라운드 넘게 이어짐): 2건 (판 1). 엄격(내 > 적): 0건.
- 낡은 적 셈 갈래(봇의 적 셈 > 참값, 죽은 적 하베스터가 셈에 남음)가 낀 접기: 0. R_DONE 지연 갈래: 3. 다시 지은 하베스터에 R_DONE 없음 갈래: 0. 그 밖(other): 2.

| 상대 | 맵 | 자리 | 시작 r | 끝 r | 참값 내/적 (시작) | 봇 내/적 | 시작 잘못(≥) | 기간 잘못(≥ 런/엄격 런) | 시작 갈래 | 기간 갈래 |
|---|---|---|---|---|---|---|---|---|---|---|
| Cookie SE | senja | B | 86 | 335 | 1/5 | 1/3 | False | False (0/0) | - | - |
| Cookie SE | fano | B | 83 | None | 1/3 | 2/3 | False | False (0/0) | - | - |
| Cookie SE | dovre | B | 304 | None | 2/7 | 4/5 | False | False (0/0) | - | - |
| Cookie SE | heimaey | B | 172 | None | 0/11 | 0/1 | False | False (0/0) | - | - |
| EMPEROR Tung | fano | B | 73 | None | 1/3 | 1/3 | False | False (0/0) | - | - |
| EMPEROR Tung | hallands | B | 233 | None | 0/7 | 2/5 | False | False (0/0) | - | - |
| EMPEROR Tung | tjorn | B | 26 | 50 | 0/1 | 0/1 | False | False (3/0) | - | - |
| Erebus | fano | A | 83 | None | 2/3 | 1/2 | False | False (0/0) | other | - |
| Erebus | dovre | A | 307 | 755 | 0/6 | 3/6 | False | False (0/0) | - | - |
| Erebus | dovre | A | 820 | 875 | 0/7 | 3/4 | False | False (0/0) | - | - |
| Erebus | dovre | A | 991 | None | 0/7 | 3/4 | False | False (0/0) | - | - |
| Erebus | hallands | A | 386 | None | 1/4 | 3/4 | False | False (0/0) | - | - |
| Erebus | tjorn | A | 29 | 130 | 0/1 | 0/1 | False | True (24/0) | - | R_DONE_lag |
| Erebus | tjorn | A | 185 | None | 1/1 | 0/1 | True | True (87/0) | other | other |
| Erebus | heimaey | A | 155 | None | 0/7 | 1/2 | False | False (0/0) | - | - |
| Pantheon | fano | A | 16 | 17 | 1/2 | 0/1 | False | False (0/0) | R_DONE_lag | - |
| Pantheon | hallands | A | 272 | 578 | 5/8 | 6/7 | False | False (0/0) | - | - |
| Pantheon | hallands | A | 779 | 903 | 1/8 | 6/7 | False | False (0/0) | - | - |
| Pantheon | tjorn | A | 47 | 76 | 0/1 | 0/1 | False | False (4/0) | - | - |
| Torsko | fano | A | 16 | 17 | 1/3 | 0/1 | False | False (0/0) | R_DONE_lag | - |
| Torsko | fano | A | 273 | None | 1/3 | 1/3 | False | False (0/0) | - | - |
| Torsko | dovre | A | 259 | 908 | 4/8 | 5/6 | False | False (0/0) | - | - |
| Torsko | dovre | A | 923 | None | 3/8 | 5/6 | False | False (0/0) | - | - |
| Torsko | tjorn | A | 22 | 64 | 0/2 | 0/2 | False | False (0/0) | - | - |

| 상대 | 판 | 접힌 판 | 시작 | 시작 잘못 | 기간 잘못 |
|---|---|---|---|---|---|
| Cookie SE | 7 | 4 | 4 | 0 | 0 |
| EMPEROR Tung | 7 | 3 | 3 | 0 | 0 |
| Erebus | 7 | 5 | 8 | 1 | 2 |
| Pantheon | 7 | 3 | 4 | 0 | 0 |
| Torsko | 7 | 3 | 5 | 0 | 0 |
| 합 | 35 | 18 | 24 | 1 | 2 |

### 4.1 반사실 바탕 (첫 접기, r_div가 있을 때; 사실만)

| 상대 | 맵 | 첫 접기 r | r_div | r_div−접기 | 팔 출발(창 안) | 반사실 출발(창 안) | 반사실 FIRE r | 반사실 승자/적 코어 최저 hp | 팔이 창에서 Ti 하베스터 더 지음(팔/cf 출생 수) |
|---|---|---|---|---|---|---|---|---|---|
| Cookie SE | senja | 86 | 86 | 0 | None | None | None | None/None | 0/0 |
| Cookie SE | fano | 83 | 183 | 100 | None | None | None | None/None | 0/0 |
| Cookie SE | heimaey | 172 | 172 | 0 | None | None | None | None/None | 0/0 |
| EMPEROR Tung | fano | 73 | 191 | 118 | None | None | None | None/None | 0/0 |
| EMPEROR Tung | hallands | 233 | 233 | 0 | None | None | None | None/None | 1/0 |
| EMPEROR Tung | tjorn | 26 | 26 | 0 | None | None | None | None/None | 1/1 |
| Erebus | tjorn | 29 | 29 | 0 | None | None | None | None/None | 1/0 |
| Erebus | heimaey | 155 | 155 | 0 | None | None | None | None/None | 0/0 |
| Pantheon | fano | 16 | 16 | 0 | None | None | None | None/None | 0/0 |
| Pantheon | hallands | 272 | 365 | 93 | None | None | None | None/None | 1/1 |
| Pantheon | tjorn | 47 | 47 | 0 | None | None | None | None/None | 1/1 |
| Torsko | fano | 16 | 16 | 0 | None | None | None | None/None | 0/0 |
| Torsko | tjorn | 22 | 22 | 0 | None | None | None | None/None | 3/2 |

## 5. 경기 사이 짝: 팔 판 대 v20 holdn 창 판, 같은 자리만 (r_opp >= r_div 이면 답 짝)

| 팔 | 비교 | 같은 자리 칸 | 자리 다름 | 우리 r_div 있음 | 답 짝(r_opp >= r_div) | 상대 먼저(r_opp < r_div) | 상대 안 갈림 | 답 짝의 상대 | r_div 없음 |
|---|---|---|---|---|---|---|---|---|---|
| ring | v20 holdn 창 | 7 | 28 | 5 | 3 | 2 | 0 | 1 (Torsko) | 2 |
| ring | v19 base 창(대체) | 0 | 35 | 0 | 0 | 0 | 0 | 0 () | 0 |
| fold | v20 holdn 창 | 21 | 14 | 16 | 6 | 10 | 0 | 2 (EMPEROR Tung, Torsko) | 5 |
| relay | v20 holdn 창 | 7 | 28 | 6 | 3 | 3 | 0 | 1 (Erebus) | 1 |


칸별 표는 `pairs10.md`.
