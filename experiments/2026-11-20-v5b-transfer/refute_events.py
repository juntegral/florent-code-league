"""Event lines behind refute.md (A4-style review of read.md's three diagnoses and of measure.md's main conclusion).

Usage: python3 -I experiments/2026-11-20-v5b-transfer/refute_events.py SERVER_GAMES_JSONL WORKDIR
  Opens only the nine replays of the three read.md pairs (O(1) dovre, Merch Trader hallands, Cookie SE dovre; v3 run 1,
  v3 run 2, v6), each checked against ops/challenges.jsonl (set "top5", one of the seven dissectable maps) and
  graphfeat.refuse_holdout before it is opened. WORKDIR gets <tag>.dec.json (decode.py --entities),
  <tag>.<team>.series.json (graphfeat --series --every 1) and <tag>_<round>.json (graphfeat --round).
"""
import collections
import json
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import graphfeat  # noqa: E402

MAPS7 = {"senja", "oresund", "fano", "dovre", "hallands", "tjorn", "heimaey"}
PAIRS = [("O(1)", "dovre"), ("Merch Trader", "hallands"), ("Cookie SE", "dovre")]


def top5_ids():
    ids = set()
    for line in open(os.path.join(ROOT, "ops", "challenges.jsonl")):
        r = json.loads(line)
        if r.get("set") == "top5" and r.get("match_id"):
            ids.add(r["match_id"])
    return ids


def run(cmd):
    subprocess.run([sys.executable, "-I"] + cmd, check=True, stdout=subprocess.DEVNULL)


def dec(g, work):
    p = os.path.join(work, g["tag"] + ".dec.json")
    if not os.path.exists(p):
        run([os.path.join(ROOT, "tools/replay/decode.py"), g["replay"], "--out", p, "--entities"])
    return json.load(open(p))


def series(g, team, work):
    p = os.path.join(work, f"{g['tag']}.{team}.series.json")
    if not os.path.exists(p):
        run([os.path.join(ROOT, "tools/replay/graphfeat.py"), g["replay"], "--team", team, "--series", "--every", "1",
             "--out", p])
    return json.load(open(p))


def at(g, team, r, work):
    p = os.path.join(work, f"{g['tag']}.{team}_{r}.json")
    if not os.path.exists(p):
        run([os.path.join(ROOT, "tools/replay/graphfeat.py"), g["replay"], "--team", team, "--round", str(r), "--out", p])
    return json.load(open(p))


def name(g):
    return f"{g['opponent']} {g['map']} v{g['version']} run{g['run']} (we {g['us']}, {g['tag'][:8]})"


def pairs_section(games, work):
    print("== A. same (opponent, map): v3 run1, v3 run2, v6. Columns per round: TiC us, TiC them, Ti stored us,")
    print("   builders alive us / them, harvesters us, connected us (graphfeat), territory share us")
    for g in games:
        d, us, th = dec(g, work), g["us"], g["them"]
        s = series(g, us, work)["rows"]
        res = d["result"]
        print(f"-- {name(g)} {res['win_condition']} winner {res['winner']} turns {res['turns']}")
        print(f"   final TiC us {res[('a' if us == 'A' else 'b') + '_titanium_collected']} them "
              f"{res[('a' if th == 'A' else 'b') + '_titanium_collected']}")
        print("   built us", res["built"][us], "| lost us", res["lost"][us])
        print("   firsts us", series(g, us, work)["firsts"])
        rs = d["rounds"]
        for t in (50, 75, 100, 125, 150, 200, 300, 400, 600, 998):
            if t >= len(rs):
                continue
            a, b, x = rs[t][us], rs[t][th], s[t]
            print(f"   r{t:<4d} TiC {a['titanium_collected']:5d} {b['titanium_collected']:5d}  stored {a['titanium']:5d}  "
                  f"bld {a['kinds'].get('builder_bot', 0)}/{b['kinds'].get('builder_bot', 0)}  harv {x['harv']:2d} "
                  f"conn {x['conn']}  share {x['share']}")
        ev = d["events"]
        print("   our harvester places", [(e[0], e[5], e[6]) for e in ev if e[1] == "place" and e[3] == us
                                          and e[4] == "harvester"][:16])
        print("   our harvester removes", [(e[0], e[5], e[6]) for e in ev if e[1] == "remove" and e[3] == us
                                           and e[4] == "harvester"][:12])
        print("   our builder spawns", [e[0] for e in ev if e[1] == "place" and e[3] == us and e[4] == "builder_bot"])
        below = sum(1 for x in s if x["share"] < 0.4)
        print(f"   rounds with territory share < 0.4: {below}/{len(s)}")


