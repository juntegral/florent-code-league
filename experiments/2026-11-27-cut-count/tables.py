"""Tables from rows_ours.jsonl.gz (cutlib output). Non-oresund games unless a line says otherwise (oresund: pulse map, harvester ids churn).
  python3 -I experiments/2026-11-27-cut-count/tables.py > experiments/2026-11-27-cut-count/tables.md   (also tables.json)"""
import gzip, json, os, statistics, sys
from collections import Counter, defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
TEAMS = ["EMPEROR Tung", "Pantheon", "Torsko", "Cookie SE", "Erebus"]
rows = [json.loads(l) for l in gzip.open(os.path.join(HERE, "rows_ours.jsonl.gz"), "rt")]
OUT = {}
NCD = 0
for r in rows:
    for h in r["res"]["harv"]:
        cd = [c for c in h["cuts"] if c["cause"] == "core_destroyed"]
        if cd and r["is_us"] and r["map"] != "oresund":
            NCD += 1
        h["cuts"] = [c for c in h["cuts"] if c["cause"] != "core_destroyed"]
        h["core_destroyed_cut"] = bool(cd)


def med(xs):
    xs = [x for x in xs if x is not None]
    if not xs:
        return "-"
    q = statistics.quantiles(xs, n=4, method='inclusive') if len(xs) > 1 else [xs[0]] * 3
    return "%s (%s-%s)" % (fmt(statistics.median(xs)), fmt(q[0]), fmt(q[2]))


def fmt(x):
    return ("%.1f" % x).rstrip("0").rstrip(".") if isinstance(x, float) else str(x)


def pct(a, b):
    return "%d/%d (%d%%)" % (a, b, round(100 * a / b)) if b else "0/0"


def table(title, rowsdef, cols=TEAMS, note=None):
    print("\n### %s\n" % title)
    print("| quantity | " + " | ".join(cols) + " | all |")
    print("|---|" + "---|" * (len(cols) + 1))
    for name, fn in rowsdef:
        cells = [fn(c) for c in cols] + [fn(None)]
        print("| %s | %s |" % (name, " | ".join(cells)))
    if note:
        print("\n" + note)


def sel(side_us=True, arm=None, nores=True):
    return [r for r in rows if r["is_us"] == side_us and (arm is None or r["arm"] == arm) and (not nores or r["map"] != "oresund")]


def harvs(rs, team=None):
    out = []
    for r in rs:
        if team is not None and r["team"] != team:
            continue
        for h in r["res"]["harv"]:
            out.append((r, h))
    return out


print("$ python3 -I experiments/2026-11-27-cut-count/tables.py > experiments/2026-11-27-cut-count/tables.md\n")
print("# tables (cutlib rows)\n")
ours = sel(True)
print("games with our side, non-oresund: %d (arm: %s); oresund games: %d" % (
    len(set(r["gid"] for r in ours)), dict(Counter(r["arm"] for r in ours)), len(set(r["gid"] for r in sel(True, nores=False) if r["map"] == "oresund"))))

# ---------------------------------------------------------------- 0 inventory
H = {c: harvs(ours, c) for c in TEAMS}
H[None] = [x for c in TEAMS for x in H[c]]


def inv(key):
    def f(c):
        L = H[c]
        if key == "games":
            return str(len(set(r["gid"] for r, h in L)) if False else len(set(r["gid"] for r in ours if c is None or r["team"] == c)))
        if key == "ti":
            return str(len(L))
        if key == "ti150":
            return str(sum(1 for r, h in L if h["born"] <= 150))
        if key == "conn":
            return str(sum(1 for r, h in L if h["first_conn"] is not None))
        if key == "conn150":
            return str(sum(1 for r, h in L if h["first_conn"] is not None and h["first_conn"] <= 150))
        if key == "never":
            return str(sum(1 for r, h in L if h["first_conn"] is None))
        if key == "never150":
            return str(sum(1 for r, h in L if h["born"] <= 150 and (h["first_conn"] is None or h["first_conn"] > 150)))
        if key == "cut_any":
            return str(sum(1 for r, h in L if h["cuts"]))
        if key == "cut150":
            return str(sum(1 for r, h in L if h["cuts"] and h["cuts"][0]["r"] <= 150))
        if key == "cutc150":
            return str(sum(1 for r, h in L if h["cuts"] and h["first_conn"] is not None and h["first_conn"] <= 150))
        if key == "cutc150_le150":
            return str(sum(1 for r, h in L if h["cuts"] and h["first_conn"] is not None and h["first_conn"] <= 150 and h["cuts"][0]["r"] <= 150))
        if key == "died_conn":
            return str(sum(1 for r, h in L if h["end"] == "died" and h["end_state"] == "conn" and not h["cuts"]))
    return f


