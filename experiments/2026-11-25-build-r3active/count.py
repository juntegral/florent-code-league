"""Acting R3 (line.relay True) on the 69 reproducing v15 server games (run69.py --tag r3a; the bot's own `R3S` stderr
lines + the local replay). Machine counts, no verdict. Once R3 changes what a unit does (a held reopen or a fire) the local
game leaves the server record while the opponent puppet keeps playing the record: everything after that point is a
firing / scene check, not a counterfactual.
Line format (dec_line._r3log): R3S r<round> u<unit id> n<number> p<x>,<y> <event> key=value ...
  fire  h= k= walk= W= vis= tiles=...      the fire rule held (once per H and builder; shadow's rule)
  act   h= k= walk= W=                     the acting R3 took the bundle in hand (+ a `DL line relay` line on stdout)
  build h= t= d= cost= left=               a conveyor of the bundle laid in its old direction
  stop  h= why= [note=] built= spent= tiw= moves= waits= rounds= k= W=   the bundle ended (why: done / spike / occupied /
        other-dir / h-dead / ti / interrupted / late / end / cannot / nopath / nostand)
  reopen-held h= k= / reopen-sent h= why= held= / reopen-drop h= why= held=   the base reopen of H held (F10) and its end
Truth (snapshot r-1 = the state the builder acts on in turn r; scene.track), at each build: H alive (my harvester on H),
a live enemy spike within Chebyshev 1 of the tile or of H, a non-builder building on the tile. At each act: H reconnected
(scene.chain_connected) at some snapshot in r0 .. r0 + W (W = walk + k + 8 from the fire line) and then connected for 4
snapshots in a row from there.
  python3 -I experiments/2026-11-25-build-r3active/count.py [--tag r3a] > experiments/2026-11-25-build-r3active/counts.md"""
import gzip, json, multiprocessing as mp, os, sys
from collections import Counter, defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-r1-counts"))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-build-r3shadow"))
import scenes  # noqa: E402  (puts arg8-cf on the path; chdirs to the repo root)
import scene  # noqa: E402
import count as shadow  # noqa: E402  (parse, med, OPPS)

TAG = sys.argv[sys.argv.index("--tag") + 1] if "--tag" in sys.argv else "r3a"
SCR = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/r3active"
RUNS = os.path.join(HERE, "runs_" + TAG)
SHADOW_REC = os.path.join(HERE, "..", "2026-11-25-build-r3shadow", "record.json")
OPPS = shadow.OPPS
cheb = scenes.cheb
xy = shadow.xy
med = shadow.med
STAY = 4


def one(run):
    gid = run["gid"]
    work = os.path.join(SCR, "work", gid)
    L = shadow.parse(os.path.join(work, TAG + ".err"))
    ours = run["seat"]
    opp = scene.other(ours)
    G = scene.track(os.path.join(work, TAG + ".replay26"), ours, with_acts=False)
    last = G.n - 1

    def spikes_at(r):
        return [(s[1], s[2]) for s in scene.at(G, r).values() if s[0] == "spike" and s[4] == opp]

    def h_alive(r, h):
        return any(s[0] == "harvester" and s[4] == ours and (s[1], s[2]) == h for s in scene.at(G, r).values())

    def conn(r, h):
        return scene.chain_connected(G, min(r, last), h, ours)[0]

    acts = []
    open_ = {}
    for e in L:
        key = (e["u"], e.get("h"))
        if e["ev"] == "act":
            a = {"u": e["u"], "h": xy(e["h"]), "r0": e["r"], "k": int(e["k"]), "walk": int(e["walk"]), "W": int(e["W"]),
                 "builds": [], "why": "gameover", "note": "", "stop": None}
            acts.append(a)
            open_[key] = a
        elif e["ev"] == "build" and key in open_:
            a = open_[key]
            r = e["r"]
            t = xy(e["t"])
            sp = spikes_at(r - 1)
            a["builds"].append({"r": r, "t": t, "cost": int(e["cost"]), "h_alive": h_alive(r - 1, a["h"]),
                                "spike_tile": any(cheb(s, t) <= 1 for s in sp), "spike_h": any(cheb(s, a["h"]) <= 1 for s in sp),
                                "occ": scenes.occupant(G, r - 1, t)})
        elif e["ev"] == "stop" and key in open_:
            a = open_.pop(key)
            a["why"] = e["why"]
            a["note"] = e.get("note", "")
            a["stop"] = e["r"]
            for f in ("built", "spent", "tiw", "moves", "waits", "rounds"):
                a[f] = int(e[f])
    for a in acts:
        h = a["h"]
        a["conn_before"] = conn(a["r0"] - 1, h)
        a["h_alive_r0"] = h_alive(a["r0"] - 1, h)
        if a["stop"] is None:                       # the game ended with the bundle in hand
            a["rounds"] = last - a["r0"]
            a["built"] = len(a["builds"])
            a["spent"] = sum(b["cost"] for b in a["builds"])
            a["tiw"] = a["moves"] = a["waits"] = None
        hi = a["r0"] + a["W"] if a["W"] >= 0 else a["r0"] + a["k"] + 8
        first = next((q for q in range(a["r0"], min(hi, last) + 1) if conn(q, h)), None)
        a["reconn_r"] = first
        a["reconn_stay"] = first is not None and first + STAY - 1 <= last and all(conn(q, h) for q in range(first, first + STAY))
    fires = [e for e in L if e["ev"] == "fire"]
    held = [e for e in L if e["ev"] == "reopen-held"]
    rel = [e for e in L if e["ev"] in ("reopen-sent", "reopen-drop")]
    return {"gid": gid, "team": run["team"], "map": run["map"], "seat": ours, "n_rounds": G.n,
            "fid": run["fidelity_first_divergence"], "first_change": run.get("first_r3_change"),
            "max_us": run.get("max_exec_us_ours"), "tle": run.get("tle_turns"),
            "fires": [{"r": e["r"], "u": e["u"], "h": e["h"], "k": int(e["k"])} for e in fires],
            "acts": [{k: (list(v) if isinstance(v, tuple) else v) for k, v in a.items()} for a in acts],
            "held": [{"r": e["r"], "u": e["u"], "h": e["h"]} for e in held],
            "rel": [{"r": e["r"], "u": e["u"], "h": e["h"], "ev": e["ev"], "why": e["why"], "held": int(e["held"])} for e in rel],
            "capped": sum(1 for e in L if e["ev"] == "capped")}


