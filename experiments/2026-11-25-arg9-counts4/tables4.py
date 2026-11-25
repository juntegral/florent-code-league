"""Tables for counts4 from out/preempt.jsonl + out/games4.jsonl. python3 -I tables4.py > tables4.md.  * = n < 10."""
import json, os, collections, statistics
HERE = os.path.dirname(os.path.abspath(__file__))
R = [json.loads(l) for l in open(os.path.join(HERE, "out", "preempt.jsonl"))]
GM = [json.loads(l) for l in open(os.path.join(HERE, "out", "games4.jsonl"))]
PIN = ["EMPEROR Tung", "Pantheon", "Torsko", "Cookie SE", "Erebus"]
GROUPS = [("ALL", lambda r: True), ("r1-8", lambda r: r["band"] == "r1-8"), ("r9-25", lambda r: r["band"] == "r9-25")] + \
         [(p, (lambda p: lambda r: r["opp"] == p)(p)) for p in PIN]


def q(v, p):
    v = sorted(v)
    if not v:
        return None
    k = (len(v) - 1) * p
    lo = int(k)
    hi = min(lo + 1, len(v) - 1)
    return v[lo] + (v[hi] - v[lo]) * (k - lo)


def med(v):
    if not v:
        return "-"
    f = lambda x: ("%g" % round(x, 1))
    return "%s (%s-%s)" % (f(q(v, .5)), f(q(v, .25)), f(q(v, .75)))


def pct(a, n):
    return "-" if n == 0 else "%d%%" % round(100.0 * a / n)


def star(n):
    return "*" if n < 10 else ""


def cell(a, n):
    return "%d/%d %s%s" % (a, n, pct(a, n), star(n))


def grp(rows, name=None):
    return [(g, [r for r in rows if f(r)]) for (g, f) in GROUPS]


def table(title, cols, rowsfn, note=None):
    print("\n### %s\n" % title)
    if note:
        print(note + "\n")
    print("| group | n | " + " | ".join(cols[0]) + " |")
    print("|---|---|" + "---|" * len(cols[0]))
    for g, rs in grp(R):
        print("| %s | %d%s | " % (g, len(rs), star(len(rs))) + " | ".join(rowsfn(rs)) + " |")


print("# counts4 tables (arg9 section 14.9). n = enemy spikes that came to our existing line (counts3 part1 set). `*` = n < 10.\n")
print("Spikes %d in %d games (of %d filtered games). Snapshot r = state after turn r. Window W=30 rounds before b; pre-emption window k=1..10.\n" % (len(R), len({r['gid'] for r in R}), len(GM)))

# 1 attribution
def t1(rs):
    c = collections.Counter(r["attr"] for r in rs)
    n = len(rs)
    nb = len({(r["gid"], r["bid"]) for r in rs if r["bid"] is not None})
    return [cell(c[k], n) for k in ("event", "event_multi", "adjacent", "ambiguous", "none")] + [str(nb)]
table("1.0 builder attribution", [["event", "event_multi", "adjacent", "ambiguous", "none", "distinct builders"]], t1,
      "event = the builder_build event on S's tile at b by an enemy builder; adjacent = no event, the only enemy builder orthogonally adjacent at snapshot b.")
RB = [r for r in R if r["bid"] is not None]
def only_b(f):
    return lambda rs: f([r for r in rs if r["bid"] is not None])

# 1 path, window
def t1w(rs):
    n = len(rs)
    o = []
    bw = sum(1 for r in rs if r.get("born_in_window"))
    o.append(cell(bw, n))
    for key, cen in (("in6", "in6_censored"), ("in3", "in3_censored")):
        ent = [r for r in rs if r.get(key + "_t") is not None and not r[cen]]
        cens = [r for r in rs if r.get(key + "_t") is not None and r[cen]]
        never = n - len(ent) - len(cens)
        o.append("%d/%d/%d" % (len(ent), len(cens), never))
        o.append(med([r[key + "_lead"] for r in ent]))
    return o
def wrap(f):
    return lambda rs: f([r for r in rs if r["bid"] is not None and "t0" in r])
