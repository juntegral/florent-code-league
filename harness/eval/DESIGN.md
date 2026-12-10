# judge (`eval BASE HEAD`) 설계

이 폴더는 "HEAD 커밋의 봇이 BASE 커밋의 봇보다 강한가"를 정하는 판정 명령의 게임 무관 핵심이다. 게임별 부분은 어댑터
(`adapter.py`의 `Adapter`를 잇는 클래스) 하나가 맡고, 대회 레포가 핵심의 사본(`harness/eval/`)과 어댑터를 둔다.
첫 어댑터는 Florent(`juntegral/florent-code-league`의 `tools/eval/florent.py`, 진입점 `tools/eval/eval.py`)다.
기준 문서: `MIT-PREP.md` A3·A5·A18·A20·A23, `SCAFFOLD-NOTES.md` 11·13절, `harness/core_spec.md`.

표준 라이브러리만 쓴다(Python 3.10 이상). 실행 예(Florent 레포에서):

```
python3 -I tools/eval/eval.py HEAD:bots/v15 HEAD:bots/v16            # BASE HEAD
python3 -I tools/eval/eval.py HEAD~3 HEAD --ref v110tag:bots/v15 -j 3  # 기준판과 견주기
python3 -I tools/eval/eval.py keys                                    # 도구 키와 신뢰 상태
python3 -I tools/eval/eval.py sameplay OLD_KEY                        # 옛 캐시 되살리기 시험
```

## 1. 후보는 커밋에서만 (`tree.py`)

- 후보는 `REV` 또는 `REV:PATH`(git 문법). `PATH`가 없으면 어댑터의 `default_bot_path`.
- `git rev-parse --verify REV^{commit}`로 커밋을 고정하고, `git cat-file -t`가 tree인지 본다.
- `git archive --format=tar <commit> -- <path>`로 **봇 경로만** 꺼낸다. 판정기·어댑터·엔진·지도는 판정기를 돌리는 체크아웃의
  것이다. 그래서 후보 커밋은 판정을 바꿀 수 없다.
- 꺼낸 파일을 해시한다(작업 트리도 git tree id도 아님): 상대 경로, 종류, 길이, 바이트의 sha256. 종류는 f(파일), x(실행 파일),
  l(심볼릭 링크: 파일을 가리키든 폴더를 가리키든 링크 글자만, 따라가지 않음), d(빈 폴더)다. 무엇이 든 폴더는 그 안 항목의 경로가
  이미 드러내므로 따로 넣지 않는다. 그래서 빈 폴더와 폴더 링크가 없는 tree의 해시는 이 두 종류를 넣기 전과 같다
  (2026-12-10 독립 검토: 처음 구현은 폴더 링크와 빈 폴더를 건너뛰었다).
  그 뒤 `adapter.prepare`(빌드), 그다음 `builds/<hash>`로 `os.rename`(원자적; 먼저 놓인 것이 이긴다). 있는 빌드 폴더는 완성본이다.
- 작업 트리의 고치지 않은 변경은 후보가 될 수 없다. 시험하려면 커밋한다(대회 레포의 "비교는 커밋끼리" 규칙과 같음).

## 2. 어댑터와 단위

### 2.1 어댑터 약속 (`adapter.py`)

어댑터는 선언만 한다: `spec()`이 `GameSpec`(명령 줄, 환경, 작업 폴더, 제한 시간, 읽어 올 파일)을 돌려주고 `parse()`가
`RunResult`를 `Outcome`(승자 A/B/draw 또는 오류, 판 전체 기록의 digest, 시간 사건 수)으로 바꾼다. 프로세스 관리(병렬, 시간
초과, 죽이기)는 러너가 한다. 이렇게 나눠야 원격 러너가 같은 `GameSpec`을 돌릴 수 있다(6절).
그 밖의 약속: `engine_identity()`, `source_files()`, `maps()`, `game_params()`, `time_sensitive`, `may_vary(bot_dir)`, `ledger_path()`.

### 2.2 단위: 지도 한 장 = 자리 바꾼 짝 하나

- 지도 하나에서 HEAD가 1번 자리와 2번 자리를 한 판씩, **같은 시드**로 둔다. 두 판의 HEAD 점수 합(0, .5, 1, 1.5, 2)이
  단위 결과다. 자리 이점과 지도 치우침이 짝 안에서 지워진다(`MIT-PREP.md` A3, `SCAFFOLD-NOTES.md` 11절).
