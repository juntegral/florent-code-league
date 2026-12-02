"""v137: tables from bcount.py output.

Usage: python3 -I table.py BC.jsonl [MAPCLASS.json]
Prints (1) builders alive over time, per opponent team and per map class, ours vs theirs (medians and means);
(2) spawns / deaths; (3) builder-round shares by phase; (4) relation to win/loss and Ti collected.
"""
import collections
import json
import os
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
R_AT = ("10", "50", "100", "200", "400", "700")
CATS = ("eco", "defh", "offa", "heal", "atk", "walk", "still", "idle20")


def mapclass():
    p = os.path.join(ROOT, "experiments", "2026-12-01-mapclass", "mapclass.json")
    try:
        d = json.load(open(p))
    except (OSError, ValueError):
        return {}
    if isinstance(d, dict) and "maps" in d:
        d = d["maps"]
    out = {}
    if isinstance(d, dict):
        for k, v in d.items():
            out[k] = v.get("class") if isinstance(v, dict) else v
    elif isinstance(d, list):
        for v in d:
            out[v.get("map") or v.get("name")] = v.get("class")
    return out


def fmt(xs):
    xs = [x for x in xs if x is not None]
    if not xs:
        return "-"
    return "%.1f" % st.mean(xs)


def alive_rows(G, key):
    groups = collections.defaultdict(list)
    for g in G:
        groups[key(g)].append(g)
    print("| group | n (W) | " + " | ".join("r%s us/op" % r for r in R_AT) + " | max us/op | home150 us/op |")
    print("|---|---|" + "---|" * (len(R_AT) + 2))
    for k in sorted(groups, key=str):
        gs = groups[k]
        w = sum(1 for g in gs if g["result"] == 1.0)
        cells = []
        for r in R_AT:
            cells.append("%s / %s" % (fmt([g["us"]["alive"][r] for g in gs]), fmt([g["op"]["alive"][r] for g in gs])))
        cells.append("%s / %s" % (fmt([g["us"]["max_alive"] for g in gs]), fmt([g["op"]["max_alive"] for g in gs])))
        cells.append("%s / %s" % (fmt([g["us"]["home150"] for g in gs]), fmt([g["op"]["home150"] for g in gs])))
        print("| %s | %d (%d) | %s |" % (k, len(gs), w, " | ".join(cells)))


def spawn_rows(G, key):
    groups = collections.defaultdict(list)
    for g in G:
        groups[key(g)].append(g)
    print("| group | n | spawns ≤r10 us/op | spawns r11–150 us/op | spawns r150+ us/op | deaths killed us/op | "
          "gone (cull/sd) us/op | mine+pit us/op | first 5th builder us/op |")
    print("|---|---|---|---|---|---|---|---|---|")
    for k in sorted(groups, key=str):
        gs = groups[k]

        def m(side, f):
            return fmt([f(g[side]) for g in gs])

        def fifth(t):
            # round at which the team had spawned its 5th builder (None -> not within the game)
            s = t["spawns"]
            return s[4] if len(s) >= 5 else None
        cells = [
            "%s / %s" % (m("us", lambda t: sum(1 for s in t["spawns"] if s <= 10)), m("op", lambda t: sum(1 for s in t["spawns"] if s <= 10))),
            "%s / %s" % (m("us", lambda t: sum(1 for s in t["spawns"] if 10 < s <= 150)), m("op", lambda t: sum(1 for s in t["spawns"] if 10 < s <= 150))),
            "%s / %s" % (m("us", lambda t: sum(1 for s in t["spawns"] if s > 150)), m("op", lambda t: sum(1 for s in t["spawns"] if s > 150))),
            "%s / %s" % (m("us", lambda t: sum(1 for d in t["deaths"] if d[1] == "killed")), m("op", lambda t: sum(1 for d in t["deaths"] if d[1] == "killed"))),
            "%s / %s" % (m("us", lambda t: sum(1 for d in t["deaths"] if d[1] == "gone")), m("op", lambda t: sum(1 for d in t["deaths"] if d[1] == "gone"))),
            "%s / %s" % (m("us", lambda t: sum(1 for d in t["deaths"] if d[1] in ("mine", "pit"))), m("op", lambda t: sum(1 for d in t["deaths"] if d[1] in ("mine", "pit")))),
        ]
        f_us = [fifth(g["us"]) for g in gs]
        f_op = [fifth(g["op"]) for g in gs]
        cells.append("%s (%d/%d) / %s (%d/%d)" % (fmt(f_us), sum(1 for x in f_us if x is not None), len(gs),
                                                  fmt(f_op), sum(1 for x in f_op if x is not None), len(gs)))
        print("| %s | %d | %s |" % (k, len(gs), " | ".join(cells)))