table("1.1 builder path in [b-30, b] (window)", [["builder born in window", "in6: entered / already inside at window start / never", "in6 lead b-t (entered)", "in3: entered / already inside / never", "in3 lead (entered)"]], wrap(t1w),
      "in6 = first round the builder is within Chebyshev 6 of our core; in3 = within Chebyshev 3 of S's tile. 'already inside' = first observed position in the window already satisfies it (lead is a lower bound then, so excluded from the lead median). n = spikes with an attributed builder.")

def t1o(rs):
    n = len(rs)
    o = []
    c = collections.Counter(r.get("origin") for r in rs)
    o.append(" ".join("%s %s" % (k, cell(c[k], n)) for k in ("front", "flank", "back")) + " none %s" % cell(c[None], n))
    c = collections.Counter(r.get("entry_class") for r in rs)
    o.append(" ".join("%s %s" % (k, cell(c[k], n)) for k in ("front", "flank", "back")) + " none %s" % cell(c[None], n))
    c = collections.Counter(r.get("start_class") for r in rs)
    o.append(" ".join("%s %s" % (k, cell(c[k], n)) for k in ("front", "flank", "back")))
    return o
table("1.2 where the builder came from (window), angle to the our-core to enemy-core axis: front <= 45, flank 45-135, back > 135", [["origin = last tile outside Cheb 6 before entry", "entry tile (first tile within Cheb 6)", "position at window start"]], wrap(t1o),
      "origin none = already inside at window start (no outside tile observed).")

def t1l(rs):
    n = len(rs)
    o = []
    ent = [r for r in rs if r.get("life_in6_t") is not None]
    o.append("%d / lead %s" % (len(ent), med([r["life_in6_lead"] for r in ent])))
    ent3 = [r for r in rs if r.get("life_in3_t") is not None]
    o.append("%d / lead %s" % (len(ent3), med([r["life_in3_lead"] for r in ent3])))
    c = collections.Counter(r.get("life_origin") for r in rs)
    o.append(" ".join("%s %d" % (k, c[k]) for k in ("front", "flank", "back")) + " none %d" % c[None])
    return o
table("1.3 builder over its whole life up to b (not windowed)", [["ever within Cheb 6 of our core / lead b-t", "ever within Cheb 3 of S / lead", "origin (life)"]], wrap(t1l),
      "A builder that stays near our core for a long time has a large lead; this counts lingering, not arrival.")

# 2 visibility
def t2(rs):
    n = len(rs)
    o = []
    for key in ("lead_all", "lead_bc"):
        seen = [r for r in rs if r.get(key) is not None and not r["seen_censored"]] if key == "lead_all" else \
               [r for r in rs if r.get(key) is not None]
        o.append("%d/%d" % (len([r for r in rs if r.get(key) is not None]), n))
        L = [r[key] for r in rs if r.get(key) is not None]
        o.append(med(L))
    unseen = sum(1 for r in rs if r.get("lead_all") is None)
    L = [r["lead_all"] for r in rs if r.get("lead_all") is not None]
    for k in (1, 5, 10):
        o.append(cell(sum(1 for x in L if x >= k), n))
    o.append(cell(sum(1 for r in rs if r.get("lead_all") is not None and r["seen_censored"]), n))
    U = [r["lead_all"] for r in rs if r.get("lead_all") is not None and not r["seen_censored"]]
    o.append("%d / %s" % (len(U), med(U)))
    o.append(med([r["life_lead_all"] for r in rs if r.get("life_lead_all") is not None]))
    return o
table("2.1 visibility of the builder (window [b-30, b])", [["seen (all units) / n", "lead b-t median (Q1-Q3)", "seen builders+core only / n", "lead (b+c)", "lead >= 1", "lead >= 5", "lead >= 10", "of which already seen at window start (lead capped 30)", "first seen inside window (not censored): n / lead", "whole life: lead_all"]], wrap(t2),
      "seen = some our unit within vision radius² of the builder's snapshot-t tile (builders 20, core 36 over 4 tiles, gunner 13, sentinel 32, launcher 26, spike 8 per docs/florent-docs.md:1366,1370; no occlusion). all = with turrets; b+c = builders and core only (the counts2 approximation). Lead median is over seen spikes; cells 'lead >= k' have denominator = all attributed spikes.")

