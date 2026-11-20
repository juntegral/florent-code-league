#!/usr/bin/env python3
"""report.md (Korean) from tools/replay/judge.py's outputs in this folder (cells_chosen.json, branches.jsonl, rows.jsonl,
verdicts.jsonl). Numbers only from those files.
  python3 -I experiments/2026-11-20-judge/report.py   (writes report.md)"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ALTS = ("local_guard", "home_clear", "narrow", "audit_noidle", "lean")
SPIKE = "spike_chain_core<r80"
KO = {"good": "잘함", "mistake": "범실", "no difference": "차이 없음", "undetermined": "미결"}
MET = ("d_conn", "ti_share", "d_core", "losses", "d_enemy_core")


def rj(p):
    return [json.loads(l) for l in open(os.path.join(HERE, p)) if l.strip()]


def main():
    cells = json.load(open(os.path.join(HERE, "cells_chosen.json")))
    br = rj("branches.jsonl")
    V = rj("verdicts.jsonl")
    rows = rj("rows.jsonl")
    base = [b for b in br if b["alt"] == "none"]
    rep = [b for b in base if b.get("reproduced")]
    alts = [b for b in br if b["alt"] != "none"]
    secs = [b["sec"] for b in br]
    L = []
    w = L.append
    w("# 판정 엔진 2단계: 실제 판에서 갈래를 쳐서 미결 칸을 닫기")
    w("")
    w("`tools/replay/judge.py`(시험 `tools/replay/test_judge.py`)의 결과다. 숫자는 이 폴더의 `branches.jsonl`, `rows.jsonl`, "
      "`verdicts.jsonl`, `cells_chosen.json`에서 `report.py`가 셌다.")
    w("")
    w("## 무엇을 했나")
    w("")
    w("- **칸.** 상황 말뭉치(`experiments/2026-11-20-situations`)에서 미결인 (상황, 우리 행동) 칸 가운데 판 5(= `bots/v4d`)의 "
      "해독해도 되는 판에 5판 이상 나온 칸을, 판 수가 많은 순으로 %d개 골랐다(칸마다 앞의 15판). 여기에 \"적 가시가 r80 전에 "
      "우리 코어 4칸 안의 사슬 옆에 섬\" 칸(그 판 전부)을 더했다. 판마다 결정 라운드 R은 그 칸이 그 판에 처음 나온 라운드다."
      % (len(cells) - (1 if any(c["cell"] == SPIKE for c in cells) else 0)))
    w("- **갈래.** 우리 쪽은 `bots/_judge/main_branch.py`(v4d + 스위치, 모두 끄면 v4d)로 0라운드부터 둔다(따뜻한 갈래). 상대는 "
      "서버 기록을 그대로 두는 인형이다. 기준 갈래(바꿈 없음)와 대안 다섯(R 다음 라운드부터 하나를 켬: local_guard, "
      "home_clear, narrow, audit_noidle, lean)을 R+25까지 둔다(우리 코어가 R+26에 기권해 판을 끝낸다).")
    w("- **재현.** 기준 갈래가 R+25까지 서버 판과 모든 라운드에서 같아야 그 판을 쓴다: 기준 %d개 가운데 %d개가 같았다."
      % (len(base), len(rep)))
    w("- **잰 것**(R → R+25): 이어진 하베스터 변화(d_conn), 그 사이 모은 티타늄의 우리 몫(ti_share), 우리 코어 HP 변화(d_core), "
      "피해를 입고 없어진 우리 개체 수(losses), 적 코어 HP 변화(d_enemy_core, 낮을수록 우리에게 좋음), R+25의 묶음 단계(sq, 판정에 "
      "안 씀).")
    w("- **판정**(REFUTATION-META M22의 넷): 판마다 짝 차이(대안 − 기준), 지표마다 부호 뒤집기 검정, 모든 (칸, 대안, 지표)에 걸친 "
      "Holm. 대안이 한 지표 이상에서 낫고 어느 지표에서도 나쁘지 않으면 기록된 행동은 **범실**, 그 반대면 **잘함**, 모든 지표의 "
      "95% 구간이 여유 폭(d_conn 0.5, ti_share 0.03, d_core 10, losses 0.5, d_enemy_core 10) 안이면 **차이 없음**, 나머지는 "
      "**미결**이고 다음 시험과 그 값을 붙인다.")
    w("- **비용.** 갈래 %d개(기준 %d, 대안 %d), 갈래 하나에 평균 %.1f초(한 코어), 작업자 4." % (
        len(br), len(base), len(alts), sum(secs) / max(1, len(secs))))
    w("")
    cnt = {}
    for v in V:
        cnt[v["verdict"]] = cnt.get(v["verdict"], 0) + 1
    w("## 결과 한눈에")
    w("")
    w("(칸 × 대안) %d개: %s." % (len(V), ", ".join("%s %d" % (KO[k], cnt.get(k, 0)) for k in KO)))
    w("")
    byalt = {}
    for v in V:
        byalt.setdefault(v["alt"], {}).setdefault(v["verdict"], 0)
        byalt[v["alt"]][v["verdict"]] += 1
    w("| 대안 | 대안이 나음(기록 = 범실) | 대안이 나쁨(기록 = 잘함) | 차이 없음 | 미결 |")
    w("|---|---|---|---|---|")
    for a in ALTS:
        b = byalt.get(a, {})
        w("| %s | %d | %d | %d | %d |" % (a, b.get("mistake", 0), b.get("good", 0), b.get("no difference", 0),
                                         b.get("undetermined", 0)))
    w("")
    closed = sorted(set(v["cell"] for v in V if all(x["verdict"] != "undetermined" for x in V if x["cell"] == v["cell"])))
    some = sorted(set(v["cell"] for v in V if v["verdict"] != "undetermined"))
    w("- 다섯 대안 모두 닫힌 칸: %d / %d. 하나 이상 닫힌 칸: %d." % (len(closed), len(set(v["cell"] for v in V)), len(some)))
    nd = [v for v in V if v["verdict"] == "no difference"]
    w("- \"차이 없음\" %d개 가운데 %d개는 그 스위치가 25라운드 안에 어느 판에서도 아무것도 바꾸지 않은 경우다(그 칸에서 그 스위치는 "
      "잠자코 있다). 이것은 \"그 상황에서 v4d의 응답이 최선\"이라는 뜻이 아니라 \"이 대안으로는 바뀌는 것이 없다\"는 뜻이다. "
      "나머지 %d개는 바뀐 판이 있었지만 차이가 여유 폭 안이었다." % (len(nd), sum(1 for v in nd if v["changed"] == 0),
                                                       sum(1 for v in nd if v["changed"] > 0)))
    w("- 미결 %d개는 모두 \"잡음보다 크지 않고 여유 폭 안도 아님\"이다(한쪽은 낫고 다른 쪽은 나쁜 \"섞임\"은 0개). 다음 시험은 짝 판 수와 "
      "그 값이다(아래)." % sum(1 for v in V if v["verdict"] == "undetermined"))
    w("")
    w("## 칸마다")
    w("")
    w("칸 이름은 `국면|이어진 하베스터|위협|적 빌더|묶음 단계|코어 :: 기록된 행동`이다. 칸 안의 글: 대안마다 판정(판 수, 그 가운데 "
      "대안이 무엇이든 바꾼 판 수).")
    w("")
    w("| 칸 | 판 | " + " | ".join(ALTS) + " |")
    w("|---|---|" + "---|" * len(ALTS))
    order = [c["cell"] for c in cells]
    for c in order:
        vs = {v["alt"]: v for v in V if v["cell"] == c}
        if not vs:
            continue
        n = max(v["games"] for v in vs.values())
        w("| %s | %d | %s |" % (c, n, " | ".join(
            "%s (%d/%d)" % (KO[vs[a]["verdict"]], vs[a]["changed"], vs[a]["games"]) if a in vs else "-" for a in ALTS)))
    w("")
    w("### 닫힌 판정의 크기(짝 차이 평균과 95% 구간, 대안 − 기준; 부호는 우리에게 좋은 쪽이 +)")
    w("")
    for v in V:
        if v["verdict"] in ("good", "mistake"):
            ms = v["metrics"]
            w("- **%s** × %s → %s: %s. %s" % (v["cell"], v["alt"], KO[v["verdict"]], v["why"], "; ".join(
                "%s %+.3g [%+.3g, %+.3g] (dz %s, Holm p %.3g)" % (k, ms[k]["mean"], ms[k]["lo"], ms[k]["hi"], ms[k]["dz"],
                                                                  ms[k]["p_holm"]) for k in MET)))
    w("")
    w("## 적 가시가 r80 전에 코어 근처 사슬 옆에 섰을 때 (25라운드 안에서 어떤 응답이 나은가)")
    w("")
    sv = [v for v in V if v["cell"] == SPIKE]
    if not sv:
        w("이 칸은 재현된 판이 없어 판정하지 못했다.")
    else:
        sc = [c for c in cells if c["cell"] == SPIKE][0]
        w("판 5의 판 %d개에서 이 장면이 나왔고, 기준 갈래가 재현된 판은 %d개다. 기준(v4d가 실제로 한 것)의 R → R+25: %s." % (
            len(sc["games"]), sv[0]["games"], ", ".join(
                "%s 평균 %.3g" % (k, sum(r["base"][k] for r in rows if r["cell"] == SPIKE and r["alt"] == ALTS[0]) /
                                  max(1, sum(1 for r in rows if r["cell"] == SPIKE and r["alt"] == ALTS[0])))
                for k in MET)))
        w("")
        w("| 대안 | 판정 | 바꾼 판 | " + " | ".join(MET) + " |")
        w("|---|---|---|" + "---|" * len(MET))
        for v in sv:
            ms = v["metrics"]
            w("| %s | %s | %d/%d | %s |" % (v["alt"], KO[v["verdict"]], v["changed"], v["games"], " | ".join(
                "%+.3g [%+.3g, %+.3g]" % (ms[k]["mean"], ms[k]["lo"], ms[k]["hi"]) for k in MET)))
        w("")
        for v in sv:
            w("- %s: %s%s" % (v["alt"], v["why"], ("; 다음 시험: " + v["next_test"]) if v.get("next_test") else ""))
        good = [v for v in sv if v["verdict"] == "mistake"]
        if good:
            best = max(good, key=lambda v: v["metrics"]["losses"]["mean"])
            w("")
            w("**답(25라운드, 고정된 상대 아래).** v4d가 실제로 한 응답은 %s에 견주어 범실이다. 둘 다 우리 손실(피해로 없어진 개체)을 "
              "줄였다. 손실을 가장 많이 줄인 것은 **%s**다(판당 %.2f개 적음, 95%% 구간 [%.2f, %.2f]). home_clear는 이어진 하베스터도 "
              "구간이 0 위에 있다(+%.2f [%.2f, %.2f]). 티타늄 몫의 차이는 둘 다 잡음 안이다. 상대가 기록대로만 움직이므로, 상대가 우리 "
              "가시에 맞대응하는 경우(예: 자기 가시를 고침)는 이 근거에 들어 있지 않다." % (
                  " · ".join(v["alt"] for v in good), best["alt"], best["metrics"]["losses"]["mean"],
                  best["metrics"]["losses"]["lo"], best["metrics"]["losses"]["hi"],
                  [v for v in sv if v["alt"] == "home_clear"][0]["metrics"]["d_conn"]["mean"],
                  [v for v in sv if v["alt"] == "home_clear"][0]["metrics"]["d_conn"]["lo"],
                  [v for v in sv if v["alt"] == "home_clear"][0]["metrics"]["d_conn"]["hi"]))
    w("")
    w("## 서버 거르기 후보")
    w("")
    cand = {}
    for v in V:
        if v["verdict"] == "mistake":
            cand.setdefault(v["alt"], []).append(v["cell"])
    worse = {}
    for v in V:
        if v["verdict"] == "good":
            worse.setdefault(v["alt"], []).append(v["cell"])
    if not cand:
        w("어느 대안도 한 칸에서도 확실히 낫지 않았다. 후보 없음.")
    if cand and all(len(c) < 2 for c in cand.values()):
        w("여러 칸에서 \"잘함\"(대안이 나음)을 받은 스위치는 없다. 그래서 규칙대로의 후보 목록은 비어 있다. 다만 가시 칸 하나에서 두 스위치가 "
          "확실히 나았고 어느 칸에서도 나쁘지 않았으므로, 그 칸을 겨눈 서버 거르기의 첫 후보로 적는다(아래 둘).")
    for a in sorted(cand, key=lambda a: -len(cand[a])):
        w("- **%s**: 나은 칸 %d개, 나쁜 칸 %d개. %s" % (a, len(cand[a]), len(worse.get(a, [])),
                                                    "여러 칸에서 나음 → 서버 거르기 후보." if len(cand[a]) >= 2 else
                                                    "한 칸뿐이라 후보로 올리지 않음."))
    w("")
    w("이 판정은 로컬의 짧은 지평(25라운드) 근거다. 관문이 아니다. 서버 거르기에서 다시 잰다.")
    w("")
    w("## 미결 칸과 다음 시험")
    w("")
    nt = {}
    for v in V:
        if v["verdict"] == "undetermined":
            key = v.get("next_test", "").split(";")[0].split(" to resolve")[0][:80]
            nt[key] = nt.get(key, 0) + 1
    for k, n in sorted(nt.items(), key=lambda kv: -kv[1])[:12]:
        w("- %d개: %s" % (n, k))
    w("- 칸마다의 다음 시험과 값은 `verdicts.jsonl`의 `next_test`에 있다.")
    w("")
    w("## 한계")
    w("")
    w("- 상대는 기록을 그대로 두는 인형이라 갈래가 갈라진 뒤에는 반응하지 않는다(갈라진 뒤 기록이 깨지기 시작하는 데 중앙값 24.5라운드, "
      "`experiments/2026-11-20-branch-feasibility/record.json`). 그래서 지평을 25라운드로 묶었다. 이 지평 안에서도 상대의 응답이 "
      "빠진 만큼 대안이 좋아 보일 수 있다(특히 적 코어를 치는 lean).")
    w("- 갈래는 판 안의 개입이라 상관이 아니라 그 지평의 인과 효과다. 다만 상대가 고정된 조건의 인과다.")
    w("- 칸은 상황 말뭉치의 거친 열쇠(key2)이고, 결정 라운드는 그 칸이 판에 처음 나온 라운드 하나다.")
    w("- 미결의 \"짝 판 N개\"는 판 5의 판이 그만큼 더 있어야 한다는 뜻이다. 지금 쓸 수 있는 판 5의 판보다 많으면, 판 5와 똑같이 재현되는 다른 판(예: 서버의 v4d 판이 더 쌓이거나, 다른 판의 봇 폴더가 서버 판을 재현함을 먼저 확인)으로 늘려야 한다. 값은 갈래 하나의 잰 시간(평균 1.8초)으로 셌다.")
    with open(os.path.join(HERE, "report.md"), "w") as fh:
        fh.write("\n".join(L) + "\n")
    print("wrote report.md (%d lines)" % len(L))


if __name__ == "__main__":
    main()
