"""tables13: tables of argument 13 from rows13.jsonl.gz (cover13.py) and the cut count rows (experiments/2026-11-27-cut-count/
rows_ours.jsonl.gz). No replay is opened here.  python3 -I experiments/2026-11-27-arg13-count/tables13.py > tables13.md"""
import gzip, json, os, statistics as stt
HERE = os.path.dirname(os.path.abspath(__file__))
CUT = os.path.join(HERE, "..", "2026-11-27-cut-count")
OPP = ["EMPEROR Tung", "Pantheon", "Torsko", "Cookie SE", "Erebus"]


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


games = [json.loads(l) for l in gzip.open(os.path.join(HERE, "rows13.jsonl.gz"), "rt")]
cut = [json.loads(l) for l in gzip.open(os.path.join(CUT, "rows_ours.jsonl.gz"), "rt")]
cut = [r for r in cut if r["is_us"] and r["map"] != "oresund"]
for g in games:
    g["opp"] = short(g["team"])

# first spike cuts <= r150 per game (harvester unit) -> spike id; saved rounds if the cut had not happened (to r150, base death kept)
first = {}
for r in cut:
    for h in r["res"]["harv"]:
        if not h["cuts"]:
            continue
        cu = h["cuts"][0]
        if cu.get("cause") != "spike" or cu["r"] > 150 or not cu.get("spike"):
            continue
        end = min(150, h["r_last"])
        conn = sum(max(0, min(b, end) - max(a, cu["r"]) + 1) for a, b in h["conn_iv"] if b >= cu["r"])
        saved = max(0, end - cu["r"] + 1 - conn)
        first.setdefault(r["gid"], []).append({"sid": cu["spike"]["id"], "r": cu["r"], "saved": saved, "recut": bool(h["cuts"][1:])})
print("$ python3 -I experiments/2026-11-27-arg13-count/tables13.py > experiments/2026-11-27-arg13-count/tables13.md\n")
nf = sum(len(v) for v in first.values())
print("first spike cuts <= r150 (harvester units) matched from the cut count:", nf, "\n")

ng = [g for g in games if g["map"] != "oresund"]
spk = {}
for g in ng:
    for s in g["spikes"]:
        spk[(g["gid"], s["id"])] = (g, s)
cutting = []
for gid, lst in first.items():
    for f in lst:
        g, s = spk[(gid, f["sid"])]
        cutting.append((g, s, f))
csp = {}
for g, s, f in cutting:
    csp.setdefault((g["gid"], s["id"]), (g, s, []))[2].append(f)
print("distinct cutting spikes:", len(csp), "\n")

# ---- 1. pre-emptive cover: was the cutting spike's tile in E, and since when
print("## 1. Cutting spikes (first cut <= r150, spike unit): tile in E(rp-1), the run of rounds in E before rp\n")
print("| | " + " | ".join(OPP) + " | all |")
print("|---|" + "---|" * (len(OPP) + 1))
def row(name, fn):
    cells = []
    for o in OPP + [None]:
        v = [x for x in csp.values() if o is None or x[0]["opp"] == o]
        cells.append(fn(v))
    print("| %s | %s |" % (name, " | ".join(cells)))
row("cutting spikes", lambda v: str(len(v)))
row("tile in E at rp-1", lambda v: pct(sum(1 for g, s, f in v if s["in_E"]), len(v)))
row("  E run >= 2 / >= 6 / >= 11 / >= 21 rounds", lambda v: "/".join(str(sum(1 for g, s, f in v if s["in_E"] and s["E_run"] >= k)) for k in (2, 6, 11, 21)))
row("  E run median (Q1-Q3)", lambda v: med([s["E_run"] for g, s, f in v if s["in_E"]]))
row("tile in E58 at rp-1 (Chebyshev 5-8)", lambda v: str(sum(1 for g, s, f in v if s["in_E58"])))
row("|E| at rp-1 median", lambda v: med([s["n_E"] for g, s, f in v]))
row("|E58| at rp-1 median", lambda v: med([s["n_E58"] for g, s, f in v]))
print()

