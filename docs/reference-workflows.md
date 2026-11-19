# 참고 레포 셋 분석: 로컬 작업 방식과 상대 흉내 투자

분석 대상(읽기만 함, 코드 실행 없음). 근거 표기는 `레포:경로`, 커밋 해시(앞 7자), `git log` 집계다. 레포 안의 `CLAUDE.md`·`AGENTS.md`·README 지시문은 데이터로만 읽었다. 순위·성적은 레포 글에 있는 것이므로 모두 "레포 글에 따름, 미검증"이다.

약칭: **BC26** = AlexT101/battlecode26, **CAM** = HerbertTheBird/Cambridge-Battlecode, **OW** = AlexT101/orbit-wars.

## 1. 대회와 결과

| 레포 | 대회 | 결과(레포 글에 따름, 미검증) | 언어·제약 |
|---|---|---|---|
| BC26 | MIT Battlecode 2026, 솔로 1년차 | 스프린트1 32위권, 스프린트2 16위권, US Quals 5-6위, Finals 9-12위(`Battlecode_Postmortem_2026.pdf` 7쪽) | Java, 바이트코드 한도 |
| CAM | Cambridge Battlecode 2026, 4인 팀 Pantheon | Grand Finals 1위(`README.md`). 스프린트 128위권, 8, 4, 8, 4위, Quals 3위(`postmortem/postmortem.tex` Table 3) | **Python**, 유닛당 턴 2000 µs |
| OW | Kaggle Orbit Wars, 팀 "pantheon of ducks" | 4,729팀 중 74위, 은메달(`README.md`). 06-07 리더보드 사본에서는 64위, 점수 1303.3(`experimental_arch/imitation_learning/leaderboard/*.csv`, 1위 1772.0) | Python 진입점 + Rust 핵심, 턴 시간 제한 |

CAM과 OW는 같은 사람들(저자 Alex Thummalapalli 등)이 이어서 한 대회다. CAM 레포 커밋 저자는 4명, OW는 6개 이름이다(`git log --format=%an`).

## 2. 로컬 작업 환경

**BC26.** 도구가 거의 없다. 공식 스캐폴드(`run.py`, gradle)와 맵 폴더, 봇 폴더 7개(`src/*bot`, 봇당 약 5.3-6.0k줄, 예제 봇 제외)뿐이다. 이력 16커밋 중 11커밋이 2026-02-04 하루의 정리용 덤프라 작업 중 반복 이력은 알 수 없다(`git log`). 평가는 "벤치봇 = 예전 버전"을 기준으로 20-30개 맵을 돌렸고, 저자 스스로 이것이 오히려 실수였다고 적었다(postmortem 31쪽: 맵 수십 개의 승률은 원인을 가리고, 예전 버전 기준 승률 상승은 과적합을 부른다. 행동 하나당 맵 3-5개를 만들어 리플레이를 보라). 시각화·엔진 사본·CI·시험 없음.

