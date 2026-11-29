"""Mirror (question 5). The top-vs-top replays of lever3_selected.json group b are NOT on disk any more (0 of 473 paths exist; re-downloading is a server call
and was not allowed here). So two sources:
  (a) cutlib rows of the 70 games we do have: the OPPONENT side's chain of the five fixed opponents (same decoder as our side): chain shape at the first
      connection (length, splitters, bridges, own mines / barriers / turrets beside the chain) and how often our spikes reached it (we place few).
  (b) committed rows experiments/2026-11-26-arg11-count/rows.jsonl.gz (spike_count.py output, rounds <= 300): group b = 946 sides of top-10 vs top-10 games
      (names from experiments/2026-11-26-topteam-count/rows_b.jsonl.gz), group a is_us = our sides (version >= 20) vs top-10, window rows w = our v20 holdn / v26 sides.
      Belt kills by spike, 'live' = the belt was on a live harvester -> core path the round before (a cut), killer spike rows, own barriers / mines near harvesters at r150.
  python3 -I experiments/2026-11-27-cut-count/mirror.py > experiments/2026-11-27-cut-count/mirror.md"""
import gzip, json, os, statistics
from collections import Counter, defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
TEAMS = ["EMPEROR Tung", "Pantheon", "Torsko", "Cookie SE", "Erebus"]


def med(xs):
    xs = [x for x in xs if x is not None]
    if not xs:
        return "-"
    q = statistics.quantiles(xs, n=4, method="inclusive") if len(xs) > 1 else [xs[0]] * 3
    f = lambda v: ("%.1f" % v).rstrip("0").rstrip(".")
    return "%s (%s-%s)" % (f(statistics.median(xs)), f(q[0]), f(q[2]))


def pct(a, b):
    return "%d/%d (%d%%)" % (a, b, round(100 * a / b)) if b else "0/0"


def mean(xs):
    return "%.2f" % (sum(xs) / len(xs)) if xs else "-"


print("$ python3 -I experiments/2026-11-27-cut-count/mirror.py > experiments/2026-11-27-cut-count/mirror.md\n")
# ------------------------------------------------------------------ (a)
rows = [json.loads(l) for l in gzip.open(os.path.join(HERE, "rows_ours.jsonl.gz"), "rt")]
rows = [r for r in rows if r["map"] != "oresund"]
for r in rows:
    for h in r["res"]["harv"]:
        h["cuts"] = [c for c in h["cuts"] if c["cause"] != "core_destroyed"]
print("## (a) chain shape at the first connection, harvesters connected at some round <= r150, non-oresund games of our 70-game sample\n")
cols = [("us vs " + t, lambda r, t=t: r["is_us"] and r["team"] == t) for t in TEAMS] + [("us (all)", lambda r: r["is_us"])] + \
       [(t + " (own chain)", lambda r, t=t: (not r["is_us"]) and r["team"] == t) for t in TEAMS] + [("five opponents (own chain)", lambda r: not r["is_us"])]
print("| quantity | " + " | ".join(c for c, _ in cols) + " |")
print("|---|" + "---|" * len(cols))
data = []
for name, pred in cols:
    L = [h for r in rows if pred(r) for h in r["res"]["harv"] if h["first_conn"] is not None and h["first_conn"] <= 150]
    S = [r for r in rows if pred(r)]
    data.append((L, S))
def line(name, fn):
    print("| %s | %s |" % (name, " | ".join(fn(L, S) for L, S in data)))
line("sides (games)", lambda L, S: str(len(S)))
line("Ti harvesters connected <= r150", lambda L, S: str(len(L)))
line("  per side", lambda L, S: mean([len(L) / len(S)]) if S else "-")
line("harvester -> core Chebyshev (median Q1-Q3)", lambda L, S: med([h["core_d"] for h in L]))
line("chain length (tiles to the core) at the first connection (median Q1-Q3)", lambda L, S: med([h["chain0"]["len"] for h in L]))
line("chain with >= 1 splitter", lambda L, S: pct(sum(1 for h in L if h["chain0"]["n_splitters"] > 0), len(L)))
line("bridges on the chain: 0 (redundant) / 1-2 / >= 3", lambda L, S: "%d / %d / %d" % (sum(1 for h in L if h["chain0"]["bridges"] == 0), sum(1 for h in L if 1 <= h["chain0"]["bridges"] <= 2), sum(1 for h in L if h["chain0"]["bridges"] >= 3)))
line("own mine beside the chain (>= 1)", lambda L, S: pct(sum(1 for h in L if h["chain0"]["mines_adj"] > 0), len(L)))
line("own barrier beside the chain (>= 1)", lambda L, S: pct(sum(1 for h in L if h["chain0"]["barriers_adj"] > 0), len(L)))
line("own turret / spike within Chebyshev 2 of the chain (>= 1)", lambda L, S: pct(sum(1 for h in L if h["chain0"]["turrets_near"] > 0), len(L)))
line("max chain tile -> core Chebyshev (median Q1-Q3)", lambda L, S: med([h["chain0"]["max_core_d"] for h in L]))
line("first cut <= r150 (of those connected <= r150)", lambda L, S: pct(sum(1 for h in L if h["cuts"] and h["cuts"][0]["r"] <= 150), len(L)))
line("first cut any round", lambda L, S: pct(sum(1 for h in L if h["cuts"]), len(L)))
def spk(S, lim):
    n = hit = 0
    for r in S:
        for sp in r["res"]["spikes"].values():
            if lim is None or sp["born"] <= lim:
                n += 1
                hit += sp["n_chain_adj"] >= 1
    return n, hit
