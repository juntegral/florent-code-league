"""Tables of argument 9 material from runs/, cf/, meas/, h1_9.json (all written by the scripts of this folder). No verdicts: counts and per-game rows.
  python3 -I experiments/2026-11-25-arg9-material/summarize9.py > summary.md"""
import collections, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
def L(d):
    out = {}
    p = os.path.join(HERE, d)
    for f in sorted(os.listdir(p)) if os.path.isdir(p) else []:
        if f.endswith(".json"):
            out[f[:-5]] = json.load(open(os.path.join(p, f)))
    return out
runs, cf, meas = L("runs"), L("cf"), L("meas")
h1 = {r["gid"]: r for r in json.load(open(os.path.join(HERE, "h1_9.json")))} if os.path.isfile(os.path.join(HERE, "h1_9.json")) else {}
ARMS = ["base", "holdn", "ring", "fold"]
MAPS = ["senja", "oresund", "fano", "dovre", "hallands", "tjorn", "heimaey"]
def key(r): return (r["team"], MAPS.index(r["map"]))
def sg(gid): return gid[:8] + "_" + gid[-1]
P = print

P("# 논증 9 서버 시험 재료 (1단계 기계 일, 판정 없음)\n")
P("## 1. 로컬 재현의 같음 (판마다, 올린 폴더 그대로, 기록 인형, 같은 자리·mapSeed, --tle 10)\n")
P("| 창 | 판 | 서버 판과 같음(first_divergence null) | 같지 않음 | 진단 복사본(log)도 같지 않음 |")
P("|---|---|---|---|---|")
for a in ARMS:
    rs = [r for r in runs.values() if r["arm"] == a]
    nn = [r for r in rs if r["fidelity"]["first_divergence"] is not None]
    nl = [r for r in nn if r.get("log_fidelity_first_divergence") not in (None,) ]
    P("| %s | %d | %d | %d | %d |" % (a, len(rs), len(rs) - len(nn), len(nn), len(nl) if a != "base" else 0))
P("\n같지 않은 판 (플레인 폴더 실행 기준):\n")
P("| 창 | 상대 | 맵 | 자리 | 처음 갈린 라운드 | 진단 복사본의 갈림 | 판 길이(서버/로컬) | 갈린 개체(첫 줄) | DL 출처 |")
P("|---|---|---|---|---|---|---|---|---|")
for r in sorted(runs.values(), key=lambda r: (ARMS.index(r["arm"]),) + key(r)):
    f = r["fidelity"]
    if f["first_divergence"] is not None:
        P("| %s | %s | %s | %s | %s | %s | %s/%s | %s | %s |" % (r["arm"], r["team"], r["map"], r["seat"], f["first_divergence"], r.get("log_fidelity_first_divergence", "-"),
          f["rounds_server"], f["rounds_local"], (f["diff"][0][:150] if f["diff"] else ""), r.get("dl_source", "plain")))
P("\n결과(승자) 같음: 서버 대 로컬 판 결과가 다른 판: %s\n" % [sg(r["gid"]) for r in runs.values() if r["fidelity"]["first_divergence"] is None and r["fidelity"]["server"] != r["fidelity"]["local"]])

P("## 2. DL 줄 수 (창마다, 로컬 재현의 우리 쪽 줄)\n")
for a in ARMS:
    c = collections.Counter(); ng = collections.Counter()
    for r in runs.values():
        if r["arm"] == a:
            for k, v in r["dl_counts"].items():
                c[k] += v; ng[k] += 1
    P("- %s: %s" % (a, "; ".join("%s=%d (판 %d)" % (k, c[k], ng[k]) for k in sorted(c))))
P("")