- 한 실행 안에서 지도는 되풀이하지 않는다. 지도가 떨어지면 "undecided (map cap)"으로 멈춘다(exit 2).
  어댑터가 지도를 하나도 내지 않으면 판정이 아니라 고장이다(exit 3, 8절).
- 같은 내용의 지도 파일은 하나로 센다(내용 해시로 중복 제거).

### 2.3 지도 순서

지도 순서는 `sha256(order_salt + 지도 sha)`로 정한다(`judge.map_units`). 기본 salt는 빈 문자열.
- 앞쪽 어느 구간도 지도 묶음 전체에서 고르게 섞인 표본이다(파일 이름 순서라면 bank의 같은 생성기 지도가 몰린다).
- 다시 돌리면 같은 지도를 같은 순서로 만나므로 캐시가 그대로 맞는다.
- salt를 바꾸면 다른 순서가 된다(같은 비교를 독립 표본으로 다시 보고 싶을 때).

### 2.4 Florent 지도가 적은 문제

Florent 생성 지도는 `maps/bank` + `maps/dev` 349장이다(`tools/eval/florent.py` `maps()`). MIT 기준(A18, 2–3천 판)에 견주면 적다.
정한 것:
1. 349장을 모두 쓰고, 떨어지면 undecided로 멈춘다. 지도를 되풀이하면 짝이 독립이 아니게 되어 GSPRT의 전제가 깨진다(추론).
2. 그래서 elo1을 지도 수에 맞춰 정한다(4.2절: Florent 기본 50).
3. 더 작은 차이를 가려야 하면 지도를 더 만든다(`tools/mapgen`). 지도 묶음이 바뀌면 같은 지도 sha의 캐시는 그대로 쓰이고 새 지도만 둔다.
   지도 추가는 따로 커밋한다(판정 규칙이 아니라 표본을 늘리는 일).
4. 시드를 바꿔 같은 지도를 다시 쓰는 일은 하지 않는다. 같은 지도의 두 시드는 상관이 커서 독립 단위로 셀 수 없다(추론, 측정 안 함).

## 3. 통계: 짝 단위(펜타노미얼) 정규화 Elo GSPRT (`gsprt.py`)

### 3.1 출처

- 식은 Fishtest 소스에서 가져와 다시 구현했다(코드를 베끼지 않음, SciPy 없음).
  - `https://raw.githubusercontent.com/official-stockfish/fishtest/master/server/fishtest/stats/LLRcalc.py`
    (2026-12-10 받음, sha256 `6e2cc30a55da03233e82d4ef97f1aa50118ce6732d11d8d3a756a656f5eecb94`):
    `LLR_normalized`, `MLE_t_value`, `secular`, `results_to_pdf`, `regularize`, `LLR_normalized_alt`.
  - 같은 폴더 `stat_util.py`(sha256 `afc26c36cc6b295114e19a9869e4bc20cd1ded946234a9d92324708c369c804e`): `SPRT`의 경계.
  - 같은 폴더 `sprt.py`(sha256 `f638a60b2454fc5288e4dfc4b80c72989de8a28719919bcbe2ab963e68844313`).
- 그 함수들이 기대는 원문: M. Van den Bergh, "Normalized Elo — practical considerations"(`normalized_elo_practical.pdf`, 4.1·4.2절)와
  "GSPRT approximation"(`GSPRT_approximation.pdf`). **원문 미확보**: 받을 곳(hardy.uhasselt.be)이 이 환경의 네트워크에서 막혔고(403),
  다른 곳을 찾지 않았다. 그래서 식의 근거는 위 Fishtest 소스이고, 논문과의 대조는 하지 않았다.
- Fishtest 원본과 수치를 맞춰 보는 시험(그쪽 코드를 SciPy로 돌림)은 이 세션의 권한 판정에서 막혀 하지 않았다. 대신
  `tests/test_eval.py`의 속성 시험이 MLE를 따로 검증한다: 같은 t 값을 갖는 무작위 분포 어느 것도 MLE보다 우도가 높지 않다.

### 3.2 식