line("enemy spikes placed <= r150 / of them beside a live chain belt at placement", lambda L, S: "%d / %d" % spk(S, 150))
line("enemy spikes whole game / beside a live chain belt", lambda L, S: "%d / %d" % spk(S, None))
line("  spikes beside a live chain belt <= r150 per side", lambda L, S: mean([spk(S, 150)[1] / len(S)]) if S else "-")
print("\nnote: the opponent sides are attacked only by our own spikes (we place few), so the cut rows of the opponent columns are exposure-poor; the shape rows (length, splitters, bridges, mines, barriers) are the comparable part.\n")

# ------------------------------------------------------------------ (b)
R = [json.loads(l) for l in gzip.open(os.path.join(ROOT, "experiments", "2026-11-26-arg11-count", "rows.jsonl.gz"), "rt")]
names = {}
for l in gzip.open(os.path.join(ROOT, "experiments", "2026-11-26-topteam-count", "rows_b.jsonl.gz"), "rt"):
    d = json.loads(l)
    names[(d["match_id"], d["game"], d["side"])] = d["team_name"]
for r in R:
    if r["group"] == "b":
        r["dname"] = names.get((r["match_id"], r["game"], r["side"]), "?")
    elif r["group"] == "a":
        r["dname"] = "US" if r["is_us"] else r["opp_name"] if False else None
# group a: defender is us when is_us, else the opponent (its name = opp_name of OUR row is the other side; use team_id)
FORB = {"sognefjord", "aland", "andoya", "gotland", "varanger", "lofoten", "samso", "inari"}
assert not any(r["map"] in FORB for r in R)


def side_stats(r, lim):
    bk = [b for b in r["belts"] if b["died"] <= lim]
    live = [b for b in bk if b["live"]]
    ks = [k for k in r["killers"] if k["born"] <= lim]
    ha = [h for h in r["harv"] if h["born"] <= lim and h["ti"]]
    return {"belts": len(bk), "cut": len(live), "killers": len(ks), "cutters": sum(1 for k in ks if k["n_cut"] > 0), "harv": len(ha)}


def block(title, sel):
    print("\n### %s\n" % title)
    print("| group | sides | Ti harvesters born <= r150 per side | sides with >= 1 cut (live belt killed by spike) <= r150 | cuts <= r150 per side | cuts <= r300 per side | cuts per Ti harvester born <= r150 | cutter spikes (n_cut >= 1) <= r150 per side | killer spike -> core Chebyshev (median Q1-Q3, <= r300) | killer spike tile empty >= 10 rounds before (share) | own barrier beside killer (share) | own mines near harvesters alive at r150 (per harvester) | own barriers near (per harvester) |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for g, rs in sel:
        if not rs:
            continue
        s150 = [side_stats(r, 150) for r in rs]
        s300 = [side_stats(r, 300) for r in rs]
        ks = [k for r in rs for k in r["killers"]]
        mi = sum(r["summary"]["r150"]["near2"]["mine"] for r in rs if r["summary"].get("r150"))
        ba = sum(r["summary"]["r150"]["near2"]["barrier"] for r in rs if r["summary"].get("r150"))
        hh = sum(r["summary"]["r150"]["harv_alive"] for r in rs if r["summary"].get("r150"))
        print("| %s | %d | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            g, len(rs), mean([s["harv"] for s in s150]), pct(sum(1 for s in s150 if s["cut"] > 0), len(rs)), mean([s["cut"] for s in s150]),
            mean([s["cut"] for s in s300]), "%.2f" % (sum(s["cut"] for s in s150) / max(1, sum(s["harv"] for s in s150))),
            mean([s["cutters"] for s in s150]), med([k["core_d"] for k in ks if k["n_cut"] > 0]),
            pct(sum(1 for k in ks if k["n_cut"] > 0 and k.get("tile_empty_rounds", 0) >= 10), sum(1 for k in ks if k["n_cut"] > 0)),
            pct(sum(1 for k in ks if k["n_cut"] > 0 and k.get("own_barrier_beside", 0) > 0), sum(1 for k in ks if k["n_cut"] > 0)),
            "%.2f" % (mi / hh) if hh else "-", "%.2f" % (ba / hh) if hh else "-"))


