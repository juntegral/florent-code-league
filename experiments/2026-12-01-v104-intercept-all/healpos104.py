"""v104: where do the enemy healers stand when they mend a building in our half, and how long do they stay (server losses
with heals from heal104.py's output). Per builder_heal of an enemy builder on a tile that holds an enemy building in our
half: the healer's r^2 to our core's top-left tile (the tile icpt.py measures from, b.core_xy()), and the stands (same
healer, same tile, heals no more than 4 rounds apart) with their length in rounds.
  python3 -I healpos104.py HEAL.jsonl [--par N] [--cell MAP:SEAT]"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402

R = "/tmp/claude-0/-home-user-florent-code-league/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent/replays"


def one(d):
    rp = D.read_replay("%s/%s.replay26" % (R, d["gid"]))
    us = d["seat"]
    th = "B" if us == "A" else "A"
    cen, tl = {}, {}
    for c in rp.get("map", {}).get("cores", []):
        x, y = D._pos(c.get("position"))
        t = D.team_name(c.get("team", 0))
        cen[t] = (x + 0.5, y + 0.5)
        tl[t] = (x, y)
    ents, pos, occ = {}, {}, {}
    out = []
    stands = {}
    ended = []
    for r, turn in enumerate(rp.get("turns", [])):
        for u in turn.get("updates", []):
            if "place_entity" in u:
                e = u["place_entity"].get("entity", {})
                k = D._kind_of(e)
                if k is None:
                    continue
                x, y = D._pos(e.get("position"))
                ents[e["id"]] = (D.team_name(e.get("team", 0)), k)
                pos[e["id"]] = (x, y)
                if k not in ("builder_bot", "core"):
                    occ[(x, y)] = e["id"]
            elif "move_builder_bot" in u:
                m = u["move_builder_bot"]
                if m.get("id") in pos:
                    pos[m["id"]] = D._pos(m.get("to"))
            elif "remove_entity" in u:
                i = u["remove_entity"].get("id", 0)
                e = ents.pop(i, None)
                p = pos.pop(i, None)
                if p and occ.get(p) == i:
                    del occ[p]
            elif "builder_heal" in u:
                h = u["builder_heal"]
                bid = h.get("id")
                if ents.get(bid, ("",))[0] != th or bid not in pos:
                    continue
                tx, ty = D._pos(h.get("target"))
                b = occ.get((tx, ty))
                if b is None or ents.get(b, ("",))[0] != th:
                    continue
                du = (tx + .5 - cen[us][0]) ** 2 + (ty + .5 - cen[us][1]) ** 2
                dt = (tx + .5 - cen[th][0]) ** 2 + (ty + .5 - cen[th][1]) ** 2
                if du >= dt:
                    continue
                hx, hy = pos[bid]
                r2 = (hx - tl[us][0]) ** 2 + (hy - tl[us][1]) ** 2
                out.append(r2)
                k = (bid, hx, hy)
                s = stands.get(k)
                if s and r - s[1] <= 4:
                    s[1] = r
                else:
                    if s:
                        ended.append(s)
                    stands[k] = [r, r, r2]
    ended += list(stands.values())
    return {"gid": d["gid"], "map": d["map"], "seat": us, "r2": out, "stand_len": [s[1] - s[0] + 1 for s in ended],
            "stand_r2": [s[2] for s in ended]}


def main():
    rows = [json.loads(x) for x in open(sys.argv[1])]
    rows = [d for d in rows if d["steps"] and not d["us_w"]]
    if "--cell" in sys.argv:                      # one map and seat, e.g. --cell sognefjord:B
        m, st = sys.argv[sys.argv.index("--cell") + 1].split(":")
        rows = [d for d in rows if d["map"] == m and d["seat"] == st]
    par = int(sys.argv[sys.argv.index("--par") + 1]) if "--par" in sys.argv else 2
    allr2, lens, sr2 = [], [], []
    with ProcessPoolExecutor(par) as ex:
        for d in ex.map(one, rows, chunksize=4):
            allr2 += d["r2"]
            lens += d["stand_len"]
            sr2 += d["stand_r2"]
    n = len(allr2)
    allr2.sort()
    st = sorted(zip(lens, sr2))
    lens = [x for x, _ in st]
    sr2 = [q for _, q in st]
    print("losses with heals in our half: %d games, heal steps by an enemy builder on an enemy building: %d" % (len(rows), n))
    if n:
        print("healer r^2 to my core tile per heal step: p25 %d p50 %d p75 %d p90 %d | <= 50: %.0f%% | <= 98: %.0f%%" % (
            allr2[n // 4], allr2[n // 2], allr2[3 * n // 4], allr2[9 * n // 10], 100.0 * sum(x <= 50 for x in allr2) / n,
            100.0 * sum(x <= 98 for x in allr2) / n))
        m = len(lens)
        print("stands (same healer, same tile, heals <= 4 rounds apart): %d | rounds p25 %d p50 %d p75 %d | stands >= 8 "
              "rounds: %d, of them within r^2 98: %d, within r^2 50: %d" % (
                  m, lens[m // 4], lens[m // 2], lens[3 * m // 4], sum(x >= 8 for x in lens),
                  sum(1 for x, q in zip(lens, sr2) if x >= 8 and q <= 98), sum(1 for x, q in zip(lens, sr2) if x >= 8 and q <= 50)))


if __name__ == "__main__":
    main()
