#!/usr/bin/env python3
"""Scene check of v11 (docs/selection-argument-2.md section 7 "행동 장면" and the result counts of section 8, read on LOCAL
games: a mechanism check, not an evaluation). For every kept replay (rungames.py with RG_KEEP, field replay_path) and every
seat played by a v11 entry, the v10 comparison entry or bots/v4d/c_report.py (the baselines), from the replay only
(tools/replay/decode.py; store bits as in localplan.py) plus the report-line counters of the seat (rows' "c3c6": the sum of
the units' last stats).
  python3 -I scene.py ROWS.jsonl...        -> per entry blocks on stdout, scene.jsonl (one line per game and seat)

Per GO episode, the first only (store phase 0 -> 1):
  ready      first GO round with stock (ammo // 2 + voltium) >= 140 and arrived >= 1 (store squad word bits 16-18)
  cond       first GO round with arrived >= 1, stock >= 140 and titanium >= 420 (then the gate min(420, need_ti) is open
             whatever the scale): salvo.first4's PLACE behaviour wants PLACE within 2 rounds of it; none for 3 rounds while
             still in GO is an implementation error
  solo       PLACE with fewer squad builders arrived than in the squad (store bits at the PLACE round)
  sent_fire  our sentinels standing at FIRE: salvo.first4's scene (section 13); its refutation: in 2 of the first 4 solo
             PLACE games fewer than the full-arrival baseline's median 4
  ti_only    first GO round whose blocking reason is "ti<gate" (localplan.py: arrival done or, under salvo.first, anyone
             arrived; stock >= 140; titanium < min(420, need_ti)); then the rounds to PLACE or the end (salvo.reserve's
             result count: >= 10 is a "long" game)
  ready_len  rounds from ready to PLACE or the end (the joint result count of salvo.*: >= 10 is "long")
  need rise  need_ti (model: plan.py scale) at PLACE (or the end) less at ready; placed = our entities placed in between
  lost_pre   our sentinels removed between PLACE and FIRE (or the end)
  lock168    a run of >= 168 rounds with stock >= 140 (funded, section 13) and no PLACE, over which our line buildings
             (conveyor, harvester, splitter) did not grow: salvo.reserve's refutation (lock168_60: the same from stock 60)
  condm      as cond with the gate as the bot reads it, titanium >= min(420, need_ti) (need_ti: plan.py's scale model);
             place_lagm its lag (420 alone misses the games that place below 420 on a low scale)
Siege (P6): >= 4 enemy sentinels placed within 10 rounds at r^2 <= 32 of a tile of our core; our phase at the first of them.
spawn.safe: our builders that died without ever moving (no path entry) and had, at birth, a live enemy spike within
  Chebyshev 1 of the birth tile standing within r^2 36 of a core tile (core vision, doc:897): the scene wants 0.
gate.reserve2 / gate.reserve: at each departure (phase 0 -> 1) with cls != INTACT (head bits 27-28): the responder number
  carried in the head bits 29-31 of that round, and whether its bit is in the squad mask written that round.
Expansion (the main risk R4): from the first round with stock >= 60 to FIRE (or the end): our line buildings placed, and our
  harvesters standing at FIRE; titanium collected at FIRE and at the end."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
sys.path.insert(0, HERE)
import decode  # noqa: E402
import localplan  # noqa: E402

SEALED = {"sognefjord", "aland", "andoya", "gotland", "varanger"}
V10B = "experiments/2026-11-21-v11-local/v10_base_report.py"
V4D = "bots/v4d/c_report.py"
FIRSTS = ("bots/v11/c_report_first4.py",)     # the entries with salvo.first4: no "wait-arrival" reason (localplan.py)
LINE = ("conveyor", "harvester", "splitter")


def ours(ent):
    return ent.startswith("bots/v11/") or ent in (V10B, V4D)


def lock168(rows, phase, n, thr):
    lock = 0
    run0 = None
    for r in range(n + 1):
        ok = r < n and rows[r]["stock"] >= thr and phase[r] < 2
        if ok and run0 is None:
            run0 = r
        if not ok and run0 is not None:
            if r - run0 >= 168:
                l0 = sum(rows[run0]["kinds"].get(k, 0) for k in LINE)
                lm = max(sum(rows[q]["kinds"].get(k, 0) for k in LINE) for q in range(run0, r))
                if lm <= l0:
                    lock += 1
            run0 = None
    return lock


def analyze(row, us):
    path = row["replay_path"]
    ent = row["a"] if us == "A" else row["b"]
    them = "B" if us == "A" else "A"
    first = ent in FIRSTS
    D = decode.decode(path, with_entities=True)
    rows = localplan.plan_rows(path, us, first=first, D=D)
    st = localplan.plan.store(path, us)
    n = len(rows)
    core = next(c for c in D["header"]["cores"] if c["team"] == us)["pos"]
    fp = [(core[0] + a, core[1] + b) for a in (0, 1) for b in (0, 1)]

    def r2core(x, y):
        return min((x - a) ** 2 + (y - b) ** 2 for a, b in fp)

    out = {"map": row["map"], "seed": row["seed"], "seat": us, "ent": ent,
           "opp": row["b"] if us == "A" else row["a"], "won": (row["res"] or {}).get("winner") == us,
           "turns": (row["res"] or {}).get("turns"), "stats": (row.get("c3c6") or {}).get(us, {})}
    phase = [x["phase"] if x["phase"] is not None else 0 for x in rows]
    go = next((r for r in range(1, n) if phase[r] == 1 and phase[r - 1] == 0), None)
    out["go"] = go
    sent_rm = []
    our_sent = {}
    placed = []
    espk = {}           # enemy spike id -> (x, y, born, died)
    esent = []          # (round, x, y) enemy sentinels placed
    for ev in D["events"]:
        if ev[1] == "place":
            _, r, bid, t, k, x, y, h = ev[0], ev[0], ev[2], ev[3], ev[4], ev[5], ev[6], ev[7]
            if t == us:
                placed.append((r, k))
                if k == "sentinel":
                    our_sent[bid] = [r, None]
            elif k == "spike":
                espk[bid] = [x, y, r, None]
            elif k == "sentinel":
                esent.append((r, x, y))
        elif ev[1] == "remove":
            r, bid, t, k = ev[0], ev[2], ev[3], ev[4]
            if t == us and k == "sentinel" and bid in our_sent:
                our_sent[bid][1] = r
                sent_rm.append(r)
            if t == them and k == "spike" and bid in espk:
                espk[bid][3] = r
    if go is not None:
        pl = next((r for r in range(go, n) if phase[r] >= 2), None)
        fi = next((r for r in range(go, n) if phase[r] >= 3), None)
        end = pl if pl is not None else n - 1
        seg = range(go, end + 1)
        ready = next((r for r in seg if phase[r] == 1 and rows[r]["stock"] >= 140 and rows[r]["arrived"] >= 1), None)
        cond = next((r for r in seg if phase[r] == 1 and rows[r]["stock"] >= 140 and rows[r]["arrived"] >= 1
                     and rows[r]["ti"] >= 420), None)
        condm = next((r for r in seg if phase[r] == 1 and rows[r]["stock"] >= 140 and rows[r]["arrived"] >= 1
                      and rows[r]["ti"] >= min(420, rows[r]["need_ti"])), None)
        tio = next((r for r in seg if phase[r] == 1 and rows[r]["why"] == "ti<gate"), None)
        out.update({"place": pl, "fire": fi, "ready": ready, "cond": cond, "condm": condm, "ti_only": tio})
        for c, k in ((cond, "place_lag"), (condm, "place_lagm")):
            if c is not None:
                if pl is not None:
                    out[k] = pl - c
                elif n - 1 - c > 3:
                    out[k] = "none>3"
        if ready is not None:
            out["ready_len"] = end - ready
            out["need_rise"] = rows[end]["need_ti"] - rows[ready]["need_ti"]
            out["placed_wait"] = sum(1 for r, k in placed if ready <= r < end)
        if tio is not None:
            out["ti_only_len"] = end - tio
        if pl is not None:
            out["solo"] = rows[pl]["arrived"] < rows[pl]["squad"]
            fe = fi if fi is not None else n - 1
            out["lost_pre"] = sum(1 for r in sent_rm if pl <= r < fe)
            if fi is not None:
                out["sentinels_fire"] = sum(1 for b, (r0, r1) in our_sent.items() if r0 <= fi and (r1 is None or r1 > fi))
        # departures under pressure
    deps = []
    for r in range(1, n):
        if phase[r] == 1 and phase[r - 1] == 0 and st[r]:
            head = st[r][0]
            cls = (head >> 27) & 3
            if cls:
                num = (head >> 29) & 7
                mask = st[r][11] & 127
                deps.append({"r": r, "cls": cls, "resp": num, "in_squad": num != 7 and bool((mask >> num) & 1)})
    out["deps_pressed"] = deps
    # lock168
    for thr, name in ((140, "lock168"), (60, "lock168_60")):
        out[name] = lock168(rows, phase, n, thr)
        if ok and run0 is None:
            run0 = r
    # siege
    near = sorted((r, x, y) for r, x, y in esent if r2core(x, y) <= 32)
    sg = None
    for i in range(len(near)):
        j = i
        while j + 1 < len(near) and near[j + 1][0] - near[i][0] <= 10:
            j += 1
        if j - i + 1 >= 4:
            sg = near[i][0]
            break
    out["siege"] = sg
    if sg is not None:
        out["siege_phase"] = phase[min(sg, n - 1)]
    # spawn deaths in spike reach
    sd = 0
    born_reach = 0
    for lf in D["lifetimes"]:
        if lf["team"] != us or lf["kind"] != "builder_bot" or lf["born"] < 1:
            continue
        b, x, y = lf["born"], lf["x"], lf["y"]
        sp = [s for s in espk.values() if s[2] <= b and (s[3] is None or s[3] > b) and abs(s[0] - x) <= 1
              and abs(s[1] - y) <= 1 and r2core(s[0], s[1]) <= 36]
        if sp:
            born_reach += 1
            if not lf.get("path") and lf["died"] is not None:
                sd += 1
    out["spawn_deaths"] = sd
    out["born_reach"] = born_reach
    # expansion before FIRE
    f60 = next((r for r in range(n) if rows[r]["stock"] >= 60), None)
    fe = out.get("fire") if out.get("fire") is not None else n - 1
    if f60 is not None:
        out["exp_line"] = sum(1 for r, k in placed if f60 <= r < fe and k in LINE)
        out["harv_fire"] = rows[fe]["kinds"].get("harvester", 0)
    out["ti_coll_fire"] = D["rounds"][fe][us]["titanium_collected"]
    for q in (100, 150, 200):
        if q < n:
            out["at%d" % q] = {"harv": rows[q]["kinds"].get("harvester", 0),
                               "line": sum(rows[q]["kinds"].get(k, 0) for k in LINE),
                               "ticoll": D["rounds"][q][us]["titanium_collected"], "phase": phase[q]}
    out["ti_coll_end"] = D["rounds"][-1][us]["titanium_collected"]
    return out


def med(v):
    v = sorted(x for x in v if x is not None)
    return None if not v else v[len(v) // 2]


def main():
    res = []
    seen = set()
    for f in sys.argv[1:]:
        for l in open(f):
            row = json.loads(l)
            if row["map"].split("/")[-1] in SEALED or not row.get("replay_path"):
                continue
            g = (row["a"], row["b"], row["map"], row["seed"])
            if g in seen:
                continue            # the v4d mirror is listed twice by --swap: the same game
            seen.add(g)
            for us, ent in (("A", row["a"]), ("B", row["b"])):
                if ours(ent):
                    res.append(analyze(row, us))
    with open(os.path.join(HERE, "scene.jsonl"), "w") as f:
        for o in res:
            f.write(json.dumps(o) + "\n")
    ents = []
    for o in res:
        if o["ent"] not in ents:
            ents.append(o["ent"])
    for e in ents:
        R = [o for o in res if o["ent"] == e]
        G = [o for o in R if o["go"] is not None]
        print("==== %s: %d seats (%d won), GO %d" % (e, len(R), sum(o["won"] for o in R), len(G)))
        # salvo.first4 PLACE behaviour
        C = [o for o in G if o.get("cond") is not None]
        lag = [o["place_lag"] for o in C if "place_lag" in o]
        print("  salvo.first4 PLACE behaviour (gate 420): cond met %d; PLACE lag <= 2: %d, > 2: %d (%s), no PLACE > 3 rounds: %d, unclear "
              "(game ended): %d" % (len(C), sum(1 for x in lag if x != "none>3" and x <= 2),
                                    sum(1 for x in lag if x != "none>3" and x > 2),
                                    ["%s %s s%d %s lag %d" % (o["map"], o["opp"].split("/")[-1], o["seed"], o["seat"], o["place_lag"])
                                     for o in C if "place_lag" in o and o["place_lag"] != "none>3" and o["place_lag"] > 2][:6],
                                    sum(1 for x in lag if x == "none>3"), len(C) - len(lag)))
        Cm = [o for o in G if o.get("condm") is not None]
        lagm = [o["place_lagm"] for o in Cm if "place_lagm" in o]
        print("  (gate as read, model need_ti) cond met %d; lag <= 2: %d, > 2: %d %s, no PLACE > 3 rounds: %d" % (
            len(Cm), sum(1 for x in lagm if x != "none>3" and x <= 2), sum(1 for x in lagm if x != "none>3" and x > 2),
            ["%s %s s%d %s lag %d" % (o["map"], o["opp"].split("/")[-1], o["seed"], o["seat"], o["place_lagm"])
             for o in Cm if "place_lagm" in o and o["place_lagm"] != "none>3" and o["place_lagm"] > 2][:8],
            sum(1 for x in lagm if x == "none>3")))
        P = [o for o in G if o.get("place") is not None]
        SO = [o for o in P if o.get("solo")]
        FU = [o for o in P if not o.get("solo")]
        print("  PLACE games %d (solo %d); sentinel lost between PLACE and FIRE in %d; sentinels at FIRE median: solo %s "
              "(first four solo with a FIRE: %s), full %s; first_place (stat) %d of places %d" % (
                  len(P), len(SO), sum(1 for o in P if o.get("lost_pre")),
                  med([o.get("sentinels_fire") for o in SO]),
                  [o.get("sentinels_fire") for o in SO if o.get("fire") is not None][:4],
                  med([o.get("sentinels_fire") for o in FU]), sum(o["stats"].get("first_place", 0) for o in R),
                  sum(o["stats"].get("places", 0) for o in R)))
        Rd = [o for o in G if o.get("ready") is not None]
        print("  ready games %d: ready->PLACE/end >= 10 in %d (first six: %d of %d); median %s; need rise median %s; placed "
              "while waiting median %s" % (len(Rd), sum(1 for o in Rd if o["ready_len"] >= 10),
                                           sum(1 for o in Rd[:6] if o["ready_len"] >= 10), len(Rd[:6]),
                                           med([o["ready_len"] for o in Rd]), med([o["need_rise"] for o in Rd]),
                                           med([o["placed_wait"] for o in Rd])))
        T = [o for o in G if o.get("ti_only") is not None]
        print("  titanium-only games %d: ->PLACE/end >= 10 in %d (first six: %d of %d); median %s" % (
            len(T), sum(1 for o in T if o["ti_only_len"] >= 10), sum(1 for o in T[:6] if o["ti_only_len"] >= 10),
            len(T[:6]), med([o["ti_only_len"] for o in T])))
        print("  lock168 games %d (from stock 60: %d); salvo.reserve held ore claims %d, allowed %d, held spawns %d (stats)" % (
            sum(1 for o in R if o["lock168"]), sum(1 for o in R if o["lock168_60"]),
            sum(o["stats"].get("rsv_ore_held", 0) for o in R),
            sum(o["stats"].get("rsv_ore_ok", 0) for o in R), sum(o["stats"].get("rsv_spawn_held", 0) for o in R)))
        S = [o for o in R if o["siege"] is not None]
        print("  siege games %d: our phase at the first siege sentinel %s (won %d)" % (
            len(S), ["%s %s %s ph%d" % (o["map"], o["opp"].split("/")[-1], o["seat"], o["siege_phase"]) for o in S],
            sum(o["won"] for o in S)))
        print("  spawn deaths in spike reach %d (games %d); born in reach %d; safe_held %d, safe_moved %d (stats)" % (
            sum(o["spawn_deaths"] for o in R), sum(1 for o in R if o["spawn_deaths"]), sum(o["born_reach"] for o in R),
            sum(o["stats"].get("safe_held", 0) for o in R), sum(o["stats"].get("safe_moved", 0) for o in R)))
        print("  home.replace (stats): games pinned %d, pin rounds %d, demand rounds %d, held by value %d, held other %d "
              "(longest %d), replace spawns %d, culled within 20 %d (games with >= 2: %d)" % (
                  sum(1 for o in R if o["stats"].get("pin_rounds")), sum(o["stats"].get("pin_rounds", 0) for o in R),
                  sum(o["stats"].get("rep_demand", 0) for o in R), sum(o["stats"].get("rep_held_value", 0) for o in R),
                  sum(o["stats"].get("rep_held_other", 0) for o in R),
                  max([o["stats"].get("rep_other_max", 0) for o in R] or [0]), sum(o["stats"].get("rep_spawns", 0) for o in R),
                  sum(o["stats"].get("rep_cull20", 0) for o in R), sum(1 for o in R if o["stats"].get("rep_cull20", 0) >= 2)))
        dp = [d for o in R for d in o["deps_pressed"]]
        print("  pressed departures %d (games %d): responder carried that round in the squad %d; r2_departs %d, r2_held %d, "
              "reserve_wait %d (stats)" % (len(dp), sum(1 for o in R if o["deps_pressed"]), sum(1 for d in dp if d["in_squad"]),
                                          sum(o["stats"].get("r2_departs", 0) for o in R),
                                          sum(o["stats"].get("r2_held", 0) for o in R),
                                          sum(o["stats"].get("reserve_wait", 0) for o in R)))
        rf = {}
        for o in R:
            for k, v in o["stats"].items():
                if k.startswith("ld_refuse_") or k.startswith("al_none_"):
                    rf[k] = rf.get(k, 0) + v
        print("  diagnosis 2 (stats): %s" % (sorted(rf.items(), key=lambda kv: -kv[1]) or "none"))
        W = [o for o in R if o["won"]]
        print("  expansion before FIRE in won games %d: line buildings placed median %s, harvesters at FIRE median %s, Ti "
              "collected at FIRE median %s, at end median %s" % (
                  len(W), med([o.get("exp_line") for o in W]), med([o.get("harv_fire") for o in W]),
                  med([o["ti_coll_fire"] for o in W]), med([o["ti_coll_end"] for o in W])))
        print()
    paired(res)


def paired(res):
    """The main risk R4 (section 9): the first candidate against the base in the same games (map, opponent, seat)."""
    key = {}
    for o in res:
        key[(o["ent"], o["map"], o["opp"], o["seat"], o["seed"])] = o
    for a, b in (("bots/v11/c_report.py", "bots/v11/c_report_base.py"),
                 ("bots/v11/c_report_first4.py", "bots/v11/c_report.py")):
        print("==== paired %s vs %s (same map, opponent, seat, seed)" % (a, b))
        for oppf in (V4D, None):
            P = [(o, key.get((b, o["map"], o["opp"], o["seat"], o["seed"]))) for o in res if o["ent"] == a
                 and (oppf is None or o["opp"] == oppf)]
            P = [(x, y) for x, y in P if y is not None]
            print("  opponent %s: games %d; won first %d, base %d; both won %d, first only %d, base only %d" % (
                oppf or "all", len(P), sum(x["won"] for x, y in P), sum(y["won"] for x, y in P),
                sum(1 for x, y in P if x["won"] and y["won"]), sum(1 for x, y in P if x["won"] and not y["won"]),
                sum(1 for x, y in P if y["won"] and not x["won"])))
            BW = [(x, y) for x, y in P if x["won"] and y["won"]]
            print("    both won: turns median first %s base %s; FIRE round median first %s base %s" % (
                med([x["turns"] for x, y in BW]), med([y["turns"] for x, y in BW]), med([x.get("fire") for x, y in BW]),
                med([y.get("fire") for x, y in BW])))
            for q in (100, 150, 200):
                Q = [(x["at%d" % q], y["at%d" % q]) for x, y in P if "at%d" % q in x and "at%d" % q in y]
                print("    r%d (games alive in both %d): harvesters median first %s base %s, first < base in %d, > in %d; "
                      "line buildings median %s / %s; Ti collected median %s / %s" % (
                          q, len(Q), med([u["harv"] for u, v in Q]), med([v["harv"] for u, v in Q]),
                          sum(1 for u, v in Q if u["harv"] < v["harv"]), sum(1 for u, v in Q if u["harv"] > v["harv"]),
                          med([u["line"] for u, v in Q]), med([v["line"] for u, v in Q]),
                          med([u["ticoll"] for u, v in Q]), med([v["ticoll"] for u, v in Q])))
            for x, y in P:
                if x["won"] != y["won"]:
                    print("    differs: %s %s seat %s: first %s (turns %s, place %s, fire %s), base %s (turns %s, place %s, fire %s)" % (
                        x["map"], x["opp"].split("/")[-1], x["seat"], "won" if x["won"] else "lost", x["turns"], x.get("place"),
                        x.get("fire"), "won" if y["won"] else "lost", y["turns"], y.get("place"), y.get("fire")))


if __name__ == "__main__":
    main()
