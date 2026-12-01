"""What killed each destroyed belt and how long the killer stayed (trunk-line study). python3 -I killers.py -> killers.jsonl
For each game side in lines.jsonl (same replays) and each belt of that side destroyed before r400 (hp <= 0):
  spike   an enemy spike stood within Chebyshev 1 of the tile at the death round (else: builder attack or other)
  stay    rounds that spike (the longest-lived one if several) stood after the death (None = to the game end)
  relaid  rounds until a belt of the side stood on the tile again (None = never)
  barrier_after  a barrier of the side was placed within Chebyshev 1 of the tile within 30 rounds after the death
Also per side: enemy spikes within Chebyshev 4 of the side's core footprint before r400, and their median life."""
import glob, json, os, statistics as st, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402


def paths():
    have = {}
    for d in glob.glob("/tmp/claude-0/*/*/scratchpad/florent/replays") + glob.glob("/tmp/claude-0/*/*/scratchpad/trunk_replays"):
        for f in os.listdir(d):
            have.setdefault(f, os.path.join(d, f))
    return have


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def main():
    have = paths()
    rows = [json.loads(l) for l in open(os.path.join(HERE, "lines.jsonl"))]
    rows = [r for r in rows if "error" not in r]
    by = {}
    for r in rows:
        by.setdefault((r["mid"], r["n"]), []).append(r)
    out = open(os.path.join(HERE, "killers.jsonl"), "w")
    for (mid, n), rs in by.items():
        fn = [f for f in have if f.startswith(mid) and f.endswith("_game_%d.replay26" % n)]
        if not fn:
            continue
        d = decode.decode(have[fn[0]], with_entities=True)
        T = d["result"]["turns"]
        L = d["lifetimes"]
        for r in rs:
            X = r["side"]
            Y = "B" if X == "A" else "A"
            cx, cy = r["core"]
            fp = [(cx + a, cy + b) for a in (0, 1) for b in (0, 1)]
            esp = [l for l in L if l["team"] == Y and l["kind"] == "spike"]
            mybar = [l for l in L if l["team"] == X and l["kind"] == "barrier"]
            belts = [l for l in L if l["team"] == X and l["kind"] in ("conveyor", "splitter")]
            kills = []
            for l in belts:
                dr = l["died"]
                if dr is None or dr >= min(400, T - 1) or l["hp_last"] > 0:
                    continue
                p = (l["x"], l["y"])
                sp = [s for s in esp if s["born"] <= dr and (s["died"] is None or s["died"] >= dr) and cheb(p, (s["x"], s["y"])) <= 1]
                stay = None
                if sp:
                    ends = [s["died"] for s in sp]
                    stay = None if any(e is None for e in ends) else max(ends) - dr
                nxt = [b["born"] - dr for b in belts if (b["x"], b["y"]) == p and b["born"] >= dr]
                bar = any(dr <= b["born"] <= dr + 30 and cheb(p, (b["x"], b["y"])) <= 1 for b in mybar)
                dcore = min(cheb(p, f) for f in fp)
                kills.append([dr, dcore, bool(sp), stay, min(nxt) if nxt else None, bar])
            near = [s for s in esp if s["born"] < 400 and min(cheb((s["x"], s["y"]), f) for f in fp) <= 4]
            life = [((s["died"] if s["died"] is not None else T) - s["born"]) for s in near]
            out.write(json.dumps(dict(mid=mid, n=n, map=r["map"], side=X, us=r["us"], ws=r["ws"], names=r["names"],
                                      kills=kills, near_spikes=len(near),
                                      near_life=st.median(life) if life else None)) + "\n")
    out.close()


if __name__ == "__main__":
    main()
