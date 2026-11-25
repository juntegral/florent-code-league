"""Builds README.md from cf/, meas/, scan/, storediff.json, frames_index.json. python3 -I experiments/2026-11-25-arg8-cf/report.py"""
import collections, glob, json, os
H0 = os.path.dirname(os.path.abspath(__file__))
J = lambda p: json.load(open(p))  # noqa: E731
CF = {d["gid"]: d for d in (J(f) for f in sorted(glob.glob(H0 + "/cf/*.json")))}
M = {d["gid"]: d for d in (J(f) for f in sorted(glob.glob(H0 + "/meas/*.json")))}
SC = [J(f) for f in sorted(glob.glob(H0 + "/scan/*.json"))]
SD = J(H0 + "/storediff.json")
FR = J(H0 + "/frames_index.json")
AL = {d["gid"]: d for d in (J(f) for f in sorted(glob.glob(H0 + "/armlog/*.json")))}
CL = {d["gid"]: d for d in (J(f) for f in sorted(glob.glob(H0 + "/cflog/*.json")))}
OPP = {"Cookie SE": "Cookie", "EMPEROR Tung": "EMPEROR", "Erebus": "Erebus", "Pantheon": "Pantheon", "Torsko": "Torsko"}
ORDER = ["EMPEROR", "Erebus", "Pantheon", "Cookie", "Torsko"]
MAPS = ["senja", "oresund", "fano", "dovre", "hallands", "tjorn", "heimaey"]
o = []
P = o.append


def op(t):
    return OPP.get(t, t)


def tab(head, rows):
    P("| " + " | ".join(head) + " |"); P("|" + "---|" * len(head))
    for r in rows:
        P("| " + " | ".join(str(x) for x in r) + " |")
    P("")


def gl(d):
    return "%s %s %s g%s" % (d["arm"], op(d["team"]), d["map"], d["gid"].rsplit("_", 1)[1])


def acts_s(a):
    if a is None:
        return "-"
    return ";".join(" ".join(str(x) for x in t) for t in a)


def kind_of(d):
    f = d["fires"]
    if not d["diffs"]:
        sd = SD.get(d["gid"])
        return "store only (slot %s)" % ",".join(str(i) for i in sd["slots_differ"]) if sd else "none"
    x = d["diffs"][0]
    a, b = x["arm"], x["base_cf"]
    arm = d["arm"]
    if arm == "hold":
        Hs = {tuple(t[3]) for t in f if t[4] == "heal"}
        if a and a[0][0] == "heal" and tuple(a[0][1:3]) in Hs:
            return "match: heal H"
        if a and a[0][0] == "move" and any(abs(a[0][1] - h[0]) + abs(a[0][2] - h[1]) == 1 for h in Hs):
            return "match: move to orth neighbour of H"
        return "other (%s vs %s)" % (a[0][0] if a else "arm idle", b[0][0] if b else "base idle")
    if arm == "ring":
        O = tuple(sorted(f)[0][3]) if f else None
        if a and a[0][0] == "build" and a[0][1] == "barrier" and O and max(abs(a[0][2] - O[0]), abs(a[0][3] - O[1])) <= 2:
            return "match: barrier near ore"
        if a and a[0][0] == "move" and O:
            dd = max(abs(a[0][1] - O[0]), abs(a[0][2] - O[1]))
            return ("match: step to the ring area (Chebyshev %d of the ore)" % dd) if dd <= 2 else "other: move only, %d from the ore" % dd
        return "other (%s vs %s)" % (a[0][0] if a else "arm idle", b[0][0] if b else "base idle")
    if a and a[0][0] == "build" and a[0][1] in ("conveyor", "splitter") and not (b and b[0][0] == "build"):
        return "match: arm-only conveyor/splitter build"
    if a and a[0][0] == "build" and b and b[0][0] == "build":
        return "other: both build, different tile/kind"
    return "other (%s vs %s)" % (a[0][0] if a else "arm idle", b[0][0] if b else "base idle")


P("# 논증 8 반사실 짝 측정 (1단계 기계 일, 판정 없음)")
P("")
P("만든 날 2026-11-25. 근거 계획: `docs/selection-argument-8.md` 14절(이 절이 앞 절을 이긴다), 3.1(마), 6.3, 13 R2·R3·R5. 아래는 잰 사실이고 적중·빗나감·채택은 적지 않았다. 판단은 메인 세션이 한다. 모든 명령 줄과 출력은 이 폴더의 `*_log.txt`에 있다(실패한 명령은 `EXIT n`, 이번 실행에서는 0건).")
P("")
P("## 0. 한눈에")
P("")
arms = ["hold", "ring", "risk"]
cnt = {a: [d for d in CF.values() if d["arm"] == a] for a in arms}
P("- 반사실 바탕 판 44개(hold 14, ring 9, risk 21) 모두 돌렸고 r_div를 얻었다(`base 판이 서버 팔 판과 끝까지 같은` 판 0). 로컬 재현의 확인: 팔 로그판 44/44 + 안 켜진 61판 모두 `fidelity first_divergence null`(서버 판과 같음), 반사실 로그판 44/44가 반사실 바탕 판과 같음.")
P("- 우리 첫 갈림이 '수'가 아니라 코어 저장소(store) 쓰기뿐인 판 9개(hold 4, risk 5): 아래 2절.")
hv = [t for t in M.values() if t["arm"] == "hold"]
Tk0 = [e for t in hv for e in t["b"]["takes"]]
Rf0 = [e for t in M.values() if t["arm"] == "ring" for e in t["b"]["fires"]]
Rk0 = [e for t in M.values() if t["arm"] == "risk" for e in t["b"]["fires"]]
P("- A: r_div 얻음 hold %d/14, ring %d/9, risk %d/21. B: hold 켜짐 %d번 중 ① 실패 %d, ② 실패 %d, ③ no %d, ④ 실패 %d; ring 켜짐 %d번 중 ① (c)아님 %d(=팀 첫 티타늄 하베스터 칸이 아닌 광석), ② 실패 %d, ③ 실패 %d, ④ %d; risk 켜짐 %d번 중 ①②③ 실패 %d·%d·%d. C: hold 켜짐 없이 끝난 장면 에피소드 %d(덮이지 않은 것 %d), ring 평가된 장면 중 빠짐 후보 %d/%d, risk 장면 plan 중 detour 없음 %d/%d. D: 아래 5절 표. E: 그림 %d장." % (
    sum(1 for t in CF.values() if t["arm"] == "hold" and t.get("r_div") is not None), sum(1 for t in CF.values() if t["arm"] == "ring" and t.get("r_div") is not None), sum(1 for t in CF.values() if t["arm"] == "risk" and t.get("r_div") is not None),
    len(Tk0), sum(1 for e in Tk0 if not e["chk1_spike_adjacent"]), sum(1 for e in Tk0 if e["chk2_two_or_more_true"]), sum(1 for e in Tk0 if e["chk3_heal_in_time"] == "no"), sum(1 for e in Tk0 if e["chk4_misfire"]),
    len(Rf0), sum(1 for e in Rf0 if not e["chk1_is_first_titanium_harvester_tile"]), sum(1 for e in Rf0 if max(e["chk2_enemy_spike_adjacent_true"]) > 0), sum(1 for e in Rf0 if e["chk3_misfire"]), sum(1 for e in Rf0 if e["chk4_trapped"]),
    len(Rk0), sum(1 for e in Rk0 if e["log"] and not e["chk1_bfs_through_known_range"]), sum(1 for e in Rk0 if e["log"] and e["chk2_detour_reach_not_fewer"]), sum(1 for e in Rk0 if e["log"] and e["chk3_detour_longer_than_lim"]),
    sum(s["n_episodes_missed_entirely"] for s in SC if s["arm"] == "hold"), sum(s["n_episodes_missed_entirely_uncovered"] for s in SC if s["arm"] == "hold"),
    sum(s["n_eval_scene_missed"] for s in SC if s["arm"] == "ring"), sum(s["n_eval_scene"] for s in SC if s["arm"] == "ring"),
    sum(s["n_scene_missed"] for s in SC if s["arm"] == "risk"), sum(s["n_scene_plans"] for s in SC if s["arm"] == "risk"), len(FR)))
