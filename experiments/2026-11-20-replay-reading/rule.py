"""THE RULES of the replay-reading trial, in one place. Written before any of the 8 selected games was decoded
(selection.json existed; only non-selected reference games had been read). Nothing here was tuned on the 8 games;
changes made after seeing them are listed in docs/replay-reading-draft.md as "after the fact".

A. EXPECTATION AND FIRST DEPARTURE (step 2 -> "did my plan work?")
   Reference games of a map: our version-5 games of the set "band" on that map, allowed by tools/replay/holdout.py,
   NOT among the 8 selected, that we won by core_destroyed after reaching FIRE ("plan wins").
   Milestones of our plan (rr.milestones): v_conn (first round one of our voltium harvesters is connected to our
   core), stock60 (ammo // 2 + voltium >= 60 = strike.depart_volt), go, stock140 (= strike.fire_volt), place, fire,
   enemy_core_hit.
   Bound of a milestone = the 80th percentile (nearest rank: the ceil(0.8 n)-th smallest) of its round over the
   reference games. Events that a working plan should not show:
     volt_cut       a round after v_conn with no connected voltium harvester of ours, while stock140 is not yet reached
     core_hit_early our core below 500 HP before our FIRE
   An event counts as a departure only when at most 20 % of the reference games show it (otherwise plan wins live
   with it and it is listed as "not a departure by rule").
   FIRST DEPARTURE of a game = the smallest of
     (a) bound_k + 1 over the milestones k the game had not reached by bound_k   ("late": behind 80 % of plan wins)
     (b) the round of volt_cut, (c) the round of core_hit_early                    (when they count)
   A game with no departure "went to plan". Fewer than 5 reference games: the expectation is marked weak.

B. TURNING POINT (step 3 -> "from which round did I fall behind and never recover?")
   Four indicators, each ours minus theirs, each with a margin below which a difference is read as level
   (margins of tools/replay/judge.py JUDGED where one exists):
     rate   resources collected (titanium + voltium, harvested; passive income is not in it) over the trailing
            RATE_WINDOW = 20 rounds (r-20, r]                                   margin 10
     conn   harvesters connected to the core (graphfeat flow)                    margin 1
     value  base Ti cost of standing non-core entities (judge.BASE_COST)         margin 20
     core   core HP                                                              margin 10
   state_k(r) = -1 when D_k(r) <= -margin_k, +1 when D_k(r) >= +margin_k, else 0.   S(r) = sum_k state_k(r).
   behind(r) = S(r) < 0;  ahead(r) = S(r) > 0.
   TURNING ROUND of a loss = the first round of the last run of behind rounds that reaches the final round of the
   game; a run is not broken by fewer than GAP = 10 consecutive rounds that are not behind. For a win: the same with
   ahead. The same definition applied to one indicator alone gives T_rate, T_conn, T_value, T_core, and applied to
   the cumulative titanium collected (margin 10) gives T_ticum (the tiebreak quantity).
   THE RULE GIVES NO CLEAR ANSWER when
     none      the final round is not in such a run (we lost without being "behind" at the end, or won without ahead)
     opening   the turning round is <= RATE_WINDOW (the series has no "before")
     staged    the per-indicator turning rounds that exist differ by more than STAGED = 100 rounds (the fall came in
               stages; the composite names only the first stage that was never undone)
   For step 4 the window read is [T - 30, T].
"""
import math

RATE_WINDOW = 20
MARGIN = {"rate": 10, "conn": 1, "value": 20, "core": 10}
GAP = 10
STAGED = 100
PCT = 0.8
EVENT_MAX_SHARE = 0.2
MIN_REF = 5
LOOKBACK = 30


def pctl(xs, p=PCT):
    """Nearest-rank percentile; None values (never reached) sort last and can be the answer (returned as None)."""
    if not xs:
        return None
    ys = sorted(xs, key=lambda v: (v is None, v or 0))
    return ys[max(0, math.ceil(p * len(ys)) - 1)]


def diffs(s):
    """Per round: D_rate, D_conn, D_value, D_core, D_ticum (ours - theirs)."""
    rows = s["rows"]
    out = []
    for r, o in enumerate(rows):
        p = rows[r - RATE_WINDOW] if r >= RATE_WINDOW else None
        ru = o["us"]["res"] - (p["us"]["res"] if p else 0)
        rt = o["them"]["res"] - (p["them"]["res"] if p else 0)
        out.append({"rate": ru - rt, "conn": o["us"]["conn"] - o["them"]["conn"],
                    "value": o["us"]["value"] - o["them"]["value"], "core": o["us"]["core"] - o["them"]["core"],
                    "ticum": o["us"]["ti_coll"] - o["them"]["ti_coll"]})
    return out


def state(d, k, margin):
    return -1 if d[k] <= -margin else (1 if d[k] >= margin else 0)


def last_run_start(flags, gap=GAP):
    """First index of the last run of True that reaches the end; fewer than `gap` consecutive False do not break a
    run (also at the very end). None when the last `gap` rounds are all False, or nothing is True."""
    i = len(flags) - 1
    start = None
    while i >= 0:
        if flags[i]:
            start = i
            i -= 1
            continue
        j = i
        while j >= 0 and not flags[j]:
            j -= 1
        if i - j >= gap or j < 0:      # a long gap, or nothing before it
            break
        i = j
    return start


def turning(s):
    D = diffs(s)
    sign = 1 if s["won"] else -1          # a win: ahead for good; a loss: behind for good
    S = [sum(state(d, k, m) for k, m in MARGIN.items()) for d in D]
    comp = last_run_start([sign * v > 0 for v in S])
    per = {k: last_run_start([sign * state(d, k, m) > 0 for d in D]) for k, m in MARGIN.items()}
    per["ticum"] = last_run_start([sign * state(d, "ticum", 10) > 0 for d in D])
    flags = []
    if comp is None:
        flags.append("none")
    elif comp <= RATE_WINDOW:
        flags.append("opening")
    have = [v for k, v in per.items() if v is not None and k != "ticum"]
    if have and max(have) - min(have) > STAGED:
        flags.append("staged")
    return {"T": comp, "per": per, "flags": flags, "S": S, "D": D}


def departure(s, ms, exp):
    """exp: {"bounds": {milestone: round or None}, "events": {name: counts (bool)}}. Returns the list of departures
    (round, kind, text) sorted by round, and the events that happened but do not count."""
    rows = s["rows"]
    out, not_counted = [], []
    for k, b in exp["bounds"].items():
        if b is None:
            continue
        if ms.get(k) is None or ms[k] > b:
            if b + 1 <= s["turns"] - 1:
                out.append((b + 1, "late:" + k, "%s not reached by r%d (bound of plan wins); reached %s" % (
                    k, b, "never" if ms.get(k) is None else "r%d" % ms[k])))
    ev = events(s, ms)
    for name, r in ev.items():
        if r is None:
            continue
        if exp["events"].get(name):
            out.append((r, name, name))
        else:
            not_counted.append((r, name))
    out.sort()
    return out, not_counted


def events(s, ms):
    rows = s["rows"]
    vc = ms.get("v_conn")
    cut = None
    if vc is not None:
        for o in rows[vc + 1:]:
            if ms.get("stock140") is not None and o["r"] >= ms["stock140"]:
                break
            if o["us"]["conn_v"] == 0:
                cut = o["r"]
                break
    fire = ms.get("fire")
    hit = None
    for o in rows:
        if fire is not None and o["r"] >= fire:
            break
        if o["us"]["core"] < 500:
            hit = o["r"]
            break
    return {"volt_cut": cut, "core_hit_early": hit}
