"""v137: the last rounds of our core-destroyed losses: could more builders (healers) have been bought?

Usage: python3 -I siege.py GAMES.json REPLAY_DIR [WINDOW=60]
Per game where our core was destroyed: over the last WINDOW rounds, our builders alive (mean, max), builders within
d^2 <= 8 of the core (CORE_ACTION_RADIUS_SQ, where a heal of the core reaches), our heals on the core per round, the
damage the core took per round, our stock (mean, min) and the builder cost (floor(30 x scale), scale from the standing
entities), and the first round from which the core lost HP for good (last full-HP round + 1).
A heal gives 4 HP for 1 Ti (HEAL_AMOUNT, BUILDER_BOT_HEAL_COST), one per builder per round.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402


def cost(kd):
    sc = 1.0 + 0.01 * sum(kd.get(k, 0) for k in ("conveyor", "splitter", "barrier", "mine")) + \
        0.05 * kd.get("harvester", 0) + 0.1 * sum(kd.get(k, 0) for k in ("launcher", "spike")) + \
        0.2 * sum(kd.get(k, 0) for k in ("builder_bot", "gunner", "sentinel"))
    return int(30 * sc)


def main():
    games, rep = sys.argv[1], sys.argv[2]
    W = int(sys.argv[3]) if len(sys.argv) > 3 else 60
    print("| game | map seat | opp | end | alive mean/max | near core mean | heals on core /r | core HP drop /r (net) | "
          "stock mean/min | builder cost | lost HP from | enemy builders near core mean |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for g in json.load(open(games)):
        if g["result"] != 0.0 or g["cond"] != "core_destroyed":
            continue
        p = os.path.join(rep, "%s_game_%s.replay26" % (g["match_id"], g["game"]))
        if not os.path.exists(p):
            continue
        try:
            d = D.decode(p, with_entities=True)
        except Exception:  # noqa: BLE001
            continue
        tm = g["seat"]
        T = len(d["rounds"])
        cores = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
        cx, cy = cores[tm]
        core_tiles = [(cx + a, cy + b) for a in (0, 1) for b in (0, 1)]
        r0 = max(0, T - W)
        rows = d["rounds"][r0:T]
        alive = [rw[tm]["kinds"].get("builder_bot", 0) for rw in rows]
        stock = [rw[tm]["titanium"] for rw in rows]
        cst = [cost(rw[tm]["kinds"]) for rw in rows]
        heals = sum(1 for e in d["events"] if e[1] == "heal" and e[3] == tm and e[0] >= r0 and
                    (e[6], e[7]) in core_tiles)
        hp = [d["rounds"][r][tm]["core_hp"] for r in range(max(0, r0 - 1), T)]
        dmg = sum(max(0, a - b) for a, b in zip(hp, hp[1:]))    # HP drops round to round (net of heals that round)
        full = [rw["r"] for rw in d["rounds"] if rw[tm]["core_hp"] >= 500]
        lost_from = (full[-1] + 1) if full else 0
        life = [x for x in d["lifetimes"] if x["kind"] == "builder_bot"]
        near = 0
        en = 0
        for r in range(r0, T):
            for x in life:
                if x["born"] > r or (x["died"] is not None and x["died"] <= r):
                    continue
                px, py = x["x"], x["y"]
                for q in x.get("path", []):
                    if q[0] > r:
                        break
                    px, py = q[1], q[2]
                dd = min((px - a) ** 2 + (py - b) ** 2 for a, b in core_tiles)
                if x["team"] == tm and dd <= 8:
                    near += 1
                elif x["team"] != tm and dd <= 36:
                    en += 1
        n = max(1, T - r0)
        print("| %s g%s | %s %s | %s | %d | %.1f/%d | %.1f | %.2f | %.1f | %.0f/%d | %.0f | %d | %.1f |" % (
            g["match_id"][:8], g["game"], g["map"], tm, g["opp"], T, sum(alive) / n, max(alive), near / n,
            heals / n, dmg / n, sum(stock) / n, min(stock), sum(cst) / n, lost_from, en / n))


if __name__ == "__main__":
    main()