단위 결과는 칸 번호 i = 0..K−1, 값 a_i = i/(K−1) ∈ [0,1].
- 바로 견주기 K = 5: LL, LD, WL+DD, DW, WW.
- `--ref` K = 9: (HEAD의 짝 점수 − REF의 짝 점수)를 −2..2에서 0.5 간격으로.

경험 분포 p̂(빈 칸에 REG_EPS)를 두고, t = (μ − 1/2)/σ.
- 가설 H0: t = t0, H1: t = t1, 여기서 t_unit = nElo / (800/ln 10) · √g, g = 단위의 판 수(짝이면 2). Fishtest의 펜타노미얼 규칙과 같다.
- 각 가설 아래에서 t를 그 값으로 묶은 최대우도 분포 p⁽ʲ⁾를 구한다(`mle_t_value`: 고정점 반복, 안쪽은 secular 방정식을
  (−1/max h, −1/min h) 구간에서 이분법으로 풂. h_i = a_i − μ − t·σ 꼴).
- LLR = N · Σ p̂_i · ln(p⁽¹⁾_i / p⁽⁰⁾_i). (`llr`)
- 경계는 Wald의 식: 아래 ln(β/(1−α)), 위 ln((1−β)/α). LLR ≤ 아래 → H0, ≥ 위 → H1.
- `llr_alt`(닫힌 꼴 근사 N·(t1−t0)·(2t̂ − t0 − t1)/2 꼴)는 대조용으로만 둔다. 한쪽으로 쏠린 자료(모두 WW)에서는 근사가 무너져
  몇 짝 만에 H1을 내므로 판정에 쓰지 않는다. 정확한 GLR은 단위 하나가 올리는 LLR에 상한이 있다
  (예: 모두 WW 20짝 LLR 2.639, 23짝 3.035; 위 경계 2.944. `tests/test_eval.py`).

### 3.3 순서

결과는 **보낸 순서**(지도 순서)로 센다. 완료 순서는 무시한다. 판정은 "앞에서부터 빠짐없이 끝난 단위"에만 의존한다.
그래서 판정과 LLR 수열은 일정·병렬 수와 무관하다(인수 시험 c). LLR은 MIN_PAIRS 이후 단위마다 계산해 `llr_sequence`에 남긴다.

### 3.4 분산 정칙화 REG_EPS = 1e-3

빈 칸에 1e-3을 넣는다(Fishtest `regularize`와 같은 값). 까닭: 모든 단위가 한 칸이면 σ = 0이라 t가 정의되지 않는다.
작은 값이면 자료가 많아질수록 영향이 사라지고, 위 3.2의 정확한 GLR에서는 이 값이 판정을 "확실해 보이게" 만들지 않는다
(단위당 LLR 상한). 같은 값을 쓰면 Fishtest와 맞춰 볼 수 있다.

## 4. 상수와 그 까닭

### 4.1 alpha = beta = 0.05

Fishtest의 기본값이다(`stat_util.SPRT`의 alpha·beta 기본, 위 3.1 소스). 판정 하나가 커밋 하나를 받을지 정하므로 양쪽 실수를
같은 무게로 둔다. 경계 ±2.944.

### 4.2 elo0 = 0, elo1 = 어댑터 기본(Florent 50)

- elo0 = 0: H0은 "HEAD가 더 강하지 않다". 받아들이는 기준이 "나빠지지 않음"이 아니라 "나아짐"이다(`MIT-PREP.md` A18).
- elo1은 지도 수가 정한다. `oc_sim.py`로 349장 한도에서 작동 특성을 쟀다(`results/oc_sim.txt`, 모형 숫자, 300회).
  - 짝 분포 모양 둘: paired [.05,.10,.70,.10,.05](같은 지도에서 양쪽이 같이 이기고 지는 꼴), wide [.15,.15,.40,.15,.15]. 지수 기울이기로 목표 nElo를 맞춤.
  - elo1 50: paired P(H1|0) .020, P(H0|50) .037, 미결 .037/.033, 평균 131/134 단위. wide 미결 .043/.073.
  - elo1 40: 미결 .117–.167. elo1 60: 미결 ≤ .003이지만 더 거칠다.
  - **정한 것: 50** = 격자 안에서 두 가설·두 모양 모두 미결 ≤ 10%인 가장 작은 값.
  - A18의 +35/+14는 이 지도 수로는 대개 미결로 끝난다(elo1 35 wide 미결 28%, elo1 25 paired 64%; 부분 실행).
  - 지도가 늘면 같은 스크립트로 다시 정한다: `python3 -I eval/oc_sim.py --cap <지도 수> --elo1 ...`(`harness/`에서).

