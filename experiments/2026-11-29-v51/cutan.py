"""v51 build: why cut lines are not laid again or are cut again (replay reading, the bot's side named on the command line).
Usage: python3 -I experiments/2026-11-29-v51/cutan.py BOT DIR [DIR...]   (DIR holds <A>-<B>-<map>.replay)
Per game, for BOT's side, every round r1..r400: the set of connected titanium harvesters (graphfeat.flow_features, the
study's definition). A cut = a harvester tile connected at r-1 and not at r. For each cut:
  cause     what removed the lost tile(s) of its old delivering path: "spike" (an enemy spike within Chebyshev 1 of a lost
            tile at r-1), "harv" (the harvester itself is gone), "bot" (an enemy builder orthogonally next to a lost tile),
            "turret" (a lost tile in enemy sentinel/gunner reach), "?" otherwise.
  entry     the core entry tile of its old chain; d = Chebyshev distance of the lost tile from my core.
  back      first round it is connected again (same harvester tile, or any harvester on the same ore tile) or None;
            spike_alive = the cutting spike still stands at back (or at r400 when never back);
  recut     cut again later (count), same entry tile again (count of re-cuts whose entry equals the first's);
  free      my builders within Chebyshev 6 of my core at the cut round, and all my builders.
Summary: cuts, back share, median rounds back, re-cut share, cause shares, spike still standing among never-back."""
import collections, glob, os, re, statistics, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import graphfeat as G  # noqa: E402
BAN = {"sognefjord", "aland", "andoya", "gotland", "varanger", "lofoten", "samso", "inari"}
RMAX = 400


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def path_of(st, team, h):
    """Delivering path tiles from harvester h to the core (BFS over the flow graph), and the entry tile."""
    g = G.flow_graph(st, team)
    prev = {h: None}
    dq = collections.deque([h])
    end = None
    while dq:
        u = dq.popleft()
        for q in g["edges"].get(u, ()):
            if q == G.CORE:
                end = u
                dq.clear()
                break
            if q not in prev:
                prev[q] = u
                dq.append(q)
    if end is None:
        return [], None
    p, u = [], end
    while u is not None:
        p.append(u)
        u = prev[u]
    return p, end


def game(rp, bot):
    a, b, m = os.path.basename(rp)[:-7].split("-")[:3]
    assert m not in BAN
    if bot not in (a, b):
        return []
    me = "A" if a == bot else "B"
    op = G.other(me)
    prevst, prevconn, paths = None, set(), {}
    cuts = []
    open_cuts = {}
    for st in G.iter_states(rp):
        if st.r > RMAX:
            break
        _, conn = G.flow_features(st, me)
        conn = {p for p in conn if st.env(*p) == G.ORE_TI}
        # spike deaths of open cuts
        for c in open_cuts.values():
            if c["spike"] and c.get("sdead") is None and not (st.bld.get(c["spike"], {}).get("kind") == "spike"):
                c["sdead"] = st.r
        # recoveries
        for h in list(open_cuts):
            if h in conn:
                c = open_cuts.pop(h)
                c["back"] = st.r
                c["spike_alive_back"] = c["spike"] is not None and st.bld.get(c["spike"], {}).get("kind") == "spike" and \
                    st.bld[c["spike"]]["team"] == op
        if prevst is not None:
            for h in prevconn - conn:
                path, entry = paths.get(h, ([], None))
                lost = [t for t in path if t not in st.bld or st.bld[t]["team"] != me or
                        st.bld[t]["kind"] != prevst.bld[t]["kind"]]
                cause, spike = "?", None
                core = prevst.core[me]
                cc = (core["x"], core["y"]) if core else (0, 0)
                if h not in st.bld or st.bld[h]["kind"] != "harvester":
                    cause = "harv"
                for t in lost or ([h] if cause == "harv" else []):
                    for e in prevst.ents:
                        if e["team"] == op and e["kind"] == "spike" and cheb((e["x"], e["y"]), t) <= 1:
                            spike = (e["x"], e["y"])
                    if spike:
                        break
                if spike and cause != "harv":
                    cause = "spike"
                elif spike:
                    cause = "harv+spike"
                elif cause == "?":
                    cov = G.threat_cover(prevst, op)
                    if any(t in cov for t in lost):
                        cause = "turret"
                    elif any(any(cheb((e["x"], e["y"]), t) <= 1 for e in prevst.bots[op]) for t in lost):
                        cause = "bot"
                    elif not lost:
                        cause = "reroute"
                d = min((min(cheb(t, (cc[0] + dx, cc[1] + dy)) for dx in (0, 1) for dy in (0, 1)) for t in lost), default=-1)
                nb = len(prevst.bots[me])
                near = sum(1 for e in prevst.bots[me] if cheb((e["x"], e["y"]), cc) <= 6)
                prior = [c for c in cuts if c["h"] == h]
                c = {"map": m, "seat": me, "r": st.r, "h": h, "cause": cause, "spike": spike, "entry": entry, "d": d,
                     "lost": lost, "back": None, "near": near, "nb": nb, "n_prior": len(prior),
                     "same_entry": any(pc["entry"] == entry for pc in prior), "stock": None}
                cuts.append(c)
                open_cuts[h] = c
        for h in conn:
            paths[h] = path_of(st, me, h)
        prevst, prevconn = st, conn
    for h, c in open_cuts.items():
        c["spike_alive_end"] = c["spike"] is not None and prevst.bld.get(c["spike"], {}).get("kind") == "spike" and \
            prevst.bld[c["spike"]]["team"] == op
        c["harv_alive_end"] = prevst.bld.get(h, {}).get("kind") == "harvester" and prevst.bld[h]["team"] == me
    return cuts