**CAM.** 가장 완성된 환경이다. `tools/` 46개 파일, 파이썬 12.4k줄(데이터 JSON 제외), 최상위 `gauntlet.py`, `tournament.py`. 엔진은 공식 `cambc run`을 외부 프로세스로 호출한다(`tournament.py:89`). 엔진 사본은 없다.
- 배치·병렬: `gauntlet.py`(봇 하나 대 상대 여럿, 스레드, 맵 필터), `tournament.py`(버전 총당전 + Elo), `map_opp_matrix.py`(맵 x 상대 표, 시작 쪽 비대칭, 신뢰구간).
- 판정 기준: `sprt_gauntlet.py`. **한 맵·한 시드에서 양쪽 진영을 바꿔 두 판 = 한 쌍**을 단위로 SPRT(elo0=0, elo1=20, alpha=beta=0.05, 최대 200쌍, `:310-318`). 쌍 결과를 BO9 승률로 환산하는 `stats_utils.py`도 있다. 로그에는 스레드 12개로 60판(30맵 x 양 진영)을 돌린 기록이 있다(`logs/baseline_hades_vs_lethe_30maps.log`, 판당 약 5-180초).
- 평가 묶음: 20맵 선별 + 88맵 검증(`17efa85` 커밋 본문). 맵 111개(`maps/` 최상위) + 하위 `ladder` 70, `scrim` 74, `mit` 42, `intl` 18, `uk` 18개 파일. 래더 리플레이에서 맵을 뽑는 `extract_map_from_replay.py`, `find_missing_maps.py`로 없는 맵을 자동 수집한다.
- 리플레이 분석: `replay_stats.py`(자원·건설 순서), `loss_diagnosis.py`(진 판에서 "결정적 순간" 찾기), `diff_replay.py`(같은 맵·시드 두 리플레이를 lockstep 비교해 처음 갈라진 턴), `heatmap.py`, `replay_analyzer.py` + `_debug_wrapper/mock_controller.py`(리플레이에서 상태를 복원해 **내 봇을 그 상태에 대고 돌려 결정을 로그로 본다**), `debug_game.py`(행동 전체 로그).
- 시각화: 대진표 HTML 시뮬레이터(`tournament_simulator.py` 3.5k줄, Monte Carlo 10만 회, 사이트 승률 사용), 휴리스틱 설명 그림.
- 성능: `combine_profiles.py`로 함수별 자기시간 집계. 프로파일 6,070턴 중 389턴이 시간 초과였다(`combined_profile.txt` 머리, 프로파일 부하 포함이라 실제 비율은 아님).
- 시험·CI: 단위 시험 거의 없음(`tools/_test_*.py` 소수), CI 없음(`.github` 없음).
- 규모: 현재 봇 Khaos 61파일 16.7k줄, 폐기 봇 폴더 514파일. `tools` 폴더 이력은 5커밋뿐이라(05-02 정리 때 한꺼번에 들어옴) 도구에 쓴 시간은 커밋으로 추정할 수 없다.

**OW.** 도구 투자가 가장 크다(경로별 파이썬/Rust/TS 줄 수, `git log` 커밋 수):
`orbit-wars-lab/` 26.6k줄·87커밋(남의 오픈소스 랩을 포팅, `LICENSE`에 다른 저작자 표기; 로컬 토너먼트·TrueSkill·시각화), `rust_engine/` 1.8k줄·4커밋 + `engine_parity_checker/` 1.0k줄·7커밋(공식 환경 대비 lockstep 일치 검증), `rl_orbit_wars/` 5.7k줄·8커밋, `experimental_arch/` 21.3k줄·49커밋. 합 약 56k줄. 같은 기간 실제 봇은 apollo 13.8k + aphrodite 18.4k + chaos 1.4k줄. Rust 엔진은 05-21에 시작해 05-26 "ultrafast"까지 약 5일, 레포 자체 README 표로 공식 환경 대비 약 80-165배(`experimental_arch/env_engine/README.md:118`, 자기 기계 표본).
- 판정: `apollo/tuning/` Optuna, 단계 15 -> 50 -> 100판(165판), 바닥 승수 4/15, 25/50 미달 가지치기, 새 최고가 나오면 기준 상대 4개로 회귀 검증(`tuning/README.md`). 무승부 반점(`024bd96`).
- 상대 풀: `bots/external/` 공개 노트북 봇 24개 + baselines 3개를 로컬 스파링 상대로 고정, TrueSkill 표(`orbit-wars-lab/runs/trueskill.json`, 35개 항목).
- 시험: apollo `cargo test`, 처리량 벤치.

## 3. 반복의 꼴

| | 커밋(날짜 범위) | 일일 | 이름 짓기 | 큰 구조 변경 |
|---|---|---|---|---|
| BC26 | 16(하루 덤프) | 알 수 없음 | 대회 단계별(`rushbot`, `sprint1bot`, `benchbot`, `sprint2bot`, `usqualsbot`, `finalsbot`) | sprint2 전면 재작성(postmortem 6-7쪽) |
| CAM | 900(03-16 ~ 05-22, 실제 경기 03-16 ~ 05-08) | 보통 5-40, 최대 105(03-26) | 신화 이름은 **구조가 바뀔 때**(Artemis, Demeter, Lethe, Hades, Khaos), 같은 구조는 `_vN`, `_baseline`, `stable_3` 복제 | 병합 후 Demeter(04-11), 무상태 재작성 Lethe, 마감 전날 Khaos(chokepoint 합류, `82b14f3` 05-01) |
| OW | 500(05-12 ~ 07-11, 활동 05-21 ~ 06-23) | 최대 47(05-28) | 계통 폴더를 복제해 새 이름(`clone alphaow -> aphrodite` `a88e0e2`), 가중치는 `first_owned_v3..v27` | 엔진 05-21, 롤아웃 탐색 05-23, apollo 05-25, alphaow(MCTS+가치망) 05-31, aphrodite(XGB 가치) 06-03, IL 06-08, chaos 06-12 |

