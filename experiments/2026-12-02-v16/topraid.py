"""The r0 builder ("raider") of each team, server or local replays (raid domain study, user 2026-12-02 22:xx: when top
teams do something we can't, dig into their replays).

  python3 -I experiments/2026-12-02-v16/topraid.py server INFO_DIR REPLAY_DIR [OUT.jsonl]   (<id>_g<N>.replay26)
  python3 -I experiments/2026-12-02-v16/topraid.py local RUN_DIR [OUT.jsonl]                 (run_set.py output; our seat)

Per raider: arrival on the enemy side (first round Manhattan-nearer the enemy core than its own), its builds in order
(kind, round, what the tile touches: enemy harvester / enemy line / ore / Chebyshev <= 3 of the enemy core), death round
and cause (mine, or the shooter kinds / builder attacks on its tile in its last 8 rounds), enemy harvesters / conveyors
killed by its spikes (a damage to hp <= 0 on a spike's 8 tiles the round that spike fired), enemy builders killed by its
mines. Prints one summary row per team."""
import glob
import json
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode as D  # noqa: E402


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def core_dist(p, c):
    dx = 0 if c[0] <= p[0] <= c[0] + 1 else min(abs(p[0] - c[0]), abs(p[0] - c[0] - 1))
    dy = 0 if c[1] <= p[1] <= c[1] + 1 else min(abs(p[1] - c[1]), abs(p[1] - c[1] - 1))
    return dx + dy, max(dx, dy)


def study(path, seat):
    d = D.decode(path, with_entities=True)
    other = "B" if seat == "A" else "A"
    cores = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
    rows = d["header"]["rows"]
    ore = set()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if str(ch) in ("2", "4"):
                ore.add((x, y))
    bots = [x for x in d["lifetimes"] if x["kind"] == "builder_bot" and x["team"] == seat and x["born"] == 0]
    if not bots:
        return None
    rb = bots[0]
    rid = rb["id"]
    path_ = [(rb["born"], rb["x"], rb["y"])] + [tuple(p) for p in rb.get("path", [])]
    arrive = None
    for r, x, y in path_:
        if core_dist((x, y), cores[other])[0] < core_dist((x, y), cores[seat])[0]:
            arrive = r
            break
    ev = d["events"]
    # enemy pieces alive by round (place / remove)
    born, gone = {}, {}
    for e in ev:
        if e[1] == "place" and e[3] == other and e[4] in ("harvester", "conveyor", "splitter"):
            born[(e[5], e[6], e[2])] = (e[0], e[4])
        elif e[1] == "remove" and e[3] == other and e[4] in ("harvester", "conveyor", "splitter"):
            gone[e[2]] = e[0]

    def touching(r, x, y):
        h = c = False
        for (bx, by, bid), (br, k) in born.items():
            if br <= r and gone.get(bid, 10 ** 6) > r and max(abs(bx - x), abs(by - y)) <= 1:
                if k == "harvester":
                    h = True
                else:
                    c = True
        return h, c

    places = {(e[0], e[5], e[6]): (e[4], e[2]) for e in ev if e[1] == "place" and e[3] == seat}
    builds = []
    spikes = {}
    mines = {}
    for e in ev:
        if e[1] == "build_action" and e[2] == rid:
            r, tx, ty = e[0], e[6], e[7]
            k, eid = places.get((r, tx, ty), ("?", None))
            h, c = touching(r, tx, ty)
            tag = "+".join(t for t, v in (("H", h), ("L", c), ("ore", (tx, ty) in ore),
                                         ("core3", core_dist((tx, ty), cores[other])[1] <= 3)) if v) or "-"
            builds.append((r, k, tx, ty, tag))
            if k == "spike":
                spikes[(tx, ty)] = r
            elif k == "mine":
                mines[(tx, ty)] = r
    died = rb["died"]
    cause = None
    if died is not None:
        pos = (rb["last_x"], rb["last_y"])
        src = Counter()
        for e in ev:
            if died - 8 <= e[0] <= died:
                if e[1] == "mine" and e[3] == rid:
                    src["mine"] += 99
                elif e[1] == "fire" and e[2] == other and (e[6], e[7]) == pos:
                    src[e[3]] += 1
                elif e[1] == "attack" and e[3] == other and (e[6], e[7]) == pos:
                    src["builder"] += 1
                elif e[1] == "launch" and e[3] == rid:
                    src["thrown"] += 1
        cause = src.most_common(1)[0][0] if src else "other"
    # kills by its spikes: the round a spike of ours at s fired, enemy pieces on its 8 tiles dropping to hp <= 0
    fired = defaultdict(set)
    for e in ev:
        if e[1] == "fire" and e[2] == seat and e[3] == "spike" and (e[4], e[5]) in spikes:
            fired[e[0]].add((e[4], e[5]))
    kh = kc = 0
    for e in ev:
        if e[1] == "damage" and e[3] == other and e[4] in ("harvester", "conveyor", "splitter") and e[8] <= 0:
            if any(cheb(s, (e[5], e[6])) == 1 for s in fired.get(e[0], ())):
                if e[4] == "harvester":
                    kh += 1
                else:
                    kc += 1
    km = sum(1 for e in ev if e[1] == "mine" and (e[4], e[5]) in mines)
    return {"arrive": arrive, "builds": builds, "died": died, "cause": cause, "kill_h": kh, "kill_c": kc,
            "mine_kills": km, "turns": d["result"]["turns"]}


