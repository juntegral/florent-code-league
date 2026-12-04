"""Self-blocking count: our own defensive pieces (mine / spike / barrier) on tiles our conveyor lines need.
  python3 -I experiments/2026-12-04-selfblock/selfblock.py REPLAY_DIR [--scenes N]
Replays are <map>_<seat>_<opp>_<seed>.r26 from experiments/2026-12-02-v16/run_set.py (seat = our team).
Per game, our team only (from the replay's place / remove events, tools/replay/decode.py, and our DL marks):
  inlet     our mine / spike / barrier placed on a core inlet (the 8 tiles orthogonally beside our 2x2 core)
  inlet_r   rounds those pieces stood on the inlet (sum)
  lineT     our mine / spike / barrier placed on a tile where our conveyor had stood before (a line tile)
  lineT_r   rounds those stood (until removed or the game's end)
  clear     our mine / spike / barrier removed with hp left and our conveyor placed on the same tile within 1 round
            (destroyed by us to lay a line: the built-then-cleared waste), split m / s / b
  wasteTi   their base build price: mine 6, spike 20, barrier 3 (docs/florent-docs.md 1370, 1376; scale not counted)
  feed      our mine / spike / barrier that stood while a conveyor of ours pointed into its tile (a live line ended
            in our own piece), feed_r the rounds of that overlap; by:<tag> the mark that placed it (same round or one
            before, naming the tile); feed_after / feed_before: the piece went down in front of a feeder already standing
            (placement side) / a conveyor was laid into a piece already there (chain side); harv_r: feed rounds times
            our harvesters upstream of the tile at the first such round (harvester-rounds whose output stopped there,
            an upper bound: 2.5 Ti a round each, econ.py 594)
  conv_inlet our conveyors placed on inlets (check of the inlet tiles)
  blockown  ECON.block marks whose blocking tile held our own spike / barrier that round (a plan given up on our piece)
  ECON.clear / FIX.clear  our own marks (econ.py) for a spike / barrier cleared for a conveyor
The core footprint is checked: no entity of either team is ever placed on the 4 tiles assumed (header pos = top-left)."""
import collections
import glob
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402

DEF = ("mine", "spike", "barrier")
STEP = {"north": (0, -1), "east": (1, 0), "south": (0, 1), "west": (-1, 0)}
PRICE = {"mine": 6, "spike": 20, "barrier": 3}