table("0. inventory, our Ti harvesters (non-oresund; the two arms pooled)", [
    ("games (non-oresund)", inv("games")), ("Ti harvesters", inv("ti")), ("born <= r150", inv("ti150")),
    ("ever connected", inv("conn")), ("connected at some round <= r150", inv("conn150")),
    ("never connected (whole life)", inv("never")), ("born <= r150 and not connected by r150", inv("never150")),
    ("first cut at any round (connected, then lost, harvester still standing)", inv("cut_any")),
    ("  first cut round <= r150", inv("cut150")),
    ("  connected <= r150 and later cut (any round)", inv("cutc150")),
    ("  connected <= r150 and first cut <= r150", inv("cutc150_le150")),
    ("died connected with no cut before", inv("died_conn")),
])
for arm in ("pkg2", "holdn"):
    rs = sel(True, arm)
    L = harvs(rs)
    print("\narm %s: games %d, Ti harvesters %d, connected %d, never %d, cut %d, cut<=150 %d" % (
        arm, len(set(r["gid"] for r in rs)), len(L), sum(1 for r, h in L if h["first_conn"] is not None), sum(1 for r, h in L if h["first_conn"] is None),
        sum(1 for r, h in L if h["cuts"]), sum(1 for r, h in L if h["cuts"] and h["cuts"][0]["r"] <= 150)))

# reconciliation with m1p stranded.md (v20 holdn, non-oresund: spike_killed 70, conn_before 24, cut_before 32, never_conn 14; pkg2: 63 / 29 / 20 / 17)
def conn_at(h, q):
    return any(a <= q <= b for a, b in h["conn_iv"])


for arm in ("holdn", "pkg2"):
    L = [(r, h) for r, h in harvs(sel(True, arm)) if h.get("death_cause") == "spike" and h.get("dspike_born") is not None]
    nconn = sum(1 for r, h in L if conn_at(h, h["dspike_born"] - 1))
    nnev = sum(1 for r, h in L if h["first_conn"] is None)
    print("\nreconcile %s (m1p rule: connected at the deciding spike's placement round - 1): Ti harvesters dead by spike with a deciding spike %d; connected %d; cut before %d; never connected %d" % (
        arm, len(L), nconn, len(L) - nconn - nnev, nnev))
print("\n(cut events with cause core_destroyed (our core died, game end) are left out of every cut table: %d harvesters)" % NCD)

# ---------------------------------------------------------------- 1 first cut
def first_cuts(c, lim=None):
    out = []
    for r, h in H[c]:
        if h["cuts"]:
            cu = h["cuts"][0]
            if lim is None or cu["r"] <= lim:
                out.append((r, h, cu))
    return out


FC = {lim: {c: first_cuts(c, lim) for c in TEAMS + [None]} for lim in (150, None)}
for lim in (150, None):
    for c in TEAMS:
        pass
    FC[lim][None] = [x for c in TEAMS for x in FC[lim][c]]
