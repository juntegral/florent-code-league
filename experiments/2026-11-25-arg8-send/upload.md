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
- 결과(e73136af): dovre는 B(C1 팔)가 티타늄으로, fano는 B가 코어 파괴로 이겼다. 두 판 모두 C1은 켜지지 않았다(같은 봇끼리의 거울판이라 자리 차이로 갈렸다).
- **서버 리플레이에는 indicator 점도 없다.** dl_decode: 두 판 모두 점 0, indicator 줄 0. 규칙 장부 R-REP-02로 적었다. 그래서 서버에서 보이는 표시는 하나도 없다.
- **같은 mapSeed로 로컬에서 다시 두면 서버 판과 똑같다.** `branch.py fidelity`의 first_divergence가 fano 78라운드, dovre 1000라운드 모두 null이다. 그래서 켜진 곳은 우리 두 봇끼리면 로컬 재현으로 정확히 찾는다. 진짜 상대와 둔 판은 상대 코드가 없으니, 우리 봇을 0라운드부터 따뜻하게 두고 상대는 기록 인형으로 재현해 fidelity를 확인한 뒤 DL 줄을 읽는다(논증 8 §13 R1).