# ----------------------------------------------------------------------------------- C1n
P("## 3. C1n (v20, holdn): 켜짐, 장면, 앎, 켜짐 빠짐, 잘못 켜짐\n")
H = sorted([m for m in meas.values() if m["arm"] == "holdn"], key=key)
P("판 %d. 켜짐 = DL `line.heal harvester_hold heal`(잡기 줄). 장면 = 가시 곁 산 H, 줄 코어까지 이어짐, 줄 칸 모두 모든 산 적 가시 사거리 밖, 서는 칸까지 m<=6 (참값, 서버 판). 앎 = 위에 더해 곁 가시가 한 빌더 시야(r2 20), 곁 가시 하나, hold_in_time, 다른 빌더가 서는 칸에 없음(공격조·비상은 리플레이로 볼 수 없음).\n" % len(H))
P("| 상대 | 맵 | 자리 | 잡기 수 | keep 수 | 장면(가시 곁 H) 에피소드 | 그중 참값 장면 | 참값+앎 | 켜짐 빠짐 | 참값 장면 라운드 | DL 출처 |")
P("|---|---|---|---|---|---|---|---|---|---|---|")
tot = collections.Counter()
for m in H:
    c = m["c1n"]
    P("| %s | %s | %s | %d | %d | %d | %d | %d | %d | %d | %s |" % (m["team"], m["map"], m["seat"], c["n_fires_dl"], c["n_keep_dl"], c["n_episodes"], c["n_episodes_truth"], c["n_episodes_truth_K"], c["n_missed"], c["scene_rounds"], m.get("dl_source", "plain")[:5]))
    tot["games"] += 1; tot["games_fire"] += c["n_fires_dl"] > 0; tot["fires"] += c["n_fires_dl"]; tot["ep"] += c["n_episodes"]; tot["ep_truth"] += c["n_episodes_truth"]
    tot["ep_truthK"] += c["n_episodes_truth_K"]; tot["missed"] += c["n_missed"]; tot["games_truth"] += c["n_episodes_truth"] > 0; tot["games_truthK"] += c["n_episodes_truth_K"] > 0
P("\n합계: 판 %(games)d, 켜진 판 %(games_fire)d (잡기 %(fires)d), 에피소드 %(ep)d, 참값 장면 에피소드 %(ep_truth)d (판 %(games_truth)d), 참값+앎 %(ep_truthK)d (판 %(games_truthK)d), 켜짐 빠짐 %(missed)d\n" % tot)
P("에피소드 가운데 참값 장면이 아닌 것의 첫 줄에서 서지 않은 조건 (conn / clear / m<=6):\n")
cc = collections.Counter()
for m in H:
    for e in m["c1n"]["episodes"]:
        if not e["truth_rows"]:
            cc[("conn" if e["conn_first"] else "no-conn", "clear" if e["clear_first"] else "reach-hit", "m<=6" if (e["m_min_first"] is not None and e["m_min_first"] <= 6) else "m>6/none")] += 1
for k, v in sorted(cc.items(), key=lambda kv: -kv[1]):
    P("- %s: %d" % (k, v))
P("\n켜짐 빠짐 에피소드(참값+앎이 선 뒤 2라운드 안에 잡기 없음):\n")
P("| 판 | H | 에피소드 | 첫 참값+앎 라운드 | 이후 첫 잡기 | 앎 빌더의 수(r..r+2) |")
P("|---|---|---|---|---|---|")
for m in H:
    for e in m["c1n"]["episodes"]:
        if e.get("missed"):
            P("| %s %s %s | %s | %d-%d | %s | %s | %s |" % (sg(m["gid"]), m["team"], m["map"], e["H"], e["r_start"], e["r_end"], e["first_truth_K"], e.get("first_take_after_K"), e.get("K_builder_acts_rk..rk+2")))
