import bisect, collections, glob, json, os, re, sys
ROOT = sys.argv[1]
P = lambda *a: os.path.join(ROOT, *a)
J = lambda f: [json.loads(l) for l in open(P(*f.split("/"))) if l.strip()]
rows = J("ops/results.jsonl")
lad = sorted([r for r in rows if r.get("kind") == "ladder"], key=lambda r: r["completed_at"])
snaps = []
for f in sorted(glob.glob(P("loop", "ladder", "*-ladder.json"))):
    m = re.match(r"(\d{8}T\d{6}Z)-ladder\.json", os.path.basename(f))
    if not m: continue
    ts = m.group(1); iso = "%s-%s-%sT%s:%s" % (ts[:4], ts[4:6], ts[6:8], ts[9:11], ts[11:13])
    teams = json.load(open(f)).get("teams", [])
    snaps.append((iso, {t.get("team_name"): (i, t.get("rating")) for i, t in enumerate(teams, 1)}))
keys = [s[0] for s in snaps]
print("[A] ladder segments since 2026-11-22T09 (consecutive runs of one server version)")
seg = []
for r in lad:
    if r["completed_at"] < "2026-11-22T09": continue
    v = r["our_version"]
    if not seg or seg[-1]["v"] != v:
        seg.append(dict(v=v, start=r["completed_at"][:16], r0=r["rating_before"], n=0, w=0, gw=0, gl=0))
    s = seg[-1]; s["n"] += 1; s["w"] += bool(r["won"]); s["gw"] += r["score_us"]; s["gl"] += r["score_opp"]
    s["end"] = r["completed_at"][:16]; s["r1"] = r["rating_before"] + (r["rating_change"] or 0)
for s in seg:
    print("  v%-2d %s..%s rating %.0f->%.0f (%+.0f) series %d/%d games %d-%d" % (s["v"], s["start"], s["end"], s["r0"], s["r1"], s["r1"]-s["r0"], s["w"], s["n"], s["gw"], s["gl"]))
