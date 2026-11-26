"""RING20 facts per server game (docs/selection-argument-9.md 16.2: firing, misfire, the 13' 3 hit facts against the same-seat dovre base game of the
v20 holdn window first, else the v19 window). Truth = server replay. Fires = DL lines chain.plan/ring of the plain upload folder (run10.py); plan
barrier tiles from the V3LOG lines of the diagnostic copy (ring_log). Reuses experiments/2026-11-25-arg9-material/m9.py b1_analyze unchanged.
Seat rule: the comparison base is used only when it has the same seat as the arm game (ore coordinates and sides differ with the seat, so a
different-seat base game is not comparable and is not measured; `seats_available` lists the seats).
  python3 -I experiments/2026-11-26-arg9b-material/ring10.py  -> ring10.json"""
import json, os, sys, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common10 as common
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg9-material"))
import m9, m_ring   # noqa: E402
from lib import cheb, at   # noqa: E402
import relay10   # noqa: E402  (Truth, reaction: the enemy's answer near a scene, facts only)


def base_facts(gb, seat, O):
    """facts of a base game around the arm game's ore O: the enemy came (builder within Chebyshev 2 or spike within 3 of O), our harvester life/loss on O."""
    en = "B" if seat == "A" else "A"
    life = m_ring.our_harvester_life(gb, O, seat)
    loss = next(((d, c) for (b, d, i, c) in life if d is not None), (None, None))
    came = None
    for r in range(0, gb.n):
        for i, s in at(gb, r).items():
            if s[4] == en and ((s[0] == "builder_bot" and cheb((s[1], s[2]), O) <= 2) or (s[0] == "spike" and cheb((s[1], s[2]), O) <= 3)):
                came = (r, s[0]); break
        if came:
            break
    return {"H_life": [list(x) for x in life], "H_loss_round": loss[0], "H_loss_cause": loss[1], "enemy_came": came, "rounds": gb.n}


def main():
    gs, _ = common.load10(); base = common.load_base()
    assert all(not g["holdout"] and g["map"] not in common.SEEN_FORBID for g in gs + base)
    byb = {(g["arm"], g["team"], g["map"]): g for g in base}
    out = []
    print("$ python3 -I experiments/2026-11-26-arg9b-material/ring10.py", flush=True)
    for g in sorted([g for g in gs if g["arm"] == "ring"], key=lambda g: (g["team"], g["map"])):
        gid = g["gid"]; seat = g["seat"]
        try:
            run = json.load(open(os.path.join(HERE, "runs", gid + ".json")))
            cfj = json.load(open(os.path.join(HERE, "cf", gid + ".json")))
            err = os.path.join(common.WORK10, gid, "diag.err")
            ga = m9.track(g["path"], seat)
            cands = [byb[("holdn", g["team"], g["map"])], byb[("base", g["team"], g["map"])]]
            same = next((b for b in cands if b["seat"] == seat), None)
            row = {"gid": gid, "team": g["team"], "map": g["map"], "seat": seat, "rounds": ga.n, "plain_div": run["plain_fidelity"]["first_divergence"], "diag_div": run["diag_fidelity"]["first_divergence"],
                   "r_div": cfj.get("r_div"), "r_div_raw": cfj.get("r_div_raw"), "r_div_kinds": cfj.get("r_div_kinds"), "r_div_slots": cfj.get("r_div_slots"),
                   "dl_ring": [d for d in run["dl"] if d[5] == "chain.plan" and d[6] == "ring"],
                   "seats_available": {b["arm"]: b["seat"] for b in cands}, "base_used": ({"arm": same["arm"], "gid": same["gid"], "seat": same["seat"]} if same else None)}
            bg = m9.track(same["path"], seat, with_acts=False) if same else None
            b1 = m9.b1_analyze(ga, seat, run, err, bg)
            row["b1"] = b1
            if b1.get("fires"):
                O = tuple(b1["fires"][0]["ore"])
                if same:
                    row["base_same_seat"] = base_facts(bg, seat, O)
            if b1.get("fires") and cfj.get("r_div") is not None:
                O = tuple(b1["fires"][0]["ore"])
                ring_t = {(O[0] + dx, O[1] + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (dx or dy)}
                T = relay10.Truth(g["path"], seat)
                cfp = os.path.join(common.WORK10, gid, "cf_base.replay26")
                C = relay10.Truth(cfp, seat) if os.path.isfile(cfp) else None
                lo = cfj["r_div"]
                row["reaction"] = {"scene": "ore %s, ring tiles = Chebyshev 1 around it; window after r_div" % (list(O),),
                                   "arm_40": relay10.reaction(T, O, ring_t, lo + 1, lo + 40), "arm_to_end": relay10.reaction(T, O, ring_t, lo + 1, T.last),
                                   "cf_40": relay10.reaction(C, O, ring_t, lo + 1, lo + 40) if C else None, "cf_to_end": relay10.reaction(C, O, ring_t, lo + 1, C.last) if C else None}
            out.append(row)
            f = b1.get("fires") or []
            print("ok %s %-12s %-8s fires=%d complete=%s base=%s" % (gid[:8] + gid[-2:], g["team"], g["map"], len(run["dl"] and row["dl_ring"]), [x["ring_complete_round"] for x in f], row["base_used"]["arm"] if row["base_used"] else None), flush=True)
        except Exception:
            print("EXIT 1", gid, traceback.format_exc()[-800:], flush=True)
    json.dump(out, open(os.path.join(HERE, "ring10.json"), "w"), indent=1, default=str)

if __name__ == "__main__":
    main()
