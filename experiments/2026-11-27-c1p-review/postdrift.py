"""Review (docs/review-arg12c-2026-11-27.md): the C1' ledger sums over [r_name, min(190, end)], but fidelity F2 looks only
at [b - 1, b + 9] (experiments/2026-11-27-build-pkg3/fid.py:9). Per v28 C1 counted-hit raid: PUPPET_FAIL / REPATH / RETRY
lines of the counterfactual (part off) react run and of the arm react run in (b + 9, close], by the action's first word,
against the ledger's opponent side after the first spike (2.5 x (op - op_pre)). The PUPPET lines are the puppet's stdout in
the replay overlays (fid.f2 reads them the same way); every replay passes graphfeat.refuse_holdout on both ids first.
Usage: FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-c1p-review/postdrift.py > experiments/2026-11-27-c1p-review/postdrift_log.txt"""
import collections, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
MAT = os.path.join(ROOT, "experiments", "2026-11-27-arg12-material")
CNT = os.path.join(ROOT, "experiments", "2026-11-27-c1p-count")
sys.path.insert(0, MAT)
import lib28 as L  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-26-arg11-count"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-27-build-pkg3"))
import graphfeat as G  # noqa: E402
import fid  # noqa: E402
RX = re.compile(r"^(PUPPET_FAIL|PUPPET_REPATH|PUPPET_RETRY) r(\d+) (?:id)?(\d+) ?(.*)$")
led = {x["gid"]: x for x in json.load(open(os.path.join(CNT, "ledger.json"))) if x["part"] == "C1"}
cf = {r["gid"]: r for r in json.load(open(os.path.join(MAT, "cf28.json"))) if r["part"] == "C1"}


def hit(r):
    return bool(r.get("scene") and r["fid"]["f1"] and r["fid"]["f2_ok"] and r["scene"]["i"] and r["scene"]["ii"])


FIRST = {}


def lines(path, lo, hi, key=None):
    c = collections.Counter()
    ov = fid.decode.overlays(path)
    for ln in (l2 for (rr, uid, text) in ov["stdout"] for l2 in text.splitlines()):
        m = RX.match(ln.strip())
        if m and lo <= int(m.group(2)) <= hi:
            t = m.group(4)
            w = re.match(r"\['(\w+)'", t)
            a = w.group(1) if w else t.split()[0] if t else "-"
            c[(m.group(1)[7:], a)] += 1
            if key is not None and a not in ("heal", "spike", "fire"):
                FIRST[key] = min(FIRST.get(key, 10 ** 6), int(m.group(2)))
    return c


print("$ FLORENT_SCRATCH=$F python3 -I experiments/2026-11-27-c1p-review/postdrift.py")
games = L.games()
tot_cf, tot_arm, rows = collections.Counter(), collections.Counter(), []
for gid, run in sorted(L.runs().items()):
    r = cf.get(gid)
    if not r or not hit(r) or gid not in led or games[gid]["holdout"]:
        continue
    pr = run["pairs"]["C1"]
    w = L.wdir(gid)
    x = led[gid]
    b = r["scene"]["b"]
    lo, hi = b + 10, x["close"]
    g = games[gid]
    G.refuse_holdout(g["path"], g["map"], g["team_id"])
    G.refuse_holdout(g["path"], g["map"], L.common.OUR_ID)
    c_cf = lines(os.path.join(w, pr["cf_react"] + ".replay26"), lo, hi, key=gid)
    c_arm = lines(os.path.join(w, pr["arm_react"] + ".replay26"), lo, hi)
    tot_cf.update(c_cf)
    tot_arm.update(c_arm)
    nb = sum(v for (k, a), v in c_cf.items() if k == "FAIL" and a in ("build", "harvester", "conveyor", "splitter"))
    rows.append((r["team"][:10], r["map"], b, hi, sum(c_cf.values()), sum(c_arm.values()), nb, 2.5 * (x["raid"][1] - x["pre"][1]),
                 "first move/build/convert-type line r%s" % FIRST.get(gid)))
print("counted-hit raids", len(rows))
print("PUPPET lines in (b + 9, close]: counterfactual %d (raids with any: %d), arm %d" % (
    sum(tot_cf.values()), sum(1 for t in rows if t[4] > 0), sum(tot_arm.values())))
print("counterfactual by (kind, action):", dict(tot_cf.most_common(15)))
print("arm by (kind, action):", dict(tot_arm.most_common(8)))
gaps = sorted(FIRST[g] - (cf[g]["scene"]["b"] + 9) for g in FIRST)
print("rounds from b + 9 to the first counterfactual PUPPET line that is not a heal / spike / fire (none of E3's classes):", gaps)
print("per raid: team map b close | cf lines, arm lines, cf FAIL build-like | 2.5 x op after the first spike | first such line")
for t in rows:
    print(" ", *t)