def flow_section(games, work):
    print("\n== B. graphfeat --round: connected chains and unconnected harvesters")
    want = {("O(1)", 6): (75, 100, 124, 135, 300, 600), ("O(1)", 3, 1): (75, 100, 200, 300, 400),
            ("Cookie SE", 6): (60, 72, 78, 100, 150, 250), ("Cookie SE", 3, 1): (60, 100, 150)}
    for g in games:
        key = (g["opponent"], g["version"]) if g["version"] == 6 else (g["opponent"], 3, g["run"])
        for r in want.get(key, ()):
            f = at(g, g["us"], r, work)
            fl = f["flow"]
            print(f"   {name(g)} r{r}: harv {fl['harvesters']} conn {fl['connected']} chains "
                  f"{[c['harvester_tiles'] for c in f['chains']]} unconnected {fl['unconnected_tiles']} "
                  f"ore_ti {f['frontier']['ore_ti']} share {f['frontier']['share']}")


def first_damage(games, work):
    print("\n== C. first enemy damage on our side (v6 games) and the enemy's first spikes")
    for g in games:
        if g["version"] != 6:
            continue
        d, us = dec(g, work), g["us"]
        dm = [e for e in d["events"] if e[1] == "damage" and e[3] == us]
        print(f"   {name(g)} first damage r{dm[0][0]}: {[(e[0], e[4], e[5], e[6]) for e in dm[:5]]}")
        print("     enemy spikes placed", [(e[0], e[5], e[6]) for e in d["events"] if e[1] == "place"
                                           and e[3] == g["them"] and e[4] == "spike"][:6])


def merch_section(games, work):
    print("\n== D. Merch hallands: the 8 tiles orthogonally next to our core, and our placements within 6 of it")
    for g in games:
        if g["opponent"] != "Merch Trader":
            continue
        d, us, th = dec(g, work), g["us"], g["them"]
        h = d["header"]
        cx, cy = [c for c in h["cores"] if c["team"] == us][0]["pos"]
        foot = {(cx + i, cy + j) for i in (0, 1) for j in (0, 1)}
        orth = sorted({(x + dx, y + dy) for (x, y) in foot for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))} - foot)
        orth = [p for p in orth if 0 <= p[0] < h["width"] and 0 <= p[1] < h["height"] and h["rows"][p[1]][p[0]] != "1"]
        lt = [e for e in d["lifetimes"] if e["kind"] != "builder_bot"]

        def occ(p, r):
            return [e["team"] + ":" + e["kind"] for e in lt if (e["x"], e["y"]) == p and e["born"] <= r
                    and (e["died"] is None or e["died"] > r)]
        print(f"-- {name(g)} core {(cx, cy)} entry tiles {orth}")
        for r in (100, 112, 130, 136, 150, 175, 200, 400):
            print(f"   r{r}", {f"{p[0]},{p[1]}": occ(p, r) for p in orth})
        near = lambda e: max(abs(e[5] - cx), abs(e[6] - cy)) <= 6  # noqa: E731
        print("   enemy spikes/barriers within 6 of our core", [(e[0], e[4], e[5], e[6]) for e in d["events"]
              if e[1] == "place" and e[3] == th and e[4] in ("spike", "barrier") and near(e)][:16])
        lo, hi = (100, 200) if g["version"] == 6 else (50, 160)
        print(f"   our placements within 6 of our core r{lo}-{hi}", [(e[0], e[4], e[5], e[6]) for e in d["events"]
              if e[1] == "place" and e[3] == us and lo <= e[0] <= hi and e[4] != "builder_bot" and near(e)])
        if g["version"] == 6:
            print("   v6 r130-152, our conveyors next to the core and what removed them:")
            for e in d["events"]:
                if not 130 <= e[0] <= 152:
                    continue
                if e[1] == "remove" and e[3] == us and near(e):
                    print("    ", e)
                elif e[1] == "fire" and e[2] == th and max(abs(e[6] - cx), abs(e[7] - cy)) <= 6:
                    print("    ", e)
                elif e[1] == "place" and e[3] == th and e[4] == "barrier" and near(e):
                    print("    ", e)


def cookie_section(games, work):
    print("\n== E. Cookie dovre v6: ore tiles, who stood next to them, what our builders did")
    for g in games:
        if g["opponent"] != "Cookie SE":
            continue
        d, us, th = dec(g, work), g["us"], g["them"]
        ev, lt = d["events"], d["lifetimes"]
        print(f"-- {name(g)}")
        for lo, hi in ((0, 40), (40, 70), (70, 100), (100, 150), (150, 250), (250, 400), (400, 700), (700, 1000)):
            if lo >= len(d["rounds"]):
                break
            c = collections.Counter(e[4] for e in ev if e[1] == "place" and e[3] == us and lo <= e[0] < hi)
            nh = sum(1 for e in ev if e[1] == "heal" and e[3] == us and lo <= e[0] < hi)
            nb = sum(1 for e in ev if e[1] == "build_action" and e[3] == us and lo <= e[0] < hi)
            print(f"   r{lo}-{hi}: placed {dict(c)} heals {nh} build_actions {nb} stored Ti at r{lo} {d['rounds'][lo][us]['titanium']}")
        if g["version"] != 6:
            continue
        for p in ((5, 1), (1, 5), (7, 15), (11, 1), (15, 7), (11, 11)):
            o = [(e["team"], e["kind"], e["born"], e["died"]) for e in lt if (e["x"], e["y"]) == p and e["kind"] != "builder_bot"]
            n = [((e["x"], e["y"]), e["kind"], e["born"], e["died"]) for e in lt if e["team"] == th and
                 e["kind"] in ("spike", "sentinel", "gunner") and max(abs(e["x"] - p[0]), abs(e["y"] - p[1])) <= 1]
            print(f"   ore {p}: occupants {o}; enemy spikes/turrets adjacent {n}")
        bs = [e for e in lt if e["kind"] == "builder_bot" and e["team"] == us and e["born"] < 10]

        def pos(b, r):
            last = None
            for t, x, y in b["path"]:
                if t > r:
                    break
                last = (x, y)
            return last
        for r in (100, 150, 200, 250, 300, 400):
            print(f"   r{r} our first four builders at {[pos(b, r) for b in bs]}")


