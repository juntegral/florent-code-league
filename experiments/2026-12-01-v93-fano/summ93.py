"""v93 fano: one summary block per decoded server game (decode.py --entities JSON).
Usage: python3 -I summ93.py LIST DECDIR [--opp NAME] [--seat A|B] [--brief]
LIST lines: match_id game opp seat result(us 1/0) ver.  us = our seat from the scoreboard row."""
import json, sys, os
lst, dd = sys.argv[1], sys.argv[2]
args = sys.argv[3:]
fo = args[args.index("--opp") + 1] if "--opp" in args else None
fs = args[args.index("--seat") + 1] if "--seat" in args else None
brief = "--brief" in args
STR = ("spike", "sentinel", "gunner", "launcher", "mine", "barrier")


def fmt(e, ore=lambda x, y: ""):
    return "%s(%d,%d)r%d%s" % (ore(e["x"], e["y"]) or e["kind"][:3], e["x"], e["y"], e["born"], "-%d" % e["died"] if e["died"] else "")


for line in open(lst):
    p = line.split()
    m, g, seat, res, ver = p[0], p[1], p[-3], int(p[-2]), p[-1]
    opp = " ".join(p[2:-3])
    if fo and opp != fo or fs and seat != fs:
        continue
    f = os.path.join(dd, "%s_%s.json" % (m, g))
    if not os.path.exists(f):
        continue
    d = json.load(open(f))
    rows = d["header"]["rows"]
    us, th = seat, "B" if seat == "A" else "A"
    rr = d["rounds"]

    def at(r, t, k):
        return rr[min(r, len(rr) - 1)][t].get(k)

    L = d["lifetimes"]
    cpos = {e["team"]: (e["x"], e["y"]) for e in L if e["kind"] == "core"}

    def half(x, y, t):  # tile nearer team t core centre
        a = cpos[t]; b = cpos["B" if t == "A" else "A"]
        return (x - a[0] - .5) ** 2 + (y - a[1] - .5) ** 2 < (x - b[0] - .5) ** 2 + (y - b[1] - .5) ** 2

    def ore(x, y):
        try:
            return {2: "Ti", 4: "V"}.get(rows[y][x], "")
        except Exception:
            return "?"

    R = d["result"]
    print("== v%s %s %s_%s seat %s us=%s %s r%s | Ti coll us/them %s/%s" % (ver, opp, m[:8], g, seat, "W" if res else "L",
          R["win_condition"], R["turns"], R[us.lower() + "_titanium_collected"], R[th.lower() + "_titanium_collected"]))
    print("  Ti coll r50/100/200/400: us %s them %s" % ([at(r, us, "titanium_collected") for r in (50, 100, 200, 400)],
          [at(r, th, "titanium_collected") for r in (50, 100, 200, 400)]))
    print("  harv alive r100/200/400 us %s them %s" % ([at(r, us, "kinds").get("harvester", 0) for r in (100, 200, 400)],
          [at(r, th, "kinds").get("harvester", 0) for r in (100, 200, 400)]))
    for t in (us, th):
        hv = sorted((e for e in L if e["team"] == t and e["kind"] == "harvester" and e["born"] <= 300), key=lambda e: e["born"])
        print("  %s harv<=r300: %s" % ("US  " if t == us else "THEM", " ".join(fmt(e, ore) for e in hv[:14])))
    if brief:
        continue
    st = sorted((e for e in L if e["team"] == th and e["kind"] in STR and e["born"] <= 300 and half(e["x"], e["y"], us)), key=lambda e: e["born"])
    print("  THEM struct on our half<=r300 (%d): %s" % (len(st), " ".join(fmt(e) for e in st[:20])))
    st = sorted((e for e in L if e["team"] == us and e["kind"] in STR and e["born"] <= 300 and half(e["x"], e["y"], th)), key=lambda e: e["born"])
    print("  US struct on their half<=r300 (%d): %s" % (len(st), " ".join(fmt(e) for e in st[:12])))
    bd = sorted(e["died"] for e in L if e["team"] == us and e["kind"] == "builder_bot" and e["died"])
    bt = sorted(e["died"] for e in L if e["team"] == th and e["kind"] == "builder_bot" and e["died"])
    print("  builder deaths us %s them %s; builders built us %s them %s" % (bd[:10], bt[:10], R["built"][us].get("builder_bot"), R["built"][th].get("builder_bot")))
    print("  core hp min us %s them %s; Ti stock r100/200 us %s them %s" % (min(x[us]["core_hp"] for x in rr), min(x[th]["core_hp"] for x in rr),
          [at(r, us, "titanium") for r in (100, 200)], [at(r, th, "titanium") for r in (100, 200)]))
