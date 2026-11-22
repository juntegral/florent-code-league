#!/usr/bin/env python3
"""Deep read support for the games of selection.json (rule: selection.md, committed at a1e722a before any of them was
read). For each game: refusal check (layer0.pool rules for both team ids) before decoding, then a timeline.
F = EMPEROR Tung, O = opponent. Distances Chebyshev from the 2x2 core block (as in layer0.py).

Per game, written to games/<gid>/read.txt:
  header    map, size, cores, ores (ti/volt with d_own(F), d_enemy), result.
  series    every 10 rounds to r300, every 50 after, plus the end: per seat builders, conn, harvesters, tc, ti, volt
            collected, ammo, spikes, sentinels, launchers, mines, barriers, core hp.
  builders  every 10 rounds to r200, every 50 after: F builder positions as (d_own, d_enemy) pairs, sorted.
  F builds  every F placement to r150 (kind, tile, d_own, d_enemy, ore under it for harvesters), then a count per 50
            rounds by kind.
  O builds  the same for O to r150 (kind and d to F's core) - what came at them.
  cuts      every line building (harvester/conveyor/splitter) of either seat removed with damage in that or the previous
            row, with the damage sources in r-5..r (fire events with the shooter kind and team, builder attacks by team).
  F spikes  every F spike: round, tile, d_own, d_enemy, death round, heals on it.
  sentinels every sentinel of either seat: round, tile, d to the other core, death round.
  F deaths  F builders removed with damage (round, tile, d_own, d_enemy, killer kinds in r-1..r).
  heals     F heal actions per 25 rounds by target kind.
Usage: python3 -I experiments/focus-emperor/2026-11-22/deep.py [gid ...]   (default: every gid of selection.json)"""
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import layer0 as L  # noqa: E402

decode, G = L.decode, L.G
cheb = L.cheb_block
LINE = L.LINE


def series_rounds(N):
    rs = list(range(0, min(N, 300), 10)) + list(range(300, N, 50))
    if N - 1 not in rs:
        rs.append(N - 1)
    return rs


