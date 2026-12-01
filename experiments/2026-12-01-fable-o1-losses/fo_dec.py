#!/usr/bin/env python3
"""Fable Maximus / O(1) server games since our v84 (ops/scoreboard_rows.jsonl): one block per game.

Per game (all from the replay; match_info is never read):
  result (us), win condition, rounds, Ti collected us/them at r50/100/200/300/500/end,
  first round they lead in Ti collected for good (>= 50 ahead at every later sampled round) and the lead then,
  their builders (born rounds), harvesters (first 6: round, pos, side), launchers, spikes/sentinels/gunners/mines with
  round, pos and Chebyshev distance to OUR core block, their thrown builders landing on our half,
  our losses: buildings removed by round 100/200/300 by kind, our harvesters killed (round, pos, killer kind),
  first round our core took damage and by what, and our own build counts (harvesters, sentinels, gunners, spikes).
Usage: python3 -I fo_dec.py REPLAYDIR [--wins] > out.txt"""
import json
import os
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402

OPPS = ("Fable Maximus", "O(1)")
SAMPLE = (50, 100, 150, 200, 300, 500, 750)


def cheb_block(c, x, y):
    return max(max(c[0] - x, 0, x - (c[0] + 1)), max(c[1] - y, 0, y - (c[1] + 1)))


def cheb(c, x, y):
    return max(abs(c[0] - x), abs(c[1] - y))


def game(p, us):
    d = D.decode(p, with_entities=True)
    th = "B" if us == "A" else "A"
    cores = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
    C, E = cores[us], cores[th]
    life = d["lifetimes"]
    ev = d["events"]
    rounds = d["rounds"]
    n = len(rounds)

    def ti(r, t):
        return rounds[min(r, n - 1)][t]["titanium_collected"]

    def ours_half(x, y):
        return (abs(x - C[0]) + abs(y - C[1])) < (abs(x - E[0]) + abs(y - E[1]))

    out = []
    tis = " ".join("r%d %d/%d" % (r, ti(r, us), ti(r, th)) for r in SAMPLE if r < n)
    out.append("  Ti us/them: %s end %d/%d" % (tis, ti(n - 1, us), ti(n - 1, th)))
    # first round they lead for good (sample every round)
    lead = None
    for r in range(n):
        if all(ti(q, th) - ti(q, us) >= 50 for q in range(r, n, 5)):
            lead = r
            break
    if lead is not None:
        out.append("  they lead >=50 for good from r%d (us %d / them %d)" % (lead, ti(lead, us), ti(lead, th)))
    # their builders
    bb = sorted(l["born"] for l in life if l["team"] == th and l["kind"] == "builder_bot")
    ob = sorted(l["born"] for l in life if l["team"] == us and l["kind"] == "builder_bot")
    out.append("  builders them %d (by r50 %d, r100 %d, r200 %d) first %s | us %d (r50 %d, r100 %d) first %s" % (
        len(bb), sum(b <= 50 for b in bb), sum(b <= 100 for b in bb), sum(b <= 200 for b in bb), bb[:8],
        len(ob), sum(b <= 50 for b in ob), sum(b <= 100 for b in ob), ob[:6]))
    hv = sorted((l["born"], l["x"], l["y"]) for l in life if l["team"] == th and l["kind"] == "harvester")
    ohv = sorted((l["born"], l["x"], l["y"]) for l in life if l["team"] == us and l["kind"] == "harvester")
    out.append("  their harvesters %d (r100 %d, r200 %d) first %s; on our half %s" % (
        len(hv), sum(h[0] <= 100 for h in hv), sum(h[0] <= 200 for h in hv),
        ["r%d(%d,%d)" % h for h in hv[:6]], ["r%d(%d,%d)" % h for h in hv if ours_half(h[1], h[2])][:6]))
    out.append("  our harvesters %d (r100 %d, r200 %d) first %s" % (
        len(ohv), sum(h[0] <= 100 for h in ohv), sum(h[0] <= 200 for h in ohv), ["r%d(%d,%d)" % h for h in ohv[:6]]))
    for kind in ("launcher", "spike", "sentinel", "gunner", "mine"):
        xs = sorted((l["born"], l["x"], l["y"], l["died"]) for l in life if l["team"] == th and l["kind"] == kind)
        if not xs:
            continue
        near = [x for x in xs if ours_half(x[1], x[2])]
        out.append("  them %s %d (our half %d): %s" % (
            kind, len(xs), len(near),
            ", ".join("r%d(%d,%d)d%d%s" % (b, x, y, cheb_block(C, x, y), "" if dd is None else "x%d" % dd)
                      for b, x, y, dd in (near if kind != "launcher" else xs)[:10])))
    oc = Counter(l["kind"] for l in life if l["team"] == us)
    out.append("  our builds: " + ", ".join("%s %d" % (k, oc[k]) for k in
                                            ("harvester", "conveyor", "barrier", "launcher", "spike", "sentinel",
                                             "gunner", "mine") if oc[k]))
    # thrown landings of their builders on our half
    lands = []
    for l in life:
        if l["team"] != th or l["kind"] != "builder_bot":
            continue
        prev = (l["x"], l["y"])
        for q in l.get("path", []):
            if abs(q[1] - prev[0]) + abs(q[2] - prev[1]) > 1 and ours_half(q[1], q[2]):
                lands.append((q[0], q[1], q[2], cheb_block(C, q[1], q[2])))
            prev = (q[1], q[2])
    lands.sort()
    if lands:
        out.append("  their landings on our half %d: %s" % (len(lands), ", ".join("r%d(%d,%d)d%d" % x for x in lands[:8])))
    # their builders walking within 6 of our core
    walk = []
    for l in life:
        if l["team"] != th or l["kind"] != "builder_bot":
            continue
        path = [(l["born"], l["x"], l["y"])] + [tuple(q) for q in l.get("path", [])]
        a = next(((t, x, y) for t, x, y in path if cheb_block(C, x, y) <= 6), None)
        if a:
            walk.append(a)
    walk.sort()
    if walk:
        out.append("  their builders within 6 of our core: %d, first %s" % (len(walk), ["r%d(%d,%d)" % w for w in walk[:5]]))
    # killer attribution: fire events and builder attacks at the target position in the death round (or 1 before)
    shots = defaultdict(set)
    for e in ev:
        if e[1] == "fire":
            shots[(e[0], e[6], e[7])].add(e[3])
        elif e[1] == "attack":
            shots[(e[0], e[6], e[7])].add("builder_attack")
        elif e[1] == "mine":
            shots[(e[0], e[4], e[5])].add("mine")
    lost = Counter()
    lost_by = defaultdict(Counter)
    hk = []
    for l in life:
        if l["team"] != us or l["died"] is None or l["died"] >= n - 1 or l["kind"] == "core":
            continue
        k = shots.get((l["died"], l["x"] if l["kind"] != "builder_bot" else l["last_x"],
                       l["y"] if l["kind"] != "builder_bot" else l["last_y"]))
        killer = "/".join(sorted(k)) if k else "self/none"
        for r in (100, 200, 300):
            if l["died"] <= r:
                lost_by[r][l["kind"]] += 1
        lost[(l["kind"], killer)] += 1
        if l["kind"] == "harvester":
            hk.append((l["died"], l["x"], l["y"], killer))
    out.append("  our lost (enemy-attributed only shown with killer): " + ", ".join(
        "%s<-%s %d" % (k, w, c) for (k, w), c in sorted(lost.items(), key=lambda x: -x[1]) if w != "self/none"))
    out.append("  our lost by r100 %s | r200 %s" % (dict(lost_by[100]), dict(lost_by[200])))
    hk.sort()
    if hk:
        out.append("  our harvesters died: %s" % ", ".join("r%d(%d,%d)<-%s" % h for h in hk[:10]))
    cd = next((e for e in ev if e[1] == "damage" and e[3] == us and e[4] == "core"), None)
    if cd:
        src = shots.get((cd[0], cd[5], cd[6])) or shots.get((cd[0], cd[5] + 1, cd[6])) or set()
        # core occupies a 2x2 block; find any shot at the block
        if not src:
            for dx in (0, 1):
                for dy in (0, 1):
                    src |= shots.get((cd[0], C[0] + dx, C[1] + dy), set())
        out.append("  first core damage r%d by %s; core hp r%d %d" % (cd[0], "/".join(sorted(src)) or "?", n - 1,
                                                                    rounds[-1][us]["core_hp"]))
    # their turrets near our core at the end / max count near our core
    nearmax = 0
    for r in range(0, n, 10):
        pass
    tn = [l for l in life if l["team"] == th and l["kind"] in ("sentinel", "gunner") and cheb_block(C, l["x"], l["y"]) <= 6]
    if tn:
        out.append("  their sentinel/gunner within 6 of our core: %d, born %s" % (
            len(tn), sorted((l["born"], l["kind"][0], l["x"], l["y"]) for l in tn)[:8]))
    # our turrets near their core
    tu = [l for l in life if l["team"] == us and l["kind"] in ("sentinel", "gunner", "spike") and cheb_block(E, l["x"], l["y"]) <= 6]
    if tu:
        out.append("  our spike/sentinel/gunner within 6 of their core: %d, first %s" % (
            len(tu), sorted((l["born"], l["kind"][:2], l["x"], l["y"]) for l in tu)[:6]))
    return d, out


