#!/usr/bin/env python3
"""Scene atlas miner: repeated local scenes of one team, from scene_ext.py output.

  python3 -I scene_mine.py IN.jsonl [--min-ver N] [--recent V] [--top K] [--json OUT.json] > report.txt

A cell is (map, our seat). Inside a cell, occurrences of one scene kind are clustered by tile (greedy: the tile seen in
the most games first, then everything within Chebyshev 1 of it). Consistency = games with the scene / games in the cell.
Impact per game = loss value of what the scene's entities killed (our harvester 1, builder 0.7, turret / launcher 0.3,
barrier / mine 0.2, conveyor / splitter 0.15) + core damage / 100. Score = consistency x mean impact (over the games with
the scene). Scene kinds:
  B:<kind>  their spike / sentinel / gunner / barrier / mine / launcher on our half (or within 8 of our core block)
  L         their builder landing (a move longer than 1) on our half
  S         their builder standing >= 5 rounds on our half within 10 of our core (impact = what it built then killed)
  HP        their builder healing its own building on our half (posted builder)
  HK        our harvester death tile (killer kind)
  CD        first damage to our core: source tile
  RD        our raider (builder) death on their half: killer and tile
  MS        their builders attacking our mines (mine sensing)
  HV        their first harvesters (expansion order): the first 4 tiles as a set."""
import json
import sys
from collections import Counter, defaultdict

VAL = {"harvester": 1.0, "builder_bot": 0.7, "spike": 0.3, "sentinel": 0.3, "gunner": 0.3, "launcher": 0.3,
       "barrier": 0.2, "mine": 0.2, "conveyor": 0.15, "splitter": 0.15, "core": 0.0}
HARM = ("spike", "sentinel", "gunner", "barrier", "mine", "launcher")


