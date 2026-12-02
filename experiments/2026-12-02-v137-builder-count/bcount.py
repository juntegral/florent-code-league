"""v137: builder count, spawns, deaths and what builders do, per team, from server replays.

Usage: python3 -I bcount.py GAMES.json REPLAY_DIR OUT.jsonl
One line per game: {gid, map, seat, opp, result(us), version, rounds, us: {...}, op: {...}}.

Per team:
  alive{r}     builders alive at r in R_AT (None after the game ended)
  spawns       spawn rounds (place events of builder_bot)
  deaths       [round, cause] with cause "killed" (took damage in the 3 rounds before) / "mine" / "pit" / "gone" (no damage:
               self-destruct or cull)
  home150      mean builders within d^2 <= 36 of the own core (core vision) over rounds 150..end
  ti{r}        stock at r; tic{r} titanium collected to r; tic_end
  act[phase]   builder-rounds by what the builder did that round:
                 eco   build action whose target became a harvester / conveyor / splitter
                 defh  build action of a turret / barrier / mine nearer my core than the enemy's
                 offa  build action of a turret / barrier / mine nearer the enemy core
                 heal  heal action;  atk  attack action
                 walk  moved, no action;  still  no move, no action
  stock500     rounds with stock >= 500 (from r50)
  wins         25-round windows [r0, alive, busy (>= 3 action rounds), min stock, harvesters, enemy builders near my core]
Phases: open 0-99, mid 100-299, late 300-599, end 600-999. Standard library only (tools/replay/decode.py).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402

R_AT = (10, 50, 100, 200, 400, 700)
PH = (("open", 0, 100), ("mid", 100, 300), ("late", 300, 600), ("end", 600, 1001))
ECO = ("harvester", "conveyor", "splitter")
DEF = ("gunner", "sentinel", "launcher", "spike", "barrier", "mine")


def phase(r):
    for n, a, b in PH:
        if a <= r < b:
            return n
    return "end"


def summarize(path, seat_us):
    d = D.decode(path, with_entities=True)
    T = len(d["rounds"])
    cores = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
    life = [e for e in d["lifetimes"] if e["kind"] == "builder_bot"]
    placed = {}
    for e in d["events"]:
        if e[1] == "place":
            placed[(e[0], e[3], e[5], e[6])] = e[4]
    dmg = {}
    mine_v, pit_v = set(), set()
    acts = {}   # (id, r) -> category
    for e in d["events"]:
        k = e[1]
        if k == "damage" and e[4] == "builder_bot":
            dmg.setdefault(e[2], []).append(e[0])
        elif k == "mine":
            mine_v.add(e[3])
        elif k == "pit_fall":
            pit_v.add(e[2])
        elif k == "build_action":
            r, bid, tm, tx, ty = e[0], e[2], e[3], e[6], e[7]
            kind = placed.get((r, tm, tx, ty))
            if kind is None:
                kind = placed.get((r + 1, tm, tx, ty))
            if kind in ECO:
                c = "eco"
            elif kind in DEF:
                oc = cores[tm]
                ec = cores["B" if tm == "A" else "A"]
                dm = (tx - oc[0]) ** 2 + (ty - oc[1]) ** 2
                de = (tx - ec[0]) ** 2 + (ty - ec[1]) ** 2
                c = "defh" if dm <= de else "offa"
            else:
                c = "eco"    # unknown target (place not seen): counted as a build
            acts.setdefault((bid, r), c)
        elif k == "heal":
            acts.setdefault((e[2], e[0]), "heal")
        elif k == "attack":
            acts.setdefault((e[2], e[0]), "atk")
    out = {}
    for tm in ("A", "B"):
        L = [x for x in life if x["team"] == tm]
        oc = cores[tm]
        alive = {}
        for ra in R_AT:
            if ra >= T:
                alive[ra] = None
                continue
            alive[ra] = sum(1 for x in L if x["born"] <= ra and (x["died"] is None or x["died"] > ra))
        deaths = []
        for x in L:
            if x["died"] is None:
                continue
            if x["id"] in mine_v:
                c = "mine"
            elif x["id"] in pit_v:
                c = "pit"
            elif any(x["died"] - 3 <= r <= x["died"] for r in dmg.get(x["id"], ())):
                c = "killed"
            else:
                c = "gone"
            deaths.append([x["died"], c])
        act = {n: {} for n, _, _ in PH}
        home_sum, home_n = 0, 0
        for x in L:
            end = x["died"] if x["died"] is not None else T
            path = {p[0]: (p[1], p[2]) for p in x.get("path", [])}
            pos = (x["x"], x["y"])
            run = []      # rounds of the current no-action stretch
            for r in range(x["born"] + 1, end + 1):
                if r == end or (x["id"], r) in acts:
                    if len(run) >= 20:
                        for rr in run:
                            a = act[phase(rr)]
                            a["idle20"] = a.get("idle20", 0) + 1
                    run = []
                    if r == end:
                        break
                else:
                    run.append(r)
                moved = r in path
                if moved:
                    pos = path[r]
                c = acts.get((x["id"], r)) or ("walk" if moved else "still")
                a = act[phase(r)]
                a[c] = a.get(c, 0) + 1
                if r >= 150 and (pos[0] - oc[0]) ** 2 + (pos[1] - oc[1]) ** 2 <= 36:
                    home_sum += 1
        home_n = max(0, T - 150)
        rows = d["rounds"]
        # 25-round windows: [r0, builders alive at r0, builders with >= 3 action rounds in the window, min stock,
        # harvesters at r0, enemy builders within d^2 <= 36 of my core at r0]
        wins = []
        eL = [x for x in life if x["team"] != tm]
        for r0 in range(0, T - 24, 25):
            al = [x for x in L if x["born"] <= r0 and (x["died"] is None or x["died"] > r0)]
            busy = 0
            for x in al:
                na = sum(1 for r in range(r0, r0 + 25) if (x["id"], r) in acts)
                busy += na >= 3
            ne = 0
            for x in eL:
                if x["born"] <= r0 and (x["died"] is None or x["died"] > r0):
                    p = (x["x"], x["y"])
                    for q in x.get("path", []):
                        if q[0] > r0:
                            break
                        p = (q[1], q[2])
                    ne += (p[0] - oc[0]) ** 2 + (p[1] - oc[1]) ** 2 <= 36
            wins.append([r0, len(al), busy, min(rw[tm]["titanium"] for rw in rows[r0:r0 + 25]),
                         rows[r0][tm]["kinds"].get("harvester", 0), ne])
        ti = {ra: rows[ra][tm]["titanium"] if ra < T else None for ra in R_AT}
        tic = {ra: rows[ra][tm]["titanium_collected"] if ra < T else None for ra in R_AT}
        s500 = sum(1 for row in rows[50:] if row[tm]["titanium"] >= 500)
        # short: rounds from r30 with fewer than 4 builders alive; afford: of those, stock >= builder cost + 10
        # (bots.reserve_ti) where cost = floor(30 x scale), scale from the standing entities (florent-docs.md:1395:
        # +1% conveyor/splitter/barrier/mine, +5% harvester, +10% launcher/spike, +20% builder/gunner/sentinel)
        spawned = set(x["born"] for x in L)
        short = afford = 0
        for r in range(30, T):
            kd = rows[r][tm]["kinds"]
            n_al = kd.get("builder_bot", 0)
            if n_al >= 4:
                continue
            short += 1
            sc = 1.0 + 0.01 * sum(kd.get(k, 0) for k in ("conveyor", "splitter", "barrier", "mine")) + \
                0.05 * kd.get("harvester", 0) + 0.1 * sum(kd.get(k, 0) for k in ("launcher", "spike")) + \
                0.2 * sum(kd.get(k, 0) for k in ("builder_bot", "gunner", "sentinel"))
            if rows[r][tm]["titanium"] >= int(30 * sc) + 10 and r not in spawned:
                afford += 1
        # siege: rounds whose core HP is below the HP 3 rounds before; rich: of those, stock >= 2 x builder cost + 40
        # (core_unit.target_builders' alarm condition); capped: of the rich, 6+ builders alive (bots.n_max = 6)
        siege = rich = capped = rich_alive = 0
        for r in range(3, T):
            if rows[r][tm]["core_hp"] >= rows[r - 3][tm]["core_hp"]:
                continue
            siege += 1
            kd = rows[r][tm]["kinds"]
            sc = 1.0 + 0.01 * sum(kd.get(k, 0) for k in ("conveyor", "splitter", "barrier", "mine")) + \
                0.05 * kd.get("harvester", 0) + 0.1 * sum(kd.get(k, 0) for k in ("launcher", "spike")) + \
                0.2 * sum(kd.get(k, 0) for k in ("builder_bot", "gunner", "sentinel"))
            if rows[r][tm]["titanium"] >= 2 * int(30 * sc) + 40:
                rich += 1
                rich_alive += kd.get("builder_bot", 0)
                capped += kd.get("builder_bot", 0) >= 6
        out["us" if tm == seat_us else "op"] = {
            "siege": siege, "siege_rich": rich, "siege_capped": capped, "siege_rich_alive": rich_alive,
            "short": short, "short_afford": afford,
            "alive": alive, "spawns": sorted(x["born"] for x in L), "deaths": sorted(deaths),
            "home150": round(home_sum / home_n, 2) if home_n else None, "ti": ti, "tic": tic,
            "tic_end": rows[-1][tm]["titanium_collected"], "act": act, "stock500": s500, "wins": wins,
            "max_alive": max(sum(1 for x in L if x["born"] <= r and (x["died"] is None or x["died"] > r))
                             for r in range(0, T, 5)),
        }
    out["rounds"] = T
    out["winner"] = d["result"]["winner"]
    return out


def main():
    games, rep, outp = sys.argv[1], sys.argv[2], sys.argv[3]
    done = set()
    if os.path.exists(outp):
        for line in open(outp):
            done.add(json.loads(line)["gid"])
    with open(outp, "a") as f:
        for g in json.load(open(games)):
            if g["gid"] in done:
                continue
            p = os.path.join(rep, "%s_game_%s.replay26" % (g["match_id"], g["game"]))
            if not os.path.exists(p):
                continue
            try:
                s = summarize(p, g["seat"])
            except Exception as e:  # noqa: BLE001
                print("ERR", g["gid"], e)
                continue
            s.update({k: g[k] for k in ("gid", "map", "seat", "opp", "result", "version", "cond")})
            f.write(json.dumps(s) + "\n")
            f.flush()


if __name__ == "__main__":
    main()
