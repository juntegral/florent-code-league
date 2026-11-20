#!/usr/bin/env python3
"""One note per v10 candidate game of ops/deep_queue.jsonl (experiments/deep-reads/2026-11-21/<match>_<n>.md): the scenes of
docs/selection-argument-homecut.md section 7 seen in that game and its lines toward the section-8 verdicts, from the
derived files of this folder (scene_server.jsonl, episodes_v10.jsonl, go_home_v10.jsonl; no replay is opened here), plus
the deep reading for the five games of deep_selection.json (deep_reads.json, written by hand after reading deep/Dn.txt).
Prints one line per game: match, game, the --result text for ops/deep_queue.py close.
  python3 -I experiments/2026-11-21-v10-server/notes.py"""
import json
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(ROOT, "experiments", "deep-reads", "2026-11-21")
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-20-replay-reading"))
import rr  # noqa: E402
from stand_check import reach, sensed  # noqa: E402

REL = "experiments/2026-11-21-v10-server/"


def rd(p):
    return [json.loads(l) for l in open(os.path.join(HERE, p)) if l.strip()]


S = {s["meta"]["gid"]: s for s in rd("scene_server.jsonl") if s["meta"]["version"] == 9}
order = [g for g in sorted(S, key=lambda k: (S[k]["meta"]["completed_at"], S[k]["meta"]["n"]))]
EP = defaultdict(list)
for e in rd("episodes_v10.jsonl"):
    EP[e["gid"]].append(e)
GH = {x["gid"]: x for x in rd("go_home_v10.jsonl")}
SEL = {x["gid"]: x["label"] for x in json.load(open(os.path.join(HERE, "deep_selection.json")))["games"]}
DR = json.load(open(os.path.join(HERE, "deep_reads.json"))) if os.path.isfile(os.path.join(HERE, "deep_reads.json")) else {}
# first-six memberships (verdict_server.py / calc_v10.py orders)
sense_g = [g for g in order if any(e["vis"] and not e["spike"] for e in S[g]["hits"]) and True]
heal_g = [g for g in order if S[g]["meta"]["map"] != "oresund" and any(
    reach(e) and (e.get("max_per_round") or 1) == 1 and sensed(e) for e in EP[g] if e["type"] == "HIT")]
reb_g = [g for g in order if S[g]["meta"]["map"] != "oresund" and any(k["hit"] for k in S[g]["kills"])]