### 4.3 같은 판끼리(identical copies)

같은 봇끼리는 짝마다 WL+DD로 모이고(같은 tree면 같은 물리 판이 하나라 두 자리 판이 짝을 이룸, 5.2절) LLR이 내려가 H0이 된다.
Florent에서 73짝(인수 시험 a). 가짜 엔진 시험은 150단위 안팎이라 시험 지도를 200장 둔다(`tests/test_eval.py N_MAPS`).

### 4.4 MIN_PAIRS = 20

20단위 전에는 판정하지 않는다. 까닭: 지도 묶음이 고르지 않을 때(생성기별로 성격이 다름) 처음 몇 지도에 판정이 매이지 않게 하려는 것.
oc_sim에서 0/10/20은 1종 오류가 같았다(.047/.050/.047, wide, elo1 50) — iid 모형에서는 비용이 없다. 한쪽으로 쏠린 결과에서만
실제로 걸린다(정확한 GLR이 모두 WW에서 23짝에 위 경계를 넘으므로 20은 거의 걸리지 않음). 참고 구현의 값과도 같다.

### 4.5 ATTEMPTS = 2, 오류 문턱

- 오류 난 판(엔진 비정상 종료, 시간 초과, 해석 실패)은 한 번 더 둔다. 두 번째도 실패하면 그 실행은 broken(exit 3)이다.
  즉 **지속 오류의 허용 비율은 0**이다. 까닭: 오류 판을 빼고 세면 어느 쪽 봇이 오류를 내는지에 따라 표본이 치우친다. 한 번의
  재시도는 일시적인 기계 문제(메모리, 다른 에이전트의 부하)를 흡수한다.
- 오류 판·중단된 판은 캐시에 넣지 않고 진 판으로 세지 않는다(`cache.put`이 오류 항목을 거부).
- 봇이 시간 한도를 넘는 일(TLE)은 오류가 아니라 게임 규칙 안의 사건이다. 엔진이 처리하고 결과에 들어간다. 그 수는 `time_events`로 남긴다.

### 4.6 제한 시간과 일꾼 수

- 판 하나의 제한 시간은 어댑터가 엔진 상수로 정한다. Florent: MAX_TURNS × 2 × MAX_TEAM_UNITS × TLE = 1000초
  (`_types.py`에서 읽음; 모든 유닛이 모든 차례에 한도까지 쓰는 최악).
- 일꾼 기본값 nproc − 1: 한 코어는 오케스트레이터(판정기 자신과 메인 세션)에 남긴다. `-j`로 바꾼다.

## 5. 캐시와 같은 판 장부 (`cache.py`, `judge.py`)

### 5.1 도구 키

tool key = sha256(엔진 정체, 핵심 소스 해시, 어댑터 소스 해시)[:24].
- Florent 엔진 정체: fcode dist-info 이름과 그 `METADATA`의 `Version`, fcode 패키지 모든 파일의 sha256(`__pycache__` 제외),
  venv python의 `sys.version` 전체와 그 실행 파일(실제 경로) 바이트의 sha256. 봇은 그 python에서 돌고 차례 시간은 CPU 시간이므로
  인터프리터가 바뀌면 판이 바뀔 수 있다(2026-12-10 독립 검토: 처음에는 실행 파일 이름만 넣어 3.13.x 사이 갱신을 못 봤다).
- 바이트 하나만 바뀌어도 새 키다. 새 키는 빈 폴더로 시작하고 옛 폴더는 **비켜 둔다**(지우지 않고 읽지 않음).

### 5.2 판 키

game key = sha256(A 자리 tree, B 자리 tree, 지도 sha, 시드, 엔진 설정). 캐시 주소는 `games/<tool key>/<game key>.json`이라
  요구된 캐시 키(엔진, 판정기·어댑터 소스, BASE tree, HEAD tree, 지도, 시드, 자리)를 모두 담는다.
