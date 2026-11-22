#!/usr/bin/env python3
"""Builds report.md from results/*.json (run_diag.py), frames_index.json (frames_diag.py) and pairs_result.jsonl
(action_diff.py). Facts only. python3 -I experiments/2026-11-22-switch-diag/make_report.py"""
import glob
import json
import os
import statistics

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
PRIMARY = {"%s_game_%d" % (s["match_id"], s["n"]) for s in json.load(open(os.path.join(HERE, "selection.json")))}
idx = json.load(open(os.path.join(HERE, "frames_index.json"))) if os.path.exists(os.path.join(HERE, "frames_index.json")) else {}
R = [json.load(open(p)) for p in sorted(glob.glob(os.path.join(HERE, "results", "*.json")))]
R.sort(key=lambda d: (d["gid"] not in PRIMARY, d["sel"]["server_version"], d["sel"]["opp"], d["sel"]["map"]))
SW = ("turret.hold", "line.duel2", "line.duel3")


def res(m, us):
    return "%s %s r%d" % ("win" if m["winner"] == us else "loss", {"core_destroyed": "core", "titanium_collected": "ti", "coinflip": "coin"}.get(m["win_condition"], m["win_condition"]), m["turns"])


def num(cp, k):
    c = cp[k]
    return "r%d ti%d hp%d b%d" % (c["r"], c["ti"], c["core_hp"], c["builders"])


out = []
w = out.append
w("# 스위치 진단 보고 (기계 단계, 사실만)\n")
w("""만든 명령 (모두 `experiments/2026-11-22-switch-diag/`): `run_diag.py`(표본 `selection.json`, 확장 `--sel selection2.json`), `frames_diag.py`, `action_diff.py`, `hook_test.py`, `make_report.py`. 출력은 `run_diag.txt`, `run_diag2.txt`, `frames_diag.txt`, `action_diff.txt`, `hook_test.txt`. 실패한 명령은 `EXIT n` 줄로 찍히며 이 폴더의 출력에는 없다.

방법: 서버 리플레이에서 `branch.py script`로 상대 대본을 만들고, 상대는 인형(`--mode react`, `PUPPET_REACT_FROM=0`), 우리 쪽은 진짜 봇을 0라운드부터 돌린다(서버 12 판은 `bots/v13/c_log_ship3.py` = SHIP3+LOG, 서버 11 판은 `c_log_ship2.py` = SHIP2+LOG; 서버 11 판도 v13 폴더의 SHIP2로 돌렸으며 서버에 올라간 `bots/v12`의 코드와 같은지는 따로 대조하지 않았다). 같은 seed, `--tle 10`. 끈 가지는 발동한 스위치마다 `c_log_nohold`, `c_log_noduel2`, `c_log_noduel3`(서버 11은 `c_log_ship2_nohold`, `c_log_ship2_noduel2`)로 같은 판을 다시 돌린 것이다.
- 발동 읽기: `turret.hold`는 `bots/v13/diag_hooks.py`가 `turret.hold_ok`가 사격을 보류한 라운드마다 찍는 `V3HOLD` 줄(원래 반환값은 그대로; 단위 시험 `hook_test.txt`). `line.duel2`는 `ld duel spike`(꼬리표 `d3` 없음, `corner` 제외), `line.duel3`는 `ld duel spike ... d3`와 `ld duel3 report` 줄. 로그 줄은 `events/<경기>_on.txt`(둘레 `ld take`와 함께).
- 한계(사실): `line.duel2`와 `line.duel3`는 같은 duel 경로를 쓰므로(`homestate.py`의 `duel` 플래그는 둘 중 하나만 켜져도 참) 위 발동 표시는 "그 스위치가 켜져 있을 때 일어난 duel 스파이크 놓기"이고, 스위치를 끄면 같은 놓기가 일어나는지 안 일어나는지는 끈 가지에서 확인한다(표의 '끈 가지의 같은 종류 발동 수'). 가지는 놓기 라운드보다 먼저 갈라질 수 있다(알림 단계가 달라짐): 표의 `갈림`이 첫 발동보다 앞서면 그렇다.
- 건물 손실은 우리 쪽 `remove` 이벤트 수(자폭·스스로 부순 것 포함, 일꾼과 코어 제외), 일꾼은 `kinds.builder_bot`. 수치 꼬리표: 모두 재현(로컬 판).
""")
fid = [d for d in R if "fidelity" in d]
n0 = sum(1 for d in fid if d["fidelity"]["first_divergence"] is None)
w("## 재현도\n")
w("- 표본 %d판 중 %d판이 서버 리플레이와 처음부터 끝까지 같다(`fidelity.first_divergence` 없음). 갈린 판: %s\n" % (
    len(fid), n0, ", ".join("%s g%d(r%s)" % (d["gid"][:8], d["sel"]["n"], d["fidelity"]["first_divergence"]) for d in fid if d["fidelity"]["first_divergence"] is not None) or "없음"))
