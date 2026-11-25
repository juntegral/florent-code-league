# E3+A3 `strike.depart = fold`: 경제 시험이 지는 동안 결정타 준비 접기 (가설 2026-11-25 E3, A3, 순위 6, 주인 `dec_strike`)

## 커밋

- 코드는 자동 WIP 스냅숏 `d4779e1`에 있다. 첫 시험에서 일찍 잘못 켜졌고, 그 뒤 고친 것(아래 "고침")이 이 항목의 커밋에 들어간다.
- 시험한 나무는 `$S/e3`, 곧 작업 나무 전체다. 모든 스위치가 들어 있다(이 항목의 커밋과 같다).

## 지은 것

- `strike.depart`의 방법 자리에 방법 `fold`를 더했다(`@depart("fold")`). threshold는 고치지 않았다. 묶음은 `entries.FOLD`, 입구는 `main_ship3d_fold.py`다.
- `StrikeCtl.fold_step`(PREP 동안 코어 턴마다): 접힘이란 내 잰 티타늄 유입(`core.rate`, gate.ahead와 같은 잣대)이 아는 적 하베스터 수 × HARV_OUT(2.5, R-HAR-02) 이하인 것이다. 다른 팀의 수치는 쓰지 않는다.
  - 상태는 시험 결과가 FLOW_WINDOW(4) 라운드 내리 반대로 나와야 바뀐다. 한 출력 주기다(R-HAR-02).
  - 아는 적 하베스터가 하나 이상이어야 한다. 내 유입이 한 번은 0보다 컸어야 한다(아래 고침).
- 접힌 동안 하는 일:
  - 코어는 떠나지 않는다(`depart_fold`).
  - 보드가 Voltium보다 티타늄을 먼저 둔다. `dec_claim.key0`이 물음 함수 `dec_strike.folded`를 거쳐 묻는다. 주인 규칙대로다.
  - 빌더의 물음(`spend_ok`, `duel_pay_wait`, core None)은 threshold 그대로다.
- 빌더 심장 박동이 적 하베스터 수를 싣는다(`reads_eharv`: gate.ahead 또는 fold). 그래서 **저장소는 스위치가 상태를 바꾸기 전부터 바탕과 다르다.** 선언한 통신 칸이고 gate.ahead와 같다.
- 결정 기록: `DL strike fold … fold_start|fold_end`(코어), 점 색은 (206, 80, 77)이다.

## 고침 (첫 시험 뒤, 커밋하지 않은 판)

첫 시험(48판)에서 early_sentinel 상대로 r21–31에 접힘이 시작되었다. 첫 줄이 이어지기 전에는 `core.rate`가 0이라서, 적 하베스터 하나만 보여도 시험이 졌다. 이것은 "뒤처짐"이 아니라 "아직 이어지지 않음"이다. 그래서 내 유입이 한 번 0보다 커진 뒤에만 시험하게 고쳤다(`fold_measured`).

**고친 뒤에도 켜짐 수와 시점은 거의 같았다.** `core.rate`는 지수 평균(0.95/0.05, `core_unit.py:320`)이라 첫 배달 뒤에도 한동안 작다(추론). 이것은 아래 "판정"의 잘못 켜짐으로 남는다.

## 시험

| 시험 | 결과 | 파일 |
|---|---|---|
| 끔 = 바탕(48짝, **모든 스위치가 들어간 나무**의 SHIP3D) | **48/48 같음** | `identity_e3.txt` |
| 켬: `id_fold`, 상대 spike_raider·early_sentinel·siege_drain × 맵 여덟 × 두 자리, `--tle 10` | 48판 가운데 **26판에서 켜짐**(fold_start 34, fold_end 26). 상대별로 spike_raider 10/16, siege_drain 10/16, **early_sentinel 7/16** | `on_e3.txt` |
| 첫 갈림 | 저장소까지 견주면 48/48이 첫 DL보다 앞서 갈린다. 심장 박동의 적 하베스터 수 때문이고, 위의 선언한 칸이다. **저장소를 빼고(개체, 팀 수치) 견주면 48/48 OK, 샘 0** | `on_e3.txt`, `on_e3_nostore.txt`(`div_nostore.py`) |
| 장면(heimaey, spike_raider, 자리 A) | 접힘이 r187에 시작해 r416에 끝난다. 결정타 센티넬은 켬에서 처음 r535(5개), 바탕에서 r491(3개)이다(`first_kind.py`). 하베스터는 켬 13개, 바탕 11개다. **그러나 r400에 모은 양은 켬이 티타늄 220·Voltium 120이고, 바탕은 티타늄 430·Voltium 500(탄 740)이다. r495에는 켬 티타늄 1,140, 바탕 1,590이다.** 접는 동안 티타늄이 늘지 않았다. 가설의 기제("결정타 준비를 경제로")와 반대 방향의 장면이다 | `scene_e3.txt`, `frames/e3_heimaey_on.png`, `frames/e3_heimaey_base.png`(r187, 400, 495) |
| 판정(작동 확인) | 스위치가 **잘못 켜졌다**. 가설 문서 E3 7번의 버릴 결과는 "약한 상대 로컬 판에서 켜짐"이다. 우리가 이기는 early_sentinel 상대로 7/16판에서 켜졌고, 대개 r21–62, 첫 배달 직후다. 따라서 이 판들은 적중·빗나감으로 세지 않는다. 잘못 켜짐은 짓기의 결함이다(CLAUDE.md "스위치가 맞게 켜졌는지"). 다음 고칠 곳은 시험의 잣대다. 지수 평균 `core.rate` 대신 한 출력 주기의 유입(`hs.rate_now`)을 쓰거나, 시험을 출발 문턱 가까이에서만 하는 것이다. 어느 쪽인지는 3단계 논증이 정한다 | 같음 |
| 안전(켬 48판) | 실패 0, 잡힌 예외 0, 시간 끊김 0, **최대 2,677 µs** | `on_e3.txt` |
| 주인 규칙 `--owners world_threat,dec_line,dec_claim,defend,dec_strike`, upload_lint(diag_placebo를 뺀 사본), R-CPU-02, `class Player`, v14 이전 | 0건, 0건, 0줄, 있음, 바뀜 없음 | `e3_*.txt` |

## 모든 스위치를 함께 켬 (짓기 확인, 판정 아님)

`id_all` = SHIP3D + HOLD + RING + SENTINEL + RISK + FOLD + MARK + REPORT, 상대 spike_harvester·siege_drain × 맵 여덟 × 두 자리.

- 32판 가운데 29판에서 하나 이상 켜졌다(DL 205줄).
- 저장소를 뺀 첫 갈림은 32/32 OK다. 저장소를 넣으면 15판이 fold의 심장 박동 칸 때문에 먼저 갈린다.
- 실패 0, 잡힌 예외 0, 시간 끊김 0, 최대 2,812 µs.

파일: `on_all.txt`, `on_all_nostore.txt`.

## 명령

`mkbots.py $S/e3 off=SHIP3D fold=SHIP3D+FOLD+MARK+REPORT 'all=SHIP3D+HOLD+RING+SENTINEL+RISK+FOLD+MARK+REPORT'` → `run.sh`(NAME=id_e3 GRID=id; NAME=on_e3 GRID=on OPP=…spike_raider,…early_sentinel,…siege_drain TLE=10; NAME=on_all GRID=on OPP=…spike_harvester,…siege_drain TLE=10) → `identity.py`, `on_report.py … --dl strike/fold`, `div_nostore.py` → `first_kind.py`, `render.py` → `checks.sh`(STAGE=e3).
