"""Per-game features for open-map games (games.json from inventory.py) -> feats.jsonl (one row per game).
Zones are walking-distance zones from the replay header (4-connected, walls/void blocked, as tools/mapclass.py):
for side X, a tile is own if d_X < d_Y - 2, center if |d_X - d_Y| <= 2, enemy otherwise (mapclass 'central' rule).
python3 -I feats.py  (reads replays from the scratch caches; no replay is written into the repo)"""
import collections, json, multiprocessing as mp, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
INF = 10 ** 9
TURRET = ("sentinel", "gunner", "spike", "launcher")
CHK = (25, 50, 100, 200, 300, 500, 999)


def dists(rows, foot):
    h, w = len(rows), len(rows[0])
    ok = lambda x, y: 0 <= x < w and 0 <= y < h and rows[y][x] not in "15"
    d = {p: 0 for p in foot if ok(*p)}
    q = collections.deque(d)
    while q:
        x, y = q.popleft()
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if ok(*n) and n not in d:
                d[n] = d[(x, y)] + 1
                q.append(n)
    return d


def zone_of(dX, dY, p):
    a, b = dX.get(p, INF), dY.get(p, INF)
    if a < b - 2:
        return "own"
    if b < a - 2:
        return "enemy"
    return "center"


def alive(l, r):
    return l["born"] <= r and (l["died"] is None or l["died"] > r)


def side_feats(d, X, Y, dist):
    L = d["lifetimes"]
    dX, dY = dist[X], dist[Y]
    z = lambda x, y: zone_of(dX, dY, (x, y))
    mine = [l for l in L if l["team"] == X]
    theirs = [l for l in L if l["team"] == Y]
    f = {}
    B = [l for l in mine if l["kind"] == "builder_bot"]
    f["builders_built"] = len(B)
    f["builder_born"] = sorted(l["born"] for l in B)[:12]
    f["builders_alive"] = {r: sum(alive(l, r) for l in B) for r in CHK}
    wz = {}
    for lo, hi in ((0, 50), (50, 150), (150, 400), (400, 1001)):
        c = collections.Counter()
        for l in B:
            for r, x, y in l.get("path", []):
                if lo <= r < hi:
                    c[z(x, y)] += 1
        n = sum(c.values()) or 1
        wz["%d-%d" % (lo, hi)] = {k: round(c[k] / n, 2) for k in ("own", "center", "enemy")} | {"n": sum(c.values())}
    f["builder_zone"] = wz
    # deepest builder incursion: first round a builder stands on an enemy-zone tile, and min distance to enemy core
    inc = [(r, x, y) for l in B for r, x, y in l.get("path", []) if z(x, y) == "enemy"]
    f["first_builder_in_enemy_zone"] = min((r for r, _, _ in inc), default=None)
    near = [(r, dY.get((x, y), INF)) for l in B for r, x, y in l.get("path", [])]
    f["min_dist_to_enemy_core_by"] = {r: min((dd for rr, dd in near if rr <= r), default=None) for r in (50, 100, 200, 400)}
    H = [l for l in mine if l["kind"] == "harvester"]
    f["harv"] = sorted(([l["born"], l["x"], l["y"], z(l["x"], l["y"]), l["died"]] for l in H), key=lambda a: a[:3])
    f["harv_alive"] = {r: collections.Counter(z(l["x"], l["y"]) for l in H if alive(l, r)) for r in CHK}
    C = [l for l in mine if l["kind"] in ("conveyor", "splitter", "bridge")]
    f["conv_alive"] = {r: collections.Counter(z(l["x"], l["y"]) for l in C if alive(l, r)) for r in (50, 100, 200, 500)}
    f["conv_built"] = len(C)
    f["conv_lost"] = sum(1 for l in C if l["died"] is not None and l["died"] < d["result"]["turns"] - 1)
    f["first_conv_center"] = min((l["born"] for l in C if z(l["x"], l["y"]) == "center"), default=None)
    f["first_conv_enemy"] = min((l["born"] for l in C if z(l["x"], l["y"]) == "enemy"), default=None)
    other = [l for l in mine if l["kind"] not in ("builder_bot", "core", "harvester", "conveyor", "splitter", "bridge")]
    f["structs"] = sorted(([l["born"], l["kind"], l["x"], l["y"], z(l["x"], l["y"]), l["died"]] for l in other), key=lambda a: a[:4])
    f["kinds_built"] = dict(collections.Counter(l["kind"] for l in mine))
    # damage this side dealt: victims of the other team that took damage, by kind; killed = took damage and died
    hit = {}
    for e in d["events"]:
        if e[1] == "damage" and e[3] == Y:
            hit.setdefault(e[2], e[0])
    tk = {l["id"]: l for l in theirs}
    f["dealt_first"] = min(hit.values(), default=None)
    kills = collections.Counter()
    kill_list = []
    for i, r0 in hit.items():
        l = tk.get(i)
        if l and l["died"] is not None and l["died"] < d["result"]["turns"] - 1:
            kills[l["kind"]] += 1
            kill_list.append([l["died"], l["kind"], l["x"], l["y"], zone_of(dY, dX, (l["last_x"], l["last_y"]))])
    f["kills"] = dict(kills)
    f["kill_list"] = sorted(kill_list)[:40]
    f["attacks"] = sorted([e[0], e[6], e[7], z(e[6], e[7])] for e in d["events"] if e[1] == "attack" and e[3] == X)[:60]
    f["fires"] = sum(1 for e in d["events"] if e[1] == "fire" and e[2] == X)
    f["first_fire"] = min((e[0] for e in d["events"] if e[1] == "fire" and e[2] == X), default=None)
    core = [l for l in theirs if l["kind"] == "core"][0]
    f["enemy_core_first_dmg"] = min((e[0] for e in d["events"] if e[1] == "damage" and e[3] == Y and e[4] == "core"), default=None)
    f["enemy_core_hp_last"] = core["hp_last"]
    R = d["rounds"]
    f["ti_col"] = {r: R[min(r, len(R) - 1)][X]["titanium_collected"] for r in CHK}
    f["ti"] = {r: R[min(r, len(R) - 1)][X]["titanium"] for r in CHK}
    f["v_col_last"] = R[-1][X]["voltium_collected"]
    return f


def one(g):
    try:
        d = decode.decode(g["path"], True)
    except Exception as e:  # noqa: BLE001
        return dict(g, err=str(e))
    rows = d["header"]["rows"]
    dist = {}
    for c in d["header"]["cores"]:
        x, y = c["pos"]
        dist[c["team"]] = dists(rows, [(x + dx, y + dy) for dx in (0, 1) for dy in (0, 1)])
    ores = []
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in "24":
                ores.append([x, y, "ti" if ch == "2" else "v", dist["A"].get((x, y), INF), dist["B"].get((x, y), INF)])
    out = dict(g)
    out.pop("path", None)
    out["coreA"] = [c["pos"] for c in d["header"]["cores"] if c["team"] == "A"][0]
    out["ores"] = ores
    out["turns_dec"] = d["result"]["turns"]
    out["sides"] = {"A": side_feats(d, "A", "B", dist), "B": side_feats(d, "B", "A", dist)}
    return out


if __name__ == "__main__":
    G = [g for g in json.load(open(os.path.join(HERE, "games.json"))) if g["path"]]
    with mp.Pool(4) as p, open(os.path.join(HERE, "feats.jsonl"), "w") as o:
        n = 0
        for r in p.imap_unordered(one, G, chunksize=4):
            o.write(json.dumps(r, default=lambda c: dict(c)) + "\n"); n += 1
    print(n, "games")
