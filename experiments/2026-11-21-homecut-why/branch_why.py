#!/usr/bin/env python3
"""(c) Is answering the pressure winning the exchange? Branch real cut moments with the switches of bots/_judge that
fit the pressure type, against the REACTIVE puppet of the server opponent (tools/replay/branch.py mode react,
experiments/2026-11-20-judge3), window (R, R + 25] (tools/replay/judge.py H; the fidelity limit of the puppet,
judge3 report "한계"). Local games only (.venv/bin/fcode run ... --tle 10, inside judge.run_branch), two workers.

Moments (fixed rule, chosen from episodes.jsonl before any branch is run; select() below, written to moments.json):
  weak-four opponents, games we lost, not one of the 8 games of experiments/2026-11-20-replay-reading (4 of them were
  branched there); per (type, opponent) the first 2 qualifying episodes in game completion order, one per game:
    HIT1   builder hits that killed a line tile and cut harvesters, one attacker, our nearest builder could stand
           beside the tile before the kill (walk <= rounds to kill). Switch local_guard (stand beside a damaged
           tile of mine and heal it, bots/_judge/chainguard.py).
    HIT2   the same with 2+ attackers in one round (heal 4/round vs 2 x attackers: a tie at 2, R-HEAL-01, R-SCALE-03).
           local_guard.
    SPIKE  an enemy spike beside our line that killed a tile, our builder within 4 steps of a tile beside it.
           home_clear (a spike of mine beside it, bots/_judge/spikes.py), local_guard.
    BARRIER 4+ enemy barriers on our core ring. audit_noidle (attack enemy buildings on our entrance tiles,
           bots/_judge/v7.py), home_clear, local_guard.
    SENTINEL an enemy sentinel at home that killed a building of ours. local_guard.
  R = the episode's first round - 1 (the switch is on from the round the pressure starts).
Measures over (R, end], end = min(R + 25, game end), from each local replay:
  target    the target tile (HIT: the hit tile; SPIKE: the spike's tile; BARRIER: the ring; SENTINEL: its tile):
            HIT: our building on it at end (alive), the round it went; SPIKE / SENTINEL: the enemy turret alive at end;
            BARRIER: entrance tiles holding an enemy building at end.
  ours      heals (all / on the target or the spike's line neighbours), attacks (all / on the target), spikes placed,
            builders of ours lost; Ti at end.
  theirs    enemy builder attacks, enemy spikes placed within 2 of the target (the follow-up the puppet can replay).
  conn      connected harvesters at end and its minimum in the window; judge.window (ti_coll, wealth_end, ...).
  fidelity  the baseline must reproduce the server game through R + 25 (judge.run_branch "reproduced"); puppet
            failures + dropped actions / recorded actions in the window.
Usage: python3 -I experiments/2026-11-21-homecut-why/branch_why.py select      (moments.json)
       python3 -I experiments/2026-11-21-homecut-why/branch_why.py run         (branch_why.jsonl, printed lines)
       python3 -I experiments/2026-11-21-homecut-why/branch_why.py run2        (branch_why2.jsonl: the HIT moments with
           audit_noidle, which also heals an entrance conveyor worn down by an enemy builder and reports harvesters of mine
           that no longer reach the core for rebuilding, bots/_judge/config.py "audit"; added after run 1 was read)"""
import json
import multiprocessing as mp
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-20-replay-reading"))
sys.path.insert(0, HERE)
import rr  # noqa: E402
from exchange import cheb_block  # noqa: E402

sys.path.insert(0, os.path.join(rr.ROOT, "tools", "replay"))
import judge  # noqa: E402

G = rr.G
decode = rr.decode
WORK = os.path.join(rr.SCR, "homecut-why", "branch")
ALTS = {"HIT1": ["local_guard"], "HIT2": ["local_guard"], "SPIKE": ["home_clear", "local_guard"],
        "BARRIER": ["audit_noidle", "home_clear", "local_guard"], "SENTINEL": ["local_guard"]}


def qualifies(o):
    if o["opponent"] not in rr.WEAK4 or o["won"]:
        return None
    t = o["type"]
    if t == "HIT":
        if o["killed"] and o["loss"]["drop"] > 0 and o["walk"] is not None and o["time_avail"] is not None \
                and o["walk"] <= o["time_avail"] and o["first"] >= 2:
            return "HIT1" if o["max_per_round"] == 1 else "HIT2"
    elif t == "SPIKE":
        if o["lost"] and o["walk"] is not None and o["walk"] <= 4:
            return "SPIKE"
    elif t == "BARRIER":
        if o["n"] >= 4:
            return "BARRIER"
    elif t == "SENTINEL":
        if o["lost"]:
            return "SENTINEL"
    return None