def measure_section(rows):
    print("\n== F. measure.md checks (server_games.jsonl; v6 = version 6)")
    v6 = [x for x in rows if x["version"] == 6]
    L = []
    for x in v6:
        u = x["spikes"]["us"]
        lost = sum(u["spikes_lost"].values()) if isinstance(u["spikes_lost"], dict) else u["spikes_lost"]
        L.append((lost, u["killed_by_my_spikes"].get("spike", 0), x["opponent"], x["map"], u["spikes_built"]))
    L.sort(reverse=True)
    tot, totk = sum(t[0] for t in L), sum(t[1] for t in L)
    print(f"   v6 our spikes lost {tot}, enemy spikes killed by ours {totk}, ratio {totk / tot:.2f}")
    cum = 0
    for i, (a, b, o, m, bu) in enumerate(L[:5]):
        cum += a
        print(f"   {i + 1}. {o} {m}: lost {a} killed {b} built {bu}; cumulative share of losses {cum / tot:.2f}")
    for k in (1, 3):
        rest = L[k:]
        print(f"   ratio without the top {k} game(s): {sum(t[1] for t in rest)}/{sum(t[0] for t in rest)} = "
              f"{sum(t[1] for t in rest) / sum(t[0] for t in rest):.2f}")
    for v in (3, 6):
        g = [x for x in rows if x["version"] == v]
        sp = sum(x["spikes"]["us"]["builders_spawned"] for x in g) / len(g)
        print(f"   v{v}: builders spawned per game {sp:.2f} (4 at the start), games {len(g)}")
    # numbers quoted from summary.txt section 5 and 7 (paired means and SEs) -> differences between local and server
    for lab, (sm, ss), (lm, ls) in (("conn200 all", (-0.14, 0.14), (1.13, 0.47)), ("ti200 all", (29.86, 54.54), (105.36, 42.81)),
                                    ("conn200 war", (-0.17, 0.16), (1.37, 0.55)), ("ti200 war", (18.17, 63.52), (106.25, 50.10))):
        diff, se = lm - sm, math.hypot(ss, ls)
        print(f"   {lab}: local {lm:+} (SE {ls}) - server {sm:+} (SE {ss}) = {diff:+.2f}, SE {se:.2f}, z {diff / se:.2f}")
    # if the local gain had transferred in full (summary.txt section 7 r200 and section 2 ti200)
    print(f"   server v6 conn r200 1.97 + local gain 1.13 = {1.97 + 1.13:.2f} vs top five 6.60; "
          f"Ti r200 930.57 + 105.36 = {930.57 + 105.36:.0f} vs top five 1806.57")


def bound_section(games, work):
    print("\n== G. O(1) dovre v6: model upper bound if the three connected harvesters had stayed (rate r50-110 all game)")
    for g in games:
        if g["opponent"] == "O(1)" and g["version"] == 6:
            rs = dec(g, work)["rounds"]
            rate = (rs[110]["A"]["titanium_collected"] - rs[50]["A"]["titanium_collected"]) / 60
            base = rs[125]["A"]["titanium_collected"]
            print(f"   TiC r125 {base} + {rate:.2f}/round x {999 - 125} rounds = {base + rate * (999 - 125):.0f} "
                  f"vs O(1) final {rs[-1]['B']['titanium_collected']}")


def main():
    sg, work = sys.argv[1], sys.argv[2]
    os.makedirs(work, exist_ok=True)
    rows = [json.loads(line) for line in open(sg)]
    ok = top5_ids()
    games = []
    for opp, mp in PAIRS:
        for r in sorted([r for r in rows if (r["opponent"], r["map"]) == (opp, mp)], key=lambda r: (r["version"], r["run"])):
            assert r["match_id"] in ok and r["map"] in MAPS7, r["match_id"]
            graphfeat.refuse_holdout(r["replay"], r["map"])
            games.append(dict(r, tag=os.path.basename(r["replay"]).replace(".replay26", ""),
                              them="B" if r["us"] == "A" else "A"))
    pairs_section(games, work)
    flow_section(games, work)
    first_damage(games, work)
    merch_section(games, work)
    cookie_section(games, work)
    measure_section(rows)
    bound_section(games, work)


if __name__ == "__main__":
    main()
