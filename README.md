# Florent Code League

대회 레포. 규칙은 `docs/florent-docs.md`, 일하는 법은 `CLAUDE.md`.

## 준비

```bash
python3 -m venv .venv
```

```bash
.venv/bin/pip install fcode
```

```bash
.venv/bin/fcode run starter starter maps/dev/dev_open12.map26 --seed 1 --tle 10 --json
```

대회 맵 풀은 로그인한 기계에서 `fcode login` 뒤 `fcode maps sync`로 받는다. 로그인은 같은 기계의 브라우저가 필요하다.

## 상태 (2026-11-19)

- CLI 2.6.0, 대회 맵 풀 15개를 `maps/`에 받아 두었다(고르는 5, 확인용 5, 채점용 5: `harness/pool_split.json`).
- 봇: `bots/v1`이 기준 챔피언이다(`docs/decisions.md`). 하네스 핵심은 `harness/core/`에 들어와 있다.
- 개선 루프(`loop/`, 설계 `docs/loop-v0.md`): 심판·원장·보호 점검·맵 은행·출시 평가가 구현되어 있고 시험 `loop/tests/`가 돈다. 반복은 아직 한 번도 돌지 않았고 첫 출시 평가도 아직 하지 않았다.
- 맵 은행: `maps/bank/` 320개(대회 맵의 크기·대칭·지형을 닮게 찍은 것, `tools/mapgen/gen_bank.py`). 한 변 31–48인 맵이 15%, 고르기 묶음 10개.
