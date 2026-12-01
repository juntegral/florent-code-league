#!/usr/bin/env python3
"""v105 audit of the copied race orders (docs/build-v105-extractor-audit-2026-12-01.md). For every seat of every
bots/v15/race_sched*.py table whose src names a server replay on disk, re-extract that team's order with the fixed
extract_sched.py (turn-bracket attribution), fold it with make_data.seat_of, carry it to our seat (identity, or the map's
point / x / y mirror when the source core is the other seat's) and compare it with our data per builder (builders matched
by spawn (round, tile)): ops in the replay that our data lacks ("missing") and ours that the replay lacks ("extra"),
inside the horizon that plays: the seat cap (seat race.sched_cap, else mapcfg race.sched_cap), else the whole game on
a race map (mapcfg race.sched), else (a table no map plays) the last round of our data.
  python3 -I audit.py OUT.jsonl                      the comparison (one JSON line per seat; extracts cached in SCR)
  python3 -I audit.py --seat MOD MAP X Y OUT.json    write the re-extracted seat (cut to our horizon, our extra keys)"""
import glob
import json
import os
import re
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-29-v61-race"))
sys.path.insert(0, os.path.join(ROOT, "bots", "v15"))
import extract_sched  # noqa: E402
import make_data  # noqa: E402
from mapid_data import NAMES  # noqa: E402
from mapcfg import MAPCFG  # noqa: E402

REPLAYS = os.environ.get("FLORENT_REPLAYS", os.pathsep.join([
    "/tmp/claude-0/-home-user-florent-code-league/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent/replays",
    "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/florent/replays",
    "/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/trunk_replays",
    "/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/x/dl"])).split(os.pathsep)


def on_disk(name):
    for d in REPLAYS:
        p = os.path.join(d, name)
        if os.path.exists(p):
            return p
    return None
SCR = os.environ.get("V105_SCR", "/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/x/ex")
TABLES = [("race_sched_data", "SCHEDS"), ("race_sched_v66", "SCHEDS_V66"), ("race_sched_v70", "SCHEDS_V70"),
          ("race_sched_v74", "SCHEDS_V74"), ("race_sched_v78", "SCHEDS_V78"), ("race_sched_v80", "SCHEDS_V80"),
          ("race_sched_v82", "SCHEDS_V82"), ("race_sched_v83", "SCHEDS_V83"), ("race_sched_v84", "SCHEDS_V84"),
          ("race_sched_v90", "SCHEDS_V90"), ("race_sched_v92", "SCHEDS_V92"), ("race_sched_v93", "SCHEDS_V93"),
          ("race_sched_v100t", "SCHEDS_V100T"), ("race_sched_v100u", "SCHEDS_V100U")]
# srcs that do not carry the replay name (docs/build-v100-senja-a-tf-2026-12-01.md v100t: match b2425190, TF = B)
HAND = {"v100t TF12-01 seatB g3": "b2425190-8b6b-412f-989d-a34c20b4abf0_game_3.replay26",
        "v100t TF12-01 seatB g4": "b2425190-8b6b-412f-989d-a34c20b4abf0_game_4.replay26",
        "v100u TF12-01 seatB varanger": "1b4483b5-0c3d-44c8-adfd-43f25b4dd877_game_2.replay26"}
BIG = 10 ** 9
AT = (10, 14, 40, 70, 100, 500)      # rounds of the tuple snapshots (play.py AT)
FLIPX = {"east": "west", "west": "east", "northeast": "northwest", "northwest": "northeast",
         "southeast": "southwest", "southwest": "southeast"}
FLIPY = {"north": "south", "south": "north", "northeast": "southeast", "southeast": "northeast",
         "northwest": "southwest", "southwest": "northwest"}


def tables():
    out = []
    for mod, var in TABLES:
        g = {}
        exec(open(os.path.join(ROOT, "bots", "v15", mod + ".py")).read(), g)
        for m, seats in g[var].items():
            for c, s in seats.items():
                out.append((mod, m, tuple(c), s))
    return out


def header(path):
    import decode
    rp = decode.read_replay(path)
    mp = rp.get("map", {})
    cores = {decode.team_name(c.get("team", 0)): decode._pos(c.get("position")) for c in mp.get("cores", [])}
    return mp.get("width", 0), mp.get("height", 0), cores


def find_replay(src, m, team):
    """the server replay a src names (whole name, a cut name prefix + the map, or HAND); None when not on disk"""
    s = str(src)
    for k, v in HAND.items():
        if s.startswith(k):
            return on_disk(v)
    mt = re.search(r"([0-9a-f]{8}-[0-9a-f-]+?_game_\d)\.replay26", s)
    if mt:
        return on_disk(mt.group(1) + ".replay26")
    mt = re.search(r"([0-9a-f]{8}-[0-9a-f-]{4,})", s)
    if not mt:
        return None
    for p in sorted(sum([glob.glob(os.path.join(d, mt.group(1) + "*_game_*.replay26")) for d in REPLAYS], [])):
        if map_of(p) == m:
            return p
    return None


