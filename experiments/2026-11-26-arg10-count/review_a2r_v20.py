"""Review of selection-argument-10 (independent reviewer, first round): A2r's firing population in base26 itself.
cnt3c_altpath.py measured A2r's detour case only at the R3 holds of the RELAY20 window. A2r (chain.path="risk_relink") acts
on every plan with a harvester of mine standing on the ore, i.e. on every base re-link (dec_line.reopen_check -> R_REOPEN).
Here: every `ld reopen (x,y)` of the v20 holdn window (35 server games; debug.log stderr of the build-stateslot reruns,
which equal the server games: c10.task_drops asserts it), deduplicated by (game, ore, round). At that round, in the
server replay's truth: H alive, the shortest chain (c10.chain_len) and the shortest chain that keeps out of live enemy
spike reach (avoid = c10.spike_reach), within plan()'s limit (12 on the enemy's side, 40 else). Same classes as cnt3c.
Also the Voltium / titanium split of cnt2's K2 re-plan opportunities (cnt2_rows.json; graphfeat env "2" Ti, "4" Voltium)
and their round against r150 (the lever's round).
  python3 -I experiments/2026-11-26-arg10-count/review_a2r_v20.py > experiments/2026-11-26-arg10-count/review_a2r_v20_log.txt"""
import collections, json, os, re, sys
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import c10  # noqa: E402
G = c10.G
RX = re.compile(r"^V3LOG r=(\d+) ")
RO = re.compile(r"ld reopen \((\d+),(\d+)\)")


def work(g):
    err = os.path.join(c10.SS, g["gid"], "tasklog.err")
    c10.task_drops(g["gid"])          # asserts rerun = server game
    want = collections.defaultdict(set)
    raw = 0
    for ln in open(err, errors="replace"):
        m = RX.match(ln)
        if not m:
            continue
        r = int(m.group(1))
        for x, y in RO.findall(ln):
            raw += 1
            want[r].add((int(x), int(y)))
    seat = g["seat"]
    out = []
    for st in G.iter_states(g["path"]):
        if st.r not in want:
            continue
        av = c10.spike_reach(st, seat)
        for H in sorted(want[st.r]):
            b = st.bld.get(H)
            alive = b is not None and b["kind"] == "harvester" and b["team"] == seat
            du, de = c10.core_dist(st, seat, *H), c10.core_dist(st, c10.other(seat), *H)
            if du is None or de is None:
                continue
            lim = c10.LIM_FAR if du > de else c10.LIM_NEAR
            L0 = c10.chain_len(st, seat, H)
            La = c10.chain_len(st, seat, H, avoid=av)
            if not alive:
                cls = "H_dead"
            elif La is not None and La <= lim:
                cls = "detour" if (L0 is not None and La > L0) else "shortest_already_free"
            elif L0 is not None and L0 <= lim:
                cls = "only_through_threat"
            else:
                cls = "no_chain_within_lim"
            out.append(dict(team=g["team"], map=g["map"], r=st.r, H=H, cls=cls, L0=L0, La=La, lim=lim))
    return g["gid"], raw, out


def main():
    gs = c10.holdn()
    with Pool(4) as pool:
        res = pool.map(work, gs)
    print("cmd: python3 -I experiments/2026-11-26-arg10-count/review_a2r_v20.py\n")
    rows = [x for _, _, o in res for x in o]
    print("## A2r population in base26 (v20 holdn window, 35 games): every ld reopen, deduplicated by (game, ore, round)\n")
    print("ld reopen events (raw, as cnt2 (c)): %d; distinct (game, ore, round): %d" % (sum(r for _, r, _ in res), len(rows)))
    c = collections.Counter(x["cls"] for x in rows)
    print("classes:", dict(c.most_common()))
    det = [x for x in rows if x["cls"] == "detour"]
    print("detour case (shortest chain through spike reach, a threat-free chain within the limit exists): %d events, "
          "games %d, opponents %d; r<=150: %d events, games %d" % (
              len(det), len({(x["team"], x["map"]) for x in det}), len({x["team"] for x in det}),
              sum(1 for x in det if x["r"] <= 150), len({(x["team"], x["map"]) for x in det if x["r"] <= 150})))
    print("detour lengths (threat-free - shortest):", sorted(x["La"] - x["L0"] for x in det))
    print("by opponent:", dict(collections.Counter(x["team"] for x in det)))
    print("by map:", dict(collections.Counter(x["map"] for x in det)))
    # K2 split
    k = json.load(open(os.path.join(HERE, "cnt2_rows.json")))
    op = [dict(l, team=x["team"], map=x["map"]) for x in k for l in x["left"] if l.get("opp_round") is not None]
    lag = [l for l in op if l["opp_round"] > l["r"]]
    print("\n## K2 re-plan opportunities (cnt2_rows.json) by ore kind and round\n")
    print("| opp | map | why | drop r | opportunity r | env (graphfeat: 2 Ti, 4 Voltium) | chain | end |\n|---|---|---|---|---|---|---|---|")
    for l in sorted(op, key=lambda l: (l["team"], l["map"], l["r"])):
        print("| %s | %s | %s | %d | %d | %s | %d/%d | %s |" % (l["team"], l["map"], l["why"], l["r"], l["opp_round"], l.get("env"),
              l["opp_len"], l["opp_lim"], l["end"]))
    ti = [l for l in lag if l.get("env") == "2"]
    print("\nlagged opportunities (opportunity after the drop): %d (Voltium %d, titanium %d); titanium: games %d, opponents %d; "
          "titanium with the opportunity at r<=150: %d" % (
              len(lag), sum(1 for l in lag if l.get("env") == "4"), len(ti), len({(l["team"], l["map"]) for l in ti}),
              len({l["team"] for l in ti}), sum(1 for l in ti if l["opp_round"] <= 150)))
    print("Voltium plan_far finishes are R_BLOCKED, which put the ore in core volt_blocked (bots/v15/core_unit.py:404-407);"
          " R_REOPEN does not clear it (:413-422) and dec_claim.volt_allowed skips it (bots/v15/dec_claim.py:281), so a"
          " reopened Voltium plan_far ore is not given out until volt_retry (core_unit.py:747-763) clears the set.")


if __name__ == "__main__":
    main()
