"""Review of selection-argument-10 (independent reviewer, first round): how often is the bot's `delivered` true while the
replay's truth says the harvester does not reach the core? K1 (task.end_deliver) and P1's new end `deliv` both end on
Builder.delivered (the builder's map, bots/v15/builder.py:647-657). docs/build-stateslot-2026-11-26.md section 3 measured
only the conn=0 side; the argument's own question 3 says the conn=1 side was not counted.
Every task_drop line with h=1 conn=1 (my map: a harvester of mine stands on O and its line reaches my core; conn is
delivered_on over connected_peek, the same walk as delivered) in the v20 holdn window (35 server games; the reruns equal
the server games, c10.task_drops asserts it), against the truth at the same round: is the harvester on O mine and in the
graphfeat set of harvesters that reach the core (c10.connected_ids)? Split by the path (why) and by whether the ore had a
base re-link reopen (`ld reopen`) in the 60 rounds before. The truth is also read at r+1 and r+4 (one output period,
R-HAR-02), so a same-round order effect is not counted as a mismatch.
  python3 -I experiments/2026-11-26-arg10-count/review_delivered_truth.py > experiments/2026-11-26-arg10-count/review_delivered_truth_log.txt"""
import collections, os, re, sys
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import c10  # noqa: E402
G = c10.G
RX = re.compile(r"^V3LOG r=(\d+) ")
RO = re.compile(r"ld reopen \((\d+),(\d+)\)")


def work(g):
    tds = [d for d in c10.task_drops(g["gid"]) if d["h"] == "1" and d["conn"] == "1"]
    reo = collections.defaultdict(list)
    for ln in open(os.path.join(c10.SS, g["gid"], "tasklog.err"), errors="replace"):
        m = RX.match(ln)
        if m:
            for x, y in RO.findall(ln):
                reo[(int(x), int(y))].append(int(m.group(1)))
    want = collections.defaultdict(list)
    for d in tds:
        for k in (0, 1, 4):      # the same round, the next round, one output period later (R-HAR-02)
            want[int(d["r"]) + k].append((k, d))
    seat = g["seat"]
    out = []
    for st in G.iter_states(g["path"]):
        if st.r not in want:
            continue
        conn, _ = c10.connected_ids(st, seat)
        for k, d in want[st.r]:
            O = (int(d["x"]), int(d["y"]))
            b = st.bld.get(O)
            mine = b is not None and b["kind"] == "harvester" and b["team"] == seat
            truth = "connected" if (mine and b["id"] in conn) else ("harvester_gone" if not mine else "cut")
            relink = any(st.r - 60 <= r0 < st.r for r0 in reo[O])
            out.append(dict(team=g["team"], map=g["map"], r=int(d["r"]), k=k, ore=O, why=d["why"], truth=truth, relink=relink))
    return out


def main():
    gs = c10.holdn()
    with Pool(4) as pool:
        allrows = [x for xs in pool.map(work, gs) for x in xs]
    later = {}
    for x in allrows:
        later[(x["team"], x["map"], x["r"], x["ore"], x["why"], x["k"])] = x["truth"]
    rows = [x for x in allrows if x["k"] == 0]
    print("cmd: python3 -I experiments/2026-11-26-arg10-count/review_delivered_truth.py\n")
    print("task_drop lines with h=1 conn=1 (bot map: delivering): %d" % len(rows))
    print("truth at that round:", dict(collections.Counter(x["truth"] for x in rows).most_common()))
    print("\n| path (why) | after a re-link reopen (60 rounds) | lines | truth connected | truth cut | harvester gone |\n|---|---|---|---|---|---|")
    keys = sorted({(x["why"], x["relink"]) for x in rows})
    for k in keys:
        xs = [x for x in rows if (x["why"], x["relink"]) == k]
        c = collections.Counter(x["truth"] for x in xs)
        print("| %s | %s | %d | %d | %d | %d |" % (k[0], k[1], len(xs), c["connected"], c["cut"], c["harvester_gone"]))
    bad = [x for x in rows if x["truth"] != "connected"]
    print("\nbot says delivering, truth not: %d lines, games %d, opponents %d" % (
        len(bad), len({(x["team"], x["map"]) for x in bad}), len({x["team"] for x in bad})))
    for x in sorted(bad, key=lambda x: (x["team"], x["map"], x["r"])):
        kk = lambda k: later.get((x["team"], x["map"], x["r"], x["ore"], x["why"], k))
        print("  %s %s r%d ore %s %s truth=%s (r+1 %s, r+4 %s) relink=%s" % (x["team"], x["map"], x["r"], x["ore"], x["why"],
              x["truth"], kk(1), kk(4), x["relink"]))
    still = [x for x in bad if later.get((x["team"], x["map"], x["r"], x["ore"], x["why"], 4)) != "connected"]
    print("of these, truth still not connected at r+4: %d (games %d, opponents %d)" % (
        len(still), len({(x["team"], x["map"]) for x in still}), len({x["team"] for x in still})))


if __name__ == "__main__":
    main()