def main():
    rep = sys.argv[1]
    wins = "--wins" in sys.argv
    minv = 84
    rows = [json.loads(l) for l in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl"))]
    seen = set()
    sel = []
    for r in rows:
        v = r.get("version") or r.get("ver") or 0
        if r.get("opp") not in OPPS or v < minv:
            continue
        if (r["result"] == 1.0) != wins:
            continue
        key = (r["match_id"], r["game"])
        if key in seen:
            continue
        seen.add(key)
        sel.append(r)
    sel.sort(key=lambda r: (r["opp"], r["map"], r["seat"], r.get("version") or 0, r["match_id"]))
    sig = {}
    for r in sel:
        p = os.path.join(rep, "%s_game_%d.replay26" % (r["match_id"], r["game"]))
        head = "== %s %s %s v%s %s g%d: us %s %s r%d" % (r["opp"], r["map"], r["seat"], r.get("version"),
                                                      r["match_id"][:8], r["game"], "W" if r["result"] == 1 else "L",
                                                      r["cond"], r["rounds"])
        if not os.path.exists(p):
            print(head + "\n  no replay")
            continue
        _, out = game(p, r["seat"])
        k = (r["opp"], r["map"], r["seat"], "\n".join(out))
        if k in sig:
            print(head + "  [identical to %s]" % sig[k])
            continue
        sig[k] = "%s g%d v%s" % (r["match_id"][:8], r["game"], r.get("version"))
        print(head)
        print("\n".join(out))


if __name__ == "__main__":
    main()