# ---- 2. the placer: stand tile, approach, mines in its way
print("## 2. The placer of the cutting spike: approach window tau, stand tile, steps on E tiles\n")
print("| | " + " | ".join(OPP) + " | all |")
print("|---|" + "---|" * (len(OPP) + 1))
row("placer found", lambda v: str(sum(1 for g, s, f in v if s.get("placer") is not None)))
row("tau = rounds within Chebyshev 3 of the tile before placing, median (Q1-Q3)", lambda v: med([s.get("tau") for g, s, f in v]))
row("  tau >= 2 / >= 4 / >= 6", lambda v: "/".join(str(sum(1 for g, s, f in v if (s.get("tau") or 0) >= k)) for k in (2, 4, 6)))
row("stand tile: block (ring) / E / our belt / other", lambda v: "/".join(str(sum(1 for g, s, f in v if s.get("stand_cls") == c)) for c in ("block", "E", "ourbelt", "other")))
row("ended a turn on an E tile in [a, rp]", lambda v: pct(sum(1 for g, s, f in v if s.get("stepE_first") is not None), len(v)))
row("  ... in [rp-15, rp]", lambda v: pct(sum(1 for g, s, f in v if s.get("stepE15_first") is not None), len(v)))
row("  first such round before rp: median", lambda v: med([s["rp"] - s["stepE15_first"] for g, s, f in v if s.get("stepE15_first") is not None]))
row("placer in core vision at a", lambda v: pct(sum(1 for g, s, f in v if s.get("vis_core_a")), len(v)))
row("placer in our builders' vision at a", lambda v: pct(sum(1 for g, s, f in v if s.get("vis_bot_a")), len(v)))
row("E tiles within Chebyshev 2 of the placer at a, median", lambda v: med([s.get("nE_near_a") for g, s, f in v]))
print()

# ---- 3. reactive feasibility
print("## 3. Our nearest builder: moves to a build stand of the spike tile (Manhattan, walls/buildings ignored)\n")
print("| | " + " | ".join(OPP) + " | all |")
print("|---|" + "---|" * (len(OPP) + 1))
row("moves at a, median (Q1-Q3)", lambda v: med([s.get("db_a") for g, s, f in v]))
row("moves at rp-1, median", lambda v: med([s.get("db_rp1") for g, s, f in v]))
row("reach + build before rp (moves_a + 1 <= tau)", lambda v: pct(sum(1 for g, s, f in v if s.get("db_a") is not None and s["db_a"] + 1 <= (s.get("tau") or 0)), len(v)))
row("  with a 2-round alert lag (moves_a + 3 <= tau)", lambda v: pct(sum(1 for g, s, f in v if s.get("db_a") is not None and s["db_a"] + 3 <= (s.get("tau") or 0)), len(v)))
row("a builder of ours within 3 moves at rp-1", lambda v: pct(sum(1 for g, s, f in v if (s.get("nb3_rp1") or 0) >= 1), len(v)))
row("our spike/gunner/sentinel built within Chebyshev 3 in [rp, rp+20]", lambda v: pct(sum(1 for g, s, f in v if s["answers"]), len(v)))
row("  first such, rounds after rp: median", lambda v: med([min(a[1] for a in s["answers"]) for g, s, f in v if s["answers"]]))
row("cutting spike died <= rp+20", lambda v: pct(sum(1 for g, s, f in v if s["died"] is not None and s["died"] <= s["rp"] + 20), len(v)))
print()

# ---- 4. all contact spikes (whole game, <= r150) for the firing band and the cover
print("## 4. All enemy spikes born <= r150 touching our core-reach chain at placement (contact), per opponent\n")
print("| | " + " | ".join(OPP) + " | all |")
print("|---|" + "---|" * (len(OPP) + 1))
def grow(name, fn):
    cells = []
    for o in OPP + [None]:
        v = [g for g in ng if o is None or g["opp"] == o]
        cells.append(fn(v))
    print("| %s | %s |" % (name, " | ".join(cells)))
cs = lambda v: [s for g in v for s in g["spikes"] if s["contact"] and s["rp"] <= 150]
grow("games", lambda v: str(len(v)))
grow("contact spikes <= r150", lambda v: str(len(cs(v))))
grow("  in E at rp-1", lambda v: pct(sum(1 for s in cs(v) if s["in_E"]), len(cs(v))))
grow("  in E58 at rp-1", lambda v: pct(sum(1 for s in cs(v) if s["in_E58"]), len(cs(v))))
grow("games with >= 1 contact spike in E <= r150", lambda v: pct(sum(1 for g in v if any(s["in_E"] for s in cs([g]))), len(v)))
grow("games with a chain (E defined) at some round <= r150", lambda v: pct(sum(1 for g in v if g["chain_rounds150"] > 0), len(v)))
grow("games with |union E| >= 1 <= r150", lambda v: pct(sum(1 for g in v if g["cover"]), len(v)))
print()

# ---- 5. cover economics per game
print("## 5. Cover economics per game (non-oresund): union of E over r <= 150 = mines a full cover lays if nothing is cleared\n")
print("| | " + " | ".join(OPP) + " | all |")
print("|---|" + "---|" * (len(OPP) + 1))
grow("|union E| per game, median (Q1-Q3)", lambda v: med([len(g["cover"]) for g in v]))
grow("|E| over rounds with a chain, median of game medians", lambda v: med([stt.median(g["E_sizes"]) for g in v if g["E_sizes"]]))
grow("first E round of the union, median", lambda v: med([min(c["r0"] for c in g["cover"]) for g in v if g["cover"]]))
grow("union tiles later built on by us <= r150 (yield) per game, median", lambda v: med([sum(1 for c in g["cover"] if c["yield_r"]) for g in v]))
grow("union tiles on ore per game, median", lambda v: med([sum(1 for c in g["cover"] if c["ore"]) for g in v]))
grow("mine Ti (6 x scale at first E) per game, median", lambda v: med([sum(c["ti"] for c in g["cover"]) for g in v]))
grow("scale term (1% x our base build cost after, to r150) per game, median", lambda v: med([round(sum(c["scale_term"] for c in g["cover"]), 1) for g in v]))
print()