for lim in (150, None):
    tag = "<= r150" if lim else "whole game"
    D = FC[lim]
    rowsd = [("first cuts", lambda c, D=D: str(len(D[c])))]
    for cause in ("spike", "builder", "turret", "self_removed", "other", "mine", "pit", "rotated", "no_change_on_path"):
        rowsd.append(("  cause " + cause, lambda c, D=D, cause=cause: str(sum(1 for r, h, cu in D[c] if cu["cause"] == cause))))
    for kind in ("conveyor", "splitter"):
        rowsd.append(("  kind " + kind, lambda c, D=D, kind=kind: str(sum(1 for r, h, cu in D[c] if cu.get("kind") == kind))))
    rowsd += [
        ("  all removed tiles spiked (cause of every removed path tile = spike)", lambda c, D=D: str(sum(1 for r, h, cu in D[c] if cu["removed_causes"] and all(x == "spike" for x in cu["removed_causes"])))),
        ("removed path tiles per cut (median Q1-Q3)", lambda c, D=D: med([cu["n_removed"] for r, h, cu in D[c]])),
        ("critical removed tiles (bridge)", lambda c, D=D: med([cu["n_critical"] for r, h, cu in D[c]])),
        ("cut round (median Q1-Q3)", lambda c, D=D: med([cu["r"] for r, h, cu in D[c]])),
        ("Chebyshev primary tile -> our core (median Q1-Q3)", lambda c, D=D: med([cu.get("d_core") for r, h, cu in D[c]])),
        ("  share d_core <= 4", lambda c, D=D: pct(sum(1 for r, h, cu in D[c] if cu.get("d_core") is not None and cu["d_core"] <= 4), sum(1 for r, h, cu in D[c] if cu.get("d_core") is not None))),
        ("Chebyshev primary tile -> harvester (median Q1-Q3)", lambda c, D=D: med([cu.get("d_harv") for r, h, cu in D[c]])),
        ("steps from harvester along the flow (median Q1-Q3)", lambda c, D=D: med([cu.get("path_pos") for r, h, cu in D[c]])),
        ("chain length harvester -> core in tiles (median Q1-Q3)", lambda c, D=D: med([cu.get("chain_len") for r, h, cu in D[c]])),
        ("age of the cut building in rounds (median Q1-Q3)", lambda c, D=D: med([cu.get("age") for r, h, cu in D[c]])),
        ("  age <= 4", lambda c, D=D: pct(sum(1 for r, h, cu in D[c] if cu.get("age") is not None and cu["age"] <= 4), sum(1 for r, h, cu in D[c] if cu.get("age") is not None))),
        ("harvester age at the cut (median Q1-Q3)", lambda c, D=D: med([cu["harv_age"] for r, h, cu in D[c]])),
        ("rounds connected before the cut (median Q1-Q3)", lambda c, D=D: med([cu["harv_conn_rounds_before"] for r, h, cu in D[c]])),
    ]
    table("1. first cut of a connected Ti harvester, %s (the cut round)" % tag, rowsd)
    OUT["first_cuts_" + ("150" if lim else "all")] = {(c or "all"): len(D[c]) for c in TEAMS + [None]}

# non-first cuts
allc = [(r, h, cu) for c in TEAMS for r, h in H[c] for cu in h["cuts"]]
print("\nall cut events (first and later) in our non-oresund games: %d; later cuts (after a reconnection): %d; harvesters with >= 2 cuts: %d" % (
    len(allc), sum(1 for r, h, cu in allc if cu["idx"] > 0), sum(1 for c in TEAMS for r, h in H[c] if len(h["cuts"]) >= 2)))

# ---------------------------------------------------------------- 2 spike cuts
def sp_rows(lim):
    return {c: [(r, h, cu) for r, h, cu in FC[lim][c] if cu["cause"] == "spike" and cu.get("spike")] for c in TEAMS + [None]}


