# 논증 8 보내기 기록 (2026-11-25)

## 올릴 폴더 (논증 8 §13 R6)
bots/v15를 복사하고 진단 전용 파일(`diag_placebo.py`, `c_diag_*`, `ref_*`)을 뺀 뒤 main.py를 바꾼 것. 네 폴더 모두 `tools/upload_lint.py` 0건.

| 팔 | main.py | 파일 해시(모든 .py를 이어 붙인 sha256 앞 16자) |
|---|---|---|
| 기준 SHIP3D+MARK | `bots/v15/main_ship3d_mark.py` | d48d25f09fe1dcc7 |
| C1 `line.hold` | `bots/v15/main_ship3d_hold.py` | 4d07fa0ac2721c88 |
| B1 `chain.ring` | `bots/v15/main_ship3d_ring.py` | d85a7a04f6302897 |
| A2 `chain.path=risk` | `bots/v15/main_ship3d_risk.py` | cc980e704cf5554f |

- MARK가 판을 바꾸지 않는지 로컬로 확인했다: SHIP3D와 SHIP3D+MARK가 senja·dovre에서 spike_harvester 상대로 같은 결과·라운드·모은 티타늄이다(seed 7).

## 서버 시험 한 판(§13 R4)
- `fcode match test ship3d ship3d_hold maps/dovre.map26 maps/fano.map26` → match e73136af-aaa0-4eb3-b286-045304bb01d5. 활성 바꿈 없음, 래더 영향 없음(doc:237).
