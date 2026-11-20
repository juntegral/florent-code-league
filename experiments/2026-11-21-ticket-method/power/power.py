"""Measurement lens for the ticket method: how many server games a verdict needs.

Reads only local files (ops/challenges.jsonl, ops/cache/match_info, ops/cache/challenge_ti, ops/results.jsonl,
harness/pool_split.json). No server action. Held-out sets (top5_holdout, band_holdout, band_b) are excluded from every
variance estimate below and only their row counts are printed; sealed scoring maps are excluded everywhere.

Usage: python3 -I experiments/2026-11-21-ticket-method/power/power.py > experiments/2026-11-21-ticket-method/power/power.txt
"""
import json, math, os, random, statistics, sys, collections

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
P = lambda *a: os.path.join(ROOT, *a)
HOLDOUT = {"top5_holdout", "band_holdout", "band_b"}
DECISIVE = ("core_destroyed", "resigned")
Z = 1.959964 + 0.841621   # two-sided 5 % / one-sided 2.5 %, power 80 %


def jl(path):
    with open(path) as f:
        return [json.loads(l) for l in f if l.strip()]


def jread(path):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


OUR = json.load(open(P("ops", "config.json")))["our_team_id"]
SEALED = set(json.load(open(P("harness", "pool_split.json")))["split"]["score"])
log = jl(P("ops", "challenges.jsonl"))


def section(t):
    print("\n== " + t)


# ------------------------------------------------------------------ games
games = []
for r in log:
    info = jread(P("ops", "cache", "match_info", "%s.json" % r["match_id"]))
    if not info or info["match"].get("status") != "complete":
        continue
    m = info["match"]
    us = "A" if m["teamAId"] == OUR else ("B" if m["teamBId"] == OUR else None)
    if us is None:
        continue
    them = "B" if us == "A" else "A"
    for g in info["games"]:
        if g["mapName"] in SEALED:
            continue
        w = g.get("winnerId")
        d = 0.5 if w is None else (1.0 if w == OUR else 0.0)
        if g.get("winCondition") in DECISIVE:
            share = d
        else:
            ti = jread(P("ops", "cache", "challenge_ti", "%s_%s.json" % (m["id"], g["gameNumber"])))
            share = None
            if ti and ti.get("a") is not None and ti.get("b") is not None:
                a, b = (ti["a"], ti["b"]) if us == "A" else (ti["b"], ti["a"])
                share = 0.5 if a + b == 0 else a / float(a + b)
        games.append(dict(set=r.get("set"), version=m.get("team%sVersion" % us), team=m.get("team%sName" % them),
                          tid=m.get("team%sId" % them), sub=r.get("pin_match") or m["id"], map=g["mapName"], seat=us,
                          d=d, share=share, cond=g.get("winCondition"), t=r["t"]))

section("A. inventory")
print("challenge rows %d, first %s, last %s" % (len(log), log[0]["t"], log[-1]["t"]))
cnt = collections.Counter(r.get("set") for r in log)
print("rows by set:", dict(cnt))
print("held-out rows (counts only, not used below): %d" % sum(v for k, v in cnt.items() if k in HOLDOUT))
ho_by_v = collections.Counter((r["set"], r.get("our_version_at_send")) for r in log if r.get("set") in HOLDOUT)
print("held-out rows by (set, version at send):", dict(sorted(ho_by_v.items())))
print("held-out sets touched by distinct versions: %d" % len({v for (_, v) in ho_by_v}))
G = [g for g in games if g["set"] not in HOLDOUT]
print("non-holdout games with a result (sealed maps dropped): %d; with titanium share: %d" % (
    len(G), sum(1 for g in G if g["share"] is not None)))
hrs = 19.5
print("tickets per hour so far %.1f (limit 15/h = 5 per 20 min); limit per day 360" % (len(log) / hrs))

# ------------------------------------------------------------------ repeat noise
section("B. repeat noise: same version, same pinned opponent submission, same map (fresh mapSeed each game)")
blk = collections.defaultdict(list)
for g in G:
    blk[(g["version"], g["tid"], g["sub"], g["map"])].append(g)