def main():
    runs = [json.load(open(os.path.join(RUNS, f))) for f in sorted(os.listdir(RUNS))]
    bad = [r for r in runs if r["exit"] != 0]
    print("# 행동하는 R3 세기 (기계 일, 판정 없음)\n")
    print("명령: `python3 -I experiments/2026-11-25-build-r3active/count.py --tag %s`. 판 %d, 실행 실패 %d, 트레이스백 합 %d." % (
        TAG, len(runs), len(bad), sum(r.get("tracebacks", 0) for r in runs)))
    ok = [r for r in runs if r not in bad]
    with mp.Pool(4) as pool:
        G = list(pool.imap_unordered(one, ok))
    G.sort(key=lambda g: g["gid"])
    json.dump(G, gzip.open(os.path.join(HERE, "out_%s.json.gz" % TAG), "wt"))
    per = defaultdict(list)
    for g in G:
        per[g["team"]].append(g)
    teams = [t for t in OPPS if t in per] + sorted(t for t in per if t not in OPPS)
    rows = teams + ["합"]

    def gs_of(t):
        return per[t] if t != "합" else G

    # 0. divergence vs the first R3 change
    print("\n## 0. 서버 기록에서 갈린 때와 R3의 첫 변화\n")
    nochg = [g for g in G if g["first_change"] is None]
    chg = [g for g in G if g["first_change"] is not None]
    print("- R3가 아무것도 바꾸지 않은 판 %d: fidelity null %d, 갈림 %d %s" % (
        len(nochg), sum(g["fid"] is None for g in nochg), sum(g["fid"] is not None for g in nochg),
        [(g["gid"][:8] + g["gid"][-2:], g["fid"]) for g in nochg if g["fid"] is not None]))
    early = [g for g in chg if g["fid"] is not None and g["fid"] < g["first_change"]]
    print("- R3가 바꾼 판 %d: 첫 변화 라운드 %s; 갈림 = 첫 변화 이후 %d, 첫 변화 앞 %d %s, 끝까지 같음 %d" % (
        len(chg), med([g["first_change"] for g in chg]), sum(g["fid"] is not None and g["fid"] >= g["first_change"] for g in chg),
        len(early), [(g["gid"][:8] + g["gid"][-2:], g["fid"], g["first_change"]) for g in early], sum(g["fid"] is None for g in chg)))
    print("- 갈림 − 첫 변화(라운드): %s" % med([g["fid"] - g["first_change"] for g in chg if g["fid"] is not None]))
    # 1. fires and acts per opponent, with the shadow counts beside
    rec = json.load(open(SHADOW_REC))["shadow_counts_69"]
    sh = rec["per_opponent_fire_lines_scenes_games"]
    sh_ok = rec["per_opponent_truth_ok_and_reconnects_fires_scenes_games"]
    print("\n## 1. 켜짐 (상대별; 그림자 §3.1 수를 곁에)\n")
    print("| 상대 | 판 | act(=fire) / 장면(판, H) / 판 | 그림자 fire / 장면 / 판 | 그림자 맞고 이어짐 fire / 장면 / 판 | reopen 붙듦 / (판, H) / 판 |")
    print("|---|---|---|---|---|---|")
    for t in rows:
        gs = gs_of(t)
        A = [(g["gid"], a) for g in gs for a in g["acts"]]
        Hd = [(g["gid"], x) for g in gs for x in g["held"]]
        s = sh.get(t) if t != "합" else [sum(v[i] for v in sh.values()) for i in range(3)]
        so = sh_ok.get(t) if t != "합" else [sum(v[i] for v in sh_ok.values()) for i in range(3)]
        print("| %s | %d | %d / %d / %d | %s | %s | %d / %d / %d |" % (
            t, len(gs), len(A), len({(gid, tuple(a["h"])) for gid, a in A}), len({gid for gid, a in A}),
            " / ".join(map(str, s)) if s else "-", " / ".join(map(str, so)) if so else "-",
            len(Hd), len({(gid, x["h"]) for gid, x in Hd}), len({gid for gid, x in Hd})))
    acts = [dict(a, gid=g["gid"], team=g["team"]) for g in G for a in g["acts"]]
    fires = [f for g in G for f in g["fires"]]
    print("\n- fire 줄 %d, act 줄 %d (act마다 fire 하나; 같은 턴에 fire가 둘이면 act는 첫째만)." % (len(fires), len(acts)))
    print("- act 때 H가 r−1에 살아 있음 %d/%d, act 때 이미 이어져 있음(r−1) %d." % (
        sum(a["h_alive_r0"] for a in acts), len(acts), sum(a["conn_before"] for a in acts)))
    print("- k %s; 걸음 %s; W %s" % (med([a["k"] for a in acts]), med([a["walk"] for a in acts if a["walk"] >= 0]),
                                    med([a["W"] for a in acts if a["W"] >= 0])))
    # 2. end reasons
    print("\n## 2. 끝난 까닭 (stop why)\n")
    print("| 상대 | " + " | ".join(["done", "spike", "occupied", "other-dir", "h-dead", "ti", "interrupted", "late", "end",
                                     "cannot", "nopath", "nostand", "gameover"]) + " |")
    print("|---|" + "---|" * 13)
    keys = ["done", "spike", "occupied", "other-dir", "h-dead", "ti", "interrupted", "late", "end", "cannot", "nopath",
            "nostand", "gameover"]
    for t in rows:
        c = Counter(a["why"] for g in gs_of(t) for a in g["acts"])
        print("| %s | %s |" % (t, " | ".join(str(c[k]) for k in keys)))
    other = Counter(a["why"] for a in acts if a["why"] not in keys)
    if other:
        print("\n- 표 밖의 까닭: %s" % dict(other))
    print("- 끝난 까닭의 덧말(note): %s" % dict(Counter((a["why"], a["note"]) for a in acts if a["note"])))
    # 3. truth at action time
    B = [dict(b, gid=a["gid"], team=a["team"], h=a["h"]) for a in acts for b in a["builds"]]
    print("\n## 3. 짓는 순간의 참값 (짓기 %d번, r−1 스냅숏)\n" % len(B))
    print("| 상대 | 짓기 | H 죽음 | 칸 곁 산 적 가시 | H 곁 산 적 가시 | 칸 점유 |")
    print("|---|---|---|---|---|---|")
    for t in rows:
        bb = [b for b in B if t == "합" or b["team"] == t]
        print("| %s | %d | %d | %d | %d | %d |" % (t, len(bb), sum(not b["h_alive"] for b in bb), sum(b["spike_tile"] for b in bb),
                                                   sum(b["spike_h"] for b in bb), sum(b["occ"] is not None for b in bb)))
    mis = [b for b in B if not b["h_alive"] or b["spike_tile"] or b["spike_h"] or b["occ"] is not None]
    for b in mis:
        print("- 잘못 지음 후보: %s %s r%d 칸 %s H %s: H 삶 %s, 칸 곁 가시 %s, H 곁 가시 %s, 점유 %s" % (
            b["team"], b["gid"][:8] + b["gid"][-2:], b["r"], tuple(b["t"]), tuple(b["h"]), b["h_alive"], b["spike_tile"],
            b["spike_h"], b["occ"]))
    # 4. reconnect, Ti, delay
    print("\n## 4. 다시 이어짐, Ti, 빌더 지연\n")
    print("| 상대 | act | W 안에 이어짐 | 그 뒤 %d라운드 이어 있음 | done | done이고 W 안에 이어짐 | Ti 쓴 합 | 짓기 합 |" % STAY)
    print("|---|---|---|---|---|---|---|---|")
    for t in rows:
        aa = [a for a in acts if t == "합" or a["team"] == t]
        print("| %s | %d | %d | %d | %d | %d | %d | %d |" % (
            t, len(aa), sum(a["reconn_r"] is not None for a in aa), sum(a["reconn_stay"] for a in aa),
            sum(a["why"] == "done" for a in aa), sum(a["why"] == "done" and a["reconn_r"] is not None for a in aa),
            sum(a["spent"] for a in aa), sum(a["built"] for a in aa)))
    print("\n- 이어진 라운드 − act 라운드: %s" % med([a["reconn_r"] - a["r0"] for a in acts if a["reconn_r"] is not None]))
    print("- act에서 stop까지 라운드(빌더가 task를 미룬 길이): %s" % med([a["rounds"] for a in acts]))
    print("- R3가 쓴 턴(걸음 + 기다림 + 짓기, stop이 있는 act): %s; 그 가운데 Ti 기다림 %s" % (
        med([a["moves"] + a["waits"] + a["built"] for a in acts if a["moves"] is not None]),
        med([a["tiw"] for a in acts if a["tiw"] is not None])))
    print("- 까닭별 라운드: %s" % {k: med([a["rounds"] for a in acts if a["why"] == k]) for k in sorted({a["why"] for a in acts})})
    # 5. held reopens
    Hd = [dict(x, gid=g["gid"]) for g in G for x in g["held"]]
    R = [dict(x, gid=g["gid"]) for g in G for x in g["rel"]]
    print("\n## 5. 붙든 reopen (F10)\n")
    print("- 붙듦 %d, (판, H) %d. 끝: %s" % (len(Hd), len({(x["gid"], x["h"]) for x in Hd}),
                                         dict(Counter((x["ev"], x["why"].split("+")[0]) for x in R).most_common())))
    print("- 붙든 라운드(보냄): %s; (버림): %s; 판이 끝날 때까지 붙든 채 %d" % (
        med([x["held"] for x in R if x["ev"] == "reopen-sent"]), med([x["held"] for x in R if x["ev"] == "reopen-drop"]),
        len(Hd) - len(R)))
    # 6. CPU
    us = [g["max_us"] for g in G if g["max_us"] is not None]
    print("\n## 6. CPU (우리 쪽 유닛 턴 최대 µs, 올림 꼴 cpu.soft_us 5000, --tle 10)\n")
    print("- 판마다 최대: %s; 전체 최대 %d; 시간 끊김 턴 합 %s" % (med(us), max(us), sum(sum((g["tle"] or {}).values()) if isinstance(g["tle"], dict) else (g["tle"] or 0) for g in G)))
    print("- 로그가 상한에 걸린 빌더: %d" % sum(g["capped"] for g in G))
    rep = os.path.join(HERE, "runs_r3arep")
    if os.path.isdir(rep):
        RR = [json.load(open(os.path.join(rep, f))) for f in sorted(os.listdir(rep))]
        V = [(r["gid"], e) for r in RR for e in r.get("v3err", [])]
        print("- 잡힌 예외(같은 69판을 debug.report를 더한 r3arep로 다시 돌림, botcore의 V3ERR 줄): 판 %d, 실행 실패 %d, "
              "예외 줄 %d %s" % (len(RR), sum(r["exit"] != 0 for r in RR), len(V), V[:5]))
    print("\n## 7. act 줄 (판, 라운드, 빌더, H, k, W, 까닭, 짓기, Ti, 이어짐)\n")
    print("| 상대 | 맵 | 판 | r0 | u | H | k | W | 까닭 | 짓기 | Ti | 라운드 | 이어짐 r | 4 유지 |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for a in sorted(acts, key=lambda a: (a["team"], a["gid"], a["r0"])):
        g = next(x for x in G if x["gid"] == a["gid"])
        print("| %s | %s | %s | %d | %d | %s | %d | %d | %s%s | %d | %d | %d | %s | %d |" % (
            a["team"], g["map"], a["gid"][:8] + a["gid"][-2:], a["r0"], a["u"] % 100000, tuple(a["h"]), a["k"], a["W"],
            a["why"], (" (" + a["note"] + ")") if a["note"] else "", a["built"], a["spent"], a["rounds"],
            a["reconn_r"] if a["reconn_r"] is not None else "-", a["reconn_stay"]))


if __name__ == "__main__":
    main()