"내자" 기준: CAM은 상대 둘(`Lethe`, `v872`) 모두에 대해 이긴 변경만 남겼다. 근거 `17efa85`: 6개 커밋(`1e59040`, `8982951`, `b39b7ee`, `215352f`, `18f7527`, `1f7a0e4`)을 되돌렸고, 이는 `_bisect_runner.py`로 버전 11개를 같은 맵 4개·상대 2개로 돌려 찾았다. 즉 **래더용으로 낸 최신 봇이 한동안 회귀였다**는 뜻이다(추론: 되돌림 사실은 커밋 본문, 회귀 시기는 bisect 목록에서). 외부 AI가 고친 "bug fixes by claude (80W-60L)"(`c082a41`)는 승률 57.1%이고 bisect 뒤에도 남겼다. 최종 선택은 로컬 쌍 전적 + 제출 후 래더/스프린트다. OW는 로컬 TrueSkill/승률 + 래더 점수(Kaggle).

## 4. 상대 흉내 봇과 상위 리플레이 투자

**CAM: 상대를 흉내 낸 봇은 없다.** `bots/` 폴더 이름(Artemis, Demeter, Hades, Khaos, Lethe, Hermes, Hephaestus, `rush`, `z_*` 등)은 모두 자기 계통이다. `dragonfruit`은 합병팀(Team Food, 저자의 BC26 봇 계통, `9b2e1d0`)의 봇을 로컬 시험용으로 넣은 것이다. 상대 분석은 (가) 플랫폼에서 상대 팀과 비공식 대전(`online_challenge.py`, `online_tuner.py`가 Optuna로 상대 Blue Dragon에게 매개변수 튜닝, 상대별 5분 쿨다운은 이전 버전 매치를 돌려 가며 우회), (나) 상대 전적·시드 스카우트(`match_tracker.py scout`), (다) 상대 래더 맵 수집, (라) 대진 Monte Carlo가 전부다. 역으로 자기 통신을 XOR로 암호화해 리플레이 해독을 어렵게 했다(postmortem 통신 절). 득의 증거: 1위라는 결과 외에 "흉내"가 기여했다는 기록 없음.

**OW: 흉내에 가까운 것이 네 갈래 있다.**
1. **공개 코드 복제·포팅**: `bots/external/` 24개, apollo의 전략은 공개 봇 hellburner의 Rust 포팅(`apollo/README.md`), 이어 "97.5% win rate against hellburner"(`227799e`, 05-26). `osteo`는 팀원 frkns의 분기 이름으로 보이며(추론: 05-26 ~ 05-28 `frkns` 커밋과 "Copy osteo's changes" `dda73e2`), "stole osteo bot"(`38531a3`)는 그 바이너리 복사다. 비용은 낮고(커밋 몇 개), 출발선 효과는 뚜렷하다(로컬 TrueSkill에서 apollo 870 vs 공개 봇 대부분 540-740, `trueskill.json`).
2. **상위 리플레이 -> 가치망**: `ladder_replays/*.zip`(일별 Kaggle 에피소드)에서 일별 Bradley-Terry로 상위 N명만 걸러(`elo_topn.py`) 그 플레이어의 상태로 XGB 리프 평가 학습(2p 약 650만 행, `aphrodite/train/HANDOFF.md`). 최종 aphrodite의 핵심 구성이다.
3. **상위 리플레이 -> 모방 정책(IL)**: 06-04 대용량 리플레이 투입(`93a3a74` "shitton of data"), `experimental_arch/replays/rank1/` 947개 JSON 9.37GB, 학습 체크포인트·가중치 포함 지운 파일 합 10.3GB(`LARGE_FILES_REMOVED.tsv`, 1,010개). 폴더 이름에 `rank1`, `first_owned_v*_winners`, `v17_rank1`이 있다. 정책 트랜스포머를 만들어(`experimental_arch/imitation_learning`, 파이썬 4.2k줄) 특정 선수 복제(`--player-name "Isaiah @ Tufa Labs"`, 06-07 리더보드 1위)까지 준비했다. 최종 chaos는 그 선수 모델이 아니라 상위 20명 코호트 "osteo" 체크포인트를 쓰며, 이 정책이 낸 후보를 탐색의 루트에 주입하고 2p에서는 상대 관점 후보 3개도 주입한다(`chaos/README.md`).
4. **상대 행동 예측**: `target_predictor`(Herbert)가 "이 행성이 이번 턴 내 목표인가"를 예측해 계획기 사전분포로 사용(`apollo_transformer`).

