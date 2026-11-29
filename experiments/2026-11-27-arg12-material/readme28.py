"""Assembles README.md of the arg12 material from the logs and JSON of this folder (python3 -I experiments/2026-11-27-arg12-material/readme28.py). Facts and counts only."""
import collections, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib28 as L  # noqa: E402


def rd(n):
    return open(os.path.join(HERE, n)).read()


def section(txt, start, stop=None):
    a = txt.index(start)
    b = txt.index(stop, a + 1) if stop and stop in txt[a + 1:] else len(txt)
    return txt[a:b].rstrip()


fired = json.load(open(os.path.join(HERE, "fired28.json")))
out = []
P = out.append
P("# 논증 12 서버 판 자료 (묶음 3 \"공격 가시\", PKG3 = v28)\n")
P("2026-11-27. 기계 일(Sonnet), **사실과 수만** 적는다. 적중·빗나감·넣음의 판정은 하지 않았다(메인 세션 몫). `bots/`, 서버, 티켓, 활성 판은 건드리지 않았다. 규칙은 `docs/selection-argument-12.md` §7, §12, §13, §14(뒤 절이 앞 절을 이김)다. 문서는 한국어, 식별자·명령은 영어. 실패한 명령(`EXIT n`) 0건. 명령 줄은 각 `*_log.txt`·`*.md` 맨 위와 스크립트 머리말에 있다.\n")
P("## 0. 표본과 방법\n")
P("""- **표본**: 티켓 열 장(`ops/challenges.jsonl`의 `our_version_at_send` 28, `expect_path` = `docs/selection-argument-12.md`, 2026-11-27 18:46–19:09 UTC) × 읽을 수 있는 맵 일곱(senja, oresund, fano, dovre, hallands, tjorn, heimaey) = **70판**(지시문의 64는 옛 값으로 읽음, 방법 1). 고정 다섯(EMPEROR Tung, Pantheon, Torsko, Cookie SE, Erebus: 같은 PIN)과 다른 다섯(Merch Trader, TF, O(1), The Flotte Experience, AlphaDuck: 최신 제출)이다. 판은 모두 서버에서 끝났고 리플레이를 받았다(`dl28_log.txt`: 70판, 실패 0, 따로 둔 판 0, 금지 맵 0).
- **금지·따로 둔 판**: 채점 맵 다섯과 판정 맵 셋(lofoten, samso, inari)은 열지도 돌리지도 해독하지도 않았다. `common28.py`가 맵을 단정하고(`SEEN_FORBID`), 두 팀 id로 `tools/replay/holdout.py`와 `graphfeat.refuse_holdout`를 거친다(따로 둔 판 0). `ops/cache/match_info`의 내용은 출력하지 않았다(mapSeed는 프로그램 안에서만 읽음). 이 폴더를 위해 티켓 열 장의 `match info`만 받았다(리플레이를 해독하는 `collect`는 쓰지 않음). 리플레이는 레포 밖 스크래치(`$FLORENT_SCRATCH` = `/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent`, 그 옆 `arg12mat/`)에 있다.
- **올림 폴더**: `mkup28.py`(= `experiments/2026-11-27-build-pkg3/mkup.py` 사본)로 코드 9c3b0b9에서 다시 만들었다: **pkg3 `3cb0dfb6a75c2a8e`**(28파일, 올린 것과 같은 해시), off `68b5bbd540bdd7cb`, 로그 사본 pkg3log `b381ea44d9b8594f`, noc1log `77fbbcda6ba0e007`(C1 끔), noc2log `ef889e57e9dfa96d`(C2 끔), baselog `bfe57b769d33b4e2`, c3log `563da8e5354d166d`(base26 + C3)(`mkup28_log.txt`). 작업 트리의 `bots/`는 쓰지 않았다.
- **같은 인형 앞**: 서버 판의 상대 기록 인형(record)에 서버 자리와 mapSeed, `--tle 10`. 반사실 쌍은 두 팔 기록 판의 서버 판과의 첫 갈림 가운데 이른 쪽 − 1부터 둘 다 react 인형이다(`PUPPET_REACT_FROM`).
- **도구**(새 폴더, 낡은 폴더는 안 고침): `common28.py`, `dl28.py`, `mkup28.py`, `run28.py`(70판 다시 두기: 올림 사본 동일성, 로그 사본, C1·C2 반사실 쌍), `lib28.py`, `ident28.py`, `fired28.py`, `cf28.py`+`cfsum28.py`, `c3n28.py`, `c3a28.py`(select/run/analyze), `lausum28.py`, `react28.py`, `lever28.py`, `readme28.py`. 아래 표는 그 로그(`*_log.txt`)와 `*.md`·`*.json`의 값이다.
""")
P("## 1. 동일성 (항목 1)\n")
idt = rd("ident28_log.txt")
P("올림 폴더 pkg3를 서버 자리·mapSeed·상대 기록 인형으로 다시 돌려 서버 리플레이와 견줬다(`run28.py`, `run28_log.txt`, `runs/*.json`; 판별 표는 `ident28_log.txt`).\n")
P(section(idt, "server games", "\ngames with any divergence"))
P("\n" + section(idt, "games with any divergence", "\nper game") + "\n")
P("따로 둔 판·금지 맵: 다시 두기 전에 맵 단정과 `Holdout.why`(두 팀 id)로 걸렀고 걸린 판은 0, 해독 전에 거부된 판은 0이다. 서버 판 70판의 해독은 모두 읽을 수 있는 맵 일곱에서다.\n")
P("## 2. 맞게 켜졌나 (항목 2)\n")
P("한 판 수: 비-oresund 판(상대마다 6판, 고정 다섯 30판, 다른 다섯 30판, 합 60판). 띠(12.8, n = 30): C1 `raid name`이 있는 판 ≥ 21, C2 `pass spike`(≤ r300)가 있는 판 ≥ 19, C3 `lau avoid`·`stepoff`·`stand_drop` 가운데 하나가 있는 판 ≥ 5. 띠는 고정 다섯에만 쓰고, 다른 다섯은 서술이다(방법 3).\n")
fd = rd("fired28.md")
P(fd)
nn = [x for x in fired if x["team"] in L.common.PINNED and x["map"] != "oresund"]
P("\n**고정 다섯 30판의 띠 비교(사실)**: C1 이름 %d (띠 ≥ 21), C2 pass spike ≤ r300 %d (띠 ≥ 19), C3 avoid/stepoff/stand_drop %d (띠 ≥ 5).\n" % (
    sum(1 for x in nn if x["names"]), sum(1 for x in nn if any(s[0] <= 300 for s in x["pass_spikes"])), sum(1 for x in nn if any(x["lau"].get(k) for k in ("lau avoid", "lau stepoff", "lau stand_drop")))))
