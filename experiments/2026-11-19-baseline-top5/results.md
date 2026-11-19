# 기준선: v1 대 래더 상위 다섯(연습 대전, 2026-11-19)

명령은 `challenges.txt`, 경기 정보는 `match_info/`(`fcode match info <id> --json`의 출력), 집계는 아래 두 스크립트다. 리플레이 35개는 레포 밖(스크래치)에 있다.

```
python3 -I experiments/2026-11-19-baseline-top5/summarize.py > experiments/2026-11-19-baseline-top5/summary.txt
python3 -I experiments/2026-11-19-baseline-top5/check_economy.py <리플레이 폴더> > experiments/2026-11-19-baseline-top5/economy.txt
python3 -I experiments/2026-11-19-baseline-top5/check_cpu.py <리플레이 폴더> > experiments/2026-11-19-baseline-top5/cpu.txt
```

## 결과

- **0승 35패.** 상대마다 0–7(we eat rocks, Merch Trader, Cookie SE, AlphaDuck, O(1)). 맵 일곱(senja, oresund, fano, dovre, hallands, tjorn, heimaey)은 모두 채점용이 아니다(`summary.txt`).
- 끝난 방식: 코어 파괴 23판(라운드 143–753, 중앙값 189), 티타늄 판정 12판(`summary.txt`).
- 포탑: v1은 35판 모두 하나도 짓지 않았다. 상대는 35판 가운데 30판에서 스파이크를 지었다(4–33개). 센티넬은 18판(1–5), 거너는 12판(1–4, AlphaDuck·O(1)만), 발사대는 11판(1–4, we eat rocks·Merch Trader만)이다. 이 수는 **게임 동안 지은 총수**다. match info의 `turretsA/B`가 디코더의 `result.built`와 70개 팀-판 모두에서 같고, 마지막 라운드에 서 있는 수와는 49개만 같다(`economy.txt` 마지막 줄들).
- **싸움이 없어도 진다.** oresund 다섯 판은 양쪽 모두 포탑 0개로 라운드 1000까지 갔고, v1이 모두 티타늄으로 졌다. 라운드 999에 모은 티타늄은 v1이 14,580–14,630, 상대가 19,460–25,070이다(`economy.txt`의 oresund 줄).
- CPU: 서버 경기(연습 대전도 실제 하드웨어로 돈다, `docs/florent-docs.md:237`)의 리플레이에 기록된 유닛 한 턴의 `exec_time_us`(CPU 시간인지 벽시계 시간인지는 미확인)는 v1이 판마다의 최댓값으로 중앙값 691 µs, 가장 큰 값 1,391 µs이고 시간 초과는 0턴이다. 상대는 각각 2,008 µs, 8,367 µs이고 5 ms 넘은 턴이 139턴이다(`cpu.txt`, `check_cpu.py`). v1은 한도 10 ms의 14% 아래만 쓴다.
- 모은 티타늄의 비(우리/상대)는 판 중앙값으로 라운드 50에 1.00, 100에 0.59, 150에 0.45, 200에 0.30이다. 우리가 앞선 판의 수는 라운드 50에 35판 중 19판, 라운드 100에 6판, 라운드 200에 22판 중 2판이다(`economy.txt`). 라운드 200 이후는 살아남은 판만 남아 표본이 줄어든다.

## 뜻(추론)

- 격차는 두 겹이다. (가) 군사: 이른 포탑 공격을 막을 수단이 없다. (나) 경제: 방해가 없는 맵에서도 상대보다 약 25–42% 덜 모은다(oresund 비 0.58–0.75). 그래서 방어만 더해서는 oresund 같은 맵을 이기지 못한다.
- 로컬 상대 풀(시작 봇, 돌격 봇 둘)은 v1을 하나도 이기지 못했다(`loop/releases/001/`). 이 풀로는 상위 팀과의 격차가 보이지 않는다. 로컬 판정이 의미를 가지려면 풀에 더 강한 상대가 있어야 한다.
