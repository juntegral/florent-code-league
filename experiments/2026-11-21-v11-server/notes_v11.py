#!/usr/bin/env python3
"""One note per v11 candidate game of ops/deep_queue.jsonl (experiments/deep-reads/2026-11-21/<match>_<n>.md): what each
pre-registered scene showed in that game, from the derived files of this folder (scene_v11.jsonl, episodes_v11.jsonl,
go_home_v11.jsonl, switch_scenes.jsonl; no replay is opened here), plus the deep reading of the three Big O games of
bigo_deep_selection.json (deep_reads_v11.json, written by hand after reading deep/Bn.txt and deep/Bn_ref.txt).
Rules: BASE (home.sense, line.heal, line.rebuild) docs/selection-argument-homecut.md sections 7-8; spawn.safe and
gate.reserve2 docs/selection-argument-2.md sections 7-8 as amended in 13. A copy of experiments/2026-11-21-v10-server/notes.py
with the v11 switch lines added. Prints one line per game: match, game, note path, the --result text for ops/deep_queue.py.
  python3 -I experiments/2026-11-21-v11-server/notes_v11.py"""
import json
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(ROOT, "experiments", "deep-reads", "2026-11-21")
sys.path.insert(0, HERE)
import games_v11  # noqa: E402
import rr  # noqa: E402

REL = "experiments/2026-11-21-v11-server/"
HIT_DMG = 2
HP = {"conveyor": 20, "harvester": 30, "barrier": 30, "spike": 40, "builder": 40}


def reach(e):            # = experiments/2026-11-21-homecut-selection/calc.py:70-73 (= calc_v11.py)
    k = max(1, e.get("max_per_round") or 1)
    return e["walk"] is not None and e["walk"] + 1 <= HP[e["kind"] if e["kind"] in HP else "conveyor"] // (k * HIT_DMG)


def sensed(e):           # = calc.py sensed()
    return bool(e.get("core_sees") or e.get("builder_sees_first"))


def rd(p):
    return [json.loads(l) for l in open(os.path.join(HERE, p)) if l.strip()]


S = {s["meta"]["gid"]: s for s in rd("scene_v11.jsonl")}
order = [g for g in sorted(S, key=lambda k: (S[k]["meta"]["completed_at"], S[k]["meta"]["n"]))]
EP = defaultdict(list)
for e in rd("episodes_v11.jsonl"):
    EP[e["gid"]].append(e)
GH = {x["gid"]: x for x in rd("go_home_v11.jsonl")}
SW = {x["gid"]: x for x in rd("switch_scenes.jsonl")}
SEL = {x["gid"]: x for x in json.load(open(os.path.join(HERE, "bigo_deep_selection.json")))["games"]}
DR = json.load(open(os.path.join(HERE, "deep_reads_v11.json")))
sense_g = [g for g in order if any(e["vis"] and not e["spike"] for e in S[g]["hits"])]
heal_g = [g for g in order if S[g]["meta"]["map"] != "oresund" and any(
    reach(e) and (e.get("max_per_round") or 1) == 1 and sensed(e) for e in EP[g] if e["type"] == "HIT")]
reb_g = [g for g in order if S[g]["meta"]["map"] != "oresund" and any(k["hit"] for k in S[g]["kills"])]
BORDER = {"b12ac9a4-79e7-4da3-a7ef-4904eceb7c12_2": 60, "b12ac9a4-79e7-4da3-a7ef-4904eceb7c12_6": 45}