def logscan(errf, c):
    """The bot's own log (LOG copy only): plans and finished harvesters/chains for the cut ore after the cut round."""
    try:
        L = open(errf, errors="replace").read().splitlines()
    except OSError:
        return ""
    ore = "ore=(%d,%d)" % c["h"]
    plans = fins = 0
    first = None
    ti = None
    for ln in L:
        m = re.match(r"V3(?:LOG|CLOG) r=(\d+)", ln)
        if not m:
            continue
        r = int(m.group(1))
        if r < c["r"] or r > RMAX:
            continue
        if ti is None and " lam lam=" in ln:
            mm = re.search(r" ti=(\d+)", ln)
            ti = int(mm.group(1)) if mm else None
        if "plan " + ore in ln or "plan %s" % ore in ln:
            plans += 1
            first = first or r
        if "finish typ=3 " + ore in ln:
            fins += 1
    return " plans=%d first_plan=%s fin=%d ti~%s" % (plans, (first - c["r"]) if first else "-", fins, ti)


def main():
    bot = sys.argv[1]
    allc = []
    for D in sys.argv[2:]:
        for rp in sorted(glob.glob(os.path.join(D, "*.replay"))):
            cs = game(rp, bot)
            allc += cs
            errf = rp[:-7] + ".err"
            for c in cs:
                print("%-9s %s r=%3d h=%-8s cause=%-10s d=%2d spike=%-8s entry=%-8s back=%-4s near=%d/%d prior=%d same=%d%s" % (
                    c["map"], c["seat"], c["r"], "%d,%d" % c["h"], c["cause"], c["d"],
                    "%d,%d" % c["spike"] if c["spike"] else "-", "%d,%d" % c["entry"] if c["entry"] else "-",
                    c["back"] - c["r"] if c["back"] else "-", c["near"], c["nb"], c["n_prior"], c["same_entry"],
                    (" spike_end=%d harv_end=%d" % (c["spike_alive_end"], c["harv_alive_end"])) if c["back"] is None else
                    " spike_back=%d" % c["spike_alive_back"]) + " sdead=%s" % (c.get("sdead", None) and c["sdead"] - c["r"]) +
                    (logscan(errf, c) if "log" in bot else ""))
    n = len(allc)
    if not n:
        print("no cuts")
        return
    back = [c for c in allc if c["back"]]
    print("\ncuts %d  back %d (%.0f%%)  med_back %s  recut(prior>0) %d  same_entry %d" % (
        n, len(back), 100.0 * len(back) / n, statistics.median([c["back"] - c["r"] for c in back]) if back else "-",
        sum(1 for c in allc if c["n_prior"]), sum(1 for c in allc if c["same_entry"])))
    print("cause", dict(collections.Counter(c["cause"] for c in allc)))
    nb = [c for c in allc if not c["back"]]
    print("never back %d: harvester gone %d, spike still standing %d, by cause %s" % (
        len(nb), sum(1 for c in nb if not c["harv_alive_end"]), sum(1 for c in nb if c["spike_alive_end"]),
        dict(collections.Counter(c["cause"] for c in nb))))
    print("back share by cause", {k: "%d/%d" % (sum(1 for c in allc if c["cause"] == k and c["back"]),
                                                 sum(1 for c in allc if c["cause"] == k))
                                  for k in sorted(set(c["cause"] for c in allc))})


if __name__ == "__main__":
    main()
