"""Builds README.md of the arg13 material: a Korean frame + the aggregate tables of sum13.py (SUM13_BRIEF=1; the per-game lines stay in tables13.md) + ident13_log.txt.
Facts and counts only. python3 -I experiments/2026-11-27-arg13-material/readme13.py   (needs FLORENT_SCRATCH for ident13)"""
import json, os, re, subprocess, sys
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
env = dict(os.environ, SUM13_BRIEF="1")
brief = subprocess.run([PY, "-I", os.path.join(HERE, "sum13.py")], capture_output=True, text=True, env=env, cwd=HERE).stdout
ident = open(os.path.join(HERE, "ident13_log.txt")).read()
sec = {}
cur = None
for l in brief.splitlines():
    m = re.match(r"^## (T\d[a-z]?)\.", l)
    if m:
        cur = m.group(1)
        sec[cur] = []
    if cur:
        sec[cur].append(l)
S = {k: "\n".join(v[1:]).strip("\n") for k, v in sec.items()}     # body without the heading
OPP = ["EMPEROR", "Pantheon", "Torsko", "Cookie", "Erebus"]
G = json.load(open(os.path.join(HERE, "game13_rows.json")))
CF = json.load(open(os.path.join(HERE, "cf13_rows.json")))
PR = json.load(open(os.path.join(HERE, "pre13_rows.json")))
NON = [r for r in G if r["map"] != "oresund"]
CN = [r for r in CF if r["map"] != "oresund"]
PRR = PR["rows"]


def by(rows, f, o=None):
    return sum(1 for r in rows if (o is None or r["opp"] == o) and f(r))


def line(label, f, rows):
    return "| %s | %s | %d |" % (label, " | ".join(str(f([r for r in rows if r["opp"] == o])) for o in OPP), f(rows))


head = ["| 항목 | " + " | ".join(OPP) + " | 합 |", "|---|" + "---|" * 6]
head.append(line("K1 켜짐: `cover mine` ≤ r150가 있는 판 (비-oresund 60판, 띠 ≥ 49)", lambda x: sum(1 for r in x if r["k1_mine150"]), NON))
head.append(line("K2 켜짐: 산 위쪽 `relink alert` ≤ r150가 있는 판 (띠 ≥ 11)", lambda x: sum(1 for r in x if any(a["live"] for a in r["k2_alerts150"])), NON))
head.append(line("K1 잘못 켜짐 m1 (덮을 칸 아닌 곳의 지뢰 / 지뢰 전체)", lambda x: "%d / %d" % (sum(len(r["m1"]) for r in x), sum(len(r["k1_mines"]) for r in x)), NON).replace("| %d |" % sum(len(r["m1"]) for r in NON), "| %d / %d |" % (sum(len(r["m1"]) for r in NON), sum(len(r["k1_mines"]) for r in NON))) if False else
            "| K1 m1 (덮을 칸 아닌 칸의 지뢰 / 지뢰 전체) | " + " | ".join("%d / %d" % (sum(len(r["m1"]) for r in NON if r["opp"] == o), sum(len(r["k1_mines"]) for r in NON if r["opp"] == o)) for o in OPP) + " | %d / %d |" % (sum(len(r["m1"]) for r in NON), sum(len(r["k1_mines"]) for r in NON)))
head.append(line("K1 m2 / m3 / m4 / m5 합 (지시: 0)", lambda x: sum(len(r["m2"]) + r["m4"] + sum(1 for m in r["m5"] if any(m[3])) for r in x) + sum(r.get("ore_lines", 0) for r in G if r["map"] == "oresund" and (not x or r["opp"] == x[0]["opp"])), NON) if False else
            "| K1 m2 / m4 / m5 (코어 시야 안 가시), oresund 줄(m3·w4) | " + " | ".join("%d / %d / %d, %d" % (sum(len(r["m2"]) for r in NON if r["opp"] == o), sum(r["m4"] for r in NON if r["opp"] == o), sum(1 for r in NON if r["opp"] == o for m in r["m5"] if any(m[3])), sum(r.get("ore_lines", 0) for r in G if r["map"] == "oresund" and r["opp"] == o)) for o in OPP) + " | %d / %d / %d, %d |" % (sum(len(r["m2"]) for r in NON), sum(r["m4"] for r in NON), sum(1 for r in NON for m in r["m5"] if any(m[3])), sum(r.get("ore_lines", 0) for r in G if r["map"] == "oresund")))
