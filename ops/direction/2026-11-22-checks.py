"""Numbers behind ops/direction/2026-11-22.md (direction check). Reads only number files: ops/results.jsonl (series level and
the scored_map flag, never map content), loop/ladder/*-ladder.json, ops/gauntlets.json, ops/gaps.jsonl, ops/deep_queue.jsonl,
ops/calibration.jsonl, ops/token_log.jsonl, loop/state.json. No server call, no replay decoding.
Run: python3 -I ops/direction/2026-11-22-checks.py"""
import bisect, collections, glob, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
P = lambda *a: os.path.join(ROOT, *a)
J = lambda f: [json.loads(l) for l in open(P(*f.split("/"))) if l.strip()]

rows = J("ops/results.jsonl")
lad = sorted([r for r in rows if r.get("kind") == "ladder"], key=lambda r: r["completed_at"])

snaps = []
for f in sorted(glob.glob(P("loop", "ladder", "*-ladder.json"))):
    m = re.match(r"(\d{8}T\d{6}Z)-ladder\.json", os.path.basename(f))
    if not m:
        continue
    ts = m.group(1)
    iso = "%s-%s-%sT%s:%s" % (ts[:4], ts[4:6], ts[6:8], ts[9:11], ts[11:13])
    teams = json.load(open(f)).get("teams", [])
    snaps.append((iso, {t.get("team_name"): (i, t.get("rating")) for i, t in enumerate(teams, 1)}))
keys = [s[0] for s in snaps]

print("[A] ladder segments by our server version (consecutive runs)")
seg = []
for r in lad:
    v = r["our_version"]
    if not seg or seg[-1]["v"] != v:
        seg.append(dict(v=v, start=r["completed_at"][:16], r0=r["rating_before"], n=0, w=0, gw=0, gl=0))
    s = seg[-1]
    s["n"] += 1; s["w"] += bool(r["won"]); s["gw"] += r["score_us"]; s["gl"] += r["score_opp"]
    s["end"] = r["completed_at"][:16]; s["r1"] = r["rating_before"] + (r["rating_change"] or 0)
for s in seg:
    print("  v%-2d %s..%s rating %.0f->%.0f (%+.0f) series %d/%d games %d-%d" % (
        s["v"], s["start"], s["end"], s["r0"], s["r1"], s["r1"] - s["r0"], s["w"], s["n"], s["gw"], s["gl"]))

print("\n[B] ladder series by opponent strength (opponent rank/rating from the last snapshot before the series)")
per = collections.OrderedDict()
for r in lad:
    i = bisect.bisect_right(keys, r["completed_at"][:16]) - 1
    if i < 0:
        continue
    rk, rt = snaps[i][1].get(r["opponent"]["team_name"], (None, None))
    if rt is None:
        continue
    per.setdefault(r["our_version"], []).append((rk, rt, bool(r["won"]), r["rating_before"]))
tot8 = [0, 0]
for v, L in per.items():
    hi = [x for x in L if x[1] > x[3]]; lo = [x for x in L if x[1] <= x[3]]; t8 = [x for x in L if x[0] <= 8]
    tot8[0] += sum(x[2] for x in t8); tot8[1] += len(t8)
    f = lambda K: "%d/%d" % (sum(x[2] for x in K), len(K))
    print("  v%-2d n=%-3d opp median %.0f | vs higher-rated %s | vs lower-rated %s | vs top8 %s" % (
        v, len(L), sorted(x[1] for x in L)[len(L) // 2], f(hi), f(lo), f(t8)))
print("  all versions vs top8: %d/%d" % tuple(tot8))

print("\n[C] ladder_check baseline: v11 (server 10) ladder games against the five pinned submissions")
lc = json.load(open(P("ops", "gauntlets.json")))["sets"]["ladder_check"]["entries"]
teams = {e["team"]: e["pin_match"] for e in lc}
maps = set(lc[0]["maps"])
pinver = {r["opponent"]["team_name"]: r["opponent"]["version"] for r in rows if r.get("match_id") in teams.values()}
cat = {"set maps": [0, 0], "other unsealed": [0, 0], "sealed": [0, 0]}
same = 0
for r in rows:
    if r.get("kind") == "ladder" and r["our_version"] == 10 and r["opponent"]["team_name"] in teams:
        same += r["opponent"]["version"] == pinver.get(r["opponent"]["team_name"])
        for g in r["games"]:
            k = "sealed" if g.get("scored_map") else ("set maps" if g["map"] in maps else "other unsealed")
            cat[k][0] += bool(g["we_won"]); cat[k][1] += 1
allw = sum(c[0] for c in cat.values()); alln = sum(c[1] for c in cat.values())
print("  series against the same pinned submission version: %d" % same)
for k, (w, n) in cat.items():
    print("  %-15s %d/%d = %.3f" % (k, w, n, w / n))
for name, (w, n) in (("all maps (rule in decisions.md)", (allw, alln)), ("set maps only", tuple(cat["set maps"]))):
    p = w / n; thr = p - 2 * (p * (1 - p) / 35) ** 0.5
    k = max(i for i in range(36) if i / 35 < thr)
    print("  baseline %s %.3f -> 2 SE threshold over 35 games %.3f (revert if <= %d wins)" % (name, p, thr, k))

print("\n[D] open items")
g = J("ops/gaps.jsonl")
print("  gaps by status", dict(collections.Counter(x.get("status") for x in g)), "principle", dict(collections.Counter(x.get("principle") for x in g)))
q = J("ops/deep_queue.jsonl")
print("  deep queue", dict(collections.Counter(x.get("status") for x in q)))
c = J("ops/calibration.jsonl")
print("  calibration rows %d, last id %s" % (len(c), c[-1].get("id")))
st = json.load(open(P("loop", "state.json")))
print("  loop champion %s, passes %d, sealed-map uses %d (release_eval: one use per 10 passes)" % (st["champion"], st["passes"], st["score_uses"]))
print("  loop runs:", sorted(os.listdir(P("loop", "runs")))[-3:])

print("\n[E] tokens (ops/token_log.jsonl) grouped by chain")
t = {x["agent"]: x["tokens"] for x in J("ops/token_log.jsonl")}
chains = collections.OrderedDict([
    ("argument 4 (+review, core-hp probe)", ["argument 4", "argument 4 review", "probe core hp"]),
    ("argument 5 (+review, probes x4)", ["argument 5", "argument 5 review", "probes x4"]),
    ("argument 6 (+review, probes x3)", ["argument 6", "argument 6 review", "probes x3"]),
    ("v12 chain (arg-3 review, build, server verdict)", ["argument-3 review", "v12 builder", "v12 server verdict"]),
    ("v13 build", ["v13 builder"]),
    ("scouting and dissect reads", ["scout layer 0-1", "scout S1' deep read", "scout S2 deep read", "ring-reach counts", "scout S3 layer 1", "dissect WER deep read"]),
    ("README", ["README"]),
])
for k, names in chains.items():
    print("  %-50s %9d" % (k, sum(t.get(n, 0) for n in names)))
print("  total %d over %d agents; dates in log: %s" % (sum(t.values()), len(t), sorted({x['t'] for x in J('ops/token_log.jsonl')})))