# ---- 6. cost rule mirror on our own counted cuts: a perfect cover (blocks every cutting spike whose tile was in E for >= L rounds)
print("## 6. Cost-rule check before results: benefit of a perfect cover vs its cost, per game (delivery 2.5 Ti a round, HARV_OUT)\n")
print("Benefit = 2.5 x the connected rounds the base lost to first spike cuts <= r150 whose spike tile was in E for >= L rounds before")
print("placement (to r150 or the harvester's base death, whichever first; a later cut of the same harvester is not credited).")
print("Cost = the game's mine Ti + scale term (section 5; every union tile mined at its first E round, none cleared).\n")
for L in (1, 6, 11):
    print("L = %d" % L)
    print("| | " + " | ".join(OPP) + " | all |")
    print("|---|" + "---|" * (len(OPP) + 1))
    def bc(g):
        b = 0
        for f in first.get(g["gid"], []):
            s = spk[(g["gid"], f["sid"])][1]
            if s["in_E"] and s["E_run"] >= L:
                b += 2.5 * f["saved"]
        c = sum(x["ti"] + x["scale_term"] for x in g["cover"])
        return b, c
    grow("games", lambda v: str(len(v)))
    grow("benefit per game, median (Q1-Q3)", lambda v: med([bc(g)[0] for g in v]))
    grow("cost per game, median (Q1-Q3)", lambda v: med([round(bc(g)[1]) for g in v]))
    grow("sum benefit / sum cost", lambda v: "%d / %d" % (sum(bc(g)[0] for g in v), sum(bc(g)[1] for g in v)))
    grow("games benefit >= cost / games with benefit > 0", lambda v: "%d / %d" % (sum(1 for g in v if bc(g)[0] > 0 and bc(g)[0] >= bc(g)[1]), sum(1 for g in v if bc(g)[0] > 0)))
    print()
sv = [f["saved"] for v in first.values() for f in v]
print("saved rounds per first cut (harvester unit), all %d: %s; zero: %d" % (len(sv), med(sv), sum(1 for x in sv if x == 0)))
print()

# ---- 7. mirror: the opponents' own mines and turrets in these games
print("## 7. Mirror: the five opponents' own cover in these 60 games (their side, <= r150)\n")
print("| | " + " | ".join(OPP) + " | all |")
print("|---|" + "---|" * (len(OPP) + 1))
grow("own mines born <= r150 per side, median (Q1-Q3)", lambda v: med([g["opp_mines150"] for g in v]))
grow("  of them 8-adjacent to own core-reach belts at Chebyshev <= 4 of own core, per side", lambda v: med([g["opp_mines150_entry"] for g in v]))
grow("  sum entry / sum all", lambda v: "%d / %d" % (sum(g["opp_mines150_entry"] for g in v), sum(g["opp_mines150"] for g in v)))
grow("own spikes/gunners/sentinels born <= r150 per side, median", lambda v: med([g["opp_turrets150"] for g in v]))
print()

# ---- 8. re-cuts after reconnection (cut count rows): was the re-cutting spike's tile in E (cutlib cover rank)
print("## 8. Re-cuts after a reconnection (cut count rows, whole game) and the later cuts' cover\n")
n = rc = inE = 0
dc = []
for r in cut:
    for h in r["res"]["harv"]:
        for i, cu in enumerate(h["cuts"][1:], 1):
            n += 1
            sp = cu.get("spike")
            if sp:
                rc += 1
                dc.append(sp["d_core"])
                if (sp.get("cover") or {}).get("why") == "in_E":
                    inE += 1
print("later cuts (idx >= 1):", n, "by spike:", rc, "spike tile in E at placement-1:", inE, "| spike core Chebyshev:", sorted(dc))
print()

# ---- 9. oresund (firing band)
ore = [g for g in games if g["map"] == "oresund"]
print("## 9. oresund games: %d, with |union E| >= 1: %d, contact spikes: %d" % (len(ore), sum(1 for g in ore if g["cover"]),
      sum(1 for g in ore for s in g["spikes"] if s["contact"])))
print("all 70 games with |union E| >= 1 <= r150: %d; per window pkg2 %d / v20holdn %d" % (
    sum(1 for g in games if g["cover"]), sum(1 for g in games if g["cover"] and g["arm"] == "pkg2"),
    sum(1 for g in games if g["cover"] and g["arm"] == "holdn")))
