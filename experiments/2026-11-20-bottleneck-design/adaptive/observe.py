#!/usr/bin/env python3
"""What can our side SEE, and when? Server band games of our version 5 (bots/v4d), read only, no game is run.

For every non-held-out game of the challenge set `band` (tools/replay/holdout.py first, then graphfeat.refuse_holdout;
a refused game is counted and never decoded) this writes one row with
  truth  per enemy entity kind (spike, sentinel, gunner, launcher, barrier): [born, cheb distance to our core footprint,
         in our half, extra] for every such entity ever placed; first enemy builder attack on a building of ours;
         first core damage; first round an enemy builder stood in our half
  seen   the same entities with the first round at least one of OUR code-running units (core, builder, turret) had the
         entity inside its vision radius (rules: vision r^2 core 36 from the footprint R-CORE-02, builder 20, gunner 13,
         sentinel 32, launcher 26, spike 8: docs/florent-docs.md:1699-1708; walls do not block sensing R-VIS-01)
  eco    our titanium_collected / voltium_collected / voltium+ammo stock at checkpoints, GO/PLACE/FIRE rounds (losstag)
Approximation: visibility is evaluated on the board at the END of each round (a unit senses during its own turn).
Vision is evaluated up to round VMAX; truth uses the whole game.

Usage: python3 -I observe.py --out observe.jsonl [--jobs 2] [--limit N]"""
import argparse
import json
import os
import sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
import graphfeat  # noqa: E402
import holdout  # noqa: E402
import losstag  # noqa: E402

SCRATCH = os.environ.get("FLORENT_SCRATCH") or "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/florent/replays/"
VIS = {"core": 36, "builder_bot": 20, "gunner": 13, "sentinel": 32, "launcher": 26, "spike": 8}
KINDS = ("spike", "sentinel", "gunner", "launcher", "barrier", "conveyor", "harvester")
VMAX = 400
CHECK = (20, 30, 40, 50, 60, 80, 100, 150, 200)


def read_jsonl(p):
    out = []
    for line in open(p):
        line = line.strip()
        if line:
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    return out


def foot(c):
    return [(c[0] + dx, c[1] + dy) for dx in (0, 1) for dy in (0, 1)]


def cheb(p, ft):
    return min(max(abs(p[0] - q[0]), abs(p[1] - q[1])) for q in ft)