def select():
    read8 = set(g["gid"] for g in rr.selection())
    order = {g["gid"]: k for k, g in enumerate(rr.band_games())}
    eps = [json.loads(l) for l in open(os.path.join(HERE, "episodes.jsonl"))]
    eps.sort(key=lambda o: (order[o["gid"]], o["first"]))
    took = {}
    used = set()
    out = []
    for o in eps:
        q = qualifies(o)
        if q is None or o["gid"] in read8 or (o["gid"], q) in used:
            continue
        key = (q, o["opponent"])
        if took.get(key, 0) >= 2:
            continue
        took[key] = took.get(key, 0) + 1
        used.add((o["gid"], q))
        out.append({"label": "%s-%s-%d" % (q, o["opponent"].split()[-1], took[key]), "type": q, "gid": o["gid"],
                    "opponent": o["opponent"], "map": o["map"], "R": o["first"] - 1, "first": o["first"],
                    "tile": o.get("tile"), "alts": ALTS[q]})
    json.dump(out, open(os.path.join(HERE, "moments.json"), "w"), indent=1)
    for m in out:
        print("%-24s %s %-22s %-10s R=%d tile=%s alts=%s" % (m["label"], m["gid"][:8], m["opponent"], m["map"], m["R"], m["tile"], m["alts"]))
    print("moments %d" % len(out))


