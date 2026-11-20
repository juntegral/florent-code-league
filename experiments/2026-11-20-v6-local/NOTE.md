# v6 (strike.budget, c4.chain_repair): 멈춤 기록

2026-11-20 오케스트레이터 지시("v6 budget 게이트를 멈춘다", `docs/decisions.md`의 06:00 뒤 항목, `ops/audits/2026-11-20T0600.md`)로 여기서 멈춘다. 늘리지 않는다.

**측정 실수 하나.** 처음 돌린 판의 기준 "v4d"는 `bots/v4d/c_report.py`였다. 그 파일은 폴더 config의 기본값(가시 축 켬, = v5b)으로 돈다. 그래서 그 판들은 `wrong_baseline/`에 따로 두고 쓰지 않는다. 다시 돌린 판은 `bots/v4d/c_report_off.py`를 기준으로 쓴다. 이 파일이 `bots/v4d/main.py`와 같은 설정이다. 다른 실험이 `bots/v4d/c_report.py`를 v4d로 쓰고 있다면 같은 실수다.

**결과** (`gates.txt`, 다시 돌린 판; 예측은 `predictions.md`, 게이트 전에 썼다)

- 전투 맵 160판의 승: v6 123, v4d 119. 스위치를 하나씩 켜면 budget 121, repair 120, off 119다.
- off = v4d: 160/160판 같다. 경제 맵에서 v6 = v4d: 24/24판 같다.
- 상대별 승(v6 / v4d)
  - v4d 20 / 16. budget이 살보를 앞당긴다. PLACE 중앙 r74 대 r122다.
  - spike_raider 18 / 14
  - siege_drain 25 / 26
  - early_sentinel 28 / 31. budget이 잠금으로 Ti를 남겨 일찍 출격하고(r41–52), 그 뒤 코어를 r65–128에 잃는다.
- 예측 채점: P1 적중, P2 빗나감, P3 적중, P4 적중, P5 빗나감, P6 적중, P7 빗나감, P8 빗나감, P9 적중, P10 적중.
  - P2: siege_drain 장면에서 "준비 + 재고 ≥ 140 + Ti 부족"이 senja에서 한 번도 나오지 않았다. 재현 못 함이다.
  - P10: 예외 0, 시간 초과 0. 혼자 잰 v6 최대 한 턴은 `cpu_solo.txt`에 있다.
- B5 그림은 그리지 않았다. 멈춤 지시가 먼저다. 잠금 구간은 숫자로만 확인했다. heimaey s2 대 v4d: 잠금 r45–51, r53–82, 출격 r52, PLACE r74, 사격 r83. tjorn s1 대 siege_drain: 잠금 r39–52, r54–204, r255–324, 사격 r325.
- 읽은 것 [추론]: 잠금은 실제로 살보를 앞당긴다. 그러나 이른 포탑 압박(early_sentinel) 앞에서는 방어 지출을 막아 코어를 잃는다. 감사(`ops/audits/2026-11-20T0600.md`)가 본 실제 패배(경제 붕괴, 이른 sentinel 코어 러시)와도 겨냥이 맞지 않는다.