head.append("| K2 w1 / w2 / w3 (잘못 켜짐) | " + " | ".join("%d / %d / %d" % (sum(1 for r in NON if r["opp"] == o for a in r["k2_alerts150"] if a["w1"]), sum(1 for r in NON if r["opp"] == o for a in r["k2_alerts150"] if a["w2"]),
                                                                   sum(1 for r in NON if r["opp"] == o for b in r["w3_builds"] if b[3] and b[2] != b[3])) for o in OPP) + " | %d / %d / %d |" % (
    sum(1 for r in NON for a in r["k2_alerts150"] if a["w1"]), sum(1 for r in NON for a in r["k2_alerts150"] if a["w2"]), sum(1 for r in NON for b in r["w3_builds"] if b[3] and b[2] != b[3])))
head.append(line("K2 조건 밖 켜짐: 죽은 위쪽 경보 칸 (≤ r150, 칸마다 첫 경보)", lambda x: sum(1 for r in x for a in r["k2_alerts150"] if not a["live"]), NON))
head.append(line("K2: 판의 첫 경보(≤ r150)가 죽은 위쪽인 판 (그 판의 첫 경보가 산 위쪽인 판은 표 2a 아래 줄)", lambda x: sum(1 for r in x if r["k2_alerts150"] and not min(r["k2_alerts150"], key=lambda a: (a["r"], a["tile"]))["live"]), NON))
cls = {o: Counter(x["div"]["class"] for x in PRR if x["opp"] == o and x.get("div")) for o in OPP}
head.append("| (ㄱ) 신선한 v20 판(48판): 가를 가시가 있는 판 / 적중 사실 | " + " | ".join("%d / %d" % (sum(1 for x in PRR if x["opp"] == o and x.get("div")), cls[o]["hit"]) for o in OPP) + " | %d / %d |" % (sum(1 for x in PRR if x.get("div")), sum(cls[o]["hit"] for o in OPP)))
head.append("| (ㄱ) 설명되지 않은 빗나감 (U_*) | " + " | ".join(str(sum(v for k, v in cls[o].items() if k.startswith("U_"))) for o in OPP) + " | %d |" % sum(v for o in OPP for k, v in cls[o].items() if k.startswith("U_")))
head.append(line("(ㄴ) 서버 판: n1(지우고 놓음) + n5(옮겨 끊음) 장면", lambda x: sum(1 for r in x for s in r["spikes"] if s["cls"] == "n1") + sum(1 for r in x for s in r["scenes"] if s["appr"] and s["ents"] and s["n5"]), NON))
head.append(line("(ㄴ) 서버 판: K1 지뢰가 적 빌더를 죽인 판 (R-MIN-08)", lambda x: sum(1 for r in x if r["mine_kills"]), NON))
head.append("| K2 같은 판 반사실: 산 위쪽 첫 장면 / 적중 사실 / 구분 안 됨 / 빗나감 | " + " | ".join("%d / %d / %d / %d" % (
    sum(1 for r in CN if r["opp"] == o and r["k2"].get("r_a") is not None), sum(1 for r in CN if r["opp"] == o and r["k2"].get("hit_all")),
    sum(1 for r in CN if r["opp"] == o and r["k2"].get("undist")), sum(1 for r in CN if r["opp"] == o and r["k2"].get("branch"))) for o in OPP) + " | %d / %d / %d / %d |" % (
    sum(1 for r in CN if r["k2"].get("r_a") is not None), sum(1 for r in CN if r["k2"].get("hit_all")), sum(1 for r in CN if r["k2"].get("undist")), sum(1 for r in CN if r["k2"].get("branch"))))