for lim in (150, None):
    tag = "<= r150" if lim else "whole game"
    S_ = sp_rows(lim)
    rowsd = [
        ("first cuts by an enemy spike (spike identified)", lambda c, S_=S_: str(len(S_[c]))),
        ("  identified by 'fired at the tile' / 'adjacent fired'", lambda c, S_=S_: "%d / %d" % (sum(1 for r, h, cu in S_[c] if cu["spike"]["how"] == "fired_at_tile"), sum(1 for r, h, cu in S_[c] if cu["spike"]["how"] != "fired_at_tile"))),
        ("spike -> our core Chebyshev (median Q1-Q3)", lambda c, S_=S_: med([cu["spike"]["d_core"] for r, h, cu in S_[c]])),
        ("  spike within Chebyshev 4 / 8 of our core", lambda c, S_=S_: "%d / %d" % (sum(1 for r, h, cu in S_[c] if cu["spike"]["d_core"] <= 4), sum(1 for r, h, cu in S_[c] if cu["spike"]["d_core"] <= 8))),
        ("our path tiles on its 8 neighbours at the cut (median Q1-Q3)", lambda c, S_=S_: med([cu["spike"]["n_path_nbrs_at_cut"] for r, h, cu in S_[c]])),
        ("our belts (any) on its 8 neighbours at the cut (median Q1-Q3)", lambda c, S_=S_: med([cu["spike"]["n_belt_nbrs_at_cut"] for r, h, cu in S_[c]])),
        ("tile at the build round of the cut building: spike already stood", lambda c, S_=S_: str(sum(1 for r, h, cu in S_[c] if cu["spike"]["tile_at_build"] == "spike_first"))),
        ("  spike placed later, tile empty at the build round", lambda c, S_=S_: str(sum(1 for r, h, cu in S_[c] if cu["spike"]["tile_at_build"] == "empty"))),
        ("  spike placed later, tile held another building at the build round", lambda c, S_=S_: str(sum(1 for r, h, cu in S_[c] if cu["spike"]["tile_at_build"].startswith("occupied")))),
        ("rounds from the spike placement to the cut (median Q1-Q3)", lambda c, S_=S_: med([cu["spike"]["spike_to_cut"] for r, h, cu in S_[c]])),
        ("cut building was already standing when the spike was placed", lambda c, S_=S_: str(sum(1 for r, h, cu in S_[c] if cu["spike"]["bld_built_before_spike"]))),
        ("placer found (builder_build event)", lambda c, S_=S_: str(sum(1 for r, h, cu in S_[c] if cu["spike"]["placer"] is not None))),
        ("placer seen by any of our vision before the placing round", lambda c, S_=S_: str(sum(1 for r, h, cu in S_[c] if cu["spike"]["seen_before_any"]))),
        ("placer seen by one of our builder bots before the placing round", lambda c, S_=S_: str(sum(1 for r, h, cu in S_[c] if cu["spike"]["seen_before_bot"]))),
        ("placer never seen up to and including the placing round", lambda c, S_=S_: str(sum(1 for r, h, cu in S_[c] if cu["spike"]["placer"] is not None and cu["spike"]["first_seen_any"] is None))),
        ("placer visible (any of our vision) in >= 1 of the 11 rounds up to the placing round", lambda c, S_=S_: str(sum(1 for r, h, cu in S_[c] if cu["spike"]["vis10_any"] >= 1))),
        ("  in >= 6 of them", lambda c, S_=S_: str(sum(1 for r, h, cu in S_[c] if cu["spike"]["vis10_any"] >= 6))),
        ("placer visible to one of our builder bots in >= 1 of the 11 rounds", lambda c, S_=S_: str(sum(1 for r, h, cu in S_[c] if cu["spike"]["vis10_bot"] >= 1))),
        ("spike tile in our vision at some round between its placement and the cut (any / builder bot)", lambda c, S_=S_: "%d / %d" % (sum(1 for r, h, cu in S_[c] if cu["spike"]["tile_vis_window_any"]), sum(1 for r, h, cu in S_[c] if cu["spike"]["tile_vis_window_bot"]))),
        ("lead = placing round - first seen (median Q1-Q3, seen cases)", lambda c, S_=S_: med([cu["spike"]["lead_any"] for r, h, cu in S_[c] if cu["spike"]["lead_any"] is not None])),
    ]
    # reconnection: all first cuts (any cause) split by cause spike / other
    table("2a. spike-caused first cuts, %s" % tag, rowsd)

