"""RELAY20 on the 35 v20 holdn server games (runb10.py relay: record puppet, the server's seat and mapSeed, --tle 10, REPORT variant so
the V3 stats lines and R3S lines are there). Machine counts, no verdict. Reuses the line parser and truth helpers of
experiments/2026-11-25-build-r3active/count.py (R3S line format in its docstring; reopen-held now also carries W=).
Truth at a build: snapshot r-1 of the local replay (scene.track): H alive, live enemy spike within Chebyshev 1 of the tile or of H, a
non-builder building on the tile. Hold-only game: >= 1 hold and no act. For each hold of a hold-only game, BASE = the server replay of
the same game (v20 = BASE20, 35/35 reproduced: runb10 base): was H connected (scene.chain_connected) at some snapshot in
(hold round, hold round + 40] in BASE while the arm stayed cut in all of them (hold-caused loss candidate); whether H was alive at the hold
in the arm and when the hold ended.
  python3 -I experiments/2026-11-25-presend10/relay35.py > experiments/2026-11-25-presend10/relay35.md"""
import glob, json, multiprocessing as mp, os, re, sys
from collections import Counter, defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-r1-counts"))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-build-r3shadow"))
import scenes, scene  # noqa: E402
import count as shadow  # noqa: E402
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg9-material"))
import common9 as common  # noqa: E402
WORK = os.path.join(common.SCRATCH, "presend10", "relay")
cheb = scenes.cheb
xy = shadow.xy
STAY = 4
WIN = 40


