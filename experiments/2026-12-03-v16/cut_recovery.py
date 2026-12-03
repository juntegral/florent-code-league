"""How each team lives with line cuts (user 2026-12-03: learn from the top teams' replays what they do in the same
situation, instead of spending matches). Per team, over all its games in the given replays:
  stall    rounds (r >= 50) after which nothing is delivered for the next 25 rounds, with at least one own harvester
           alive (income stopped although ore is being mined)
  cuts     own conveyors / splitters / harvesters removed at hp <= 0, by the probable killer: enemy spike on the 8
           tiles around, enemy builder on the 4 sides, else other (gunner / sentinel / launcher / core)
  stop     a cut after which nothing is delivered for 25+ rounds: share of cuts, median rounds until delivery resumes,
           cuts after which it never resumed
  repair   rounds until an own conveyor / splitter / harvester stands on a cut tile again (median; 'never' share)
  spikes   enemy spikes that killed at least one own piece: rounds they lived after the first kill and how they ended:
           counter = removed at hp <= 0 with an own spike on its 8 tiles, bots = removed at hp <= 0 with an own
           builder on its 4 sides (and no own spike), other = removed otherwise, alive = stood to the end
Inputs: --local DIR[,DIR] (run_set.py replays MAP_SEAT_OPP_SEED.r26; our side named 'US <dir name>')
        --study DIR (launch_study: one.jsonl game rows + rep/<match>_g<n>.replay26)
        --ours INFO_GLOB REPLAY_DIR (fcode match info json + <match id[:8]>_<n>.r26; our team prefix 'meow')
  python3 cut_recovery.py --study DIR --ours 'GLOB' DIR [--rows rows.tsv]"""
import glob
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../../tools/replay"))
from render import Game  # noqa: E402

LINE = ("conveyor", "splitter", "harvester")


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def games(argv):
    out = []
    if "--study" in argv:
        d = argv[argv.index("--study") + 1]
        for ln in open(os.path.join(d, "one.jsonl")):
            j = json.loads(ln)
            if j.get("kind") != "game":
                continue
            p = os.path.join(d, "rep", "%s_g%d.replay26" % (j["match"], j["game"]))
            if os.path.exists(p):
                out.append((p, j["teams"]["A"], j["teams"]["B"], j["map"]))
    if "--ours" in argv:
        k = argv.index("--ours")
        for f in sorted(glob.glob(argv[k + 1])):
            d = json.load(open(f))
            m = d["match"]
            for gm in d["games"]:
                p = os.path.join(argv[k + 2], "%s_%d.r26" % (m["id"][:8], gm["gameNumber"]))
                if os.path.exists(p):
                    na = "US v%s" % m["teamAVersion"] if m["teamAName"].startswith("meow") else m["teamAName"]
                    nb = "US v%s" % m["teamBVersion"] if m["teamBName"].startswith("meow") else m["teamBName"]
                    out.append((p, na, nb, gm["mapName"]))
    if "--local" in argv:
        for d in argv[argv.index("--local") + 1].split(","):
            tag = os.path.basename(d.rstrip("/"))
            for p in sorted(glob.glob(os.path.join(d, "*.r26"))):
                parts = os.path.basename(p)[:-4].split("_")
                seat = next(x for x in parts if x in ("A", "B"))
                opp = parts[parts.index(seat) + 1]
                us = "US " + tag
                out.append((p, us if seat == "A" else opp, opp if seat == "A" else us, parts[0]))
    return out