rep = {k: v for k, v in blk.items() if len(v) >= 2}
wd, ws, nd, ns = 0.0, 0.0, 0, 0
flip = tot = 0
for k, v in rep.items():
    ds = [g["d"] for g in v]
    m = statistics.mean(ds)
    wd += sum((x - m) ** 2 for x in ds); nd += len(ds) - 1
    ss = [g["share"] for g in v if g["share"] is not None]
    if len(ss) >= 2:
        ms = statistics.mean(ss); ws += sum((x - ms) ** 2 for x in ss); ns += len(ss) - 1
    for i in range(len(ds)):
        for j in range(i + 1, len(ds)):
            tot += 1; flip += ds[i] != ds[j]
sw_d = wd / nd; sw_s = ws / ns
print("blocks with >=2 games: %d (games in them %d)" % (len(rep), sum(len(v) for v in rep.values())))
print("game pairs within a block: %d, winner differs %d (%.1f%%)" % (tot, flip, 100.0 * flip / tot))
print("within-block variance of d (win 0/1): %.4f (SD %.3f); of titanium share: %.5f (SD %.3f)" % (sw_d, sw_d ** .5, sw_s, sw_s ** .5))
alld = [g["d"] for g in G]
alls = [g["share"] for g in G if g["share"] is not None]
vd, vs = statistics.pvariance(alld), statistics.pvariance(alls)
print("total variance of d over all non-holdout games: %.4f (mean d %.3f); of share: %.5f" % (vd, statistics.mean(alld), vs))
print("share of variance that is block (opponent x map x version) structure: d %.2f, share %.2f" % (1 - sw_d / vd, 1 - sw_s / vs))
print("  -> pairing on (opponent submission, map) removes that part; the rest (%.0f%% of d variance) is server noise" % (100 * sw_d / vd))

# ------------------------------------------------------------------ paired comparisons in history
section("C. paired comparisons in the log (blocks = pinned opponent submission x map, both versions present)")
by_v = collections.defaultdict(lambda: collections.defaultdict(list))
for g in G:
    by_v[(g["tid"], g["sub"], g["map"])][g["version"]].append(g)
versions = sorted({g["version"] for g in G if g["version"] is not None})
pairs = []
for i, va in enumerate(versions):
    for vb in versions[i + 1:]:
        rows = []
        for k, v in by_v.items():
            if v.get(va) and v.get(vb):
                da = statistics.mean(g["d"] for g in v[va]); db = statistics.mean(g["d"] for g in v[vb])
                sa = [g["share"] for g in v[va]]; sb = [g["share"] for g in v[vb]]
                dm = None if None in sa or None in sb else statistics.mean(sb) - statistics.mean(sa)
                rows.append(dict(k=k, dd=db - da, dm=dm, na=len(v[va]), nb=len(v[vb])))
        if len(rows) >= 10:
            pairs.append((va, vb, rows))
print("%-6s %6s %6s %7s %7s %7s %8s %8s %8s %7s" % ("pair", "blocks", "games", "dd", "SD_dd", "SE_dd", "MDE80_d", "dm", "SE_dm", "MDE80_m"))
sds_d, sds_m, effects = [], [], []
for va, vb, rows in pairs:
    dd = [r["dd"] for r in rows]; dm = [r["dm"] for r in rows if r["dm"] is not None]
    sd = statistics.stdev(dd); se = sd / len(dd) ** .5
    sdm = statistics.stdev(dm) if len(dm) > 2 else float("nan"); sem = sdm / len(dm) ** .5
    ng = sum(r["na"] + r["nb"] for r in rows)
    sds_d.append((sd, len(dd), statistics.mean(r["na"] + r["nb"] for r in rows) / 2.0)); sds_m.append(sdm)
    effects.append(statistics.mean(dd))
    print("v%d-v%d %6d %6d %+7.3f %7.3f %7.3f %8.3f %+8.4f %8.4f %7.4f" % (va, vb, len(dd), ng, statistics.mean(dd), sd, se, Z * se,
                                                                       statistics.mean(dm) if dm else float("nan"), sem, Z * sem))
pooled_sd_d = (sum(s * s * (n - 1) for s, n, _ in sds_d) / sum(n - 1 for _, n, _ in sds_d)) ** .5
pooled_sd_m = statistics.median([s for s in sds_m if s == s])
print("pooled SD of block dd: %.3f; median SD of block dm: %.4f" % (pooled_sd_d, pooled_sd_m))
print("observed |mean dd| over these %d pairs: median %.3f, max %.3f" % (len(effects), statistics.median(abs(e) for e in effects), max(abs(e) for e in effects)))
small = sum(1 for e in effects if abs(e) < 0.10)
print("pairs with |mean dd| < 0.10: %d of %d" % (small, len(effects)))