fl = rd("fired28_log.txt")
P("\n### 띠 아래의 이유 줄\n")
P("C1: 고정 다섯 30판은 모두 이름이 섰다(띠 아래 판 없음). 이름이 없는 판은 다른 다섯의 1판이다(아래, `[other]`).")
a = fl.index("### games with no C1 name")
b = fl.index("### games with no C2")
P("\n```\n" + fl[a:b].strip() + "\n```\n")
c = fl.index("### games with no C3")
P("C2: `pass spike` ≤ r300이 없는 판(비-oresund, `[pinned]` = 띠를 쓰는 고정 다섯, 12판; `[other]` = 서술). `skip` = 규칙 칸 곁에 섰지만 그 턴이 의무 갈래였던 첫 라운드, `none reach` = 적 쪽 반에 든 빌더-라운드(r150, 판 끝 줄 등), `enter` = 적 쪽 반에 처음 든 빌더 라운드.\n\n```\n" + fl[b:c].strip() + "\n```\n")
P("C3: 고정 다섯 30판에서 14판이 켜져 띠(≥ 5)를 넘었다. C3 줄이 없는 판의 `lau` 줄(`lau known` 유무)은 `fired28_log.txt`의 \"games with no C3\" 절과 `fired28.json`에 있다(`[pinned]`/`[other]` 표시).\n")
P("### C1 이름 라운드와 `raid roam` (§14.1)\n")
rows = []
for lab, teams in (("고정 다섯", L.common.PINNED), ("다른 다섯", L.common.OTHERS), ("열", L.common.TEN)):
    sel = [x for x in fired if x["team"] in teams and x["names"]]
    nr = sorted(n[0] for x in sel for n in x["names"][:1])
    roam = sum(1 for x in sel if x["names"][0][3] == "1")
    rows.append((lab, len(sel), nr[0] if nr else "-", L.med(nr), nr[-1] if nr else "-", roam, sum(1 for x in sel if x["roams"]), sum(1 for x in sel if len(x["names"]) > 1)))