P("\n### 잡기마다 참값 점검 (잘못 켜짐: 시작, 앎 갈래, 기간)\n")
P("| 판 | 라운드 | H | 곁 가시(참값, r-1/r) | 줄 이어짐(참값, r-1/r) | 줄 칸 사거리 밖(참값, r-1/r) | 로그 line/clear | 시작 잘못 켜짐(두 스냅숏 모두 실패) | 한 스냅숏이라도 실패 | 앎 갈래 | 줄 끊긴 뒤 붙어 있던 라운드 | 기간 잘못 켜짐(>4) | 끝 | 이유 |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
nt = collections.Counter()
for m in H:
    for t in m["c1n"]["takes"]:
        P("| %s %s %s | %d | %s | %d/%d | %s/%s | %s/%s | %s/%s | %s | %s | %s | %s | %s | %s | %s |" % (sg(m["gid"]), m["team"][:8], m["map"], t["r"], t["H"], t["snap"]["prev"]["adj"], t["snap"]["now"]["adj"], t["snap"]["prev"]["conn"], t["snap"]["now"]["conn"],
          t["snap"]["prev"]["clear"], t["snap"]["now"]["clear"], t["log_line"], t["log_clear"], t["truth_misfire_start"], t["misfire_any_snapshot"], t["knowledge_branch"], t["held_after_disconnect"], t["misfire_duration"], t["end"], t.get("why", "")))
        nt["takes"] += 1; nt["mis_any"] += t["misfire_any_snapshot"]; nt["mis_start"] += t["truth_misfire_start"]; nt["know"] += t["knowledge_branch"]; nt["mis_dur"] += t["misfire_duration"]
        nt["no_adj"] += t["no_adjacent_spike_true"]; nt["not_conn"] += not t["truth_conn"]
        nt["clear_false"] += (t["truth_conn"] and not t["truth_clear"])
P("\n합계: 잡기 %(takes)d, 시작 잘못 켜짐(두 스냅숏 모두 실패) %(mis_start)d, 한 스냅숏이라도 실패 %(mis_any)d (줄 안 이어짐 %(not_conn)d, 줄 칸 사거리 안 %(clear_false)d), 그중 앎 갈래 %(know)d, 기간 잘못 켜짐 %(mis_dur)d, 곁 가시 없음(참값) %(no_adj)d\n" % nt)
P("### 처음 잡기 반사실과 적중 시험 (13' 5, 6)\n")
P("| 판 | r_fire | r_div (바탕 갈림) | s | r_eval | 가시 s+9까지 삶(died) | 팔 H 삶 | 바탕 H 삶 | 줄 r_eval까지 이어짐 | 분류 |")
P("|---|---|---|---|---|---|---|---|---|---|")
cat = collections.Counter()
for m in H:
    h = m.get("c1n_hit")
    if not h:
        continue
    P("| %s %s %s | %s | %s | %s | %s | %s (%s) | %s | %s | %s | %s |" % (sg(m["gid"]), m["team"][:8], m["map"], h["r_fire"], h.get("r_div"), h.get("s"), h.get("r_eval"), h.get("spike_alive_to_s9"), h.get("spike0_died"),
      h.get("arm_H_alive"), h.get("cf_H_alive"), h.get("arm_chain_connected_through_r"), h["cat"]))
    cat[h["cat"].split(" (")[0]] += 1
P("\n분류 수: %s" % dict(cat))
P("상대별 적중(local): %s\n" % sorted({m["team"] for m in H if m.get("c1n_hit", {}).get("cat", "").startswith("적중")}))

# ----------------------------------------------------------------------------------- B1
P("## 4. B1 (v21, ring)\n")
R = sorted([m for m in meas.values() if m["arm"] == "ring"], key=key)
P("| 상대 | 맵 | 자리 | 고리 켜짐 수 | 첫 켜짐 r | 모드 / 마지막 plan 줄 | 켜짐 광석 = 첫 Ti 계획 | 고리 완성 r (<=20?) | 계획/지음(60) | 고리 다 선 채 H 곁 적 가시(잘못 켜짐) | 고리 미완성 중 H 곁 가시 | 적이 옴(r, 종류, 거리) | 팔 H 잃은 r | 이유 | 고리 칸 첫 잃음 r | 고리 잃음→H 잃음 | 바탕 같은 자리 H 잃은 r | 팔 H 삶 at 잃음+9 |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for m in R:
    b = m["b1"]
    if not b["n_fires"]:
        P("| %s | %s | %s | 0 | | | | | | | | | | | | | | |" % (m["team"], m["map"], m["seat"])); continue
    for k, f in enumerate(b["fires"]):
        P("| %s | %s | %s | %d | %s | %s | %s | %s (%s) | %s/%s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (m["team"], m["map"], m["seat"], b["n_fires"], f["r_fire"], "%s / %s%s" % (f["plan_mode"], f["last_plan_event_for_ore"], "" if f["plan_from_log"] else " (계획 칸 로그 없음: 고리 칸 = 켜진 뒤 60라운드 안 내 장벽)"), f["is_first_ti_plan"], f["ring_complete_round"], f["ring_complete_le_20"], f["planned"], f["built_in_60"],
          [(s["born"], s["tile"], s["tile_in_plan"]) for s in f["spikes_beside_H_all_ring_standing"]], [(s["born"], s["tile"]) for s in f["spikes_beside_H_ring_incomplete"]][:3], f["enemy_came"], f["H_loss_round"], f["H_loss_cause"],
          f["ring_barrier_first_lost"], f["rounds_ring_loss_to_H_loss"], f.get("base_H_loss_round", f.get("base_H_life_on_O") if isinstance(f.get("base_H_life_on_O"), str) else "no base H loss"),
          ("%s (ended before: %s)" % (f.get("arm_H_alive_at_base_loss_plus9"), f.get("arm_ended_before")) if "arm_H_alive_at_base_loss_plus9" in f else "-")))
P("\n켜진 판: 맵별 %s" % dict(collections.Counter(m["map"] for m in R if m["b1"]["n_fires"])))
P("\n### 이동(shift): H1 곁이 아니라 첫 컨베이어 곁에 선 적 가시 (<=150, counts-2 정의 `first_beside_conv1_fixed`), 창마다\n")
P("| 창 | H1 있는 판 | 첫 컨베이어 있는 판 | H1 곁 가시 <=150 | 줄1곁(첫 컨베이어 곁) <=150 | dovre만: H1 곁 <=150 / 줄1곁 <=150 / 판 |")
P("|---|---|---|---|---|---|")
for a in ARMS:
    rs = [h1[g] for g in h1 if h1[g].get("arm") == a and h1[g].get("h1")]
    allg = [h1[g] for g in h1 if h1[g].get("arm") == a]
    ch = [x for x in rs if x["h1"]["first_conv_tile"] is not None]
    a150 = sum(1 for x in rs if x["h1"]["first_beside_h1"] is not None and x["h1"]["first_beside_h1"] <= 150)
    b150 = sum(1 for x in ch if x["h1"]["first_beside_conv1_fixed"] is not None and x["h1"]["first_beside_conv1_fixed"] <= 150)
    dv = [x for x in allg if x["map"] == "dovre"]
    dvh = [x for x in dv if x.get("h1")]
    P("| %s | %d/%d | %d | %d | %d | %d / %d / %d |" % (a, len(rs), len(allg), len(ch), a150, b150,
      sum(1 for x in dvh if x["h1"]["first_beside_h1"] is not None and x["h1"]["first_beside_h1"] <= 150),
      sum(1 for x in dvh if x["h1"]["first_conv_tile"] is not None and x["h1"]["first_beside_conv1_fixed"] is not None and x["h1"]["first_beside_conv1_fixed"] <= 150), len(dv)))
P("\n줄1곁 <=150인 판 (창, 상대, 맵, 자리, 라운드, 순서): ")
for a in ARMS:
    for x in sorted([x for x in h1.values() if x.get("arm") == a and x.get("h1") and x["h1"]["first_beside_conv1_fixed"] is not None and x["h1"]["first_beside_conv1_fixed"] <= 150], key=lambda x: x["gid"]):
        P("- %s %s %s %s r%s %s" % (a, x["team"], x["map"], x["seat"], x["h1"]["first_beside_conv1_fixed"], x["h1"]["conv1_fixed_order"]))

# ----------------------------------------------------------------------------------- E3
P("\n## 5. E3 (v22, fold)\n")
F = sorted([m for m in meas.values() if m["arm"] == "fold"], key=key)
P("참값 설치 티타늄 하베스터 = 광석 칸(env 2)에 서 있는 하베스터, 스냅숏 r(사전 등록 e3_misfire.py와 같은 정의). 봇 값은 진단 복사본의 FOLDDBG 줄(코어 라운드마다).\n")
P("| 상대 | 맵 | 자리 | 접기 시작 r | 끝 r | 참값 내/적 (r) | 참값 내/적 (r-1) | 봇 내/적 | 시작 잘못 켜짐(r) | 시작 잘못 켜짐(r-1) | 접은 동안 내가 앞선 라운드(최장 연속/합/접힌 길이) | 기간 잘못 켜짐(>4) | 시작 원인 갈래 | 기간 원인 갈래 (최장 앞선 구간 시작 r, 그때 참값 내/적) |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
tt = collections.Counter()
for m in F:
    e = m["e3"]
    if not e["folds"]:
        continue
    for f in e["folds"]:
        P("| %s | %s | %s | %s | %s | %s/%s | %s/%s | %s/%s | %s | %s | %s/%s/%s | %s | %s | %s |" % (m["team"], m["map"], m["seat"], f["start"], f["end"], f["mine_truth"], f["theirs_truth"], f["mine_truth_prev"], f["theirs_truth_prev"],
          f["bot_mine"], f["bot_theirs"], f["misfire_start"], f["misfire_start_prev"], f["lead_longest_run"], f["lead_rounds_total"], f["fold_rounds"], f["misfire_duration"], "; ".join(f["cause_flags"])[:200], ("r%s truth %s bot %s; bot not-behind at r%s (lag %s), fold end %s rounds later: %s" % (f["lead_run_start"], f.get("duration_run_start_truth"), f.get("duration_run_start_bot"), f.get("bot_first_not_behind_round"), f.get("lag_truth_lead_to_bot_not_behind"), f.get("rounds_bot_not_behind_to_fold_end"), "; ".join(f["duration_cause_flags"])[:260])) if f["misfire_duration"] else ""))
        tt["folds"] += 1; tt["mis_start"] += f["misfire_start"]; tt["mis_start_prev"] += f["misfire_start_prev"]; tt["mis_dur"] += f["misfire_duration"]
P("\n합계: 판 %d, 접은 판 %d, 접기 시작 %d, 시작 잘못 켜짐(r) %d, (r-1) %d, 기간 잘못 켜짐 %d" % (len(F), sum(1 for m in F if m["e3"]["folds"]), tt["folds"], tt["mis_start"], tt["mis_start_prev"], tt["mis_dur"]))
P("접은 판 상대: %s" % sorted({m["team"] for m in F if m["e3"]["folds"]}))
P("\n### 처음 접기의 반사실 바탕 (약함: 인형 상대 구간)\n")
P("| 판 | 접힘 창 [시작, 끝] | r_div | 바탕 출발(창 안) | 팔 출발(창 안) | 바탕 단계 최대(복귀 전) | PLACE r | FIRE r | 복귀 r | 적 코어 HP 최소(출발 뒤) | 바탕 승자 | 바탕 출발 뒤 80라운드 안 빌더 잃음/출발 때 수 | 공격 실패 후보 | 팔 티타늄 하베스터(창) | 바탕 티타늄 하베스터(창) | 팔이 더 지음 |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for m in F:
    c = m.get("e3_cf")
    if not c:
        continue
    P("| %s %s %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s/%s | %s | %s | %s | %s |" % (sg(m["gid"]), m["team"][:8], m["map"], c["window"], c.get("r_div"), c["cf_departs_in_window"], c["arm_departs_in_window"],
      c.get("cf_max_phase_before_return"), c.get("cf_place_round"), c.get("cf_fire_round"), c.get("cf_return_to_prep"), c.get("cf_enemy_core_min_hp_after"), c.get("cf_winner"),
      c.get("cf_builders_lost_by_d+80"), c.get("cf_builders_alive_at_d"), c.get("strike_lost_candidate"), c["arm_ti_births_in_window"], c["cf_ti_births_in_window"], c["arm_more_ti_harvesters"]))
P("\n(반사실이 없는 접힌 판: %s)" % [sg(m["gid"]) for m in F if m["e3"]["folds"] and not m.get("e3_cf")])
P("\n## 6. 반사실 재현 (cf/): 판마다 r_div\n")
P("| 판 | 창 | r_fire | r_div | react 대 record 처음 다른 라운드 | 메모 |")
P("|---|---|---|---|---|---|")
for gid, c in sorted(cf.items()):
    P("| %s %s %s | %s | %s | %s | %s | %s |" % (sg(gid), c["team"][:8], c["map"], c["arm"], c["r_fire"], c.get("r_div"), c.get("react_vs_record_first_diff"), c.get("note") or c.get("error") or ""))

P("\n### 반사실과 바탕이 처음 갈린 때가 store(코어 통신 칸)뿐인 판 (행동은 같음)\n")
sdp = os.path.join(HERE, "storediff9.json")
if os.path.isfile(sdp):
    sd = json.load(open(sdp))
    P("| 판 | 창 | r_fire | r_div | 다른 슬롯 | 상대 store 같음 |")
    P("|---|---|---|---|---|---|")
    for gid, d in sorted(sd.items()):
        P("| %s %s %s | %s | %s | %s | %s | %s |" % (sg(gid), d["team"][:8], d["map"], d["arm"], d["r_fire"], d["r_div"], d["slots_differ"], d["opp_store_same"]))
    P("\nr_div < r_fire인 판: %s" % sorted((sg(g), c["arm"]) for g, c in cf.items() if c.get("r_div") is not None and c["r_div"] < c["r_fire"]))