def ch(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def val(kill, dmg):
    v = sum(VAL.get(k, 0.1) * c for k, c in kill.items())
    return v + min(dmg.get("core", 0), 500) / 100.0


def cluster(occ, N):
    """occ: list of dicts with g (gid), r, t (tile), imp, extra. Returns clusters sorted by games."""
    left = list(occ)
    out = []
    while left:
        cnt = defaultdict(set)
        for o in left:
            cnt[o["t"]].add(o["g"])
        seed = max(cnt, key=lambda t: (len(cnt[t]), -min(o["r"] for o in left if o["t"] == t)))
        mem = [o for o in left if ch(o["t"], seed) <= 1]
        left = [o for o in left if ch(o["t"], seed) > 1]
        out.append((seed, mem))
    return out


def summarize(seed, mem, games, N, Nr, recent):
    gs = sorted(set(o["g"] for o in mem))
    first = {}
    for o in sorted(mem, key=lambda o: o["r"]):
        first.setdefault(o["g"], o)
    rs = sorted(o["r"] for o in first.values())
    imp_g = defaultdict(float)
    for o in mem:
        imp_g[o["g"]] += o["imp"]
    imp = sum(imp_g.values()) / len(gs)
    res = Counter("W" if games[g]["res"] == 1.0 else ("T" if games[g]["res"] == 0.5 else "L") for g in gs)
    rec = [g for g in gs if games[g]["ver"] >= recent]
    tiles = Counter(o["t"] for o in mem)
    # example: most recent loss, then most recent game
    ex = sorted(gs, key=lambda g: (games[g]["res"] == 1.0, -games[g]["ver"]))
    exs = []
    for g in ex[:2]:
        o = first[g]
        exs.append("%s g%d r%d v%d %s" % (games[g]["mid"][:8], games[g]["g"], o["r"], games[g]["ver"],
                                          "W" if games[g]["res"] == 1.0 else "L"))
    return {"seed": seed, "n": len(gs), "N": N, "cons": len(gs) / N, "nr": len(rec), "Nr": Nr,
            "r_med": rs[len(rs) // 2], "r_lo": rs[0], "r_hi": rs[-1], "imp": imp, "score": len(gs) / N * imp,
            "res": dict(res), "tiles": tiles.most_common(4), "ex": exs, "gids": gs,
            "extra": Counter(o.get("x") for o in mem if o.get("x")).most_common(3)}


def main():
    a = sys.argv[1:]
    inp = a[0]
    minv = int(a[a.index("--min-ver") + 1]) if "--min-ver" in a else 0
    recent = int(a[a.index("--recent") + 1]) if "--recent" in a else 80
    top = int(a[a.index("--top") + 1]) if "--top" in a else 60
    jout = a[a.index("--json") + 1] if "--json" in a else None
    games = {}
    for line in open(inp):
        x = json.loads(line)
        if x["ver"] >= minv:
            games[x["gid"]] = x
    cells = defaultdict(list)
    for g, x in games.items():
        cells[(x["map"], x["us"])].append(g)
    scenes = []
    print("games %d" % len(games))
    for (mp, us), gl in sorted(cells.items()):
        N = len(gl)
        Nr = sum(1 for g in gl if games[g]["ver"] >= recent)
        w = sum(1 for g in gl if games[g]["res"] == 1.0)
        print("cell %s %s: %d games (recent %d), us %d-%d" % (mp, us, N, Nr, w, N - w))
        occ = defaultdict(list)
        for g in gl:
            x = games[g]
            C = tuple(x["C"])
            for b in x["tb"]:
                if b["k"] in HARM and (b["s"] == "u" or b["dC"] <= 8):
                    occ["B:" + b["k"]].append({"g": g, "r": b["b"], "t": (b["x"], b["y"]), "imp": val(b["kill"], b["dmg"]),
                                               "x": "d%d" % b["dC"]})
            # what each enemy builder built and what that killed (for L / S impact)
            bt = {}
            for b in x["tb"]:
                bt[(b["b"], b["x"], b["y"])] = val(b["kill"], b["dmg"])
            for bb in x["bb"]:
                bl = bb["builds"]
                for l in bb["lands"]:
                    t = (l[1], l[2])
                    p = [q for q in bb.get("path", []) if q[0] == l[0] and (q[1], q[2]) == t]
                    if not p:
                        continue  # landing on their half
                    imp = sum(bt.get((q[0], q[2], q[3]), bt.get((q[0] + 1, q[2], q[3]), 0)) for q in bl
                              if l[0] <= q[0] <= l[0] + 40)
                    kinds = Counter(q[1] for q in bl if l[0] <= q[0] <= l[0] + 40 and q[1] in HARM)
                    occ["L"].append({"g": g, "r": l[0], "t": t, "imp": imp,
                                     "x": ",".join("%s%d" % (k[:2], c) for k, c in sorted(kinds.items()))})
                onside = {(q[1], q[2]) for q in bb.get("path", [])}
                for s in bb["stands"]:
                    t = (s[2], s[3])
                    if t not in onside:
                        continue
                    dC = max(0 if C[0] <= t[0] <= C[0] + 1 else min(abs(t[0] - C[0]), abs(t[0] - C[0] - 1)),
                             0 if C[1] <= t[1] <= C[1] + 1 else min(abs(t[1] - C[1]), abs(t[1] - C[1] - 1)))
                    if dC > 10:
                        continue
                    imp = sum(bt.get((q[0], q[2], q[3]), bt.get((q[0] + 1, q[2], q[3]), 0)) for q in bl
                              if s[0] <= q[0] <= s[1])
                    kinds = Counter(q[1] for q in bl if s[0] <= q[0] <= s[1] and q[1] in HARM)
                    occ["S"].append({"g": g, "r": s[0], "t": t, "imp": imp,
                                     "x": "len%d d%d %s" % (min(s[1] - s[0], 999) // 10 * 10, dC,
                                                            ",".join("%s%d" % (k[:2], c) for k, c in sorted(kinds.items())))})
                hp = [h for h in bb.get("heals", []) if h[3] in HARM and (h[1], h[2]) in {(b["x"], b["y"]) for b in x["tb"] if b["s"] == "u"}]
                if len(hp) >= 3:
                    t = Counter((h[1], h[2]) for h in hp).most_common(1)[0][0]
                    occ["HP"].append({"g": g, "r": hp[0][0], "t": t, "imp": 0, "x": "heals%d" % (len(hp) // 10 * 10)})
                ms = [q for q in bb.get("att", []) if q[3] == "mine"]
                if ms:
                    occ["MS"].append({"g": g, "r": ms[0][0], "t": (ms[0][1], ms[0][2]), "imp": 0, "x": "n%d" % len(ms)})
            for l in x["lost"]:
                if l[0] == "harvester" and l[5] != "self":
                    occ["HK"].append({"g": g, "r": l[4], "t": (l[2], l[3]), "imp": 1.0, "x": l[5]})
            if x.get("core_first"):
                cf = x["core_first"]
                if cf[2]:
                    occ["CD"].append({"g": g, "r": cf[0], "t": tuple(cf[2]), "imp": (500 - x["hp"]["end"]) / 100.0,
                                      "x": cf[1]})
            for ob in x.get("ob", []):
                if ob.get("kb") and ob.get("path_th") and ob["kb"][1]:
                    occ["RD"].append({"g": g, "r": ob["d"], "t": tuple(ob["kb"][1]), "imp": 0.7, "x": ob["kb"][0]})
            # game-level aggregates: core ring of barriers, siege turrets near our core, spike raid on our half
            ring = sorted(b["b"] for b in x["tb"] if b["k"] == "barrier" and b["dC"] <= 1)
            if len(ring) >= 3:
                rb = [b for b in x["tb"] if b["k"] == "barrier" and b["dC"] <= 1]
                occ["RING"].append({"g": g, "r": ring[2], "t": (rb[0]["x"], rb[0]["y"]), "imp": 0, "x": "n%d" % (len(ring) // 3 * 3)})
            sg = [b for b in x["tb"] if b["k"] in ("sentinel", "gunner") and b["dC"] <= 4]
            if sg:
                sg.sort(key=lambda b: b["b"])
                occ["SIEGE"].append({"g": g, "r": sg[0]["b"], "t": (sg[0]["x"], sg[0]["y"]),
                                     "imp": sum(val(b["kill"], b["dmg"]) for b in sg), "x": "n%d" % len(sg)})
            sp = sorted((b for b in x["tb"] if b["k"] == "spike" and b["s"] == "u"), key=lambda b: b["b"])
            if len(sp) >= 5:
                occ["RAID"].append({"g": g, "r": sp[2]["b"], "t": (sp[0]["x"], sp[0]["y"]),
                                    "imp": sum(val(b["kill"], b["dmg"]) for b in sp), "x": "n%d" % (len(sp) // 5 * 5)})
            hv = [tuple(h[1:3]) for h in x["hv"][:4]]
            if hv:
                occ["HV"].append({"g": g, "r": x["hv"][3][0] if len(x["hv"]) > 3 else 999, "t": hv[0], "imp": 0,
                                  "x": " ".join("%d,%d" % t for t in sorted(hv))})
        for kind, oc in occ.items():
            if kind in ("RING", "SIEGE", "RAID"):
                s = summarize(oc[0]["t"], oc, games, N, Nr, recent)
                s.update({"kind": kind, "map": mp, "us": us})
                scenes.append(s)
                continue
            if kind == "HV":
                c = Counter(o["x"] for o in oc)
                for k, cnt in c.most_common(2):
                    mem = [o for o in oc if o["x"] == k]
                    s = summarize(mem[0]["t"], mem, games, N, Nr, recent)
                    s.update({"kind": kind, "map": mp, "us": us, "set": k})
                    scenes.append(s)
                continue
            for seed, mem in cluster(oc, N):
                s = summarize(seed, mem, games, N, Nr, recent)
                if s["n"] < 2:
                    continue
                s.update({"kind": kind, "map": mp, "us": us})
                scenes.append(s)
    scenes.sort(key=lambda s: -s["score"])
    print()
    print("score cons(n/N recent) kind map us tile r(med lo-hi) imp/g res tiles extra examples")
    for s in scenes[:top]:
        print("%.2f %d/%d(%d/%d) %s %s %s %s r%d(%d-%d) imp %.2f %s %s %s | %s%s" % (
            s["score"], s["n"], s["N"], s["nr"], s["Nr"], s["kind"], s["map"], s["us"], s["seed"], s["r_med"], s["r_lo"],
            s["r_hi"], s["imp"], s["res"], s["tiles"], s["extra"], "; ".join(s["ex"]),
            (" set " + s["set"]) if s.get("set") else ""))
    print()
    print("zero-impact repeated scenes (HP / MS / HV / L,S with imp 0), cons >= 0.5:")
    for s in sorted(scenes, key=lambda s: -s["cons"]):
        if s["imp"] == 0 and s["cons"] >= 0.5 and s["n"] >= 3:
            print("%d/%d(%d/%d) %s %s %s %s r%d(%d-%d) %s %s %s | %s%s" % (
                s["n"], s["N"], s["nr"], s["Nr"], s["kind"], s["map"], s["us"], s["seed"], s["r_med"], s["r_lo"],
                s["r_hi"], s["res"], s["tiles"], s["extra"], "; ".join(s["ex"]), (" set " + s["set"]) if s.get("set") else ""))
    if jout:
        json.dump(scenes, open(jout, "w"), default=list)


if __name__ == "__main__":
    main()
