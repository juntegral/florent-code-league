# 반복 005 기각 진단 (`docs/reasoning-depth.md` 5-1 A3–A5)

## 0. 먼저 고칠 사실: 005는 표적 모드로 돌지 않았다

- 제안서의 줄은 `- target: bots/_probe/spike_raider.py  (감사 … )`이다(`loop/proposals/005.md`). 심판의 `TARGET_RE`(`loop/referee.py:104`, `^[ \t]*target:[ \t]*(\S+)[ \t]*$`)는 줄 첫머리의 `- `와 뒤에 붙은 괄호 설명 때문에 이 줄을 잡지 못한다. 재현: `python3 -c` 로 `TARGET_RE.findall(open('loop/proposals/005.md').read())`를 부르면 `[]`다.
- 그래서 선언에는 `target`이 없다(`loop/declarations/005.json`: `target` None, confirm_new 규칙은 "pass if cluster mean of m > 2 SE…"). `backend_config.json`도 `a: bots/v5, b: bots/v3`이다. confirm_new는 **v5 대 v3**를 잰 것이다. spike_raider 상대가 아니다.
- 심판 파일은 보호 파일이라 고치지 않았다. 다음 제안서는 `target: bots/_probe/spike_raider.py`만 한 줄로 적어야 한다. 그리고 심판이 `target` 철자가 있는데 잡지 못한 줄을 무효로 다루는지 따로 본다.

## A3. 진단 (b172, b313)

재현: `a3_vs_v3.jsonl`(v5 대 v3, 두 자리, seed 2008·2009). b172는 두 seed 모두 두 자리에서 v5가 진다(31,010 대 37,850 / 34,760 대 41,170 / 27,860 대 34,450 / 39,320 대 41,300). b313 s2009도 두 자리 모두 진다. b313 s2008은 한 자리만 진다. 심판의 d와 같다(`loop/runs/005/confirm_new/score_pairs.jsonl`). spike_raider 상대로는 v5와 v3가 이 맵들에서 모두 이긴다(`a3.jsonl`).

- **첫 원인: 우리의 선택.** 대본이 없는 경제 맵(가운데에 건너지 못하는 구덩이가 있는 `_isl` 맵이다. 우리 head mode가 eco다)에서 v4a가 더한 범용 경제 변경이 사슬을 덜 잇는다. 그중에서도 `conv_first`(손 닿는 컨베이어부터 짓기)와 `stand`(가장 많은 칸에 닿는 자리에 서기)가 원인이다(`bots/v5/builder.py` do_task, `self.eco and len(jobs) > 1` 두 곳).
  - b172 s2008 A에서 v5(X)와 v3 거울판(Y)을 견주면(`eventdiff_b172_2008_A.txt`) 처음 다른 행동은 r2의 빌더 이동이다. 모은 Ti의 차가 500을 넘는 것은 r148(2,810 대 3,310), 2,000을 넘는 것은 r311이다.
  - r400에 하베스터 수는 둘 다 29개다. 그런데 코어에 닿는 하베스터는 X 13개, Y 16개다. 컨베이어는 X 113개, Y 95개다. 입구 줄은 X 4개, Y 5개다(`chains_b172_2008_A.txt`).
  - 끝 Ti는 31,010 대 40,410이다.
  - 그림(`strip_b172_v5.png`, `strip_b172_v3.png`, 참고만)에서 X는 아래쪽 34행에 긴 우회 사슬을 깔았다. Y는 (6,15)와 (1,24)를 6열과 25행 사슬로 이었다.
- **근거 줄**
  - `eventdiff_b172_2008_A.txt`: harvester placements, r100/r200/r400 행.
  - `chains_b172_2008_A.txt`.
  - `a5_ablate.jsonl`: 네 스위치 진입 파일이 모두 같은 결과다.
  - `a5_eco.jsonl`: v4a와 v4b가 v5와 같은 결과다.
  - `a5_ecoparts.jsonl`: 경로별로 하나씩 끈 결과다.
- **확신도**: 0.85. 원인이 v4a의 범용 경제 경로라는 것은 결정적 재현으로 확인했다(아래 A5). 그 안의 기제(사슬이 덜 이어짐)는 한 판의 상태로 본 것이다.
- **대안 원인과 가르는 관측**
  - (가) 가시 축 스위치(home_clear, forward, narrow): 가시 0개, home/fwd 0이다. `main_off`가 같은 결과를 낸다. **기각.**
  - (나) 펄스 설정(`keep_ti` 0, `start_slack` −100): v3 값으로 돌려도 Ti가 10–40만 달라지고 승패는 같다(`a5_eco.jsonl`, `c_report_ecocfg3`). **기각.**
  - (다) v3의 CPU 부하 비결정성: 같은 판을 다시 돌려도 결과가 같았다(`a3_vs_v3`와 `a5_*`의 같은 판). **기각.**