def t2b(rs):
    n = len(rs)
    return [cell(sum(1 for r in rs if r["our_unit_cheb1_rounds_b10_bm1"] > 0), n),
            cell(sum(1 for r in rs if r["our_unit_cheb1_rounds_b10_b"] > 0), n),
            cell(sum(1 for r in rs if r["our_unit_on_tile_rounds"] > 0), n),
            med([r["our_unit_cheb1_rounds_b10_bm1"] for r in rs if r["our_unit_cheb1_rounds_b10_bm1"] > 0])]
table("2.2 our builder within Chebyshev 1 of S's tile in [b-10, b]", [["any round in b-10..b-1", "any round in b-10..b", "ON S's tile in b-10..b-1", "rounds (b-10..b-1) when >0, median"]], t2b,
      "R-BLD-02: only a conveyor can be built on a tile where a Builder Bot stands (rules/register.jsonl:32, engine P02 confirmed; doc silent). 'On the tile' in an earlier snapshot is not a block at b unless the unit stays; snapshot order inside a round is not known.")

# 3 pre-emption
def t3(rs):
    n = len(rs)
    o = []
    for k in (1, 2, 3, 5, 10):
        o.append(cell(sum(1 for r in rs if k in r["feas_k"]), n))
    o.append(cell(sum(1 for r in rs if r["feas_k"]), n))
    o.append(cell(sum(1 for r in rs if r["feas_nobot_k"]), n))
    o.append(cell(sum(1 for r in rs if len(r["empty_k"]) == 10), n))
    o.append(cell(sum(1 for r in rs if r["adj_k"]), n))
    return o
table("3.1 pre-emption feasibility: at snapshot b-k, S's tile empty (no building, buildable terrain) AND orthogonally adjacent to one of our builders", [["feasible at k=1", "k=2", "k=3", "k=5", "k=10", "feasible at some k in 1..10", "same, tile also free of any bot", "tile empty at all k=1..10", "our builder orth-adjacent at some k"]], t3,
      "counts only; says nothing about Ti, cooldown, whether we would have chosen to build. Denominator = all spikes in the group (those with b < k are cut short).")

def t3b(rs):
    n = len(rs)
    return [cell(sum(1 for r in rs if r["rng_gunner"] > 0), n), cell(sum(1 for r in rs if r["line_gunner"] > 0), n),
            cell(sum(1 for r in rs if r["rng_sentinel"] > 0), n), cell(sum(1 for r in rs if r["line_sentinel"] > 0), n),
            cell(sum(1 for r in rs if r["hit_turns"] > 0), n), cell(sum(1 for r in rs if r["hp_lost_ours"] > 0), n),
            cell(sum(1 for r in rs if r["hit_by_turret"] > 0), n), cell(sum(1 for r in rs if r["hit_by_builder"] > 0), n),
            cell(sum(1 for r in rs if r["builder_hp_b"] is not None and r["builder_hp_b"] < 40), n),
            med([r["builder_hp_b"] for r in rs if r["builder_hp_b"] is not None])]
table("3.2 builder vs our gunners / sentinels in [b-10, b]", [["within gunner r² 13 (circle) some round", "on a gunner's forward ray within r² 13", "within sentinel r² 32", "on a sentinel's ray", "lost HP in window", "lost HP traced to our turret/builder", "of which turret", "of which builder", "HP at b < 40", "HP at b median"]], wrap(t3b),
      "range uses snapshot-t positions of the builder and of our turrets (Euclid² <= r² per docs/florent-docs.md:1370); ray = forward line of the turret's facing, obstacles ignored. A hit is an update_hp < 0 on the builder in that turn with an our fire_turret on its tile (this or previous turn tile) or an our builder_attack on it.")

