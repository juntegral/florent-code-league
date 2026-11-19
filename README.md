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

- CLI 2.6.0 설치, 시작 봇끼리의 로컬 대전이 개발용 맵 셋에서 돈다(`experiments/2026-11-19-setup/`).
- 대회 맵 풀: 아직 없음(로그인 필요).
- 하네스 핵심: judgment-node-tree에서 구현 중. 끝나면 `harness/core/`로 들여온다.