P(L.table(("그룹", "이름 판", "이름 라운드 최소", "중앙", "최대", "roam=1로 이름(HB_ROAM)", "`raid roam` 줄이 있는 판", "이름이 둘 이상(흔들림)"), rows))
P("\n판마다 이름 라운드·`roam`·`claimed`·`en`은 `fired28.json`의 `names`, 첫 `raid roam` 라운드는 `roams`에 있다.\n")
P("### 잘못 켜짐 (12.6 w1–w6, v1–v5, z1–z3; 참값 = 그 판 리플레이, 방법 5–8)\n")
tot = collections.Counter()
for x in fired:
    for k, v in x["wrong"].items():
        tot[k] += len(v)
chk = collections.Counter()
for x in fired:
    chk.update(x["n_checked"])
P("검사한 줄: `raid name` %d, C1 `raid spike` %d, C2 `pass spike` %d, `lau` 줄 %d. 정의마다 센 수:\n" % (chk["names"], chk["raid_spikes"], chk["pass_spikes"], chk["lau_lines"]))
keys = ["w1", "w2", "w3", "w4", "w5", "w6", "flicker", "v1", "v2", "v3_w3", "v3_w4", "v3_w5", "v4", "v5", "z1", "z1_know", "z2_stepoff_mine", "z3_forced_sel", "info_pass_outside_raid_interval"]
P(L.table(("정의", "수 (70판)") + tuple(), [(k, tot.get(k, 0)) for k in keys]))
P("\n`z1_know` = 지도에는 있고 참값에 없는 런처(그 칸에 전에 런처가 있었고 이미 없음: 앎 갈래). `info_pass_outside_raid_interval` = 원정꾼이었거나 될 빌더가 원정 기간 밖에서 C2로 놓은 것(v1이 아님, 방법 7). 정의별로 걸린 판과 값은 `fired28.json`의 `wrong`과 `fired28_log.txt` 끝에 있다.\n")
P("### C3 줄 (켜진 판의 사실)\n")
P(rd("lausum28_log.txt").split("\n", 1)[1])
P("\n## 3. 제 몫 (항목 3: C1·C2, 같은 판 반사실)\n")
P("판마다 첫 장면만 센다. 반사실 = 그 부품만 끈 판(noc1log / noc2log), 같은 react 인형, FROM부터. F1은 진짜 서버 판과 팔의 react 판의 첫 갈림이 없거나 b + 9보다 뒤, F2는 12.3 + 14.2 면제 뒤 남은 PUPPET 실패 줄이 0이다. 장면마다의 표는 `cf28_scenes.md`다.\n")
cs = rd("cfsum28.md")
P(section(cs, "### C1: scenes", "## Item 4"))
P("\n## 4. 비용 (항목 4: C1·C2, 12.2 + 13.3)\n")
P(section(cs, "## Item 4", "## 12.9").split("\n", 2)[2])
P("\n## 5. 해로움 칸 (항목 5)\n")
P(section(cs, "## Item 5").split("\n", 2)[2])
P("\n장면별·판별 표(해로움의 판마다 값, 필터 값)는 `cf28_scenes.md` 끝에 있다.\n")
P("\n## 6. C3 (항목 6)\n")
P("### (ㄴ) v28 서버 판과 v20 창 바탕 (12.5 + 13.2)\n")
P(rd("c3n28_log.txt").split("\n", 1)[1].replace("\n## ", "\n#### "))
c3 = json.load(open(os.path.join(HERE, "c3n28.json")))
drows = [(x["team"], x["map"], x["gid"][:8] + x["gid"][-2:], d["r"], d["cls"], d.get("older"), d.get("known_truth"), d.get("known_dl"), d.get("y4"), d.get("y5"), d.get("y3_candidate")) for x in c3["v28"] for d in x["deaths"]]
P("\nv28 서버 판의 던짐 죽음 전부(우리 빌더가 지뢰 위로 던져져 죽음, 비-oresund):\n")
P(L.table(("상대", "맵", "판", "라운드", "갈래(new/known/unseen/none)", "빌더가 곁 런처 모두보다 먼저 태어남", "알던(truth)", "알던(DL)", "y4 noexit", "y5 forced", "y3 후보"), drows))
P("\nP46 결과(`docs/build-pkg3-2026-11-27.md` 1.1: 지은 라운드의 런처는 그 라운드에 던지지 않고, 먼저 태어난 빌더는 런처의 첫 턴 전에 비켜설 수 있음)에 따라 y1(새 런처) 던짐 죽음은 \"설명되지 않음\"의 후보다(판정은 메인 세션). 이 표본의 y1은 %d건, 그 가운데 같은 빌더에 `lau noexit`(y4)가 있는 것 %d건이다.\n" % (sum(1 for r in drows if r[4] == "new"), sum(1 for r in drows if r[4] == "new" and r[8])))
P("\n### (ㄱ) 바탕 기록 위의 켬 (7.2, 12.3, 12.5, 12.7)\n")
P(rd("c3a28.md"))
P("\n### C3 (ㄱ)의 판마다 줄\n")
ca = json.load(open(os.path.join(HERE, "c3a28.json")))
crow = []
for x in ca:
    if x.get("dropped") or x.get("error"):
        crow.append((x["team"], x["gid"][:8] + x["gid"][-2:], x["map"], x["src"], "-", "dropped/err", "", "", "", "", ""))
        continue
    crow.append((x["team"], x["gid"][:8] + x["gid"][-2:], x["map"], x["src"], "r%s" % x["scene"][0], "hit" if x["hit"] else "miss", "indistinct" if x["indistinct"] else "", x["f1"]["ok"], (x["f2"] or {}).get("ok"),
                 "arm Ti %s / ref %s (r%s)" % (x["harm"]["arm_ti"], x["harm"]["ref_ti"], x["harm"]["r"]), "deaths %s/%s; stand_drop arm %s; defend lines %s/%s" % (x["harm"]["deaths_arm"], x["harm"]["deaths_ref"], x["harm"]["arm_counts"].get("stand_drop", 0), x["harm"]["arm_counts"].get("defend_lines", 0), x["harm"]["ref_counts"].get("defend_lines", 0))))
