# 제출 (사람이 실행)

제출은 로그인이 필요해 사람이 한다. 아래 명령을 레포 뿌리에서, 가상환경을 켠 채로 실행한다.

## 지금 낼 것: `bots/submit_v1` (2026-11-19, v1과 같은 봇)

```bash
git pull --rebase
```

```bash
fcode submit bots/submit_v1
```

`bots/v1/main.py`는 `Player = make_player(...)` 꼴이라 업로드 검사("main.py must define a Player class")에 걸렸다. `bots/submit_v1/`은 같은 코드에 `main.py`만 `class Player(...)` 꼴로 바꾼 것이다. 같은 맵·seed에서 `v1` 대 `v1`, `submit_v1` 대 `v1`, `v1` 대 `submit_v1` 세 판의 결과가 같았다(`fano`, seed 5: 승자 A, 모은 티타늄 7760 대 6980, 건물 33 대 26).

근거:
- 출시 평가 001(`loop/releases/001/table.md`): 봉한 채점용 맵 다섯에서 시작 봇과 돌격형 시험 봇을 상대로 맵 단위 평균 +1.0(모든 쌍 승), 실행 80, 실패한 쌍 0.
- 풀의 고르는 용·확인용 맵 열에서 시작 봇에 50쌍 전승(`experiments/2026-11-19-pool-v1b/`). 멈춤·예외 점검 78판 가운데 걸린 판 0(`experiments/2026-11-19-v1fix/idle_check.txt`).
- 모르는 것: 다른 팀의 봇을 상대로 한 성적(상대 풀에 실제 래더 상대가 없다), 서버 기계에서의 시간 여유(로컬 최대 4 ms 아래).

낸 뒤: `fcode match list --json > loop/ladder/<날짜>.json`을 돌려 `loop/ladder/`를 커밋·푸시하면 루프가 그 결과를 경보와 다음 후보의 재료로 읽는다.

## 규칙

- 출시 평가를 통과한 챔피언만 여기에 적는다. 앞서 낸 봇이 래더에서 판 수를 채우기 전에는 새로 적지 않는다(`docs/loop-v0.md` 4절).