def d2f(p, ft):
    return min((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 for q in ft)


def sent_hits(x, y, dr, ft):
    """Does a sentinel at (x, y) facing dr have a core tile on its line (5 straight, 4 diagonal: R-TUR-02)?"""
    v = graphfeat.DVEC.get(dr)
    if v is None:
        return False
    n = 5 if 0 in v else 4
    return any((x + v[0] * k, y + v[1] * k) in ft for k in range(1, n + 1))


def measure(job):
    path, us = job
    them = "B" if us == "A" else "A"
    D = decode.decode(path, with_entities=True)
    cores = {c["team"]: tuple(c["pos"]) for c in D["header"]["cores"]}
    fu, ft_ = foot(cores[us]), foot(cores[them])
    fus = set(fu)

    def half(p):
        return d2f(p, fu) < d2f(p, ft_)
    truth = {k: {} for k in KINDS}
    for lf in D["lifetimes"]:
        if lf["team"] == them and lf["kind"] in truth:
            p = (lf["x"], lf["y"])
            truth[lf["kind"]][lf["id"]] = {"born": lf["born"], "died": lf["died"], "cheb": cheb(p, fu), "half": half(p),
                                           "x": p[0], "y": p[1],
                                           "core_line": sent_hits(p[0], p[1], lf["dir"], fus) if lf["kind"] == "sentinel" else None}
    our_tiles = {}       # (x,y) -> kind of our building standing there (rebuilt from events)
    first = {"attack_on_us": None, "core_hit": None, "ebot_half": None, "our_bld_lost": None, "our_bot_lost": None,
             "our_bot_hit": None, "core_hit_by": None}
    kind_at = {}
    for e in D["events"]:
        r, k = e[0], e[1]
        if k == "place" and e[3] == us and e[4] != "builder_bot":
            our_tiles[(e[5], e[6])] = e[4]
        elif k == "remove" and e[3] == us:
            if e[4] == "builder_bot":
                if first["our_bot_lost"] is None:
                    first["our_bot_lost"] = r
            else:
                our_tiles.pop((e[5], e[6]), None)
        elif k == "attack" and e[3] == them and first["attack_on_us"] is None and ((e[6], e[7]) in our_tiles or (e[6], e[7]) in fus):
            first["attack_on_us"] = r
        elif k == "damage" and e[3] == us:
            if e[4] == "core" and first["core_hit"] is None:
                first["core_hit"] = r
            if e[4] == "builder_bot" and first["our_bot_hit"] is None:
                first["our_bot_hit"] = r
            if e[4] not in ("core", "builder_bot") and first["our_bld_lost"] is None:
                first["our_bld_lost"] = r          # first damage to a building of ours (not necessarily destroyed)
    # who hit the core first: enemy shots/attacks in the round of the first core hit
    if first["core_hit"] is not None:
        r0 = first["core_hit"]
        by = set()
        for e in D["events"]:
            if e[0] == r0 and e[1] == "fire" and e[2] == them:
                by.add(e[3])
            if e[0] == r0 and e[1] == "attack" and e[3] == them and (e[6], e[7]) in fus:
                by.add("builder")
        first["core_hit_by"] = sorted(x for x in by if x)
    seen = {k: {} for k in KINDS}       # id -> first round seen
    bots = {}                           # enemy bot id -> {"seen": r, "core_vis": r, "c4": r (cheb<=4 of core, seen)}
    ebot_core_count = {}                # round -> enemy bots inside core vision (rounds <= 200)
    for st in graphfeat.iter_states(path):
        r = st.r
        if r > VMAX:
            break
        viewers = []
        for e in st.ents:
            if e["team"] == us and e["kind"] in VIS and e["kind"] != "core":
                viewers.append((e["x"], e["y"], VIS[e["kind"]]))
        ncore = 0
        for e in st.ents:
            if e["team"] != them:
                continue
            p = (e["x"], e["y"])
            k = e["kind"]
            if k == "builder_bot":
                if first["ebot_half"] is None and half(p):
                    first["ebot_half"] = r
                b = bots.setdefault(e["id"], {"seen": None, "core_vis": None, "c4": None, "born": r})
                cv = d2f(p, fu) <= VIS["core"]
                if cv:
                    ncore += 1
                if b["c4"] is not None:
                    continue
                vis = cv or any((p[0] - v[0]) ** 2 + (p[1] - v[1]) ** 2 <= v[2] for v in viewers)
                if vis:
                    if b["seen"] is None:
                        b["seen"] = r
                    if cv and b["core_vis"] is None:
                        b["core_vis"] = r
                    if cheb(p, fu) <= 4:
                        b["c4"] = r
            elif k in seen and e["id"] not in seen[k]:
                if d2f(p, fu) <= VIS["core"] or any((p[0] - v[0]) ** 2 + (p[1] - v[1]) ** 2 <= v[2] for v in viewers):
                    seen[k][e["id"]] = r
        if r <= 200 and ncore:
            ebot_core_count[r] = ncore
    rows = D["rounds"]
    eco = {}
    for c in CHECK:
        if c < len(rows):
            a = rows[c][us]
            eco[c] = {"tc": a["titanium_collected"], "vc": a["voltium_collected"], "stock": a["ammo"] // 2 + a["voltium"],
                      "ti": a["titanium"], "harv": a["kinds"].get("harvester", 0), "bots": a["kinds"].get("builder_bot", 0),
                      "core_hp": a["core_hp"], "e_bots": rows[c][them]["kinds"].get("builder_bot", 0)}
    m = losstag.analyze(path, us, "v3")["metrics"]
    stg = m["strike"] or {}
    ent = {}
    for k in KINDS:
        ent[k] = [[t["born"], seen[k].get(i), t["cheb"], int(t["half"]), t["died"], t["core_line"], t["x"], t["y"]]
                  for i, t in sorted(truth[k].items(), key=lambda kv: kv[1]["born"])]
    return {"first": first, "ent": ent, "bots": sorted(([b["born"], b["seen"], b["core_vis"], b["c4"]] for b in bots.values()),
                                                       key=lambda x: x[0]),
            "ebot_core_count": ebot_core_count, "eco": eco, "mode": stg.get("mode"), "go": stg.get("go"),
            "place": stg.get("place"), "fire": stg.get("fire"), "turns": m["turns"], "core_us": cores[us],
            "core_them": cores[them], "size": [D["header"]["width"], D["header"]["height"]]}


def refused(path, mp, opp):
    try:
        graphfeat.refuse_holdout(path, mp, opp)
    except SystemExit as e:
        return str(e)
    return None


def one(job):
    row, path, us = job
    try:
        row.update(measure((path, us)))
    except Exception as e:  # noqa: BLE001
        row["error"] = "%s: %s" % (type(e).__name__, str(e)[:200])
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--set", default="band")
    ap.add_argument("--version", type=int, default=5)
    a = ap.parse_args()
    if a.jobs > 2:
        raise SystemExit("at most 2 workers")
    H = holdout.Holdout(ROOT)
    want = set(c["match_id"] for c in read_jsonl(os.path.join(ROOT, "ops", "challenges.jsonl"))
               if c.get("set") == a.set and c.get("match_id"))
    jobs, skipped = [], []
    for r in read_jsonl(os.path.join(ROOT, "ops", "results.jsonl")):
        if r["match_id"] not in want or r.get("our_version") != a.version:
            continue
        opp = r.get("opponent") or {}
        for g in r.get("games", []):
            row = {"match_id": r["match_id"], "game": g["n"], "map": g["map"], "opponent": opp.get("team_name"),
                   "seat": g["our_side"], "won": g.get("we_won"), "win_condition": g.get("win_condition")}
            path = os.path.join(SCRATCH, "%s_game_%s.replay26" % (r["match_id"], g["n"]))
            why = H.why(r["match_id"], g["map"], opp.get("team_id")) or (g.get("scored_map") and "c: sealed scoring map") \
                or refused(path, g["map"], opp.get("team_id"))
            if why or not os.path.isfile(path):
                row["skipped"] = why or "missing replay"
                skipped.append(row)
                continue
            jobs.append((row, path, g["our_side"]))
    if a.limit:
        jobs = jobs[:a.limit]
    with Pool(a.jobs) as pool, open(a.out, "w") as fh:
        n = 0
        for row in pool.imap(one, jobs):
            fh.write(json.dumps(row, sort_keys=True) + "\n")
            fh.flush()
            n += 1
        for row in skipped:
            fh.write(json.dumps(row, sort_keys=True) + "\n")
    print("games written %d (decoded %d, skipped %d)" % (n + len(skipped), n, len(skipped)))


if __name__ == "__main__":
    main()