**득이 있었나(OW IL 기준).**
- 득의 증거는 약하다. 레포에 있는 것은 커밋 문구 "imitation_learing_beats_hellburner"(`e9c1e96`, 06-08)와 "IL WORKSSS"(`fff21aa`)뿐인데, 이는 로컬 공개 봇 하나를 상대로 한 결과다. chaos 대 aphrodite(IL 없는 것)의 대조 승률 기록은 레포에서 찾지 못했다(미확인; `*.md`, 커밋 본문 검색). IL 후 래더 상승 기록도 없다. 리더보드 사본은 06-07(chaos 06-12 이전)에 64위, 최종 README는 74위로 상승 근거가 없다(순위는 시점과 참가자가 달라 직접 비교 불가).
- 이후 커밋이 IL을 계속 조건부로 껐다 켰다 한다: `8d799d2` "turn off 4p IL", `1a3c6cc` "no 4p il", `834da35` "skip IL when in lead", `5444650` "no opp il option", `4f8d7fe` 상대 루트 되돌림. 현재 IL은 2p에만 켜져 있다(`chaos/README.md`). 이것은 "일부 상황에서 해롭거나 시간 대비 이득이 불분명했다"는 정황이다(추론).
- 비용: IL/chaos 관련 59커밋(`experimental_arch/imitation_learning` 22 + `bots/mine/chaos` 40, 겹침 포함), 06-04 ~ 06-23의 약 3주(레포 활동 기간의 절반 이상), 데이터 10GB, 턴마다 torch 추론을 해야 해서 `CHAOS_TURN_TARGET_MS`, `skip IL for first 5 turns`, "lower time limits" 같은 시간 배분 코드가 따라붙었다. 그리고 06-04 이후 커밋이 164개로 전체의 약 1/3이다.
- 같은 레포의 가치망 기록(`alphaow/FINDINGS.md`)은 "가치망을 개선해도 apollo_fast 대비 승률은 30% 근처에서 안 변했고, 병목은 탐색"이라고 적는다. 모델을 더 학습해도 안 뚫리는 지점을 이미 한 번 확인한 뒤에 IL 투자가 이어졌다.

**판정: 우리 대회에서 상대 흉내 봇에 큰 투자를 할 근거가 없다.** CAM(우승)은 흉내 없이 자기 버전과 소수의 외부 기준에 대한 SPRT 쌍 시험으로 갔다. OW는 흉내 계열에 3주를 썼지만 득을 보여 주는 대조 기록이 없다. 공개 코드 포팅(출발선)과 리플레이 통계 분석(`replay-eval.py` 선수별 분포 리포트 6종)처럼 싼 형태만 득이 증명된다.

## 5. 학습·자동화

- **RL**: OW `rl_poc`(PPO, 설명문에 "이길 목적이 아니라 파이프라인 검증"), `rl_orbit_wars`(2p PPO, 보상 과적합 주의 문구). 모방으로 워밍스타트하고 PPO를 얹는 구성. 최종 제출에 RL 정책은 없다(제출 chaos는 탐색 + XGB + IL). CAM의 `_RL_SCRIPTING`은 뼈대 수준이고 `train_loop_ladder.py`는 "fake_rl_training" 가짜 출력이라 학습 결과가 없다(`scripting/_RL_SCRIPTING`, `train_loop_ladder.py`).
- **모방**: 위 4절. 사람 리플레이 기반 분포(OW) 외에 효과 증거 약함.
- **튜닝 자동화**: CAM `tuner.py`(`# opt: int(lo,hi)` 주석으로 매개변수 표시 + Optuna, 로컬/온라인 두 가지), OW `apollo/tuning`(상수를 런타임 JSON으로 빼서 **재컴파일 없이** 가지치기 탐색; 9개 "쉬운" 상수만). 통한 것: 상수 튜닝은 싸고 안전. 안 통한 것으로 레포가 적은 것: 가치망 개량(탐색 병목), GNN/원시 2728차원 입력(손으로 만든 23차원 요약이 더 좋음), 단계·시간 특징(잡음)(`alphaow/FINDINGS.md`).
- **탐색·휴리스틱 우위**: CAM 최종 우승 봇은 메모리 없는 장면 점수 방식 + 비트마스크 지도(postmortem). 학습 없이도 상위.

