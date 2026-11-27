"""tables13p: the cover policies of policy13.py against the cutting spikes of the cut count, with cost and the cost-rule check.
  python3 -I experiments/2026-11-27-arg13-count/tables13p.py > experiments/2026-11-27-arg13-count/tables13p.md"""
import gzip, json, os, statistics as stt
HERE = os.path.dirname(os.path.abspath(__file__))
CUT = os.path.join(HERE, "..", "2026-11-27-cut-count")
OPP = ["EMPEROR Tung", "Pantheon", "Torsko", "Cookie SE", "Erebus"]
POL = ("pre2", "pre3", "pre4", "react", "pre2+react")


def short(t):
    for o in OPP:
        if t.startswith(o.split()[0]):
            return o
    return t


def med(v):
    v = [x for x in v if x is not None]
    if not v:
        return "-"
    q = stt.quantiles(v, n=4) if len(v) > 1 else [v[0]] * 3
    return "%g (%g-%g)" % (stt.median(v), q[0], q[2])


def pct(a, b):
    return "%d/%d (%d%%)" % (a, b, round(100 * a / b)) if b else "0/0"


H = int(os.environ.get("ARG13_H", "150"))
games = [json.loads(l) for l in gzip.open(os.path.join(HERE, "rows13p.jsonl.gz" if H == 150 else "rows13p_h%d.jsonl.gz" % H), "rt")]
for g in games:
    g["opp"] = short(g["team"])
cut = [json.loads(l) for l in gzip.open(os.path.join(CUT, "rows_ours.jsonl.gz"), "rt")]
cut = [r for r in cut if r["is_us"] and r["map"] != "oresund"]
first = {}
for r in cut:
    for h in r["res"]["harv"]:
        if not h["cuts"]:
            continue
        cu = h["cuts"][0]
        if cu.get("cause") != "spike" or cu["r"] > H or not cu.get("spike"):
            continue
        end = min(H, h["r_last"])
        conn = sum(max(0, min(b, end) - max(a, cu["r"]) + 1) for a, b in h["conn_iv"] if b >= cu["r"])
        first.setdefault(r["gid"], []).append({"sid": cu["spike"]["id"], "x": cu["spike"]["x"], "y": cu["spike"]["y"], "rp": cu["spike"]["born"],
                                               "saved": max(0, end - cu["r"] + 1 - conn)})
ng = [g for g in games if g["map"] != "oresund"]
print("$ ARG13_H=%d python3 -I experiments/2026-11-27-arg13-count/tables13p.py > experiments/2026-11-27-arg13-count/%s\n" % (H, "tables13p.md" if H == 150 else "tables13p_h%d.md" % H))
print("horizon H = r%d (first cuts <= H, saved rounds to H, mines laid <= H; read r150 as H below)\n" % H)


def mined_by(g, pol, x, y, rp, L=0):
    r0 = g["pol"][pol]["mined"].get("%d,%d" % (x, y))
    if r0 is None:
        return False
    if pol.startswith("pre") and "react" not in pol:
        return r0 + L <= rp - 1
    if pol == "pre2+react":
        rr = g["pol"]["pre2"]["mined"].get("%d,%d" % (x, y))
        if rr is not None and rr + L <= rp - 1:
            return True
        rl = g["pol"]["react"]["mined"].get("%d,%d" % (x, y))
        return rl is not None and rl <= rp - 1
    return r0 <= rp - 1


def grow(name, fn):
    cells = []
    for o in OPP + [None]:
        v = [g for g in ng if o is None or g["opp"] == o]
        cells.append(fn(v))
    print("| %s | %s |" % (name, " | ".join(cells)))


def head():
    print("| | " + " | ".join(OPP) + " | all |")
    print("|---|" + "---|" * (len(OPP) + 1))


print("## 1. Live cover set EL (empty, Chebyshev <= 4, 8-adjacent to delivering Ti paths) and the cutting spikes\n")
head()
grow("|EL| over rounds with a live path, median of game medians", lambda v: med([stt.median(g["el_sizes"]) for g in v if g["el_sizes"]]))
grow("cutting spikes' harvester cuts (first cut <= r150)", lambda v: str(sum(len(first.get(g["gid"], [])) for g in v)))
def cutting(v):
    out = []
    for g in v:
        sp = {s["id"]: s for s in g["spikes"]}
        for f in first.get(g["gid"], []):
            out.append((g, f, sp.get(f["sid"])))
    return out
grow("  spike touched a live path at rp-1", lambda v: pct(sum(1 for g, f, s in cutting(v) if s), len(cutting(v))))
grow("  spike tile in EL at rp-1", lambda v: pct(sum(1 for g, f, s in cutting(v) if s and s["in_EL"]), len(cutting(v))))
grow("  spike band d = 2 / 3 / 4 / > 4", lambda v: "/".join(str(sum(1 for g, f, s in cutting(v) if s and (s["core_d"] == d if d < 5 else s["core_d"] > 4))) for d in (2, 3, 4, 5)))
print()

