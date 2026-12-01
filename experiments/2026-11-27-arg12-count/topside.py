#!/usr/bin/env python3
"""arg12 count, part T (no decode; committed rows only): what an offensive spike meets in front of each of the four pinned top teams
that are in the top-10 rows (EMPEROR Tung, Pantheon, Cookie SE, Erebus; Torsko is not in those rows), and what the top raiders'
spikes did. Sources:
  experiments/2026-11-26-topteam-count/rows_a.jsonl.gz, rows_b.jsonl.gz (per side; OFF = spike with an enemy harvester / conveyor /
    splitter standing on its 8 neighbours at b-1, `contact_at_birth`, the README definition),
  experiments/2026-11-26-arg11-count/approach_rows.jsonl.gz (per defending side: enemy builder first within Chebyshev 2 of a live
    defender harvester at r0 <= 300, and what came first within 20 rounds: it spiked that harvester / it died (cause) / the harvester
    died otherwise / left; mines of the defender with their Chebyshev distance to its nearest harvester).
Groups: a = us vs a top-10 team (the attacker of a top side is us), b = top-10 vs top-10.
For a defender D the attacker is the other side of the same game. Counts only, no verdict.
Usage: python3 -I experiments/2026-11-27-arg12-count/topside.py > experiments/2026-11-27-arg12-count/topside_log.txt"""
import gzip
import json
import os
import statistics as st
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
FOUR = ("EMPEROR Tung", "Pantheon", "Cookie SE", "Erebus")


def load(p):
    with gzip.open(p, "rt") as f:
        return [json.loads(l) for l in f]


def med(xs):
    return st.median(xs) if xs else None


def pct(a, b):
    return "%d%% (%d/%d)" % (round(100.0 * a / b), a, b) if b else "- (0/0)"


