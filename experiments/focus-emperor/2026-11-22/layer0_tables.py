#!/usr/bin/env python3
"""Tables over layer0_games.jsonl + layer0_pool.json (written by layer0.py). Counts and medians only.
F = EMPEROR Tung seat, O = its opponent. Cells "a/b" = median F / median O unless stated.
Version groups (by the feature file's version number, a grouping choice for reading, not a fact about their code):
  g1 392-429, g2 466-490, g3 493-508, g4 606-642 (the newest uploads on disk; 606 was the version in our dissect
  ticket 746d1c50, experiments/deep-reads/2026-11-22/wer-dissect/summary.md).
Opponent class: top8 = rank <= 8 on loop/ladder/20261122T114638Z-ladder.json (layer0.py), else rest; "us" = meowsaurus.
Usage: python3 -I experiments/focus-emperor/2026-11-22/layer0_tables.py > experiments/focus-emperor/2026-11-22/layer0_tables.txt"""
import collections
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
US = "meowsaurus"


def other(t):
    return "B" if t == "A" else "A"


def vgroup(v):
    if v <= 429:
        return "g1 392-429"
    if v <= 490:
        return "g2 466-490"
    if v <= 508:
        return "g3 493-508"
    return "g4 606-642"


def med(xs):
    xs = sorted(x for x in xs if x is not None)
    n = len(xs)
    if not n:
        return "-"
    v = xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2.0
    return "%g" % v


def share(xs):
    xs = [x for x in xs if x is not None]
    return "%d/%d" % (sum(1 for x in xs if x), len(xs))


def load():
    pool = {g["gid"]: g for g in json.load(open(os.path.join(HERE, "layer0_pool.json")))}
    rows = []
    for line in open(os.path.join(HERE, "layer0_games.jsonl")):
        x = json.loads(line)
        g = pool[x["gid"]]
        F = g["F"]
        O = other(F)
        x.update({"map": g["map"], "ver": g["F_version"], "vg": vgroup(g["F_version"]), "opp": g["O_name"],
                  "rank": g["O_rank"], "won": x["winner"] == F, "Fs": x["seats"][F], "Os": x["seats"][O],
                  "kind": g["kind"], "completed_at": g["completed_at"],
                  "oc": "us" if g["O_name"] == US else ("top8" if g["O_rank"] <= 8 else "rest")})
        rows.append(x)
    return pool, rows


def p(*a):
    print(*a)


def opening_cols(es):
    F = [e["Fs"] for e in es]
    return [
        ("b25", med([s["builders"]["25"] for s in F])), ("b50", med([s["builders"]["50"] for s in F])),
        ("b100", med([s["builders"]["100"] for s in F])), ("b250", med([s["builders"]["250"] for s in F])),
        ("bp1", med([s["builders_placed"].get("p1", 0) for s in F])),
        ("h_ti", med([s["first"].get("harvester_ti") for s in F])), ("h_vo", med([s["first"].get("harvester_volt") for s in F])),
        ("vo<ti", share([(s["first"].get("harvester_volt") or 9999) < (s["first"].get("harvester_ti") or 9999) for s in F])),
        ("spk", med([s["first"].get("spike") for s in F])), ("corner", med([s["corner"] for s in F])),
        ("corner4", share([s["corner"] >= 3 for s in F])),
        ("lad", share([s["launch20"][1] >= 1 for s in F])), ("sent", med([s["first"].get("sentinel") for s in F])),
        ("gun", med([s["first"].get("gunner") for s in F])), ("bar", med([s["first"].get("barrier") for s in F])),
        ("mine", med([s["first"].get("mine") for s in F])),
    ]


def econ_cols(es):
    def pr(f):
        return "%s/%s" % (med([f(e["Fs"]) for e in es]), med([f(e["Os"]) for e in es]))
    return [
        ("c50", pr(lambda s: s["conn"]["50"])), ("c100", pr(lambda s: s["conn"]["100"])),
        ("c250", pr(lambda s: s["conn"]["250"])), ("c500", pr(lambda s: s["conn"]["500"])),
        ("tc100", pr(lambda s: s["tc"]["100"])), ("tc250", pr(lambda s: s["tc"]["250"])), ("tc500", pr(lambda s: s["tc"]["500"])),
        ("ti100", pr(lambda s: s["ti"]["100"])), ("ti250", pr(lambda s: s["ti"]["250"])), ("ti500", pr(lambda s: s["ti"]["500"])),
        ("vo250", pr(lambda s: s["volt"]["250"])), ("hb", pr(lambda s: s["harv_built"])),
    ]