- tool key를 game key 밖(폴더)에 두는 까닭: 같은 물리 판을 신뢰된 옛 키 폴더에서 같은 이름으로 찾기 위해서다.
  처음 구현은 tool key를 game key 안에 넣어, 같은 판 시험으로 옛 키를 믿게 된 뒤에도 옛 판을 하나도 찾지 못했다
  (인수 시험 e의 첫 실행에서 발견: 신뢰 뒤 v15/v16 40판을 다시 둠. 단위 시험은 새 키로 둔 판을 다시 읽어 이 결함을 놓쳤고,
  지금은 캐시 사본에서 같은 판 시험 뒤 판 0개를 두는지 본다).
- BASE ≠ HEAD이면 (BASE, HEAD, 자리)와 같은 뜻이다.
- `eval X Y`, `eval Y X`, `--ref`가 같은 물리 판을 나눠 쓴다.
- BASE = HEAD(같은 tree)이면 두 자리가 같은 물리 판 하나가 된다. 그러면 짝은 A가 이기든 B가 이기든 WL 또는 DD이고,
  같은 판끼리 시험이 H1을 낼 수 없다(인수 시험 a).

### 5.3 같은 판 장부(same-play ledger)

- 장부는 대회 레포의 JSONL 파일(Florent `tools/eval/same-play.jsonl`, `--ledger`로 바꿈)이고 어느 해시에도 들어가지 않는다.
- `sameplay OLD_KEY`가 옛 키의 판을 지금 도구로 다시 둔다.
  - 판은 둘로 나뉜다. **재현 가능**: 엔진이 시간에 민감하지 않거나, 두 봇 모두 `may_vary`가 거짓이고 시간 사건이 0인 판.
    **부하 민감**: 나머지.
  - 재현 가능한 판에서 sha256(game key) 순서로 앞의 `--sample`개를 다시 둔다. 부하 민감 판은 `--noisy`개만
    다시 두고 보고만 한다. 재현 가능 여부는 판이 기록될 때의 `load_sensitive`와 **지금 어댑터의** `may_vary`를 함께 본다
    (`may_vary` 규칙이 넓어지면 옛 판도 새 규칙으로 다시 나뉨).
  - `--sample` 기본값 SAMEPLAY_SAMPLE = ⌈ln β / ln(1 − α)⌉ = ⌈ln .05 / ln .95⌉ = 59(정리, `judge.py`에서 계산).
    뜻: 재현 가능 판의 α(5%) 이상을 바꾸는 도구 변화를 1 − β(95%) 이상의 확률로 잡는다. α를 쓰는 까닭: 판정이 이미 받아들이는
    잘못의 비율보다 적은 판만 바꾸는 변화라면 놓쳐도 판정의 오류율 크기를 넘지 않는다(추론). 앞 구현의 60은 까닭이 적혀 있지
    않았다(2026-12-10 독립 검토). 재현 가능 판이 59보다 적으면 있는 만큼 두고, MIN_SAMEPLAY 아래면 믿지 않는다.
  - 신뢰 조건: 옛 키 ≠ 지금 키, 다시 둔 재현 가능 판이 **모두** 승자와 판 전체 digest까지 같음, 오류 0, 그런 판이 MIN_SAMEPLAY 이상.
  - 결과가 어떻든 장부에 한 줄: old, new, checked, identical, trusted, tally, workers, how(무엇을 어떻게 봤나), differences.
- MIN_SAMEPLAY = 30: 30개 중 어긋남 0이면, 바뀐 도구가 판을 바꾸는 비율이 10%를 넘을 확률은 0.9³⁰ ≈ 4%다(정리).
  Florent에서 잰 부하 잡음(-j 3에서 승자 뒤집힘 3/42 ≈ 7%, 7절)과 같은 크기의 변화를 놓치지 않을 만큼이다.
- 신뢰는 이어진다: new가 old를 믿고 newer가 new를 믿으면 newer는 old도 읽는다(`trusted_keys`). 읽는 순서는 지금 키가 먼저다.
- **신뢰의 폭은 시험한 폭과 같다.** 같은 판 시험은 재현 가능한 판(카나리아 짝 같은)으로만 신뢰를 얻으므로, 옛 키 폴더에서는
  재현 가능한 판만 꺼낸다(`GameCache.get(key, old_ok)`): 지금 어댑터가 두 봇 모두 `may_vary` 거짓으로 보고(`old_ok`),
  그 항목이 `load_sensitive` 거짓으로 기록된 판. 나머지(v15/v16처럼 `get_cpu_time_elapsed`를 읽는 봇의 판)는 옛 키에서는
  못 찾은 것으로 치고 새로 둔다. 까닭: 엔진의 시간 재기가 바뀌는 변화는 시계를 읽지 않는 카나리아 판을 바꾸지 않고도
  v15/v16 판을 바꿀 수 있다. 처음 구현은 믿게 된 옛 폴더의 모든 판을 돌려주었다(2026-12-10 독립 검토, 시험
  `test_old_key_serves_only_reproducible_games`).