print("## 2. Policies: harvester cuts (first, <= r150) whose spike tile was mined by rp-1, and the cost per game\n")
for L in (0, 5):
    print("lay delay L = %d (pre policies; react has its own lag model)" % L)
    head()
    for p in POL:
        grow(p + ": blocked cuts", lambda v, p=p: pct(sum(1 for g, f, s in cutting(v) if mined_by(g, p, f["x"], f["y"], f["rp"], L)), len(cutting(v))))
    print()
head()
for p in POL:
    grow(p + ": mines per game, median (Q1-Q3)", lambda v, p=p: med([g["pol"][p]["n"] for g in v]))
    grow(p + ": of them later built on by us (yield)", lambda v, p=p: med([g["pol"][p]["yield"] for g in v]))
    grow(p + ": mine Ti + scale term per game, median", lambda v, p=p: med([round(g["pol"][p]["ti"] + g["pol"][p]["scale_term"]) for g in v]))
print()

print("## 3. Cost-rule check before results (per game): benefit 2.5 x saved connected rounds of blocked first cuts (to r150 or base death),")
print("cost = mine Ti + scale term of the policy. 'pass' = benefit >= cost. Upper bound for benefit: no clearing, no target shift.\n")
for L in (0, 5):
    print("L = %d" % L)
    head()
    for p in POL:
        def bc(g, p=p):
            b = sum(2.5 * f["saved"] for f in first.get(g["gid"], []) if mined_by(g, p, f["x"], f["y"], f["rp"], L))
            return b, g["pol"][p]["ti"] + g["pol"][p]["scale_term"]
        grow(p + ": sum benefit / sum cost", lambda v, bc=bc: "%d / %d" % (sum(bc(g)[0] for g in v), sum(bc(g)[1] for g in v)))
        grow(p + ": games pass / games with a blocked cut", lambda v, bc=bc: "%d / %d" % (sum(1 for g in v if bc(g)[0] > 0 and bc(g)[0] >= bc(g)[1]), sum(1 for g in v if bc(g)[0] > 0)))
    print()

print("## 4. React policy: firing (trigger rounds / events per game <= r150) and the share of live-contact spikes it mined first\n")
head()
grow("games with >= 1 trigger", lambda v: pct(sum(1 for g in v if g["trig_events"]), len(v)))
grow("trigger events per game, median (Q1-Q3)", lambda v: med([g["trig_events"] for g in v]))
grow("trigger rounds per game, median", lambda v: med([g["trig_rounds"] for g in v]))
cs = lambda v: [(g, s) for g in v for s in g["spikes"]]
grow("live-contact spikes <= r150", lambda v: str(len(cs(v))))
grow("  react mined by rp-1", lambda v: pct(sum(1 for g, s in cs(v) if s["react_lay"] is not None and s["react_lay"] <= s["rp"] - 1), len(cs(v))))
grow("  pre2 mined by rp-1", lambda v: pct(sum(1 for g, s in cs(v) if s["first_EL"] is not None and s["core_d"] <= 2 and s["first_EL"] <= s["rp"] - 1), len(cs(v))))
grow("  marked but laid too late (react)", lambda v: str(sum(1 for g, s in cs(v) if s["react_lay"] is not None and s["react_lay"] > s["rp"] - 1)))
grow("  never marked (react)", lambda v: str(sum(1 for g, s in cs(v) if s["react_lay"] is None)))
grow("pre2: (enemy builder, mined tile) pairs with the builder ending a turn orthogonally next to the still-empty tile, per game", lambda v: med([g["pre2_stand"] for g in v]))
grow("  games with >= 1 such pair", lambda v: pct(sum(1 for g in v if g["pre2_stand"]), len(v)))
grow("pre2: enemy builders ending a turn on a mined (still empty) tile, per game", lambda v: med([g["pre2_on_builders"] for g in v]))
grow("  games with >= 1", lambda v: pct(sum(1 for g in v if g["pre2_on_builders"]), len(v)))
ore = [g for g in games if g["map"] == "oresund"]
print()
print("oresund: %d games; react trigger games %d; pre2 mines median %s" % (len(ore), sum(1 for g in ore if g["trig_events"]), med([g["pol"]["pre2"]["n"] for g in ore])))
print("all 70: react trigger games %d (pkg2 %d, v20holdn %d); pre2 games with >= 1 mine %d" % (
    sum(1 for g in games if g["trig_events"]), sum(1 for g in games if g["trig_events"] and g["arm"] == "pkg2"),
    sum(1 for g in games if g["trig_events"] and g["arm"] == "holdn"), sum(1 for g in games if g["pol"]["pre2"]["n"])))
