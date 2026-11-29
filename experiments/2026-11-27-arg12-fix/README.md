# 논증 12 검토 반영의 셈 (결과 전, 판정 없음)

2026-11-27. 쓰는 곳: `docs/selection-argument-12.md` §12. 봇·서버·티켓·내려받기 0건. 리플레이는 레포 밖 스크래치에 있다.
- 셈 표본 P(86판): `<scratch eda0b06a>/florent/replays`, 목록은 `experiments/2026-11-27-arg12-count/games.json`(따로 둔 판과 봉인·판정 맵은 그 셈이 걸렀다).
- 창 70판(v20 holdn 35 + v27 PKG2 35, 같은 PIN): `<scratch f0480472>/florent/replays`, 목록은 `experiments/2026-11-27-arg12-review/games_windows.json`.
- 우리 로그(지역 판, 서버 판 아님): `<scratch f0480472>/arg11mat/g/<판>/rec_baselog.err`(논증 11 (ㄱ)의 PKG2_BASE = base26 + P5를 v20 holdn 창의 상대 기록 앞에 둔 것).
- 스크립트마다 해독 전에 `graphfeat.refuse_holdout`를 상대 id와 우리 id로 부르고, 봉인·판정 맵을 이름으로 막는다. match_info는 열지 않았다.

| 스크립트 | 로그 | 무엇 |
|---|---|---|
| `costfix.py` | `costfix_log.txt`, `costfix_rows.jsonl` | 고친 비용 규칙(§12.2)을 검토의 거울(상대의 첫 공격 빌더 = 원정꾼, 우리 = 피해자)에 댐. 원정 단위 |
| `delay.py` | `delay_log.txt` | 우리 원정꾼의 지연 모형: 반사실이 그 일꾼에게 준 일(`give … w=`)과 다른 빈 일꾼이 그 일을 받기까지의 라운드(D2) |
| `predict.py` | `predict_log.txt` | 거울 원정 × D2 분포로 비용 빗나감의 기대 몫(결과 전 예측) |
| `keep.py` | `keep_log.txt` | 놓은 가시를 지키기 대 옮기기의 라운드당 값(모형) |
| `c3base.py` | `c3base_log.txt` | C3 (ㄴ)의 바탕: 알던 런처 곁에서 끝낸 라운드, 노출 라운드, 던짐 죽음(창 70판) |
| `c3throw.py` | `c3throw_log.txt` | 던짐 죽음마다 곁 런처의 갈래(새·알던·안 본·없음)와 턴 차례 |

명령은 `record.json`에 있다. 실패한 명령은 0이다.
