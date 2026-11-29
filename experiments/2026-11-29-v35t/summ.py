"""v35t safety summary (scratch S from all.sh): per game W/L, turns, win condition, time-out/traceback lines in stderr,
Ti collected at r500/r800/r1000 (last round) us/them and our pulses (harvester built >= 5 times on one tile from r600);
for the LOG copies also the V3 report numbers (errors, max unit-turn us, turns over 10 ms) and the push DL counts.
  python3 -I experiments/2026-11-29-v35t/summ.py S"""
import collections, glob, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
S = sys.argv[1]


def v3(err, team):
    last = {}
    for ln in open(err):
        if ln.startswith("V3 {"):
            d = json.loads(ln[3:])
            if d["team"] == team:
                last[d["id"]] = d
    return (sum(d["errors"] for d in last.values()), max([d["max_us"] for d in last.values()] or [0]),
            sum(d["over10"] for d in last.values()))


tot = collections.Counter()
for js in sorted(glob.glob(os.path.join(S, "err", "*.json"))):
    n = os.path.basename(js)[:-5]
    a, m, seat, sd = n.split("_")
    me = seat
    op = "B" if me == "A" else "A"
    j = json.load(open(js))
    w = j["winner"]
    res = "W" if w == me else ("L" if w else "D")
    err = js[:-5] + ".err"
    tmo = sum(1 for ln in open(err) if re.search(r"time ?out|exceed|TLE|Traceback", ln, re.I))
    D = decode.decode(js[:-5].replace("/err/", "/rep/") + ".replay", True)
    rd = D["rounds"]
    N = len(rd)
    ti = " ".join("%d/%d" % (rd[min(k, N - 1)][me]["titanium_collected"], rd[min(k, N - 1)][op]["titanium_collected"])
                  for k in (500, 800, 999))
    hb = collections.Counter((l["x"], l["y"]) for l in D["lifetimes"] if l["team"] == me and l["kind"] == "harvester" and l["born"] >= 600)
    pul = sum(c for c in hb.values() if c >= 5)
    s = "%-24s %s %4d %-18s tmo/tb=%d ti500/800/end us/them=%s pulses=%d" % (n, res, j["turns"], j["win_condition"], tmo, ti, pul)
    if a.endswith("log"):
        e, mx, o10 = v3(err, me)
        txt = open(err).read()
        s += " err=%d max_us=%d over10=%d push_reopen=%d raid_stop=%d" % (
            e, mx, o10, len(re.findall(r"DL pkg3 push reopen", txt)), len(re.findall(r"DL pkg3 push raid_stop", txt)))
        tot["err"] += e; tot["over10"] += o10; tot["max_us"] = max(tot["max_us"], mx)
    else:
        tot[res] += 1
    tot["tmo"] += tmo
    print(s)
print("TOTAL upload copy W-L-D %d-%d-%d; tmo/traceback lines %d; LOG copies errors %d, over10 %d, max unit-turn %d us" % (
    tot["W"], tot["L"], tot["D"], tot["tmo"], tot["err"], tot["over10"], tot["max_us"]))