w("- LOG가 행동을 바꾸는가: `log_equiv.txt` (같은 가지 판에서 main.py, 보고 입구, 로그 입구가 1000라운드 모두 같음).\n- 짝 비교는 첫 표본 16판에서만 했다(확장 판은 짝을 만들지 않음).\n- 발동 수(켠 가지): 첫 표본 16판과 확장 판을 합친 표는 아래 '판별 표'.\n")

w("## 판별 표 (스위치가 발동한 판)\n")
w("| 판 | 서버 | 맵 | 상대 | 재현 갈림 | 스위치 | 발동 라운드(수) | 켠 결과 | 끈 결과 | 갈림(켠/끈) | 켠: 발동·+25·+50·+100·끝 | 끈: 같은 지점 | 건물 손실 켠/끈 | 끈 가지의 같은 종류 발동 수 | 틀 |")
w("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
rows = {s: [] for s in SW}
nofire = []
for d in R:
    s = d["sel"]
    us = s["our_side"]
    if not d.get("branches"):
        nofire.append(d)
        continue
    for sw, b in d["branches"].items():
        if "error" in b:
            continue
        fr = [f[0] for f in d["fires"][sw]]
        fi = ((idx.get(d["gid"]) or {}).get(sw) or {})
        pngs = ", ".join("`%s`(r%s)" % (v["png"].split("/")[-1], ",".join(map(str, v["rounds"]))) for v in fi.values()) if fi else "-"
        w("| %s g%d%s | %d | %s | %s v%d | %s | %s | %s (%d) | %s | %s | %s | %s | %s | %d/%d | %s | %s |" % (
            d["gid"][:8], s["n"], "" if d["gid"] in PRIMARY else " (ext)", s["server_version"], s["map"], s["opp"][:14], s["opp_version"],
            (d["fidelity"]["first_divergence"] if d["fidelity"]["first_divergence"] is not None else "-"), sw, ",".join(map(str, fr[:6])) + ("..." if len(fr) > 6 else ""), len(fr),
            res(b["on"], us), res(b["off"], us), b["diverge_on_off"],
            " | ".join(num(b["on"]["cp"], k) for k in ("fire", "+25", "+50", "+100", "end")).replace(" | ", " / "),
            " / ".join(num(b["off"]["cp"], k) for k in ("fire", "+25", "+50", "+100", "end")),
            b["on"]["buildings_lost"], b["off"]["buildings_lost"], b["off_fire_n"].get(sw, 0), pngs))
        rows[sw].append((d, b))
w("\n(`r` 라운드, `ti` 우리 티타늄 재고, `hp` 우리 코어 HP, `b` 일꾼 수. 끈 가지가 첫 발동 라운드 F 이전에 갈라지면 'F' 칸의 값이 이미 다르다. 틀: 갈림 라운드 D, 첫 발동 F, F+5, F+15, F+30.)\n")

w("## 스위치별 요약 (찾는 용도, 판단 아님)\n")
w("| 스위치 | 발동한 판 | 끈 가지가 켠 것과 갈린 판 | 끄면 승패가 바뀐 판 | 끄면 승패가 바뀐 방향 | +50 티타늄 변화(켠−끈) 중앙값 | +50 코어 HP 변화(켠−끈) 중앙값 | 일꾼 수 변화(켠−끈) 중앙값 |")
w("|---|---|---|---|---|---|---|---|")
for sw in SW:
    rr = rows[sw]
    nfire = sum(1 for d in R if d.get("fires", {}).get(sw))
    div = [(d, b) for d, b in rr if b["diverge_on_off"] is not None]
    flips = []
    for d, b in rr:
        us = d["sel"]["our_side"]
        on, off = b["on"]["winner"] == us, b["off"]["winner"] == us
        if on != off:
            flips.append("%s g%d: 켠 %s → 끈 %s" % (d["gid"][:8], d["sel"]["n"], "승" if on else "패", "승" if off else "패"))
    dti = [b["on"]["cp"]["+50"]["ti"] - b["off"]["cp"]["+50"]["ti"] for d, b in div]
    dhp = [b["on"]["cp"]["+50"]["core_hp"] - b["off"]["cp"]["+50"]["core_hp"] for d, b in div]
    dbl = [b["on"]["cp"]["+50"]["builders"] - b["off"]["cp"]["+50"]["builders"] for d, b in div]
    med = lambda x: ("%.1f" % statistics.median(x)) if x else "-"
    w("| %s | %d | %d | %d | %s | %s (n=%d) | %s | %s |" % (sw, nfire, len(div), len(flips), "; ".join(flips) or "-", med(dti), len(dti), med(dhp), med(dbl)))
w("\n주의(사실): 끈 가지의 상대는 반응하는 인형이다. 실제 상대 봇이 우리 스위치에 어떻게 답하는지는 이 표에 없고, 아래 짝 비교(서버 판 둘)로만 본다. 승패 바뀜 칸은 찾는 용도이며 같은 판 한 번씩의 결과다(반복·seed 변화 없음).\n\n'+50'은 첫 발동 라운드 + 50(게임이 먼저 끝나면 끝 라운드). 승패는 우리 쪽 기준.\n")
w("발동이 없는 판(%d판)과 전체 발동 수는 `run_diag.txt`, `run_diag2.txt`와 `results/*.json`의 `fire_n`에 있다.\n" % len(nofire))

pp = os.path.join(HERE, "pairs_result.jsonl")
if os.path.exists(pp):
    w("## 짝 비교: 같은 상대 제출물·같은 맵·같은 자리의 서버 10(v11) 판과 행동 비교\n")
    w("`action_diff.py`: 두 서버 리플레이에서 행동을 복원하고(`branch.py script`), 유닛은 (종류, 태어난 칸, 그 칸에서 태어난 차례)로 맞춘다(id 아님). 스파이크의 자동 사격은 뺀다. (a) 우리 첫 갈림, (b) 상대의 첫 갈림(우리 갈림 이후; 그 전이면 '깨끗하지 않음'으로 표시). 틀은 서버 두 판의 (a), (b), (b)+15와 서버 11·12 판의 첫 발동 라운드.\n")
    w("| 서버 11/12 판 | v10 판 | 상대 | 맵 | (a) 우리 첫 갈림 | 그 라운드의 스위치 | (b) 상대 첫 갈림(우리 이후 / 전체 첫) | 깨끗함 | 상대가 다르게 한 것 (사실 한 줄) | 틀 |")
    w("|---|---|---|---|---|---|---|---|---|---|")
    for l in open(pp):
        p = json.loads(l)
        fr = "; ".join("%s `%s`(r%s)" % (k, (v["png"] or "-").split("/")[-1], ",".join(map(str, v["rounds"]))) for k, v in p["frames"].items())
        w("| %s | %s | %s v%d | %s | %s | %s | %s / %s | %s | %s | %s |" % (
            p["a_game"][:8] + " g" + p["a_game"].rsplit("_", 1)[1], p["b_game"][:8] + " g" + p["b_game"].rsplit("_", 1)[1], p["opp"][:14], p["opp_version"], p["map"],
            p["d_us"], p["us_at"], p["d_opp_after_us"], p["d_opp_first"], "예" if p["clean"] else "아니오(상대가 먼저 갈림)",
            (p["opp_what"] or "-").replace("|", "/"), fr or "-"))
    w("\n우리 갈림에서 v12/11 판과 v10 판이 한 일(첫 차이): 각 쌍의 `pairs_result.jsonl`의 `us_what`. 발동 라운드 이후 상대 갈림은 `d_opp_after_first_fire`.\n")
open(os.path.join(HERE, "report.md"), "w").write("\n".join(out) + "\n")
print("wrote report.md (%d lines)" % len(out))