- 재현 가능한 판이 없으면 아무것도 믿지 않고 exit 2를 낸다. 그래서 어댑터는 **카나리아 짝**을 둔다
  (Florent: `tools/eval/fixtures/idle` 대 `tools/eval/fixtures/walker`, 시계를 읽지 않고 고정 시드의 자체 난수만 씀).
  도구를 바꾸기 전에 그 짝을 한 번 돌려 두면 옛 키에 재현 가능한 판이 생긴다.

### 5.4 `--ref REV`

- REF 대 BASE 판도 두고, 단위 결과는 (HEAD 짝 점수 − REF 짝 점수)의 9칸이다.
- **눈금(유도, 정리).** 한 판의 점수 X ∈ {0, ½, 1}, BASE 상대 평균 m, 표준편차 σ, 한 판의 t = (m − ½)/σ, nElo = (800/ln 10)·t.
  - 바로 견주기: 단위 = g판의 점수 합 S, a = S/g ∈ [0,1]. 판이 독립이면 E[a] − ½ = m − ½, Var(a) = σ²/g, 그래서
    t_unit = √g · t_game(Fishtest 펜타노미얼 규칙, g = 2에서 √2).
  - `--ref`: D = S_H − S_R ∈ [−g, g], a = (D + g)/(2g) ∈ [0,1]. HEAD와 REF가 각자 g판을 독립으로 두고 σ_H = σ_R = σ이면
    E[a] − ½ = (m_H − m_R)/2, Var(a) = 2gσ²/(2g)² = σ²/(2g).
    그래서 t_unit = ((m_H − m_R)/2)/(σ/√(2g)) = √(g/2)·(m_H − m_R)/σ = √(g/2)·(t_H − t_R).
  - 보고할 양은 HEAD의 REF 대비 우위 nElo_H − nElo_R이므로 `--ref`의 눈금은 √(g/2)(g = 2에서 1)이다(`gsprt.unit_scale`).
    처음 구현은 바로 견주기의 √g = √2를 그대로 써서, 독립인 REF·HEAD에서 보고한 nElo가 참 우위의 1/√2 ≈ 0.707배였고
    elo1도 그만큼 큰 차이를 뜻했다(2026-12-10 독립 검토). 시험 `test_ref_mode_reports_the_true_edge`가 알려진 우위(REF를 HEAD의
    거울로 두어 σ가 같음)에서 정확한 분포와 2만 단위 모의로 이를 확인한다.
  - 바로 견주기의 √g와 같은 관례다: 같은 지도에서 HEAD 판과 REF 판이 함께 움직이면(지도 효과) Var(D)가 작아져 t_unit이
    더 커진다. 이것은 짝 짓기의 이득이며, 펜타노미얼 nElo가 같은 지도 상관을 이득으로 담는 것과 같다.
  - σ_H ≠ σ_R이면 t_unit은 (m_H − m_R)/√((σ_H² + σ_R²)/2)에 √(g/2)를 곱한 것이 되어 t_H − t_R과 조금 다르다(근사, 두 봇이
    가까우면 차이 작음).
- 같은 elo1에서 `--ref`는 바로 견주기보다 단위 t가 1/√2이라 결정에 대략 두 배 단위가 든다(추론, 1/t² 비례). oc_sim은 5칸만
  잰다. 9칸 작동 특성은 재지 않았다(10절).
- REF 판은 game key가 같으면 캐시에서 다시 쓴다. 기준판을 여러 후보와 견줄 때 REF 쪽 판을 한 번만 둔다.
- 한계: 부하 민감 엔진에서는 다른 부하에서 둔 REF 판과 섞인다(7절, 열린 문제).

## 6. 러너와 병렬 (`runner.py`)

