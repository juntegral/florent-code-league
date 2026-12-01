"""v114 paired table (us terms): per target cell and opponent, base v75 vs the arm seed by seed (W/L, end round, core
death, enemy sentinel shots on my core, barriers laid and the first round), the flips L->W / W->L, and the non-target
identity check (the arms' games equal the base's: winner, rounds, Ti both sides).
  python3 -I cmp114.py RES.jsonl [ARM:map:seat ...]     (default HBB:hallands:B TJA:tjorn:A)"""
import collections
import json
import sys

R = collections.defaultdict(dict)
for line in open(sys.argv[1]):
    d = json.loads(line)
    if d.get("fail"):
        print("FAIL", d)
        continue
    R[(d["map"], d["seat"], d["opp"])][(d["us"], d["seed"])] = d
CELLS = [tuple(a.split(":")) for a in sys.argv[2:]] or [("HBB", "hallands", "B"), ("TJA", "tjorn", "A")]
tot_tb = tot_tle = 0
for arm, m, seat in CELLS:
    print("=== %s %s %s" % (arm, m, seat))
    for (mm, ss, opp), g in sorted(R.items()):
        if (mm, ss) != (m, seat):
            continue
        seeds = sorted({s for (u, s) in g if u == arm and ("v75", s) in g})
        if not seeds:
            continue
        lw = wl = 0
        cells = []
        fired = prevented = 0
        for s in seeds:
            b, a = g[("v75", s)], g[(arm, s)]
            lw += (not b["us_w"]) and a["us_w"]
            wl += b["us_w"] and not a["us_w"]
            cells.append("s%d %s%s r%d/%d sh%d/%d bar%d%s" % (
                s, "W" if b["us_w"] else "L", "W" if a["us_w"] else "L", b["turns"], a["turns"], b.get("core_shots", -1),
                a.get("core_shots", -1), len(a.get("barriers", [])),
                ("@r%d" % a["barriers"][0][0]) if a.get("barriers") else ""))
            fired += bool(a.get("barriers"))
            prevented += bool(a.get("barriers")) and a.get("core_shots", 0) < b.get("core_shots", 0)
        bw = sum(g[("v75", s)]["us_w"] for s in seeds)
        aw = sum(g[(arm, s)]["us_w"] for s in seeds)
        print("  %-22s base %d/%d arm %d/%d  L->W %d  W->L %d  fired %d  fewer core shots %d" % (
            opp, bw, len(seeds), aw, len(seeds), lw, wl, fired, prevented))
        print("     " + " | ".join(cells))
print("=== non-target identity (arm game == base game)")
for (m, seat, opp), g in sorted(R.items()):
    for arm, am, aseat in CELLS:
        if (m, seat) == (am, aseat):
            continue
        for (u, s), a in g.items():
            if u != arm or ("v75", s) not in g:
                continue
            b = g[("v75", s)]
            same = all(a[k] == b[k] for k in ("us_w", "turns", "us_ti", "op_ti", "cond"))
            print("  %s %s %s %s s%d: %s (%s r%d %s/%s)" % (arm, m, seat, opp, s, "same" if same else "DIFFERENT",
                                                         "W" if a["us_w"] else "L", a["turns"], a["us_ti"], a["op_ti"]))
for g in R.values():
    for d in g.values():
        tot_tb += d.get("tb", 0)
        tot_tle += d.get("tle", 0)
print("games %d, our Tracebacks %d, our TLE turns %d" % (sum(len(g) for g in R.values()), tot_tb, tot_tle))
