"""Event lines behind read.md (A3 reading of three v6 losses vs the top five).

Usage: python3 -I experiments/2026-11-20-v5b-transfer/read_events.py SERVER_GAMES_JSONL WORKDIR
  WORKDIR holds <tag>.dec.json (tools/replay/decode.py --entities) and <tag>.series.json
  (tools/replay/graphfeat.py --team A --series --every 1); missing ones are made here from the replay paths
  in SERVER_GAMES_JSONL. Only set "top5" games are listed there (measure.md); nothing else is opened.
"""
import collections
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))


def selection(rows):
    """Rule: among version-6 losses, gap = (our spikes built + our heals on our spikes) - enemy spikes killed by
    our spikes. Per opponent keep the loss with the largest gap; take the three opponents whose kept gap is largest."""
    best = {}
    print("== 1. selection (v6 losses)")
    print("   opponent      map       built heal kill_spk  gap  end  match g")
    for r in rows:
        if r["version"] != 6 or r["won"]:
            continue
        u = r["spikes"]["us"]
        kill = u["killed_by_my_spikes"].get("spike", 0)
        gap = u["spikes_built"] + u["heals_on_own_spike"] - kill
        print(f"   {r['opponent']:13s} {r['map']:9s} {u['spikes_built']:5d} {u['heals_on_own_spike']:4d} {kill:8d} "
              f"{gap:4d} {r['end_round']:4d}  {r['match_id'][:8]} {r['game']}")
        if r["opponent"] not in best or gap > best[r["opponent"]][0]:
            best[r["opponent"]] = (gap, r)
    top = sorted(best.values(), key=lambda t: -t[0])[:3]
    print("   picked:", [(t[1]["opponent"], t[1]["map"], t[0]) for t in top])
    return [t[1] for t in top]


def ensure(tag, replay, work):
    dec, ser = os.path.join(work, tag + ".dec.json"), os.path.join(work, tag + ".series.json")
    if not os.path.exists(dec):
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools/replay/decode.py"), replay, "--out", dec,
                        "--entities"], check=True)
    if not os.path.exists(ser):
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools/replay/graphfeat.py"), replay, "--team", "A",
                        "--series", "--every", "1", "--out", ser], check=True)
    return json.load(open(dec)), json.load(open(ser))


def econ(d, s):
    rs = d["rounds"]
    fin = rs[-1]["A"]["titanium_collected"]
    flat = next(r["r"] for r in rs if r["A"]["titanium_collected"] == fin)

    def rate(a, b):
        return round((rs[b]["A"]["titanium_collected"] - rs[a]["A"]["titanium_collected"]) / (b - a), 2)
    print(f"   A Ti collected final {fin} (first reached r{flat}); B final {rs[-1]['B']['titanium_collected']}")
    print(f"   A Ti/round 50-110 {rate(50, 110)}, 140-400 {rate(140, 400)}, 400-999 {rate(400, 999)}")
    print("   Ti collected A/B by 50 to r200:", [(r["r"], r["A"]["titanium_collected"], r["B"]["titanium_collected"]) for r in rs if r["r"] % 50 == 0 and r["r"] <= 200])
    print("   A stored Ti by 100:", [(r["r"], r["A"]["titanium"]) for r in rs if r["r"] % 100 == 0])
    print("   A builders by 100:", [(r["r"], r["A"]["kinds"].get("builder_bot")) for r in rs if r["r"] % 100 == 0])
    print("   graphfeat firsts:", s["firsts"])
    print("   conn (r, connected, harvesters) by 50:", [(x["r"], x["conn"], x["harv"]) for x in s["rows"] if x["r"] % 50 == 0])
    print("   max conn after r300:", max(x["conn"] for x in s["rows"] if x["r"] > 300))


def events(d, lo, hi, tiles, kinds=("place", "damage", "remove", "fire", "build_action", "attack")):
    for e in d["events"]:
        if not (lo <= e[0] <= hi) or e[1] not in kinds:
            continue
        if e[1] in ("damage", "remove", "place"):
            t = {(e[5], e[6])}
        elif e[1] == "fire":
            t = {(e[4], e[5]), (e[6], e[7])}
        else:
            t = {(e[-4], e[-3]), (e[-2], e[-1])}
        if t & tiles:
            print("   ", e)


def lifetimes(d, kinds, box):
    (x0, y0, x1, y1) = box
    for L in sorted(d["lifetimes"], key=lambda L: L["born"]):
        if L["kind"] in kinds and x0 <= L["x"] <= x1 and y0 <= L["y"] <= y1:
            print(f"    {L['team']} {L['kind']:8s} ({L['x']},{L['y']}) born {L['born']} died {L['died']}")