def summary(team, rs):
    n = len(rs)
    arr = [r["arrive"] for r in rs if r["arrive"] is not None]
    first = Counter(r["builds"][0][1] for r in rs if r["builds"])
    kinds = Counter(b[1] for r in rs for b in r["builds"])
    tags = Counter(b[1] + ":" + b[4] for r in rs for b in r["builds"] if b[1] in ("spike", "sentinel", "barrier", "mine"))
    seq = Counter(" ".join(b[1][:3] for b in r["builds"][:5]) for r in rs)
    life = [(r["died"] if r["died"] is not None else r["turns"]) for r in rs]
    causes = Counter(r["cause"] for r in rs if r["died"] is not None)
    print("== %s: raiders %d, enemy side by r%.1f (n %d), life %.0f rounds (dead %d)" % (
        team, n, sum(arr) / max(1, len(arr)), len(arr), sum(life) / max(1, n), sum(r["died"] is not None for r in rs)))
    print("   builds per raider %.1f; first build %s" % (sum(len(r["builds"]) for r in rs) / max(1, n), dict(first)))
    print("   kinds %s" % dict(kinds))
    print("   placed by what it touches %s" % dict(tags.most_common(12)))
    print("   first five builds (top) %s" % seq.most_common(4))
    print("   death causes %s" % dict(causes))
    print("   per raider: enemy harvesters killed by its spikes %.2f, lines %.2f, enemy builders killed by its mines %.2f" % (
        sum(r["kill_h"] for r in rs) / max(1, n), sum(r["kill_c"] for r in rs) / max(1, n),
        sum(r["mine_kills"] for r in rs) / max(1, n)))


mode = sys.argv[1]
out = []
byteam = defaultdict(list)
if mode == "server":
    info, rep = sys.argv[2], sys.argv[3]
    for p in sorted(glob.glob(os.path.join(rep, "*_g*.replay26"))):
        mid = os.path.basename(p).split("_g")[0]
        try:
            m = json.load(open(os.path.join(info, mid + ".json")))["match"]
        except Exception:
            continue
        for seat, name in (("A", m["teamAName"]), ("B", m["teamBName"])):
            try:
                res = study(p, seat)
            except Exception as ex:
                sys.stderr.write("skip %s %s %s\n" % (p, seat, ex))
                continue
            if res:
                res.update({"team": name, "file": os.path.basename(p), "seat": seat})
                byteam[name].append(res)
                out.append(res)
    dest = sys.argv[4] if len(sys.argv) > 4 else None
else:
    for p in sorted(glob.glob(os.path.join(sys.argv[2], "*.r26"))):
        seat = os.path.basename(p).split("_")[-3]
        res = study(p, seat)
        if res:
            res.update({"team": "us", "file": os.path.basename(p), "seat": seat})
            byteam["us"].append(res)
            out.append(res)
    dest = sys.argv[3] if len(sys.argv) > 3 else None
for t in sorted(byteam):
    summary(t, byteam[t])
if dest:
    with open(dest, "w") as f:
        for r in out:
            f.write(json.dumps(r) + "\n")