def contact_cols(es):
    F = [e["Fs"] for e in es]
    O = [e["Os"] for e in es]
    return [
        ("F->O d8", med([s["reach"]["8"] for s in F])), ("F->O d4", med([s["reach"]["4"] for s in F])),
        ("O->F d4", med([s["reach"]["4"] for s in O])), ("F hurt", med([s["hurt"] for s in F])),
        ("O hurt", med([s["hurt"] for s in O])), ("F cut1", med([s["cut1"] for s in F])), ("O cut1", med([s["cut1"] for s in O])),
        ("F drop", share([s["drop"] is not None for s in F])), ("F rec", med([s["recover"] for s in F if s["drop"]])),
        ("F rec none", share([s["recover"] is None for s in F if s["drop"]])),
        ("F lostbots p1", med([s["lost_bots"].get("p1", 0) for s in F])), ("O lostbots p1", med([s["lost_bots"].get("p1", 0) for s in O])),
    ]


def end_cols(es):
    F = [e["Fs"] for e in es]
    wc = collections.Counter((e["win_condition"], e["won"]) for e in es)
    cd_w = [e["rounds"] for e in es if e["won"] and e["win_condition"] == "core_destroyed"]
    return [
        ("W", "%d/%d" % (sum(e["won"] for e in es), len(es))),
        ("Wcore", wc[("core_destroyed", True)]), ("Wti", wc[("titanium_collected", True)]),
        ("Lcore", wc[("core_destroyed", False)]), ("Lti", wc[("titanium_collected", False)]),
        ("Wcore rnd", med(cd_w)), ("strike", share([s["strike_place"] is not None for s in F])),
        ("strike rnd", med([s["strike_place"] for s in F])), ("strike ti", med([s["strike_ti"] for s in F])),
        ("strike ammo", med([s["strike_ammo"] for s in F])), ("sent_near", med([s["sent_near"] for s in F])),
        ("ammo_max", med([s["ammo_max"] for s in F])), ("ti_end", med([s["ti_end"] for s in F])),
        ("late_harv", med([s["late_harv"] for s in F])),
    ]


def spend_cols(es, ph):
    cats = ("eco", "builder", "spike", "turret", "mine", "barrier", "action")
    out = []
    for c in cats:
        out.append((c, "%s/%s" % (med([e["Fs"]["spend"][ph][c] for e in es]), med([e["Os"]["spend"][ph][c] for e in es]))))
    return out


def table(title, groups, colf, note=""):
    p("== " + title)
    if note:
        p("   " + note)
    first = True
    for lab, es in groups:
        if not es:
            continue
        cols = colf(es)
        if first:
            p("%-30s %4s | " % ("group", "n") + " ".join("%-11s" % c for c, _ in cols))
            first = False
        p("%-30s %4d | " % (lab, len(es)) + " ".join("%-11s" % v for _, v in cols))
    p()


