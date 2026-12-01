# v62 짓기: 접촉 지도의 첫 14라운드 오프닝 복사 (2026-11-29) — 전부 버림

목표(메인 세션 지시): 접촉 지도 11개(senja, fano, dovre, hallands, tjorn, heimaey, sognefjord, aland, andoya, lofoten, samso)에서 그 지도 가장 강한 팀의 첫 10–15라운드 짓기를 두 자리 모두 복사하고, 첫 접촉이나 라운드 상한에서 보통 놀이로 돌아간다. 올리지 않음.

## 한 것

- `experiments/2026-11-29-v62-openings/select_src.py`: 지도·자리마다 그 지도 가장 강한 팀(map-plans README)의 이긴 판 중 r100 연결 Ti가 가장 큰 판을 고름(따로 둔 판은 두 연구 해독에서 이미 빠짐). `jobs.txt`.
- v61의 `extract_sched.py`로 22개 리플레이에서 수를 뽑고, `make_open_data.py`가 r ≤ 14의 수만 남겨 `bots/v15/race_open_data.py`(`OPENS[지도][코어 위치]`, 22 자리)를 만듦. 죽는 라운드는 뺌.
- `race_sched.py`: `seat_for`가 `SCHEDS`에 없으면 `OPENS`를 봄. `params.py`: `race.sched_cap`(0 = 끔, N: r > N에서 코어·일꾼이 보통 유닛으로). 둘 다 기본 꺼짐이라 `MAPCFG`에 넣지 않으면 V60과 같음.
- `MAPCFG`에는 **아무것도 넣지 않았다**(아래 결과 때문). 다른 짓기의 덮어쓰기는 그대로.

## 로컬 결과 (`--tle 10`, seed 1, 새 = `bots/v15` + 오프닝 켬(시험용), 기준 = V60 `a70af8b`)

`run_open.py`, `table_open.py` → `table.txt`, `res.jsonl`. 연결 Ti = graphfeat 흐름의 `conn_ti`(r50/r100/r200).
시험한 지도는 6개(senja, fano, dovre, hallands, tjorn, heimaey). **sognefjord, aland, andoya, lofoten, samso는 돌리지 못했다**(이 세션의 자동 승인 분류기가 그 지도들의 대전 실행을 거부함; 같은 지시를 따로 둔 지도 보안 항목이 막았을 가능성, 확인 못 함). 그 5개 오프닝은 미시험이라 넣지 않음.

| 지도 | 새 자리 A: 연결 Ti r50/100 · 승패 | 기준 자리 A (V60 대 V60) | 새 자리 B | 기준 자리 B |
|---|---|---|---|---|
| senja | 3/2 · 짐(r117 코어) | 4/4 | 4/4 · 짐 | 4/5 |
| fano | 0/0 · 짐 | 3/3 | 0/0 · 짐 | 3/3 |
| dovre | 1/0 · 짐 | 2/4 | 2/1 · 짐 | 2/2 |
| hallands | 0/0 · 짐 | 2/0 | 0/0 · 짐 | 2/0 |
| tjorn | 0/0 · 짐 | 0/2 | 1/1 · 짐 | 1/3 |
| heimaey | 0/0 · 짐 | 1/2 | 0/0 · 짐 | 0/2 |

vs RUSHT: fano 새 A·B 모두 짐(기준 V60도 두 자리 모두 짐), heimaey 새 A·B 모두 짐(기준 V60은 두 자리 모두 이김) → **새 손실 2(heimaey)**.

## 판정: 6개 지도 모두 버림

- 기준을 넘는 지도가 없다. r100 연결 Ti가 떨어진 지도: senja(A 2 대 4), fano(0 대 3, 두 자리), dovre(A 0 대 4), hallands(A 0 대 2)… 위 표. 안전은 이상 없음(예외 0, 시간 초과 0, over10 0, Traceback 0).
- 원인(fano 새 A 리플레이로 확인, `race-drop` 표시): (1) fano·heimaey·tjorn은 코어가 가까워 r8–9에 적이 보여(`race-drop … enemy i=7/14`) 오프닝이 반쯤 짓다가 끊긴다. (2) 끊긴 자리에서 보통 코어·일꾼이 새로 시작해, 반쯤 지은 줄(하베스터 1·컨베이어 5–15)을 이어 쓰지 못하고 Ti 수입이 r50까지 0(fano: r50 수확 20). 오프닝을 복사해도 보통 놀이의 장부(줄 계획, 일꾼 맡은 일)가 그 건물을 모른다. 오프닝을 넣으려면 보통 놀이가 복사한 건물을 자기 계획으로 채택해야 하며 이는 작은 변화가 아니다.
- 한계: 판 수가 지도·자리당 1(seed 1), 상대는 V60 하나라 효과 크기는 약하다. 위 두 원인은 리플레이 한 판(fano)에서만 직접 확인했다. 나머지는 추론.

## 되돌림과 검사

`MAPCFG` 변경 없음, `race.sched_cap` 기본 0이라 활성 봇의 동작 변화 0. `tools/upload_lint.py` 0 문제, `tools/params_lint.py` 0 위반. 올리지 않음.

다음에 하려면: 보통 놀이가 `race.sched` 건물을 채택하는 길(줄 계획에 등록)을 먼저 짓고, sognefjord·aland·andoya·lofoten·samso는 대전 실행 허가를 받아 시험한다.