- 인터페이스 다섯: `submit(job_id, spec)`, `submit_value(job_id, v)`, `get(timeout)`, `cancel_all()`, `close()`.
- `LocalRunner`: 스레드 N개, 판마다 자식 프로세스 하나(`start_new_session=True`, 끝낼 때 프로세스 묶음에 SIGKILL).
  끝나면 scratch에서 읽을 파일을 모으고 scratch를 지운다.
- 판정기는 보낸 순서대로 최대 N개를 띄워 두고, 받은 결과는 그 단위의 자리에 꽂는다(3.3절).
- `--debug-delay SEC --debug-seed N`: 결과(캐시 적중 포함)를 무작위로 늦춰 완료 순서를 섞는다. 시험용.
- 원격 러너(다른 클라우드 세션)는 같은 다섯 호출을 구현하면 된다. **이번에 짓지 않았다.**
- 취소 경합: 일꾼이 "취소됨" 표시를 본 뒤 프로세스를 띄우기 전에 `cancel_all`이 오면, 그 프로세스는 취소 목록에 없다.
  그래서 띄운 직후 잠금 안에서 다시 보고 취소됐으면 바로 죽인다. 처음 구현은 이때 `close()`가 판 하나의 제한 시간(Florent 1000초)까지
  기다릴 수 있었다(2026-12-10 독립 검토, 시험 `test_cancel_race_kills_the_new_game`).
- SIGINT·SIGTERM: 표시를 세우고, 돌던 판을 죽이고(캐시에 넣지 않음), exit 2로 끝낸다. 다시 돌리면 캐시에서 이어 간다(인수 시험 d).

## 7. Florent 병렬 비결정성 (측정, 대회 레포 `experiments/2026-12-10-judge/`)

- 엔진은 차례 시간을 스레드 CPU 시간으로 잰다(10 ms). `bots/v15`·`bots/v16`은 `get_cpu_time_elapsed`를 읽어 계산량을 정한다.
  그래서 같은 시드라도 기계 속도에 따라 다른 판이 된다.
- `load_determinism.py`: v16 대 v15, dev 지도 8장 × 두 자리, 시드 1.
  - 혼자(p1a, p1b), 4병렬(p4), 8병렬(p8). 시간 초과(TLE) 판은 0/2/0/4, 판당 평균 벽시계 8.8/14.9/9.3/52.9초.
  - 기록이 다른 판: p1a vs p1b 4/16(혼자끼리도 다름, TLE 없음), p1a vs p4 5/16, p1a vs p8 7/16. 승자는 모두 같았다.
- 판정기 두 번(-j 3, 다른 캐시)으로 v15 대 v16: 공통 42판 중 **승자 뒤집힘 3판**(모두 TLE 있음, 큰 지도) + 기록만 다른 판 19.
- `bots/starter`는 시계를 읽지 않지만 시드 없는 모듈 `random`을 써서 42판 digest가 모두 달랐다(승자는 같음).
  그래서 Florent `may_vary`는 시계 읽기와 시드 없는 모듈 난수(`random.shuffle` 등, `from random import`)를 모두 잡는다.
- 처리:
  1. 캐시 항목마다 `load_sensitive`와 그때의 부하를 남긴다(`recorded`: 일꾼 수 `workers`, 띄울 때 돌던 판 수 `inflight_at_start`,
     띄울 때와 끝날 때의 load1 `load1_at_start`·`load1`, 벽시계 `wall_s`, 시각). 부하는 판 키에 넣지 않는다(알려진 한계):
     같은 판을 부하별로 따로 저장하면 캐시가 거의 맞지 않는다. 대신 나중에 이 기록으로 부하가 높았던 판을 걸러 낼 수 있다.
  2. 같은 판 신뢰는 재현 가능한 판에만 기댄다(5.3절). 부하 민감 판의 어긋남은 보고만 한다.
  3. 결과 파일에 `time_event_share`(시간 사건이 있는 판의 비율)와 `load1_while_playing`을 남겨, 부하가 판정에 섞였을 정도를 본다.
  4. 부하 민감 판의 캐시는 "그 부하에서 둔 표본 하나"로 쓴다. 같은 판을 다시 두어도 다른 결과가 나올 수 있으므로,
     캐시 재사용은 그 표본을 다시 쓰는 것이다(판정의 독립성은 지도 단위로 지켜짐, 추론).
