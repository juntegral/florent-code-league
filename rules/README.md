# rules/: 규칙 근거 장치

오래 도는 에이전트가 확인하지 않았거나 잘못 기억한 규칙에 기대지 않게 하는 장치다. 설계는 `docs/rules-audit.md` 5절(M1–M4)을 따른다.

| 파일 | 하는 일 |
|---|---|
| `register.jsonl` | 규칙 장부. 사실 한 줄에 id(`R-XXX-NN`), 요소(4-1절의 44개), 문장, 규칙 문서 줄, 문서 상태, 탐침 id, 엔진 상태, 결정 무게 |
| `probes/probes.json`, `probes/bots/`, `probes/maps/` | 탐침 48판의 목록, 봇, 맵. P47의 봇은 `probes/bots/sd_scale/`(빌더 self_destruct의 배율 몫, 논증 12 §16.3). P41–P44의 봇은 `probes/bots/mine_q/`(지뢰 질문 여섯, 노트 `probe-mines-2026-11-26.md`). P45·P46의 봇은 `probes/bots/lau_q/`(런처 질문, 논증 12 §12.10 0). P32·P33의 봇은 `bots/_probe/enemy_core_hp.py`, P34–P37의 봇은 `bots/_probe/los_scale_vision.py`, P38–P40의 봇은 `bots/_probe/spike_conv_scale.py`(probes.json에 레포 경로로 적는다) |
| `probes/out/` | 탐침 실행 기록(명령과 출력). `p32_p33.txt`: P32·P33의 판정과 두 판의 EC 줄. `p34_p37.txt`: P34–P37의 판정과 네 판의 LS 줄. `p38_p40.txt`: P38–P40의 판정과 세 판의 SC 줄, 리플레이 사건. `p41_p44.txt`: P41–P44의 판정과 네 판의 MQ 줄, P20 다시 돌린 줄. `p45_p46.txt`: P45·P46의 판정과 두 판의 LQ 줄, 리플레이 사건 |
| `run_probes.py` | 탐침을 돌려 엔진 동작을 단언한다. 탐침마다 PASS/FAIL과 장부 id를 찍고, FAIL이 하나라도 있으면 1로 끝난다 |
| `lint_citations.py`, `test_lint.py` | 설계 문서의 `doc:N` 인용 검사와 그 시험 |
| `epoch.py`, `epoch.json` | 엔진 판과 규칙 문서 sha256의 기록과 대조 |

## 명령

```
python3 -I -B rules/epoch.py              # 엔진·규칙 문서가 바뀌었나
python3 -I -B rules/run_probes.py         # 탐침 48판(로컬에서 10초 안팎), 리플레이는 임시 폴더에만
python3 -I -B rules/lint_citations.py [FILE ...]   # strategy-v2, design-v0, operations-v1 + FILE
python3 -I -B rules/test_lint.py          # 린트의 단위 시험
```

## 언제 돌리나

- **설계 문서를 확정하기 전**: `lint_citations.py <그 문서>`. (a)·(b)가 0이어야 한다. (b)는 장부가 `contradicts_engine`으로 표시한 줄을 인용한 곳이다. 같은 줄에 그 줄을 다루는 장부 id를 달면 풀린다. (c)는 근거 없이 숫자로 규칙을 말한 줄의 보고이고 종료 코드에 영향이 없다.
- **fcode나 규칙 문서가 바뀌었을 때**: `epoch.py`가 알린다. `run_probes.py`를 돌리고, 장부와 설계 문서의 `doc:N`을 다시 본 뒤 `epoch.py --write`.
- **출시 전**: `epoch.py`와 `run_probes.py`. 낼 봇이 기대는 규칙(예: R-MIN-01 지뢰 보기, R-PIT-01 구덩이 너머 사격)이 PASS인지 본다.

## 장부를 쓰는 법

