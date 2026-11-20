#!/usr/bin/env python3
"""How is our income cut before GO? One record per server band game of v4d (submission 5), combat maps only.

Input: rows.jsonl (written by experiments/2026-11-20-v8-local/links.py --set band --version 5 --out ...; every row passed
tools/replay/holdout.py and graphfeat.refuse_holdout there). This script checks each row against tools/replay/holdout.py
again before it decodes, and refuses a sealed map by name.

Per game (our seat), from tools/replay/decode.py decode(path, True):
  harvesters of ours: resource (the ore under the tile, header rows: 2 titanium, 4 voltium), born, died, cause of removal,
    Chebyshev distance from our core footprint (2x2, R-CORE-01), `fwd` = projection on the core-to-core axis
    (0 = our core, 1 = enemy core), and its CONNECTION over time: a harvester is connected when a stack can travel from it
    to our core: it touches the core orthogonally (R-HAR-01) or an own conveyor/splitter beside it that does not point back
    at it (R-CNV-03) leads, following conveyor directions (a splitter: its three non-input sides), into the core footprint
    (R-CNV-02).  [model: stacks, jams and enemy receivers (R-HAR-04) are not simulated]
  disconnect events: a connected harvester stops being connected; the removed own entity on its last path (or the harvester
    itself), the cause (tools/replay/losstag.py rules: mine, spike, turret, builder, other, self_removed), what the enemy
    had near, what was placed on the tile afterwards, and when the harvester was connected again.
  enemy pressure: first enemy builder within Chebyshev 6 of our core footprint, enemy turrets/barriers in our half
    (nearer our core than theirs), our core's first damage.
  stock = ammo // 2 + voltium (bots/v4d/strike.py:76), first round >= 60 (config.py depart_volt).
Usage: python3 -I income.py [--workers 2]   -> games.jsonl"""
import bisect
import json
import multiprocessing
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
import holdout  # noqa: E402

SCR = os.environ.get("FLORENT_SCRATCH") or \
    "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/florent/replays/"
SEALED = {"sognefjord", "aland", "andoya", "gotland", "varanger"}
DV = {"north": (0, -1), "east": (1, 0), "south": (0, 1), "west": (-1, 0)}
CHECK = (25, 50, 75, 100, 150, 200, 300)
TUR = ("gunner", "sentinel", "launcher", "spike")


def other(t):
    return "B" if t == "A" else "A"


