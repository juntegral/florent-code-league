"""The three board examples of docs/tempo-lag-2026-12-02.md, read from the cached server replays (no decision log in
server replays: what each builder did is read from its moves and actions).

  python3 -I experiments/2026-12-02-tempo-lag/examples.py [V16_JSONL]"""
import glob
import json
import os
import statistics
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import decode  # noqa: E402

FILES = {os.path.basename(p)[:-9]: p for p in glob.glob("/tmp/claude-0/**/*_game_*.replay26", recursive=True)}


def timeline(d, b, r0, r1):
    place = {(e[0], e[5], e[6]): e[4] for e in d["events"] if e[1] == "place"}
    acts = {e[0]: (e[1], place.get((e[0], e[6], e[7]), ""), e[6], e[7]) for e in d["events"]
            if e[1] in ("build_action", "attack", "heal") and e[2] == b["id"]}
    path = {p[0]: (p[1], p[2]) for p in b.get("path", [])}
    out = []
    for r in range(max(r0, b["born"]), r1):
        if r in acts:
            a = acts[r]
            out.append("%d:%s %s@%d,%d" % (r, a[0][0], a[1], a[2], a[3]))
        elif r in path:
            out.append("%d:m%d,%d" % ((r,) + path[r]))
    return " ".join(out)


def hp_series(d, bid, r0, r1):
    hp = 40
    s = {}
    ev = sorted((e[0], e[7]) for e in d["events"] if e[1] == "damage" and e[2] == bid)
    for r in range(r0, r1):
        for rr, dl in ev:
            if rr == r:
                hp += dl
        s[r] = hp
    return s


def ex1():
    gid = "09becfbd-061d-478c-875a-ce09fd31b2b6_game_3"     # tjorn, our seat A, Fable Maximus, server v107
    d = decode.decode(FILES[gid], with_entities=True)
    print("== ex1 tjorn A vs Fable Maximus", gid)
    lt = d["lifetimes"]
    sp = [x for x in lt if x["team"] == "B" and x["kind"] == "spike" and (x["x"], x["y"]) == (6, 14)]
    print("enemy spike (6,14):", [(x["born"], x["died"]) for x in sp])
    for x in lt:
        if x["team"] == "A" and x["kind"] == "builder_bot" and x["born"] <= 10:
            hs = hp_series(d, x["id"], x["born"], 31)
            print(" our builder", x["id"], "born", x["born"], "died", x["died"], "hp r10/r12/r16/r20:",
                  [hs.get(r) for r in (10, 12, 16, 20)])
            print("   ", timeline(d, x, 0, 31))
    ours = sorted((x["born"], x["x"], x["y"]) for x in lt if x["team"] == "A" and x["kind"] == "spike"
                  and max(abs(x["x"] - 6), abs(x["y"] - 14)) <= 1)
    print("our spikes beside (6,14):", ours[:3])
    print("our Ti r10/r30/r50/r70:", [d["rounds"][r]["A"]["titanium"] for r in (10, 30, 50, 70)],
          " our Ti collected r80:", d["rounds"][80]["A"]["titanium_collected"])


def ex2():
    gid = "421577d8-373a-451c-be87-04b28724257c_game_1"     # dovre, our seat A, Clankers, server v107
    d = decode.decode(FILES[gid], with_entities=True)
    print("\n== ex2 dovre A vs Clankers", gid)
    lt = d["lifetimes"]
    W = d["header"]["width"]
    for tm in ("A", "B"):
        hv = sorted((x["born"], x["x"], x["y"]) for x in lt if x["team"] == tm and x["kind"] == "harvester")[:6]
        print(" harvesters", tm, hv, " mirror tiles:", [(W - 1 - x, W - 1 - y) for (_, x, y) in hv])
    for tm in ("A", "B"):
        c = Counter(e[4] for e in d["events"] if e[1] == "place" and e[3] == tm and e[0] <= 60)
        print(" placed r0-60", tm, dict(c), " Ti r20/r40/r60:", [d["rounds"][r][tm]["titanium"] for r in (20, 40, 60)])
    for x in lt:
        if x["team"] == "A" and x["kind"] == "builder_bot" and x["born"] <= 3:
            print(" our builder", x["id"], "born", x["born"], ":", timeline(d, x, 0, 60))