P("")
P("## 1. 방법 (모든 절 공통)")
P("")
P("- **반사실 바탕**(`cf.py`): 켜진 팔 판마다 (1) 서버 팔 리플레이에서 `branch.build_script`(상대 팀 id로 따로 둔 판 거름)로 상대의 수를 되찾아 기록 인형(record)을 만들고, (2) 바탕 올린 폴더 `up15/ship3d`를 우리 자리에서 그 인형과 그 판의 mapSeed로 `fcode run --tle 10`으로 둔다(우리 자리는 서버와 같음). (3) `branch.fidelity(서버 팔 판, 이 로컬 판)`의 첫 갈림이 r_div. (4) 상대 인형을 react 꼴로 바꾸고 환경 변수 `PUPPET_REACT_FROM = r_div − 1`로 같은 판을 다시 두어 반사실 바탕을 얻는다. `branch.py`의 인형 코드는 `REACT_FROM = int(os.environ['PUPPET_REACT_FROM'])`(script.json mode가 react일 때)를 읽고 `if REACT_FROM is not None and r > REACT_FROM: self.react(...)`로 쓴다. 그래서 값 r_div−1은 반응이 라운드 r_div부터 시작함을 뜻한다(라운드 r = 리플레이 turn 번호 r, `dl_decode`가 `line_round_eq_turn`로 확인하는 것과 같음).")
P("- **팔 판의 로컬 재현**: `fires.py`가 만든 `WORK/<판>/local.replay26`(105판 모두 서버와 같음, `fires_log.txt`)을 쓴다. 이 판 위의 측정에는 `armlog.py`가 같은 판을 진단 복사본(`ship3d_{hold,ring,risk}_log`, 위 폴더에서 `main.py` 한 줄만 `debug.log` 켬 + risk는 `lim`을 찍음 + ring은 `ringdiag`를 찍음; 이 로그 줄 말고는 같은 코드)으로 다시 두어 봇 자신의 `V3LOG`(stderr)를 얻는다. 105판 모두 서버 판과 `fidelity null`로 같다(`armlog_log.txt`, `armlog_all_log.txt`, `armlog_ring2_log.txt`). 반사실 바탕의 plan은 같은 꼴로 `ship3d_log`를 `cflog.py`로 돌려 읽는다(44판 모두 반사실 바탕 판과 같음, `cflog_log.txt`).")
P("- 따로 둔 판 거름: `common.load()`가 두 팀 id로 `Holdout.why`를 먼저 부르고(따로 둔 판 0), `branch.build_script`가 한 번 더 부른다. 금지 맵 여덟은 assert로 막았다(나타나지 않음). 리플레이는 모두 `$FLORENT_SCRATCH` 아래다. `render.py`는 자체 거름이 이름으로 작동하도록 `<판>.replay26` 이름의 심볼릭 링크로 읽었다.")
P("- 라운드·상태 읽기: `scene.py`가 리플레이 turn마다 개체 표(종류, 칸, hp, 팀, 방향)와 이벤트(고침·공격·발사·hp·제거·놓음·지음·걸음)를 쌓는다(상태 r = turn r까지 적용한 뒤). 제거 원인은 그 turn의 이벤트만으로 가른다(`removal_cause`).")
P("")
# ---------------- A
P("## 2. A. 반사실 바탕: r_div, r_fire, 첫 갈림 수")
P("")
P("정의: r_div = `branch.fidelity(서버 팔 리플레이, 로컬 바탕 기록 인형 판).first_divergence`(상태 = 팀 자원·유닛·건물·코어 hp·탄약·개체 집합·store 중 처음 다른 라운드). 반사실 바탕 = 같은 seed·자리·상대 인형(react, `PUPPET_REACT_FROM = r_div - 1`, 코드 `r > REACT_FROM`이므로 반응은 라운드 r_div부터)으로 `ship3d` 폴더를 다시 둔 판. r_fire = `fires/*.json`의 첫 켜짐 라운드. '첫 갈림 수' = 라운드 r_div에서 우리 팀 유닛 중 수 묶음이 다른 유닛(바탕 | 팔). `react_vs_record` = react 판이 기록 판과 처음 갈리는 라운드(상대 인형의 반응이 처음 효과를 낸 때, 없으면 None).")
P("")
rows = []
for arm in arms:
    for d in sorted(cnt[arm], key=lambda d: (ORDER.index(op(d["team"])), MAPS.index(d["map"]))):
        x = d["diffs"][0] if d["diffs"] else None
        rows.append([arm, op(d["team"]), d["map"], d["seat"], d["r_fire"], d["r_div"], d["r_div"] - d["r_fire"],
                     ("%s(%s) %s | %s" % (x["unit_id"] % 100000, "@%s" % x["born"][0], acts_s(x["base_cf"]), acts_s(x["arm"]))) if x else "-",
                     len(d["diffs"]), kind_of(d), sum(1 for t in d["fires"] if t[0] < d["r_div"]), d.get("react_vs_record_first_diff")])