# ------------------------------------------------------------------ blocks needed
section("D. blocks and tickets a verdict needs (80% power, 5% two-sided, normal approx, pooled SD above)")
print("per-block dd SD with r games per arm, from within-noise %.3f and block-effect variance tau^2:" % sw_d ** .5)
mean_r = statistics.mean(r for _, _, r in sds_d)
tau2 = max(0.0, pooled_sd_d ** 2 - 2 * sw_d / mean_r)
print("  mean games per arm per block in history %.2f -> tau^2 = %.4f (block-to-block spread of the true effect)" % (mean_r, tau2))
for r in (1, 2, 3):
    print("  r=%d: SD_dd = %.3f" % (r, (tau2 + 2 * sw_d / r) ** .5))
print("%-8s %-10s %-10s %-26s %-26s" % ("delta_d", "blocks r=1", "blocks r=2", "candidate tickets r=1 (7/t)", "candidate games r=2 / tickets"))
for delta in (0.05, 0.10, 0.15, 0.20, 0.30):
    n1 = math.ceil((Z * (tau2 + 2 * sw_d) ** .5 / delta) ** 2)
    n2 = math.ceil((Z * (tau2 + sw_d) ** .5 / delta) ** 2)
    print("%-8.2f %-10d %-10d %-26d %-26s" % (delta, n1, n2, math.ceil(n1 / 7.0), "%d / %d" % (2 * n2, math.ceil(2 * n2 / 7.0))))
print("note: champion's pinned games are reused, so a verdict costs the candidate arm only; if the champion arm also needs")
print("      fresh games (new pin, new maps) double the tickets. Distinct blocks available = pinned subs x non-sealed maps (<=7).")
print("same cost C games per arm: Var(mean dd) = (tau^2*r + 2*sigma_w^2)/C, so r=1 over more blocks beats repeats when tau^2 > 0;")
print("repeats only help once the block pool is exhausted.")

section("D2. titanium share (dm) as the verdict statistic")
for delta in (0.01, 0.02, 0.03, 0.05):
    n = math.ceil((Z * pooled_sd_m / delta) ** 2)
    print("delta_share %.2f -> %d blocks (%d tickets)" % (delta, n, math.ceil(n / 7.0)))
print("caveat: share is only defined for non-decisive games (decisive -> share = d); it measures economy, not who wins.")

# ------------------------------------------------------------------ unpaired fresh opponents
section("E. paired blocks vs fresh unpinned opponents (ladder-like)")
lad = [r for r in jl(P("ops", "results.jsonl")) if r.get("kind") == "ladder"]
lg = [g for r in lad for g in r["games"] if not g.get("scored_map")]
p = statistics.mean(1.0 if g["we_won"] else 0.0 for g in lg)
print("ladder games (non-scored maps) %d, win rate %.3f, per-game var %.4f" % (len(lg), p, p * (1 - p)))
var_unp = 2 * p * (1 - p)
var_pair = tau2 + 2 * sw_d
print("variance of a difference: unpaired 2p(1-p) = %.3f, paired one-game blocks = %.3f -> pairing saves %.0f%% of games" % (
    var_unp, var_pair, 100 * (1 - var_pair / var_unp)))
print("but unpaired fresh opponents also carry opponent-pool drift (opponents update), which the variance above does not show")

# ------------------------------------------------------------------ sequential stopping
section("F. stopping early: group-sequential looks every 2 tickets (14 blocks) up to 8 tickets (56 blocks), bootstrap of observed dd")
pool = []
for va, vb, rows in pairs:
    dd = [r["dd"] for r in rows]; m = statistics.mean(dd)
    pool += [x - m for x in dd]           # centred: true effect 0
rng = random.Random(20261121)
LOOKS = [14, 28, 42, 56]
OBF = [2.024 * (4 / k) ** .5 for k in (1, 2, 3, 4)]  # O'Brien-Fleming style, K=4, one-sided 2.5 %