- MIT Battlecode는 바이트코드를 세므로 결정적일 것이다(미확인). 그 어댑터는 `time_sensitive = False`로 두면 모든 판이 재현 가능 판이 된다.

## 8. 종료 코드와 결과 파일

- 0 = H1(HEAD가 더 강함), 1 = H0, 2 = 미결(짝 한도, 지도 한도, 중단, 같은 판 시험의 표본 부족), 3 = 고장(빌드 실패, 리비전 오류,
  엔진·도구 오류의 재시도 실패, 지도 0장, 명령 줄 오류, 어댑터 준비 실패, 그 밖의 모든 예기치 않은 예외).
- 0/1/2는 실제 판정에만 쓴다. 까닭: 호출하는 쪽(고리 스크립트)이 exit 1을 "H0, 커밋 버림"으로, 2를 "미결, 판을 더"로 읽는다.
  처음 구현은 루프 안의 OSError(`adapter.spec`, scratch 만들기, `cache.put`)와 어댑터 준비 실패가 traceback과 exit 1(= H0)로,
  argparse 오류가 exit 2(= 미결)로, 지도 0장이 "map cap" exit 2로 끝났다(2026-12-10 독립 검토).
  지금은 `judge.main`이 모든 예외를 잡아 stderr에 한 줄 이유를 쓰고 3을 낸다. argparse의 `error`도 3으로 바꾼다(`-h`는 0).
  어댑터는 객체 대신 만드는 함수로 넘길 수 있고, 그러면 준비 실패도 3이 된다(Florent `eval.py`가 이렇게 넘김).
  인자 검사: `-j ≥ 1`, α·β ∈ (0,1), elo1 > elo0, `--max-pairs`가 0이 아니면 `--min-pairs` 이상(아래면 결코 판정하지 못함).
- 결과 JSON(기본 `<cache>/results/<utc>-<head8>-vs-<base8>.json`, `--out`으로 바꿈):
  verdict, exit, reason, base/head/ref(spec, commit, tree, may_vary), tool_key, trusted_keys, set_aside,
  test(elo0, elo1, alpha, beta, min_pairs, max_pairs, reg_eps, 경계), pairs, counts(칸별 짝 수), llr, llr_sequence, estimate(nElo ± 근사),
  games(played, cache_hits, retries, time_event_games), wall_s, games_per_min, load1_while_playing, pairs_by_map, time_event_share.

## 9. 시험

- 단위 시험: `cd harness && python3 -I -m unittest discover -s eval/tests -t .` (가짜 엔진 `tests/fake_engine.py`, 지도 200장).
  출력은 `results/unit_tests.txt`.
- 작동 특성: `results/oc_sim.txt`.
- Florent 인수 시험 a–g: 대회 레포 `experiments/2026-12-10-judge/acceptance.sh SCRATCH [구역 글자]` → `acceptance.out`
  (g는 종료 코드 3과 어댑터 시험). 2026-12-10 독립 검토 뒤의 싼 시험 a·b·d·g는 `acceptance-review.out`.
- Florent 어댑터 시험(`may_vary` 규칙, 카나리아 짝이 재현 가능으로 남는지): 대회 레포 `python3 -I tools/eval/test_florent.py -v`.

## 10. 열린 문제

1. Florent 판은 혼자 돌려도 재현되지 않는다(시계를 읽는 봇). 부하 민감 판의 캐시는 표본일 뿐이다(7절).
2. 기계 전체의 판 자리 잠금(A20)이 없다. 다른 에이전트의 판과 겹치면 TLE가 늘어 v15/v16 같은 봇의 판이 달라진다.
3. `--ref`는 서로 다른 부하에서 둔 판을 섞을 수 있다.
4. elo1 50은 거칠다. 작은 개선을 가리려면 지도를 늘린다(2.4절).
5. 인수 시험 c는 실제 자료에서 LLR 수열 길이가 짧다(20짝에 끝남). 긴 수열은 가짜 엔진 단위 시험이 덮는다.
6. 원격 러너는 짓지 않았다.
7. Van den Bergh 원문 미확보, Fishtest 수치 대조 미실행(3.1절).
8. `--ref`(9칸)의 작동 특성은 재지 않았다. 같은 elo1이면 바로 견주기보다 단위가 대략 두 배 든다(5.4절).
9. 부하는 판 키 밖이다. 걸러 내기는 기록(7절 1)만 두고 짓지 않았다.
