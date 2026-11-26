"""Assemble summary.md from the JSON of run26.py (runs/), count26.py, relay26.py, p5_26.py and lever26.py. Facts and the codes of the pre-registered rules only; no verdict.
  python3 -I experiments/2026-11-26-arg10-material/summarize26.py > summary.md"""
import collections, glob, json, os
HERE = os.path.dirname(os.path.abspath(__file__))
J = lambda n: json.load(open(os.path.join(HERE, n)))
runs = {}
for f in sorted(glob.glob(os.path.join(HERE, "runs", "*_game_*.json"))):
    r = json.load(open(f)); runs[r["gid"]] = r
cnt, rel, p5 = J("count26.json"), {r["gid"]: r for r in J("relay26.json")}, {r["gid"]: r for r in J("p5_26.json")}
lev = J("lever26.json") if os.path.isfile(os.path.join(HERE, "lever26.json")) else {}
OPP = ["Cookie SE", "EMPEROR Tung", "Erebus", "Pantheon", "Torsko"]
MAPS = ["senja", "oresund", "fano", "dovre", "hallands", "tjorn", "heimaey"]
sid = lambda gid: gid[:8] + gid[-2:]
order = sorted(runs, key=lambda k: (OPP.index(runs[k]["team"]), MAPS.index(runs[k]["map"])))
EXPL = {"interrupted", "race_lost_explained", "occupied_enemy", "nopath", "spike_new", "outside_missing", "end", "gameover", "h_dead_truth", "deliv_connected", "stay_fail_explained"}
P = print

P("# arg10 서버 판 재료 (1단계 기계 일, 판정 없음)\n")
P("창 v26 = PKG1 (base26 + P1 `line.relay=\"act\"` + P5 `claim.ghost=\"core\"` + MARK), dissect 티켓 5장 x 맵 7 = 35판. 규칙: `docs/selection-argument-10.md` §14(P1), §16+§17(P5). 아래는 셈과 규칙이 정한 코드뿐이다.\n")

P("## 1. 동일성 (올린 폴더 pkg1 대 서버 판)\n")
P("| 판 | 상대 | 맵 | 자리 | 첫 갈림 pkg1 (재실행) | 결과·라운드 같음 | pkg1log 대 서버 / 대 pkg1 | CPU p99 / max (µs) / TLE | V3ERR |")
P("|---|---|---|---|---|---|---|---|---|")
bad = 0
for k in order:
    r = runs[k]; i = r["identity_pkg1"]; l = r["identity_pkg1log"]; last = i[-1]
    same = last["result"][0] == last["result"][1] and last["rounds"][0] == last["rounds"][1]
    bad += (last["first_divergence"] is not None)
    P("| %s | %s | %s | %s | %s%s | %s | %s / %s | %s / %s / %s | %s |" % (sid(k), r["team"], r["map"], r["seat"], i[0]["first_divergence"],
      (" (rerun %s)" % i[1]["first_divergence"]) if len(i) > 1 else "", "yes" if same else "NO", l["first_divergence_vs_server"], l["first_divergence_vs_pkg1"],
      last["cpu"]["p99"], last["cpu"]["max"], last["cpu"]["tle"], last["v3err"]))
n_id = sum(1 for k in runs if runs[k]["identity_pkg1"][-1]["first_divergence"] is None)
n_rerun = sum(1 for k in runs if len(runs[k]["identity_pkg1"]) > 1)
n_log = sum(1 for k in runs if runs[k]["identity_pkg1log"]["first_divergence_vs_server"] is None and runs[k]["identity_pkg1log"]["first_divergence_vs_pkg1"] is None)
P("\n첫 갈림 null: pkg1 %d/%d (재실행이 필요했던 판 %d), pkg1log(서버와 pkg1 모두) %d/%d. 유닛 턴 최대 µs: %s.\n" % (
  n_id, len(runs), n_rerun, n_log, len(runs), max(runs[k]["identity_pkg1"][-1]["cpu"]["max"] for k in runs)))