head.append("| K1 해로움 칸(7.5): 해로움 판 / 갈림이 있는 판 | " + " | ".join("%d / %d" % (sum(1 for r in CN if r["opp"] == o and (r.get("K1harm") or {}).get("harm_cell")), sum(1 for r in CN if r["opp"] == o and (r.get("K1harm") or {}).get("conn150"))) for o in OPP) + " | %d / %d |" % (
    sum(1 for r in CN if (r.get("K1harm") or {}).get("harm_cell")), sum(1 for r in CN if (r.get("K1harm") or {}).get("conn150"))))
head.append("| K2 해로움 칸: 해로움 판 / 갈림이 있는 판 | " + " | ".join("%d / %d" % (sum(1 for r in CN if r["opp"] == o and (r.get("K2harm") or {}).get("harm_cell")), sum(1 for r in CN if r["opp"] == o and (r.get("K2harm") or {}).get("conn150"))) for o in OPP) + " | %d / %d |" % (
    sum(1 for r in CN if (r.get("K2harm") or {}).get("harm_cell")), sum(1 for r in CN if (r.get("K2harm") or {}).get("conn150"))))
HEAD = "\n".join(head)

TXT = """# 논증 13 서버 판 자료 (묶음 4 "코어 입구 지킴", PKG4 = v29)

2026-11-27. 기계 일(Sonnet), **사실과 수만** 적는다. 적중·빗나감·넣음의 판정은 하지 않았다(메인 세션 몫). `bots/`, 서버, 티켓, 활성 판(v30)은 건드리지 않았다. 규칙은 `docs/selection-argument-13.md` §7을 §12, §13, §14가 고친 대로(뒤 절이 이김)다. 문서는 한국어, 식별자·명령은 영어. 실패한 명령(`EXIT n`) 0건. 명령 줄은 각 `*_log.txt`·`tables13.md`와 스크립트 머리말에 있다. 표의 영어 머리말·항목은 도구가 찍은 그대로다.

## 0. 표본과 방법

- **PKG4 서버 판(v29)**: `ops/challenges.jsonl`의 `our_version_at_send` 29인 티켓 열 장(고정 다섯 상대 × 둘, 판 70). 올림 폴더 `pkg4`는 `experiments/2026-11-27-build-pkg4/mkup.py`로 코드 4412e24에서 다시 만들어 해시가 **643c39ad7441aeeb**로 맞음을 확인했다(`mkup13_log.txt`; off `efaa2db955d6a492`). 상대 하나마다 비-oresund 12판, oresund 2판. **비-oresund 60판**이 띠의 분모다.
- **신선한 채점 표본(§14.4)**: 그 절이 닫은 v20 dissect 티켓 8장(Pantheon 둘, EMPEROR 둘, Cookie SE 둘, Erebus 하나, Torsko 하나, 판 56)이다. 포함 조건(끝난 판, 읽을 수 있는 맵, `tools/replay/holdout.py` 두 팀 id, 로컬 다시 두기가 서버 판과 같음)을 56판 모두 지났다. K1 셈은 oresund를 뺀 48판이다. v20 holdn 창은 보내기 전 멈춤 틀이라 채점에 쓰지 않았고, R1의 바탕 서술에만 썼다.
- **안전**: 채점 맵 다섯과 판정 맵 셋(lofoten, samso, inari)은 열지도 돌리지도 해독하지도 않았다. `common13.py`가 맵을 단정하고(`SEEN_FORBID`) 두 팀 id로 거름을 지난다(따로 둔 판 0, 금지 맵 0, `dl13_log.txt`). `match_info` 내용은 출력하지 않았다(mapSeed는 프로그램 안에서만 읽음). 리플레이와 실행 산출물은 레포 밖 스크래치(`$FLORENT_SCRATCH`, 그 옆 `arg13mat/`)에 있고, 레포에는 JSON·로그·표만 있다. 게임 프로세스는 동시에 4개 이하.
- **같은 인형 앞**: 서버 판의 상대 기록 인형(record), 서버 자리와 mapSeed, `--tle 10`. 반사실 쌍은 두 팔의 기록 판이 서버 판과 처음 갈린 라운드 가운데 이른 쪽 − 1부터 둘 다 react 인형이다(`PUPPET_REACT_FROM`).
- **DL 줄**은 서버 리플레이에 없다(R-REP-01). 그래서 서버 판을 로컬로 다시 둔 로그 사본(`pkg4log`)에서 읽는다. 70판 모두 그 다시 두기가 서버 판과 같아서(1절) 그 DL이 서버 판의 DL이다.
- **새 폴더**(낡은 폴더는 안 고침): `common13.py`, `dl13.py`, `mkup13_log.txt`(= build-pkg4 `mkup.py` 사용), `run13.py`(다시 두기), `rerun_log13.py`, `ident13.py`, `lib13.py`(참값), `game13.py`(판마다 사실), `cf13.py`(K2 반사실, 해로움), `pre13.py`(= build-pkg4 `pre4.py`를 신선한 표본에 맞춘 사본), `lever13.py`, `sum13.py`(표), `readme13.py`. 반복해 읽는 기존 라이브러리: `experiments/2026-11-27-arg13-count/`(cover13, policy13), `experiments/2026-11-27-arg13-fix/`(fix13), `experiments/2026-11-27-cut-count/`(cutlib).

## 한눈에 (상대별, 사실만)

""" + HEAD + """

(칸 안의 `a / b`는 표 머리말의 순서. 띠와 문턱은 논증의 글 그대로이고, 이 표는 그것과 견주어 판정하지 않는다.)

## 1. 동일성 (항목 1)

올림 폴더(pkg4)와 v20 = base26(off)을 서버 자리·mapSeed·상대 기록 인형으로 다시 돌려 서버 리플레이와 견줬다(`run13.py`, `ident13_log.txt`, `runs_v29/`, `runs_fresh/`).

""" + re.sub(r"^\$ .*\n", "", ident, count=1).replace("## ", "### ") + """

- v29: 70판 모두 첫 실행에서 첫 갈림 없음, 결과·라운드 같음, 시간 끊김 0, V3ERR 0. 로그 사본(pkg4log)은 70판 가운데 69판이 첫 실행에서 서버 판과 같았고 1판(Cookie SE 티켓 791826a9 게임 1, senja)은 라운드 26에서 갈렸다. 같은 사본을 두 번 더 돌리면 둘 다 서버 판과 같아서(`rerun_log13_log.txt`) 부하에 따른 비결정(로그 사본의 시간 점검)으로 읽고, 같은 쪽 하나를 그 판의 로그 사본 기록으로 썼다. 그 판의 K2 반사실 쌍은 고친 갈림(없음)으로 다시 두었다(`run13_v29_fix_log.txt`). 첫 실행의 갈림은 `runs_v29/<gid>.json`의 `first_run_divergence_vs_server`에 남아 있다.
- 신선한 표본(56판): off(= v20이 둔 base26 + MARK)가 56판 모두 서버 판과 같음. 포함 조건 통과 56/56.

## 2. 맞게 켜졌나 (항목 2)

한 판 수는 비-oresund 60판 하나다(§12.9). 띠: K1 ≥ 49, K2 ≥ 11(K1 `"mine_any"` 세상).

### 2a. 띠와 켜짐 사실

""" + S["T2a"] + """

### 2b. 잘못 켜짐 (지시: 0)

""" + S["T2b"] + """

### 2c. `skip why=` 값과 그 밖의 DL 까닭

""" + S["T2c"] + """

### 2d. K2 죽은 위쪽 경보(조건 밖 켜짐)와 다시 지은 Ti

""" + S["T2d"] + """

(판마다 줄은 `tables13.md` T2e, 잘못 켜짐 후보의 칸과 라운드는 T2b 아래 목록.)

## 3. K1, 막는 부품 (항목 3)

### 3a. (ㄱ) 신선한 v20 판의 기록 위에서 K1 켠 팔(PKG4_K1B26) 대 바탕(base26)

""" + S["T3c"] + """

### 3b. (ㄴ) PKG4 서버 판의 진짜 상대 사실, n6 점검 (§14.1)

""" + S["T3a"] + """

""" + S["T3b"] + """

## 4. K1 비용 규칙 (FIRST, r300)과 해로움 칸 (항목 4)

""" + S["T4"] + """

해로움 칸(PKG4 서버 판의 인형 앞에서 팔 = PKG4, 반사실 = K1을 끈 PKG4_NOK1, 두 팔 모두 같은 react 인형)은 5절 끝(T5h)에 K2의 것과 함께 있다.

## 5. K2, 하는 부품: 같은 판 반사실 (항목 5)

""" + S["T5"] + """

""" + S["T5h"] + """

## 6. 상대의 반응 (항목 6)

""" + S["T6"] + """

## 7. 지렛대 서술 (항목 7, 결정에 쓰지 않음)

""" + S["T7"] + """

## 방법과 해석

1. **판정하지 않았다.** 표는 논증의 글이 정한 정의로 센 수이고 문턱·띠와 견주는 열만 곁에 둔다. "적중", "빗나감"이라는 이름은 논증의 분류 이름을 그대로 쓴 것이며 채택 여부와 무관하다.
2. **판 수.** 비-oresund 60판(상대마다 12). K1은 경제 맵(oresund)에서 꺼지므로(`world_home.py:90`) oresund 10판은 DL 줄이 0이어야 한다(m3, w4: 0).
3. **참값**은 서버 리플레이(= 로컬 다시 두기와 같은 판)에서 읽는다: 덮을 칸(§12.6 (다)) = 코어 체비쇼프 2의 빈 칸, 벽·허공 아님, 곁 8칸이 "배달하는 줄"에 닿음(지난 4라운드에 Ti 광석에서 시작한 자원 묶음이 우리 코어 칸으로 옮겨 간 입구와 그리로 흐르는 산 길). 산 길은 Ti 하베스터(코어 도달) 앞에서 흘러가는 칸이다(`policy13.live_paths`).
4. **m1**은 정의 그대로: 지뢰 칸이 d ≠ 2이거나 블록 안이거나 [놓은 라운드 − 8, − 1]의 어느 라운드에도 배달하는 줄에 곁 8칸으로 닿지 않음. 표의 m1 목록 끝의 불리언(`near_live`)은 그 칸이 산 길(배달하는 줄 아닌 곁가지 포함)에 곁 8칸으로 닿았는지다. 참값 "배달하는 줄"은 입구에 묶음이 선 라운드로 정의되므로 코어의 앎(입구에서 거슬러 간 모든 줄)과 어긋나는 곁가지 칸이 m1로 센다(build 문서 3절의 정밀도 90.5%와 같은 꼴).
5. **m2**는 우리 `DL task_drop`의 칸이 그 라운드에 서 있는 K1 지뢰 칸인 것을 센다(m2의 "부수기 없이 replan·nostand·버림"을 DL로 가리는 근사; 사유 목록은 `game13_rows.json`). **m5**는 지뢰를 놓은 직전 라운드에 곁 8칸에 적 가시가 있고 그 가시 칸이 코어 시야(r² ≤ 36) 안인 것이다. 시야 밖은 m5′로 따로 센다. **흔들림**은 같은 칸에 지뢰가 둘 이상 놓인 것과 앞 지뢰의 죽음 원인(`ctx.cause`; `self_removed` = 우리 짓기의 비켜서기/R-MIN-09, `spike`·`builder` = 적)이다.
6. **K2 위쪽**: 경보 칸에서 위로(그 칸을 향한 컨베이어·분배기·하베스터, 잃은 칸은 마지막 컨베이어의 방향) 걸어 Ti 광석 위 우리 하베스터를 만나면 산 위쪽(`count4.live_upstream`). 만나지 못하면 죽은 위쪽(조건 밖 켜짐), 그 끝이 볼티움 하베스터이면 따로 센다. "다시 지은 Ti"는 그 칸의 `relink build`(`ti0 − ti`)다.
7. **w1**은 이름 지은 라운드 r−1 상태에서 곁 8칸의 적 가시이고 가시 칸이 코어 시야 안인 것, w1′는 시야 밖, w2는 그 칸의 건물, w3은 모든 `relink build`의 방향을 그 칸의 가장 가까운 앞 경보 때 죽은 컨베이어의 방향과 견준 것이다(방향 번호 0 N, 1 E, 2 S, 3 W).
8. **n1–n6**: 산 길 곁(r−1에서 live 칸과 Chebyshev 1)에 놓인 적 가시 ≤ r150마다. n1 = 그 칸에 앞서 K1 지뢰가 있었고 적 빌더 공격·가시 타격으로 지워졌음. n2 = 그 칸이 덮을 칸이 된 지 8라운드 이상(n1 아님), n3 = 8 미만, n4 = d ≠ 2이거나 덮을 칸이 아님(배달하는 줄 곁이 아니었음). n2·n3의 까닭은 pre4와 같은 갈래(`a2` 들은 때 + 걸음 + 2, `a3` ti, `a4` 멈춤, `q_*` 차례·빈 일꾼 없음·곁 가시·거절, `U_*` 설명되지 않음)로 가르고 그 칸의 DL 줄을 목록에 둔다. 장면(§12.4) = 적 빌더가 서 있는 K1 지뢰 칸의 가로세로 곁에서 턴을 끝냄(≤ r150, (빌더, 칸)마다 첫 것), 다가옴 꼴 = 그 전 5라운드 넘게 칸의 Chebyshev 3 안. n5·n6·(ii)는 글대로(같은 입구 = 칸 곁 live 칸이 흘러 드는 입구 벨트의 집합이 겹침, 가시는 놓은 뒤 9라운드 안에 Ti 하베스터를 끊은 것). (i)은 "서 있는 K1 지뢰가 d = 2에 있고 덮이지 않은 덮을 칸이 하나도 없는 라운드 ≤ r150"를 참값으로만 셌다(DL의 `clear`와 맞대지 않음).
9. **n6 점검(§14.1)**: 상대마다 접근 꼴 장면 n, n6 장면 k, 바탕 몫 p0(§14.1의 값: EMPEROR 0.30, Pantheon 0.07, Torsko 0.70, Cookie SE 0.33, Erebus 0.42)로 P(X ≥ k | n, p0)를 계산했다. "n6 장면 ≥ 2이고 P < 0.05"와 "n1 + n5 ≥ 2"의 두 지우기 조건이 상대마다 서는지를 표에 두었다. 접근 꼴 장면은 "입구 위" = 칸 곁에 입구를 가진 live 칸이 있는 것으로 읽었다.
10. **(ㄱ) 틀**: `pre13.py`는 build-pkg4 `pre4.py`의 정의(가를 가시, 적중 = 팔에서 [r_p, r_p+9]에 그 칸에 적 가시 없음 + 모든 H가 r_p+9에 이어짐 + 바탕은 아님, 갈래 a1–a5·q·nt·U_*, H는 팔이 r_p−1에 가진 것만)를 그대로 쓰고 표본·실행 이름만 바꾼 사본이다. 비용(FIRST, r300): 이득 = 2.5 × Σ(팔 − 바탕의 이어진 라운드, [r_p, 300]), 값 = 팔의 K1 지뢰 ≤ r300의 엔진 값 + 0.01 × 그 지뢰 뒤 r300까지 우리 짓기의 기본 값(`cover13.BASE`).
11. **K2 반사실**: 장면 = 팔(PKG4 react)의 판마다 첫 산 위쪽 `relink alert` ≤ r150(r_a, 칸 T, H = 위로 만난 Ti 하베스터들). 충실도 = 팔의 H 이어짐 계열이 [r_a, r_a+40]에서 서버 판의 것과 같음. 적중 사실 = 팔에서 H가 4라운드 넘게 이어서 이어졌고 반사실(PKG4_NOK2, 같은 react 인형)에서는 창 안에 이어진 적이 없음(`hit_all`은 H 전부, `hit_any`는 하나라도). 구분 안 됨 = 반사실도 이었음. 빗나간 장면의 갈래는 x1 재끊김(창 안에 r_a 뒤 놓인 가시가 H를 끊음), x2 H가 이어지기 전에 죽음, x3 칸에 적 건물, x5 `ti`, x6 멈춤(`wait st=`), x7 판 끝, x8 `refuse noharv`(H 살아 있음) 순으로 가르고, 지은 줄이 코어에 닿지 않은 것은 `U_built_not_connected`로 남긴다(창의 마지막 라운드에 H에서 앞으로 간 줄의 끝과 그 끝이 가리키는 칸의 시야·건물·가시를 `line_end`로 적음). 설계가 허락한 것(`design_allowed_*`)은 DL 줄과 함께 목록에 있다. 비용 = 창 안의 `relink build`의 Ti + 0.01 × 건물 뒤 r_a+40까지의 기본 값.
12. **해로움 칸(§7.5, §12.8)**: 팔(PKG4)과 그 부품을 끈 반사실(K1: PKG4_NOK1, K2: PKG4_NOK2)을 같은 react 인형으로 서버 기록의 갈림 − 1부터 둔 쌍에서 r150 이어진 Ti 하베스터 수를 견줬다. 해로움 판 = 팔 < 반사실 + 첫 갈림이 그 부품의 첫 `alert` 줄 이후 + 거름((나1) 반사실이 먼저 이은 하베스터를 지은 빌더가 팔에서 그 라운드에 그 부품의 일 창(`heard` ~ 마지막 줄) 안에 있었음, (나2) 팔의 엔진 잔고(`V3CORE T=`)가 그때 하베스터 값(`C=`)보다 작았고 그 전에 그 부품의 행동이 있었음). 빌더 대응은 빌더 id로 하므로 갈림 뒤에 새로 난 빌더는 맞대지 못한다(`builder_in_arm`이 false인 줄은 맞대지 못함). (나3) `gun_blocked`는 판마다 줄 수만 셌다(K1 해로움 목록의 `gun_blocked`).
13. **반응(§7.6)**: R1은 산 길 곁 가시 ≤ r150의 코어 체비쇼프 띠(2 / 3–4 / 4 초과) 몫을 PKG4, 신선한 v20, v20 holdn 창에서 견줬다. R2는 n1, R3은 K1 지뢰가 적 빌더를 죽인 판 수, R4는 `relink build` 칸마다 그 뒤 40라운드 안에 곁 8칸에 새 적 가시가 선 몫(바탕의 다시 끊김 10/13은 하베스터 줄 단위라 단위가 다름), R5는 n6 / 접근 꼴 장면이다. 논증의 상대별 예측 수(§12.3 (다), §14.3)와의 맞댐은 표의 숫자를 그 절의 숫자와 나란히 읽으면 된다.
14. **지렛대**: 우리 r150 이어진 Ti 하베스터는 graphfeat `flow_features`의 `connected_ti`(lever-count 정의)이고, 첫 끊김은 `cutlib`의 Ti 하베스터 첫 끊김(≤ r150)이다. 같은 상대 같은 맵의 짝 합은 자리(seat)가 다를 수 있다. 판이 r150 전에 끝나면 r150 값이 없어 평균에서 빠진다(열 "games that reach r150").
15. **K1 `"mine_any"`의 한 번에 한 칸**: 판마다 K1 일 창(`cover heard`~마지막 줄)의 라운드 합(≤ r150)을 `builder job-window rounds`로 적었다. 이것은 §14.3의 "일 라운드를 뺀 것(판마다 중앙 12.5)"과 정의가 같지 않다(일을 쥔 빌더가 기다린 라운드도 든다). 일을 뺀 라운드의 직접 셈은 하지 않았다(미확인).
16. **미확인·한계**: (가) 로컬 다시 두기는 서버 판과 같으나 반사실 쌍은 react 인형이라 갈림 뒤 상대 흉내이다(각 쌍의 `arm_react_vs_server_first_div`가 `runs_v29/`에 있다). (나) K1의 "막은 첫 끊김"(§14.3의 20/47)은 서버 판에서 직접 셀 수 없다(막힌 가시는 놓이지 않음). (다) (i)의 DL 대조는 하지 않았다. (라) 같은 판 쌍·표본이 작아 상대별 칸 수가 한 자릿수이다.
"""
open(os.path.join(HERE, "README.md"), "w").write(TXT)
print("README.md written, %d bytes" % len(TXT))