def note(gid):
    s = S[gid]
    m = s["meta"]
    w = SW[gid]
    eco = m["map"] == "oresund"
    L = ["# %s, %s, game %s (%s): %s %s" % (m["opponent"], m["map"], m["n"], m["kind"], "승" if m["won"] else "패", m["win_condition"]), "",
         "> 깊은 읽기 대기열의 후보 판(우리 서버 버전 10 = `bots/v11`, 올린 진입 SHIP = 바탕 + `spawn.safe` + `gate.reserve2`). 리플레이만 읽었다(서버에는 봇 기록이 없다). "
         "판정 규칙은 바탕이 `docs/selection-argument-homecut.md` 7·8절, 새 스위치가 `docs/selection-argument-2.md` 7·8·13절이다. 묶음 판정은 `%sverdict.md`." % REL, "",
         "- 경기 `%s`, 판 %s, 우리 자리 %s, 끝 라운드 %d, 출처 줄 `%sscene_v11.jsonl`·`%sswitch_scenes.jsonl`(gid `%s`)." % (
             m["match_id"], m["n"], m["us"], s["turns"] - 1, REL, REL, gid)]
    if not eco:
        ms = rr.milestones(rr.cached_series(m))
        L.append("- 계획 단계(rr.milestones): %s." % ", ".join("%s %s" % (k, ms[k]) for k in ("v_conn", "stock60", "go", "stock140", "place", "fire", "end")))
    else:
        L.append("- 경제 맵: 사격과 빌더의 받는 행동, 출발은 돌지 않는다(`bots/v11/builder.py`의 `not self.eco`, `strike.py`의 `StrikeCtl.on`). "
                 "home.sense(코어)만 돈다. line.* / gate.reserve2 / spawn.safe(소환 갈래도 `not self.eco`)는 **조건 밖**.")
    L += ["- 상대가 우리 건물에 처음 손댄 때: %s." % ("없음(손대지 않은 판)" if s["touched"] is None else "r%d, %s" % (s["touched"], s["touch_kind"])),
          "", "## 본 장면", ""]
    hv = [e for e in s["hits"] if e["vis"] and not e["spike"]]
    c2 = sum(1 for e in hv if e["cls_delay"] is not None and e["cls_delay"] <= 2)
    a3 = sum(1 for e in hv if e["alert_delay"] is not None and e["alert_delay"] <= 3)
    nc = [a for a in s["alert_eps"] if a["cause"] == ["none"]]
    L.append("- **home.sense**: 코어 시야 안 타격(가시 옆 제외) %d, 그 가운데 2라운드 안 cls 변화 %d, 3라운드 안 알림 칸 실림 %d. 알림 묶음 %d%s. PRESSED %d라운드, CUT %d라운드." % (
        len(hv), c2, a3, len(s["alert_eps"]),
        (", 그 칸에 [ra−4, ra] 안의 적 원인이 없는 것 %d(모두 그 전에 그 칸에 적 피해가 있었다: `%sdiag_v11.txt` (c))" % (len(nc), REL)) if nc else "",
        s["cls_rounds"].get("1", 0), s["cls_rounds"].get("2", 0)))
    hh = rs = None
    if not eco:
        ep = [e for e in EP[gid] if e["type"] == "HIT"]
        rs = [e for e in ep if reach(e) and (e.get("max_per_round") or 1) == 1 and sensed(e)]
        hh = sum(1 for e in rs if e["heals"] > 0)
        al = sum(1 for e in rs if not e["killed"])
        hk = [e for e in s["hits"] if e["heals"] and e["killed"] is not None]
        L.append("- **line.heal** (사전 등록 검출기 = `calc.py`의 reach·sensed, `%scalc_v11.py`): 닿을 수 있고 보인 k=1 HIT 묶음 %d, 치료 %d, 끝에 살아 있음 %d%s. "
                 "scene.py 검출기로는 줄 칸 치료 %d번, 치료한 타격 묶음 %d 가운데 나중에 깨진 것 %d." % (
                     REL, len(rs), hh, al, (" → 절반 이상 치료: %s" % ("예" if hh * 2 >= len(rs) else "아니오")) if rs else "",
                     s["line_heals"], sum(1 for e in s["hits"] if e["heals"]), len(hk)))
        hkill = [k for k in s["kills"] if k["hit"]]
        r2 = [k for k in s["rebuild2"] if k["healed_before"]]
        ld = [p for p in s["reopen_reports"] if p["kind"] == "ld"]
        first_hk = min([k["r"] for k in hkill]) if hkill else None
        reo = [x for x in s["reopen"] if first_hk is not None and x[0] >= first_hk]
        L.append("- **line.rebuild**: 타격 뒤 깨진 줄 칸 %d; 치료하던 칸이 깨진 것 %d, 그 칸에 2라운드 안 다시 지음 %d(치료하던 빌더가 %d); "
                 "R_REOPEN(끊긴 하베스터) 보고 %d; 첫 타격-깨짐 뒤 게시판 닫힘→열림 %d; 살아 있는 적 가시 범위 안 다시 지음 %d%s." % (
                     len(hkill), len(r2), sum(1 for k in r2 if k["rebuilt2"]), sum(1 for k in r2 if k.get("by_healer")), len(ld), len(reo),
                     len(s["rebuild_in_spike_detail"]),
                     "(모두 가시에 깨진 칸이고 그 칸에 알림도 R_REOPEN도 없었다: 스위치의 경로가 아니라 v4d부터 있던 짓기 경로)" if s["rebuild_in_spike_detail"] else ""))
        L.append("- **spawn.safe**: 살아 있는 적 가시가 우리 고리 칸을 덮은 라운드 %d(빈 고리 칸이 모두 덮인 라운드 %d). 태어날 때 1칸 안에 코어 시야 안의 살아 있는 적 가시가 있던 우리 빌더 %d, "
                 "그 가운데 움직이지 못하고 죽은 것 %d.%s" % (
                     w["ring_spike_rounds"], w["ring_cover_all"], len(w["born_reach"]), len(w["spawn_deaths"]),
                     "" if w["ring_spike_rounds"] else " 고리에 가시가 없어 이 스위치는 이 판의 결정을 바꾸지 않는다(`bots/v11/core_unit.py` spawn의 reach가 빈다)."))
        P = [d for d in w["deps"] if d["cls"]]
        if w["deps"]:
            parts = []
            for d in w["deps"]:
                t = "r%d cls %d 출격조 %s(빌더 %d)" % (d["r"], d["cls"], d["squad_r3"], d["builders"])
                if d["cls"]:
                    t += "; 붙든 빌더 엄격 %s / 느슨 %s, 위반 엄격 %s / 느슨 %s" % (
                        d["strict"]["holders"], d["loose"]["holders"], d["strict"]["violation"], d["loose"]["violation"])
                parts.append(t)
            L.append("- **gate.reserve2**: 출발 %d번(압박 %d): %s." % (len(w["deps"]), len(P), " / ".join(parts)))
            if gid in BORDER:
                L.append("  - 느슨한 창의 위반은 사전 등록 정의의 위반이 아니다: 그 알림 칸은 출발 앞 라운드(r%d)에 깨졌고 출발 라운드에는 알림이 실리지 않았다"
                         "(`%sborderline_v11.txt`). 정의는 '출발 라운드에 살아 있는 알림 칸'이다." % (BORDER[gid] - 1, REL))
        else:
            L.append("- **gate.reserve2**: 출발 없음.")
        gh = GH.get(gid)
        if gh and gh.get("deps"):
            d = gh["deps"][0]
            L.append("  - 분석용 정의(`experiments/2026-11-21-homecut-why/go_home.py`)의 첫 출발: r%d %s, 30라운드 뒤 이어진 하베스터 변화 %+d, PLACE %s, FIRE %s." % (
                d["rg"], d["class"], d["conn_d30"], d["place"], d["fire"]))
    L += ["", "## 판정에 드는 줄", ""]
    n0 = len(L)
    if gid in sense_g[:6]:
        L.append("- home.sense: 코어 시야 안 타격이 있는 첫 여섯 판의 %d번째." % (sense_g.index(gid) + 1))
    if s["touched"] is None:
        L.append("- home.sense: 손대지 않은 판. 알림 %d(반증 조건: 1 이상이면 구현 오류)." % len(s["alert_eps"]))
    if eco:
        L.append("- line.heal / line.rebuild / spawn.safe / gate.reserve2: 조건 밖(경제 맵).")
    else:
        if gid in heal_g[:6]:
            L.append("- line.heal 행동: 첫 여섯 판(여섯 상대, 사전 등록 검출기)의 %d번째." % (heal_g.index(gid) + 1))
        if gid in reb_g[:6]:
            L.append("- line.rebuild 행동: 끊는 손실이 난 첫 여섯 판의 %d번째." % (reb_g.index(gid) + 1))
        if w["ring_spike_rounds"]:
            L.append("- spawn.safe 행동: 적 가시가 고리에 닿은 판(판정 가능). 그런 죽음 %d." % len(w["spawn_deaths"]))
        if any(d["cls"] for d in w["deps"]):
            L.append("- gate.reserve2 행동: cls ≠ INTACT 출발이 있는 판. 사전 등록 정의의 위반 %d." % sum(
                len(d["strict"]["violation"]) for d in w["deps"] if d["cls"]))
    if len(L) == n0:
        L.append("- 첫 여섯 판의 어느 묶음에도, 새 스위치의 판정 가능한 장면에도 들지 않는다. 모든 판을 센 묶음 수치(`%sverdict_tables.txt`, `%scalc_v11.txt`, `%sswitch_scenes.txt`)에만 든다." % (REL, REL, REL))
    if m["opponent"] == "Big O" and not eco:
        L.append("- Big O 분석(`%sverdict.md` 3절): 같은 블록의 v10·v4d 판과 나란히 `%sbigo_blocks.txt`, `%sbigo_prep.txt`, `%stied.txt`." % (REL, REL, REL, REL))
    if gid in SEL:
        lab = SEL[gid]["label"]
        L += ["", "## 깊게 읽기 (%s)" % lab, "",
              "기대는 `%sbigo_deep_expect.md`(시간순으로 읽기 전에 커밋, 99fb324), 시간순 기록은 `%sdeep/%s.txt`, 같은 블록 v10 판은 `%sdeep/%s_ref.txt`"
              "(`deepread_v11.py %s [--ref]`)." % (REL, REL, lab, REL, lab, lab), ""]
        for para in DR[lab]:
            L += [para, ""]
    path = os.path.join(OUT, "%s_%s.md" % (m["match_id"], m["n"]))
    with open(path, "w") as fh:
        fh.write("\n".join(L).rstrip() + "\n")
    res = "%s %s r%d; sense %d/%d alert<=3r; %s" % (
        "W" if m["won"] else "L", m["win_condition"], s["turns"] - 1, a3, len(hv),
        "eco: line/spawn/gate condition-out" if eco else "heal %s; spawn.safe deaths %d (ring-spike rounds %d); reserve2 viol %d of %d pressed deps" % (
            "%d/%d" % (hh, len(rs)) if rs else "no scene", len(w["spawn_deaths"]), w["ring_spike_rounds"],
            sum(len(d["strict"]["violation"]) for d in w["deps"] if d["cls"]), sum(1 for d in w["deps"] if d["cls"])))
    if gid in SEL:
        res += "; deep read " + SEL[gid]["label"]
    return os.path.relpath(path, ROOT), res


def main():
    os.makedirs(OUT, exist_ok=True)
    for gid in order:
        p, res = note(gid)
        m = S[gid]["meta"]
        print("%s\t%s\t%s\t%s" % (m["match_id"], m["n"], p, res))


if __name__ == "__main__":
    main()