def reconn_tab(lim):
    tag = "<= r150" if lim else "whole game"
    D = FC[lim]
    rowsd = []
    for lab, pred in (("all first cuts", lambda cu: True), ("  by spike", lambda cu: cu["cause"] == "spike"), ("  not by spike", lambda cu: cu["cause"] != "spike")):
        rowsd.append((lab + ": n", lambda c, D=D, pred=pred: str(sum(1 for r, h, cu in D[c] if pred(cu)))))
        rowsd.append(("    reconnected later (same harvester)", lambda c, D=D, pred=pred: pct(sum(1 for r, h, cu in D[c] if pred(cu) and "reconn_r" in cu), sum(1 for r, h, cu in D[c] if pred(cu)))))
        rowsd.append(("    delay in rounds (median Q1-Q3)", lambda c, D=D, pred=pred: med([cu["reconn"]["delay"] for r, h, cu in D[c] if pred(cu) and "reconn_r" in cu])))
        rowsd.append(("    reconnected within 10 / 30 rounds", lambda c, D=D, pred=pred: "%d / %d" % (sum(1 for r, h, cu in D[c] if pred(cu) and "reconn_r" in cu and cu["reconn"]["delay"] <= 10), sum(1 for r, h, cu in D[c] if pred(cu) and "reconn_r" in cu and cu["reconn"]["delay"] <= 30))))
        rowsd.append(("    harvester died / game ended still cut", lambda c, D=D, pred=pred: "%d / %d" % (sum(1 for r, h, cu in D[c] if pred(cu) and "reconn_r" not in cu and h["end"] == "died"), sum(1 for r, h, cu in D[c] if pred(cu) and "reconn_r" not in cu and h["end"] == "game_end"))))
        rowsd.append(("    new path tiles rebuilt (median Q1-Q3)", lambda c, D=D, pred=pred: med([cu["reconn"]["n_new"] for r, h, cu in D[c] if pred(cu) and "reconn_r" in cu])))
        rowsd.append(("    rebuilt by the harvester's own builder", lambda c, D=D, pred=pred: str(sum(1 for r, h, cu in D[c] if pred(cu) and "reconn_r" in cu and cu["reconn"]["same_builder_as_harvester"]))))
        rowsd.append(("    rebuilt on the cut tile itself", lambda c, D=D, pred=pred: str(sum(1 for r, h, cu in D[c] if pred(cu) and "reconn_r" in cu and cu["reconn"]["same_tile"]))))
        rowsd.append(("    the reconnection was cut again later", lambda c, D=D, pred=pred: str(sum(1 for r, h, cu in D[c] if pred(cu) and "recut" in cu))))
        rowsd.append(("      ... by the same spike", lambda c, D=D, pred=pred: str(sum(1 for r, h, cu in D[c] if pred(cu) and "recut" in cu and cu["recut"]["same_spike"]))))
    table("2b. reconnection after the first cut, %s" % tag, rowsd)


reconn_tab(150)
reconn_tab(None)

# cut -> harvester death
print("\n### 2c. what became of a harvester after its first cut (whole game, first cuts by spike or not, harvesters never reconnected before death)\n")
cd = Counter()
gaps = []
same = 0
tot = 0
for c in TEAMS:
    for r, h in H[c]:
        if not h["cuts"]:
            continue
        cu = h["cuts"][0]
        key = "cut by spike" if cu["cause"] == "spike" else "cut by other"
        if h["end"] == "died":
            cd[(key, "died: " + str(h.get("death_cause")))] += 1
            gaps.append(h["died"] - cu["r"])
            if cu["cause"] == "spike" and cu.get("spike") and h.get("dspike_born") is not None:
                tot += 1
                same += (cu["spike"]["born"] == h["dspike_born"])
        else:
            cd[(key, "stood to the game end")] += 1
for k, v in sorted(cd.items()):
    print("  %s -> %s: %d" % (k[0], k[1], v))
print("\nrounds from the first cut to the harvester's death (median Q1-Q3): %s; among harvesters first cut by a spike and then killed by a spike, the killing (deciding) spike was placed in the same round as the cutting spike: %d/%d" % (med(gaps), same, tot))

# ---------------------------------------------------------------- 3 never connected
NV = {c: [(r, h) for r, h in H[c] if h["first_conn"] is None] for c in TEAMS}
NV[None] = [x for c in TEAMS for x in NV[c]]
NV150 = {c: [(r, h) for r, h in H[c] if h["born"] <= 150 and (h["first_conn"] is None or h["first_conn"] > 150)] for c in TEAMS}
NV150[None] = [x for c in TEAMS for x in NV150[c]]
labels = sorted(set(h["never"]["label"] for c in TEAMS for r, h in NV[c]))
rowsd = [("never connected harvesters (whole life)", lambda c: str(len(NV[c])))]
for lb in labels:
    rowsd.append(("  " + lb, lambda c, lb=lb: str(sum(1 for r, h in NV[c] if h["never"]["label"] == lb))))
