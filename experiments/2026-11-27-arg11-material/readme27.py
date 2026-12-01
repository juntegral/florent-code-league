"""Writes README.md (Korean) from the JSON/markdown outputs of this folder (tables come from the scripts, not from hand transcription).
  python3 -I experiments/2026-11-27-arg11-material/readme27.py"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
TEAMS = ["EMPEROR Tung", "Pantheon", "Torsko", "Cookie SE", "Erebus"]
J = lambda n: json.load(open(os.path.join(HERE, n)))
def md(n):
    return open(os.path.join(HERE, n)).read()
def section(text, start, end=None):
    i = text.index(start)
    j = text.index(end, i + len(start)) if end else len(text)
    return text[i:j].rstrip() + "\n"
def row(label, vals, tot=True):
    s = "| %s | %s |" % (label, " | ".join(str(v) for v in vals))
    s += (" %s |" % sum(vals)) if tot else " — |"
    return s
def table(title_cols, rows):
    out = ["| 칸 | " + " | ".join(title_cols) + " | 합 |", "|---|" + "---|" * (len(title_cols) + 1)]
    out += rows
    return "\n".join(out) + "\n"

ni = J("ni27_counts.json")
nrows = J("ni27.json")
cn = J("count27.json")
ga = J("ga27.json")
rx = J("react27.json")
ss = J("spikeshare27.json")
O = []
w = O.append

w("# 논증 11 서버 판 자료 (묶음 2 \"가시 막기\", PKG2 = v27)\n")
w("2026-11-27. 기계 일(Sonnet), **사실과 수만** 적는다. 적중·빗나감·넣음의 판정은 하지 않는다(메인 세션 몫). `bots/`, 서버, 티켓, 활성 판은 건드리지 않았다. 규칙은 `docs/selection-argument-11.md` §7, §12, §13, §14(뒤 절이 앞 절을 이김)이다. 한국어 문서, 식별자·명령은 영어.\n")
w("## 0. 표본과 방법\n")
w("- **표본**: 티켓 다섯(`ops/challenges.jsonl`의 `our_version_at_send` 27, `expect_path` = `docs/selection-argument-11.md`, 보낸 때 2026-11-26 08:16–08:17 UTC) × 읽을 수 있는 맵 일곱(senja, oresund, fano, dovre, hallands, tjorn, heimaey) = 35판. 상대 다섯: EMPEROR Tung(자리 B), Pantheon(B), Torsko(A), Cookie SE(A), Erebus(A). 35판 모두 서버에서 끝났고(`fcode match info`) 리플레이를 받았다(`dl27_log.txt`: 70판 = 이 35판 + (ㄱ)·지렛대에 쓴 v20 holdn 35판, 실패 0, 따로 둔 판 0, 금지 맵 0).")
w("- **금지·따로 둔 판**: 채점 맵 다섯과 판정 맵 셋(lofoten, samso, inari)은 열지도 돌리지도 해독하지도 않았다. `common27.py`가 맵을 단정하고(`SEEN_FORBID`), 두 팀 id로 `tools/replay/holdout.py`를 거친다(따로 둔 판 0). `ops/cache/match_info`의 내용은 출력하지 않았다(mapSeed는 프로그램 안에서만 읽음). 리플레이는 레포 밖 스크래치(`$FLORENT_SCRATCH` = `/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent`, 그 옆 `arg11mat/`)에 있다.")
w("- **올림 폴더**: `mkup27.py`(= `experiments/2026-11-26-build-pkg2/mkup.py` 사본)로 다시 만들었다. 645d4ed와 HEAD(71db453)에서 모두 **pkg2 `fb6bb7d646d37fc1`**(main_pkg2.py, 27파일)이다(`mkup27_log.txt`). 같은 판의 로그 사본 pkg2log `966cfec3a0e26f4a`(main.py만 다름), nom1log `96f3aeb1d0606143`(PKG2_NOM1 = M1 끔), nom2log `c2b5fb29b6a98d28`(PKG2_NOM2 = M2 끔), baselog `f8cdc1447817d6fa`(PKG2_BASE = P5만).")
w("- **같은 인형 앞**: 서버 판의 상대 기록 인형(`branch.py` record)에 서버 자리와 mapSeed, `--tle 10`. 반사실 쌍은 두 팔의 서버 판과의 첫 갈림(r_div) 가운데 이른 쪽 − 1부터 둘 다 react 인형(`PUPPET_REACT_FROM`)이다(§14).")
w("- **도구**(새 폴더에 사본, 낡은 폴더는 안 고침): `common27.py`, `dl27.py`, `mkup27.py`, `run27.py`(= run26 꼴, 35 서버 판), `run2g.py`(= run2 짝 \"g\", v20 holdn 35판), `lib27.py`(DL 해석, 고리, 가시 죽음, 비용 규모), `truth.py`(복사), `ident27.py`, `count27.py`, `ni27.py`, `ga27.py`, `react27.py`, `lever27.py`, `spikeshare27.py`, `readme27.py`. 명령 줄은 각 `*_log.txt`/`*.md` 맨 위에 있다. 실패한 명령(`EXIT n`) 0건.\n")

w("## 1. 동일성 (항목 1)\n")
ident = md("ident27.md")
w("올림 폴더 pkg2를 서버 자리·mapSeed·상대 기록 인형으로 다시 돌려 서버 리플레이와 견줬다(`run27.py`, `run27_log.txt`, `runs/*.json`).\n")
w("```\n" + section(ident, "games 35", "\n| game").strip() + "\n```\n")
w("판별 표는 `ident27.md`. 서버 판 봇이 한 일은 `rec_pkg2log.err`의 `DL pkg2 ...` 줄이다(스크래치 `arg11mat/<match>_game_<n>/`).\n")

w("## 2. M1 켜짐 (항목 2; §7.1, §12.4, §13.4 B7, §13.6)\n")
gw, pc = cn["games_with"], cn["per_opponent"]
def g(k):
    return [gw[t].get(k, 0) for t in TEAMS]
def c(k):
    return [pc[t].get(k, 0) for t in TEAMS]
rows = [row("판 수", g("games")), row("고리 시작이 있는 판(k = 0도 셈)", g("with_ring_start")), row("고리 시작 k ≥ 1이 있는 판", g("with_ring_start_k1plus")), row("지뢰를 놓은 판", g("with_mine_laid")),
        row("흔들림: 같은 하베스터에 고리 시작 둘 이상인 판", g("with_wobble_harvester")), row("버려진 `ring_early` 고리가 있는 판", g("with_ring_early_abandoned")),
        row("고리 시작(k = 0)", ["%d (%d)" % (pc[t]["ring_starts"], pc[t]["ring_starts_k0"]) for t in TEAMS], False).replace("| |", "|") if False else row("고리 시작 수", c("ring_starts")),
        row("  그 가운데 k = 0", c("ring_starts_k0")), row("고리 끝 done", c("end_done")), row("끝 ti", c("end_ti")), row("끝 task", c("end_task")), row("끝 spiked", c("end_spiked")),
        row("끝 fail", c("end_fail")), row("끝 nostand", c("end_nostand")), row("끝 h_lost", c("end_h_lost")), row("끝 줄 없음(판 끝 / 빌더 죽음)", ["%d (%d / %d)" % (pc[t].get("end_open", 0), pc[t].get("open_game_end", 0), pc[t].get("open_dead", 0)) for t in TEAMS], False),
        row("놓은 지뢰", c("mines_laid")), row("  그 가운데 일찍(ring_early)", c("mines_early")),
        row("고리 일 라운드(§13.5)", c("job_rounds")), row("  걸음 / 짓기 자리 / 일찍 / 기다림", ["%d / %d / %d / %d" % (pc[t].get("job_walk", 0), pc[t].get("job_build", 0), pc[t].get("job_early", 0), pc[t].get("job_wait", 0)) for t in TEAMS], False),
        row("멈춤 라운드(ld / defend / emergency)", ["%d (%d / %d / %d)" % (pc[t].get("pause_rounds", 0), pc[t].get("pause_ld", 0), pc[t].get("pause_defend", 0), pc[t].get("pause_emergency", 0)) for t in TEAMS], False),
        row("mine_yield(우리 일이 제 지뢰를 부수고 지음)", c("mine_yield")), row("gun_blocked", c("gun_blocked")), row("V3ERR / 보고된 `errors`", ["%d / %d" % (pc[t].get("v3err", 0), pc[t].get("report_errors", 0)) for t in TEAMS], False),
        row("**잘못 켜짐 m1**", c("m1")), row("**m2 (빌더 시야 안)**", c("m2_sight")),
        row("  그 가운데 `ring_early`(h=0)이고 40라운드 안에 하베스터가 섬 / 안 섬(버려짐)", ["%d / %d" % (pc[t].get("m2_sight_early_h0_followed_by_harvester_40", 0), pc[t].get("m2_sight_early_h0_abandoned_40", 0)) for t in TEAMS], False),
        row("  그 가운데 `ring_early`가 아님", c("m2_sight_not_early")), row("m2 앎 갈래(시야 밖)", c("m2_knowledge_branch")),
        row("m3 (replan k=7 / buildfail 제 지뢰)", ["%d / %d" % (pc[t].get("m3_replan_k7", 0), pc[t].get("m3_buildfail_own_mine", 0)) for t in TEAMS], False),
        row("e12 (mine_yield 뒤 건물 없음)", c("e12_yield_unbuilt")), row("m4 (Ti 아닌 광석에 고리)", c("m4"))]
w(table(TEAMS, [r for r in rows]))
w("`count27.md`(판별 표, 세부 칸). 규칙의 띠(\"35판 가운데 31판 이상\", §12.4/§13.6)에 견줄 수는 판 수 행이다: 고리 시작이 있는 판은 35판 가운데 %d판이고, 없는 5판은 모두 oresund(경제 맵: 고리 일이 없음)다.\n" % sum(g("with_ring_start")))

w("## 3. M2 켜짐 (항목 3; §7.1, §12.4)\n")
rows = [row("다시 엶(`rekill open`)이 있는 판", g("with_rekill_open")), row("다시 엶 줄 수", c("rekill_open")),
        row("skip 줄: unseen", c("rekill_skip_unseen")), row("skip: notclosed", c("rekill_skip_notclosed")), row("skip: spike", c("rekill_skip_spike")), row("skip: enemy_bld", c("rekill_skip_enemy_bld")), row("skip: own_bld", c("rekill_skip_own_bld")),
        row("**n1** (다시 엶 때 8 이웃에 적 가시: 엄격 / 느슨)", ["%d / %d" % (pc[t].get("n1_strict", 0), pc[t].get("n1_loose", 0)) for t in TEAMS], False),
        row("**n2** (그 칸에 우리 하베스터·적 건물: 엄격 / 느슨)", ["%d / %d" % (pc[t].get("n2_strict", 0), pc[t].get("n2_loose", 0)) for t in TEAMS], False),
        row("**n3** (하베스터가 다시 서기 전 같은 칸을 두 번 엶)", c("n3"))]
w(table(TEAMS, rows))
w("띠(§12.4 \"4–20판\")에 견줄 수: 다시 엶이 있는 판 %d판. 다시 엶 목록(라운드, 칸)은 `count27.json`의 `rekill_opens`.\n" % sum(g("with_rekill_open")))

w("## 4. (ㄴ) 진짜 상대의 서버 사실, M1 (항목 4; §12.1, §12.2, §13.1, §13.4, §14)\n")
w("정의(적용한 읽기, 판단을 요하는 곳은 \"방법과 해석\"): 고리 하베스터 = 고리 시작이 있었던 우리 Ti 하베스터(고리는 시작 때 살아 있거나 그 뒤 처음 태어난 하베스터에 붙임). **고리 다 선** = 붙은 고리 가운데 끝이 `done`인 것이 있음(r_c = max(done 라운드, 태어난 라운드) ≤ 죽음). 가시 죽음 = losstag 규칙(죽는 라운드나 앞 라운드에 피해와 곁 적 가시의 사격), 가른 가시 = 그 하베스터 칸을 처음 쏜 적 가시. 갈래 순서는 `ni27.py` 머리말.\n")
def n(t, k):
    return ni[t].get(k, 0)
def nrow(label, k):
    return row(label, [n(t, k) for t in TEAMS])
rows = [nrow("고리가 붙은 Ti 하베스터", "ring_harvesters"), nrow("(고리만 있고 하베스터가 끝내 안 선 고리, 버려짐)", "abandoned_rings"),
        nrow("**고리 다 선 Ti 하베스터 (i)**", "complete"), nrow("  그 가운데 가시에 죽음", "complete_spike_death"), nrow("  그 가운데 다른 까닭으로 죽음(적 빌더 공격·센티넬·거너 등)", "complete_death_other"), nrow("  그 가운데 판 끝에 살아 있음", "complete_alive_at_end"),
        nrow("가시 죽음 갈래: e1 (고리 시작 때 우리 건물이 덮었다가 사라짐)", "cb_e1"), nrow("  e7 (늦음, 창 안)", "cb_e7"), nrow("  e7x (창 밖; 설명 안 됨)", "cb_e7x"),
        nrow("  e8a (지뢰가 적 빌더를 죽여 쓰임, 그 뒤 구멍)", "cb_e8a"), nrow("  e8b (적이 지움: 빌더 공격 3번 / 가시 타격)", "cb_e8b"), nrow("  e9 (제 지뢰를 부수고 지은 건물이 죽음)", "cb_e9"),
        nrow("  e10 (고리 시작 뒤 우리 임시 덮개가 사라짐)", "cb_e10"), nrow("  e11 (적 덮개를 부숨)", "cb_e11"), nrow("  e12 (부순 뒤 못 지음; 설명 안 됨)", "cb_e12"), nrow("  e13 (done인데 참값 구멍; 설명 안 됨)", "cb_e13"),
        nrow("  규칙 깨짐(지뢰가 선 칸에 가시) / 목록 밖", "cb_rule_break"),
        nrow("**e8b + e11 장면**", "e8b_plus_e11"),
        nrow("고리 다 선이 아닌 하베스터 (참고)", "not_complete"), nrow("  그 가운데 가시에 죽음", "notcomplete_spike_death")]
w(table(TEAMS, rows))
w("고리 다 선이 **아닌** 하베스터의 가시 죽음 갈래(마지막 고리의 끝으로 가름; §14 `fail` = 설명 안 됨): " + "; ".join(
    "%s %s" % (t, {k[3:]: v for k, v in ni[t].items() if k.startswith("nb_")}) for t in TEAMS) + "\n")
w("\n**(ㄴ)이 서는 조건의 사실 칸 (§13.1 (ii), 상대마다)**: 값만 적는다.\n")
rows = [nrow("(i) 고리 다 선 하베스터 수", "complete"),
        nrow("(ii-a) 고리 지뢰가 적 빌더를 죽인 고리 다 선 하베스터 수", "part_A_ringmine_killed_builder_H"), nrow("    그 지뢰 죽임 수(합)", "ring_mine_kills_total"),
        nrow("(ii-b) 고리 다 선 하베스터 곁에 적 빌더가 섰고(고리 칸의 체비쇼프 1 = 하베스터 체비쇼프 ≤ 2, **글자대로**) 9라운드 뒤 그 하베스터가 삶: 하베스터 수", "part_B_stood_cheb2_alive9_H"),
        nrow("(ii-b') 같은 읽기에서 고리 칸 위(하베스터 체비쇼프 1)에 선 경우만", "part_B2_stood_ringtile_alive9_H"),
        row("(ii) 서는가 (a 또는 b가 1 이상)", ["예" if (n(t, "part_A_ringmine_killed_builder_H") + n(t, "part_B_stood_cheb2_alive9_H")) >= 1 else "아니오" for t in TEAMS], False)]
w(table(TEAMS, rows))
w("**서술(§12.1, 결정에 안 씀)**: 우리 Ti 하베스터의 가시 죽음 몫을 v20 holdn 창(같은 상대, 같은 맵 일곱, oresund 뺌)과 나란히(`spikeshare27.md`):\n")
w(section(md("spikeshare27.md"), "| opponent", "EXIT 0"))
w("판별 표(고리 하베스터 130여 줄)와 갈래 정보는 `ni27.md`, `ni27.json`.\n")

w("## 5. (ㄱ) 바탕 기록 위의 켬 (항목 5; §13.3, §14, §7.2 비용, §13.5)\n")
w("`run2g.py`(v20 holdn 35판, 팔 PKG2_NOM2 = base26+P5+M1, 바탕 PKG2_BASE = base26+P5, 같은 인형, FROM = 두 팔 r_div 가운데 이른 쪽 − 1) 다음 `ga27.py`. 스모크 시험 `experiments/2026-11-26-build-pkg2/ga.md`와 **수가 같다**(바탕에 가시 죽음 22판, 막힘 18판, 상대별 3/4, 4/4, 2/3, 4/5, 5/6).\n")
ga_md = md("ga27.md")
w("```\n" + section(ga_md, "counts:", "\n## blocked cases").strip() + "\n```\n")
w("**막힘 판의 비용 수량**(R = r_death 읽기; R = r_shot은 `ga27.json`; 정의는 `ga27.py` 머리말):\n")
w(section(ga_md, "| game | opponent | map | horizon", "\n## not-blocked").strip() + "\n")
w("**막히지 않은 판(4)의 §7.2 갈래용 사실**(두 읽기 모두 같은 4판):\n")
for r in ga:
    if r["kill"] is None:
        continue
    w_ = r["death"]
    if not w_["blocked"]:
        nb = w_.get("nonblocked", {})
        w("- %s %s %s: 바탕 H %s r_death %d, 가시 S %s(놓임 %d); 팔: 가시가 S에 섬 %s, H 삶 %s, 팔 고리 %s, 팔 하베스터 %s → `%s`, 갈래 %s" % (
            r["gid"][:8] + r["gid"][-2:], r["team"], r["map"], tuple(r["kill"][:2]), r["kill"][3], tuple(r["kill"][4]), r["kill"][5], w_["spike_on_S"], w_["h_alive"],
            nb.get("arm_rings_on_ore"), nb.get("arm_harvesters"), nb.get("arm_case"), nb.get("arm_branch")))
w("")

w("## 6. 해로움 (항목 6; §13.2, 같은 인형 시점)\n")
rx_md = md("react27.md")
w("팔 = pkg2log react 판, 반사실 = PKG2_NOM1(M1 끔) react 판, 둘 다 서버 판 기록에서 FROM부터. `None`은 그 판이 그 라운드 전에 끝남. \"고리 행동\" = 팔의 첫 `ring mine`/`ring job`/`mine_yield` 줄이 r_part나 r_part − 1에 있음.\n")
w(section(rx_md, "per opponent (counts over", "\n## 7.").strip() + "\n")
w("판별 표(35줄, 결과 승자 포함)는 `react27.md` 6절.\n")

w("## 7. M2 몫 (항목 7; §7.2 M2)\n")
w("판마다 첫 다시 엶. 서버 보기 = 서버 판(팔) 대 nom2log react(반사실), 같은 인형 보기 = pkg2log react 대 nom2log react. 적중 형 = 엶 뒤 40라운드 안에 그 칸에 우리 Ti 하베스터가 서고 r_c..r_c+4가 이어짐 + 반사실에는 그 창에 그 칸 하베스터 없음.\n")
w(section(rx_md, "| game | opponent | map | opens (r, tile)", "\n## 8.").strip() + "\n")

w("## 8. 상대의 반응 R1–R4 (항목 8; §7.3, §12.4)\n")
w(section(rx_md, "### R1", "EXIT 0").strip() + "\n")

w("## 9. 지렛대 서술 (항목 9; `experiments/2026-11-26-lever-count/` 정의: graphfeat connected_ti, 그 라운드 턴 뒤 상태)\n")
lv = md("lever27.md")
w("r100, r150의 코어까지 이어진 Ti 하베스터 수, PKG2 서버 판 대 v20 holdn 창(같은 상대, 같은 맵). 자리가 다른 쌍(Cookie SE, Erebus: v27 A / v20 B)이 있어 같은 자리 쌍만의 표와 자리 무시 표를 둘 다 적는다. 고정(pin)은 v20 티켓과 v27 티켓이 같다(`ops/challenges.jsonl`의 `pin_match`, 다섯 모두 같은 id).\n")
w(section(lv, "## per opponent, same-seat pairs only", "all 35 v27 games").strip() + "\n")
w(section(lv, "all 35 v27 games").strip() + "\n판별 표(35줄)는 `lever27.md`.\n")

w("## 10. 방법과 해석 (규칙 문장이 정하지 않아 내가 고른 것; 메인 세션이 뒤집어도 됨)\n")
for t in [
 "**참값 판**: 서버 판 리플레이가 참값이다. DL 줄은 pkg2log 기록 판(서버 판과 첫 갈림 없음, §1)의 stderr이므로 서버 봇이 한 일과 같다.",
 "**\"고리 시작이 있는 판\"** (§13.6 띠): k = 0 시작(둘레에 깔 칸이 없음)도 시작으로 셌다. k ≥ 1 몫도 같이 적었다(둘 다 30). oresund 5판은 고리 일이 없어 상한이 30이다(§12.4 \"35판 가운데 31판 이상\"은 이 상한을 안 봤다).",
 "**m2**: 규칙 글자대로 \"하베스터가 참값으로 이미 없는데 지뢰를 놓고 광석이 놓는 빌더의 시야(r² ≤ 20) 안\"을 셌다. 켜짐 10줄은 **전부 `ring_early`(h=0) 지뢰**다: 앞 하베스터가 죽은 뒤 같은 일의 새 하베스터를 짓기 전에 깐 것이다. 8줄은 40라운드 안에 하베스터가 섰고(따라온 새 하베스터), 2줄(d330ff23_5 hallands)은 끝내 안 섰다(버려진 일찍 고리, §13.4 B7이 m2에서 빼고 따로 세라는 쪽). 앎 갈래(시야 밖)는 0이다. 둘을 어떻게 읽을지는 메인 세션이 정한다(내 읽기는 어느 쪽도 0으로 바꾸지 않았다).",
 "**버려진 `ring_early`(B7)**: 끝 줄이 있고 `h=0`, 일찍 지뢰 > 0인 고리를 셌다. 끝 까닭별로 적었다(done이 대부분): 하베스터가 끝내 서지 않았는지는 (ㄴ) 표의 \"하베스터가 끝내 안 선 고리\"(한 광석의 고리 가운데 하베스터가 그 뒤 안 선 것)와 다른 칸이다.",
 "**흔들림**: \"같은 하베스터에 고리 시작 둘\"을 `ni27.assign`(고리가 시작 때 살아 있거나 곧 태어날 하베스터에 붙음)으로 셌다. \"같은 광석\"(앞 빌드의 count.md 정의, 광석 33)도 `ores_with_2plus_starts`에 있다.",
 "**고리 다 선**: 붙은 고리 가운데 끝이 `done`인 것이 하나라도 있으면(가장 이른 done) 그 하베스터를 \"고리 다 선\"으로 센다. r_c = max(done 라운드, 하베스터 태어남). `ring_early`가 하베스터 서기 전에 done으로 끝난 것도 센다(h=0). 고리가 나중에 구멍이 나도 \"다 선\"에 남는다(구멍은 e8/e9/e10/e11).",
 "**갈래 순서**(복수가 맞을 때): 고리가 done이기 전에 가시가 놓였으면 e7(창 = 고리 시작 + 2k + 멈춘 라운드, 끝 줄의 `paused`) 또는 e7x(창 밖); 아니면 done 라운드의 그 칸 상태 X: 우리 지뢰 → 사라진 까닭(지뢰 터짐 = e8a, 적 빌더 공격이 그 라운드 앞 4라운드 안 = e8b, 적 가시 사격 = e8b, 우리 `mine_yield` 줄 = ours → 그 뒤 우리 건물이 서고 죽음 = e9, 짓지 못함 = e12); 우리 다른 건물 → 고리 시작 전에 선 것 e1, 시작 뒤에 선 것 e10; 적 건물이 값없이 사라짐 = e11(피해로 죽은 것은 \"목록 밖\"); done 라운드에 그 칸이 비었는데 고리 시작·진행 중 우리 건물이 덮었다가 done 전에 사라진 것은 e1/e10, 그것도 아니면 e13. e2(§7.2)는 e8b에 합쳤다(§13.1 e8b가 같은 일).",
 "**e8b의 \"3번 공격\"**: 적 빌더 공격 이벤트(그 칸을 겨눔)가 지뢰 사라진 라운드 앞 4라운드 안에 있으면 e8b(attack)로 셌다. R-MIN-02 값은 그대로다. e8b 판별은 `ni27.json`의 `branch_info`.",
 "**e4(defend/emergency 멈춤)**: 고리 다 선 하베스터에는 해당 없음(done으로 끝났으니). 고리 다 선이 아닌 하베스터에서 가시가 놓이기 전에 그런 멈춤이 있고 고리가 안 끝났으면 `e4_open`.",
 "**고리 다 선이 아닌 하베스터의 갈래**(참고 표): 마지막 고리의 끝 까닭으로 가름. `spiked` 끝, 끝 줄 없음(가시가 놓일 때까지 열림)은 고리 시작 + 2k + 멈춘 라운드 창에 견줘 e7 / e7x로 나눴다(창 밖 e7x는 \"설명 안 됨\" 후보). 창은 라운드 수이고 빌더가 다른 일로 걸은 시간도 든다(긴 걸음이 e7x가 되는 판이 있음).",
 "**(ㄴ) 조건 (ii-b)**: \"하베스터 곁(고리 칸의 체비쇼프 1)에 적 빌더가 섰고\"를 글자대로 \"적 빌더가 고리 칸에서 체비쇼프 ≤ 1 = 하베스터에서 체비쇼프 1–2\"로 읽어 셌다(느슨). 고리 칸 위(하베스터 체비쇼프 1)만 읽는 좁은 읽기(ii-b')도 적었다. 둘 다 \"그 라운드 r에 적 빌더가 있고 r + 9에 그 하베스터가 우리 것으로 서 있음\"이며 r ≥ r_c, 하베스터 죽음 전이다. r + 9가 판 끝 뒤면 세지 않았다. 적 빌더가 우리 시야에 있었는지는 보지 않는다(참값).",
 "**(ㄴ) 조건 (ii-a)**: 고리 칸(하베스터 체비쇼프 1)에 선 우리 지뢰가 적 빌더에게 터진 일(`mine_triggered`, 피해자가 적 빌더)을 센다. 지뢰가 어느 고리 일로 놓였는지는 가리지 않고 그 하베스터의 고리 칸이면 센다.",
 "**(ㄱ) 비용**: 지평 = min(바탕의 같은 칸 하베스터가 다시 섬, 팔 하베스터 죽음, R + 40)에 판 끝을 더함. 지뢰 값은 DL의 `hc`(하베스터 값)에서 floor(6 × (hc + 0.5) / 20)로 구했다(정확한 배율 = hc/20 사이; ±1 Ti 오차 가능). 배율 값 k% × 지출에서 지출은 리플레이에서 되살린 배율(건물 +1/+5/+10/+20 %)로 floor(기본값 × 배율)을 라운드 시작 값으로 합했다(같은 라운드 여러 짓기 순서는 모름, 어림). 되살린 배달 = (팔 이어진 라운드 − 바탕 이어진 라운드) × 2.5, 이어짐은 graphfeat 흐름 그래프의 코어 도달(그 하베스터 칸). 일 지연 = 그 광석의 고리(시작 ≤ 지평)의 `ring job` 줄 수(지평 안, 멈춤 뺌) × 2.5. 막힘(둘 다 읽기 두 가지)은 §13.3의 두 번째 형이 아니라 첫 형(가시가 S에 안 섬 + R+9에 H 삶)만 \"막힘\"으로 셌다(스모크와 같음, 두 읽기에서 같은 18).",
 "**(ㄱ) \"막히지 않은\" 판의 갈래**: `explain_nonblocked`(같은 `ni27` 갈래 함수)로 팔의 그 광석의 고리와 하베스터를 적었다. 팔에 그 광석의 고리도 하베스터도 없는 판(b2739e33_4)은 §7.2 갈래 목록에 칸이 없다(\"목록에 없는 모든 까닭\"인지 \"구분 안 됨: 두 팔이 고리 시작 전에 갈림\"인지는 규칙이 정하지 않음).",
 "**해로움 후보**(§7.2): \"팔의 r150 이어진 Ti 수 < 반사실\"이고 \"첫 갈림이 고리 행동\"이고 \"그 사이 가시 죽음의 차이가 없음\"을 동시에 만족하는 판. \"그 사이\" = [r_part, 150]의 Ti 하베스터 가시 죽음 수(팔 = 반사실). \"고리 행동\" = 팔의 첫 고리/yield 줄이 r_part 또는 r_part − 1에 있음. 2e944f24_6(tjorn)은 첫 줄 133, r_part 135라서 고리 행동이 아닌 것으로 셌다(앞 걸음 줄이 상태를 바로 가르지 않음). 어느 쪽 판도 r150 전에 끝나면(표의 None) 해로움 후보가 될 수 없다.",
 "**M2 몫**: 판마다 첫 다시 엶(r_o)만 봤다(F4). 이어짐은 r_c(엶 뒤 처음 이어진 라운드) .. r_c+4 모두 이어짐으로 읽었다(\"4라운드 넘게\" = 5라운드 연속). 갈래는 적 건물이 먼저 섬 / 새 적 가시(8 이웃, 엶 뒤 40라운드 안) / 판 끝 / 하베스터가 섰으나 이어지지 않음·죽음으로 사실만 적었고, \"유령 일\"과 \"받은 일꾼 없음\"은 로그에서 가를 직접 줄이 없어 `DL task_drop`(그 광석, 엶 뒤 60라운드)과 `DL commit claim ghost skip`(P5)을 그대로 적었다. 둘을 가르지 못한 판은 \"목록 밖\"으로 남는다.",
 "**R1**: 고리 장면 = 팔의 `done`으로 끝난 모든 고리의 [끝, +40] 창의 합집합. 새 적 가시 = 그 창 안에 놓인 적 가시 가운데 우리 코어 왼쪽 위 타일 기준 체비쇼프 ≤ 6이고 놓일 때 곁(체비쇼프 1)에 우리 컨베이어·스플리터가 있는 것. 같은 창을 반사실에도 대었다. 짝 = 그런 고리가 팔에 있는 판.",
 "**R2**: 서버 판의 고리 다 선 장면마다 [r_c, 죽음 또는 r_c+40]에 하베스터에서 체비쇼프 정확히 2이고 그 고리 칸 하나에서 체비쇼프 ≤ 1인 적 가시가 살아 있었나. \"보이면\"은 참값으로 읽었다(우리 시야는 안 봄). 지운 뒤 다시 놓기까지: 그 하베스터 고리 칸의 우리 지뢰가 적 가시·적 빌더 공격으로 사라진 라운드 → 그 칸에 놓인 다음 적 가시의 라운드. 창을 20라운드 넘겨 지워진 것까지 넣었다.",
 "**R3**: 우리 지뢰 가운데 그 칸이 어느 `ring start`의 하베스터 체비쇼프 1 칸인 것이 적 빌더에게 터진 일(서버 판). 판 수와 죽임 수.",
 "**R4**: 다가옴 = 고리 다 선 하베스터에서 체비쇼프 1–2 안에 든 적 빌더의 한 번 머묾(틈 ≤ 1라운드), [r_c, r_c+40]. \"떠남\" = 고리 칸(체비쇼프 1)에 서지 않고, 하베스터 체비쇼프 1 안에 건물을 짓지 않고(`builder_build`), 죽지 않은 것. 팔 = 같은 인형 react 팔(그 팔의 고리 다 선 하베스터), 반사실 = M1 끈 react 판에서 같은 칸의 같은 창(그 칸에 우리 하베스터가 서 있는 라운드만). 반사실에는 고리가 없다.",
 "**지렛대**: 정의는 lever26 그대로(`connected_ti`, 상태는 그 라운드 턴 뒤). 두 창의 판이 r150 전에 끝난 쌍은 그 칸에서 뺐다. oresund는 경제 맵이라 모든 하베스터가 이어져 8로 같다(표에 있음, 따로 뺀 합도 적음).",
 "**비교 한계**: 이 자료는 판정이 아니다. 서버 35판과 반사실 판은 같은 인형 아래 닫힌 계산이고 상대의 반응(R)은 인형이 정한다는 점은 §12.1이 이미 적었다."]:
    w("- " + t)
w("")
w("## 11. 막힌 것\n")
w("- 막힌 것 없음. 접근 못 한 도구·자료 없음. 로그인(fcode)은 되어 있었다.")
w("- 스크래치 경로: 낡은 스크립트의 하드코딩 경로(`eda0b06a-…`)는 이 컨테이너에 없어서 `$FLORENT_SCRATCH`로 바꿔 새 폴더에 사본으로 썼다(`common27.py`가 `FLORENT_SCRATCH`를 요구함).")
open(os.path.join(HERE, "README.md"), "w").write("\n".join(O))
print("README.md written", sum(len(x) for x in O))