def trial(delta, rule):
    xs = []
    for i, n in enumerate(LOOKS):
        while len(xs) < n:
            xs.append(rng.choice(pool) + delta)
        m = statistics.mean(xs); s = statistics.stdev(xs) / len(xs) ** .5
        z = m / s if s > 0 else 0.0
        if rule == "fixed56":
            if n == 56:
                return z > 1.96, n
            continue
        if rule == "naive2SE":
            if z > 2.0:
                return True, n
            if n == 56:
                return False, n
        if rule == "obf+futility":
            if z > OBF[i]:
                return True, n
            if i >= 1 and z < 0:
                return False, n
            if n == 56:
                return False, n
    return False, LOOKS[-1]


print("%-14s %-6s %-8s %-14s" % ("rule", "delta", "P(pass)", "mean blocks"))
for rule in ("fixed56", "naive2SE", "obf+futility"):
    for delta in (0.0, 0.05, 0.10, 0.20):
        res = [trial(delta, rule) for _ in range(4000)]
        print("%-14s %-6.2f %-8.3f %-14.1f" % (rule, delta, sum(a for a, _ in res) / 4000.0, statistics.mean(n for _, n in res)))
print("(fixed56 = one look at 56 blocks; naive2SE = pass at any look when z > 2 -> type I inflates; obf = O'Brien-Fleming")
print(" boundaries %s with futility stop when z < 0 from the 2nd look)" % ", ".join("%.2f" % b for b in OBF))

# ------------------------------------------------------------------ selection
section("G. selection on the same set (G3 winner's curse) and held-out reuse")
for K in (2, 4, 8):
    # expected max of K iid N(0,1)
    em = statistics.mean(max(rng.gauss(0, 1) for _ in range(K)) for _ in range(20000))
    print("best of K=%d null candidates judged on the same 42 blocks: expected optimism %.2f SE = %.3f in dd" % (
        K, em, em * pooled_sd_d / 42 ** .5))
print("versions judged so far (distinct our_version in log): %d; held-out sets were looked at by %d versions (section A)" % (
    len({r.get('our_version_at_send') for r in log}), len({v for (_, v) in ho_by_v})))

# ------------------------------------------------------------------ BO7 elimination
section("H. what precision matters: best-of-7 single elimination (first to 4)")


def bo7(p):
    return sum(math.comb(7, k) * p ** k * (1 - p) ** (7 - k) for k in range(4, 8))


print("%-6s %-8s %-10s" % ("p_game", "P(match)", "dP/dp"))
for pg in (0.2, 0.3, 0.4, 0.45, 0.5, 0.55, 0.6, 0.7, 0.8):
    e = 1e-4
    print("%-6.2f %-8.3f %-10.2f" % (pg, bo7(pg), (bo7(pg + e) - bo7(pg - e)) / (2 * e)))
print("a per-game gain of 0.05 near p=0.5 is worth %.3f in match probability; near p=0.2 it is worth %.3f" % (
    bo7(0.55) - bo7(0.5), bo7(0.25) - bo7(0.2)))

section("I. per-opponent verdicts ('crush a few top teams')")
for r in (1, 2, 3, 4):
    n = 7 * r
    se1 = (2 * sw_d / r + tau2) ** .5 / 7 ** .5 if r else 0
    print("one opponent, 7 maps, r=%d games per arm per map: candidate games %d (%d tickets), SE of mean dd over maps %.3f, MDE80 %.3f" % (
        r, n, r, se1, Z * se1))
print("per-opponent effect needs a big swing (>~0.3 in win rate) to be seen from that opponent alone; and a pin is a snapshot")
print("-- an opponent update after the pin can erase it (docs: opponents update; not measured here).")

section("J. floor and ceiling: champion v5 blocks where every game has the same result carry no win-count signal")
v5 = collections.defaultdict(list)
for g in G:
    if g["version"] == 5:
        v5[(g["set"], g["team"], g["map"])].append(g["d"])
byset = collections.defaultdict(lambda: [0, 0, 0, 0])
byteam = collections.defaultdict(lambda: [0, 0])
for (st, team, mp), ds in v5.items():
    c = byset[st]
    c[3] += 1
    if len(ds) >= 2 and all(x == 0 for x in ds): c[0] += 1
    elif len(ds) >= 2 and all(x == 1 for x in ds): c[1] += 1
    elif len(ds) >= 2: c[2] += 1
    byteam[team][0] += sum(ds); byteam[team][1] += len(ds)
print("%-10s %-7s %-8s %-8s %-7s" % ("set", "blocks", "all-loss", "all-win", "mixed"))
for st, c in sorted(byset.items()):
    print("%-10s %-7d %-8d %-8d %-7d (blocks with >=2 games only in the last three)" % (st, c[3], c[0], c[1], c[2]))
