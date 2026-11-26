# 논증 10의 먼저 세기 (2026-11-26, 기계 일, 판정 없음)

`docs/selection-argument-10.md`(묶음 1 "잇기 지키기"의 부품 고르기)가 기대는 셈이다. 서버 행동 없음(올림·활성·티켓 없음), `bots/` 건드리지 않음, 로컬 게임 실행 없음(이미 있는 리플레이와 진단 stderr만 읽음). 따로 둔 판은 두 팀 id로 거름(`common9.load9`의 `Holdout.why`, `graphfeat.refuse_holdout`), 채점용 다섯·판정용 셋은 이름으로 assert. `ops/cache/match_info*`는 출력하지 않음(씨는 프로그램 안에서만 읽음). 실패한 명령은 `EXIT n`을 찍는다(이번 0건).

| 셈 | 명령 | 출력 |
|---|---|---|
| 공통(판 목록, 사슬 길이, 가시 사거리) | `c10.py`(불러 씀) | — |
| 1. dovre 외톨이: 어느 칸, 어느 길, 왜 사슬이 없나 | `python3 -I experiments/2026-11-26-arg10-count/cnt1_dovre.py > .../cnt1_dovre_log.txt` | `cnt1_dovre_log.txt` |
| 2. 켜짐 빈도(v20 holdn 창 35판): 하베스터만 남은 일, 끊김, 바탕 다시 잇기, 배정 바꿈 | `python3 -I .../cnt2_freq.py > .../cnt2_freq_log.txt` | `cnt2_freq_log.txt`, `cnt2_rows.json` |
| 3. R3 부딪힘(RELAY20 창 35판) | `python3 -I .../cnt3_r3.py > .../cnt3_r3_log.txt` | `cnt3_r3_log.txt` |
| 3b. 붙듦 동안 act가 안 켜진 까닭(봇의 R3S near 줄) | `python3 -I .../cnt3b_holdwhy.py > .../cnt3b_holdwhy_log.txt` | `cnt3b_holdwhy_log.txt` |
| 3c. 붙듦 때 위협 밖 사슬이 있었나(A2 우회의 자리) | `python3 -I .../cnt3c_altpath.py > .../cnt3c_altpath_log.txt` | `cnt3c_altpath_log.txt` |
| 4. 묶는 비용(R3 act 라운드, 다시 계획 사슬 길이) | `python3 -I .../cnt4_bind.py > .../cnt4_bind_log.txt` | `cnt4_bind_log.txt` |

## 재료

- v20 holdn 창 35판(상대 Cookie SE, EMPEROR Tung, Erebus, Pantheon, Torsko × 맵 senja, oresund, fano, dovre, hallands, tjorn, heimaey): 서버 리플레이(스크래치 `florent/replays/`)와 상태 칸 짓기의 로그 켠 다시 두기(`experiments/2026-11-26-build-stateslot/runs/*.json`의 `task_drop`, 스크래치 `ss/srv/<판>/tasklog.err`; 35/35 서버 판과 같음을 `c10.task_drops`가 assert).
- RELAY20 창 35판: `experiments/2026-11-26-arg9b-material/relay10.json`, 진단 복사본 stderr(스크래치 `arg9bmat/<판>/diag.err`, diag_fidelity 첫 갈림 없음), 서버 리플레이.
- 지렛대 셈의 lever3 줄(`experiments/2026-11-26-lever-count/lever3_rows.jsonl`, `lever3_selected.json`).

## 정의와 한계(셈 쪽에서 정한 것; 논증이 뒤집을 수 있음)

- "사슬 길이(참값)"(`c10.chain_len`): 광석의 가로세로 곁 빈 칸에서, 코어 둘레 빈 칸이나 코어까지 닿는 내 띠 곁 빈 칸까지, 빈 칸(건물 없음, 벽·구덩이·광석 아님)만 지나는 최단 칸 수. 봇의 `nav.chain_bfs`(env 0/1, 건물 없음, 지뢰 아님)와 같은 꼴이되, 봇의 모르는 칸·`econ.line_cap`(입구 부하)·지뢰는 넣지 않았다. 한도는 적 코어에 더 가까운 광석 12(`econ.max_chain_far`), 아니면 40(`econ.max_chain`). 볼티움도 같다(`plan`이 min(40, `volt.max_chain` 60)을 먼저 잡고 적 쪽이면 12로 바꿈, `bots/v15/dec_claim.py:461-468`).
- 끊김 사건: 앞 턴에 코어까지 닿던 내 하베스터가 이번 턴에 서 있으면서 닿지 않음(graphfeat 흐름 그래프, 턴마다). 같은 하베스터의 뒤 40턴 운명만 본다.
- 가시 사거리: 산 적 가시의 체비쇼프 1(R-SPK-01·R-SPK-03). 봇은 기억으로 본다(낡을 수 있음); 여기는 참값이다.
- 3b의 `tspike`·`hspike`·`busy:*`·`occ`는 봇 자신의 R3S `near` 줄의 fail 표시다(봇의 지도 기준).
