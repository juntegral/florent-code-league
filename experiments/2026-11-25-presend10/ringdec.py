"""RING20 decidability (docs/selection-argument-9.md 16): per dovre game of the v20 holdn window and of the v19 ("base") window of
argument 9 (server replays, truth): seat, H1 (the first titanium harvester of ours; tile and birth from the arg9 h1_9.json), its loss
round and cause (m_ring.our_harvester_life, removal_cause), and the round the enemy came (a builder of theirs within Chebyshev 2 or a
spike within Chebyshev 3 of H1 from the harvester's birth: m9.b1_analyze's definition). Seat of the same opponent in the ring window
(v21: where RING fired 5/5 on dovre; the seat a new ring window would repeat is an assumption, not known). Upper bound of opponents
where a RING20 hit could be decided by a same-seat comparison with a baseline game: the baseline has the enemy coming and H1 lost to
the enemy (cause, not game end), at the seat the ring window had.
  python3 -I experiments/2026-11-25-presend10/ringdec.py > experiments/2026-11-25-presend10/ringdec.txt"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg9-material"))
import common9 as common
import m9, m_ring  # noqa: E402
from lib import cheb, at  # noqa: E402
gs, _ = common.load9()
h1 = {r["gid"]: r for r in json.load(open(os.path.join(HERE, "..", "2026-11-25-arg9-material", "h1_9.json")))}
dov = [g for g in gs if g["map"] == "dovre"]
assert not any(g["holdout"] for g in dov)
ring_seat = {g["team"]: g["seat"] for g in dov if g["arm"] == "ring"}
rows = []
for g in sorted(dov, key=lambda g: (g["arm"], g["team"])):
    if g["arm"] not in ("holdn", "base"):
        continue
    G = m9.track(g["path"], g["seat"], with_acts=False)
    H = h1[g["gid"]]["h1"]
    O = tuple(H["xy"]); en = "B" if g["seat"] == "A" else "A"
    life = m_ring.our_harvester_life(G, O, g["seat"])
    loss = next(((d, c) for (b, d, i, c) in life if d is not None), (None, None))
    came = None
    for r in range(max(H["birth"] - 1, 0), G.n):
        for i, s in at(G, r).items():
            if s[4] == en and ((s[0] == "builder_bot" and cheb((s[1], s[2]), O) <= 2) or (s[0] == "spike" and cheb((s[1], s[2]), O) <= 3)):
                came = (r, s[0]); break
        if came: break
    rows.append({"window": g["arm"], "team": g["team"], "seat": g["seat"], "H1": O, "born": H["birth"], "loss": loss[0], "cause": loss[1], "came": came, "rounds": G.n, "ring_window_seat": ring_seat.get(g["team"])})
print("$ python3 -I experiments/2026-11-25-presend10/ringdec.py")
print("%-6s %-13s seat H1        born loss cause                 enemy_came        rounds ring-window-seat" % ("window", "opponent"))
for r in rows:
    print("%-6s %-13s %-4s %-10s %-4s %-4s %-22s %-17s %-6s %s" % (r["window"], r["team"], r["seat"], r["H1"], r["born"], r["loss"], r["cause"], r["came"], r["rounds"], r["ring_window_seat"]))
def ok(r, same_seat_only):
    if r["came"] is None or r["loss"] is None or not (r["cause"] or "").startswith(("spike", "enemy", "attack")) and "spike" not in str(r["cause"]):
        return False
    return (not same_seat_only) or r["seat"] == r["ring_window_seat"]
for win in ("holdn", "base"):
    for same in (False, True):
        t = sorted({r["team"] for r in rows if r["window"] == win and ok(r, same)})
        print("upper bound, baseline window %s, %s: %d opponents %s" % (win, "same seat as the ring window" if same else "any seat", len(t), t))
t = sorted({r["team"] for r in rows if r["window"] == "holdn" and ok(r, True)} | {r["team"] for r in rows if r["window"] == "base" and ok(r, True)})
print("union of the two windows, same seat: %d opponents %s" % (len(t), t))