def med(v):
    v = sorted(v)
    return "-" if not v else "%s / %s-%s (n=%d)" % (v[len(v) // 2], v[0], v[-1], len(v))


def one(g):
    gid = g["gid"]
    run = json.load(open(os.path.join(HERE, "runs_relay", gid + ".json")))
    work = os.path.join(WORK, gid)
    L = shadow.parse(os.path.join(work, "report.err"))
    ours = run["seat"]; opp = scene.other(ours)
    G = scene.track(os.path.join(work, "report.replay26"), ours, with_acts=False)
    GB = scene.track(g["path"], ours, with_acts=False)
    last = G.n - 1; lastb = GB.n - 1
    spikes = lambda r: [(s[1], s[2]) for s in scene.at(G, r).values() if s[0] == "spike" and s[4] == opp]
    alive = lambda r, h: any(s[0] == "harvester" and s[4] == ours and (s[1], s[2]) == h for s in scene.at(G, r).values())
    conn = lambda r, h: scene.chain_connected(G, min(r, last), h, ours)[0]
    connb = lambda r, h: scene.chain_connected(GB, min(r, lastb), h, ours)[0]
    acts = []; open_ = {}
    for e in L:
        key = (e["u"], e.get("h"))
        if e["ev"] == "act":
            a = {"u": e["u"], "h": xy(e["h"]), "r0": e["r"], "k": int(e["k"]), "walk": int(e["walk"]), "W": int(e["W"]), "builds": [], "why": "gameover", "note": ""}
            acts.append(a); open_[key] = a
        elif e["ev"] == "build" and key in open_:
            a = open_[key]; r = e["r"]; t = xy(e["t"]); sp = spikes(r - 1)
            a["builds"].append({"r": r, "t": t, "h_alive": alive(r - 1, a["h"]), "spike_tile": any(cheb(s, t) <= 1 for s in sp),
                                "spike_h": any(cheb(s, a["h"]) <= 1 for s in sp), "occ": scenes.occupant(G, r - 1, t)})
        elif e["ev"] == "stop" and key in open_:
            a = open_.pop(key); a["why"] = e["why"]; a["note"] = e.get("note", "")
    for a in acts:
        hi = a["r0"] + (a["W"] if a["W"] >= 0 else a["k"] + 8)
        first = next((q for q in range(a["r0"], min(hi, last) + 1) if conn(q, a["h"])), None)
        a["reconn"] = first
        a["stay"] = first is not None and first + STAY - 1 <= last and all(conn(q, a["h"]) for q in range(first, first + STAY))
    held = [e for e in L if e["ev"] == "reopen-held"]
    rel = [e for e in L if e["ev"] in ("reopen-sent", "reopen-drop")]
    holds = []
    for e in held:
        h = xy(e["h"]); r0 = e["r"]
        end = next((x for x in rel if x["h"] == e["h"] and x["u"] == e["u"] and x["r"] >= r0), None)
        d = {"r": r0, "h": h, "W": int(e.get("W", -1)), "k": int(e["k"]), "end_r": end["r"] if end else None,
             "end_ev": end["ev"] if end else None, "end_why": end["why"].split("+")[0] if end else None,
             "alive": alive(r0 - 1, h), "conn_at": conn(r0 - 1, h)}
        win = range(r0 + 1, r0 + WIN + 1)
        d["base_relink"] = next((q for q in win if q <= lastb and connb(q, h)), None)
        d["arm_conn_in_win"] = next((q for q in win if q <= last and conn(q, h)), None)
        holds.append(d)
    fc = min([e["r"] for e in L if e["ev"] in ("act", "reopen-held")] or [None]) if any(e["ev"] in ("act", "reopen-held") for e in L) else None
    # core stats of the V3 lines
    cs = {}
    for ln in open(os.path.join(work, "report.err")):
        if ln.startswith("V3 {"):
            try:
                j = json.loads(ln[3:])
            except Exception:
                continue
            if j["team"] == ours and j.get("stats"):
                for k, v in j["stats"].items():
                    if k.startswith("r3_") and isinstance(v, (int, float)):
                        cs[k] = max(cs.get(k, 0), v)
    return {"gid": gid, "team": run["team"], "map": run["map"], "seat": ours, "fid": run["report_first_divergence"], "plain_fid": run["plain_first_divergence"],
            "first_change": fc, "acts": [{k: (list(v) if isinstance(v, tuple) else v) for k, v in a.items()} for a in acts], "holds": holds, "core": cs,
            "pending": sum(1 for e in held if not any(x["h"] == e["h"] and x["u"] == e["u"] and x["r"] >= e["r"] for x in rel)),
            "v3err": run.get("v3err", [])}


def main():
    gs, _ = common.load9()
    gs = [g for g in gs if g["arm"] == "holdn" and os.path.isfile(os.path.join(HERE, "runs_relay", g["gid"] + ".json"))]
    with mp.Pool(3) as p:
        G = sorted(p.map(one, gs), key=lambda g: g["gid"])
    json.dump(G, open(os.path.join(HERE, "relay35.json"), "w"), indent=1, default=str)
    print("# RELAY20 서버 35판 (v20 holdn 창, 기록 인형) 세기 (기계 일, 판정 없음)\n")
    print("명령: `python3 -I experiments/2026-11-25-presend10/relay35.py`. 판 %d.\n" % len(G))
    nochg = [g for g in G if g["first_change"] is None]; chg = [g for g in G if g["first_change"] is not None]
    print("## 0. 서버 기록과 갈린 때와 R3의 첫 변화(첫 act 또는 첫 붙듦)\n")
    print("- R3가 아무것도 안 바꾼 판 %d: fidelity null %d (갈림 %s)" % (len(nochg), sum(g["fid"] is None for g in nochg), [(g["gid"][:8] + g["gid"][-2:], g["fid"]) for g in nochg if g["fid"] is not None]))
    early = [g for g in chg if g["fid"] is not None and g["fid"] < g["first_change"]]
    print("- R3가 바꾼 판 %d: 첫 변화 라운드 %s; 갈림이 첫 변화보다 앞선 판 %d %s; 끝까지 같음 %d" % (len(chg), med([g["first_change"] for g in chg]), len(early),
          [(g["gid"][:8] + g["gid"][-2:], g["fid"], g["first_change"]) for g in early], sum(g["fid"] is None for g in chg)))
    print("- 갈림 − 첫 변화: %s" % med([g["fid"] - g["first_change"] for g in chg if g["fid"] is not None]))
    print("- 플레인 폴더와 REPORT 폴더의 서버 판 대비 첫 갈림이 같은 판: %d/%d" % (sum(g["fid"] == g["plain_fid"] for g in G), len(G)))
    acts = [dict(a, gid=g["gid"], team=g["team"], map=g["map"]) for g in G for a in g["acts"]]
    holds = [dict(h, gid=g["gid"], team=g["team"], map=g["map"]) for g in G for h in g["holds"]]
    print("\n## 1. 켜짐\n")
    print("- act %d (판 %d, (판,H) %d), 붙듦 %d (판 %d, (판,H) %d), 판 끝까지 안 풀린 붙듦 %d" % (
        len(acts), len({a["gid"] for a in acts}), len({(a["gid"], tuple(a["h"])) for a in acts}), len(holds), len({h["gid"] for h in holds}),
        len({(h["gid"], tuple(h["h"])) for h in holds}), sum(g["pending"] for g in G)))
    per = defaultdict(lambda: [0, 0, 0, 0])
    for g in G:
        p = per[g["team"]]; p[0] += 1; p[1] += len(g["acts"]); p[2] += len(g["holds"]); p[3] += bool(g["acts"] or g["holds"])
    print("\n| 상대 | 판 | act | 붙듦 | 움직인 판 |\n|---|---|---|---|---|")
    for t in sorted(per):
        print("| %s | %d | %d | %d | %d |" % ((t,) + tuple(per[t])))
    print("| 합 | %d | %d | %d | %d |" % tuple(sum(v[i] for v in per.values()) for i in range(4)))
    print("\n- act 판 상대 수: %d (%s); 움직인 판의 상대 수: %d" % (len({a["team"] for a in acts}), sorted({a["team"] for a in acts}), len({g["team"] for g in G if g["acts"] or g["holds"]})))
    print("- 붙듦 W: %s; k: %s" % (med([h["W"] for h in holds]), med([h["k"] for h in holds])))
    print("\n## 2. 붙듦이 끝난 까닭 (builder R3S 줄)\n")
    print("- %s" % dict(Counter((h["end_ev"], h["end_why"]) for h in holds).most_common()))
    print("- 붙든 라운드(끝난 것): %s" % med([h["end_r"] - h["r"] for h in holds if h["end_r"] is not None]))
    cs = Counter()
    for g in G:
        cs.update(g["core"])
    print("- 코어 쪽(V3 stats, 판 합): %s" % dict(cs))
    print("\n## 3. act의 끝난 까닭, 짓는 순간의 참값\n")
    print("- 까닭: %s" % dict(Counter(a["why"] for a in acts).most_common()))
    B = [dict(b, gid=a["gid"], team=a["team"], h=a["h"]) for a in acts for b in a["builds"]]
    print("- 짓기 %d: H 죽음 %d, 칸 곁 산 적 가시 %d, H 곁 산 적 가시 %d, 칸 점유 %d" % (len(B), sum(not b["h_alive"] for b in B), sum(b["spike_tile"] for b in B), sum(b["spike_h"] for b in B), sum(b["occ"] is not None for b in B)))
    for b in B:
        if not b["h_alive"] or b["spike_tile"] or b["spike_h"] or b["occ"] is not None:
            print("  - 잘못 지음 후보 %s %s r%d 칸 %s H %s: H 삶 %s, 칸 곁 가시 %s, H 곁 가시 %s, 점유 %s" % (b["team"], b["gid"][:8] + b["gid"][-2:], b["r"], b["t"], tuple(b["h"]), b["h_alive"], b["spike_tile"], b["spike_h"], b["occ"]))
    print("- act 이어짐(W 안): %d/%d, 4라운드 유지 %d" % (sum(a["reconn"] is not None for a in acts), len(acts), sum(a["stay"] for a in acts)))
    print("\n## 4. 붙듦만 있는 판 (붙듦 ≥ 1, act 0)\n")
    ho = [g for g in G if g["holds"] and not g["acts"]]
    print("- 판 %d: %s" % (len(ho), [(g["team"], g["map"], g["gid"][:8] + g["gid"][-2:]) for g in ho]))
    hh = [dict(h, gid=g["gid"], team=g["team"], map=g["map"]) for g in ho for h in g["holds"]]
    print("\n| 상대 | 맵 | 판 | 붙듦 r | H | W | 끝 | 끝 r | H 삶(r−1) | 이어져 있었음(r−1) | 바탕이 40 안에 이음 r | 팔이 40 안에 이음 r | 해로움 후보 |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    n_c = 0
    for h in sorted(hh, key=lambda h: (h["team"], h["gid"], h["r"])):
        cand = h["alive"] and not h["conn_at"] and h["base_relink"] is not None and h["arm_conn_in_win"] is None
        n_c += cand
        print("| %s | %s | %s | %d | %s | %d | %s %s | %s | %s | %s | %s | %s | %s |" % (h["team"], h["map"], h["gid"][:8] + h["gid"][-2:], h["r"], tuple(h["h"]), h["W"], h["end_ev"], h["end_why"],
              h["end_r"], h["alive"], h["conn_at"], h["base_relink"], h["arm_conn_in_win"], "예" if cand else ""))
    print("\n- 붙듦만 있는 판의 붙듦 %d 가운데 해로움 후보(H 삶, 끊김, 바탕은 40 안에 이음, 팔은 끊긴 채) %d" % (len(hh), n_c))
    allh = [h for h in holds]
    ca = [h for h in allh if h["alive"] and not h["conn_at"] and h["base_relink"] is not None and h["arm_conn_in_win"] is None]
    print("- 모든 붙듦(act 있는 판 포함) %d 가운데 같은 기준 후보 %d" % (len(allh), len(ca)))
    print("\n## 5. 잡힌 예외 (REPORT)\n\n- V3ERR 줄 %d" % sum(len(g["v3err"]) for g in G))


if __name__ == "__main__":
    main()