P("## 2. P1 (§14.2)\n")
P("### 2.1 켜짐, 끝 까닭, 잘못 켜짐 (서버 판 = pkg1log 기록 판)\n")
P("| 판 | 상대 | 맵 | acts (pend) | fires/yields | pauses 횟수/라운드 | W 쓴 라운드(멈춤 제외) / 멈춘 | 끝 까닭 | 열린 채 | 둘째 act (소유 H) | hold 줄 / 코어 hold | deliv (참값 이어짐 아님: r에서 / r-1..r+1 모두) |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|")
tot = collections.Counter(); ends = collections.Counter(); opp_stats = collections.defaultdict(collections.Counter)
for k in order:
    c = cnt[k]
    P("| %s | %s | %s | %d (%d) | %d/%d | %d/%d | %d / %d | %s | %d | %d | %d/%d | %d (%d/%d) |" % (sid(k), c["team"], c["map"], c["starts"], c["pend"], c["fires"], c["yields"], c["spells"], c["prounds"],
      c["used"], c["paused"], " ".join("%s %d" % x for x in sorted(c["ends"].items())) or "-", c["open"], c["second"], c["held"], c["core_hold"], c["deliv"], c["deliv_mis"], c["deliv_mis_any"]))
    for f in ("starts", "pend", "fires", "yields", "spells", "prounds", "used", "paused", "open", "second", "held", "core_hold", "deliv", "deliv_mis", "deliv_mis_any", "v3err", "errors", "interrupted"):
        tot[f] += c[f]; opp_stats[c["team"]][f] += c[f]
    ends.update(c["ends"])
    if c["starts"]:
        tot["games_with_act"] += 1; opp_stats[c["team"]]["games_with_act"] += 1
    opp_stats[c["team"]]["ends:" + ""] += 0
    for w, n in c["ends"].items():
        opp_stats[c["team"]]["end_" + w] += n
P("\n합계: act가 있는 판 %d/35. acts %d (pend %d), fires %d, yields %d, 멈춤 %d회 / %d라운드, W 쓴 라운드 %d (멈춘 %d), 열린 채 %d, 둘째 act %d, hold 줄 %d, 코어 hold %d, interrupted %d, V3ERR %d, errors %d." % (
  tot["games_with_act"], tot["starts"], tot["pend"], tot["fires"], tot["yields"], tot["spells"], tot["prounds"], tot["used"], tot["paused"], tot["open"], tot["second"], tot["held"], tot["core_hold"], tot["interrupted"], tot["v3err"], tot["errors"]))
P("\n끝 까닭 합계: " + ", ".join("%s %d" % x for x in sorted(ends.items())))
P("\ndeliv 끝 %d개 중 참값 흐름 그래프에서 H가 코어에 이어지지 않은 것: 끝 라운드 r에서 %d, r-1..r+1 모두에서 %d.\n" % (tot["deliv"], tot["deliv_mis"], tot["deliv_mis_any"]))
P("### 2.2 상대별\n")
P("| 상대 | act 판/7 | acts | fires | yields | 멈춤 횟수/라운드 | 끝 까닭 |")
P("|---|---|---|---|---|---|---|")
for o in OPP:
    s = opp_stats[o]
    P("| %s | %d | %d | %d | %d | %d/%d | %s |" % (o, s["games_with_act"], s["starts"], s["fires"], s["yields"], s["spells"], s["prounds"], ", ".join("%s %d" % (x[4:], v) for x, v in sorted(s.items()) if x.startswith("end_") and v)))