P(L.table(("상대", "판", "맵", "출처", "장면", "(ㄱ) 사실", "", "F1", "F2", "r300 Ti", "해로움 서술(r_part 뒤 우리 빌더 죽음 팔/참조, stand_drop, defend 줄 수 팔/참조)"), crow))
P("\n(ㄱ)의 \"잴 수 없음\" 몫(F1 또는 F2가 서지 않은 장면 / 장면): 부품이 하나이므로 상대를 합쳐 %d / %d다.\n" % (sum(1 for x in ca if not (x.get("dropped") or x.get("error")) and not (x["f1"]["ok"] and (x["f2"] is None or x["f2"]["ok"]))), sum(1 for x in ca if not (x.get("dropped") or x.get("error")))))
P("\n판마다 줄은 `c3a28_log.txt`와 `c3a28.json`에 있다.\n")
rs = rd("react28_log.txt")
P("\n## 7. 상대의 반응 (§7.5)와 §12.9 사전 등록 시험 (항목 7)\n")
P(rs.split("\n", 1)[1].replace("\n## ", "\n### "))
P("\n(`kind=cut|ring` 가시당 이득 표는 §4 끝의 \"12.9\" 표다.)\n")
P("\n## 8. 지렛대 서술 (항목 8)\n")
P(rd("lever28_log.txt").split("\n", 1)[1])
P("\n")
P(rd("interp28.md"))
open(os.path.join(HERE, "README.md"), "w").write("\n".join(out))
print("README.md written, %d bytes" % len("\n".join(out)))
