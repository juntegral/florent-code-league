# ops/ : 운영 환경의 파일들 (설계 `docs/operations-v1.md`, 한 주기의 순서 `CYCLE.md`)

| 파일 | 무엇 |
|---|---|
| `intel.py` | 정보 갱신 한 번(`python3 -I ops/intel.py`). 읽기 명령만 쓴다. 채점용 맵의 판은 받지도 해독하지도 않는다. 몇 번 불러도 같은 상태(래더 표 스냅숏만 매번 새로 생김) |
| `test_intel.py` | 가짜 `fcode`로 하는 시험(`python3 -I ops/test_intel.py`). 실제 플랫폼을 부르지 않는다 |
| `config.json` | 설정: `top_n`, `per_team_m`, `recent_opponents`, `replay_cap`, `sleep_s`, 우리 팀 id 등. 없으면 기본값으로 만든다 |
| `state.json` | 마지막으로 본 경기(id, 시각), 이미 `losses_pending`에 올린 판 |
| `results.jsonl` | 우리 경기 한 줄씩(덧붙이기만). 판마다 맵·seed·승자 쪽·승리 조건·라운드·우리 자리 |
| `features/<경기id>_<판>.json` | 판마다 두 팀의 특징(5절). 곡선은 50라운드 간격 표본. 해독 결과가 서버 결과(승자·승리 조건·라운드)와 맞을 때만 쓴다 |
| `opponents/<팀>.json` | 상대 서류: 판(버전)마다 경기 id, 우리와의 결과, 판별 특징과 중앙값·범위 요약. 덧붙여 고치고 옛 판은 지우지 않는다 |
| `cache/match_info/` | 끝난 경기의 `match info` 사본(다시 받지 않으려고) |
| `losses_pending.jsonl` | 우리가 진 판(채점용 맵 제외). 해부할 판은 오케스트레이터가 고른다 |
| `intel_log.txt` | 실패한 명령과 실행 요약 줄 |
| `gaps.jsonl`, `digest/`, `CYCLE.md` | 격차 장부, 주기 기록, 실행 순서 |

레포 밖: 리플레이는 `$FLORENT_SCRATCH`(기본은 스크래치 폴더의 `florent/replays/`). 래더 표는 `loop/ladder/<UTC>-ladder.json`.