def read(g, out):
    path = g["path"]
    F = g["F"]
    O = L.other(F)
    D = decode.decode(path, with_entities=True)
    R = D["rounds"]
    N = len(R)
    h = D["header"]
    rows = h["rows"]
    cores = {c["team"]: tuple(c["pos"]) for c in h["cores"]}
    life = {lf["id"]: lf for lf in D["lifetimes"]}

    def env(x, y):
        return rows[y][x] if 0 <= y < len(rows) and 0 <= x < len(rows[y]) else None

    w = out.write
    w("command: python3 -I experiments/focus-emperor/2026-11-22/deep.py %s\n" % g["gid"])
    w("game %s map %s size %dx%d  F=%s (EMPEROR Tung v%s) core %s  O=%s (%s, rank %s) core %s\n" % (
        g["gid"], g["map"], h["width"], h["height"], F, g["teams"][F]["version"], cores[F], O, g["teams"][O]["team_name"],
        g["O_rank"], cores[O]))
    res = D["result"]
    w("result: winner %s (%s) %s rounds %s\n" % (res["winner"], "F" if res["winner"] == F else "O", res["win_condition"],
                                               res["turns"]))
    ores = []
    for y, rw in enumerate(rows):
        for x, c in enumerate(rw):
            if c in "24":
                ores.append(("ti" if c == "2" else "volt", (x, y), cheb((x, y), cores[F]), cheb((x, y), cores[O])))
    ores.sort(key=lambda o: (o[0], o[2]))
    w("ores (kind tile dF dO): " + "; ".join("%s %s %d %d" % o for o in ores) + "\n\n")

    ev = collections.defaultdict(list)
    for e in D["events"]:
        ev[e[0]].append(e)

    # states
    st_rows = set(series_rounds(N))
    brows = set(list(range(0, min(N, 200), 10)) + list(range(200, N, 50)))
    ser = {}
    bpos = {}
    for st in G.iter_states(path):
        r = st.r
        if r in st_rows:
            row = {}
            for t in "AB":
                gg = G.flow_graph(st, t)
                rc = G._reach_core(gg)
                kc = collections.Counter(b["kind"] for p, b in st.bld.items() if b["team"] == t and b["kind"] != "core")
                row[t] = (len(st.bots[t]), sum(1 for p, kd in gg["nodes"].items() if kd == "harvester" and p in rc), kc)
            ser[r] = row
        if r in brows:
            bpos[r] = sorted((cheb((b["x"], b["y"]), cores[F]), cheb((b["x"], b["y"]), cores[O])) for b in st.bots[F])
    w("== series (seat: builders conn harv tc ti volt_coll ammo spike sent launch mine barrier core_hp)\n")
    for r in sorted(ser):
        cells = []
        for t, nm in ((F, "F"), (O, "O")):
            nb, cn, kc = ser[r][t]
            p = R[r][t]
            cells.append("%s %2d %2d %2d %5d %5d %4d %4d %2d %2d %d %2d %2d %3d" % (
                nm, nb, cn, kc.get("harvester", 0), p["titanium_collected"], p["titanium"], p["voltium_collected"], p["ammo"],
                kc.get("spike", 0), kc.get("sentinel", 0), kc.get("launcher", 0), kc.get("mine", 0), kc.get("barrier", 0),
                p["core_hp"]))
        w("r%-4d %s | %s\n" % (r + 1, cells[0], cells[1]))
    w("\n== F builder positions (d_own, d_enemy)\n")
    for r in sorted(bpos):
        w("r%-4d %s\n" % (r + 1, " ".join("%d/%d" % p for p in bpos[r])))

    # builds
    for t, nm, lim in ((F, "F", 150), (O, "O", 150)):
        w("\n== %s builds to r%d (round kind tile d_own d_other [ore])\n" % (nm, lim))
        line = []
        per50 = collections.defaultdict(collections.Counter)
        for e in D["events"]:
            if e[1] != "place" or e[3] != t or e[4] == "core":
                continue
            r, kind, x, y = e[0], e[4], e[5], e[6]
            per50[r // 50][kind] += 1
            if r < lim:
                extra = ""
                if kind == "harvester":
                    extra = " " + {"2": "ti", "4": "volt"}.get(env(x, y), "?")
                line.append("r%d %s (%d,%d) %d %d%s" % (r + 1, kind, x, y, cheb((x, y), cores[t]), cheb((x, y), cores[L.other(t)]), extra))
        for i in range(0, len(line), 6):
            w("  " + "; ".join(line[i:i + 6]) + "\n")
        w("  per 50 rounds: " + " | ".join("r%d-%d %s" % (k * 50 + 1, k * 50 + 50, ",".join("%s%d" % (kk[:4], v) for kk, v in sorted(c.items())))
                                          for k, c in sorted(per50.items())) + "\n")

    # cuts and damage sources
    w("\n== line losses (round seat kind tile d_own; sources r-5..r: fire kind/team, attacks by team)\n")
    dmg_row = {}
    for e in D["events"]:
        if e[1] == "damage":
            dmg_row.setdefault(e[2], []).append(e[0])
        elif e[1] == "remove" and e[4] in LINE:
            i, r = e[2], e[0]
            if any(r - d <= 1 for d in dmg_row.get(i, [])):
                t = e[3]
                x, y = e[5], e[6]
                src = collections.Counter()
                for rr in range(max(0, r - 5), r + 1):
                    for f in ev[rr]:
                        if f[1] == "fire" and len(f) >= 8 and max(abs(f[6] - x), abs(f[7] - y)) <= 1:
                            src["%s/%s" % (f[3], "F" if f[2] == F else "O")] += 1
                        elif f[1] == "attack" and len(f) >= 8 and f[6] == x and f[7] == y:
                            src["builder/%s" % ("F" if f[3] == F else "O")] += 1
                w("  r%d %s %s (%d,%d) d%d | %s\n" % (r + 1, "F" if t == F else "O", e[4], x, y, cheb((x, y), cores[t]),
                                                      ",".join("%s%d" % kv for kv in src.items())))

    # spikes and sentinels
    w("\n== F spikes (round tile d_own d_enemy died heals)\n")
    heal_on = collections.Counter()
    for e in D["events"]:
        if e[1] == "heal" and e[3] == F and len(e) >= 8:
            heal_on[(e[6], e[7])] += 1
    spk = [lf for lf in D["lifetimes"] if lf["team"] == F and lf["kind"] == "spike"]
    for lf in sorted(spk, key=lambda lf: lf["born"]):
        p = (lf["x"], lf["y"])
        w("  r%d %s %d %d died %s heals_on_tile %d\n" % (lf["born"] + 1, p, cheb(p, cores[F]), cheb(p, cores[O]),
                                                         (lf["died"] + 1) if lf.get("died") is not None else "-", heal_on[p]))
    w("\n== sentinels (seat round tile d_other_core died)\n")
    for lf in sorted([lf for lf in D["lifetimes"] if lf["kind"] == "sentinel"], key=lambda lf: lf["born"]):
        t = lf["team"]
        p = (lf["x"], lf["y"])
        w("  %s r%d %s d%d died %s\n" % ("F" if t == F else "O", lf["born"] + 1, p, cheb(p, cores[L.other(t)]),
                                       (lf["died"] + 1) if lf.get("died") is not None else "-"))
    w("\n== F builder deaths with damage (round tile d_own d_enemy; damage kinds r-1..r near)\n")
    for lf in D["lifetimes"]:
        if lf["team"] != F or lf["kind"] != "builder_bot" or lf.get("died") is None:
            continue
        i = lf["id"]
        r = lf["died"]
        if any(r - d <= 1 for d in dmg_row.get(i, [])):
            w("  r%d died (born r%d)\n" % (r + 1, lf["born"] + 1))
    w("\n== F heals per 25 rounds (count by target kind)\n")
    kind_at = {}
    hl = collections.defaultdict(collections.Counter)
    live = {}
    for e in D["events"]:
        if e[1] == "place":
            live[(e[5], e[6])] = e[4]
        elif e[1] == "heal" and e[3] == F and len(e) >= 8:
            hl[e[0] // 25][live.get((e[6], e[7]), "?")] += 1
    for k, c in sorted(hl.items()):
        w("  r%d-%d %s\n" % (k * 25 + 1, k * 25 + 25, ",".join("%s%d" % kv for kv in sorted(c.items()))))


def main():
    sel = json.load(open(os.path.join(HERE, "selection.json")))
    want = sys.argv[1:] or [s["gid"] for s in sel]
    pool = {g["gid"]: g for g in L.pool()}
    pl = {g["gid"]: g for g in json.load(open(os.path.join(HERE, "layer0_pool.json")))}
    for gid in want:
        g = pool[gid]
        if g["refused"]:
            print("%s REFUSED: %s" % (gid, g["refused"]))
            continue
        g["O_rank"] = pl[gid]["O_rank"]
        d = os.path.join(HERE, "games", gid)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "read.txt"), "w") as out:
            read(g, out)
        print("wrote games/%s/read.txt (refusal check passed for both team ids)" % gid)


if __name__ == "__main__":
    main()