def act_rows(G, key):
    groups = collections.defaultdict(list)
    for g in G:
        groups[key(g)].append(g)
    print("| group | phase | builder-rounds per game us/op | " + " | ".join("%s %% us/op" % c for c in CATS) + " |")
    print("|---|---|---|" + "---|" * len(CATS))
    for k in sorted(groups, key=str):
        gs = groups[k]
        for ph in ("open", "mid", "late", "end"):
            tot = {}
            share = {}
            for side in ("us", "op"):
                c = collections.Counter()
                for g in gs:
                    c.update(g[side]["act"][ph])
                n = sum(v for kk, v in c.items() if kk != "idle20")
                tot[side] = n / len(gs)
                share[side] = {cc: (100.0 * c[cc] / n if n else None) for cc in CATS}
            if not tot["us"] and not tot["op"]:
                continue
            cells = ["%.0f / %.0f" % (tot["us"], tot["op"])]
            for cc in CATS:
                a, b = share["us"][cc], share["op"][cc]
                cells.append("%s / %s" % ("-" if a is None else "%.0f" % a, "-" if b is None else "%.0f" % b))
            print("| %s | %s | %s |" % (k, ph, " | ".join(cells)))


def econ_rows(G, key):
    groups = collections.defaultdict(list)
    for g in G:
        groups[key(g)].append(g)
    print("| group | n | W | stock r50/100/200 us | stock r50/100/200 op | Ti collected r200 us/op | at end us/op | "
          "rounds stock≥500 us/op |")
    print("|---|---|---|---|---|---|---|---|")
    for k in sorted(groups, key=str):
        gs = groups[k]
        w = sum(1 for g in gs if g["result"] == 1.0)
        cells = []
        for side in ("us", "op"):
            cells.append("/".join(fmt([g[side]["ti"][r] for g in gs]).split(".")[0] for r in ("50", "100", "200")))
        cells.append("%s / %s" % (fmt([g["us"]["tic"]["200"] for g in gs]), fmt([g["op"]["tic"]["200"] for g in gs])))
        cells.append("%s / %s" % (fmt([g["us"]["tic_end"] for g in gs]), fmt([g["op"]["tic_end"] for g in gs])))
        cells.append("%s / %s" % (fmt([g["us"]["stock500"] for g in gs]), fmt([g["op"]["stock500"] for g in gs])))
        print("| %s | %d | %d | %s |" % (k, len(gs), w, " | ".join(cells)))


def siege_rows(G, key):
    groups = collections.defaultdict(list)
    for g in G:
        groups[key(g)].append(g)
    print("| group | n | short rounds us/op | short & affordable us/op | siege rounds us/op | siege & rich us/op | "
          "rich: builders alive us/op | rich & 6+ alive us/op | games with rich siege ≥ 30 us |")
    print("|---|---|---|---|---|---|---|---|---|")
    for k in sorted(groups, key=str):
        gs = groups[k]

        def s(side, f):
            return sum(f(g[side]) for g in gs)
        ra_us = s("us", lambda t: t["siege_rich_alive"]) / max(1, s("us", lambda t: t["siege_rich"]))
        ra_op = s("op", lambda t: t["siege_rich_alive"]) / max(1, s("op", lambda t: t["siege_rich"]))
        print("| %s | %d | %d / %d | %d / %d | %d / %d | %d / %d | %.1f / %.1f | %d / %d | %d |" % (
            k, len(gs), s("us", lambda t: t["short"]), s("op", lambda t: t["short"]),
            s("us", lambda t: t["short_afford"]), s("op", lambda t: t["short_afford"]),
            s("us", lambda t: t["siege"]), s("op", lambda t: t["siege"]),
            s("us", lambda t: t["siege_rich"]), s("op", lambda t: t["siege_rich"]), ra_us, ra_op,
            s("us", lambda t: t["siege_capped"]), s("op", lambda t: t["siege_capped"]),
            sum(1 for g in gs if g["us"]["siege_rich"] >= 30)))


def main():
    G = [json.loads(l) for l in open(sys.argv[1])]
    mc = mapclass()
    print("games", len(G), "maps with class", len(mc))
    by_opp = lambda g: g["opp"]  # noqa: E731
    by_cls = lambda g: mc.get(g["map"], "?")  # noqa: E731
    by_res = lambda g: "W" if g["result"] == 1.0 else "L"  # noqa: E731
    by_map_seat = lambda g: "%s %s" % (g["map"], g["seat"])  # noqa: E731
    for title, f in (("opponent", by_opp), ("map class", by_cls), ("our result", by_res), ("map seat", by_map_seat)):
        print("\n## alive by", title)
        alive_rows(G, f)
    for title, f in (("opponent", by_opp), ("our result", by_res)):
        print("\n## spawns/deaths by", title)
        spawn_rows(G, f)
    for title, f in (("opponent", by_opp), ("our result", by_res)):
        print("\n## activity by", title)
        act_rows(G, f)
    for title, f in (("opponent", by_opp), ("our result", by_res), ("map seat", by_map_seat)):
        print("\n## short and siege by", title)
        siege_rows(G, f)
    for title, f in (("opponent", by_opp), ("map class", by_cls), ("our result", by_res)):
        print("\n## economy by", title)
        econ_rows(G, f)


if __name__ == "__main__":
    main()