def heals(d):
    for t in "AB":
        c = collections.Counter((e[6], e[7]) for e in d["events"] if e[1] == "heal" and e[3] == t)
        print(f"   {t} heal targets (tile, n):", c.most_common(6))


def duel(d, lo, hi, ours, theirs):
    out = collections.Counter()
    for e in d["events"]:
        if not (lo <= e[0] <= hi):
            continue
        if e[1] == "damage" and (e[5], e[6]) in ours + theirs:
            out[f"dmg_taken {e[3]} {(e[5], e[6])}"] += -e[7]
        if e[1] == "heal" and (e[6], e[7]) in ours + theirs:
            out[f"heals {e[3]} {(e[6], e[7])}"] += 1
    print(f"   duel r{lo}-{hi}:", dict(sorted(out.items())))


def main():
    rows = [json.loads(l) for l in open(sys.argv[1])]
    work = sys.argv[2]
    os.makedirs(work, exist_ok=True)
    picked = selection(rows)
    tags = {"O(1)": "o1", "Merch Trader": "merch", "Cookie SE": "cookie"}
    for r in picked:
        tag = tags[r["opponent"]]
        d, s = ensure(tag, r["replay"], work)
        print(f"\n== {r['opponent']} {r['map']} {r['match_id']} game {r['game']} (we are A)")
        econ(d, s)
        heals(d)
        if tag == "merch":
            print("   -- trunk cut r104-113")
            events(d, 104, 113, {(4, 2), (5, 2), (6, 2), (5, 3), (4, 4), (4, 5)})
            print("   -- B placements near our core r113-190")
            for e in d["events"]:
                if e[1] == "place" and e[3] == "B" and 113 <= e[0] <= 190 and max(e[5], e[6]) <= 6:
                    print("   ", e)
            print("   -- turrets/barriers within x,y<=8")
            lifetimes(d, ("spike", "barrier", "gunner", "sentinel", "launcher"), (0, 0, 8, 8))
            duel(d, 62, 112, [(4, 5)], [(4, 4)])
            print("   -- A heals r104-113:", [e for e in d["events"] if e[1] == "heal" and e[3] == "A" and 104 <= e[0] <= 113])
            print("   -- A conveyors placed r104-113:", [(e[0], e[5], e[6]) for e in d["events"] if e[1] == "place" and e[3] == "A" and e[4] == "conveyor" and 104 <= e[0] <= 113])
            duel(d, 581, 633, [(3, 2)], [(4, 1)])
        if tag == "o1":
            print("   -- trunk cut r110-137")
            events(d, 110, 137, {(3, 6), (3, 7), (3, 8), (2, 5), (3, 5), (4, 5), (6, 9), (7, 9), (8, 9), (9, 9),
                                 (9, 8), (7, 10), (4, 7)})
            print("   -- spikes x<=9, y<=10")
            lifetimes(d, ("spike", "gunner"), (0, 0, 9, 10))
            duel(d, 203, 263, [(5, 7)], [(4, 7)])
        if tag == "cookie":
            print("   -- A harvesters")
            print("   ", [(e[0], e[5], e[6]) for e in d["events"] if e[1] == "place" and e[4] == "harvester" and e[3] == "A"])
            print("   ", [(e[0], "remove", e[5], e[6]) for e in d["events"] if e[1] == "remove" and e[4] == "harvester" and e[3] == "A"])
            for (lo, hi, xy) in [(55, 65, (5, 1)), (70, 79, (11, 11)), (205, 217, (15, 7)), (236, 254, (11, 1)), (410, 423, (1, 5))]:
                print(f"   -- harvester {xy} r{lo}-{hi}")
                events(d, lo, hi, {xy}, kinds=("place", "damage", "remove", "fire"))
            hv = [(55, 65, (5, 1)), (70, 79, (11, 11)), (205, 217, (15, 7)), (236, 254, (11, 1)), (410, 423, (1, 5))]
            print("   -- A heals on those harvesters in those windows:",
                  [e for e in d["events"] if e[1] == "heal" and e[3] == "A" and any(lo <= e[0] <= hi and (e[6], e[7]) == xy for lo, hi, xy in hv)])
            print("   -- B spikes that killed them, and our spikes near")
            lifetimes(d, ("spike",), (0, 0, 16, 13))
            print("   -- A builders placed:", [(e[0], e[5], e[6]) for e in d["events"] if e[1] == "place" and e[4] == "builder_bot" and e[3] == "A"])
            print("   -- B builders placed:", sum(1 for e in d["events"] if e[1] == "place" and e[4] == "builder_bot" and e[3] == "B"))


if __name__ == "__main__":
    main()