def map_of(path):
    """the rotation map a replay was played on: the maps/*.map26 file with the same height, cores and tile rows (a pit
    map's replay is wider than its file, 26 -> 30 on oresund: then height and cores only)"""
    import decode
    rp = decode.read_replay(path)["map"]
    key = lambda mp: (mp.get("height", 0), sorted((c.get("team", 0), decode._pos(c.get("position")))
                                                    for c in mp.get("cores", [])))
    rows = lambda mp: [tuple(r.get("tiles", [])) for r in mp.get("rows", [])]
    loose = None
    for f in sorted(glob.glob(os.path.join(ROOT, "maps", "*.map26"))):
        b = open(f, "rb").read()
        mp = decode.parse(b, 0, len(b), "Map")
        if mp.get("width", 0) == rp.get("width", 0):
            if key(mp) == key(rp) and rows(mp) == rows(rp):
                return os.path.basename(f)[:-6]
        elif mp.get("pit") and mp.get("pit") == rp.get("pit") and mp.get("height") == rp.get("height") and \
                mp["cores"][0].get("position") == rp["cores"][0].get("position"):
            loose = os.path.basename(f)[:-6]     # the engine widens a pit map by the pit (its cores move with it)
    return loose


def extracted(path, team):
    os.makedirs(SCR, exist_ok=True)
    f = os.path.join(SCR, os.path.basename(path) + "." + team + ".json")
    if not os.path.exists(f):
        json.dump(extract_sched.extract(path, team), open(f, "w"))
    return json.load(open(f))


def transform(W, H, src_core, seat_core):
    cx, cy = src_core
    for name, (fx, fy) in (("id", (False, False)), ("point", (True, True)), ("mx", (True, False)), ("my", (False, True))):
        if ((W - 2 - cx) if fx else cx, (H - 2 - cy) if fy else cy) == tuple(seat_core):
            return name, fx, fy
    return None


def carry(seat, W, H, fx, fy):
    def X(x):
        return W - 1 - x if fx else x

    def Y(y):
        return H - 1 - y if fy else y

    def D(d):
        if d and fx:
            d = FLIPX.get(d, d)
        if d and fy:
            d = FLIPY.get(d, d)
        return d

    def op(o):
        o = tuple(o)
        if o[0] in ("m", "d"):
            return (o[0], o[1], X(o[2]), Y(o[3]))
        if o[0] == "b":
            return ("b", o[1], o[2], X(o[3]), Y(o[4]), D(o[5]))
        return (o[0], o[1], o[2], X(o[3]), Y(o[4])) + tuple(o[5:])
    s = dict(seat)
    s["ops"] = {k: [op(o) for o in v] for k, v in seat["ops"].items()}
    s["spawns"] = [(r, X(x), Y(y)) for r, x, y in seat["spawns"]]
    return s


def flat(ops):
    """p / q pulses as their destroy + rebuild rounds (race_sched._expand)"""
    out = []
    for a in ops:
        a = tuple(a)
        if a[0] in ("p", "q"):
            for r in range(a[1], a[2] + 1):
                out.append(("d", r, a[3], a[4]))
                out.append(("b", r, "harvester", a[3], a[4], None))
        else:
            out.append(a)
    return out


def last_round(ops):
    return max([a[2] if a[0] in ("p", "q") else a[1] for a in ops], default=-1)


def horizon(m, ours):
    """the last round of the order that plays (module text)"""
    cap = (ours.get("race") or {}).get("sched_cap") or MAPCFG.get(m, {}).get("race.sched_cap")
    if cap:
        return cap
    if MAPCFG.get(m, {}).get("race.sched"):
        return BIG
    return max([last_round(v) for v in ours["ops"].values()], default=-1)


def compare(m, ours, rex):
    """per our builder k: the replay builder with the same spawn; missing / extra ops inside the horizon"""
    hz = horizon(m, ours)
    full = hz == BIG
    res = {"full": full, "hz": hz, "builders": {}, "missing": 0, "extra": 0, "order": 0, "unmatched": [], "deaths": []}
    rsp = [tuple(x) for x in rex["spawns"]]
    for k, sp in enumerate(ours["spawns"]):
        sp = tuple(sp)
        if sp[0] > hz:
            continue
        j = rsp.index(sp) if sp in rsp else None
        if j is None:
            res["unmatched"].append(k)
            continue
        mine = [a for a in flat(ours["ops"].get(k, [])) if a[1] <= hz]
        theirs = [a for a in flat(rex["ops"].get(j, [])) if a[1] <= hz]
        cm, ct = Counter(mine), Counter(theirs)
        miss = list((ct - cm).elements())
        extra = list((cm - ct).elements())
        same = [a for a in theirs if a in cm]
        mine_c = [a for a in mine if a in ct]
        order = 0 if [(a[1], a[0]) for a in mine_c if a[0] != "d"] == [(a[1], a[0]) for a in same if a[0] != "d"] and \
            _seq(mine_c) == _seq(same) else 1
        res["builders"][k] = {"rex": j, "missing": miss, "extra": extra, "order": order}
        last = last_round(ours["ops"].get(k, []))
        for a in miss:      # build / destroy; a step after our last op (make_data cuts a walk with no build after it)
            kind = "bd" if a[0] != "m" else ("m_tail" if a[1] > last else "m")
            res["miss_" + kind] = res.get("miss_" + kind, 0) + 1
        res["missing"] += len(miss)
        res["extra"] += len(extra)
        res["order"] += order
        dm = ours["deaths"][k] if k < len(ours["deaths"]) else None
        dr = rex["deaths"][j]
        if dm != dr and full:
            res["deaths"].append((k, dm, dr))
    return res


