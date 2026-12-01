"""C1' target order (docs/selection-argument-12.md 15.2): the v28 C1 raid spikes (b <= 150) by `kind=ring|cut` (cf28.json cost rows,
arm react replays), decomposed: K size, K killed (spike cause, b + 9), killed value, cut rounds, spike life, distance to the
enemy core block; and the ring option: at each cut spike's round b, was there a ring spot in truth within the raider's sight
(r^2 <= 20 of its tile at b) - an empty tile beside an enemy harvester with >= 2 enemy chain tiles on its 8 neighbours, not
next to an enemy spike (Chebyshev 1) and not on an enemy core block tile (a truth proxy of raid_rule; the raider's own map
is a subset, so this is an upper end of the option)?
Usage: FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-c1p-count/ringcut.py > experiments/2026-11-27-c1p-count/ringcut_log.txt"""
import json, os, sys
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
MAT = os.path.join(ROOT, "experiments", "2026-11-27-arg12-material")
sys.path.insert(0, MAT)
import lib28 as L  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-26-arg11-count"))
import graphfeat as G  # noqa: E402
import spike_count as SC  # noqa: E402
SC.RMAX = 1000
CHAIN = ("harvester", "conveyor", "splitter")


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def one(args):
    gid, g, pr, r = args
    G.refuse_holdout(g["path"], g["map"], g["team_id"])
    G.refuse_holdout(g["path"], g["map"], L.common.OUR_ID)
    w = L.wdir(gid)
    ea = os.path.join(w, pr["arm_react"] + ".err")
    ga = SC.Game(os.path.join(w, pr["arm_react"] + ".replay26"))
    S, E = g["seat"], g["opp_side"]
    dla = L.dl(ea)
    lines = [(rr, u, xy, kv) for k, rr, who, u, xy, kv, rest in dla if k == "raid spike" and rr <= 150]
    out = []
    rows = r["cost"]["spikes"]
    core = [(l["x"], l["y"]) for l in ga.life if l["team"] == E and l["kind"] == "core"]
    cb = set((x + dx, y + dy) for (x, y) in core for dx in (0, 1) for dy in (0, 1))
    for (rr, u, xy, kv), row in zip(lines, rows):
        b = rr
        alive = [l for l in ga.life if ga.alive(l, b - 1)]
        occ = set((l["x"], l["y"]) for l in alive if l["kind"] != "builder_bot") | cb
        ech = [(l["x"], l["y"], l["kind"]) for l in alive if l["team"] == E and l["kind"] in CHAIN]
        esp = [(l["x"], l["y"]) for l in alive if l["team"] == E and l["kind"] == "spike"]
        # the raider's tile: our builder within Chebyshev 1 of t at b (the placer stands beside)
        near = [ga.bpos[l["id"]][b] for l in ga.life if l["kind"] == "builder_bot" and l["team"] == S and b in ga.bpos.get(l["id"], {})
                and cheb(ga.bpos[l["id"]][b], tuple(xy)) <= 1]
        bp = near[0] if near else tuple(xy)
        ring_opt = 0
        for x in range(bp[0] - 4, bp[0] + 5):
            for y in range(bp[1] - 4, bp[1] + 5):
                if (x - bp[0]) ** 2 + (y - bp[1]) ** 2 > 20 or (x, y) in occ:
                    continue
                nb = [c for c in ech if cheb((c[0], c[1]), (x, y)) == 1]
                if len(nb) < 2 or not any(c[2] == "harvester" for c in nb):
                    continue
                if any(cheb(s, (x, y)) <= 1 for s in esp):
                    continue
                ring_opt += 1
        dcore = min(cheb(tuple(xy), c) for c in cb) if cb else None
        out.append({"team": g["team"], "map": g["map"], "b": b, "kind": kv.get("kind"), "K": row["K"], "killed": row["killed"], "gain_bld": row["gain_bld"],
                    "cut_rounds": row["cut_rounds"], "life": (row["spike_died"] - b) if row["spike_died"] is not None else None, "ring_opt": ring_opt, "dcore": dcore})
    return out


def med(x):
    x = sorted(x)
    n = len(x)
    return None if not n else (x[n // 2] if n % 2 else (x[n // 2 - 1] + x[n // 2]) / 2.0)


def main():
    print("$ FLORENT_SCRATCH=$F python3 -I experiments/2026-11-27-c1p-count/ringcut.py")
    games = L.games()
    cf = {r["gid"]: r for r in json.load(open(os.path.join(MAT, "cf28.json"))) if r["part"] == "C1"}
    work = []
    for gid, run in sorted(L.runs().items()):
        g = games[gid]
        if g["holdout"] or gid not in cf or not cf[gid].get("cost"):
            continue
        work.append((gid, g, run["pairs"]["C1"], cf[gid]))
    with Pool(3) as p:
        res = [y for x in p.map(one, work) for y in x]
    json.dump(res, open(os.path.join(HERE, "ringcut.json"), "w"), indent=1)
    print("| kind | spikes | K median | killed mean | killed value mean | cut rounds mean | gain mean (value + 2.5 cut) | life median (died) | died < 40 | d to enemy core block median |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for k in ("ring", "cut"):
        s = [x for x in res if x["kind"] == k]
        lf = [x["life"] for x in s if x["life"] is not None]
        print("| %s | %d | %s | %.2f | %.1f | %.1f | %.1f | %s | %d | %s |" % (k, len(s), med([x["K"] for x in s]), sum(x["killed"] for x in s) / len(s),
              sum(x["gain_bld"] for x in s) / len(s), sum(x["cut_rounds"] for x in s) / len(s), sum(x["gain_bld"] + 2.5 * x["cut_rounds"] for x in s) / len(s),
              med(lf), sum(1 for v in lf if v < 40), med([x["dcore"] for x in s])))
    cut = [x for x in res if x["kind"] == "cut"]
    print()
    print("cut spikes with a ring spot in truth within the raider's sight (r^2 <= 20) at b: %d / %d" % (sum(1 for x in cut if x["ring_opt"] > 0), len(cut)))
    print("ring spikes: %d of %d raid spikes (share %.2f)" % (len(res) - len(cut), len(res), (len(res) - len(cut)) / len(res)))
    ra = {}
    for x in res:
        ra.setdefault((x["team"], x["map"]), []).append(x)
    print("raids %d; raids with >= 1 ring spike %d; raids where a cut spike had a ring option in sight %d" % (
        len(ra), sum(1 for v in ra.values() if any(x["kind"] == "ring" for x in v)), sum(1 for v in ra.values() if any(x["kind"] == "cut" and x["ring_opt"] > 0 for x in v))))


if __name__ == "__main__":
    main()
