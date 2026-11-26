"""Count 3c (selection-argument-10 stage 2): at each R3 hold of the RELAY20 window, did the base re-link path have a chain
for H that keeps out of live enemy spike reach (c10.chain_len with avoid = c10.spike_reach, within plan()'s limit 12 on the
enemy's side / 40 else), in the server replay's truth at the hold round? And did the old bundle stand in spike reach?
Cross-tab with the hold's class (act during the hold, hold miss, other). This tests the rule "hold for R3 only when every
chain within the limit runs through the threat" before it is argued.
  python3 -I experiments/2026-11-26-arg10-count/cnt3c_altpath.py > experiments/2026-11-26-arg10-count/cnt3c_altpath_log.txt"""
import collections, json, os, sys
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import c10  # noqa: E402
G = c10.G
sys.path.insert(0, os.path.join(c10.ROOT, "experiments", "2026-11-26-arg9b-material"))
import common10  # noqa: E402


def work(a):
    g, holds = a
    assert g["map"] not in c10.FORBID and not g["holdout"]
    want = collections.defaultdict(list)
    for h in holds:
        want[h["r"]].append(h)
    out = []
    seat = g["seat"]
    for st in G.iter_states(g["path"]):
        if st.r not in want:
            continue
        av = c10.spike_reach(st, seat)
        for h in want[st.r]:
            H = tuple(h["h"])
            b = st.bld.get(H)
            alive = b is not None and b["kind"] == "harvester" and b["team"] == seat
            du, de = c10.core_dist(st, seat, *H), c10.core_dist(st, c10.other(seat), *H)
            lim = c10.LIM_FAR if du > de else c10.LIM_NEAR
            L0 = c10.chain_len(st, seat, H)
            La = c10.chain_len(st, seat, H, avoid=av)
            out.append(dict(h, alive=alive, lim=lim, L0=L0, La=La))
    return g["gid"], out


def main():
    d = json.load(open(os.path.join(c10.ROOT, "experiments", "2026-11-26-arg9b-material", "relay10.json")))
    gs, _ = common10.load10()
    by = {g["gid"]: g for g in gs if g["arm"] == "relay"}
    todo = [(by[x["gid"]], x["holds"]) for x in d if x["holds"]]
    with Pool(4) as pool:
        res = dict(pool.map(work, todo))
    rows = []
    for x in d:
        for h in res.get(x["gid"], []):
            H = tuple(h["h"])
            end = h["end_r"] if h["end_r"] is not None else h["r"] + 20
            acts = [a for a in x["acts"] if tuple(a["h"]) == H and h["r"] - 1 <= a["r0"] <= end]
            cls = "act_during_hold" if acts else ("hold_miss" if h.get("hold_miss_alive_cut") else "no_act_other")
            alt = "H_dead" if not h["alive"] else ("alt_free_within_lim" if h["La"] is not None and h["La"] <= h["lim"] else
                  ("only_through_threat" if h["L0"] is not None and h["L0"] <= h["lim"] else "no_chain_within_lim"))
            rows.append(dict(team=x["team"], map=x["map"], r=h["r"], cls=cls, alt=alt, L0=h["L0"], La=h["La"], lim=h["lim"]))
    print("cmd: python3 -I experiments/2026-11-26-arg10-count/cnt3c_altpath.py\n")
    print("holds: %d\n" % len(rows))
    print("| hold class | alt_free_within_lim | only_through_threat | no_chain_within_lim | H_dead |\n|---|---|---|---|---|")
    for cls in ("act_during_hold", "hold_miss", "no_act_other"):
        c = collections.Counter(r["alt"] for r in rows if r["cls"] == cls)
        print("| %s | %d | %d | %d | %d |" % (cls, c["alt_free_within_lim"], c["only_through_threat"], c["no_chain_within_lim"], c["H_dead"]))
    det = [r for r in rows if r["alt"] == "alt_free_within_lim" and r["L0"] is not None and r["La"] > r["L0"]]
    print("\nholds where the shortest chain runs through spike reach but a threat-free chain within the limit exists (A2's detour"
          " case): %d / %d; the shortest chain is already threat-free: %d" % (
              len(det), len(rows), sum(1 for r in rows if r["alt"] == "alt_free_within_lim" and r["La"] == r["L0"])))
    print("  detour case: games %d, opponents %d, by class %s; detour lengths (threat-free - shortest): %s" % (
        len({(r["team"], r["map"]) for r in det}), len({r["team"] for r in det}), dict(collections.Counter(r["cls"] for r in det)),
        sorted(r["La"] - r["L0"] for r in det)))
    print("\n| opp | map | r | class | base chain (truth) | threat-free chain | limit |\n|---|---|---|---|---|---|---|")
    for r in sorted(rows, key=lambda r: (r["cls"], r["team"], r["map"], r["r"])):
        if r["cls"] != "no_act_other":
            print("| %s | %s | %d | %s | %s | %s | %d |" % (r["team"], r["map"], r["r"], r["cls"], r["L0"], r["La"], r["lim"]))


if __name__ == "__main__":
    main()