print("v5 win rate by opponent (non-holdout challenge games):")
for team, (w, n) in sorted(byteam.items(), key=lambda kv: kv[1][0] / kv[1][1]):
    print("  %-24s %5.1f/%-3d = %.2f" % (team[:24], w, n, w / n))
floor_pairs = [(va, vb) for va, vb, rows in pairs if statistics.pstdev([r["dd"] for r in rows]) == 0]
print("version pairs whose every block dd is 0 (floor or identical play): %s" % ", ".join("v%d-v%d" % x for x in floor_pairs))
inf = [(statistics.stdev([r["dd"] for r in rows]), len(rows)) for va, vb, rows in pairs if (va, vb) not in floor_pairs]
psd = (sum(s * s * (n - 1) for s, n in inf) / sum(n - 1 for _, n in inf)) ** .5
print("pooled SD of block dd without those pairs: %.3f (with: %.3f)" % (psd, pooled_sd_d))

section("K. a fixed block pool caps precision: MDE80 of mean dd when blocks are limited")
for nb in (42, 84, 126):
    out = []
    for r in (1, 2, 4, 1000):
        se_ = ((tau2 + 2 * sw_d / r) / nb) ** .5
        out.append("r=%s %.3f" % ("inf" if r == 1000 else r, Z * se_))
    print("blocks %3d (= %2d opponents x 7 maps): %s" % (nb, nb // 7, "; ".join(out)))
print("with a fixed 42-block set, even infinite repeats cannot reach MDE 0.10: more opponents/maps, not more repeats")

section("L. K10 'clearly worse against one opponent' rule: false alarm under no effect (sign-flip of real block dd)")
import importlib.util
spec = importlib.util.spec_from_file_location("challenge", P("ops", "challenge.py"))
ch = importlib.util.module_from_spec(spec); spec.loader.exec_module(ch)
teamname = {}
for g in G:
    teamname[g["tid"]] = g["team"]
for va, vb, rows in pairs:
    teams = {r["k"][0] for r in rows}
    if len(teams) < 4 or statistics.pstdev([r["dd"] for r in rows]) == 0:
        continue
    flagged = fails = 0
    N = 2000
    for _ in range(N):
        rr = []
        for r in rows:
            sgn = 1 if rng.random() < 0.5 else -1
            dmv = 0.0 if r["dm"] is None else sgn * r["dm"]
            rr.append(dict(team=teamname[r["k"][0]], dd=sgn * r["dd"], dm=dmv))
        v, _ = ch.k10_verdict(rr)
        flagged += v.startswith("fail (clearly worse")
        fails += v != "pass"
    print("v%d-v%d (%d blocks, %d opponents): P(flag some opponent | null) %.3f, P(not pass | null) %.3f" % (
        va, vb, len(rows), len(teams), flagged / float(N), fails / float(N)))

section("M. BO7 match probability at the champion's observed game rates (v5, non-holdout challenge games)")
for team, (w, n) in sorted(byteam.items(), key=lambda kv: kv[1][0] / kv[1][1]):
    pg = w / n
    if pg < 1:
        print("  %-24s p_game %.2f -> P(BO7) %.3f; +0.10 per game -> %.3f" % (team[:24], pg, bo7(pg), bo7(min(1, pg + 0.10))))

section("N. other stop rules and wall time")
pb = sum(math.comb(14, k) * 0.83 ** k * 0.17 ** (14 - k) for k in range(0, 10))
print("v8 S1 rule '5m + Leviathan <= 9 of 14 -> stop' at the champion's own rate 0.83: P(stop | no change) = %.3f" % pb)
dur = []
for r in log:
    info = jread(P("ops", "cache", "match_info", "%s.json" % r["match_id"]))
    if info and info["match"].get("createdAt") and info["match"].get("completedAt"):
        from datetime import datetime
        a = datetime.fromisoformat(info["match"]["createdAt"].replace("Z", "+00:00"))
        b = datetime.fromisoformat(info["match"]["completedAt"].replace("Z", "+00:00"))
        dur.append((b - a).total_seconds() / 60.0)
dur.sort()
print("challenge wall time created->completed (min): median %.1f, p90 %.1f, n %d" % (statistics.median(dur), dur[int(0.9 * len(dur))], len(dur)))
print("EXIT 0")
