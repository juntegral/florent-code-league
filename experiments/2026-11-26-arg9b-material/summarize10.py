"""Tables of facts (no verdicts) from runs/, cf/, relay10.json, ring10.json, fold10.json, pairs10.json -> summary.md.
  python3 -I experiments/2026-11-26-arg9b-material/summarize10.py > experiments/2026-11-26-arg9b-material/summary.md"""
import collections, glob, json, os, statistics, sys
HERE = os.path.dirname(os.path.abspath(__file__))
L = lambda n: json.load(open(os.path.join(HERE, n)))
runs = {r["gid"]: r for r in (json.load(open(f)) for f in glob.glob(os.path.join(HERE, "runs", "*.json")))}
cfs = {r["gid"]: r for r in (json.load(open(f)) for f in glob.glob(os.path.join(HERE, "cf", "*.json")))}
R, RING, FOLD, PAIRS = L("relay10.json"), L("ring10.json"), L("fold10.json"), L("pairs10.json")
OPPS = ["Cookie SE", "EMPEROR Tung", "Erebus", "Pantheon", "Torsko"]
MAPS = ["senja", "oresund", "fano", "dovre", "hallands", "tjorn", "heimaey"]
sid = lambda g: g[:8] + g[-2:]
out = []
P = out.append
med = lambda v: "-" if not v else "%s (%s-%s, n=%d)" % (sorted(v)[len(v) // 2], min(v), max(v), len(v))

P("# arg9b 서버 판 사실 (1단계 기계 일, 판정 없음)\n")
P("근거 규칙: `docs/selection-argument-9.md` §16, §16.2, §16.3(이 절이 앞선 절을 이김). 아래는 세고 읽은 것과 규칙이 정한 분류 칸뿐이다. 적중·빗나감·넣음은 적지 않았다. 판은 서버 리플레이(참값), 재현은 올린 폴더 그대로다.\n")
P("## 0. 같음 (올린 폴더 로컬 재현 = 서버 판)\n")
P("| 팔 | 판 | 올린 폴더 = 서버 | 진단 복사본 = 서버 | 판 결과(승자) 다른 판 | 우리 쪽 유닛 턴 최대 µs (올린 폴더, 로컬) |")
P("|---|---|---|---|---|---|")
for arm in ("ring", "fold", "relay"):
    rs = [r for r in runs.values() if r["arm"] == arm]
    P("| %s | %d | %d | %d | %d | %s |" % (arm, len(rs), sum(r["plain_fidelity"]["first_divergence"] is None for r in rs), sum(r["diag_fidelity"]["first_divergence"] is None for r in rs),
        sum(r["plain_fidelity"]["server"] != r["plain_fidelity"]["local"] for r in rs), max(r["plain_max_exec_us"] for r in rs)))
P("\n## 1. 반사실 바탕: 필드 단위 r_div (§16.2 무시 목록만 무시)\n")
P("| 팔 | 판 | r_div 없음(끝까지 같음) | r_div 있음 | 첫 갈림 종류: store만 | ents/team 포함 | 무시 전(raw)이 r_div보다 이른 판 | react 실행 오류 |")
P("|---|---|---|---|---|---|---|---|")
for arm in ("ring", "fold", "relay"):
    c = [r for r in cfs.values() if r["arm"] == arm]
    has = [r for r in c if r.get("r_div") is not None]
    P("| %s | %d | %d | %d | %d | %d | %d | %d |" % (arm, len(c), len(c) - len(has), len(has), sum(r["r_div_kinds"] == ["store"] for r in has), sum(r["r_div_kinds"] != ["store"] for r in has),
        sum(1 for r in has if r["r_div_raw"] is not None and r["r_div_raw"] < r["r_div"]), sum(1 for r in c if r.get("error"))))

# ---------------------------------------------------------------- RELAY
P("\n## 2. RELAY20 (창 25)\n")
G = R
acts = [(r, a) for r in G for a in r["acts"]]
holds = [(r, h) for r in G for h in r["holds"]]
dl_act = sum(v for r in G for k, v in r["dl_relay_counts"].items() if k.startswith("line/relay/"))
dl_hold = sum(v for r in G for k, v in r["dl_relay_counts"].items() if k.startswith("line/relay_hold/"))
P("### 2.1 켜짐\n")
P("- 판 %d. act가 있는 판 %d, 붙듦이 있는 판 %d, 붙듦만 있는 판 %d, 움직인 판(act 또는 붙듦) %d. 서버 판 35에서 act 판 예측 9 안팎, 붙듦 판 17 안팎, act 5 아래면 켜짐 빠짐을 먼저 본다(§16.2)." % (
    len(G), sum(bool(r["acts"]) for r in G), sum(bool(r["holds"]) for r in G), sum(r["hold_only"] for r in G), sum(bool(r["acts"] or r["holds"]) for r in G)))
P("- act %d번(서로 다른 (판, H) %d), 붙듦 %d번(서로 다른 (판, H) %d). 결정 기록 점 교차 확인: DL `line relay` %d (R3S act %d), DL `line relay_hold` %d (R3S reopen-held %d)." % (
    len(acts), len({(r["gid"], tuple(a["h"])) for r, a in acts}), len(holds), len({(r["gid"], tuple(h["h"])) for r, h in holds}), dl_act, len(acts), dl_hold, len(holds)))
P("- r_fire(첫 붙듦과 첫 act 가운데 이른 쪽) %s. r_div − r_fire %s." % (med([r["r_fire"] for r in G if r["r_fire"] is not None]), med([r["r_div_vs_r_fire"] for r in G if r["r_div_vs_r_fire"] is not None])))
P("- 붙듦이 끝난 까닭(R3S): %s" % dict(collections.Counter("%s/%s" % (h["end_ev"], h["end_why"]) for r, h in holds).most_common()))
P("\n| 상대 | 판 | act 판 | 붙듦 판 | 붙듦만 판 | 움직인 판 | act | 붙듦 | (판,H) 붙듦 |")
P("|---|---|---|---|---|---|---|---|---|")
for t in OPPS + ["합"]:
    gs = [r for r in G if r["team"] == t or t == "합"]
    P("| %s | %d | %d | %d | %d | %d | %d | %d | %d |" % (t, len(gs), sum(bool(r["acts"]) for r in gs), sum(bool(r["holds"]) for r in gs), sum(r["hold_only"] for r in gs),
        sum(bool(r["acts"] or r["holds"]) for r in gs), sum(len(r["acts"]) for r in gs), sum(len(r["holds"]) for r in gs), sum(r["holds_distinct_H"] for r in gs)))
P("\n판마다 (act, 붙듦, r_fire, r_div, 반사실 종류):\n")
P("| 상대 | 맵 | 자리 | act | 붙듦 | (판,H) 붙듦 | 첫 붙듦 r | 첫 act r | r_fire | r_div (종류) | 반사실 |")
P("|---|---|---|---|---|---|---|---|---|---|---|")
for r in sorted(G, key=lambda x: (OPPS.index(x["team"]), MAPS.index(x["map"]))):
    P("| %s | %s | %s | %d | %d | %d | %s | %s | %s | %s (%s) | %s |" % (r["team"], r["map"], r["seat"], len(r["acts"]), len(r["holds"]), r["holds_distinct_H"], r["first_hold"], r["first_act"], r["r_fire"], r["r_div"], cfs[r["gid"]].get("r_div_kinds"), r["cf_kind"][:22]))
P("\n### 2.2 판마다 첫 act만 (F4) 결과와 까닭 갈래\n")
P("분류 칸: `code`(§16.3 3의 까닭 이름), `분류`(적중 후보 / 구분 안 됨 / 설명된 빗나감 / 설명되지 않은 빗나감). 분류는 기계가 규칙 목록으로 붙인 표시이고 판단이 아니다.\n")
EXPL = {"interrupted", "occupied_enemy", "nopath", "spike_new", "outside_missing", "end", "gameover", "stay_fail_explained"}
INDIST = {"h_dead_truth"}
def klass(fa):
    c = fa["code"]
    if c == "reconnected_stays":
        if fa["hit_cf_cut"]: return "적중 후보 (반사실: H 산 채 끊김)"
        if fa["not_distinguishable_cf_conn"]: return "구분 안 됨 (반사실도 r_c+4에 이어짐)"
        if fa["hit_cf_dead"]: return "적중 후보? (반사실 H 죽음: 해석 필요)"
        return "반사실 판단 불가 (반사실 끝/없음)"
    if c in EXPL: return "설명된 빗나감"
    if c in INDIST: return "구분 안 됨 (h-dead)"
    return "설명되지 않은 빗나감"
fas = [(r, r["first_act_info"]) for r in G if r["acts"]]
P("| 상대 | 맵 | 자리 | r_fire | 첫 act r0 | H | W | 끝(why/note) | code | r_c | 4유지 | 반사실 r_c+4 (H삶/이어짐) | 분류 | 같은 라운드 동시 act | 지은 칸/Ti/act 라운드 |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for r, fa in sorted(fas, key=lambda x: (OPPS.index(x[0]["team"]), MAPS.index(x[0]["map"]))):
    cf = fa["cf"]
    P("| %s | %s | %s | %s | %d | %s | %d | %s/%s | %s | %s | %s | %s | %s | %s | %s/%s/%s |" % (r["team"], r["map"], r["seat"], r["r_fire"], fa["r0"], tuple(fa["h"]), fa["W"], fa["why"], fa["note"] or "-", fa["code"], fa["r_c"], fa["stay"],
        "-" if not cf else "%s/%s%s" % (cf["alive_rc4"], cf["conn_rc4"], " (끝 넘음)" if cf["rc4_beyond_cf_end"] else ""), klass(fa), len(r["first_act_ties"]) - 1, fa["built"], fa["spent"], fa["rounds"]))
P("")
cnt = collections.Counter(klass(fa) for r, fa in fas)
P("- 첫 act가 있는 판 %d: %s" % (len(fas), dict(cnt)))
P("- code별: %s" % dict(collections.Counter(fa["code"] for r, fa in fas)))
P("- 상대별 (분류): ")
for t in OPPS:
    P("  - %s: %s" % (t, dict(collections.Counter(klass(fa) for r, fa in fas if r["team"] == t))))
P("- 적중 후보(반사실 끊김)가 있는 서로 다른 상대: %s" % sorted({r["team"] for r, fa in fas if klass(fa).startswith("적중 후보 (반사실")}))
P("- 설명되지 않은 빗나감 판: %s" % [(r["team"], r["map"], fa["code"]) for r, fa in fas if klass(fa) == "설명되지 않은 빗나감"])
P("- 같은 H에 두 빌더가 같은 라운드에 시작한 판(동시 시작): %s" % [(r["team"], r["map"], r["first_act_ties"]) for r, fa in fas if len(r["first_act_ties"]) > 1])
P("- 첫 act가 끊김/빗나감인데 같은 H가 W 안에 이어진 판(다른 act의 몫일 수 있음, 사실만): %s" % [(r["team"], r["map"], fa["why"], fa["built"], fa["r_c"]) for r, fa in fas if fa["code"] == "reconnected_stays" and fa["why"] != "done"])
P("\n### 2.3 모든 act (참고, 판마다 첫 act 아닌 것 포함)\n")
P("| 상대 | 맵 | 빌더 | r0 | H | W | k | 끝 why/note | code | r_c | 4유지 | 동시 같은 H act | 지음 | Ti | 라운드 |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for r, a in sorted(acts, key=lambda x: (OPPS.index(x[0]["team"]), MAPS.index(x[0]["map"]), x[1]["r0"])):
    P("| %s | %s | %s | %d | %s | %d | %d | %s/%s | %s | %s | %s | %s | %s | %s | %s |" % (r["team"], r["map"], str(a["u"])[-5:], a["r0"], tuple(a["h"]), a["W"], a["k"], a["why"], a["note"] or "-", a["code"], a["r_c"], a["stay"],
        len(a["concurrent_same_H"]), a["built"], a["spent"], a["rounds"]))
P("\n### 2.4 잘못 켜짐 검사 (짓는 순간, 붙드는 순간)\n")
B = [(r, b) for r in G for b in r["build_misfire"]]
nb = sum(r["builds"] for r in G)
P("- 짓기 %d번(모든 act): H 죽음·산 가시(칸 또는 H 곁, 스냅숏 r−1)·점유 가운데 하나라도 선 짓기 %d. 스냅숏 r에서만 새로 생긴 가시(칸·H 곁 가시가 r−1에는 없음) 짓기 %d. 목록: %s" % (nb, len(B), sum(r["build_new_at_r_only"] for r in G), [(r["team"], r["map"], b) for r, b in B]))
dead = [(r, h) for r, h in holds if h["h_dead_hold"]]
inv = [(r, h) for r, h in dead if h["misfire_class"] == "misfire_in_vision"]
kb = [(r, h) for r, h in dead if h["misfire_class"] == "knowledge_branch_out_of_vision"]
P("- 붙듦 %d번 가운데 H가 이미 죽은 것(스냅숏 r−1) %d: 시야 안(빌더 r² 20) 잘못 켜짐 %d, 시야 밖 앎 갈래 %d. (판, H) 단위: 시야 안 %d, 앎 갈래 %d." % (
    len(holds), len(dead), len(inv), len(kb), len({(r["gid"], tuple(h["h"])) for r, h in inv}), len({(r["gid"], tuple(h["h"])) for r, h in kb})))
P("\n| 상대 | 맵 | 붙듦 r | H | 빌더 위치 | H 마지막 산 라운드 | 시야 안 | 갈래 |\n|---|---|---|---|---|---|---|---|")
for r, h in sorted(dead, key=lambda x: (x[0]["team"], x[0]["map"], x[1]["r"])):
    P("| %s | %s | %d | %s | %s | %s | %s | %s |" % (r["team"], r["map"], h["r"], tuple(h["h"]), tuple(h["pos"]), h.get("h_last_alive_round"), h["in_vision"], h["misfire_class"]))
P("- 붙듦이 있는 판의 상대: %s" % sorted({r["team"] for r, h in holds}))
P("\n### 2.5 붙듦 빗나감 (§16.3 4: 반사실 바탕이 붙든 라운드 뒤 40라운드 안의 r_b에 H를 다시 잇고, 팔은 r_b+4에 끊긴 채)\n")
hm = [(r, h) for r, h in holds if h.get("hold_miss_literal")]
hma = [(r, h) for r, h in holds if h.get("hold_miss_alive_cut")]
P("- 붙듦 중 반사실이 40라운드 안에 H를 이은 것 %d. 그 가운데 팔이 r_b+4에 이어져 있지 않음(문자 그대로) %d, H가 산 채 끊김 %d. (판, H) 단위: %d / %d." % (
    sum(1 for r, h in holds if h["base_rb"] is not None), len(hm), len(hma), len({(r["gid"], tuple(h["h"])) for r, h in hm}), len({(r["gid"], tuple(h["h"])) for r, h in hma})))
P("- 한계: 반사실이 \"붙든 라운드에 reopen을 보냈는지\"는 저장 칸 낱말로만 볼 수 있다(칸에 옛 낱말이 남음). `base_word`가 그것이다.\n")
P("| 상대 | 맵 | 붙듦 r | H | 끝 | 반사실 r_b | 팔 r_b+4 이어짐/H삶 | 팔이 40 안에 이음 | 반사실 낱말 | 팔 낱말 | H죽음@붙듦 |\n|---|---|---|---|---|---|---|---|---|---|---|")
for r, h in sorted(hm, key=lambda x: (x[0]["team"], x[0]["map"], x[1]["r"])):
    P("| %s | %s | %d | %s | %s/%s@%s | %s | %s/%s | %s | %s | %s | %s |" % (r["team"], r["map"], h["r"], tuple(h["h"]), h["end_ev"], h["end_why"], h["end_r"], h["base_rb"], h["arm_conn_at_rb4"], h["arm_alive_at_rb4"], h["arm_conn_in_40"],
        h["base_reopen_word_for_H_r_to_r3"], h["arm_reopen_word_for_H_r_to_r3"], h["h_dead_hold"]))
P("\n### 2.6 비용 (§16.3 5): 적중 후보마다\n")
P("지평 = min(반사실이 다시 이음, H 죽음, r_div + 40, 판 끝). 다시 이은 배달 = 지평 안 연속 유지 라운드 × 2.5. 비용 = 쓴 Ti + 그 빌더의 act 라운드 × 2.5(그 빌더의 일 지연의 위 끝으로 읽음, 해석).\n")
P("| 상대 | 맵 | r_c | 지평 | 지평 구성(cf이음/H죽음/r_div+40/끝) | 유지(연속) | 유지(합) | 배달 Ti | 쓴 Ti | act 라운드 | 비용 Ti | 비용 > 배달 | 분류 |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for r, fa in sorted(fas, key=lambda x: (OPPS.index(x[0]["team"]), MAPS.index(x[0]["map"]))):
    if "cost" not in fa: continue
    c = fa["cost"]; hp = c["horizon_parts"]
    P("| %s | %s | %s | %s | %s/%s/%s/%s | %s | %s | %s | %s | %s | %s | %s | %s |" % (r["team"], r["map"], fa["r_c"], c["horizon"], hp["cf_reconnect"], hp["h_death"], hp["r_div_plus_40"], hp["last"], c["held_consecutive"], c["held_any"], c["delivered_ti"], c["spent_ti"], c["act_rounds"], c["cost_ti"], c["cost_gt_delivered"], klass(fa)))
hits = [(r, fa) for r, fa in fas if klass(fa).startswith("적중 후보 (반사실")]
P("\n- 적중 후보(반사실 끊김) %d, 그 가운데 비용 > 배달 %d." % (len(hits), sum(1 for r, fa in hits if fa["cost"]["cost_gt_delivered"])))
P("\n### 2.7 상대의 답 (r_div 뒤 40라운드, 장면 근처; 사실만)\n")
P("창 = (r_div, r_div+40]. `같은 줄` = 새 적 가시가 H 또는 옛 줄 칸의 체비쇼프 1, `다른 곳` = 그 밖 H에서 체비쇼프 6 안, `적 빌더` = 적 빌더가 H 체비쇼프 5 안에 선 라운드 수. cf = 반사실 바탕 판(상대는 react).\n")
P("| 상대 | 맵 | 장면 | 팔: 같은 줄 / 다른 곳 / 적 빌더 라운드 | cf: 같은 줄 / 다른 곳 / 적 빌더 라운드 |\n|---|---|---|---|---|")
for r, fa in sorted(fas, key=lambda x: (OPPS.index(x[0]["team"]), MAPS.index(x[0]["map"]))):
    a, c = fa["reaction_arm_40"], fa["reaction_cf_40"]
    P("| %s | %s | 첫 act H %s (r_div %s) | %d / %d / %d | %s |" % (r["team"], r["map"], tuple(fa["h"]), r["r_div"], a["spikes_same_line"], a["spikes_elsewhere_le6"], a["enemy_builder_rounds_le5"],
        "-" if not c else "%d / %d / %d" % (c["spikes_same_line"], c["spikes_elsewhere_le6"], c["enemy_builder_rounds_le5"])))
hr = [(r, x) for r in G if r["hold_only"] for x in r["hold_reactions"]]
P("\n붙듦만 있는 판의 장면(첫 붙듦마다):\n")
P("| 상대 | 맵 | H | 붙듦 r | r_div | 팔: 같은 줄 / 다른 곳 / 적 빌더 | cf |\n|---|---|---|---|---|---|---|")
for r, x in sorted(hr, key=lambda t: (OPPS.index(t[0]["team"]), MAPS.index(t[0]["map"]), t[1]["r"])):
    a, c = x["arm"], x["cf"]
    P("| %s | %s | %s | %d | %s | %d / %d / %d | %s |" % (r["team"], r["map"], tuple(x["h"]), x["r"], r["r_div"], a["spikes_same_line"], a["spikes_elsewhere_le6"], a["enemy_builder_rounds_le5"], "-" if not c else "%d / %d / %d" % (c["spikes_same_line"], c["spikes_elsewhere_le6"], c["enemy_builder_rounds_le5"])))

# ---------------------------------------------------------------- RING
P("\n## 3. RING20 (창 23)\n")
fires = [(r, f) for r in RING for f in (r["b1"].get("fires") or [])]
P("- 판 %d. 켜진 판(DL chain.plan/ring) %d: 맵 %s. 계획 라운드 %s, 고리 완성 라운드 %s (≤ r20 %d/%d). dovre 밖 켜짐 %d (판 %s)." % (
    len(RING), len(fires), sorted({r["map"] for r, f in fires}), sorted({f["r_fire"] for r, f in fires}), sorted({f["ring_complete_round"] for r, f in fires}), sum(1 for r, f in fires if f["ring_complete_le_20"]), len(fires),
    sum(1 for r, f in fires if r["map"] != "dovre"), [(r["team"], r["map"]) for r, f in fires if r["map"] != "dovre"]))
P("- 첫 티타늄 계획 광석 = 고리 광석: %s. 첫 티타늄 하베스터 칸 = 고리 광석: %s." % ([f["is_first_ti_plan"] for r, f in fires], [f["is_first_ti_harvester_tile"] for r, f in fires]))
P("- 잘못 켜짐(고리 칸이 모두 선 채 H 곁 적 가시): %d. 고리 미완성 중 H 곁 가시: %d." % (sum(len(f["spikes_beside_H_all_ring_standing"]) for r, f in fires), sum(len(f["spikes_beside_H_ring_incomplete"]) for r, f in fires)))
P("\n| 상대 | 맵 | 자리 | 계획 r | 칸 | 고리 완성 r | 적이 옴 (r, 종류, 거리) | H 잃음 (r, 까닭) | 고리 칸 첫 잃음 | 같은 자리 비교 판 | r_div (종류) |\n|---|---|---|---|---|---|---|---|---|---|---|")
for r, f in sorted(fires, key=lambda x: OPPS.index(x[0]["team"])):
    P("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s (%s) |" % (r["team"], r["map"], r["seat"], f["r_fire"], f["planned"], f["ring_complete_round"], f["enemy_came"], "%s %s" % (f["H_loss_round"], f["H_loss_cause"]) if f["H_loss_round"] else "없음",
        f["ring_barrier_first_lost"], (r["base_used"] or {}).get("arm") or "없음 (자리: %s)" % r["seats_available"], r["r_div"], r["r_div_kinds"]))
P("\n### 3.1 §13′ 3 적중 사실: 같은 자리 dovre 바탕 판 대조 (v20 holdn 창 먼저, 없으면 v19 창)\n")
P("같은 자리 바탕 판이 있는 dovre 판: %s. 자리가 다른 바탕 판은 광석 칸·진영이 달라 잴 수 없어 재지 않았다(자리 표는 위). 판가름의 위 끝(§16.2 상대 셋)은 같은 자리일 때만 센다.\n" % [r["team"] for r, f in fires if r["base_used"]])
for r, f in fires:
    if not r["base_used"]: continue
    bs = r["base_same_seat"]
    P("- %s dovre (자리 %s, 바탕 %s %s): 바탕 적이 옴 %s; 바탕 H 잃음 r%s (%s). 팔 적이 옴 %s. 팔 H는 바탕 잃음+9(r%s)에 삶: %s (판이 그 전에 끝남: %s). 팔 H 잃음: %s." % (
        r["team"], r["seat"], r["base_used"]["arm"], r["base_used"]["gid"][:8], bs["enemy_came"], bs["H_loss_round"], bs["H_loss_cause"], f["enemy_came"], f.get("arm_alive_at_base_loss_plus9_round"),
        f.get("arm_H_alive_at_base_loss_plus9"), f.get("arm_ended_before"), (f["H_loss_round"], f["H_loss_cause"]) if f["H_loss_round"] else "없음"))
P("\n### 3.2 상대의 답 (고리 광석 둘레, r_div 뒤; 사실만)\n")
P("| 상대 | r_div | 팔 40: 같은 줄 / 다른 곳 / 적 빌더 | 팔 끝까지: 같은 줄 / 다른 곳 / 적 빌더 / 첫 같은 줄 가시 | cf 끝까지 |\n|---|---|---|---|---|")
for r in RING:
    if "reaction" not in r: continue
    x = r["reaction"]; a, e, c = x["arm_40"], x["arm_to_end"], x["cf_to_end"]
    P("| %s | %s | %d / %d / %d | %d / %d / %d / %s | %s |" % (r["team"], r["r_div"], a["spikes_same_line"], a["spikes_elsewhere_le6"], a["enemy_builder_rounds_le5"], e["spikes_same_line"], e["spikes_elsewhere_le6"], e["enemy_builder_rounds_le5"], e["first_same_line_spike"],
        "-" if not c else "%d / %d / %d / %s" % (c["spikes_same_line"], c["spikes_elsewhere_le6"], c["enemy_builder_rounds_le5"], c["first_same_line_spike"])))

# ---------------------------------------------------------------- FOLD
P("\n## 4. FOLD20 (창 24)\n")
folds = [(r, f) for r in FOLD for f in r["e3"]["folds"]]
P("- 판 %d. 접기 시작이 있는 판 %d (상대 %s). 시작 %d, 끝 %d." % (len(FOLD), sum(bool(r["e3"]["folds"]) for r in FOLD), sorted({r["team"] for r in FOLD if r["e3"]["folds"]}), len(folds), sum(r["e3"]["n_ends"] for r in FOLD)))
P("- 시작 잘못 켜짐(참값 내 ≥ 적, 스냅숏 r): %d (r−1: %d); 엄격(내 > 적): %d." % (sum(f["misfire_start"] for r, f in folds), sum(f["misfire_start_prev"] for r, f in folds), sum(f["misfire_start_strict"] for r, f in folds)))
P("- 기간 잘못 켜짐(접힌 채 참값 내 ≥ 적이 4라운드 넘게 이어짐): %d건 (판 %d). 엄격(내 > 적): %d건." % (sum(f["misfire_duration"] for r, f in folds), len({r["gid"] for r, f in folds if f["misfire_duration"]}), sum(f["misfire_duration_strict"] for r, f in folds)))
def allcauses(f):
    return list(f["cause_flags"]) + list(f["duration_cause_flags"])
stale = [(r, f) for r, f in folds if any(c.startswith("dead_enemy_harvester_kept") for c in allcauses(f))]
P("- 낡은 적 셈 갈래(봇의 적 셈 > 참값, 죽은 적 하베스터가 셈에 남음)가 낀 접기: %d. R_DONE 지연 갈래: %d. 다시 지은 하베스터에 R_DONE 없음 갈래: %d. 그 밖(other): %d." % (
    len(stale), sum(any(c.startswith("R_DONE_lag") for c in allcauses(f)) for r, f in folds), sum(any(c.startswith("rebuilt_harvester") for c in allcauses(f)) for r, f in folds), sum(any(c.startswith("other") for c in allcauses(f)) for r, f in folds)))
P("\n| 상대 | 맵 | 자리 | 시작 r | 끝 r | 참값 내/적 (시작) | 봇 내/적 | 시작 잘못(≥) | 기간 잘못(≥ 런/엄격 런) | 시작 갈래 | 기간 갈래 |\n|---|---|---|---|---|---|---|---|---|---|---|")
for r, f in sorted(folds, key=lambda x: (OPPS.index(x[0]["team"]), MAPS.index(x[0]["map"]), x[1]["start"])):
    P("| %s | %s | %s | %d | %s | %d/%d | %s/%s | %s | %s (%d/%d) | %s | %s |" % (r["team"], r["map"], r["seat"], f["start"], f["end"], f["mine_truth"], f["theirs_truth"], f["bot_mine"], f["bot_theirs"], f["misfire_start"], f["misfire_duration"], f["lead_longest_run"], f["lead_strict_longest_run"],
        "; ".join(c.split(" (")[0] for c in f["cause_flags"]) or "-", "; ".join(c.split(" (")[0] for c in f["duration_cause_flags"]) or "-"))
P("\n| 상대 | 판 | 접힌 판 | 시작 | 시작 잘못 | 기간 잘못 |\n|---|---|---|---|---|---|")
for t in OPPS + ["합"]:
    rs = [r for r in FOLD if r["team"] == t or t == "합"]; fs = [f for r in rs for f in r["e3"]["folds"]]
    P("| %s | %d | %d | %d | %d | %d |" % (t, len(rs), sum(bool(r["e3"]["folds"]) for r in rs), len(fs), sum(f["misfire_start"] for f in fs), sum(f["misfire_duration"] for f in fs)))
P("\n### 4.1 반사실 바탕 (첫 접기, r_div가 있을 때; 사실만)\n")
P("| 상대 | 맵 | 첫 접기 r | r_div | r_div−접기 | 팔 출발(창 안) | 반사실 출발(창 안) | 반사실 FIRE r | 반사실 승자/적 코어 최저 hp | 팔이 창에서 Ti 하베스터 더 지음(팔/cf 출생 수) |\n|---|---|---|---|---|---|---|---|---|---|")
for r in sorted(FOLD, key=lambda x: (OPPS.index(x["team"]), MAPS.index(x["map"]))):
    if "e3_cf" not in r: continue
    c = r["e3_cf"]; f0 = r["e3"]["folds"][0]
    P("| %s | %s | %d | %s | %s | %s | %s | %s | %s/%s | %d/%d |" % (r["team"], r["map"], f0["start"], r["r_div"], r["r_div"] - f0["start"], c["arm_departs_in_window"], c["cf_departs_in_window"], c.get("cf_fire_round"), c.get("cf_winner"), c.get("cf_enemy_core_min_hp_after"),
        len(c["arm_ti_births_in_window"]), len(c["cf_ti_births_in_window"])))

# ---------------------------------------------------------------- pairs
P("\n## 5. 경기 사이 짝: 팔 판 대 v20 holdn 창 판, 같은 자리만 (r_opp >= r_div 이면 답 짝)\n")
P(open(os.path.join(HERE, "pairs10.md")).read().split("\n칸별")[0])
P("\n칸별 표는 `pairs10.md`.")
print("\n".join(out))
