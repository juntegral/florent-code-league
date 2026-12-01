"""Expansion extraction: python3 -I extract.py GAMES_JSON OUT_JSONL [MAXR] [--only-missing]
For every replay in games.json (one row per top-team side; rows sharing a replay are decoded once) parse only the
map header and the first MAXR (default 300) turns, and record per side:
  builds: [r, kind, x, y, dir, res] for every entity placed (no builder bots, no core)
  removes: {id: r} for entities removed by MAXR
  flow: per tile owned by that side, the number of distribute_resources moves that started there, in windows
        r<100, r<200, r<MAXR (moves from a building of this side to any tile)
  core_in: per tile, moves of this side that ended in that side's 2x2 core block (the entrance tiles)
No match_info is read here (games.json holds only names/sides/results)."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import decode as D  # noqa: E402

KINDS = D.ENTITY_KINDS


def partial(path, maxr):
    b = open(path, "rb").read()
    i, n = 0, len(b)
    mp, turns = None, []
    while i < n:
        k, i = D._varint(b, i)
        f, wt = k >> 3, k & 7
        if wt == 0:
            _, i = D._varint(b, i); continue
        if wt != 2:
            raise ValueError("wt")
        ln, i = D._varint(b, i)
        a, z = i, i + ln
        i = z
        if f == 1:
            mp = D.parse(b, a, z, "Map")
        elif f == 3:
            if len(turns) < maxr:
                turns.append(D.parse(b, a, z, "Turn"))
            else:
                if mp is not None:
                    break
    return mp, turns


def extract(path, maxr):
    mp, turns = partial(path, maxr)
    rows = ["".join(str(t) for t in r.get("tiles", [])) for r in mp.get("rows", [])]
    cores = {D.team_name(c.get("team", 0)): list(D._pos(c.get("position"))) for c in mp.get("cores", [])}
    corecells = {t: {(c[0] + dx, c[1] + dy) for dx in (0, 1) for dy in (0, 1)} for t, c in cores.items()}
    out = {t: {"builds": [], "removes": {}, "flow": {}, "core_in": {}} for t in ("A", "B")}
    ents = {}
    owner = {}
    for r, turn in enumerate(turns):
        for u in turn.get("updates", []):
            if "place_entity" in u:
                e = u["place_entity"].get("entity", {})
                kind = D._kind_of(e)
                if kind is None or kind in ("builder_bot", "core"):
                    if kind == "builder_bot":
                        ents[e.get("id", 0)] = (D.team_name(e.get("team", 0)), kind, D._pos(e.get("position")))
                    continue
                t = D.team_name(e.get("team", 0))
                x, y = D._pos(e.get("position"))
                sub = e.get(kind, {})
                dr = D.DIRS[sub.get("direction", 0)] if "direction" in sub else None
                res = D.RES.get(sub.get("resource_type", 0)) if kind == "harvester" else None
                if e.get("id", 0) not in ents:
                    out[t]["builds"].append([r, kind, x, y, dr, res, e.get("id", 0)])
                ents[e.get("id", 0)] = (t, kind, (x, y))
                owner[(x, y)] = t
            elif "remove_entity" in u:
                i = u["remove_entity"].get("id", 0)
                e = ents.pop(i, None)
                if e and e[1] != "builder_bot":
                    out[e[0]]["removes"][str(i)] = r
                    if owner.get(e[2]) == e[0]:
                        del owner[e[2]]
            elif "distribute_resources" in u:
                for mv in u["distribute_resources"].get("moves", []):
                    fr, to = D._pos(mv.get("from")), D._pos(mv.get("to"))
                    t = owner.get(fr)
                    if not t:
                        continue
                    key = "%d,%d" % fr
                    fl = out[t]["flow"].setdefault(key, [0, 0, 0])
                    if r < 100: fl[0] += 1
                    if r < 200: fl[1] += 1
                    fl[2] += 1
                    if to in corecells[t]:
                        ci = out[t]["core_in"].setdefault(key, [0, 0, 0])
                        if r < 100: ci[0] += 1
                        if r < 200: ci[1] += 1
                        ci[2] += 1
    return {"rows": rows, "cores": cores, "w": mp.get("width"), "h": mp.get("height"), "nturns": len(turns), "sides": out}


def main():
    games = json.load(open(sys.argv[1]))
    outp = sys.argv[2]
    maxr = int(sys.argv[3]) if len(sys.argv) > 3 and not sys.argv[3].startswith("--") else 300
    done = set()
    if os.path.exists(outp):
        for l in open(outp):
            done.add(json.loads(l)["gid"])
    paths = {}
    for g in games:
        if g.get("path"):
            paths.setdefault(g["gid"], g["path"])
    with open(outp, "a") as fo:
        for gid, p in sorted(paths.items()):
            if gid in done or not os.path.exists(p):
                continue
            try:
                d = extract(p, maxr)
            except Exception as ex:  # noqa: BLE001
                print("ERR", gid, ex, file=sys.stderr); continue
            d["gid"] = gid
            fo.write(json.dumps(d) + "\n"); fo.flush()


if __name__ == "__main__":
    main()
