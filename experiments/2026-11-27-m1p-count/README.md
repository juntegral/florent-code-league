# M1′ 먼저 세기 (논증 11 §15)

2026-11-27. 논증 에이전트(Opus). **사실과 수만** 적는다. 판정은 `docs/selection-argument-11.md` §15에 있다. `bots/`, 서버, 티켓은 건드리지 않았다. 리플레이는 레포 밖 스크래치에 있다(`$FLORENT_SCRATCH` = 스크래치 `florent`, 그 옆 `arg11mat/`, 재료 `experiments/2026-11-27-arg11-material/README.md` 0절과 같음).

거름: 읽는 창은 셋이다. PKG2 서버 35판(`common27.load27`), v20 holdn 35판(`common9.load9`, arm holdn), 재료의 (ㄱ) 로컬 판(`runs_g`, 스크래치 `arg11mat/g`)이다. 판마다 `holdout`(두 팀 id)과 금지 맵(채점 다섯 + lofoten, samso, inari)을 단정했고, 해독 전에 `graphfeat.refuse_holdout`를 거쳤다. `ops/cache/match_info*`는 출력하지 않는다. 이어짐의 참값은 graphfeat 흐름 그래프에서 코어에 닿는 하베스터 칸이다(그 라운드 턴 뒤 상태, lever26 정의).

| 스크립트 | 출력 | 내용 |
|---|---|---|
| `m1p_count.py` | `m1p_count.md`, `m1p_count.json` | A: (ㄱ) 막힘 18건의 문 라운드 이어짐, 문을 지난 것과 비용 빗나감. B: PKG2 서버 판의 고리 하베스터 131의 문 통과, 고리 다 선 것, 가시 죽음 갈래, e13. C: v20 창의 켜짐 하한. D: 켜짐 띠(이항 아래 2.5%) |
| `cut_timing.py` | `cut_timing.md`, `cut_timing.json` | (ㄱ) 18건의 팔·바탕 마지막 이어진 라운드, r_place와 견줌, 끊은 가시(체비쇼프, PUPPET_RETRY, 팔에만 있음) |
| `stranded.py` | `stranded.md`, `stranded.json` | 가시에 죽은 Ti 하베스터가 가시가 서기 직전에 이어져 있었나(v20 창, PKG2 서버, 비오레순) |
| `strand_dist.py` | `strand_dist.md` | 태어날 때 이어진 Ti 하베스터의 끊김·가시 죽음을 장소(코어 시야 안 / 밖)로 |
| `a_vision.py` | `a_vision.md` | (ㄱ) 18건의 장소와 비용 빗나감 |
| `a_place.py` | `a_place.md` | (ㄱ) 18건에서 바탕의 하베스터가 가시가 서기 직전 이어졌나와 비용 빗나감 |
| `e13_trace.py` | `e13_trace.md` | e13 장면(Erebus hallands, 광석 (13, 5))의 DL 줄, 8 이웃의 건물 내력, 짓기, 사격 |

명령 줄은 각 `.md` 맨 위에 있다(`FLORENT_SCRATCH=<scratch>/florent python3 -I experiments/2026-11-27-m1p-count/<script>.py > ...`). `m1p_count.py`가 먼저 돈다. `a_vision.py`, `a_place.py`는 그 json을 읽고, `a_vision.py`는 `cut_timing.json`도 읽는다. 실패한 명령(`EXIT n`)은 0건이다.

## 방법과 해석(셈이 정하지 않아 고른 것)

- **문 라운드의 대리량.** 고리의 첫 걸음·짓기·기다림 줄(`ring job` kind ≠ early)의 라운드가 그 하베스터가 선 뒤에 있으면 그 라운드를 쓴다. 없으면 태어난 라운드를 쓴다. 그 라운드나 다음 라운드에 이어져 있으면 문을 지난 것으로 셌다. M1′의 실제 문(일의 줄이 다 선 뒤)은 이보다 늦을 수 있다(§15.8 2회차 2).
- **(ㄱ) 비용 수**는 재료 `ga27.json`의 M1 판 값(R = r_death 읽기)을 그대로 썼다. M1′에서 `ring_early`를 빼면 걸음이 바뀐다.
- **"팔에만 있음"**: 바탕 판에서 그 칸에 적 가시가 한 번도 서지 않았다.
- **v20 창의 켜짐 하한(C)**: 빈 고리 칸 = 8 이웃 가운데 벽·허공·우리 코어 4×4 블록이 아니고 그 라운드에 건물이 없는 칸이다. 코어 위치는 리플레이 지도의 core position(왼쪽 위 칸, 2×2)이다.
