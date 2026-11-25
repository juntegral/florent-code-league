"""Assemble README.md from summary.md, frames_index.json and the seat table.  python3 -I experiments/2026-11-25-arg8-material/make_readme.py"""
import json, os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common
gs, _ = common.load()
H = common.HERE
seat = {(g["arm"], g["team"]): g["seat"] for g in gs}
teams = sorted({g["team"] for g in gs})
arms = ["base1", "base5", "hold", "ring", "risk"]
t = ["| 상대 | " + " | ".join(arms) + " |", "|---|" + "---|" * len(arms)]
for tm in teams:
    t.append("| %s | %s |" % (tm, " | ".join(seat[(a, tm)] for a in arms)))
rows = json.load(open(os.path.join(H, "pairs_flagged.json")))
lost_ns = [r for r in rows if r["ref"] == "base1" and r["win_a"] == 0 and r["win_b"] == 1]
lost_list = "\n".join("- %s %s %s: 자리 %s/%s %s" % (r["arm"], r["team"], r["map"], r["seat_a"], r["seat_b"], "(r_div %s, r_opp %s)" % (r["r_div"], r["r_opp"]) if r["same"] else "(자리 다름: r_div 없음, 그림 못 뽑음)") for r in lost_ns)
fi = json.load(open(os.path.join(H, "frames_index.json")))
fl = "\n".join("- `%s` (arm), `%s` (base1): %s %s %s, 라운드 %s%s" % (x["arm_png"], x["base1_png"], x["kind"], x["arm"], x["team"] + " " + x["map"], x["rounds"], " [팔 짐/바탕1 이김]" if x.get("arm_lost_base1_won") else "") for x in fi)
summary = open(os.path.join(H, "summary.md")).read().split("\n", 2)[2]
txt = """# 논증 8 서버 시험 재료 (1단계 기계 일, 판정 없음)

만든 날 2026-11-25. 판단은 메인 세션이 한다. 아래는 세고 읽은 것뿐이다. 근거 계획: `docs/selection-argument-8.md` 3.2, 6.1, 6.2, 13 R1·R2·R5.

## 무엇을 돌렸나

| 일 | 명령 | 결과 파일 |
|---|---|---|
| 1 서버 리플레이 175판 받기 | `python3 -I experiments/2026-11-25-arg8-material/dl.py` | `dl.txt`(175판, 이미 있던 73, 새로 받음 102, 실패 0, 따로 둔 판 0) |
| 2·4 짝 비교(위약 base1 대 base5, 팔 대 base1, 팔 대 base5) | `python3 -I experiments/2026-11-25-arg8-material/pairdiff.py` | `pairdiff.txt`, `pairs.jsonl`(245줄) |
| 3 팔 켜진 자리 따뜻한 다시 두기 105판 | `python3 -I experiments/2026-11-25-arg8-material/fires.py --jobs 4` | `fires/<판>.json`, `fires_log.txt` |
| 2·4·5 표 | `python3 -I experiments/2026-11-25-arg8-material/summarize.py > summary.md` | `summary.md`, `pairs_flagged.json` |
| 6 그림 | `python3 -I experiments/2026-11-25-arg8-material/frames.py --cap 40` | `frames/`, `frames_index.json`, `frames.txt` |

공통 도우미 `common.py`: 25 경기 175판의 팔 이름(base1 = v15 처음 5경기, base5 = 나머지 5, `tally.py`와 같은 규칙), 자리, 씨(`mapSeed`, 프로그램 안에서만 읽음), 따로 둔 판 거름(두 팀 id로 `Holdout.why`). 금지 맵 여덟은 assert로 막았고 나타나지 않았다. 리플레이는 레포 밖(`$FLORENT_SCRATCH`)에 있다.

올린 폴더 해시 확인(모든 .py 이어 붙인 sha256 앞 16자): ship3d d48d25f09fe1dcc7, ship3d_hold 4d07fa0ac2721c88, ship3d_ring d85a7a04f6302897, ship3d_risk cc980e704cf5554f. `upload.md`와 모두 같다.

다시 두기 방법(R1): 서버 팔 리플레이에서 `branch.build_script`(상대 팀 id로 따로 둔 판 거름) → 상대 자리의 기록 인형(`branch.write_puppet` mode record, until 없음) → `fcode run <우리 팔 업로드 폴더 또는 인형> ... maps/<맵>.map26 --seed <그 판 mapSeed> --tle 10 --json --replay <scratch>`, 우리 자리는 서버 자리 그대로 → `branch.fidelity(서버, 로컬)` → `dl_decode.read(로컬, bots/v15/params.py, 우리 자리)`. 팔의 방법: hold = (`line.heal`, `harvester_hold`) 줄의 heal·keep, ring = (`chain.plan`, `ring`) barrier, risk = (`chain.plan`, `risk`) detour(`params.py` DL_COLOURS, `dec_line.py:217,409`, `dec_claim.py:848,941`). 시험 두 판(hold EMPEROR fano, ring EMPEROR dovre)을 먼저 돌려 first_divergence null, DL 줄을 읽음을 확인한 뒤 105판 모두 돌렸다.

## 주요 수치

- **fidelity**: 105판 모두 first_divergence null(서버 판과 같음). "켜진 자리 못 찾음" 0판. 오류로 못 돈 판 0.
- **켜진 판 수**(팔의 방법 DL 줄이 하나 이상, 35판 중): hold 14, ring 9, risk 21. 기대 20.4(16..25), 6.7(5..8), 12.1(8..17)는 6.1의 숫자이고 비교 판단은 하지 않았다. 상대별은 아래 5절 표.
- **위약**(28칸 비교 가능, 7칸 자리 다름): 먼저 갈린 쪽 상대 15, 우리 7, 끝까지 같음 6. r30 전에 갈린 칸 12/28(우리 쪽 6, 상대 쪽 12). 위약에서 우리가 먼저 갈린 칸이 7(6.2 읽는 법 "SHIP3D가 서버에서 결정적이지 않다" 꼴에 해당하는 재료).

## 이상한 점 (확인된 사실, 읽는 법은 메인 세션)

1. **자리가 팔마다 다르다.** 같은 상대와 맵에서 팔 판과 바탕 판이 서로 다른 자리(A/B)인 짝이 많다. 자리가 다르면 유닛이 태어난 칸이 달라 (종류, 태어난 칸, 차례) 맞춤이 안 되어 r_div를 셀 수 없다(표에 "자리 다름"). 자리 표:

""" + "\n".join(t) + """

   같은 자리 짝 수: hold 대 base1 21/35, 대 base5 28/35, ring 7/35, 14/35, risk 14/35, 7/35, 위약 28/35.
2. **경기마다 mapSeed가 다르다.** 짝 245개 중 씨가 같은 짝 0개. 따라서 팔과 바탕은 같은 칸이어도 같은 씨의 판이 아니다. 위약에서 우리가 갈린 칸이 22/28(그중 r30 전 6)이다. 원인(씨가 봇의 난수나 상대에 닿는지)은 확인하지 않았다.
3. **상대가 먼저 갈린 짝이 많다**(위약 15/28). 상대 r_opp가 3(Cookie SE)인 칸이 여럿이다.
4. **hold 켜짐 가운데 DL 줄은 heal과 keep 둘이다.** 켜진 판 수는 둘 중 하나라도 있는 판이다.
5. **ring은 dovre에서 다섯 상대 모두 r1에 켜졌다**(자리는 EMPEROR B, 나머지 넷 A). 자리 A인 네 상대는 senja에서도 r17에 켜졌고, 자리 B인 EMPEROR는 dovre만 켜졌다. 6.1이 자리 B와 자리 A에 각각 적어 둔 예측 꼴과 같다. 그 밖의 맵에서는 안 켜졌다. Torsko dovre는 barrier 줄이 5개(r1, 271, 538, 813, 964).
6. **팔이 지고 base1이 이긴 칸**(arm 0, base1 1)과 짝의 사정:

""" + lost_list + """

   자리가 같아 r_div가 있는 것만 r_div, r_div+15 그림을 뽑았다(1칸).
7. 그림의 바탕1 판이 자리가 다른 판이면 같은 칸의 다른 자리 판이다(내용: 우리 쪽이 반대 시작 위치).
8. 그림 한 칸은 라운드가 판 끝을 넘으면 마지막 라운드로 줄였다(`frames.txt`의 clamped 줄).
9. "kind" 열(3.2 4 (라))은 기계 맞대기다: hold = 우리만 한 수가 H 곁 직교 이웃으로 걷기 또는 H 고치기, ring = H 근처(체비쇼프 2) barrier, risk = 팔에만 있는 컨베이어·스플리터 짓기. 걷기만 달라진 ring의 갈림은 "other"로 적혔다(고리로 가는 걸음인지는 안 봤다). "arm has no action there"는 우리 팔 쪽에 갈림 수가 없고 기준 쪽에만 있다는 뜻이다.

## 표 (summarize.py 출력 그대로)

""" + summary + """

## 그림 목록 (`frames/`)

켜진 판마다 서버 팔 리플레이와 짝 base1 리플레이를 r_fire, +5, +15, +30 한 장(가로로 이어 붙임)씩. 40판 상한: 팔×상대마다 하나를 먼저, 팔이 지고 base1이 이긴 칸 우선, 나머지는 맵 순. risk는 켜진 21판 가운데 17판만 그렸다.

""" + fl + "\n"
open(os.path.join(H, "README.md"), "w").write(txt)
print("ok", len(txt))