def game(path):
    seat = os.path.basename(path).rsplit("_", 3)[1]
    d = decode.decode(path, True)
    turns = d["result"]["turns"]
    core = next(c["pos"] for c in d["header"]["cores"] if c["team"] == seat)
    cx, cy = core
    foot = {(cx + a, cy + b) for a in (0, 1) for b in (0, 1)}
    inl = set()
    for (x, y) in foot:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) not in foot:
                inl.add((x + dx, y + dy))
    life = [l for l in d["lifetimes"] if l["kind"] not in ("core", "builder_bot")]
    bad_foot = sum(1 for l in life if (l["x"], l["y"]) in foot)
    ours = [l for l in life if l["team"] == seat]
    conv_born = collections.defaultdict(list)   # tile -> rounds our conveyor was placed there
    for l in ours:
        if l["kind"] in ("conveyor", "splitter"):
            conv_born[(l["x"], l["y"])].append(l["born"])
    st = collections.Counter()
    scenes = []
    st["conv_inlet"] = sum(1 for l in ours if l["kind"] == "conveyor" and (l["x"], l["y"]) in inl)
    feeders = collections.defaultdict(list)   # tile -> [(born, died)] of our conveyors pointing into it
    for l in ours:
        if l["kind"] == "conveyor" and l["dir"] in STEP:
            dx, dy = STEP[l["dir"]]
            feeders[(l["x"] + dx, l["y"] + dy)].append((l["born"], l["died"] if l["died"] is not None else turns))
    marks = collections.defaultdict(list)     # round -> our mark lines
    ov = decode.overlays(path)
    for r, uid, text in ov["stdout"]:
        if ov["team"].get(uid) == seat:
            for ln in text.splitlines():
                p = ln.split()
                if len(p) >= 4 and p[0] == "DL":
                    marks[int(p[1])].append(ln)

    def alive(kind, r0):
        return {(l["x"], l["y"]): l for l in ours if l["kind"] == kind and l["born"] <= r0 and
                (l["died"] is None or l["died"] > r0)}

    def upstream(t, r0):
        """Our harvesters feeding the conveyors that end in tile t at round r0 (walk the conveyors backwards)."""
        cv = alive("conveyor", r0)
        hv = alive("harvester", r0)
        seen, todo, hs = set(), [t], set()
        while todo:
            v = todo.pop()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                u = (v[0] + dx, v[1] + dy)
                c = cv.get(u)
                if c is not None and c["dir"] in STEP and (u[0] + STEP[c["dir"]][0], u[1] + STEP[c["dir"]][1]) == v \
                        and u not in seen:
                    seen.add(u)
                    todo.append(u)
        for u in seen:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if (u[0] + dx, u[1] + dy) in hv:
                    hs.add((u[0] + dx, u[1] + dy))
        return len(hs)

    def who(t, b):
        key = "(%d, %d)" % t
        for rr in (b, b - 1):
            for ln in marks.get(rr, ()):
                tag = ln.split()[3]
                if key in ln and not tag.startswith(("ECON", "FIX", "LEDGER", "PULSE", "GAP")):
                    return tag
        return "?"
    for l in ours:
        if l["kind"] not in DEF:
            continue
        t = (l["x"], l["y"])
        end = l["died"] if l["died"] is not None else turns
        fr = set()
        first = None
        for b0, d0 in feeders.get(t, ()):
            if max(b0, l["born"]) < min(d0, end):
                fr.update(range(max(b0, l["born"]), min(d0, end)))
                first = "after" if (first == "after" or b0 <= l["born"]) else "before"
        if fr:
            # after: the piece went down in front of a standing feeder (placement side); before: a conveyor was laid
            # into a piece already there (chain side)
            st["feed_" + first] += 1
            st["feedr_" + first] += len(fr)
            h = upstream(t, min(fr))
            st["harv_r"] += h * len(fr)
            # our piece stood on a tile a live conveyor of ours fed into: that line carried nothing past it
            st["feed"] += 1
            st["feed_r"] += len(fr)
            tg = who(t, l["born"])
            st["by:" + tg] += 1
            scenes.append(("feed", l["born"], t, l["kind"], len(fr), tg, first, "harv=%d" % h))
        if t in inl:
            st["inlet"] += 1
            st["inlet_r"] += end - l["born"]
            scenes.append(("inlet", l["born"], t, l["kind"], end, who(t, l["born"])))
        if any(b < l["born"] for b in conv_born.get(t, ())):
            st["lineT"] += 1
            st["lineT_r"] += end - l["born"]
        if l["died"] is not None and l["hp_last"] > 0 and any(l["died"] <= b <= l["died"] + 1 for b in conv_born.get(t, ())):
            st["clear"] += 1
            st["clear_" + l["kind"][0]] += 1
            st["wasteTi"] += PRICE[l["kind"]]
            scenes.append(("clear", l["died"], t, l["kind"], l["born"], who(t, l["born"])))
    # board occupancy by round for the ECON.block check
    occ = collections.defaultdict(list)   # tile -> [(born, died, team, kind)]
    for l in life:
        occ[(l["x"], l["y"])].append((l["born"], l["died"] if l["died"] is not None else turns + 1, l["team"], l["kind"]))
    for rr0 in sorted(marks):
        for ln in marks[rr0]:
            p = ln.split()
            tag = p[3]
            if tag in ("ECON.clear", "FIX.clear", "ECON.block", "ECON.nopath", "FIX", "ECON.cutonly"):
                st[tag] += 1
            if tag == "ECON.block":
                # DL r id ECON.block @x,y (ox, oy) (bx, by) n
                try:
                    tail = ln.split(")", 1)[1]
                    bx, by = [int(v) for v in tail.split("(")[1].split(")")[0].split(",")]
                except Exception:
                    continue
                rr = int(p[1])
                for b0, d0, tm, k in occ.get((bx, by), ()):
                    if b0 <= rr < d0 and tm == seat and k in ("spike", "barrier"):
                        st["blockown"] += 1
                        scenes.append(("blockown", rr, (bx, by), k, 0))
    st["bad_foot"] = bad_foot
    return st, scenes


def main():
    d = sys.argv[1]
    ns = int(sys.argv[sys.argv.index("--scenes") + 1]) if "--scenes" in sys.argv else 3
    keys = ["conv_inlet", "feed", "feed_r", "feed_after", "feedr_after", "feed_before", "feedr_before", "harv_r", "inlet", "inlet_r", "lineT", "lineT_r", "clear", "clear_m", "clear_s", "clear_b", "wasteTi", "blockown",
            "ECON.clear", "FIX.clear", "ECON.block", "ECON.nopath", "FIX", "bad_foot"]
    tot = collections.Counter()
    games_with = collections.Counter()
    allsc = []
    print("game " + " ".join(keys))
    files = sorted(glob.glob(os.path.join(d, "*.r26")))
    for f in files:
        st, sc = game(f)
        tot.update(st)
        for k in keys:
            if st[k]:
                games_with[k] += 1
        n = os.path.basename(f)[:-4]
        print(n, " ".join(str(st[k]) for k in keys))
        allsc += [(n,) + s for s in sc]
    print("TOTAL games=%d " % len(files) + " ".join("%s=%d" % (k, tot[k]) for k in keys))
    print("GAMES_WITH " + " ".join("%s=%d" % (k, games_with[k]) for k in keys))
    print("BY " + " ".join("%s=%d" % (k, v) for k, v in sorted(tot.items()) if k.startswith("by:")))
    # placement side with harvesters upstream: pieces, overlap rounds, harvester-rounds, by the mark that placed them
    ab = collections.defaultdict(lambda: [0, 0, 0])
    for s in allsc:
        if s[1] == "feed" and s[7] == "after" and s[8] != "harv=0":
            h = int(s[8].split("=")[1])
            for k in (s[6], "ALL"):
                ab[k][0] += 1
                ab[k][1] += s[5]
                ab[k][2] += s[5] * h
    print("AFTER_LIVE " + " ".join("%s=%d/%d/%d" % (k, v[0], v[1], v[2]) for k, v in sorted(ab.items())))
    for kind in ("inlet", "feed", "clear", "blockown"):
        for s in [s for s in allsc if s[1] == kind][:ns]:
            print("SCENE", *s)


if __name__ == "__main__":
    main()
