"""v133: summarise deny_decode.py output.

Usage: python3 -I deny_sum.py DENY.jsonl [--detail MAP]
Side of an ore: 'us' if walking distance from our core ring < from theirs (ties 'mid'), using the decoder's BFS.
Prints per map x seat: games, games with any opponent spike/barrier on our-side ore, and the spike-vs-barrier
side test (the user's rule: spike on the ore nearer OUR core, barrier on the ore nearer THEIR core).
"""
import json
import sys
from collections import Counter, defaultdict


def side(it):
    du, dt = it["du"], it["dt"]
    if du is None or dt is None:  # pit maps: terrain BFS cannot cross, use Euclidean distance to core centres
        du, dt = it["eu"], it["et"]
    return "us" if du < dt else ("them" if dt < du else "mid")


def tilt(it, cores, seat):
    """Euclidean (structure tile -> our core centre) minus (-> their core centre); negative = toward our core."""
    us = cores[seat]
    th = cores["B" if seat == "A" else "A"]
    x, y = it["x"], it["y"]
    a = ((x - us[0] - .5) ** 2 + (y - us[1] - .5) ** 2) ** .5
    b = ((x - th[0] - .5) ** 2 + (y - th[1] - .5) ** 2) ** .5
    return a - b


def main():
    p = sys.argv[1]
    detail = sys.argv[sys.argv.index("--detail") + 1] if "--detail" in sys.argv else None
    games = []
    seen = set()
    for l in open(p):
        g = json.loads(l)
        sig = (g["map"], g["seat"], tuple((i["r"], i["kind"], i["x"], i["y"]) for i in g["items"]))
        g["dup"] = sig in seen
        seen.add(sig)
        games.append(g)
    print("games", len(games), "distinct deny patterns", len(seen))
    games = [g for g in games if not g["dup"]]
    cell = defaultdict(lambda: Counter())
    rows = []
    for g in games:
        k = (g["map"], g["seat"])
        cell[k]["games"] += 1
        cell[k]["W" if g["res"] == 1.0 else "L"] += 1
        anyus = False
        for it in g["items"]:
            if it["kind"] == "mine":
                continue
            s = side(it)
            it["side"] = s
            it["gid"] = g["gid"][:8] + g["gid"][-2:]
            it["map"], it["seat"], it["res"] = g["map"], g["seat"], g["res"]
            rows.append(it)
            if s == "us" and it["on_ore"]:
                anyus = True
                cell[k][it["kind"] + "_us_on"] += 1
            elif s == "us":
                cell[k][it["kind"] + "_us_adj"] += 1
            elif it["on_ore"]:
                cell[k][it["kind"] + "_" + s + "_on"] += 1
        if anyus:
            cell[k]["games_deny"] += 1
    print("%-11s %-1s %3s %3s %4s | %-8s %-8s %-8s %-8s | %-8s %-8s" % (
        "map", "s", "n", "W", "deny", "spk_usOn", "bar_usOn", "spk_usAd", "bar_usAd", "spk_thOn", "bar_thOn"))
    for k in sorted(cell):
        c = cell[k]
        print("%-11s %-1s %3d %3d %4d | %-8d %-8d %-8d %-8d | %-8d %-8d" % (
            k[0], k[1], c["games"], c["W"], c["games_deny"], c["spike_us_on"], c["barrier_us_on"], c["spike_us_adj"],
            c["barrier_us_adj"], c["spike_them_on"], c["barrier_them_on"]))
    # side test inside games: on our-side ore, compare d_us of spikes vs barriers in the same game
    print()
    tot = Counter()
    for g in games:
        sp = [it for it in g["items"] if it.get("side") == "us" and it["kind"] == "spike"]
        ba = [it for it in g["items"] if it.get("side") == "us" and it["kind"] == "barrier"]
        if sp and ba:
            ms = sum(i["du"] for i in sp) / len(sp)
            mb = sum(i["du"] for i in ba) / len(ba)
            tot["both"] += 1
            tot["spike_nearer_us" if ms < mb else ("barrier_nearer_us" if mb < ms else "tie")] += 1
    print("games with both spike and barrier on/next to our-side ore:", dict(tot))
    # package test: same ore cluster, spike(s) and barrier(s) within 30 rounds of each other
    pk = Counter()
    for g in games:
        byc = defaultdict(list)
        for it in g["items"]:
            if it["kind"] in ("spike", "barrier"):
                byc[it["cluster"]].append(it)
        for c, xs in byc.items():
            sp = [i for i in xs if i["kind"] == "spike"]
            ba = [i for i in xs if i["kind"] == "barrier"]
            for s_ in sp:
                bb = [b for b in ba if abs(b["r"] - s_["r"]) <= 30]
                if not bb:
                    continue
                ts = tilt(s_, g["cores"], g["seat"])
                tb = sum(tilt(b, g["cores"], g["seat"]) for b in bb) / len(bb)
                k = "spike_toward_us" if ts < tb - 0.25 else ("barrier_toward_us" if tb < ts - 0.25 else "level")
                pk[k] += 1
                print("  package", g["map"], g["seat"], g["gid"][:8] + g["gid"][-2:], "c%d" % c, "spike r%d %s tilt %.1f" % (
                    s_["r"], (s_["x"], s_["y"]), ts), "barriers", [(b["r"], b["x"], b["y"]) for b in bb],
                    "tilt %.1f" % tb, k, "side", s_["side"])
    print("spike+barrier packages on one ore cluster (<=30 rounds apart):", dict(pk))
    # distinct deny tiles on OUR-side ore (deduped games): how often, when, vs our first arrival, how long it stood
    print()
    print("%-10s %s %-4s %-9s %3s %5s %6s %5s %5s %5s %5s %5s %5s" % (
        "map", "s", "kind", "tile", "n", "r_med", "near_m", "first", "life", "selfD", "thrwn", "ourH", "oppH"))
    tiles = defaultdict(list)
    for it in rows:
        if it["side"] == "us":
            tiles[(it["map"], it["seat"], it["kind"], it["x"], it["y"])].append(it)
    for k in sorted(tiles, key=lambda k: (k[0], k[1], -len(tiles[k]))):
        xs = tiles[k]
        n = len({i["gid"] for i in xs})
        if n < 2:
            continue
        med = lambda v: sorted(v)[len(v) // 2] if v else None  # noqa: E731
        first = sum(1 for i in xs if i["our_first_near"] is None or i["our_first_near"] > i["r"])
        life = med([(i["died"] if i["died"] is not None else 1000) - i["r"] for i in xs])
        selfd = sum(1 for i in xs if i["died"] is not None and i["hp_min"] == i["max_hp"])
        thr = sum(1 for i in xs if i["b_thrown"] is not None)
        ourh = sum(1 for i in xs if i["our_harv"] is not None and i["our_harv"] > i["r"])
        opph = sum(1 for i in xs if i["own_harv_after"] is not None)
        print("%-10s %s %-4s %-9s %3d %5s %6s %2d/%-2d %5s %5d %5d %5d %5d" % (
            k[0], k[1], k[2][:4], "(%d,%d)" % (k[3], k[4]), n, med([i["r"] for i in xs]),
            med([i["our_first_near"] for i in xs if i["our_first_near"] is not None]), first, len(xs), life, selfd,
            thr, ourh, opph))
    if detail:
        for it in sorted(rows, key=lambda i: (i["seat"], i["gid"], i["r"])):
            if it["map"] != detail:
                continue
            print(it["gid"], it["seat"], "W" if it["res"] == 1.0 else "L", "r%-3d" % it["r"], it["kind"][:3],
                  (it["x"], it["y"]), "on" if it["on_ore"] else "adj", "ore", tuple(it["ore"]), it["ore_t"],
                  "c%d" % it["cluster"], "du", it["du"], "dt", it["dt"], it["side"], "near", it["our_first_near"],
                  "died", it["died"], "hits", it["our_hits"], "bld", it["b_born"], "thr", it["b_thrown"],
                  "own_h", it["own_harv_after"], "our_h", it["our_harv"])


if __name__ == "__main__":
    main()