- **반증 조건**: 이 원인이 맞다면, v4a의 범용 경제 변경만 대본 맵으로 제한한 봇(v5b)은 b172·b313·b123에서 v3 대 v3와 같은 판을 둔다. 그리고 `conv_first`나 `stand`를 끄면 손실이 줄어든다.
- **순서 규칙(4-4)**: 그림으로 가설을 세우고, 사건 목록과 숫자(이벤트 차이, 사슬 연결 수)로 못 박았다. 결론은 숫자로만 썼다.

## A5. 반증 (같은 맵·seed, v3 상대, 두 자리)

| 설정 | b172·b313 8판 승 | 평균 Ti 몫 |
|---|---|---|
| v5, `main_narrow`, `main_homeclear`, `main_forward`, `main_off` | 1/8 (다섯 모두 판이 같다) | 0.4735 |
| v4a, v4b | 1/8 (v5와 같은 판) | 0.4735 |
| v5b(`v4_script_only`) | 4/8 | 0.5000 (v3 거울과 대칭) |
| v4a 경로 전부, `stale`만 끔 | 1/8 | 0.4675 |
| … `yield`만 끔 | 0/8 | 0.4300 |
| … `conv_first`만 끔 | 3/8 | 0.4888 |
| … `stand`만 끔 | 3/8 | 0.4851 |
| … `end_tb`만 끔 / `step_off`만 끔 | 1/8 | 0.4735 |

[관측: `a5_ablate.jsonl`, `a5_eco.jsonl`, `a5_ecoparts.jsonl`. 몫은 `rungames.py`의 losstag 지표로 셌다.]

- 증상은 특정 가시 스위치에 붙어 있지 않다. 가시 스위치가 하나도 없는 `main_off`에서도 나온다.
- 증상은 v4a의 범용 경제 경로를 켜면 나오고 끄면 사라진다. 손실의 대부분은 `conv_first`와 `stand`에서 온다.
- `yield`를 혼자 끄면 더 나쁘다. `yield`는 다른 변경과 같이 있을 때만 의미가 있다 [추론].

**영향은 맵마다 다르다.** confirm_new의 경제 맵 b123에서는 v5가 m +0.008이었다. 대본 없는 경제 맵에서 v4a 경로가 늘 지는 것은 아니다. 그래도 맵 셋 가운데 둘에서 d −1이므로, 잰 맵(oresund, inari) 밖에서는 v3 경로를 쓴다.

## 왜 9맵이 정확히 0인가

`zero_maps_summary.txt`(seed 2008, 두 자리):

- confirm_new 12맵 가운데 9맵은 우리 head mode가 war다. b144는 `_isl`인데도 war다. v5 대 v3 판이 v3 대 v3 판과 결과 몫까지 같다.
  - v3는 가시를 거의 짓지 않는다(v5 대 v3 24판에서 1개). 그래서 home_clear는 표적이 없고, narrow는 피할 칸이 없다.
  - forward는 12맵 어디에서도 한 번도 놓이지 않았다(home/fwd 열의 fwd가 0). 쉬는 빌더(번호 2 이상)가 Ti ≥ need_ti + 가시 값일 때 적 사슬을 본 적이 없다 [추론: 카운터 0에서].
  - 그래서 전투 맵의 v5는 v3와 같은 판을 둔다. m = 0이 정확히 나온다.
- 같은 맵에서 spike_raider는 공격한다. raider의 가시는 b207 60개, b298 50개, b241 35개였다. v3 빌더는 가시에 46, 48, 133명을 잃었다.
  - v5는 home_clear 가시를 놓았고 raider 상대 승리가 v3보다 같거나 많다. b298 2/2 대 0/2, b241 2/2 대 0/2, b207 1/2 대 0/2, b287 2/2 대 1/2, b309 2/2 대 1/2. 나머지 맵은 같다.
  - 표적 모드였다면 confirm_new는 다른 결과를 냈을 것이다 [추론. 심판이 같은 단위로 잰 것이 아니다].
- 경제 맵 셋(b172, b313, b123)만 0이 아니다. 위 원인이다.
