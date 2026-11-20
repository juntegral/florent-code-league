#!/usr/bin/env python3
"""Second pass over the same games as observe.py (same holdout filter, read only): WHAT damaged us and WHEN our
voltium income moved. Per game:
  dmg[cause][target][window]  damage points to our (bld = non-core building, bot, core) by cause (builder attack -2
        R-ATK-03/doc:1016, gunner -7 doc:1080, sentinel -18 doc:1090, spike -12 R-SPK-01; a clipped last hit is
        matched to the enemy fire/attack event of the same round on that tile), windows r<=50, <=100, <=200
  lost[cause][window]         our non-core buildings removed in a round in which that cause damaged them
  lostkind[window]            kinds of those buildings
  firstd["cause|target"]      first round of that damage
  volt  first round voltium_collected > 0, >= 60, >= 140 (stock gate values, bots/v4d/config.py:21), last rise round
  ti    last rise round of titanium_collected; value at the end
  ent_lost_near_core          our buildings removed by the enemy on the 8 entrance tiles (comms.entrance_tiles), by window
Usage: python3 -I damage.py --out damage.jsonl"""
import argparse
import json
import os
import sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import observe as O  # noqa: E402
decode = O.decode
WIN = (50, 100, 200)
BYD = {-2: "builder", -7: "gunner", -18: "sentinel", -12: "spike"}


def measure(job):
    path, us = job
    them = "B" if us == "A" else "A"
    D = decode.decode(path)
    cores = {c["team"]: tuple(c["pos"]) for c in D["header"]["cores"]}
    cx, cy = cores[us]
    entr = {(cx, cy - 1), (cx + 1, cy - 1), (cx + 2, cy), (cx + 2, cy + 1), (cx, cy + 2), (cx + 1, cy + 2), (cx - 1, cy), (cx - 1, cy + 1)}
    by_round = {}
    for e in D["events"]:
        by_round.setdefault(e[0], []).append(e)
    dmg, lost, lostkind, entr_lost = {}, {}, {}, {w: 0 for w in WIN}
    firstd = {}        # "cause|target" -> first round
    unknown = 0
    for r in sorted(by_round):
        evs = by_round[r]
        hit = {}       # id -> set of causes this round
        for e in evs:
            if e[1] != "damage" or e[3] != us:
                continue
            d, p = e[7], (e[5], e[6])
            cause = BYD.get(d)
            if cause is None:
                cs = set()
                for f in evs:
                    if f[1] == "attack" and f[3] == them and (f[6], f[7]) == p:
                        cs.add("builder")
                    if f[1] == "fire" and f[2] == them:
                        if f[3] in ("gunner", "sentinel") and (f[6], f[7]) == p:
                            cs.add(f[3])
                        if f[3] == "spike" and max(abs(f[4] - p[0]), abs(f[5] - p[1])) <= 1:
                            cs.add("spike")
                    if f[1] == "mine":
                        cs.add("mine")
                cause = sorted(cs)[0] if len(cs) == 1 else ("unknown" if not cs else "mixed")
                if cause in ("unknown", "mixed"):
                    unknown += 1
            tgt = "core" if e[4] == "core" else ("bot" if e[4] == "builder_bot" else "bld")
            for w in WIN:
                if r <= w:
                    dd = dmg.setdefault(cause, {}).setdefault(tgt, {})
                    dd[w] = dd.get(w, 0) - d
            firstd.setdefault(cause + "|" + tgt, r)
            hit.setdefault(e[2], set()).add(cause)
        for e in evs:
            if e[1] == "remove" and e[3] == us and e[4] not in ("builder_bot", "core") and e[2] in hit:
                c = sorted(hit[e[2]])[0]
                for w in WIN:
                    if r <= w:
                        lost.setdefault(c, {})
                        lost[c][w] = lost[c].get(w, 0) + 1
                        lostkind.setdefault(w, {})
                        lostkind[w][e[4]] = lostkind[w].get(e[4], 0) + 1
                        if (e[5], e[6]) in entr:
                            entr_lost[w] += 1
    rows = D["rounds"]
    vc = [x[us]["voltium_collected"] for x in rows]
    tc = [x[us]["titanium_collected"] for x in rows]

    def first_ge(s, v):
        return next((i for i, x in enumerate(s) if x >= v), None)

    def last_rise(s):
        return max((i for i in range(1, len(s)) if s[i] > s[i - 1]), default=None)
    return {"dmg": dmg, "lost": lost, "lostkind": lostkind, "entr_lost": entr_lost, "dmg_unmatched": unknown, "firstd": firstd,
            "volt": {"first": first_ge(vc, 1), "v60": first_ge(vc, 60), "v140": first_ge(vc, 140), "last_rise": last_rise(vc),
                     "end": vc[-1] if vc else 0},
            "ti": {"last_rise": last_rise(tc), "end": tc[-1] if tc else 0}}


def one(job):
    row, path, us = job
    try:
        row.update(measure((path, us)))
    except Exception as e:  # noqa: BLE001
        row["error"] = "%s: %s" % (type(e).__name__, str(e)[:200])
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    H = O.holdout.Holdout(O.ROOT)
    want = set(c["match_id"] for c in O.read_jsonl(os.path.join(O.ROOT, "ops", "challenges.jsonl"))
               if c.get("set") == "band" and c.get("match_id"))
    jobs, nskip = [], 0
    for r in O.read_jsonl(os.path.join(O.ROOT, "ops", "results.jsonl")):
        if r["match_id"] not in want or r.get("our_version") != 5:
            continue
        opp = r.get("opponent") or {}
        for g in r.get("games", []):
            row = {"match_id": r["match_id"], "game": g["n"], "map": g["map"], "opponent": opp.get("team_name"),
                   "seat": g["our_side"], "won": g.get("we_won")}
            path = os.path.join(O.SCRATCH, "%s_game_%s.replay26" % (r["match_id"], g["n"]))
            why = H.why(r["match_id"], g["map"], opp.get("team_id")) or (g.get("scored_map") and "sealed") \
                or O.refused(path, g["map"], opp.get("team_id"))
            if why or not os.path.isfile(path):
                nskip += 1
                continue
            jobs.append((row, path, g["our_side"]))
    with Pool(2) as pool, open(a.out, "w") as fh:
        n = 0
        for row in pool.imap(one, jobs):
            fh.write(json.dumps(row, sort_keys=True) + "\n")
            n += 1
    print("games decoded %d, skipped %d" % (n, nskip))


if __name__ == "__main__":
    main()