def game(row):
    us = row["seat"]
    th = other(us)
    path = os.path.join(SCR, "%s_game_%s.replay26" % (row["match_id"], row["game"]))
    D = decode.decode(path, True)
    H = D["header"]
    rows = D["rounds"]
    N = len(rows)
    ev = D["events"]
    life = {l["id"]: l for l in D["lifetimes"]}
    cores = {c["team"]: tuple(c["pos"]) for c in H["cores"]}
    fp = {t: {(cores[t][0] + dx, cores[t][1] + dy) for dx in (0, 1) for dy in (0, 1)} for t in "AB"}
    cc = {t: (cores[t][0] + 0.5, cores[t][1] + 0.5) for t in "AB"}
    ax = (cc[th][0] - cc[us][0], cc[th][1] - cc[us][1])
    ax2 = ax[0] ** 2 + ax[1] ** 2

    def fwd(x, y):
        return round(((x - cc[us][0]) * ax[0] + (y - cc[us][1]) * ax[1]) / ax2, 3)

    def dcore(x, y, t=us):
        cx, cy = cores[t]
        return max(max(cx - x, x - cx - 1, 0), max(cy - y, y - cy - 1, 0))

    def ours_half(x, y):
        return (x - cc[us][0]) ** 2 + (y - cc[us][1]) ** 2 < (x - cc[th][0]) ** 2 + (y - cc[th][1]) ** 2

    def env(x, y):
        try:
            return H["rows"][y][x]
        except IndexError:
            return "?"

    # builder positions over time
    bpos = {}
    for l in D["lifetimes"]:
        if l["kind"] == "builder_bot":
            p = [(l["born"], l["x"], l["y"])] + [tuple(q) for q in l.get("path", [])]
            bpos[l["id"]] = ([q[0] for q in p], p, l)

    def builders_at(team, r):
        out = []
        for i, (rs, p, l) in bpos.items():
            if l["team"] != team or l["born"] > r or (l["died"] is not None and l["died"] < r):
                continue
            k = bisect.bisect_right(rs, r) - 1
            if k >= 0:
                out.append((p[k][1], p[k][2]))
        return out

    # causes (tools/replay/losstag.py rules)
    fires, attacks, dmg, mine_v, pit = {}, {}, set(), {}, set()
    for e in ev:
        k = e[1]
        if k == "fire" and e[2]:
            fires.setdefault(e[0], []).append((e[2], e[3], e[4], e[5], e[6], e[7]))
        elif k == "attack":
            attacks.setdefault(e[0], []).append((e[3], e[6], e[7]))
        elif k == "damage":
            dmg.add((e[0], e[2]))
        elif k == "mine":
            mine_v[e[3]] = e[0]
        elif k == "pit_fall":
            pit.add(e[2])

    def cause(r, i, team, x, y):
        mr = mine_v.get(i)
        if mr is not None and r - 1 <= mr <= r:
            return "mine"
        if i in pit:
            return "pit"
        hit = [rr for rr in (r, r - 1) if (rr, i) in dmg]
        if not hit:
            return "self_removed"
        for rr in hit:
            for (ft, fk, fx, fy, tx, ty) in fires.get(rr, []):
                if ft != team and fk == "spike" and abs(fx - x) <= 1 and abs(fy - y) <= 1:
                    return "spike"
        for rr in hit:
            for (ft, fk, fx, fy, tx, ty) in fires.get(rr, []):
                if ft != team and fk in ("gunner", "sentinel") and (tx, ty) == (x, y):
                    return "turret"
        for rr in hit:
            for (at, tx, ty) in attacks.get(rr, []):
                if at != team and (tx, ty) == (x, y):
                    return "builder"
        return "other"

    # replay the buildings round by round
    by_round = {}
    for e in ev:
        if e[1] in ("place", "remove") and e[4] not in ("builder_bot", "core"):
            by_round.setdefault(e[0], []).append(e)
    tiles = {}      # (x, y) -> lifetime row of the building standing there
    harv = {}       # id -> record of our harvesters
    conn = {}       # id -> last path (list of tiles) when connected, else None

    def trace(h):
        hx, hy = h["x"], h["y"]
        for d in DV.values():
            if (hx + d[0], hy + d[1]) in fp[us]:
                return [(hx, hy)]
        best = None
        for d in DV.values():
            p = (hx + d[0], hy + d[1])
            b = tiles.get(p)
            if not b or b["team"] != us or b["kind"] not in ("conveyor", "splitter"):
                continue
            # depth-first along directions
            stack = [(p, (hx, hy), [(hx, hy)])]
            seen = set()
            while stack:
                q, frm, pth = stack.pop()
                if q in seen:
                    continue
                seen.add(q)
                b = tiles.get(q)
                if not b or b["team"] != us or b["kind"] not in ("conveyor", "splitter"):
                    continue
                dv = DV.get(b["dir"])
                if dv is None:
                    continue
                if b["kind"] == "conveyor":
                    outs = [dv]
                    if (q[0] + dv[0], q[1] + dv[1]) == frm:
                        continue                       # points back at its feeder (R-CNV-03)
                else:
                    back = (frm[0] - q[0], frm[1] - q[1])
                    outs = [o for o in DV.values() if o != back]
                for o in outs:
                    nx = (q[0] + o[0], q[1] + o[1])
                    if nx in fp[us]:
                        cand = pth + [q]
                        if best is None or len(cand) < len(best):
                            best = cand
                    else:
                        stack.append((nx, q, pth + [q]))
        return best

    discs = []
    open_disc = {}   # harvester id -> index in discs awaiting reconnection
    nconn_series = []     # per round (volt connected, ti connected, volt alive, ti alive)
    enemy_tur = []        # enemy turrets placed in our half
    our_tur = []
    enemy_barr_ours = 0
    barr_at = {}
    etur_now = {}
    etur_at = {}
    state = (0, 0, 0, 0)
    for r in range(N):
        evs = by_round.get(r)
        if evs:
            removed_here = {}
            for e in evs:
                if e[1] == "place":
                    l = life[e[2]]
                    tiles[(e[5], e[6])] = l
                    if e[3] == us and e[4] == "harvester":
                        res = {"2": "ti", "4": "volt"}.get(env(e[5], e[6]), "?")
                        harv[e[2]] = {"id": e[2], "res": res, "born": r, "died": None, "cause": None, "x": e[5], "y": e[6],
                                      "dcore": dcore(e[5], e[6]), "fwd": fwd(e[5], e[6]), "conn_first": None,
                                      "conn_rounds": 0, "n_disc": 0}
                        conn[e[2]] = None
                    if e[3] == th and e[4] in TUR and ours_half(e[5], e[6]):
                        enemy_tur.append({"r": r, "kind": e[4], "dcore": dcore(e[5], e[6]), "x": e[5], "y": e[6]})
                        etur_now[e[2]] = e[4]
                    if e[3] == us and e[4] in TUR:
                        our_tur.append({"r": r, "kind": e[4], "dcore": dcore(e[5], e[6]), "fwd": fwd(e[5], e[6])})
                    if e[3] == th and e[4] == "barrier" and ours_half(e[5], e[6]):
                        enemy_barr_ours += 1
                else:
                    p = (e[5], e[6])
                    if tiles.get(p) is not None and tiles[p]["id"] == e[2]:
                        del tiles[p]
                    removed_here[p] = e
                    etur_now.pop(e[2], None)
                    if e[3] == th and e[4] == "barrier" and ours_half(e[5], e[6]):
                        enemy_barr_ours -= 1
                    if e[2] in harv:
                        harv[e[2]]["died"] = r
                        harv[e[2]]["cause"] = cause(r, e[2], us, e[5], e[6])
            for i, h in harv.items():
                if h["died"] is not None and h["died"] < r:
                    continue
                old = conn.get(i)
                new = None if h["died"] == r else trace(h)
                if old and not new:
                    hit = [removed_here[p] for p in old if p in removed_here and removed_here[p][3] == us]
                    e = hit[0] if hit else None
                    d = {"r": r, "hid": i, "res": h["res"], "h_dcore": h["dcore"], "h_fwd": h["fwd"], "recon": None,
                         "chain_len": len(old) - 1}
                    if e:
                        x, y = e[5], e[6]
                        eb = builders_at(th, r)
                        d.update({"kind": e[4], "x": x, "y": y, "cause": cause(r, e[2], us, x, y), "dcore": dcore(x, y),
                                  "fwd": fwd(x, y),
                                  "enemy_builders_r2": sum(1 for (bx, by) in eb if max(abs(bx - x), abs(by - y)) <= 2),
                                  "enemy_spike_adj": sum(1 for p, b in tiles.items() if b["team"] == th and b["kind"] == "spike"
                                                         and max(abs(p[0] - x), abs(p[1] - y)) <= 1),
                                  "our_builders_r3": sum(1 for (bx, by) in builders_at(us, r)
                                                         if max(abs(bx - x), abs(by - y)) <= 3)})
                        rep = None
                        for rr in range(r, min(N, r + 31)):
                            for e2 in by_round.get(rr, []):
                                if e2[1] == "place" and (e2[5], e2[6]) == (x, y) and (rr > r or e2[2] != e[2]):
                                    rep = {"dr": rr - r, "team": "us" if e2[3] == us else "them", "kind": e2[4]}
                                    break
                            if rep:
                                break
                        d["replaced"] = rep
                    else:
                        d.update({"kind": None, "cause": "unknown"})
                    discs.append(d)
                    open_disc[i] = len(discs) - 1
                    h["n_disc"] += 1
                if new and not old:
                    if h["conn_first"] is None:
                        h["conn_first"] = r
                    if i in open_disc:
                        discs[open_disc.pop(i)]["recon"] = r
                conn[i] = new
            alive = [h for h in harv.values() if h["died"] is None]
            state = (sum(1 for h in alive if h["res"] == "volt" and conn.get(h["id"])),
                     sum(1 for h in alive if h["res"] == "ti" and conn.get(h["id"])),
                     sum(1 for h in alive if h["res"] == "volt"), sum(1 for h in alive if h["res"] == "ti"))
        for i, h in harv.items():
            if h["died"] is None and conn.get(i):
                h["conn_rounds"] += 1
        nconn_series.append(state)
        if r in CHECK:
            barr_at[r] = enemy_barr_ours
            kc = {}
            for k in etur_now.values():
                kc[k] = kc.get(k, 0) + 1
            etur_at[r] = kc

    def first(pred):
        for r in range(N):
            if pred(r):
                return r
        return None
    me = [rw[us] for rw in rows]
    stock60 = first(lambda r: me[r]["ammo"] // 2 + me[r]["voltium"] >= 60)
    v_first = first(lambda r: me[r]["voltium_collected"] > 0)
    v_last_rise = None
    for r in range(1, N):
        if me[r]["voltium_collected"] > me[r - 1]["voltium_collected"]:
            v_last_rise = r
    volt_conn_first = first(lambda r: nconn_series[r][0] >= 1)
    blackout = None      # first round, after volt was connected, with no connected volt harvester for >= 20 rounds
    if volt_conn_first is not None:
        r = volt_conn_first
        while r < N:
            if nconn_series[r][0] == 0:
                e = r
                while e < N and nconn_series[e][0] == 0:
                    e += 1
                if e - r >= 20 or e == N:
                    blackout = {"r": r, "until": e if e < N else None}
                    break
                r = e
            else:
                r += 1
    eb_near = None
    eb_half = None
    for r in range(N):
        pos = builders_at(th, r)
        if eb_half is None and any(ours_half(x, y) for (x, y) in pos):
            eb_half = r
        if any(dcore(x, y) <= 6 for (x, y) in pos):
            eb_near = r
            break
    core_hit = next((e[0] for e in ev if e[1] == "damage" and e[3] == us and e[4] == "core"), None)
    blost = {}
    for e in ev:
        if e[1] == "remove" and e[3] == us and e[4] == "builder_bot" and e[0] <= 150:
            c = cause(e[0], e[2], us, e[5], e[6])
            blost[c] = blost.get(c, 0) + 1
    # the voltium ore of the map, from our core: fwd and Chebyshev distance
    ores = []
    for y, line in enumerate(H["rows"]):
        for x, ch in enumerate(line):
            if ch == "4":
                ores.append({"x": x, "y": y, "dcore": dcore(x, y), "fwd": fwd(x, y)})
    ores.sort(key=lambda o: o["dcore"])

    def at(r, name):
        return me[min(r, N - 1)][name]
    out = dict(row)
    out.update({
        "N": N, "stock60": stock60, "v_first": v_first, "v_last_rise": v_last_rise,
        "vc": {str(r): at(r, "voltium_collected") for r in CHECK}, "vc_final": me[-1]["voltium_collected"],
        "tc": {str(r): at(r, "titanium_collected") for r in CHECK},
        "opp_tc": {str(r): rows[min(r, N - 1)][th]["titanium_collected"] for r in CHECK},
        "ti": {str(r): at(r, "titanium") for r in CHECK},
        "builders": {str(r): at(r, "kinds").get("builder_bot", 0) for r in CHECK},
        "nconn": {str(r): list(nconn_series[min(r, N - 1)]) for r in CHECK},
        "volt_conn_first": volt_conn_first, "blackout": blackout,
        "harv": sorted(harv.values(), key=lambda h: h["born"]), "discs": discs,
        "enemy_builder_near6": eb_near, "enemy_builder_half": eb_half,
        "enemy_tur": enemy_tur[:40], "enemy_tur_n": len(enemy_tur), "etur_at": {str(k): v for k, v in etur_at.items()},
        "enemy_barr_at": {str(k): v for k, v in barr_at.items()},
        "our_tur": our_tur[:20], "core_hit": core_hit, "builders_lost_150": blost,
        "volt_ores": ores[:8], "core_dist": round(ax2 ** 0.5, 1),
    })
    return out


def safe(row):
    try:
        return game(row)
    except Exception as e:  # one bad replay must not stop the batch; it is reported
        return {"error": "%s: %s" % (type(e).__name__, e), "match_id": row["match_id"], "game": row["game"]}


def main():
    workers = 2
    if "--workers" in sys.argv:
        workers = min(2, int(sys.argv[sys.argv.index("--workers") + 1]))
    ho = holdout.Holdout()
    rows = []
    skipped = 0
    for line in open(os.path.join(HERE, "rows.jsonl")):
        if not line.strip():
            continue
        r = json.loads(line)
        if r.get("mode") != "war" or "seat" not in r:
            continue
        if r["map"] in SEALED or ho.why(r["match_id"], r["map"], r.get("opponent_id")):
            skipped += 1
            continue
        rows.append(r)
    with multiprocessing.Pool(workers) as pool:
        res = pool.map(safe, rows, chunksize=4)
    with open(os.path.join(HERE, "games.jsonl"), "w") as fh:
        for g in res:
            fh.write(json.dumps(g, sort_keys=True) + "\n")
    print("rows %d decoded %d errors %d skipped_holdout %d" % (len(rows), sum(1 for g in res if "error" not in g),
                                                                sum(1 for g in res if "error" in g), skipped))
    for g in res:
        if "error" in g:
            print("  error", g["match_id"], g["game"], g["error"])


if __name__ == "__main__":
    main()