tab(["팔", "상대", "맵", "자리", "r_fire", "r_div", "r_div−r_fire", "첫 갈림 수: 유닛(태어난 라운드) 바탕 ∣ 팔", "갈린 유닛 수", "종류(3.2 (라) 기계 맞대기)", "r_div 전 켜짐 수", "react_vs_record"], rows)
P("종류의 기계 규칙: hold = 팔의 수가 켜짐 H를 고침(`heal`), 또는 H의 가로세로 이웃으로 걷기이면 match. ring = 팔의 첫 수가 켜짐 광석 체비쇼프 2 안의 장벽 짓기이거나 그 안으로 걷는 걸음이면 match(걷기가 광석에서 3 넘게 떨어진 칸이면 'move only'). risk = 팔에만 있는 컨베이어·스플리터 짓기이면 match. 갈린 유닛이 둘 이상이면 첫 유닛(id 순)을 적었다. '종류' 칸은 우리 팀의 라운드 r_div 수만 본다(상대 인형은 r_div 전에는 기록 그대로).")
P("")
for arm in arms:
    L = cnt[arm]
    kc = collections.Counter(kind_of(d).split(" (")[0].split(":")[0] for d in L)
    dr = [d["r_div"] - d["r_fire"] for d in L]
    P("- %s: 판 %d, r_div−r_fire 최소 %d, 중앙 %s, 최대 %d, r_div < r_fire인 판 %d, 같은 라운드(0) %d, 종류 %s" % (arm, len(L), min(dr), sorted(dr)[len(dr) // 2], max(dr), sum(1 for v in dr if v < 0), sum(1 for v in dr if v == 0), dict(kc)))
P("")
sd = SD
P("**store만 다른 9판**(수 묶음은 같고 라운드 r_div에서 우리 코어 store 슬롯만 다름, 상대 store는 같음; 슬롯 12·13은 빌더가 쓰는 보고 칸 — 확인: `storediff.json`, 값의 뜻은 풀지 않았다):")
P("")
tab(["판", "r_fire", "r_div", "다른 슬롯", "팔 값", "바탕 값"], [[gl(CF[g]), CF[g]["r_fire"], v["r_div"], v["slots_differ"], [hex(v["store_arm"][i]) for i in v["slots_differ"]], [hex(v["store_cf"][i]) for i in v["slots_differ"]]] for g, v in sd.items()])
# ---------------- B hold
P("## 3. B. 잘못 켜짐 점검 (3.1 (마)), 팔 로컬 재현판 기준")
P("")
P("### 3.1 hold (C1)")
P("")
P("정의(전부 서버와 같은 로컬 재현 리플레이 + 봇 자신의 로그 `V3LOG`, 진단용 `_log` 폴더: main.py에 `debug.log` 켬 한 줄만 다름, 행동은 같음을 105판에서 확인):")
P("- 켜짐 한 번(take) = fires의 `heal` 줄(= 봇 로그 `ld hold take`와 같은 라운드·유닛, %s). `keep` 줄 %d개는 따로(아래)." % ("로그 take 수와 켜짐 수가 모든 hold 판에서 같음" if all(M[g]["n_log_takes"] == sum(1 for f in M[g]["b"]["takes"]) for g in M if M[g]["arm"] == "hold") else "로그 take 수가 다른 판 있음: 확인 필요", sum(len(M[g]["b"]["keeps"]) for g in M if M[g]["arm"] == "hold")))
P("- ① 그 라운드 H 곁(체비쇼프 1, H 자신 제외)에 적 가시가 있음: 라운드 r0−1 끝 또는 r0 끝 상태의 적 가시(참 값). '아는'(근사) = 우리 유닛(빌더 r² 20, 코어 r² 36)의 시야에 그 가시가 산 채 들어온 적이 r0 끝까지 있음(코어 보고·빌더 기억 공유는 모형에 없음).")
P("- ② 가시 둘 이상: ①의 집합 크기 2 이상(참 값, 아는 값 따로).")
P("- ③ 서는 칸 = H의 가로세로 이웃 중 걸을 수 있고 모든 적 가시의 체비쇼프 1 밖(참 값). m_walk = r0−1 끝 위치에서 서는 칸까지 4방향 걸음 최단(막힘: 벽·void·건물(컨베이어·스플리터 제외)·코어). 마감 = r0 + m + 2(m은 봇 로그 값). 판정: 마감 안에 그 빌더가 H를 고쳤으면 yes; 그동안 H hp가 최대−4(=26)를 넘었으면 '고칠 일 없음'; 마감 전에 에피소드가 끝났으면 n/a; 아니면 no. 고친 라운드의 위치가 H의 직교 이웃이고 가시와 체비쇼프 ≥ 2인지도 본다.")
P("- ④ 가시가 사라지거나 H가 사라진 라운드 rc(참 값) 뒤 5라운드(rc+1..rc+5) 동안 그 빌더가 같은 칸에서 아무 수도 안 하고 봇 로그의 해제(`ld release`)도 rc+5까지 없음.")
P("- 끝(에피소드) = 첫 번째로 오는 것: 봇 로그 해제(이유 문구 그대로), H 사라짐, 가시 사라짐(H 곁에 적 가시 0), 빌더 죽음. 가시 사라진 방식 = 그 라운드 이벤트에서 hp 감소와 공격 출처(builder_attack/fire_turret).")
P("- 줄 이어짐(R3 (나)) = H 하베스터에서 출발해 인접(4방향) 컨베이어·스플리터를 따라(컨베이어: 앞칸으로, 앞을 보는 입력 거부; 스플리터: 뒤에서만 받고 앞+옆 둘로) 우리 코어 칸에 닿는 물리적 경로가 그 라운드 끝 상태에 있음. 봇 `world_home`의 '막힘/흐름' 정의가 아니라 리플레이 상태에서 직접 센 것이다. 끊어져 있던 줄(짓는 중)과 끊긴 줄을 나누려고 '켜졌을 때 이어짐'과 '처음 끊긴 라운드'를 같이 적는다.")
P("")
Tk = [(g, e) for g in M if M[g]["arm"] == "hold" for e in M[g]["b"]["takes"]]
n = len(Tk)
c1 = sum(1 for g, e in Tk if not e["chk1_spike_adjacent"]); c1k = sum(1 for g, e in Tk if not e["chk1_known_approx"])
c2 = sum(1 for g, e in Tk if e["chk2_two_or_more_true"]); c2k = sum(1 for g, e in Tk if e["chk2_two_or_more_known"])
c3 = collections.Counter(e["chk3_heal_in_time"].split(" (")[0] for g, e in Tk)
c3s = sum(1 for g, e in Tk if e.get("chk3_stand_cheb_ge2") is False)
c4 = sum(1 for g, e in Tk if e["chk4_misfire"])
P("켜짐 %d번(판 %d개). ① 실패(참 값으로 곁 가시 없음) %d, 아는 값으로 없음 %d. ② 가시 둘 이상(참) %d, 아는 값 %d. ③ %s, 고친 칸이 가시와 체비쇼프 1 이내 %d. ④ 실패 %d." % (n, len({g for g, e in Tk}), c1, c1k, c2, c2k, dict(c3), c3s, c4))
P("")
rows = []
for g, e in sorted(Tk, key=lambda t: (ORDER.index(op(M[t[0]]["team"])), MAPS.index(M[t[0]]["map"]), t[1]["r"])):
    d = M[g]
    rows.append([op(d["team"]), d["map"], e["r"], e["unit"], tuple(e["H"]), "%d/%d/%d" % (e["spikes_true_prev"], e["spikes_true_now"], e["spikes_known_approx"]),
                 e["m_walk"], (e["log_take"] or {}).get("m"), e["chk3_heal_in_time"].split(" (")[0], e["first_heal_round"], e["end"][0], e["end"][1], e["rounds_held"],
                 "예" if e["chk4_misfire"] else "-", "%s/%s" % (e["chain_connected_rounds"], e["chain_rounds"]), e["chain_connected_at_take"], e["chain_first_disconnected"], e["heals_on_H"]])
tab(["상대", "맵", "r0", "빌더", "H", "곁 가시 참 전/후/아는", "m_walk", "m_bot", "③", "첫 고침", "끝", "끝 라운드", "붙든 라운드", "④", "줄 이어진/본 라운드", "켜질 때 이어짐", "처음 끊김", "H 고침 수(=Ti)"], rows)
P("**끝난 꼴**(켜짐 %d번 기준; 봇 로그 해제와 참 값의 첫 번째):" % n)
ec = collections.Counter(e["end"][0] for g, e in Tk)
P("")
tab(["끝", "수"], sorted(ec.items(), key=lambda t: -t[1]))
fi = [(g, e) for g, e in Tk if e["first_take_of_H_scene"]]
P("H 장면(같은 H에서 앞 켜짐 후 40라운드 넘게 새로 켜진 첫 켜짐) %d개 기준 가시가 사라진 방식과 줄 이어짐(R3 (나)):" % len(fi))
P("")
sf = collections.Counter()
for g, e in fi:
    for k, (rr, why) in e["spike_fates"].items():
        sf[why.split(";")[0] + (": " + why.split("; ")[1].split(" by")[0] if "; " in why else "")] += 1
tab(["가시 운명(곁 가시 각각)", "수"], sorted(sf.items(), key=lambda t: -t[1]))
cc = collections.Counter()
for g, e in fi:
    if e["chain_rounds"] == 0:
        cc["본 라운드 0"] += 1
    elif e["chain_connected_rounds"] == e["chain_rounds"]:
        cc["내내 이어짐"] += 1
    elif e["chain_connected_at_take"]:
        cc["켜질 때 이어졌다가 끊김"] += 1
    else:
        cc["켜질 때 이미 끊김(또는 짓는 중)"] += 1
tab(["줄(첫 켜짐 %d개)" % len(fi), "수"], sorted(cc.items(), key=lambda t: -t[1]))
P("`keep` 줄(%d개)은 '다른 알림이 오는데 내가 H를 쥐고 있어 놓지 않음'이다. 줄 칸 = 알림 칸(H가 아님)이고 H = 그 빌더의 앞 켜짐 H로 풀었다. H 상태:" % sum(len(M[g]["b"]["keeps"]) for g in M if M[g]["arm"] == "hold"))
P("")
tab(["판", "r", "빌더", "알림 칸", "H", "H 살아 있음", "H 곁 참 가시 수"], [[gl(M[g]), k["r"], k["unit"], k["alert_tile"], k.get("H"), k.get("H_alive"), k.get("spikes_adjacent_true")] for g in M if M[g]["arm"] == "hold" for k in M[g]["b"]["keeps"]])
# ---------------- ring
P("### 3.2 ring (B1)")
P("")
P("정의: ① = 켜진 광석이 (a) 그 판에서 봇 로그의 첫 티타늄 광석 `plan`의 광석(팀 전체에서 시간순 첫, 리플레이 환경 2)인가, (b) 그 빌더 자신의 첫 티타늄 plan 광석인가(`ring_first`는 빌더마다 읽는다: `dec_claim.py` ring_step), (c) 우리가 처음 지은 티타늄 하베스터 칸인가. 다시 켜짐은 그 광석에 앞서 선 우리 하베스터의 삶(태어남·죽음·원인)을 적는다. ② = 켜진 라운드 r0−1/r0 끝 상태의 광석 곁(체비쇼프 1) 적 가시 수(참 값; 아는 근사 따로). ③ = 켜진 plan의 장벽 일(`jobs`의 'b') k개 가운데 r0..r0+60에 우리 팀이 실제로 놓은 장벽 수(표에 적음). 판정: 창 끝(r0+60)에 계획 칸 가운데 **아무 건물도 없는 칸**이 남고(우리 컨베이어나 적 건물이 선 칸은 '덮임/막힘'으로 보고 남은 칸으로 세지 않음) 빌더가 창 안에 살아 있고 hp 감소가 없고 판이 안 끝났으면 실패. 장벽 수만 센 엄격판(`chk3_barriers_all_built_by_us`)도 JSON에 있다. ④ = 창 안 어느 라운드에서 그 빌더가 있는 연결 영역이 12칸 미만이고 코어 둘레(체비쇼프 2~3) 어디에도 걸어 못 닿는 라운드가 3개 이상. R3 (다) = 켜진 뒤 적 빌더/적 가시가 광석에서 체비쇼프 2·1 안에 처음 든 라운드와 그때 빈 고리 칸.")
P("")
Rf = [(g, e) for g in M if M[g]["arm"] == "ring" for e in M[g]["b"]["fires"]]
P("켜짐 %d번(판 %d개). ① (a)=아님 %d, (b)=아님 %d, (c)=아님 %d, 다시 켜짐 %d. ② 곁 가시 있음(참) %d. ③ 실패 %d(+ 빌더 잃음·공격으로 면제 %d; 장벽만 센 엄격판으로 모자란 켜짐 %d). ④ 갇힘 %d." % (
    len(Rf), len({g for g, e in Rf}), sum(1 for g, e in Rf if not e["chk1_is_first_titanium_plan_ore"]), sum(1 for g, e in Rf if not e["chk1_is_first_titanium_plan_of_this_builder"]),
    sum(1 for g, e in Rf if not e["chk1_is_first_titanium_harvester_tile"]), sum(1 for g, e in Rf if e["refire"]),
    sum(1 for g, e in Rf if max(e["chk2_enemy_spike_adjacent_true"]) > 0), sum(1 for g, e in Rf if e["chk3_misfire"]),
    sum(1 for g, e in Rf if e["chk3_exempt_builder_lost_or_attacked"] and e["chk3_planned_tiles_still_free_at_window_end"]), sum(1 for g, e in Rf if e["chk3_barriers_all_built_by_us"] is False), sum(1 for g, e in Rf if e["chk4_trapped"])))
P("")
rows = []
for g, e in sorted(Rf, key=lambda t: (MAPS.index(M[t[0]]["map"]), ORDER.index(op(M[t[0]]["team"])), t[1]["r"])):
    d = M[g]
    life = e["harvester_life_on_O"]
    rows.append([op(d["team"]), d["map"], d["seat"], e["r"], tuple(e["ore"]), "예" if e["chk1_is_first_titanium_plan_ore"] else "아니오", "예" if e["chk1_is_first_titanium_plan_of_this_builder"] else "아니오",
                 "예" if e["chk1_is_first_titanium_harvester_tile"] else "아니오", "다시" if e["refire"] else "-", ";".join("%s→%s(%s)" % (b, dd, (c or "-")[:30]) for (b, dd, i, c) in life)[:90],
                 "/".join(str(x) for x in e["chk2_enemy_spike_adjacent_true"]) + "/" + str(e["chk2_known_approx"]), "%d/%d" % (e["k_built_in_60"], e["k_planned"]), e["ring_complete_round"],
                 "실패" if e["chk3_misfire"] else ("면제" if e["chk3_exempt_builder_lost_or_attacked"] and e["chk3_planned_tiles_still_free_at_window_end"] else "-"),
                 json.dumps(e["unbuilt_tiles_occupant_at_window_end"]) if e["unbuilt_tiles_occupant_at_window_end"] else "-",
                 "예" if e["chk4_trapped"] else "-", e["chk4_min_region_size_cap60"],
                 "%s/%s" % (e["r3_first_enemy_near"]["builder_cheb2"], e["r3_first_enemy_near"]["builder_cheb1"]), "%s/%s" % (e["r3_first_enemy_near"]["spike_cheb2"], e["r3_first_enemy_near"]["spike_cheb1"]),
                 len(e["ring_barriers_lost"])])
tab(["상대", "맵", "자리", "r0", "광석", "①a 팀 첫 plan", "①b 빌더 첫 plan", "①c 첫 하베스터 칸", "다시", "그 광석 하베스터(태어남→죽음(원인))", "②곁 가시 참 전/후/아는", "장벽 놓음/계획 k(60라운드)", "고리 완성 라운드", "③", "장벽을 못 놓은 칸의 주인(창 끝; null=빈 칸)", "④", "최소 영역", "R3다 적 빌더 체2/체1 첫 라운드", "적 가시 체2/체1", "잃은 고리 장벽"], rows)
# ---------------- risk
P("### 3.3 risk (A2)")
P("")
P("정의: ①②③은 봇 자신의 이벤트(`risk detour ore=.. len a -> b reach h -> h2 lim L`, 진단 복사본이 `lim`을 더 찍음)에서 읽는다: ① bfs 길의 사거리 칸 수 h > 0(봇이 아는 가시 기준), ② h2 < h(우회가 더 적음), ③ b ≤ lim. 이 셋은 코드가 켜짐의 조건으로 거는 것이라(`dec_claim.py:932-943`) 켜졌으면 모두 참이다. 따로 독립으로 센 값: 켜진 plan의 컨베이어 칸(우회 길) 가운데 plan 라운드 r−1/r 끝 상태의 적 가시 체비쇼프 1 안인 칸 수(참 값). 반사실 바탕이 같은 라운드에 같은 광석을 계획하면(r_fire < r_div일 때 같은 상태) 바탕의 bfs 길 칸 수와 그 가운데 참 사거리 칸 수를 4절 D에서 맞댄다.")
P("")
Rk = [(g, e) for g in M if M[g]["arm"] == "risk" for e in M[g]["b"]["fires"]]
nolog = sum(1 for g, e in Rk if e["log"] is None)
P("켜짐 %d번(판 %d개; 봇 로그 detour 수 = 켜짐 수: %s). ① 실패 %d, ② 실패 %d, ③ 실패 %d, 로그와 못 맞춘 켜짐 %d. 독립 셈: 우회 길의 칸 중 참 사거리에 든 칸이 있는 켜짐 %d(전체 %d), plan 줄을 못 찾음 %d." % (
    len(Rk), len({g for g, e in Rk}), "같음" if all(M[g]["n_log_detours"] == M[g]["n_fires"] for g in M if M[g]["arm"] == "risk") else "다른 판 있음", sum(1 for g, e in Rk if e["log"] and not e["chk1_bfs_through_known_range"]),
    sum(1 for g, e in Rk if e["log"] and not e["chk2_detour_reach_not_fewer"] is False), sum(1 for g, e in Rk if e["log"] and e["chk3_detour_longer_than_lim"]), nolog,
    sum(1 for g, e in Rk if (e["line_arm"].get("plan_tiles_in_true_spike_reach") or 0) > 0), len(Rk), sum(1 for g, e in Rk if e["line_arm"].get("plan") is None)))
P("")
rows = []
for g, e in sorted(Rk, key=lambda t: (ORDER.index(op(M[t[0]]["team"])), MAPS.index(M[t[0]]["map"]), t[1]["r"])):
    d = M[g]; l = e["log"] or {}
    rows.append([op(d["team"]), d["map"], e["r"], tuple(e["ore"]), l.get("len_bfs"), l.get("len_detour"), l.get("reach_bfs"), l.get("reach_detour"), l.get("lim"),
                 e["line_arm"].get("n_plan_tiles"), e["line_arm"].get("plan_tiles_in_true_spike_reach"), e["line_arm"].get("n_placed")])
tab(["상대", "맵", "r0", "광석", "len bfs", "len 우회", "사거리 bfs", "사거리 우회", "lim", "plan 칸 수", "그중 참 사거리 칸", "실제 놓은 칸"], rows)
n_games_risk = len({g for g, e in Rk})
P("켜진 판 수 21 대 6.1의 95% 점 17: 위 표가 켜짐마다 ①②③을 본 결과다. 잘못 켜짐(조건 불성립) = ① 0, ② 0, ③ 0.")
P("")
# ---------------- C
P("## 4. C. 켜짐 빠짐 훑기 (13 R2), 팔 105판")
P("")
P("정의: 장면은 각 팔 자신의 스위치의 것만. '아는' = 위 3.1의 근사(우리 유닛 시야에 든 적 있고 산 가시). 이 훑기는 스위치가 실제로 켜지는 조건(빌더 한정 기억, 바쁜 빌더 `b.ld`, 해제 뒤 4라운드 대기 `ld_hold_bad`, 값 규칙, ring의 all-or-none·고리 끊김 검사, risk의 `lim` 안 더 적은 우회 존재)을 모두 모형으로 만들지 않았다. 그래서 '빠짐 장면' 수는 **상한**이다(조건을 모형이 덜 걸러서). 확인할 후보 목록이지 켜짐 빠짐 확정이 아니다.")
P("")
P("### 4.1 hold")
P("")
P("장면 라운드 r = 우리 하베스터 H가 있고, 곁(체비쇼프 1)에 '아는' 가시가 **정확히 하나**(r−1 또는 r 끝에 산 것)이고, 우리 빌더 하나가 서는 칸(가시 사거리 밖 직교 이웃)에 `hold_in_time`(봇 코드 산술 그대로, n_e = 1, H hp = r−1 끝 hp, 최대 30)으로 닿을 수 있음. 에피소드 = 같은 H의 이어진 장면 라운드(끊김 1라운드까지 허용). '덮임' = r−1 끝에 우리 다른 빌더가 서는 칸에 서 있음(봇은 이때 새로 안 든다: `_friends_on`). 켜짐이 끝난 뒤(봇 로그 take~release/빌더 죽음) 라운드는 '쥐고 있음'으로 세고 빠짐 라운드에서 뺀다. 빠짐 라운드 = 장면이고 쥐고 있지 않고 r..r+2에 그 H의 켜짐이 없는 라운드.")
P("")
rows = []
tot = collections.Counter()
for a in ORDER:
    L = [s for s in SC if s["arm"] == "hold" and op(s["team"]) == a]
    v = dict(games=len(L), ep=sum(s["n_episodes"] for s in L), sr=sum(s["scene_rounds"] for s in L), take=sum(s["n_takes"] for s in L),
             miss=sum(s["n_episodes_missed_entirely"] for s in L), missu=sum(s["n_episodes_missed_entirely_uncovered"] for s in L),
             mr=sum(s["missed_rounds"] for s in L), mru=sum(s["missed_rounds_uncovered"] for s in L), gm=sum(1 for s in L if s["n_episodes_missed_entirely"]), outside=sum(len(s["takes_outside_scene"]) for s in L))
    for k, x in v.items():
        tot[k] += x
    rows.append([a, v["games"], v["ep"], v["sr"], v["take"], v["miss"], v["missu"], v["gm"], v["mr"], v["mru"], v["outside"]])
rows.append(["합", tot["games"], tot["ep"], tot["sr"], tot["take"], tot["miss"], tot["missu"], tot["gm"], tot["mr"], tot["mru"], tot["outside"]])
tab(["상대", "판", "장면 에피소드", "장면 라운드", "켜짐(take)", "켜짐 없이 끝난 에피소드", "그중 덮이지 않은 라운드가 있는 것", "그런 에피소드가 있는 판", "빠짐 라운드", "그중 덮이지 않음", "장면 밖 켜짐"], rows)
P("켜짐 없이 끝난 에피소드 목록(덮이지 않은 라운드가 하나라도 있는 것):")
P("")
rows = []
for s in SC:
    if s["arm"] == "hold":
        for e in s["episodes"]:
            if e["episode_missed_entirely"] and e["uncovered_rounds"] > 0:
                rows.append([op(s["team"]), s["map"], tuple(e["H"]), e["r_start"], e["r_end"], e["rounds"], e["uncovered_rounds"]])
tab(["상대", "맵", "H", "시작", "끝", "장면 라운드", "덮이지 않은 라운드"], rows)
P("### 4.2 ring")
P("")
P("방법: 진단 복사본 `ship3d_ring_log`(행동 같음: 35판 모두 `fidelity null`)가 `ring_step`의 일찍 나가는 자리마다 이유를 `V3LOG`에 찍는다(`ringdiag`; 봇 규칙 그대로). 한 판의 티타늄 광석 plan(어느 빌더든, 리플레이 환경 2)마다 이유를 센다: fire(그 plan에 장벽 일이 있음), not-first(그 빌더의 `ring_first`가 다른 광석), late(광석 곁에 이미 적 가시 사거리), skip(고리 k = 0: 전부 덮기·서는 칸·고리 끊김·가격 규칙 중 하나에 걸림; 어느 것인지는 같은 줄에 안 나눠 찍힘), silent(`ring_done`, 경제 모드, 스위치 꺼짐 등 조용히 나감). **평가된 장면** = 이유가 fire·skip·late 중 하나이고(ring_step이 그 광석에 대해 끝까지 평가함) plan 때 그 광석 8칸 가운데 빈 고리 칸(환경 빈 칸, 건물 없음, 우리 코어 둘레 12칸 아님, 이 plan의 컨베이어 칸 아님)이 하나 이상. **빠짐 후보** = 평가된 장면인데 fire가 아님.")
P("")
rows = []
agg = collections.defaultdict(lambda: [0, 0, 0, 0])
for s in sorted([s for s in SC if s["arm"] == "ring"], key=lambda s: (MAPS.index(s["map"]), ORDER.index(op(s["team"])))):
    rs = s["reasons"]
    rows.append([op(s["team"]), s["map"], len(s["ti_plans"]), rs["fire"], rs["not-first"], rs["late"], rs["skip"], rs["silent"], s["n_eval_scene"], s["n_eval_scene_missed"],
                 "; ".join("r%d %s free%d (%s)" % (p["r"], tuple(p["ore"]), p["free_ring_tiles"], (p["detail"] or "")[-40:]) for p in s["evaluated_scene"] if p["reason"] != "fire")[:200]])
    a = agg[op(s["team"])]
    a[0] += 1 if s["n_eval_scene"] else 0
    a[1] += s["n_eval_scene"]; a[2] += s["n_eval_scene"] - s["n_eval_scene_missed"]; a[3] += s["n_eval_scene_missed"]
tab(["상대", "맵", "Ti plan 수", "fire", "not-first", "late", "skip", "silent", "평가된 장면", "빠짐 후보", "빠짐 후보 목록(r 광석 빈 고리 칸 이유)"], rows)
tab(["상대", "평가된 장면이 있는 판", "평가된 장면 수", "그중 켜짐", "빠짐 후보"], [[a, agg[a][0], agg[a][1], agg[a][2], agg[a][3]] for a in ORDER] + [["합", sum(v[0] for v in agg.values()), sum(v[1] for v in agg.values()), sum(v[2] for v in agg.values()), sum(v[3] for v in agg.values())]])
P("### 4.3 risk")
P("")
P("장면 = 그 판의 봇 로그 `plan`(컨베이어 일이 있는 것) 가운데 (가) 같은 라운드·빌더·광석의 detour 켜짐이 있거나 (나) 최종 길의 컨베이어 칸 가운데 '아는' 가시의 체비쇼프 1 안인 칸이 있는 것. 빠짐 후보 = 장면인데 detour가 없는 plan. bfs 길이 사거리를 지나도 `lim` 안의 더 적은 우회가 없으면 정상적으로 안 켜지므로 후보 수는 상한이다(우회 존재 여부는 재지 않았다: 봇의 `chain_risk`를 오프라인으로 돌리지 않음).")
P("")
rows = []
tt = collections.Counter()
for a in ORDER:
    L = [s for s in SC if s["arm"] == "risk" and op(s["team"]) == a]
    v = [len(L), sum(s["n_plans"] for s in L), sum(s["n_scene_plans"] for s in L), sum(s["n_scene_fired"] for s in L), sum(s["n_scene_missed"] for s in L), sum(1 for s in L if s["n_scene_missed"]), sum(s["n_fires"] for s in L)]
    rows.append([a] + v)
    for i, x in enumerate(v):
        tt[i] += x
rows.append(["합"] + [tt[i] for i in range(7)])
tab(["상대", "판", "plan 수", "장면 plan", "그중 켜짐", "빠짐 후보", "빠짐 후보가 있는 판", "켜짐(fires) 수"], rows)
# ---------------- D
P("## 5. D. 국소 장면 (6.3), 반사실 바탕과 맞댐")
P("")
P("반사실 바탕 판의 상대는 r_div 뒤 인형(react)이다. 14절에 따라 승패·모은 티타늄에는 쓰지 않는다. 아래 Ti 값은 6.3 비용 칸(ring r100 차이)이 요구해서 적었을 뿐이다.")
P("")
P("### 5.1 hold: s, r = max(s+9, r_fire)+4에서 H가 팔/바탕에서 살아 있나")
P("")
P("s = r0 곁에 있던 가시 중 가장 일찍 태어난 가시의 라운드. H 살아 있음 = 그 칸에 우리 하베스터가 r 끝 상태에 있음(타일 기준). 바탕에서 r이 판 끝을 넘으면 판 끝 라운드를 썼다('바탕 판 끝' 칸). Ti = 켜진 때부터 팔의 끝 라운드까지 우리 빌더가 그 H를 고친 횟수(치유 1회 1 Ti, R-HEAL-01; 근거: `rules/register.jsonl` 아닌 규칙 문서 doc:1028). 붙든 라운드 = 팔 끝 라운드 − r0. '첫 켜짐' = 같은 H에서 앞 켜짐 40라운드 안이 아닌 켜짐.")
P("")
rows = []
for g, d in sorted(M.items(), key=lambda t: (ORDER.index(op(t[1]["team"])), MAPS.index(t[1]["map"]))):
    if d["arm"] != "hold" or not d["d"]:
        continue
    for r in d["d"]:
        rows.append([op(d["team"]), d["map"], r["r_fire"], r["unit"], tuple(r["H"]), r["s"], r["r_eval"], "예" if r["first_take_of_H_scene"] else "-", "예" if r["r_fire_before_r_div"] else "아니오",
                     "%s hp%s" % ("산" if r["arm_H_alive"] else "없음", r["arm_H_hp"]), "%s hp%s%s" % ("산" if r["cf_H_alive"] else "없음", r["cf_H_hp"], " (판끝 %d)" % r["cf_eval_round_used"] if r["cf_eval_round_used"] != r["r_eval"] else ""),
                     "%d/%d" % (r["arm_spikes_adjacent"], r["cf_spikes_adjacent"]), r["arm_H_first_gone"], r["cf_H_first_gone"], r["arm_heals_on_H_to_arm_end"], r["cf_heals_on_H_to_arm_end"], r["arm_rounds_held"], r["arm_end"], "예" if r["differs"] else "-"])
tab(["상대", "맵", "r_fire", "빌더", "H", "s", "r", "첫 켜짐", "r_fire<r_div", "팔 H(r)", "바탕 H(r)", "곁 가시 팔/바탕(r)", "팔 H 처음 사라짐", "바탕 H 처음 사라짐", "팔 Ti(고침)", "바탕 고침", "붙든 라운드", "끝", "다름"], rows)
P("### 5.2 ring")
P("")
P("바탕이 그 H를 잃은 첫 라운드(그 광석 칸의 우리 하베스터가 제거된 첫 라운드)와 팔의 H가 그때 살아 있나, 두 판에서 H 곁(체비쇼프 1)에 적 가시가 선 적 있나(태어난 라운드), r100의 Ti(저장 `titanium`)와 모은 Ti(`titanium_collected`) 차이(팔 − 바탕). 바탕 반사실은 r_div 뒤 인형이라 B1의 이 장면은 '약함'(14절).")
P("")
rows = []
for g, d in sorted(M.items(), key=lambda t: (MAPS.index(t[1]["map"]), ORDER.index(op(t[1]["team"])))):
    if d["arm"] != "ring" or not d["d"]:
        continue
    r = d["d"]
    rows.append([op(d["team"]), d["map"], d["seat"], tuple(r["ore"]), r["r_div"], "%s (%s)" % (r["arm_first_loss_round"], (r["arm_first_loss_cause"] or "-")[:28]), "%s (%s)" % (r["cf_first_loss_round"], (r["cf_first_loss_cause"] or "-")[:28]),
                 r.get("arm_H_alive_at_cf_loss", "-"), "%s/%s" % (r["arm_enemy_spike_births_cheb1"][:2], r["cf_enemy_spike_births_cheb1"][:2]),
                 "%d/%d" % (r["arm_Ti_r100"], r["cf_Ti_r100"]), r["Ti_r100_arm_minus_cf"], r["arm_Ti_collected_r100"] - r["cf_Ti_collected_r100"], "예" if r["differs"] else "-"])
tab(["상대", "맵", "자리", "광석", "r_div", "팔 H 첫 손실 라운드(원인)", "바탕 H 첫 손실 라운드(원인)", "바탕 손실 때 팔 H 삶", "곁 가시 태어남 팔/바탕", "Ti r100 팔/바탕", "Ti 차", "모은 Ti 차", "다름"], rows)
P("### 5.3 risk")
P("")
P("그 광석의 줄 = 봇 로그 plan 이벤트의 컨베이어 일 칸(길). 놓은 칸 중 놓은 때부터 마지막 놓음 + 8라운드 안에 제거된 것의 원인을 그 라운드 이벤트로 가른다(가시 발사 대상 칸이 같으면 'spike'). 첫 이어짐 = 그 광석의 하베스터가 우리 코어까지 이어진 물리 경로가 처음 생긴 라운드(max(plan, 마지막 놓음) 이상; 하베스터가 없으면 None) — 첫 배달 라운드의 대리량이다(배달은 이어진 뒤 길이만큼 더 걸린다). 바탕의 plan은 `ship3d_log` 반사실 로그판에서 읽었다. 'r_fire<r_div'가 예인 줄만 같은 상태에서 계획한 짝이다(아니오는 바탕 판이 이미 달라져 참고용).")
P("")
rows = []
for g, d in sorted(M.items(), key=lambda t: (ORDER.index(op(t[1]["team"])), MAPS.index(t[1]["map"]))):
    if d["arm"] != "risk" or not d["d"]:
        continue
    for r in d["d"]:
        a, c = r["arm"], r["cf"]
        rows.append([op(d["team"]), d["map"], r["r_fire"], tuple(r["ore"]), "예" if r["r_fire_before_r_div"] else "아니오", a.get("n_plan_tiles"), c.get("n_plan_tiles"), r["detour_added_tiles"],
                     a.get("plan_tiles_in_true_spike_reach"), c.get("plan_tiles_in_true_spike_reach"), "%s/%s" % (a.get("n_placed"), c.get("n_placed")), "%s/%s" % (a.get("killed_by_spike"), c.get("killed_by_spike")),
                     "%s/%s" % (a.get("first_connected"), c.get("first_connected")), "예" if r["differs"] else "-"])
tab(["상대", "맵", "r_fire", "광석", "r_fire<r_div", "줄 칸 팔", "줄 칸 바탕", "우회가 늘린 칸", "참 사거리 칸 팔", "참 사거리 칸 바탕", "놓은 칸 팔/바탕", "가시에 죽은 컨베이어 팔/바탕", "첫 이어짐 팔/바탕", "다름"], rows)
# ---------------- E
P("## 6. E. 그림")
P("")
P("`frames/*.png`: 위 = 팔 서버 판(로컬 재현), 아래 = 반사실 바탕. 라운드 r_div, r_div+5, r_div+15(판이 짧으면 끝 라운드로 줄임). 그림을 뽑은 기준: D의 '다름' 열이 예인 판(hold는 '첫 켜짐' 줄만). %d장. 렌더는 `tools/replay/render.py`(자체 따로 둔 판 거름 적용, 복사하지 않고 이름 붙인 심볼릭 링크로 읽음)." % len(FR))
P("")
tab(["그림", "팔", "상대", "맵", "자리", "r_div", "팔 라운드", "바탕 라운드"], [[f["png"], f["arm"], op(f["team"]), f["map"], f["seat"], f["r_div"], f["arm_rounds"], f["cf_rounds"]] for f in FR])
P("## 7. 이상한 점과 모르는 점 (확인된 사실과 모형의 한계, 읽는 법은 메인 세션)")
P("")
P("1. **우리 첫 갈림이 store 쓰기뿐인 판이 9개**(2절 표). 상대 store는 같고 우리 슬롯 12 또는 13만 다르다. 수 묶음(`build_script`)에는 store가 없어 '첫 갈림 수'가 비었다. r_div는 그 라운드(켜짐 뒤 0~6라운드)이다.")
P("2. **r_div − r_fire가 큰 판**: risk Pantheon fano(18 → 85), ring Erebus senja(17 → 34), risk Erebus hallands(71 → 87), 그 밖 8–12라운드 몇 개. 첫 켜짐 뒤 한참 동안 상태가 바탕과 같았다는 뜻이다(R5 '켜짐, 수 안 바뀜' 후보: r_div 전 켜짐 수 열).")
P("3. **hold 켜짐 43번 가운데 `released:hold covered` 10번**: 같은 H를 다른 빌더가 이미 쥐고 있어 1라운드 만에 놓음. 그래서 H 장면(같은 H에서 40라운드 안의 앞 켜짐이 없는 첫 켜짐) 29개와 켜짐 43번이 다르다. D 표의 '첫 켜짐' 열로 거를 수 있다.")
P("4. **빌더가 서는 칸으로 가지 못한 켜짐**(③ no 9번): 봇 로그에 `go arrived at (9,4) cheb=7` 같은 줄이 있고 그 뒤 18라운드 동안 같은 칸에서 수가 없는 판이 있다(Torsko fano r48 빌더 b0@1: take 뒤 한 걸음 걷고 (9,4)에서 서는 칸에 닿지 못한 채 멈춤, 봇 로그 take 뒤 해제 없음). ④ 실패는 이 한 켜짐뿐이다. 이유는 파고들지 않았다(로그 줄만 확인).")
P("5. **hold의 줄 이어짐(R3 (나))**: 정의는 3.1. 첫 켜짐 29개 가운데 켜질 때 이미 안 이어졌거나 짓는 중 19, 이어졌다가 끊김 7, 내내 이어짐 3. '켜질 때 안 이어짐'에는 하베스터가 먼저 서고 줄은 나중에 놓이는 순서(claim_first 등)로 짓는 중인 줄이 들어 있다(구분하지 않음).")
P("6. **ring ①**: 5번 켜짐이 팀의 첫 티타늄 plan 광석도, 첫 티타늄 하베스터 칸도 아니다(모두 senja 광석 (23,1)): 이 판들의 첫 티타늄 plan은 (22,1)(r2). `ring_first`는 빌더마다 '그 빌더가 처음 plan할 때 판(board)의 첫 티타늄 광석'으로 읽고 판의 순서는 코어가 정한다(`dec_claim.py` ring_step, `core_unit.write_all`). 오프라인으로 board를 못 맞춰서 이 켜짐이 잘못 켜짐인지는 판단하지 않았다. 다시 켜짐 5번은 Torsko dovre 4번(r271, 538, 813, 964)과 Cookie senja 1번(r65). Torsko dovre 다시 켜짐의 그 광석 하베스터는 처음 하베스터가 r5에 서고 판 끝까지 살아 있었다(죽음 None): 다시 켜짐의 계획은 서 있는 하베스터에 대한 것(`harvester_on_O` 등은 `meas/*.json`의 `harvester_life_on_O`).")
P("7. **ring ③**: 위 기준(창 끝에 계획 칸이 건물 없이 남음, 빌더 생존·무피격)으로 5번 실패다. 장벽만 센 엄격판으로는 8번이 모자란다(우리 컨베이어나 적 가시가 선 칸 포함). 표의 '못 놓은 칸의 주인'을 보면 EMPEROR dovre는 계획 칸에 적 가시가 섰다. 다시 켜짐은 k = 1 또는 0(이미 서 있는 하베스터 둘레).")
P("8. **risk 독립 셈**: 우회 길의 칸 가운데 참 사거리에 든 칸이 있는 켜짐이 53/90이다. 봇 로그의 '사거리 칸 수 h2'는 봇이 아는 가시 기준이고 내 셈은 그때 있던 참 가시 기준이라 모르는 가시만큼 다르다(참 값 ≥ 봇 값을 기대했지만 2번은 거꾸로다: Cookie tjorn r164 봇 5 대 참 1, Pantheon tjorn r78 봇 3 대 참 0. 봇이 기억한 가시가 이미 사라졌거나 정의가 다른 것으로 보이며 파고들지 않았다). 켜진 판 수 21은 6.1의 95% 점 17을 넘었지만 켜짐 조건 ①②③은 코드가 거는 것이라 위 표에서 모두 참이었다(잘못 켜짐 0).")
P("9. **모형의 한계(전부 확인 불가의 표시)**: (가) '아는 가시'는 시야 근사(코어 보고, 빌더 기억 공유 없음). (나) 줄 이어짐은 리플레이의 물리 경로로 센 것이라 봇 `world_home`의 CUT/PRESSED와 같다고 못 한다. (다) risk의 '첫 이어짐'은 첫 배달이 아니다(이어진 뒤 길이만큼 지나야 배달). (라) risk D에서 바탕의 plan은 `cflog.py`의 로그로 읽었고 같은 빌더·광석의 plan이 r_fire 이후 처음 나온 것을 썼다(r_fire ≥ r_div인 줄은 반사실의 상태가 이미 달라 참고용). (마) hold D의 Ti는 우리 빌더 모두의 그 H 고침 수(치유 1회 1 Ti, 문서 doc:1028 아래의 규칙)이고 팔의 끝 라운드까지다. (바) 반사실 바탕은 r_div 뒤 인형이므로 승패·Ti에는 쓰지 않는다(14절).")
P("10. **C의 상한**: hold는 '빌더가 바쁜가'(`b.ld`), 해제 뒤 4라운드 대기, 빌더 개별 기억을 모형에 넣지 않았고 ring은 `skip`의 내부 이유(전부 덮기·서는 칸·끊김·가격)를 나누지 않았으며 risk는 우회 존재 여부를 오프라인으로 풀지 않았다. 빠짐 수는 후보의 상한이다.")
P("")
P("## 8. 재현 명령")
P("")
P("```")
P("python3 -I experiments/2026-11-25-arg8-cf/cf.py --jobs 4            # A: cf/*.json, cf_log.txt (두 판은 먼저 시험으로 돌림)")
P("python3 -I experiments/2026-11-25-arg8-cf/armlog.py                 # 팔 로그판 44, armlog_log.txt")
P("python3 -I experiments/2026-11-25-arg8-cf/armlog.py --all           # 나머지 61판(+ ring 35판 재실행: ringdiag), armlog_all_log.txt, armlog_ring2_log.txt")
P("python3 -I experiments/2026-11-25-arg8-cf/cflog.py                  # 반사실 로그판 44, cflog_log.txt")
P("python3 -I experiments/2026-11-25-arg8-cf/storediff.py              # storediff.json")
P("python3 -I experiments/2026-11-25-arg8-cf/measure.py                # B, D: meas/*.json, measure_log.txt")
P("python3 -I experiments/2026-11-25-arg8-cf/scan.py                   # C: scan/*.json, scan_log.txt")
P("python3 -I experiments/2026-11-25-arg8-cf/frames.py                 # E: frames/*.png, frames_index.json, frames_log.txt")
P("python3 -I experiments/2026-11-25-arg8-cf/report.py                 # 이 README")
P("```")
P("")
P("진단 복사본의 위치(레포 밖): `$SCRATCH/up15/ship3d_{log,hold_log,ring_log,risk_log}`. 올린 폴더 `ship3d`, `ship3d_hold`, `ship3d_ring`, `ship3d_risk`와 `main.py`(한 줄)와 ring의 `dec_claim.py` 로그 3줄(+ risk의 `lim` 로그 1줄)만 다르다.")
open(H0 + "/README.md", "w").write("\n".join(o) + "\n")
print("wrote README.md", len(o), "lines")