- 규칙을 말할 때는 장부 id를 단다. 새 사실은 한 줄을 더하고, 탐침으로 봤으면 `probes.json`의 그 탐침 `covers`에도 넣는다. `lint_citations.py`가 장부 자체(값, 요소, 문서 줄, 탐침 연결)도 검사한다.
- `doc_status`: `stated` 문서에 있다, `silent` 문서에 없다(`doc`는 빈 목록), `ambiguous` 모호하거나 문서끼리 어긋난다, `contradicts_engine` 문서가 엔진(또는 맵 풀)과 다르다.
- `engine_status`: `confirmed`, `refuted`, `partly`, `unprobed`. `R-CLM-*`는 원문의 주장을 그대로 적은 줄이다(기대지 말 것). 사실은 notes가 가리키는 id에 있다.
- 탐침은 로컬 fcode 2.6.0의 동작이다. 서버 엔진과 같은지는 보지 않았다(`docs/rules-audit.md` M5).
- 빌더 self_destruct 탐침 P47(2026-11-27, `docs/selection-argument-12.md` §16.3): R-SCALE-06(빌더가 스스로 없어지면 +20이 곧 빠진다: 140 → 120)을 더했다(109줄). 근거는 아직 독립 검토의 로컬 한 판(`experiments/2026-11-27-c1p-review/sd_scale_probe_log.txt`)뿐이라 장부는 `unprobed`다. 짓기 에이전트가 P47을 돌려 PASS하면 `engine` P47, `engine_status` confirmed로 올린다.
- 런처 탐침 P45·P46(2026-11-27, `docs/selection-argument-12.md` §12.10 0): R-LAU-05(런처는 체비쇼프 1, 직교·대각에서만 집고 체비쇼프 2에서는 못 집는다. 런처보다 먼저 태어난 빌더가 곁으로 걸어 들어온 그 라운드에 집는다. 그 런처 팀의 지뢰 위에 던지면 죽는다)를 confirmed로 올렸고, R-LAU-06(지은 라운드에는 런처가 돌지 않고 다음 라운드에 처음 돈다. 그 라운드에 먼저 태어난 빌더가 먼저 비켜서면 못 집는다)을 더했다(108줄).
- 지뢰 탐침 P41–P44(2026-11-26): R-MIN-07(적은 우리 지뢰 칸에 아무것도 못 짓는다, 가시 포함), R-MIN-08(곁에 서는 것은 무해, 칸에 들어서면 40으로 죽는다), R-MIN-09(지뢰를 부수고 같은 라운드에 그 칸에 짓기), R-MIN-10(우리 지뢰가 우리 총포의 줄을 막는다), R-MIN-11(우리 코어가 우리 지뢰 칸에 빌더를 뽑는다)을 더했다(106줄, 엔진 상태 confirmed 95). 아래 수는 그 전(2026-11-22)의 것이다.
- 수(2026-11-22, 99줄): 문서 상태 stated 45, silent 25, ambiguous 19, contradicts_engine 10. 엔진 상태 confirmed 90, partly 4, refuted 2, unprobed 3. 논증 6의 탐침 P-S6-1–3(`docs/selection-argument-6.md` 5.5)으로 R-SPK-05(새 가시는 지은 다음 라운드에 첫 타격), R-MOV-02(빌더는 적 컨베이어 칸에 선다), R-BLD-05(그 칸에서 곁에 짓는다), R-BLD-06(적 컨베이어 칸 위에는 아무것도 못 짓는다), R-SPK-06(우리 빌더가 선 적 건물도 우리 가시에 맞는다), R-SCALE-05(적이 부순 가시의 눈금 몫도 빠진다)를 더했다(P38–P40, `probes/out/p38_p40.txt`). 논증 5의 탐침 P-S5-1–4(`docs/selection-argument-5.md` 5.5)로 R-SEN-03(센티넬은 벽 너머를 친다), R-GUN-02(총포의 줄은 벽에서 멈춘다), R-SCALE-04(적이 부순 건물의 눈금 몫도 빠진다), R-CORE-12(코어 시야는 발자국 기준)를 더하고, R-VIS-03을 고쳐 confirmed로 올렸다(시야보다 큰 dist_sq는 GameError; P34–P37, `probes/out/p34_p37.txt`). 논증 4의 탐침 P-A1·P-A2(`docs/selection-argument-4.md` 5.5)로 R-CORE-10, R-CORE-11, R-HEAL-02, R-HEAL-03을 더하고 R-VIS-02를 confirmed로 올렸다(P32, P33, `probes/out/p32_p33.txt`). 결정 1의 탐침 사실 셋(R-SPK-04, R-BAR-01, R-SPAWN-01; 탐침 D1-01, `run_probes_d1.py`로 따로도 돈다)은 `docs/selection-argument-3.md`를 쓰며 합쳤다.

## 출처

- 씨앗: `docs/rules-audit.md` 3절 R1–R19(R19의 잘린 줄은 R-PIT-03, R-SPK-02, R-AMMO-01의 notes에), 부록 B 39개, 2-2절 2개, `experiments/2026-11-19-rules-replication/verdicts.json` 7개. 겹치는 것은 합쳤다.
- 봇·맵: `experiments/2026-11-19-rules-audit/px`, `maps/`(P01–P07), `experiments/2026-11-19-rules-replication/F1`–`F7`(P08–P24), `bots/_probe/sandbox.py`(P26), `maps/dev/dev_open12.map26`. 새로 쓴 것: `store`(P25, 맵 `wide34`는 `probes/src/mk_wide.py`), `val_*`(P27–P29), `bots/_probe/los_scale_vision.py`(P34–P37, 맵 `los16x12`는 `probes/src/mk_los16.py`의 그림을 공식 맵 편집기로 바꾼 것), `bots/_probe/spike_conv_scale.py`(P38–P40, 맵 `dev_open12`). `probes/src/`의 다른 스크립트는 원래 맵·봇을 만든 스크립트의 사본이다(기록용, 경로가 원래 폴더 기준).
- 감사가 고른 16판 가운데 F 탐침과 겹치는 g6, g7, g8, g9, g10과 첫 실행 셋, g5 표준 모드 폭 2는 다시 돌리지 않는다. 같은 사실을 P16, P15, P08, P20, P12, P06이 본다.
