"""Per (map, seat of the defender) tile tables for the recommendations -> seatmap.json, seatmap.out.
Defender = us (v Pantheon) or 'we eat rocks' in the games it beat Pantheon. Seat = the defender's core top-left.
  P_spike: Pantheon spikes within Chebyshev 4 of the defender core block built r<80 (tile -> games, median round)
  P_sent: Pantheon sentinels/gunners whose shots hit the defender core (tile -> games, median build round)
  P_stand: tiles a Pantheon builder stood on for >= 3 rounds within Chebyshev 3 of the defender core block, r<80
  P_mine_kills: defender builders that died on a Pantheon mine (count, rounds)
  D_spike: the defender's own spikes/mines within Chebyshev 3 of its own core block built r<40 (tile -> games)"""
import collections, json, multiprocessing as mp, os, statistics as st, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import decode  # noqa: E402


def cheb(x, y, c):
    return max(max(c[0] - x, 0, x - (c[0] + 1)), max(c[1] - y, 0, y - (c[1] + 1)))


def one(g):
    d = decode.decode(g["path"], True)
    P = "A" if g["A"] == "Pantheon" else "B"; D = "B" if P == "A" else "A"
    core = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
    c = core[D]; L = d["lifetimes"]; byid = {l["id"]: l for l in L}
    o = dict(map=g["map"], seat=c, defender=g[D], won=g["ws"] == D.lower(), date=(g["done"] or "")[:10], ver=g[D + "v"],
             P_spike=[], P_sent=[], P_stand=[], P_mine_kills=[], D_spike=[], core_dead=None)
    for l in L:
        if l["team"] == P and l["kind"] == "spike" and l["born"] < 80 and cheb(l["x"], l["y"], c) <= 4:
            o["P_spike"].append((l["x"], l["y"], l["born"], l["died"]))
        if l["team"] == D and l["kind"] in ("spike", "mine") and l["born"] < 40 and cheb(l["x"], l["y"], c) <= 3:
            o["D_spike"].append((l["x"], l["y"], l["born"], l["kind"]))
        if l["team"] == P and l["kind"] == "builder_bot":
            run = collections.Counter((x, y) for r, x, y in l.get("path", []) if r < 80 and cheb(x, y, c) <= 3)
            # path holds move rounds only; count a tile once per game if the builder moved onto it and the next move came >= 3 rounds later
            pth = l.get("path", [])
            for i, (r, x, y) in enumerate(pth):
                nxt = pth[i + 1][0] if i + 1 < len(pth) else (l["died"] or d["result"]["turns"])
                if r < 80 and cheb(x, y, c) <= 3 and nxt - r >= 3:
                    o["P_stand"].append((x, y, r, nxt - r))
        if l["team"] == D and l["kind"] == "core":
            o["core_dead"] = l["died"]
    cx = set((c[0] + a, c[1] + b) for a in (0, 1) for b in (0, 1))
    shooters = collections.Counter()
    for e in d["events"]:
        if e[1] == "fire" and e[2] == P and (e[6], e[7]) in cx:
            shooters[(e[3], e[4], e[5])] += 1
        if e[1] == "mine":
            v = byid.get(e[3])
            if v and v["team"] == D and v["kind"] == "builder_bot":
                o["P_mine_kills"].append((e[0], e[4], e[5]))
    first = {}
    for l in L:
        if l["team"] == P and l["kind"] in ("sentinel", "gunner", "spike"):
            k = (l["kind"], l["x"], l["y"])
            if k in shooters:
                first[k] = min(first.get(k, 10 ** 9), l["born"])
    o["P_sent"] = [(k[0], k[1], k[2], first.get(k), n) for k, n in shooters.items()]
    return o


if __name__ == "__main__":
    G = [g for g in json.load(open(os.path.join(HERE, "games.json"))) if g["path"] and "Pantheon" in (g["A"], g["B"])
         and ((g["Aus"] or g["Bus"]) or ({g["A"], g["B"]} == {"Pantheon", "we eat rocks"} ))]  # all WER v Pantheon games (wins and losses)
    with mp.Pool(4) as p:
        R = list(p.imap_unordered(one, G, chunksize=4))
    json.dump(R, open(os.path.join(HERE, "seatmap.json"), "w"))
    out = []
    for (m, seat, who) in sorted({(r["map"], tuple(r["seat"]), r["defender"]) for r in R}):
        rs = [r for r in R if r["map"] == m and tuple(r["seat"]) == seat and r["defender"] == who]
        rec = [r for r in rs if r["date"] >= "2026-11-27"]
        out.append("== %s seat %s defender %s: games %d (W %d), since 11-27 %d (W %d); core dead median r%s" % (
            m, seat, who, len(rs), sum(r["won"] for r in rs), len(rec), sum(r["won"] for r in rec),
            st.median([r["core_dead"] for r in rs if r["core_dead"] is not None]) if any(r["core_dead"] is not None for r in rs) else None))
        def tab(key, f):
            c = collections.defaultdict(list)
            for r in rs:
                seen = set()
                for t in r[key]:
                    k, v = f(t)
                    if k not in seen:
                        seen.add(k); c[k].append(v)
            return ", ".join("%s %d g r%s" % (k, len(v), int(st.median(v)) if v and v[0] is not None else "-") for k, v in sorted(c.items(), key=lambda kv: -len(kv[1]))[:10])
        out.append("  Pantheon spikes near core r<80: " + tab("P_spike", lambda t: ((t[0], t[1]), t[2])))
        out.append("  Pantheon core shooters (kind,x,y): " + tab("P_sent", lambda t: ((t[0][:3], t[1], t[2]), t[3])))
        out.append("  Pantheon builder stands (>=3 r, Cheb<=3, r<80): " + tab("P_stand", lambda t: ((t[0], t[1]), t[2])))
        mk = [t for r in rs for t in r["P_mine_kills"]]
        out.append("  defender builders killed by Pantheon mines: %d in %d games, tiles %s" % (len(mk), sum(1 for r in rs if r["P_mine_kills"]),
                   collections.Counter((t[1], t[2]) for t in mk).most_common(6)))
        out.append("  defender own spikes/mines Cheb<=3 r<40: " + tab("D_spike", lambda t: ((t[0], t[1], t[3][:2]), t[2])))
    open(os.path.join(HERE, "seatmap.out"), "w").write("\n".join(out) + "\n")
    print("\n".join(out))