# 4 position along line
def t4(rs):
    n = len(rs)
    c = collections.Counter(r["pos_class"] for r in rs)
    o = [cell(c[k], n) for k in ("core3", "middle", "harv3", "no_core_path", "harvester_only")]
    o.append(cell(sum(1 for r in rs if r.get("pos_both_ends")), n))
    dcs = [r["pos_dc"] for r in rs if r.get("pos_dc") is not None]
    o.append(med(dcs))
    anyc = collections.Counter()
    for r in rs:
        for k in r.get("pos_classes_any", []):
            anyc[k] += 1
    o.append(" ".join("%s %d" % (k, anyc[k]) for k in ("core3", "middle", "harv3", "harvester", "no_core_path")))
    return o
table("4.1 where S's tile lies along our line", [["core3 (beside a line tile within 3 belt steps of the core)", "middle", "harv3 (within 3 steps of a harvester, not core3)", "line not connected to core", "beside harvester only", "short line (core3 and harv3)", "dc median (steps to core of the core-most beside tile)", "any beside tile of class (counts, overlapping)"]], t4,
      "primary class = class of the beside conveyor/splitter with the smallest belt-step distance to the core at snapshot b-1 (dc = 1 for a tile that feeds the core). Belt walk as scene.chain_connected, own implementation `meas4.flow`.")

# 5 open tiles
def t5(rs):
    return [med([r["n_open"] for r in rs]), med([r["n_open_nonore"] for r in rs]), med([r["n_open_alt"] for r in rs]), med([r["n_line"] for r in rs])]
table("4.2 spike-able tiles at snapshot b-1, per spike", [["empty tiles within Cheb 1 of our line AND within Cheb 6 of our core", "same, ore tiles excluded", "alt: line tile within Cheb 6, neighbour any distance", "our line tiles (all)"]], t5,
      "empty = no building, not wall/void, outside our core's 4x4 block (R-SPK-02); units standing on a tile are ignored. median (Q1-Q3).")

print("\n### 4.3 spike-able tiles per game (all filtered games; game = one row; value at snapshot r)\n")
print("| group | games | " + " | ".join("r=%s" % r for r in (20, 30, 40, 60, 80, 100)) + " | spikes per game (games with >=1) |")
print("|---|---|---|---|---|---|---|---|---|")
GG = [("ALL", lambda r: True), ("r1-8", lambda r: r["band"] == "r1-8"), ("r9-25", lambda r: r["band"] == "r9-25")] + \
     [(p, (lambda p: lambda r: r["opp"] == p)(p)) for p in PIN]
for g, f in GG:
    gs = [x for x in GM if f(x)]
    o = []
    for r in (20, 30, 40, 60, 80, 100):
        v = [x["open_at"][str(r)][0] for x in gs if str(r) in x["open_at"]]
        o.append("%s [n=%d%s]" % (med(v), len(v), star(len(v))))
    sp = [x["n_spikes"] for x in gs if x["n_spikes"] > 0]
    print("| %s | %d%s | " % (g, len(gs), star(len(gs))) + " | ".join(o) + " | %s [n=%d] |" % (med(sp), len(sp)))

# per game median at spikes' b
print("\n### 4.4 per game: median of n_open over that game's spikes (games with spikes)\n")
print("| group | games | per-game median n_open: median (Q1-Q3) | min | max |")
print("|---|---|---|---|---|")
for g, f in GROUPS:
    byg = collections.defaultdict(list)
    for r in R:
        if f(r):
            byg[r["gid"]].append(r["n_open"])
    v = [statistics.median(x) for x in byg.values()]
    print("| %s | %d%s | %s | %s | %s |" % (g, len(v), star(len(v)), med(v), min(v) if v else "-", max(v) if v else "-"))

# relation spike share of open tiles
print("\n### 4.5 rounds b of the spikes (context)\n")
print("| group | n | b median (Q1-Q3) | b <= 30 | b <= 60 |")
print("|---|---|---|---|---|")
for g, rs in grp(R):
    print("| %s | %d%s | %s | %s | %s |" % (g, len(rs), star(len(rs)), med([r["b"] for r in rs]), cell(sum(1 for r in rs if r["b"] <= 30), len(rs)), cell(sum(1 for r in rs if r["b"] <= 60), len(rs))))