print("\n[B] ladder series by opponent strength (rank/rating from last snapshot before the series)")
def strength(lo, hi, label):
    per = collections.OrderedDict()
    for r in lad:
        if not (lo <= r["completed_at"] < hi): continue
        i = bisect.bisect_right(keys, r["completed_at"][:16]) - 1
        if i < 0: continue
        rk, rt = snaps[i][1].get(r["opponent"]["team_name"], (None, None))
        if rt is None: continue
        per.setdefault(r["our_version"], []).append((rk, rt, bool(r["won"]), r["rating_before"], r["score_us"], r["score_opp"]))
    for v, L in per.items():
        hi_ = [x for x in L if x[1] > x[3]]; lo_ = [x for x in L if x[1] <= x[3]]; t8 = [x for x in L if x[0] <= 8]
        f = lambda K: "%d/%d" % (sum(x[2] for x in K), len(K))
        g8 = "%d-%d" % (sum(x[4] for x in t8), sum(x[5] for x in t8))
        print("  %s v%-2d n=%-3d opp median %.0f | vs higher-rated %s | vs lower-rated %s | vs top8 series %s games %s" % (label, v, len(L), sorted(x[1] for x in L)[len(L)//2], f(hi_), f(lo_), f(t8), g8))
strength("2026-11-19", "2026-11-22T09", "before-window")
strength("2026-11-22T09", "2026-12-31", "window")
print("\n[C] games with >=4 wins needed: top8 series where we took >=3 games (close)")
for lo, hi in (("2026-11-19","2026-11-22T09"),("2026-11-22T09","2026-12-31")):
    c = collections.Counter()
    for r in lad:
        if not (lo <= r["completed_at"] < hi): continue
        i = bisect.bisect_right(keys, r["completed_at"][:16]) - 1
        if i < 0: continue
        rk, rt = snaps[i][1].get(r["opponent"]["team_name"], (None, None))
        if rk is None or rk > 8: continue
        c[r["score_us"]] += 1
    print("  %s..%s top8 series by our game score %s" % (lo, hi, dict(sorted(c.items()))))
print("\n[D] unrated tickets in window by our version")
c = collections.Counter(r["our_version"] for r in rows if r.get("kind") != "ladder" and r["completed_at"] >= "2026-11-23")
print("  ", dict(sorted(c.items())), "total", sum(c.values()))
print("\n[E] tokens since 2026-11-23 (ops/token_log.jsonl) by chain (name match, see GROUPS)")
GROUPS = collections.OrderedDict([
 ("arg8 chain (tree slots, hyps, 6 switch builds, calib, arg8, review, material, cf, verdict review)", ["a8af2780","a986807c","a1986127","aca1c9de","ae203695","a06de6b3","ac563f52","arg8-material","arg8-cf","arg8-verdict-review"]),
 ("v15 structure (dec_claim/strike, SHIP3D)", ["a88e74e3"]),
 ("arg9 chain (tree slots, fixes C1B1 A4 C1n-E3 B1E3, counts x5, reviews x3, material, send, presend)", ["tree-method-slots-arg9","build-c1b1","arg9-counts","arg9-review","build-a4","arg9-counts2","arg9-counts3","arg9-counts3b","build-c1n-e3","arg9-s13-review","arg9-send-prep","arg9-counts4","arg9-material","arg9-verdict-review","build-b1e3fix","s16-review","presend10","s16-2-review"]),
 ("R3 relay chain (diag, R1/R2/R3 counts+reviews, shadow+active build)", ["relay-diag","r1-review","r1-counts","r2-review","r3-counts","r3-review","build-r3shadow","build-r3active"]),
 ("tree stage-1 card (G2/I6)", ["tree-g2-i6"]),
 ("arg9b + lever + state slot + review + switch inventory (11-26)", ["arg9b-material","lever3","build-stateslot","review-arg9b-two-layer","switch-inventory"]),
])
t = [x for x in J("ops/token_log.jsonl") if x.get("t","") >= "2026-11-23"]
byname = {x["agent"]: x for x in t}
used = set()
for k, names in GROUPS.items():
    s = sum(byname[n]["tokens"] for n in names if n in byname); used |= set(names)
    op = sum(byname[n]["tokens"] for n in names if n in byname and byname[n].get("model") == "opus")
    print("  %9d (opus %9d) %2d agents  %s" % (s, op, sum(n in byname for n in names), k))
rest = [x["agent"] for x in t if x["agent"] not in used]
tot = sum(x["tokens"] for x in t)
print("  unassigned:", rest)
print("  total %d over %d agents; opus %d; rows without 'kind': %d" % (tot, len(t), sum(x["tokens"] for x in t if x.get("model")=="opus"), sum("kind" not in x for x in t)))
print("\n[F] agent overlap from token_log (start = t - ms; rows without ms skipped)")
from datetime import datetime, timedelta
iv = []
for x in t:
    if "ms" not in x: continue
    s = x["t"].replace("Z","")
    e = datetime.fromisoformat(s if len(s) > 16 else s + ":00")
    iv.append((e - timedelta(milliseconds=x["ms"]), e, x["agent"]))
pts = sorted([(a, 1, n) for a, b, n in iv] + [(b, -1, n) for a, b, n in iv])
cur = set(); mx = 0
for tm, d, n in pts:
    if d == 1: cur.add(n)
    else: cur.discard(n)
    if len(cur) > 2: print("  >2 at", tm, sorted(cur))
print("\n[G] open items")
g = J("ops/gaps.jsonl")
print("  gaps", len(g), "status", dict(collections.Counter(x.get("status") for x in g)), "principle", dict(collections.Counter(str(x.get("principle"))[:20] for x in g)))
c = J("ops/calibration.jsonl"); print("  calibration rows %d, last %s" % (len(c), c[-1].get("id")))
q = J("ops/deep_queue.jsonl"); print("  deep queue", dict(collections.Counter(x.get("status") for x in q)))
st = json.load(open(P("loop", "state.json"))); print("  loop champion %s passes %d score_uses %d" % (st["champion"], st["passes"], st["score_uses"]))
print("  loop runs last:", sorted(os.listdir(P("loop", "runs")))[-2:])
print("\n[H] turret counts per game, ladder, not scored map, not verdict maps (lofoten samso inari); median ours / theirs")
VM = {"lofoten", "samso", "inari"}
import statistics as S
def med(x): return S.median(x) if x else None
for lo, hi, lab in (("2026-11-19","2026-11-22T09","before"),("2026-11-22T09","2026-12-31","window")):
    for top in (True, False):
        us_sp, th_sp, us_all, th_all, n = [], [], [], [], 0
        wc = collections.Counter()
        for r in lad:
            if not (lo <= r["completed_at"] < hi): continue
            i = bisect.bisect_right(keys, r["completed_at"][:16]) - 1
            if i < 0: continue
            rk, rt = snaps[i][1].get(r["opponent"]["team_name"], (None, None))
            if rk is None or (rk <= 8) != top: continue
            for g in r["games"]:
                if g.get("scored_map") or g["map"] in VM: continue
                o = "turrets_" + g["our_side"].lower(); t = "turrets_" + ("b" if g["our_side"] == "A" else "a")
                us_sp.append(g[o].get("spike", 0)); th_sp.append(g[t].get("spike", 0))
                us_all.append(sum(g[o].values())); th_all.append(sum(g[t].values())); n += 1
                wc[("W" if g["we_won"] else "L", g["win_condition"])] += 1
        print("  %-6s %s games %d | spikes us %s them %s | all turrets us %s them %s | %s" % (lab, "top8 " if top else "rest ", n, med(us_sp), med(th_sp), med(us_all), med(th_all), dict(wc)))
print("\n[I] package ceiling (model): our sides vs top (lever3 group a, r150). cf = connected_ti + cut + isolated (upper bound: every cut and isolated harvester delivers Ti)")
rows3 = J("experiments/2026-11-26-lever-count/lever3_rows.jsonl")
A = [r for r in rows3 if r["group"] == "a"]
by = collections.defaultdict(dict)
for r in A:
    by[(r["match_id"], r["game"])]["us" if r["is_us"] else "op"] = r
def bucket(a, b):
    if b == 0: return "eq0" if a == 0 else "inf"
    x = a / b
    return "<0.8" if x < 0.8 else (">1.25" if x > 1.25 else "mid")
c0 = collections.Counter(); c1 = collections.Counter(); c2 = collections.Counter(); n = 0
for k, d in by.items():
    if "us" not in d or "op" not in d: continue
    u = d["us"]["R"].get("150"); o = d["op"]["R"].get("150")
    if not u or not o: continue
    n += 1
    a = u["connected_ti"]; b = o["connected_ti"]
    cf = a + u["reasons"]["cut"] + u["reasons"]["isolated"]
    cfc = a + u["reasons"]["cut"]
    c0[bucket(a, b)] += 1; c1[bucket(cf, b)] += 1; c2[bucket(cfc, b)] += 1
print("  paired games", n)
print("  now                 ", dict(c0))
print("  cut fixed only      ", dict(c2))
print("  cut+isolated fixed  ", dict(c1))
