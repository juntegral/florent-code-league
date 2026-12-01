#!/usr/bin/env python3
"""fano server games since MINV against the named opponents (ops/scoreboard_rows.jsonl; match_info is never read):
per game the rusher(s) = enemy builders that come within Chebyshev 5 of our core block before r60:
birth round/tile, path to r40 (jumps marked '^' = thrown/launched), every enemy launcher and what it threw,
first enemy spike/sentinel/gunner/launcher builds on our half (round, tile, builder tile, cheb to our core block),
our harvesters (round, tile, died), Ti collected us/them at r50/r100/r200 and the end.
Games with the same opponent-opening signature are folded ([same as ...]).
python3 -I rushdec.py REPLAYDIR MAP MINV OPP [OPP...]"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402

HARM = ("spike", "sentinel", "gunner", "launcher", "mine")


def cb(C, x, y):
    return max(max(C[0] - x, 0, x - (C[0] + 1)), max(C[1] - y, 0, y - (C[1] + 1)))


def game(p, us):
    d = D.decode(p, with_entities=True)
    th = "B" if us == "A" else "A"
    cores = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
    C, E = cores[us], cores[th]
    rounds = d["rounds"]
    n = len(rounds)

    def ti(r, t):
        return rounds[min(r, n - 1)][t]["titanium_collected"]

    def ours(x, y):
        return abs(x - C[0]) + abs(y - C[1]) < abs(x - E[0]) + abs(y - E[1])

    placed = {}
    for e in d["events"]:
        if e[1] == "place":
            placed[(e[0], e[5], e[6])] = e[4]
    life = d["lifetimes"]
    out = []
    sig = []
    out.append("  Ti us/them r50 %d/%d r100 %d/%d r200 %d/%d end %d/%d" % (
        ti(50, us), ti(50, th), ti(100, us), ti(100, th), ti(200, us), ti(200, th), ti(n - 1, us), ti(n - 1, th)))
    for l in life:
        if l["team"] != th or l["kind"] != "builder_bot" or l["born"] > 60:
            continue
        path = [(l["born"], l["x"], l["y"])] + [tuple(q) for q in l.get("path", [])]
        near = [q for q in path if q[0] <= 60 and cb(C, q[1], q[2]) <= 5]
        if not near:
            continue
        s = []
        prev = path[0]
        for q in path:
            if q[0] > 45:
                break
            j = "^" if abs(q[1] - prev[1]) + abs(q[2] - prev[2]) > 2 else ""
            s.append("%sr%d(%d,%d)" % (j, q[0], q[1], q[2]))
            prev = q
        acts = [e for e in d["events"] if e[1] == "build_action" and e[2] == l["id"] and e[0] <= 120]
        hb = ["r%d %s(%d,%d)@(%d,%d)c%d" % (e[0], placed.get((e[0], e[6], e[7]), "?")[:4], e[6], e[7], e[4], e[5],
                                           cb(C, e[6], e[7]))
              for e in acts if placed.get((e[0], e[6], e[7])) in HARM and ours(e[6], e[7])]
        out.append("  rusher born r%d (%d,%d) died %s first-near r%d(%d,%d)c%d" % (
            l["born"], l["x"], l["y"], l["died"], near[0][0], near[0][1], near[0][2], cb(C, near[0][1], near[0][2])))
        out.append("    path " + " ".join(s))
        out.append("    harm " + " ".join(hb[:8]))
        sig.append((l["born"], tuple(path[:12]), tuple(hb[:3])))
    # launchers and throws
    la = sorted((l["born"], l["x"], l["y"], l["died"]) for l in life if l["team"] == th and l["kind"] == "launcher"
                and l["born"] <= 120)
    out.append("  their launchers <=r120: " + " ".join("r%d(%d,%d)x%s" % t for t in la))
    tur = sorted((l["born"], l["kind"], l["x"], l["y"], l["died"]) for l in life if l["team"] == th
                 and l["kind"] in ("spike", "sentinel", "gunner") and ours(l["x"], l["y"]) and l["born"] <= 150)
    out.append("  their turrets on our half <=r150: " + " ".join(
        "r%d %s(%d,%d)c%d x%s" % (b, k[:4], x, y, cb(C, x, y), dd) for b, k, x, y, dd in tur[:14]))
    hv = sorted((l["born"], l["x"], l["y"], l["died"]) for l in life if l["team"] == us and l["kind"] == "harvester"
                and l["born"] <= 200)
    out.append("  our harvesters <=r200: " + " ".join("r%d(%d,%d)x%s" % t for t in hv))
    # what killed our harvesters / core first damage
    cd = None
    for i, r in enumerate(rounds):
        if r[us].get("core_hp", 500) < 500:
            cd = i
            break
    out.append("  our core first damaged r%s" % cd)
    ms = [e for e in d["events"] if e[1] == "mine" and e[0] <= 200]
    if ms:
        out.append("  mine events <=r200: %s" % ms[:6])
    return out, tuple(sig)


def main():
    rep, mp, minv = sys.argv[1], sys.argv[2], int(sys.argv[3])
    opps = sys.argv[4:]
    rows = [json.loads(l) for l in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl"))]
    seen = set()
    games = []
    for r in rows:
        v = r.get("version") or r.get("ver") or 0
        if r.get("map") != mp or v < minv or "match_id" not in r or r.get("opp") not in opps:
            continue
        k = (r["match_id"], r["game"])
        if k in seen:
            continue
        seen.add(k)
        games.append(r)
    games.sort(key=lambda r: (r["opp"], r["seat"], r.get("version") or 0))
    sigs = {}
    for r in games:
        p = os.path.join(rep, "%s_game_%d.replay26" % (r["match_id"], r["game"]))
        head = "%s seat %s v%d %s g%d %s %s r%d" % (r["opp"], r["seat"], r.get("version") or 0, r["match_id"][:8],
                                                    r["game"], "W" if r["result"] == 1 else "L", r["cond"][:4],
                                                    r["rounds"])
        if not os.path.exists(p):
            print(head, "| no replay")
            continue
        out, sig = game(p, r["seat"])
        key = (r["opp"], r["seat"], sig)
        if key in sigs:
            print(head, "| same opening as", sigs[key], "|", out[0].strip())
            continue
        sigs[key] = "%s g%d" % (r["match_id"][:8], r["game"])
        print(head)
        print("\n".join(out))


if __name__ == "__main__":
    main()