rowsd += [
    ("harvester died (not game end) / still standing at the end", lambda c: "%d / %d" % (sum(1 for r, h in NV[c] if h["end"] == "died"), sum(1 for r, h in NV[c] if h["end"] != "died"))),
    ("  death cause among died: spike / builder / turret / self_removed / other", lambda c: " / ".join(str(sum(1 for r, h in NV[c] if h["end"] == "died" and h.get("death_cause") == k)) for k in ("spike", "builder", "turret", "self_removed", "other"))),
    ("life length in rounds (median Q1-Q3)", lambda c: med([h["never"]["age"] for r, h in NV[c]])),
    ("enemy-caused belt loss within Chebyshev 3 during its life", lambda c: str(sum(1 for r, h in NV[c] if h["never"]["enemy_belt_losses_near"] > 0))),
    ("forward belts from the harvester at its last round (median Q1-Q3)", lambda c: med([h["never"]["n_fwd"] for r, h in NV[c]])),
    ("harvester Chebyshev to our core / born round (median Q1-Q3)", lambda c: "%s / %s" % (med([h["core_d"] for r, h in NV[c]]), med([h["born"] for r, h in NV[c]]))),
    ("  same for the connected harvesters", lambda c: "%s / %s" % (med([h["core_d"] for r, h in H[c] if h["first_conn"] is not None]), med([h["born"] for r, h in H[c] if h["first_conn"] is not None]))),
    ("our belts built within Chebyshev 2 of it while it stood: none / 1-3 / >= 4", lambda c: "%d / %d / %d" % (sum(1 for r, h in NV[c] if h["never"]["belts_built_near2"] == 0), sum(1 for r, h in NV[c] if 1 <= h["never"]["belts_built_near2"] <= 3), sum(1 for r, h in NV[c] if h["never"]["belts_built_near2"] >= 4))),
    ("builder of the harvester found", lambda c: str(sum(1 for r, h in NV[c] if h["never"].get("builder") is not None))),
    ("  builder died within 30 rounds after the harvester was built", lambda c: str(sum(1 for r, h in NV[c] if h["never"].get("builder_died_after") is not None and h["never"]["builder_died_after"] <= 30))),
    ("  builds by that builder in the 30 rounds after (not the harvester): 0 / 1-3 / >= 4", lambda c: "%d / %d / %d" % (sum(1 for r, h in NV[c] if h["never"].get("builder") is not None and h["never"]["builder_builds_30"] == 0), sum(1 for r, h in NV[c] if h["never"].get("builder") is not None and 1 <= h["never"]["builder_builds_30"] <= 3), sum(1 for r, h in NV[c] if h["never"].get("builder") is not None and h["never"]["builder_builds_30"] >= 4))),
    ("  of them none within Chebyshev 6 of the harvester", lambda c: str(sum(1 for r, h in NV[c] if h["never"].get("builder") is not None and h["never"]["builder_builds_30_near"] == 0))),
    ("  builder Chebyshev to the harvester 10 / 30 rounds after (median)", lambda c: "%s / %s" % (med([h["never"].get("builder_dist_10") for r, h in NV[c]]), med([h["never"].get("builder_dist_30") for r, h in NV[c]]))),
    ("never connected by r150 and born <= r150 (incl. connected later)", lambda c: str(len(NV150[c]))),
]
table("3. never connected Ti harvesters (non-oresund, whole life)", rowsd)
tc = Counter(h["never"].get("term") for r, h in NV[None])
print("\nterminus class counts (dead end farthest from the harvester): %s" % dict(tc))
# builder cross: label x builder
cx = Counter()
for r, h in NV[None]:
    n = h["never"]
    if n.get("builder") is None:
        b = "builder_unknown"
    elif n.get("builder_died_after") is not None and n["builder_died_after"] <= 30:
        b = "builder_died<=30"
    elif n.get("builder_builds_30_near", 0) == 0:
        b = "builder_no_near_build_in_30"
    else:
        b = "builder_built_near_in_30"
    cx[(n["label"], b)] += 1
print("\nlabel x builder state:")
for k, v in sorted(cx.items()):
    print("  ", k, v)
ag = Counter()
for r, h in NV[None]:
    n = h["never"]
    ag[(n["label"], "age<=30" if n["age"] <= 30 else ("age<=100" if n["age"] <= 100 else "age>100"), "died" if h["end"] == "died" else "stood")] += 1
print("\nlabel x life length x end:")
for k, v in sorted(ag.items()):
    print("  ", k, v)

