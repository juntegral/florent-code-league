# C1′ 셈 (논증 12 §15, 결과 전)

2026-11-27. 논증 에이전트(Opus). 재료는 v28 = PKG3 서버 70판의 같은 판 반사실 쌍이다(`experiments/2026-11-27-arg12-material/`의 `cf28.json`, `runs/*.json`, 스크래치 `arg12mat/<판>/`의 `react_*log_*.err`·`.replay26`). `bots/`, 서버, 티켓은 건드리지 않았다. 채점 맵·판정 맵은 이 표본에 없고, 리플레이를 해독하기 전에 `graphfeat.refuse_holdout`(두 팀 id)과 `lib28.games()`의 `holdout`(`tools/replay/holdout.py`)를 거친다. v28 판정(`docs/verdict-arg12.md`)은 바꾸지 않는다. 여기의 수는 §15의 재료와 거울이다. 실패한 명령 0건.

| 스크립트 | 명령(각 로그 첫 줄) | 무엇 |
|---|---|---|
| `select.py` | `FLORENT_SCRATCH=… python3 -I experiments/2026-11-27-c1p-count/select.py > select_log.txt` | 원정꾼 후보 R0/RA/RB/RC/RD의 이름 라운드와, 반사실이 그 빌더에게 창 안에 준 일 G·D2·Dup, v28 닿기, 따로 뽑기의 값 |
| `select_sum.py` | `python3 -I … select_sum.py > select_sum_log.txt` | 후보 표, D2 모형 대 잰 지연, 따로 뽑기 값 |
| `ledger.py` | `FLORENT_SCRATCH=… python3 -I … ledger.py > ledger_log.txt` | 장부: 라운드마다 이어진 Ti 하베스터 수(우리·상대, 팔·반사실), 첫 가시 전/창 전체, r150 |
| `ledger_sum.py` | `python3 -I … ledger_sum.py > ledger_sum_log.txt` | 장부 규칙의 v28 값(거울), G별 우리 쪽, 흔들림 바닥, C2 거울, 판 안 r150 |
| `fidfix.py` | `FLORENT_SCRATCH=… python3 -I … fidfix.py > fidfix_log.txt` | F2 실패 줄을 팔의 사건으로 분류(E3 heal, E3 shot, drift) |
| `ringcut.py` | `FLORENT_SCRATCH=… python3 -I … ringcut.py > ringcut_log.txt` | ring/cut 가시의 분해와 시야 안 고리 자리 |
| `predict.py` | `python3 -I … predict.py > predict_log.txt` | 후보별 장부 비용 빗나감(모형), 고리 먼저 |
| `bands.py` | `python3 -I … bands.py > bands_log.txt` | 띠, 장부의 흔들림 검사, C2 종류 |

핵심 수(로그 그대로):
- v28 원정꾼 번호 0–3, 이름 중앙 5. D2 모형 중앙 6.5 대 잰 지연 중앙 19(any)·180(글 그대로), 29/46에서 D2 < 잰 값(`select_sum_log.txt`).
- 후보: RB 이름 중앙 33·G = 0 10/59, RC 39·16/57·첫 가시 ≤ r150 기대 45.0(R0 56.6). 따로 뽑기 값 중앙 55 + 배율 항 112.3(`select_sum_log.txt`).
- 장부(센 적중 23): 우리 쪽 중앙 −52, 상대 쪽 107, L < 0 11/23, 모든 원정 29/46. C2 우리 쪽 중앙 0(합 −116). 첫 가시 전 상대 쪽 중앙 0(합 −807). 흔들림 검사 1/23(`ledger_sum_log.txt`, `bands_log.txt`).
- 충실도 밖: C1 22/48 → E3 7/48, C2 17/38 → 6/38(`fidfix_log.txt`).
- ring 35 가시 이득 평균 107.1, cut 140 가시 46.2. cut 86/140에 시야 안 고리 자리(`ringcut_log.txt`).
- 모형 비용 빗나감: R0 0.48, RC 0.56, S 0.52. 고리 먼저에서 모두 0.39(`predict_log.txt`).
- 띠(고정 다섯 n = 30): 이름 ≥ 28(p 59/60), 첫 가시 ≤ r150 ≥ 18(p 46/60)(`bands_log.txt`; `select_sum`의 RC 띠는 고르지 않은 후보의 것).