def _seq(ops):
    """the order inside each round with runs of destroys sorted (free destroys from one tile commute)"""
    out, run = [], []
    for a in ops:
        if a[0] == "d":
            run.append(a)
            continue
        out += sorted(run) + [a]
        run = []
    return out + sorted(run)


def rex_seat(mod, m, c, s):
    """(the re-extracted seat carried to our seat, info) or (None, why)"""
    team = s.get("team")
    rep = find_replay(s.get("src"), m, team)
    if rep is None:
        return None, "no replay"
    ex = extracted(rep, team)
    W, H, _ = header(rep)
    tr = transform(W, H, ex["core"], c)
    if tr is None:
        return None, "core %s does not map to %s" % (ex["core"], c)
    seat = carry(make_data.seat_of(ex), W, H, tr[1], tr[2])
    import decode
    rows = decode.decode(rep)["rounds"]
    at = {r: [rows[r][team]["titanium_collected"], rows[r][team]["kinds"].get("harvester", 0), rows[r][team]["titanium"]]
          for r in AT if r < len(rows)}
    return seat, {"replay": os.path.basename(rep), "tr": tr[0], "server": [ex["final"]["collected"],
                  ex["final"]["harvesters"], ex["final"]["titanium"]], "server_rounds": len(rows), "server_at": at,
                  "other": ex["other"]}


def cut_to(m, ours, rex):
    """rex limited to our builders (by spawn) and, for a capped opening, to the cap; our extra keys kept"""
    hz = horizon(m, ours)
    full = hz == BIG
    out = {k: v for k, v in ours.items() if k not in ("ops", "spawns", "deaths")}
    out["spawns"], out["deaths"], out["ops"] = [], [], {}
    rsp = [tuple(x) for x in rex["spawns"]]
    for k, sp in enumerate(ours["spawns"]):
        sp = tuple(sp)
        if sp not in rsp:
            out["spawns"].append(sp)
            out["deaths"].append(ours["deaths"][k])
            out["ops"][k] = ours["ops"].get(k, [])
            continue
        j = rsp.index(sp)
        out["spawns"].append(sp)
        out["deaths"].append(rex["deaths"][j] if full else ours["deaths"][k])
        out["ops"][k] = [a for a in rex["ops"].get(j, []) if (a[2] if a[0] in ("p", "q") else a[1]) <= hz]
    return out


def main():
    if sys.argv[1] == "--seat":
        mod, m, x, y, outp = sys.argv[2:7]
        for mo, mm, c, s in tables():
            if (mo, mm, c) == (mod, m, (int(x), int(y))):
                rex, info = rex_seat(mo, mm, c, s)
                seat = cut_to(mm, s, rex)
                seat["src"] = "v105 " + str(s["src"])[:60]
                json.dump({"map": mm, "core": list(c), "seat": seat, "info": info}, open(outp, "w"))
                print("wrote", outp, info)
                return
        sys.exit("no such seat")
    outp = sys.argv[1]
    with open(outp, "w") as fo:
        for mod, m, c, s in tables():
            row = {"mod": mod, "map": m, "core": c, "src": str(s.get("src"))[:70], "team": s.get("team")}
            rex, info = rex_seat(mod, m, c, s)
            if rex is None:
                row["status"] = info
                mt = re.search(r"([0-9a-f]{8}-[0-9a-f-]+?)_game_(\d)", row["src"])
                row["need"] = "%s %s" % mt.groups() if mt else None
            else:
                row.update(info)
                cmp = compare(m, s, rex)
                row.update({"full": cmp["full"], "hz": cmp["hz"], "miss_bd": cmp.get("miss_bd", 0),
                            "miss_m": cmp.get("miss_m", 0), "miss_m_tail": cmp.get("miss_m_tail", 0), "missing": cmp["missing"], "extra": cmp["extra"],
                            "order": cmp["order"], "unmatched": cmp["unmatched"], "deaths": cmp["deaths"],
                            "missing_ops": {k: v["missing"] for k, v in cmp["builders"].items() if v["missing"]},
                            "extra_ops": {k: v["extra"] for k, v in cmp["builders"].items() if v["extra"]}})
            fo.write(json.dumps(row) + "\n")
            print(mod, m, c, row.get("status") or (row["tr"], "full" if row["full"] else "cap", "missing bd/m/tail", row["miss_bd"], row["miss_m"], row["miss_m_tail"],
                  "extra", row["extra"], "order", row["order"], "unmatched", row["unmatched"], "deaths", row["deaths"],
                  "server", row["server"], row["other"]))


if __name__ == "__main__":
    main()