# ---------------------------------------------------------------- 4 concentration
def spike_cuts(lim, first_only):
    out = []
    for c in TEAMS:
        for r, h in H[c]:
            for cu in h["cuts"]:
                if first_only and cu["idx"] != 0:
                    continue
                if lim is not None and cu["r"] > lim:
                    continue
                if cu["cause"] == "spike" and cu.get("spike"):
                    out.append((r, h, cu))
    return out


KS = (8, 12, 20, 30)
for lim in (150, None):
    for first_only in (True, False):
        L = spike_cuts(lim, first_only)
        tag = "%s, %s" % ("<= r150" if lim else "whole game", "first cuts" if first_only else "all cut events")
        print("\n### 4. cover of k empty tiles beside our chain within Chebyshev 4 of the core (%s), n=%d spike cuts\n" % (tag, len(L)))
        print("| group | n | " + " | ".join("rank <= %d" % k for k in KS) + " | in E but rank > 30 | spike stood before chain (spike_first) | not in E: outside4 | not in E: occupied at ref | not in E: no chain adj at ref | block/wall |")
        print("|---|---|" + "---|" * (len(KS) + 6))
        for c in TEAMS + [None]:
            LL = [x for x in L if c is None or x[0]["team"] == c]
            cnt = Counter()
            for r, h, cu in LL:
                cov = cu["spike"]["cover"]
                if cu["spike"]["tile_at_build"] == "spike_first":
                    cnt["sf"] += 1
                if cov["rank"] is not None:
                    for k in KS:
                        cnt[k] += cov["rank"] <= k
                    cnt["gt30"] += cov["rank"] > 30
                else:
                    cnt[cov["why"]] += 1
            print("| %s | %d | %s | %d | %d | %d | %d | %d | %d |" % (c or "all", len(LL), " | ".join(str(cnt[k]) for k in KS), cnt["gt30"], cnt["sf"], cnt["outside4"], cnt["occupied_at_ref"], cnt["no_chain_adj_at_ref"], cnt["block"] + cnt["wall"] + cnt["no_state"]))
        if lim is None and not first_only:
            nc = [x[2]["spike"]["cover"]["n_cand"] for x in L]
            print("\nsize of E at the placement round - 1 (median Q1-Q3): %s" % med(nc))

# distinct spike tiles per game and pooled (map, core) oracle
print("\n### 4b. distinct spike tiles per game and pooled by (map, our core): in-sample top-k share of all spike cut events (hindsight, not a rule)\n")
gtiles = defaultdict(set)
gcnt = defaultdict(Counter)
pool = defaultdict(Counter)
for c in TEAMS:
    for r, h in H[c]:
        for cu in h["cuts"]:
            if cu["cause"] == "spike" and cu.get("spike"):
                t = (cu["spike"]["x"], cu["spike"]["y"])
                key = (r["gid"], r["side"])
                gtiles[key].add(t)
                gcnt[key][t] += 1
                core = tuple(map(tuple, r["res"]["core"]))
                pool[(r["map"], core)][t] += 1
print("games with >= 1 spike cut: %d of %d; distinct spike tiles per such game (median Q1-Q3): %s; cut events per game: %s" % (
    len(gtiles), len(ours), med([len(v) for v in gtiles.values()]), med([sum(c.values()) for c in gcnt.values()])))
tot = sum(sum(c.values()) for c in pool.values())
print("\n%d (map, core) groups with spike cuts; total spike cut events %d" % (len(pool), tot))
for k in KS:
    got = sum(sum(v for _, v in c.most_common(k)) for c in pool.values())
    print("  top-%d tiles per (map, core) group cover %d/%d = %d%% of spike cut events (in-sample)" % (k, got, tot, round(100 * got / tot)))
print("  distinct tiles per group (median Q1-Q3): %s" % med([len(c) for c in pool.values()]))
print("\nper (map, core) group: events / distinct tiles / top-3 tile shares")
for k, c in sorted(pool.items(), key=lambda kv: -sum(kv[1].values())):
    n = sum(c.values())
    print("  %s core%s: %d events, %d tiles, top %s" % (k[0], list(k[1][0]), n, len(c), [(list(t), v) for t, v in c.most_common(3)]))

json.dump(OUT, open(os.path.join(HERE, "tables.json"), "w"), indent=0, default=list)