def note(gid):
    s = S[gid]
    m = s["meta"]
    eco = m["map"] == "oresund"
    L = []
    L.append("# %s, %s, game %s (%s): %s %s" % (m["opponent"], m["map"], m["n"], m["kind"], "승" if m["won"] else "패", m["win_condition"]))
    L.append("")
    L.append("> 깊은 읽기 대기열의 후보 판(우리 서버 버전 9 = `bots/v10` 1차 후보). 리플레이만 읽었다(서버에는 봇 기록이 없다). 판정 규칙은 "
             "`docs/selection-argument-homecut.md` 7·8절(커밋 10d9788), 묶음 판정은 `%sverdict.md`." % REL)
    L.append("")
    L.append("- 경기 `%s`, 판 %s, 우리 자리 %s, 끝 라운드 %d, 출처 줄 `%sscene_server.jsonl`(gid `%s`)." % (
        m["match_id"], m["n"], m["us"], s["turns"] - 1, REL, gid))
    if not eco:
        ms = rr.milestones(rr.cached_series(m))
        L.append("- 계획 단계(rr.milestones): %s." % ", ".join("%s %s" % (k, ms[k]) for k in ("v_conn", "stock60", "go", "stock140", "place", "fire", "end")))
    else:
        L.append("- 경제 맵: 사격과 빌더의 받는 행동은 돌지 않는다(`bots/v10/builder.py:1255`, `:1265`의 `not self.eco`). "
                 "home.sense(코어)만 돈다. line.* / gate.* 는 **조건 밖**.")
    L.append("- 상대가 우리 건물에 처음 손댄 때: %s." % ("없음(손대지 않은 판)" if s["touched"] is None else "r%d, %s" % (s["touched"], s["touch_kind"])))
    L.append("")
    L.append("## 본 장면")
    L.append("")
    hv = [e for e in s["hits"] if e["vis"] and not e["spike"]]
    c2 = sum(1 for e in hv if e["cls_delay"] is not None and e["cls_delay"] <= 2)
    a3 = sum(1 for e in hv if e["alert_delay"] is not None and e["alert_delay"] <= 3)
    nc = [a for a in s["alert_eps"] if a["cause"] == ["none"]]
    L.append("- **home.sense**: 코어 시야 안 타격(가시 옆 제외) %d, 그 가운데 2라운드 안 cls 변화 %d, 3라운드 안 알림 칸 실림 %d. 알림 묶음 %d%s. PRESSED %d라운드, CUT %d라운드." % (
                 len(hv), c2, a3, len(s["alert_eps"]),
                 (", 그 칸에 [ra−4, ra] 안의 적 원인이 없는 것 %d(그 칸에는 그 전에 적 피해가 있었다: `%sdiag_server.txt` (c))" % (len(nc), REL)) if nc else "",
                 s["cls_rounds"].get("1", 0), s["cls_rounds"].get("2", 0)))
    if not eco:
        ep = [e for e in EP[gid] if e["type"] == "HIT"]
        rs = [e for e in ep if reach(e) and (e.get("max_per_round") or 1) == 1 and sensed(e)]
        hh = sum(1 for e in rs if e["heals"] > 0)
        al = sum(1 for e in rs if not e["killed"])
        hk = [e for e in s["hits"] if e["heals"] and e["killed"] is not None]
        L.append("- **line.heal** (사전 등록 검출기 = `calc.py`의 reach·sensed, `%scalc_v10.py`): 닿을 수 있고 보인 k=1 HIT 묶음 %d, 치료 %d, 끝에 살아 있음 %d%s. "
                 "scene.py 검출기로는 줄 칸 치료 %d번, 치료한 타격 묶음 %d 가운데 나중에 깨진 것 %d." % (
                     REL, len(rs), hh, al, (" → 절반 이상 치료: %s" % ("예" if hh * 2 >= len(rs) else "아니오")) if rs else "",
                     s["line_heals"], sum(1 for e in s["hits"] if e["heals"]), len(hk)))
        un = [e for e in s["hits"] if not e["reachable"] and not e["spike"]]
        if un:
            L.append("  - 카드 예측 재료: 닿을 수 없는 타격 %d, 그 가운데 치료 %d, 끝까지 버팀 %d." % (
                len(un), sum(1 for e in un if e["heals"]), sum(1 for e in un if e["held"])))
        hkill = [k for k in s["kills"] if k["hit"]]
        r2 = [k for k in s["rebuild2"] if k["healed_before"]]
        ld = [p for p in s["reopen_reports"] if p["kind"] == "ld"]
        first_hk = min([k["r"] for k in hkill]) if hkill else None
        reo = [x for x in s["reopen"] if first_hk is not None and x[0] >= first_hk]
        L.append("- **line.rebuild**: 타격 뒤 깨진 줄 칸 %d; 치료하던 칸이 깨진 것 %d, 그 칸에 2라운드 안 다시 지음 %d(치료하던 빌더가 %d); "
                 "R_REOPEN(끊긴 하베스터) 보고 %d; 첫 타격-깨짐 뒤 게시판 닫힘→열림 %d; 살아 있는 적 가시 범위 안 다시 지음 %d." % (
                     len(hkill), len(r2), sum(1 for k in r2 if k["rebuilt2"]), sum(1 for k in r2 if k.get("by_healer")), len(ld), len(reo),
                     len(s["rebuild_in_spike_detail"])))
        deps = s["departures"]
        if deps:
            parts = []
            for d in deps:
                ri = ", ".join("#%d→(%d,%d) 출격조 %s, 거리 r+5 %s r+10 %s" % (i["num"], i["tile"][0], i["tile"][1], "예" if i["in_squad_r_r3"] else "아니오",
                                                                       i["dist"]["5"], i["dist"]["10"]) for i in d["resp_info"])
                parts.append("r%d cls %d 출격조 %s%s" % (d["r"], d["cls"], d["squad"], ("; 알림 받은 빌더 " + ri) if ri else ""))
            L.append("- **gate.reserve**: 출발 %d번: %s. 설계 정의의 위반(출발 라운드에 실린 응답자가 출격조): %d." % (
                len(deps), " / ".join(parts), sum(len(d["violation"]) for d in deps)))
        else:
            L.append("- **gate.reserve**: 출발 없음.")
        gh = GH.get(gid)
        if gh and gh.get("deps"):
            d = gh["deps"][0]
            L.append("  - 분석용 정의(`experiments/2026-11-21-homecut-why/go_home.py`)의 첫 출발: r%d %s, 30라운드 뒤 이어진 하베스터 변화 %+d, PLACE %s, FIRE %s." % (
                d["rg"], d["class"], d["conn_d30"], d["place"], d["fire"]))
    L.append("")
    L.append("## 판정에 드는 줄")
    L.append("")
    if gid in sense_g[:6]:
        L.append("- home.sense: 코어 시야 안 타격이 있는 첫 여섯 판의 %d번째." % (sense_g.index(gid) + 1))
    if s["touched"] is None:
        L.append("- home.sense: 손대지 않은 판. 알림 %d(반증 조건: 1 이상이면 구현 오류)." % len(s["alert_eps"]))
    if eco:
        L.append("- line.heal / line.rebuild / gate.reserve: 조건 밖(경제 맵).")
    else:
        if gid in heal_g[:6]:
            L.append("- line.heal 행동: 첫 여섯 판의 %d번째." % (heal_g.index(gid) + 1))
        if gid in reb_g[:6]:
            L.append("- line.rebuild 행동: 끊는 손실이 난 첫 여섯 판의 %d번째." % (reb_g.index(gid) + 1))
        if any(d["cls"] for d in s["departures"]):
            L.append("- gate.reserve 행동: cls ≠ INTACT 출발이 있는 판.")
    if L[-1] == "":
        L.append("- 첫 여섯 판(또는 첫 네 판)의 어느 묶음에도 들지 않는다. 모든 판을 센 묶음 수치(`%sverdict_tables.txt`, `%scalc_v10.txt`)에만 든다." % (REL, REL))
    if gid == "04c00b6d-3f2c-4bb9-a657-5a2cb68c031c_6":
        L.append("- **gate.reserve 경계 사례(verdict.md 2.4, `%sborderline.txt`)**: r42 출발에서 (10,3)의 알림을 r37·r39에 받고 r41·r42에 "
                 "그 칸을 고치던 #0이 출격조 {0, 2}로 떠났다. 코어는 r41에 그 칸을 #1로 넘겼다(#1의 R_THREAT 보고). 설계 정의로는 위반 0이지만, "
                 "엄격 규칙(약하게 읽기)으로 반증 한 번으로 센다. #1이 남아 고쳤다." % REL)
    if gid in SEL:
        lab = SEL[gid]
        L.append("")
        L.append("## 깊게 읽기 (%s)" % lab)
        L.append("")
        L.append("기대는 `%sdeep_expect.md`(읽기 전에 커밋, 491da55), 시간순 기록은 `%sdeep/%s.txt`(`deepread.py %s`)." % (REL, REL, lab, lab))
        L.append("")
        for para in DR.get(lab, ["(작성 전)"]):
            L.append(para)
            L.append("")
    path = os.path.join(OUT, "%s_%s.md" % (m["match_id"], m["n"]))
    with open(path, "w") as fh:
        fh.write("\n".join(L).rstrip() + "\n")
    res = "%s %s r%d; sense %d/%d alert<=3r; %s" % ("W" if m["won"] else "L", m["win_condition"], s["turns"] - 1, a3, len(hv),
                                                   "eco: line/gate condition-out" if eco else "heal %s; reserve viol %d" % (
                                                       "%d/%d" % (hh, len(rs)) if rs else "no scene", sum(len(d["violation"]) for d in s["departures"])))
    if gid in SEL:
        res += "; deep read " + SEL[gid]
    return os.path.relpath(path, ROOT), res


def main():
    os.makedirs(OUT, exist_ok=True)
    for gid in order:
        p, res = note(gid)
        m = S[gid]["meta"]
        print("%s\t%s\t%s\t%s" % (m["match_id"], m["n"], p, res))


if __name__ == "__main__":
    main()