def ex3():
    gid = "0f180ea0-bee9-4b5b-808f-8fa57f8b518b_game_3"     # lofoten, our seat A, Clankers, server v107
    d = decode.decode(FILES[gid], with_entities=True)
    print("\n== ex3 lofoten A vs Clankers", gid)
    lt = d["lifetimes"]
    for x in lt:
        if x["team"] == "A" and x["kind"] == "harvester" and x["died"] and 270 <= x["died"] <= 300:
            thr = [(z["kind"], z["x"], z["y"], z["born"], z["died"]) for z in lt if z["team"] == "B" and z["kind"] in
                   ("spike", "sentinel", "gunner") and max(abs(z["x"] - x["x"]), abs(z["y"] - x["y"])) <= 3
                   and z["born"] <= x["died"] and (z["died"] is None or z["died"] >= x["died"])]
            nxt = min((h["born"] for h in lt if h["team"] == "A" and h["kind"] == "harvester" and (h["x"], h["y"]) ==
                       (x["x"], x["y"]) and h["born"] >= x["died"]), default=None)
            print(" harvester (%d,%d) died r%d, threats %s, next harvester on it %s" % (x["x"], x["y"], x["died"], thr, nxt))
    for r in (280, 300, 400, 500, 580, 600):
        print(" r%d Ti %d collected %d harvesters %d" % (r, d["rounds"][r]["A"]["titanium"], d["rounds"][r]["A"]["titanium_collected"],
                                                     d["rounds"][r]["A"]["kinds"].get("harvester", 0)))
    place = {(e[0], e[5], e[6]): e[4] for e in d["events"] if e[1] == "place"}
    for b in lt:
        if b["team"] != "A" or b["kind"] != "builder_bot" or b["born"] > 580 or (b["died"] is not None and b["died"] < 300):
            continue
        lo, hi = max(300, b["born"]), min(580, b["died"] or 999)
        mv = sum(1 for p in b.get("path", []) if lo <= p[0] < hi)
        ac = Counter("%s %s" % (e[1], place.get((e[0], e[6], e[7]), "")) for e in d["events"]
                     if e[1] in ("build_action", "attack", "heal") and e[2] == b["id"] and lo <= e[0] < hi)
        print(" builder %d r%d-%d moves %d actions %s" % (b["id"], lo, hi, mv, dict(ac)))
    for t in ((5, 5), (6, 5), (5, 6)):
        occ = [(z["team"], z["kind"], z["born"]) for z in lt if (z["x"], z["y"]) == t and z["kind"] != "builder_bot"
               and z["born"] >= 283]
        print(" ore", t, "buildings placed on it after r283:", occ)


def v16(path):
    G = [json.loads(ln) for ln in open(path)]
    o = {"A": "B", "B": "A"}
    print("\n== v16-R1 (us) vs v75, generated maps: k-th harvester round, plants answered")
    gs = [g for g in G if g["opp"] == "v75"]
    for k in range(6):
        u = [g["sides"][g["us"]]["harv_k"][k] for g in gs if len(g["sides"][g["us"]]["harv_k"]) > k]
        t = [g["sides"][o[g["us"]]]["harv_k"][k] for g in gs if len(g["sides"][o[g["us"]]]["harv_k"]) > k]
        print(" #%d v16 %s (n=%d)  v75 %s (n=%d)" % (k + 1, statistics.median(u), len(u), statistics.median(t), len(t)))
    for kind in ("spike", "sentinel"):
        for who in ("v16", "v75"):
            P = [p for g in gs for p in g["sides"][g["us"] if who == "v16" else o[g["us"]]]["plant"] if p["kind"] == kind]
            got = sorted(p["lag"] for p in P if p["lag"] is not None)
            print(" %s planted at %s's pieces: %d, answered %d, lag median %s" % (
                kind, who, len(P), len(got), statistics.median(got) if got else "-"))
    print(" v16 wins vs v75: %d of %d" % (sum(1 for g in gs if g["winner"] == g["us"]), len(gs)))


if __name__ == "__main__":
    ex1()
    ex2()
    ex3()
    if len(sys.argv) > 1:
        v16(sys.argv[1])