def main():
    pool, rows = load()
    p("command: python3 -I experiments/focus-emperor/2026-11-22/layer0_tables.py")
    allg = list(pool.values())
    p("pool: %d focus games; refused %d (never decoded; counted from feature-file top level only)" % (
        len(allg), sum(1 for g in allg if g["refused"])))
    ref = [g for g in allg if g["refused"]]
    wc = collections.Counter((g["map"], g["winner"] == g["F"], g["win_condition"]) for g in ref)
    for (m, w, c), n in sorted(wc.items()):
        p("  refused %-9s %-4s %-20s %d" % (m, "W" if w else "L", c, n))
    p("decoded: %d; result checks failed: %d" % (len(rows), sum(1 for r in rows if not all(r["check"]))))
    p()
    vgs = sorted(set(r["vg"] for r in rows))
    late_vers = sorted(set(r["ver"] for r in rows if r["ver"] >= 606))
    byvg = [(v, [r for r in rows if r["vg"] == v]) for v in vgs]
    bylate = [("v%d" % v, [r for r in rows if r["ver"] == v]) for v in late_vers]
    maps = sorted(set(r["map"] for r in rows))

    # games per version group x opponent class / map
    p("== games per version group: opponent class (top8 / rest / us), maps")
    for v, es in byvg:
        oc = collections.Counter(e["oc"] for e in es)
        mc = collections.Counter(e["map"] for e in es)
        p("%-12s n=%3d  top8 %3d rest %3d us %3d | %s" % (v, len(es), oc["top8"], oc["rest"], oc["us"],
                                                          " ".join("%s %d" % (m, mc[m]) for m in maps)))
    p("late versions: " + ", ".join("v%d n=%d first %s last %s" % (
        v, len([r for r in rows if r["ver"] == v]),
        min(r["completed_at"] for r in rows if r["ver"] == v)[:16], max(r["completed_at"] for r in rows if r["ver"] == v)[:16])
        for v in late_vers))
    p()

    for title, colf, note in (
            ("END by version group", end_cols, "W = wins/games; Wcore/Wti/Lcore/Lti = win/loss by core destroyed / titanium; "
                                               "strike = F placed a sentinel within d<=4 of O core; ti/ammo = F stock then"),
            ("OPENING by version group (F only, medians; share = games where true / games)", opening_cols,
             "b25..b250 builders alive; bp1 builders placed r1-100; h_ti/h_vo first ti/volt harvester round; vo<ti = "
             "volt harvester before ti; spk first spike; corner = own-block corner spikes r<=20; corner4 = >=3 corners; "
             "lad = >=1 launcher built r<=20 and removed undamaged within 3 rounds"),
            ("ECONOMY by version group (F/O medians)", econ_cols,
             "c = connected harvesters, tc = titanium collected, ti = titanium stored, vo250 = voltium collected r250, "
             "hb = harvesters built in the game"),
            ("CONTACT by version group", contact_cols,
             "reach = first round a builder within d of the other core block; hurt = first damage to a non-bot entity; "
             "cut1 = first line building lost to damage; drop = conn below its 20-round max at r<=300; rec = rounds back")):
        table(title, byvg, colf, note)
        table(title + " - newest versions one by one", bylate, colf)

    for ph in ("p1", "p2", "p3", "p4"):
        table("SPEND %s (modelled Ti, F/O medians) by version group" % ph, byvg, lambda es, ph=ph: spend_cols(es, ph))

    # posture by map, newest versions (g4) and the version before (g3)
    for vg in ("g3 493-508", "g4 606-642"):
        sub = [r for r in rows if r["vg"] == vg]
        bymap = [(m, [r for r in sub if r["map"] == m]) for m in maps]
        for title, colf in (("END", end_cols), ("OPENING", opening_cols), ("ECONOMY", econ_cols), ("CONTACT", contact_cols)):
            table("%s by map, %s" % (title, vg), bymap, colf)
        for ph in ("p1", "p2"):
            table("SPEND %s by map, %s" % (ph, vg), bymap, lambda es, ph=ph: spend_cols(es, ph))

    # posture by opponent class, g4 and g3
    for vg in ("g3 493-508", "g4 606-642"):
        sub = [r for r in rows if r["vg"] == vg]
        byoc = [(c, [r for r in sub if r["oc"] == c]) for c in ("top8", "rest", "us")]
        for title, colf in (("END", end_cols), ("OPENING", opening_cols), ("ECONOMY", econ_cols), ("CONTACT", contact_cols)):
            table("%s by opponent class, %s" % (title, vg), byoc, colf)

    # first harvesters: ore type and rank
    p("== FIRST THREE HARVESTERS, by version group: share of games where the first harvester is titanium, its d_own "
      "and rank (0 = nearest ore of that type), and the second/third")
    for v, es in byvg:
        f1 = [e["Fs"]["first3"][0] for e in es if e["Fs"]["first3"]]
        p("%-12s n=%3d first: ti %s, d_own med %s, rank0 %s, d_own<d_enemy %s | 2nd ti %s | 3rd ti %s" % (
            v, len(es), share([h[1] == "ti" for h in f1]), med([h[2] for h in f1]), share([h[4] == 0 for h in f1]),
            share([h[2] < h[3] for h in f1]),
            share([e["Fs"]["first3"][1][1] == "ti" for e in es if len(e["Fs"]["first3"]) > 1]),
            share([e["Fs"]["first3"][2][1] == "ti" for e in es if len(e["Fs"]["first3"]) > 2])))
    p()
    p("== FIRST HARVESTER by map, g4: ore, d_own, rank, round (each game)")
    for m in maps:
        es = [r for r in rows if r["vg"] == "g4 606-642" and r["map"] == m]
        if es:
            p("%-9s " % m + "; ".join("%s%s d%s r%s @%s" % ("W" if e["won"] else "L", e["Fs"]["first3"][0][1],
                                                         e["Fs"]["first3"][0][2], e["Fs"]["first3"][0][4],
                                                         e["Fs"]["first3"][0][0]) for e in es if e["Fs"]["first3"]))
    p()

    # opening signature per game, g4: does it vary within a map (by opponent) or only across maps?
    p("== OPENING SIGNATURE per game, g4 (newest): map | opp(rank) | W/L cond rnd | b50 | corner | ladder | first spike "
      "| first sentinel | first gunner | h_ti | h_vo | c100 | c250 | tc250 | strike rnd | O->F d4 | F cut1")
    sub = sorted([r for r in rows if r["vg"] == "g4 606-642"], key=lambda r: (r["map"], r["ver"], r["completed_at"]))
    for e in sub:
        s = e["Fs"]
        p("%-9s v%d %-26s %s %-18s %4s b50=%s corner=%d lad=%d/%d spk=%s sent=%s gun=%s hti=%s hvo=%s c100=%s c250=%s "
          "tc250=%s strike=%s O->F4=%s cut1=%s" % (
              e["map"], e["ver"], "%s(%d)" % (e["opp"][:20], e["rank"]), "W" if e["won"] else "L",
              e["win_condition"], e["rounds"], s["builders"]["50"], s["corner"], s["launch20"][1], s["launch20"][0],
              s["first"].get("spike"), s["first"].get("sentinel"), s["first"].get("gunner"), s["first"].get("harvester_ti"),
              s["first"].get("harvester_volt"), s["conn"]["100"], s["conn"]["250"], s["tc"]["250"], s["strike_place"],
              e["Os"]["reach"]["4"], s["cut1"]))
    p()
    p("== map facts (from the decoded headers): size, core distance (Chebyshev, top-left tiles), ores ti/volt, F's "
      "nearest ti ore distances, nearest volt ore distances (one game per map)")
    seen = set()
    for e in rows:
        if e["map"] in seen:
            continue
        seen.add(e["map"])
        F = "A" if e["Fs"] is e["seats"]["A"] else "B"
        p("%-9s size %s core_dist %s ores %s near_ti(F) %s near_volt(F) %s" % (
            e["map"], e["size"], e["core_dist"], e["ores"], e["near_ti"][F], e["near_volt"][F]))
    p()

    # losses: every loss of g3+g4 listed
    p("== LOSSES of g3 and g4, every game: map | ver | opp(rank) | cond rnd | F c100/c250 vs O | F tc250 vs O | "
      "F cut1 | O->F d4 | O strike")
    for e in sorted([r for r in rows if r["vg"] in ("g3 493-508", "g4 606-642") and not r["won"]],
                    key=lambda r: (r["ver"], r["map"])):
        s, o = e["Fs"], e["Os"]
        p("%-9s v%d %-26s %-18s %4s c100 %s/%s c250 %s/%s tc250 %s/%s cut1 %s O->F4 %s Ostrike %s" % (
            e["map"], e["ver"], "%s(%d)" % (e["opp"][:20], e["rank"]), e["win_condition"], e["rounds"],
            s["conn"]["100"], o["conn"]["100"], s["conn"]["250"], o["conn"]["250"], s["tc"]["250"], o["tc"]["250"],
            s["cut1"], o["reach"]["4"], o["strike_place"]))
    p()


if __name__ == "__main__":
    main()