def measure(path, g, m, R):
    us, them = g["us"], rr.other(g["us"])
    D = decode.decode(path)
    s = rr.series_path(path, g)
    end = min(R + judge.H, s["turns"] - 1)
    core = tuple(s["cores"][us])
    ent = [(core[0], core[1] - 1), (core[0] + 1, core[1] - 1), (core[0] + 2, core[1]), (core[0] + 2, core[1] + 1),
           (core[0], core[1] + 2), (core[0] + 1, core[1] + 2), (core[0] - 1, core[1]), (core[0] - 1, core[1] + 1)]
    t = tuple(m["tile"]) if m["tile"] else None
    st_end = None
    st_R = None
    for st in G.iter_states(path):
        if st.r == R:
            st_R = st
        if st.r == end:
            st_end = st
            break
    ev = [e for e in D["events"] if R < e[0] <= end]
    o = {"end": end}
    nb = set()
    if m["type"] == "SPIKE" and t:
        nb = set((t[0] + dx, t[1] + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy)
    if m["type"] in ("HIT1", "HIT2"):
        b0 = st_R.bld.get(t) if st_R else None
        kind = b0["kind"] if b0 else None
        b1 = st_end.bld.get(t) if st_end else None
        o["target_alive"] = bool(b1 and b1["team"] == us and b1["kind"] == kind)
        o["target_lost_r"] = next((e[0] for e in ev if e[1] == "remove" and e[3] == us and (e[5], e[6]) == t and e[4] == kind), None)
        o["heals_target"] = sum(1 for e in ev if e[1] == "heal" and e[3] == us and (e[6], e[7]) == t)
        o["enemy_hits_target"] = sum(1 for e in ev if e[1] == "attack" and e[3] == them and (e[6], e[7]) == t)
    elif m["type"] in ("SPIKE", "SENTINEL"):
        b1 = st_end.bld.get(t) if st_end else None
        o["turret_alive"] = bool(b1 and b1["team"] == them)
        o["heals_target"] = sum(1 for e in ev if e[1] == "heal" and e[3] == us and (e[6], e[7]) in nb)
        o["our_hits_turret"] = sum(1 for e in ev if e[1] == "attack" and e[3] == us and (e[6], e[7]) == t)
        o["our_losses_beside"] = sum(1 for e in ev if e[1] == "remove" and e[3] == us and e[4] != "builder_bot"
                                     and max(abs(e[5] - t[0]), abs(e[6] - t[1])) <= (1 if m["type"] == "SPIKE" else 5))
    else:
        o["entrance_enemy_end"] = sum(1 for q in ent if st_end and q in st_end.bld and st_end.bld[q]["team"] == them)
        o["our_hits_ring"] = sum(1 for e in ev if e[1] == "attack" and e[3] == us and cheb_block((e[6], e[7]), core) == 1)
        o["ring_barriers_removed"] = sum(1 for e in ev if e[1] == "remove" and e[3] == them and e[4] == "barrier"
                                         and cheb_block((e[5], e[6]), core) == 1)
    o["our_heals"] = sum(1 for e in ev if e[1] == "heal" and e[3] == us)
    o["our_attacks"] = sum(1 for e in ev if e[1] == "attack" and e[3] == us)
    o["our_spikes"] = sum(1 for e in ev if e[1] == "place" and e[3] == us and e[4] == "spike")
    o["our_builders_lost"] = sum(1 for e in ev if e[1] == "remove" and e[3] == us and e[4] == "builder_bot")
    o["enemy_attacks"] = sum(1 for e in ev if e[1] == "attack" and e[3] == them)
    o["enemy_spikes_near"] = sum(1 for e in ev if e[1] == "place" and e[3] == them and e[4] == "spike" and t
                                 and max(abs(e[5] - t[0]), abs(e[6] - t[1])) <= 2)
    rows = s["rows"][R + 1:end + 1]
    o["conn_end"] = s["rows"][end]["us"]["conn"]
    o["conn_min"] = min(x["us"]["conn"] for x in rows) if rows else None
    o["ti_end"] = s["rows"][end]["us"]["ti"]
    o["stock_end"] = s["rows"][end]["stock"]
    o["phase_end"] = s["rows"][end]["phase"]
    return o


def run(name="branch_why", types=None, alts=None):
    """types / alts: a second pass over some moment types with other switches (run2)."""
    os.makedirs(WORK, exist_ok=True)
    moms = json.load(open(os.path.join(HERE, "moments.json")))
    if types:
        moms = [dict(m, alts=alts) for m in moms if m["type"] in types]
    gis = {}
    out = []
    for m in moms:
        g = next(x for x in rr.band_games() if x["gid"] == m["gid"])
        rr.open_game(g)                                       # both holdout checks
        if m["gid"] not in gis:
            gis[m["gid"]] = judge.prepare(m["gid"], WORK, "react")
        gi = gis[m["gid"]]
        if "refused" in gi:
            print("%s refused: %s" % (m["label"], gi["refused"]))
            continue
        R = m["R"]
        base = judge.run_branch((gi, "none", R, WORK))
        with mp.Pool(2) as pool:
            res = [base] + pool.map(judge.run_branch, [(gi, a, R, WORK) for a in m["alts"]])
        print("=" * 100)
        print("%s %s %s %s R=%d tile=%s" % (m["label"], m["gid"][:8], m["opponent"], m["map"], R, m["tile"]))
        for b in res:
            if b.get("exit") != 0 or "m" not in b:
                print("  %-13s FAILED exit %s %s %s" % (b["alt"], b.get("exit"), b.get("error", ""), b.get("stderr", "")[-200:]))
                print("EXIT %s" % b.get("exit"))
                continue
            loc = os.path.join(WORK, g["gid"], "R%d" % R, b["alt"] + ".replay26")
            ms = measure(loc, g, m, R)
            pc = b.get("puppet") or {}
            fail = (sum(pc.get("fail", {}).values()) if isinstance(pc.get("fail"), dict) else pc.get("fail", 0)) + pc.get("dropped", 0)
            share = fail / float(pc["script"]) if pc.get("script") else None
            row = {"label": m["label"], "type": m["type"], "gid": m["gid"], "R": R, "alt": b["alt"], "judge": b["m"],
                   "reproduced": b.get("reproduced"), "first_divergence": b.get("first_divergence"),
                   "diverged_at": b.get("diverged_at"), "puppet_fail_share": share, **ms}
            out.append(row)
            fid = ("reproduced %s" % b.get("reproduced")) if b["alt"] == "none" else ("diverged r%s" % b.get("diverged_at"))
            keys = [k for k in ms if k not in ("end",)]
            print("  %-13s %-16s puppet %s | %s | wealth_end %s ti_coll %s" % (
                b["alt"], fid, "-" if share is None else "%.3f" % share, " ".join("%s=%s" % (k, ms[k]) for k in keys),
                b["m"].get("wealth_end"), b["m"].get("ti_coll")))
    with open(os.path.join(HERE, name + ".jsonl"), "w") as fh:
        for row in out:
            fh.write(json.dumps(row, sort_keys=True) + "\n")


if __name__ == "__main__":
    {"select": select, "run": run,
     "run2": lambda: run("branch_why2", ("HIT1", "HIT2"), ["audit_noidle"])}[sys.argv[1]]()