P("\n### 2.3 판마다 첫 act: 같은 판 반사실(PKG1 대 PKG1_NOP1, P1만 끈 판, 둘 다 react 인형 min(r_div)-1부터)\n")
P("서버 판 시점(arm = 서버 판)과 같은 인형 시점(arm = pkg1log react 판)을 함께 적는다. 분류 열은 규칙의 코드 목록으로 붙인 표시(적중·빗나감 판정 아님).\n")
P("| 판 | 상대 | 맵 | r_div(NOP1) | 반사실 | 첫 act (r0, H, W/멈춤) | 끝 | 코드 | r_c | 유지 | 반사실 r_c+4 (산 채 끊김/죽음/이어짐) | 분류 (서버 시점) | 같은 인형 시점 코드 / 분류 |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
def klass(a):
    if a["code"] == "reconnected_stays":
        if a["hit_cf_cut"]: return "local hit (cf alive-cut)"
        if a["hit_cf_dead"]: return "cf H dead (needs reading)"
        if a["not_distinguishable_cf_conn"]: return "not distinguishable (cf connected)"
        if a["cf_ends_early"]: return "cf game ends before r_c+4"
        return "reconnected, no cf fact"
    c = a["code"]
    if c in EXPL: return "explained miss"
    return "unexplained miss" if not c.startswith("already_connected") else "unexplained (already connected at start)"
fcnt = collections.Counter(); per_opp = collections.defaultdict(list); bias = []
for k in order:
    r = rel[k]; c = cnt[k]
    if not c["starts"]:
        continue
    sv = r["server_view"]; fa = sv["first_act_info"]; cf = fa["cf"]
    cfs = "-" if not cf else ("%s/%s/%s%s" % ("cut" if cf["alive_rc4"] and not cf["conn_rc4"] else "-", "dead" if not cf["alive_rc4"] else "-", "conn" if cf["conn_rc4"] else "-", " (cf ends early)" if cf["rc4_beyond_cf_end"] else ""))
    kl = klass(fa)
    sp = r.get("samepuppet_view"); spt = "-"
    if sp and sp.get("first_act_info"):
        f2 = sp["first_act_info"]; spt = "%s / %s" % (f2["code"], klass(f2))
    elif sp is None:
        spt = "same game (no react pair)"
    P("| %s | %s | %s | %s | %s | r%d %s W%d/%d | r%d %s%s | %s | %s | %s | %s | %s | %s |" % (sid(k), c["team"], c["map"], r["r_div_nop1"], r["cf_kind"].split(" (")[0],
      fa["r0"], tuple(fa["h"]), fa["W"], next((a["paused_rounds"] for a in sv["acts"] if a["u"] == fa["u"] and a["r0"] == fa["r0"]), 0), fa["stop_r"], fa["why"], (" note=" + fa["note"]) if fa["note"] else "", fa["code"],
      fa["r_c"], "yes" if fa["stay"] else "no", cfs, kl, spt))
    fcnt[kl] += 1; per_opp[c["team"]].append((k, kl, fa["code"]))
    for a in sv["acts"]:
        bias.append((k, a["cf_relink_40"], a["conn_before_r0m1"], sv["cf_same_game"]))
P("\n첫 act 분류 합계(서버 시점): " + ", ".join("%s %d" % x for x in sorted(fcnt.items())))
P("\n### 2.4 상대별 첫 act\n")
for o in OPP:
    P("- %s: %s" % (o, "; ".join("%s %s [%s]" % (sid(k), kl, code) for k, kl, code in per_opp[o]) or "act 없음"))
P("\n### 2.5 모든 act의 코드와 반사실 다시 잇기 (서버 시점)\n")
P("| 판 | 상대 | act (u, H, r0) | 끝 | 코드 | 분류 | r_c / 늦은 r_c(<=r0+40) | 유지 | 지음 수 / 쓴 Ti / act 라운드 | 반사실이 r0..r0+40에 H를 다시 이음 | 둘째 act | 잘못 켜짐 지음 순간 |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|")
codes = collections.Counter(); relinks = collections.Counter()
for k in order:
    r = rel[k]
    if not r.get("server_view"):
        continue
    sv = r["server_view"]
    for a in sv["acts"]:
        a["klass"] = klass(dict(a, hit_cf_cut=a.get("hit_cf_cut", False), hit_cf_dead=a.get("hit_cf_dead", False), not_distinguishable_cf_conn=a.get("not_distinguishable_cf_conn", False), cf_ends_early=a.get("cf_ends_early", False)))
        codes[a["code"]] += 1
        if not a["conn_before_r0m1"]:
            relinks["act H cut at r0-1"] += 1
            if a["cf_relink_40"] is not None: relinks["cf re-links in r0..r0+40"] += 1
        mis = [b for b in sv["build_misfire"] if b["u"] == a["u"] and b["h"] == a["h"]]
        P("| %s | %s | u%d %s r%d | r%d %s%s | %s | %s | %s / %s | %s | %d / %d / %d | %s | %s | %s |" % (sid(k), r["team"], a["u"] % 10000, tuple(a["h"]), a["r0"], a["stop_r"], a["why"], (" " + a["note"]) if a["note"] else "",
          a["code"], a["klass"], a["r_c"], a["r_c_late40"], "yes" if a["stay"] else "no", a["built"], a["spent"], a["rounds"], a["cf_relink_40"] if not sv["cf_same_game"] else "(cf = same game)",
          "yes" if a["second_act_on_owned_H"] else "no", len(mis)))
P("\n코드 합계(서버 시점, 모든 act): " + ", ".join("%s %d" % x for x in sorted(codes.items())))
P("\n국소 반사실 치우침(§14.2 6): H가 r0-1에 끊긴 act %d개 중 P1을 끈 반사실이 r0..r0+40 안에 H를 다시 이은 것 %d개. 반사실이 서버 판과 같은 판(P1 끈 기록 판이 서버 판을 떠나지 않음)인 act는 위 칸이 비어 있다." % (relinks["act H cut at r0-1"], relinks["cf re-links in r0..r0+40"]))
fa_re = [(k, rel[k]["server_view"]["first_act_info"]) for k in order if rel[k].get("server_view") and rel[k]["server_view"].get("first_act_info")]
fa_cut = [x for x in fa_re if not x[1]["conn_before_r0m1"]]
P("첫 act만: H가 r0-1에 끊긴 첫 act %d개 중 반사실이 r0..r0+40에 H를 다시 이은 것 %d개." % (len(fa_cut), sum(1 for k, f in fa_cut if f["cf_relink_40"] is not None)))
sp_diff = [k for k in order if rel[k].get("server_view") and rel[k].get("samepuppet_view") and
           [(a["r0"], a["code"], a["r_c"], a["stay"]) for a in rel[k]["server_view"]["acts"]] != [(a["r0"], a["code"], a["r_c"], a["stay"]) for a in rel[k]["samepuppet_view"]["acts"]]]
P("같은 인형 시점(arm = react 판)과 서버 시점의 act 목록(r0, 코드, r_c, 유지)이 다른 판: %d." % len(sp_diff))
nb = sum(rel[k]["server_view"]["build_new_at_r_only"] for k in rel if rel[k].get("server_view"))
mb = [(sid(k), b) for k in order if rel[k].get("server_view") for b in rel[k]["server_view"]["build_misfire"]]
P("\n짓는 순간 잘못 켜짐(모든 build 줄, 참값 r-1: H 죽음 / 칸·H 곁 산 적 가시 / 칸의 비빌더 건물): %d건. r에서만 새로 생긴 가시 %d건(따로)." % (len(mb), nb))
for sid_, b in mb:
    P("- %s %s" % (sid_, b))
P("\n### 2.6 적중 후보의 비용과 상대의 답 (첫 act, 서버 시점)\n")
P("| 판 | 상대 | 비용 Ti = 쓴 Ti + act 라운드 x2.5 | 배달 = 연속 이어진 라운드 x2.5 (지평) | 비용>배달 | 상대 40라운드: 같은 줄 가시 arm/cf | 다른 곳 가시 arm/cf | 적 빌더 라운드 arm/cf |")
P("|---|---|---|---|---|---|---|---|")
for k in order:
    r = rel[k]
    if not r.get("server_view") or not r["server_view"].get("first_act_info"):
        continue
    fa = r["server_view"]["first_act_info"]; co = fa.get("cost"); ra, rc = fa["reaction_arm_40"], fa.get("reaction_cf_40")
    g = lambda d, key: "-" if d is None else d[key]
    P("| %s | %s | %s | %s | %s | %s / %s | %s / %s | %s / %s |" % (sid(k), r["team"],
      ("%d = %d + %d x2.5" % (co["cost_ti"], co["spent_ti"], co["act_rounds"])) if co else "(유지 없음: 지음 %d, 쓴 Ti %d, act 라운드 %d)" % (fa["built"], fa["spent"], fa["rounds"]),
      ("%s = %d x2.5 (지평 r%d, 합 %s)" % (co["delivered_ti"], co["held_consecutive"], co["horizon"], co["held_any"] * 2.5)) if co else "-", ("yes" if co["cost_gt_delivered"] else "no") if co else "-",
      ra["spikes_same_line"], g(rc, "spikes_same_line"), ra["spikes_elsewhere_le6"], g(rc, "spikes_elsewhere_le6"), ra["enemy_builder_rounds_le5"], g(rc, "enemy_builder_rounds_le5")))

P("\n## 3. P5 (§16 + §17)\n")
P("### 3.1 skip, 에피소드, 잘못 켜짐 (서버 판)\n")
P("| 판 | 상대 | 맵 | skip 줄 (에피소드) | 첫 skip r | 마크 수 | (가) 잘못 / 미확인 | (나) | (다) |")
P("|---|---|---|---|---|---|---|---|---|")
t5 = collections.Counter(); op5 = collections.defaultdict(collections.Counter)
for k in order:
    r = p5[k]; sv = r["server_view"]; c = sv["counts"]
    P("| %s | %s | %s | %d (%d) | %s | %d | %d / %d | %d | %d |" % (sid(k), r["team"], r["map"], c.get("skip", 0), c.get("ep", 0), sv["first_skip_round"], sv["n_marks"], c.get("ga", 0), c.get("ga_unconf", 0), c.get("na", 0), c.get("da", 0)))
    for f in ("skip", "ep", "ga", "ga_unconf", "na", "da"):
        t5[f] += c.get(f, 0); op5[r["team"]][f] += c.get(f, 0)
    if c.get("skip", 0):
        t5["games"] += 1; op5[r["team"]]["games"] += 1
P("\n합계: skip 줄 %d, 에피소드 %d, skip이 있는 판 %d/35, 상대 %d. (가) 잘못 %d (미확인 %d), (나) %d, (다) %d.\n" % (t5["skip"], t5["ep"], t5["games"], sum(1 for o in OPP if op5[o]["games"]), t5["ga"], t5["ga_unconf"], t5["na"], t5["da"]))
P("| 상대 | skip 판/7 | skip 줄 | 에피소드 |")
P("|---|---|---|---|")
for o in OPP:
    P("| %s | %d | %d | %d |" % (o, op5[o]["games"], op5[o]["skip"], op5[o]["ep"]))
P("\n### 3.2 판마다 첫 skip 시행: 창 [s, s+40], 같은 판 반사실(PKG1 대 PKG1_NOP5)\n")
P("| 판 | 상대 | 맵 | r_div(NOP5) | s, 광석 e1, 일꾼 w1 (빈 일꾼 / 받은 쪽) | 풀린 일꾼 길: w1이 받은 다른 광석 e2 (r_g) | 팔 이어짐 | 반사실 w1 유령 묶임 | 반사실 e2 이어짐(맞바꿈) | 끝 갈래(w1) | 광석 길: 다른 일꾼 w2 (r_g) | 팔 이어짐 r_c | 반사실 e1 (산 채 끊김 r_c+4 / 창 안 이어짐) | 끝 갈래(w2) | 시행 |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
trial_stats = collections.Counter(); per_opp_tr = collections.defaultdict(list)
for k in order:
    r = p5[k]; t = r["server_view"]["trial"]
    if t is None:
        continue
    fr, op = t["freed"], t["ore"]; dt = t["skip_detail"] or {}
    if fr.get("gave_other_ore"):
        fa = "%s (r%d)" % (tuple(fr["e2"]), fr["r_g"]); fc = ("r%s" % fr["arm_conn"]["r_c"] if fr["arm_conn"]["r_c"] is not None else fr["arm_conn"]["fact"]); fh = "yes" if fr["cf_w1_ghost_held"] else "no"
        fsw = "swap r%s" % fr["swap_conn_round"] if fr["swap"] else ("-" if fr["cf_conn_e2_in_window"] is None else str(fr["cf_conn_e2_in_window"])); feb = fr["end_branch"]
    else:
        fa = fc = fh = fsw = "-"; feb = "w1 no other ore"
    if op.get("given_to_other"):
        oa = "w%d (r%d)" % (op["w2"], op["r_g"]); oc = ("r%s" % op["arm_conn"]["r_c"]) if op["arm_conn"]["r_c"] is not None else op["arm_conn"]["fact"]
        ocf = "%s / %s" % ("cut" if op["cf_alive_cut_at_rc4"] else ("-" if op["cf_alive_cut_at_rc4"] is None else "no"), op["cf_conn_in_window"]); oeb = op["end_branch"]
    else:
        oa = "-" ; oc = "-"; ocf = "-"; oeb = "e1 " + op.get("given_to_w1_again_or_nobody", "")
    cls = "hit" if t["trial_hit"] else ("swap only" if t["trial_swap_only"] else "no hit")
    trial_stats[cls] += 1; per_opp_tr[r["team"]].append((sid(k), cls, fr.get("local_hit"), op.get("local_hit"), feb, oeb))
    P("| %s | %s | %s | %s | s=%d e1=%s w1=%d (others=%s, to=%s) | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (sid(k), r["team"], r["map"], r["r_div_nop5"], t["s"], tuple(t["e1"]), t["w1"], dt.get("others"), dt.get("to"),
      fa, fc, fh, fsw, feb, oa, oc, ocf, oeb, cls))
_dv = 0
for k in order:
    a = p5[k]["server_view"]["trial"]; b = (p5[k].get("samepuppet_view") or {}).get("trial")
    if a is not None and b is not None:
        f = lambda t: (t["s"], tuple(t["e1"]), t["w1"], t["freed"].get("r_g"), t["freed"].get("local_hit"), t["ore"].get("local_hit"), t["freed"].get("end_branch"), t["ore"].get("end_branch"), t["freed"].get("swap"), t["ore"].get("swap"))
        _dv += f(a) != f(b)
P("\n같은 인형 시점(arm = react 판)과 서버 시점의 시행 사실(s, e1, w1, r_g, 적중, 끝 갈래, 맞바꿈)이 다른 판: %d." % _dv)
P("\n시행 %d판: " % sum(trial_stats.values()) + ", ".join("%s %d" % x for x in sorted(trial_stats.items())))
P("\n### 3.3 상대별 시행 결과 (풀린 일꾼 길 적중 / 광석 길 적중 / 끝 갈래)\n")
for o in OPP:
    P("- %s: %s" % (o, "; ".join("%s %s [freed hit=%s, ore hit=%s; w1 %s, w2 %s]" % x for x in per_opp_tr[o]) or "skip 없음"))
P("\n### 3.4 해로움 칸 (§17.4, 서버 시점)\n")
hn = 0
for k in order:
    t = p5[k]["server_view"]["trial"]
    if t and t["ore"].get("harm"):
        h = t["ore"]["harm"]
        P("- %s %s: w2 닫음 %s (%s), 반사실이 s+190 안에 같은 H를 이음 %s, 반사실 상대 행동 첫 갈림 %s -> 후보 %s, 구분 안 됨 %s" % (sid(k), p5[k]["team"], h["w2_closed_in_40"], h["closed_as"], h["cf_connected_in_190"], h["cf_opponent_actions_first_diff_in_[s,s+190]"], h["harm_candidate"], h["cannot_tell"]))
        hn += 1
P("\n광석 길 시행 %d판 중 위 줄이 있는 판 %d. 해로움 후보 %d, 구분 안 됨 %d." % (sum(1 for k in p5 if p5[k]["server_view"]["trial"] and p5[k]["server_view"]["trial"]["ore"].get("given_to_other")), hn,
  sum(1 for k in p5 if p5[k]["server_view"]["trial"] and (p5[k]["server_view"]["trial"]["ore"].get("harm") or {}).get("harm_candidate")),
  sum(1 for k in p5 if p5[k]["server_view"]["trial"] and (p5[k]["server_view"]["trial"]["ore"].get("harm") or {}).get("cannot_tell"))))
P("\n### 3.5 비용 (시행마다: 받은 일의 Ti 기준값 x 개수 / 일 라운드 x2.5 / 배달 라운드 x2.5)\n")
for k in order:
    t = p5[k]["server_view"]["trial"]
    if not t:
        continue
    out = []
    for nm, p in (("w1->e2", t["freed"]), ("w2->e1", t["ore"])):
        if p.get("cost"):
            out.append("%s: 지음 %s, 기준 Ti %s (비용 배율 미적용), 일 %d라운드 x2.5 = %s, 끝 %s" % (nm, p["cost"]["n"], p["cost"]["base_ti"], p["cost"]["task_rounds"], p["cost"]["delay_ti"], p["end_branch"]))
    P("- %s %s: %s" % (sid(k), p5[k]["team"], "; ".join(out) or "받은 일 없음"))
P("\n### 3.6 상대의 답 (첫 skip 장면 40라운드, 같은 줄 = 광석 체비쇼프 1 새 가시 / 다른 곳 / 적 빌더 라운드, arm | cf)\n")
for k in order:
    t = p5[k]["server_view"]["trial"]
    if not t:
        continue
    out = []
    for nm, rx in t.get("reaction", {}).items():
        a, c = rx["arm_40"], rx["cf_40"]
        out.append("%s %s: %d/%d/%d | %s" % (nm, "arm", a["spikes_same_line"], a["spikes_elsewhere_le6"], a["enemy_builder_rounds_le5"], "-" if c is None else "%d/%d/%d" % (c["spikes_same_line"], c["spikes_elsewhere_le6"], c["enemy_builder_rounds_le5"])))
    P("- %s %s: %s" % (sid(k), p5[k]["team"], "; ".join(out)))

P("\n## 4. 지렛대 (서술만, 결정에 쓰지 않음)\n")
if lev:
    P("같은 상대·맵·자리의 v20 holdn 창 판과 짝. 이어진 Ti 하베스터(connected_ti), r100 / r150.\n")
    P("| 상대 | 맵 | 자리 v26/v20 | v26 r100 | v20 r100 | v26 r150 | v20 r150 |")
    P("|---|---|---|---|---|---|---|")
    for k in order:
        if k not in lev:
            continue
        l = lev[k]
        f = lambda x, r: "-" if not x or str(r) not in x else x[str(r)]["connected_ti"]
        P("| %s | %s | %s/%s%s | %s | %s | %s | %s |" % (l["team"], l["map"], l["seat26"], l["seat20"], "" if l["same_seat"] else " (자리 다름)", f(l["v26"], 100), f(l["v20"], 100), f(l["v26"], 150), f(l["v20"], 150)))
else:
    P("(lever26.md 참조)")