def main():
    rows = load(os.path.join(EXP, "2026-11-26-topteam-count", "rows_a.jsonl.gz")) + \
        load(os.path.join(EXP, "2026-11-26-topteam-count", "rows_b.jsonl.gz"))
    side = {(r["match_id"], r["game"], r["side"]): r for r in rows}
    print("$ python3 -I experiments/2026-11-27-arg12-count/topside.py")
    print("side rows %d" % len(rows))
    # ---- 1. OFF spikes received by a defender D (the attacker = the other side), r <= 150 and all
    print("\n## 1. Offensive spikes placed AGAINST a defender (attacker = the other side of the game); not oresund")
    print("defender | group | games | attacker OFF/side <=150 | OFF spikes (all) | kills/OFF | first contact harvester | that harvester died | "
          "spike died | spike life (died-b) median | placer stood from own core median")
    groups = defaultdict(list)
    for r in rows:
        if r["map"] == "oresund":
            continue
        o = side.get((r["match_id"], r["game"], "B" if r["side"] == "A" else "A"))
        if o is None:
            continue
        dname = "US" if o["is_us"] else o["team_name"]
        if dname not in FOUR and dname != "US":
            continue
        groups[(dname, r["group"])].append(r)
    for k in sorted(groups):
        rs = groups[k]
        offs = [s for r in rs for s in r["spikes"] if s["contact_at_birth"]]
        n150 = st.mean([sum(1 for s in r["spikes"] if s["contact_at_birth"] and s["b"] <= 150) for r in rs])
        kill = st.mean([len(s["kills"]) for s in offs]) if offs else 0
        hfirst = [s for s in offs if s["contact"] and s["contact"][1] == "harvester"]
        hdied = sum(1 for s in hfirst if any(kk[0] == "harvester" for kk in s["kills"]))
        sdied = [s for s in offs if s["died"] is not None]
        life = [s["died"] - s["b"] for s in sdied]
        print("%-12s | %s | %d | %.2f | %d | %.2f | %s | %s | %s | %s | %s" % (
            k[0], k[1], len(rs), n150, len(offs), kill, pct(len(hfirst), len(offs)), pct(hdied, len(hfirst)),
            pct(len(sdied), len(offs)), med(life), med([s["d_own"] for s in offs if s["d_own"] is not None])))
    # ---- 2. approaches: an attacker builder first within Chebyshev 2 of a live harvester of the defender (r0 <= 150 / 300)
    print("\n## 2. Approaches to a defender's harvester (attacker builder first within Chebyshev 2, r0 <= R), outcome within 20 rounds")
    ap = load(os.path.join(EXP, "2026-11-26-arg11-count", "approach_rows.jsonl.gz"))
    agg = defaultdict(Counter)
    mines2 = defaultdict(list)
    for r in ap:
        if r["map"] == "oresund":
            continue
        dname = "US" if r["is_us"] else r.get("team_name") or side.get((r["match_id"], r["game"], r["side"]), {}).get("team_name")
        if dname not in FOUR and dname != "US":
            continue
        key = (dname, r["group"])
        mines2[key].append(sum(1 for m in r["mines"] if m["h_d"] is not None and m["h_d"] <= 2 and m["born"] <= 150))
        for a in r["approach"]:
            for R in (150, 300):
                if a["r0"] <= R:
                    agg[(key, R)][a["out"]] += 1
                    agg[(key, R)]["_n"] += 1
                    if a.get("mines_near_h"):
                        agg[(key, R)]["_minesnear"] += 1
    print("defender | group | R | approaches | spiked | attacker died: mine / spike / turret / other | harvester died otherwise | left | "
          "approach with >=1 defender mine near h")
    for (key, R) in sorted(agg):
        c = agg[(key, R)]
        n = c["_n"]
        print("%-12s | %s | %d | %d | %s | %s / %s / %s / %s | %s | %s | %s" % (
            key[0], key[1], R, n, pct(c["spiked"], n), pct(c["died:mine"], n), pct(c["died:spike"], n),
            pct(c["died:turret"], n), pct(c["died:other"] + c["died:self_removed"], n), pct(c["h_died"], n), pct(c["left"], n),
            pct(c["_minesnear"], n)))
    print("\n## 3. Defender mines born <= r150 within Chebyshev 2 of its nearest harvester, per side (mean / share of sides with >= 1)")
    for key in sorted(mines2):
        xs = mines2[key]
        print("%-12s | %s | sides %d | mean %.2f | >=1 %s" % (key[0], key[1], len(xs), st.mean(xs), pct(sum(1 for x in xs if x), len(xs))))
    # ---- 4. top raiders' builder use: per attacking top side vs us, distinct placers and whether two placers overlap in time
    print("\n## 4. Attacker placers (OFF spikes <= r150) per attacking side, not oresund: distinct placers, first OFF round, "
          "OFF spikes per placer, two placers placing within the same 20 rounds")
    for grp in ("a", "b"):
        for att in FOUR:
            rs = [r for r in rows if r["group"] == grp and not r["is_us"] and r["team_name"] == att and r["map"] != "oresund"]
            npl, firsts, per, conc, nside = [], [], [], 0, 0
            for r in rs:
                offs = sorted((s for s in r["spikes"] if s["contact_at_birth"] and s["b"] <= 150 and s["builder"]), key=lambda s: s["b"])
                if not offs:
                    npl.append(0)
                    continue
                nside += 1
                byb = defaultdict(list)
                for s in offs:
                    byb[s["builder"]].append(s["b"])
                npl.append(len(byb))
                firsts.append(offs[0]["b"])
                per += [len(v) for v in byb.values()]
                spans = [(min(v), max(v)) for v in byb.values()]
                if any(a != b and a[0] <= b[1] + 20 and b[0] <= a[1] + 20 for a in spans for b in spans):
                    conc += 1
            print("%s %-12s | sides %d | with OFF %d | placers/side mean %.2f | first OFF median %s | OFF per placer median %s | "
                  "sides with two placers overlapping %s" % (grp, att, len(rs), nside, st.mean(npl) if npl else 0, med(firsts), med(per),
                                                             pct(conc, nside)))


if __name__ == "__main__":
    main()