def side_stats(g, side):
    n = len(g._snap)
    life = g.life
    other = "B" if side == "A" else "A"
    col = [g.d["rounds"][r][side]["titanium_collected"] for r in range(len(g.d["rounds"]))]
    nr = len(col)
    stall = 0
    span = 0
    for r in range(50, nr - 25):
        span += 1
        if col[r + 25] == col[r]:
            if any(life.get(i, {}).get("team") == side and life[i]["kind"] == "harvester" for i in g._snap[r]):
                stall += 1

    memo = {}

    def at(r, team, kinds):
        key = (r, team, kinds)
        if key in memo:
            return memo[key]
        o = memo[key] = {}
        for i, (hp, dr, x, y) in g._snap[r].items():
            lf = life.get(i)
            if lf and lf["team"] == team and lf["kind"] in kinds:
                o[(x, y)] = i
        return o
    cuts = {"spike": 0, "bot": 0, "other": 0}
    repairs = []
    stops = []
    spike_first = {}
    for r in range(1, n):
        prev, cur = g._snap[r - 1], g._snap[r]
        gone = [(i, s) for i, s in prev.items() if i not in cur and life.get(i, {}).get("team") == side
                and life[i]["kind"] in LINE and g.removed_hp.get((r, i), 1) <= 0]
        if not gone:
            continue
        esp = at(r - 1, other, ("spike",))
        ebot = at(r - 1, other, ("builder_bot",))
        for i, (hp, dr, x, y) in gone:
            near = [t for t in esp if cheb(t, (x, y)) == 1]
            if near:
                cuts["spike"] += 1
                for t in near:
                    sid = esp[t]
                    spike_first.setdefault(sid, r - 1)
            elif any(abs(t[0] - x) + abs(t[1] - y) == 1 for t in ebot):
                cuts["bot"] += 1
            else:
                cuts["other"] += 1
            rep = None
            for rr in range(r, n):
                if (x, y) in at(rr, side, LINE):
                    rep = rr - r
                    break
            repairs.append(rep)
            if r + 25 < nr and col[r + 25] == col[r]:
                k = r + 25
                while k < nr and col[k] == col[r]:
                    k += 1
                stops.append(k - r if k < nr else None)
            else:
                stops.append(0)
    ends = {"counter": [], "bots": [], "other": [], "alive": []}
    for sid, r0 in spike_first.items():
        re_ = r0
        while re_ + 1 < n and sid in g._snap[re_ + 1]:
            re_ += 1
        if re_ + 1 >= n:
            ends["alive"].append(re_ - r0)
            continue
        x, y = g._snap[re_][sid][2], g._snap[re_][sid][3]
        if g.removed_hp.get((re_ + 1, sid), 1) > 0:
            ends["other"].append(re_ - r0)
        elif any(cheb(t, (x, y)) == 1 for t in at(re_, side, ("spike",))):
            ends["counter"].append(re_ - r0)
        elif any(abs(t[0] - x) + abs(t[1] - y) == 1 for t in at(re_, side, ("builder_bot",))):
            ends["bots"].append(re_ - r0)
        else:
            ends["other"].append(re_ - r0)
    return dict(stall=stall, span=span, cuts=cuts, repairs=repairs, ends=ends, stops=stops)


def main():
    a = sys.argv[1:]
    rows = open(a[a.index("--rows") + 1], "w") if "--rows" in a else None
    agg = {}
    for p, na, nb, mp in games(a):
        try:
            g = Game(p)
        except Exception as e:  # noqa: BLE001
            sys.stderr.write("SKIP %s %s\n" % (os.path.basename(p), e))
            continue
        for side, name, opp in (("A", na, nb), ("B", nb, na)):
            s = side_stats(g, side)
            t = agg.setdefault(name, dict(games=0, stall=0, span=0, cuts={"spike": 0, "bot": 0, "other": 0}, rep=[],
                                          ends={"counter": [], "bots": [], "other": [], "alive": []}, stops=[]))
            t["stops"] += s["stops"]
            t["games"] += 1
            t["stall"] += s["stall"]
            t["span"] += s["span"]
            for k in s["cuts"]:
                t["cuts"][k] += s["cuts"][k]
            t["rep"] += s["repairs"]
            for k in s["ends"]:
                t["ends"][k] += s["ends"][k]
            if rows:
                rows.write("%s\t%s\t%s\t%s\t%d\t%d\t%s\t%s\n" % (os.path.basename(p), mp, name, opp, s["stall"], s["span"],
                                                             json.dumps(s["cuts"]),
                                                             json.dumps({k: len(v) for k, v in s["ends"].items()})))
    print("%-16s %5s %6s | %-24s | %-22s | spikes that cut us: n, ended by counter/bots/other/alive, median life"
          % ("team", "games", "stall%", "cuts spike/bot/other", "repair med, never%"))
    for name, t in sorted(agg.items(), key=lambda kv: -kv[1]["games"]):
        rep = t["rep"]
        done = [x for x in rep if x is not None]
        ne = sum(1 for x in rep if x is None)
        e = t["ends"]
        allv = sum(e.values(), [])
        print("%-16s %5d %5.1f%% | %5d %5d %5d          | %5s r, %3d%% of %-5d | n %3d  %3d/%3d/%3d/%3d  life med %s | %3d%% %5s %3d"
              % (name[:16], t["games"], 100 * t["stall"] / max(1, t["span"]), t["cuts"]["spike"], t["cuts"]["bot"],
                 t["cuts"]["other"], statistics.median(done) if done else "-", 100 * ne // max(1, len(rep)), len(rep),
                 len(allv), len(e["counter"]), len(e["bots"]), len(e["other"]), len(e["alive"]),
                 statistics.median(allv) if allv else "-",
                 100 * sum(1 for x in t["stops"] if x != 0) // max(1, len(t["stops"])),
                 statistics.median([x for x in t["stops"] if x]) if any(t["stops"]) else "-",
                 sum(1 for x in t["stops"] if x is None)))


if __name__ == "__main__":
    main()