gb = [r for r in R if r["group"] == "b" and r["map"] != "oresund"]
ga_us = [r for r in R if r["group"] == "a" and r["is_us"] and (r["version"] or 0) >= 20 and r["map"] != "oresund"]
w = [r for r in R if r["group"] == "w" and r["is_us"] and r["map"] != "oresund"]
print("## (b) committed rows (arg11-count, rounds <= 300), non-oresund\n")
print("group b sides %d (all 946 incl. oresund: %d), group a our sides (version >= 20) %d, window rows our sides %d" % (len(gb), sum(1 for r in R if r["group"] == "b"), len(ga_us), len(w)))
bt = defaultdict(list)
for r in gb:
    bt[r["dname"]].append(r)
sel = [("top-vs-top, all defenders", gb)]
sel = [(a, b) for a, b in sel]
sel += [("our sides v>=20 (group a)", ga_us), ("our window sides (v20 holdn + v26)", w)]
sel += [("top: " + t, bt.get(t, [])) for t in sorted(bt, key=lambda t: -len(bt[t]))]
block("belt cuts by spikes per defender side", sel)
print("\nnote: Torsko is not in the top-10 pair rows. 'cuts' = belts killed by a spike that were on a live harvester -> core path the round before (spike_count.py live_line), the same event as a first or later cut here except that a cut by several belts counts each belt.\n")

# ------------------------------------------------------------------ (c) attack spikes on the chain, exposure-normalised
def other(t):
    return "B" if t == "A" else "A"


off = {}
for fn in ("rows_a.jsonl.gz", "rows_b.jsonl.gz"):
    for l in gzip.open(os.path.join(ROOT, "experiments", "2026-11-26-topteam-count", fn), "rt"):
        d = json.loads(l)
        off[(d["match_id"], d["game"], d["side"])] = d
Rk = {(r["match_id"], r["game"], r["side"]): r for r in R if r["group"] in ("a", "b")}
killers = {}
for r in R:
    for k in r["killers"]:
        killers[k["spike"]] = k
print("\n## (c) attack spikes at a conveyor (contact_at_birth, contact kind conveyor/splitter, born <= r150), by what became of them, per defender\n")
print("The attacker's rows (topteam-count rows_a / rows_b) give the spike and what it killed; the defender's rows (arg11-count) tell whether the spike cut a live path (killers n_cut). non-oresund. 'neutralised' = the spike died before it killed anything.\n")
print("| defender | sides | attack spikes on a chain belt <= r150 | per side | cut a live path | killed belts but no cut | killed nothing, spike died | killed nothing, spike stood to the end / unknown |")
print("|---|---|---|---|---|---|---|---|")
groups = defaultdict(list)
for key, dr in Rk.items():
    if dr["map"] == "oresund":
        continue
    att = off.get((key[0], key[1], other(key[2])))
    if att is None:
        continue
    if dr["group"] == "b":
        nm = dr.get("dname") or "?"
        groups["top: " + nm].append((dr, att))
        groups["top-vs-top, all"].append((dr, att))
    elif dr["is_us"] and (dr["version"] or 0) >= 20:
        groups["us (v>=20, group a)"].append((dr, att))
    elif not dr["is_us"]:
        groups["opponent defending vs us (group a)"].append((dr, att))
order = ["us (v>=20, group a)", "opponent defending vs us (group a)", "top-vs-top, all"] + sorted([g for g in groups if g.startswith("top: ")], key=lambda g: -len(groups[g]))
for g in order:
    L = groups.get(g, [])
    n = cut = kill = dead = stood = 0
    for dr, att in L:
        for sp in att["spikes"]:
            if sp["b"] > 150 or not sp.get("contact_at_birth") or not sp.get("contact") or sp["contact"][1] not in ("conveyor", "splitter"):
                continue
            n += 1
            k = killers.get(sp["id"])
            if k is not None and k["n_cut"] > 0:
                cut += 1
            elif sp["kills"]:
                kill += 1
            elif sp["died"] is not None and sp["died"] <= 300:
                dead += 1
            else:
                stood += 1
    if L:
        print("| %s | %d | %d | %.2f | %s | %s | %s | %s |" % (g, len(L), n, n / len(L), pct(cut, n), pct(kill, n), pct(dead, n), pct(stood, n)))