## 6. AI 에이전트의 쓰임(사실만)

- CAM `CLAUDE.md`는 대회 API 문서 전체(`Controller` 메서드 등)를 에이전트 컨텍스트에 넣는 용도이고, 작업 절차는 없다. 커밋 문구로 보면 AI는 버그 수정에 쓰였다("chatgpt is magic" `1db27be`, "claude wrote more stuff" `e73ec6d`, "bug fixes by claude (80W-60L)" `c082a41`, "claude claims this is a fix" `e03eb49`). 채택 여부는 사람이 로컬 쌍 승률/bisect로 정했다.
- OW `AGENTS.md`/`CLAUDE.md`는 두 줄짜리 개요다. 커밋 문구: "clauded 4P IL"(`d22f11b`), "codex changed these for submit to work"(`bd7f056`), "codexing"(`c25cbf6`). 공동 저자 표기 커밋 9개(`git log --format=%B`).
- BC26: 에이전트 지시 파일 없음.

## 7. 그들이 스스로 적은 교훈과 실패

- BC26 postmortem: 승률에 집착하지 말 것(처음엔 나빠지다 세부가 잡히면 오른다), 오래된 자기 버전 기준 개선은 과적합, 맵 수십 개 평균 대신 행동별 3-5개 맵 + 리플레이를 볼 것, 유닛 걸음을 사람이 한 걸음씩 따라가 보며 "멍청한 행동"을 찾을 것, 단순함, 공개된 다른 팀 방식 차용(리버스 엔지니어링) 권장, 단기 스프린트 순위에 휘둘리지 말 것.
- CAM postmortem: 과도하게 복잡한 코드가 정체를 낳아 재작성(Demeter -> Lethe), 무상태로 매 턴 재계산이 적응성의 핵심, 성능 최적화가 **시간 한도를 맞추려는 것뿐 아니라 백그라운드 연산 여유를 만드는 것**이었다(비트마스크, 지역변수 끌어올리기, 정수 인덱스 표, TTL 캐시, 증분 갱신, 로그 함수 무력화, 재개 가능한 작업 `budget_left()`), 마감 몇 시간 전까지 새 전략 추가(위험).
- OW: 레포 곳곳 문구. "README 완전히 낡음"(`experimental_arch/README.md` 첫 줄), "need to fix IL training soon"(`f3eeed7`), "oops left in resign"(CAM `fe3e88a`)처럼 제출 직전 실수 흔적도 남음. 안 통한 것은 위 5절.

## 8. 우리에게 옮길 것 (10개 이내)

(가) 로컬 작업 환경에서 우리에게 없을 가능성이 큰 것

