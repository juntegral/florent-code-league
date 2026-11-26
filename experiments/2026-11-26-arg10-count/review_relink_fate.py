"""Review of selection-argument-10 (independent reviewer, first round): what became of the base re-link path in base26.
The argument puts A2r (a detour for re-link plans) and K1 (end the re-link task on delivery) on the base re-link path, and
reports two different re-link rates it does not reconcile (cnt2 (b): 2/106 cut events reconnected within 40 turns;
RELAY20 counterfactual: 19/85). Here, for every distinct `ld reopen (x,y)` of the v20 holdn window (35 server games;
debug.log stderr of the build-stateslot reruns = the server games, c10.task_drops asserts it): H alive at the reopen
round (truth), then within 40 rounds: H reconnected (same harvester id reaches the core, graphfeat flow graph), H died,
or still cut; the first task_drop line for that ore after the reopen round (which path ended the re-link task); and the
first `plan ore=(x,y)` line of any builder within 40 rounds (did any worker plan the re-link, and how many conveyors).
  python3 -I experiments/2026-11-26-arg10-count/review_relink_fate.py > experiments/2026-11-26-arg10-count/review_relink_fate_log.txt"""
import collections, os, re, sys
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import c10  # noqa: E402
G = c10.G
RX = re.compile(r"^V3LOG r=(\d+) ")
RO = re.compile(r"ld reopen \((\d+),(\d+)\)")
RP = re.compile(r"plan ore=\((\d+),(\d+)\) mode=(\S+) jobs=\[(.*?)\]")


def work(g):
    tds = c10.task_drops(g["gid"])
    err = os.path.join(c10.SS, g["gid"], "tasklog.err")
    ev = {}
    plans = collections.defaultdict(list)
    for ln in open(err, errors="replace"):
        m = RX.match(ln)
        if m:
            r = int(m.group(1))
            for x, y in RO.findall(ln):
                ev.setdefault((int(x), int(y), r), None)
            for x, y, mode, jobs in RP.findall(ln):
                plans[(int(x), int(y))].append((r, jobs.count("('c'")))
    seat = g["seat"]
    todo = sorted(ev, key=lambda k: k[2])
    st_at = {}
    rows = {k: dict(team=g["team"], map=g["map"], ore=(k[0], k[1]), r=k[2], hid=None, fate=None, fate_r=None) for k in todo}
    for st in G.iter_states(g["path"]):
        conn, _ = c10.connected_ids(st, seat)
        hv = c10.harvester_ids(st, seat)
        for k, x in rows.items():
            if x["fate"] is not None:
                continue
            if st.r == k[2]:
                b = st.bld.get(x["ore"])
                if b is None or b["kind"] != "harvester" or b["team"] != seat:
                    x["fate"] = "H_dead_at_reopen"
                elif b["id"] in conn:
                    x["fate"] = "connected_at_reopen"
                else:
                    x["hid"] = b["id"]
            elif st.r > k[2] and x["hid"] is not None:
                if x["hid"] in conn:
                    x["fate"] = "reconnected"; x["fate_r"] = st.r
                elif x["hid"] not in hv:
                    x["fate"] = "died"; x["fate_r"] = st.r
                elif st.r - k[2] >= 40:
                    x["fate"] = "still_cut"; x["fate_r"] = st.r
    for x in rows.values():
        if x["fate"] is None:
            x["fate"] = "game_end"
        nxt = [d for d in tds if int(d["x"]) == x["ore"][0] and int(d["y"]) == x["ore"][1] and x["r"] < int(d["r"]) <= x["r"] + 60]
        nxt.sort(key=lambda d: int(d["r"]))
        pl = [p for p in plans[x["ore"]] if x["r"] < p[0] <= x["r"] + 40]
        x["plan"] = (pl[0][0] - x["r"], pl[0][1]) if pl else None
        x["drop"] = (nxt[0]["why"], int(nxt[0]["r"]) - x["r"], nxt[0]["placed"], nxt[0]["left"]) if nxt else None
    return list(rows.values())


def main():
    gs = c10.holdn()
    with Pool(4) as pool:
        rows = [x for xs in pool.map(work, gs) for x in xs]
    print("cmd: python3 -I experiments/2026-11-26-arg10-count/review_relink_fate.py\n")
    print("distinct (game, ore, round) ld reopens: %d (games %d)" % (len(rows), len({(x["team"], x["map"]) for x in rows})))
    print("fate at +40 (truth):", dict(collections.Counter(x["fate"] for x in rows).most_common()))
    al = [x for x in rows if x["hid"] is not None]
    print("\nH alive and cut at the reopen round: %d" % len(al))
    print("  fate:", dict(collections.Counter(x["fate"] for x in al).most_common()))
    print("  rounds to reconnect:", sorted(x["fate_r"] - x["r"] for x in al if x["fate"] == "reconnected"))
    print("  rounds to death:", sorted(x["fate_r"] - x["r"] for x in al if x["fate"] == "died"))
    print("  first task_drop of that ore within 60 rounds (why):", dict(collections.Counter(
        (x["drop"][0] if x["drop"] else "none") for x in al).most_common()))
    print("  a plan of that ore (V3LOG plan, any builder) within 40 rounds: %d / %d; rounds to the first plan: %s; its conveyor jobs: %s" % (
        sum(1 for x in al if x["plan"]), len(al), sorted(x["plan"][0] for x in al if x["plan"]), sorted(x["plan"][1] for x in al if x["plan"])))
    print("  by fate x planned within 40:", dict(collections.Counter((x["fate"], x["plan"] is not None) for x in al).most_common()))
    print("  by fate x first task_drop why:")
    for f in ("reconnected", "died", "still_cut", "game_end"):
        print("    %s: %s" % (f, dict(collections.Counter((x["drop"][0] if x["drop"] else "none") for x in al if x["fate"] == f).most_common())))
    print("\n| opp | map | r | ore | fate | +rounds | first task_drop (why, +rounds, placed, left) | first plan (+rounds, conveyors) |\n|---|---|---|---|---|---|---|---|")
    for x in sorted(al, key=lambda x: (x["team"], x["map"], x["r"])):
        print("| %s | %s | %d | %d,%d | %s | %s | %s | %s |" % (x["team"], x["map"], x["r"], x["ore"][0], x["ore"][1], x["fate"],
              "-" if x["fate_r"] is None else x["fate_r"] - x["r"], x["drop"], x["plan"]))


if __name__ == "__main__":
    main()