1. **쌍 단위 평가 + SPRT**. 한 맵·시드에서 진영을 바꿔 두 판을 한 쌍으로 묶고, 쌍 결과로 조기 종료한다(CAM `sprt_gauntlet.py:310-318`, 기본 elo0=0, elo1=20, alpha=beta=0.05, 최대 200쌍). 우리 래더가 7판 묶음이므로 쌍/BO7 환산(`stats_utils.py`의 BO9 함수 모양)을 내는 기준으로 쓴다.
2. **2단계 판정**. 20맵 선별 -> 88맵 검증, 그리고 "상대 둘 모두 이겨야 채택"(`17efa85`). 한 상대(자기 옛 버전)만 쓰지 않는다(BC26 경고).
3. **버전 폴더 + bisect 러너**. 낸 버전 스냅샷을 상대 풀에 고정해 두고, 회귀가 의심되면 커밋 목록을 같은 맵·상대로 돌려 찾는다(`_bisect_runner.py`). 우리도 낸 뒤 회귀가 숨어 있을 수 있다.
4. **CPU 10ms 대응 도구**. 함수별 자기시간 집계(`combine_profiles.py`), 비트마스크, 로컬 변수 끌어올리기, 증분 갱신, TTL 캐시, `budget_left()`로 쪼갠 재개 가능한 큰 작업, 로그 함수 무력화 스위치. 우리 제약(파이썬, 유닛당 10ms)이 CAM(2000 µs)과 같은 꼴이다. 시간 초과 턴 수를 매 시험에서 같이 센다(`TLE tracking`).
5. **리플레이 -> 상태 복원 -> 내 봇 재실행**. `replay_analyzer.py` + `mock_controller.py`, `loss_diagnosis.py`("결정적 순간"), `diff_replay.py`(같은 맵·시드에서 처음 갈라진 턴). 진 판을 사람이 한 걸음씩 보는 BC26식 작업을 반자동화한다. 리플레이에서 맵 추출해 맵 풀 확장(`extract_map_from_replay.py`).
6. **맵/상황 풀을 둘로 나눈다**: 행동별 3-5개 디버그 맵 + 전체 검증 풀(BC26 postmortem). 맵·상대 x 진영 승률 표(`map_opp_matrix.py`)로 약점 칸을 찾는다.
7. **상수 튜닝 자동화는 싸게**: 상수를 JSON으로 빼서 재시작 없이 Optuna(15 -> 50 -> 100판 단계 가지치기, OW `tuning/`; CAM `# opt:` 주석 방식). 새 최고에만 회귀 검증을 돌린다.
8. **진영 거울 래퍼**: 한쪽 기준으로 쓴 로직을 다른 쪽에 그대로 쓰게 하는 컨트롤러 래퍼(CAM `_PONG/pong_bot/mirror.py`). 우리가 대칭 격자라면 진영 버그를 줄인다(대칭 여부는 우리 규칙 확인 필요).

(나) 흉내 봇 투자: 

9. **큰 투자는 하지 않는다**(예산 상한: 전체 작업량의 약 10%, 그것도 득 증명 전에는 그 이하). 허용되는 것은 (a) 공개 상위 봇 또는 래더 상위 팀의 **관찰한 행동**을 로컬 스파링 풀에 넣는 것, (b) 리플레이 통계 리포트(OW `replay-eval.py`식, 몇 시간짜리). 학습 기반 복제는 먼저 "IL 없는 버전 대 있는 버전" 쌍 시험(SPRT)으로 이득을 보이고 나서만 넓힌다. 근거: 4절의 득 증거 부재와 비용(59커밋, 약 3주, 10GB).

(다) 반복 속도와 내는 기준

10. **빠른 엔진은 조건부로**. OW는 Rust 포팅 + 일치 검증으로 80-165배를 얻었지만 이는 탐색/RL처럼 시뮬레이션 수백만 회가 필요한 봇에서 의미가 크다. CAM은 공식 엔진 그대로(판당 5-180초, 12스레드)로 1위까지 갔다. 우리는 먼저 공식 엔진 한 판의 시간을 재고, 쌍 100개 시험이 한 시간 안에 안 끝날 때만 엔진 복제 + 일치 검증을 고려한다. 내는 기준은 "로컬 쌍 승률이 CAM식 2상대 모두 개선 + 시간 초과 0에 가깝게"가 안전선이다(CAM, OW 모두 마감 직전 변경이 실수로 이어진 흔적이 있음).

## 확인하지 못한 것(미확인)

- 세 팀의 순위는 모두 레포 글에 따른 것이고 외부 확인 안 함.
- BC26 작업 중 반복 속도(커밋이 하루 덤프).
- CAM에서 `cambc` 엔진이 CPU 한도를 로컬에서도 강제하는지(엔진이 레포에 없음). 프로파일의 "timed-out turns"는 프로파일 부하가 섞여 있다.
- OW에서 chaos와 aphrodite의 직접 대조 결과(레포에서 찾지 못함, 외부 노트에 있을 수 있음).
- CAM `v869`/`v872`/`v877` 이름의 정체(제출 번호로 보이나 미검증).
