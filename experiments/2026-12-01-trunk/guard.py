"""Own guard buildings near the own core, before r100 and r200 (trunk-line study). python3 -I guard.py -> guard.md
Per game side in lines.jsonl (same groups as killrep.py): own mines / barriers / spikes placed within Chebyshev 4 of the
own core footprint before r100 and r200 (per game, mean), and the first round of the first own spike there."""
import collections, glob, json, os, statistics as st, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
WIN = ("O(1)", "we eat rocks", "Merch Trader", "Clankers")


def main():
    have = {}
    for d in glob.glob("/tmp/claude-0/*/*/scratchpad/florent/replays") + glob.glob("/tmp/claude-0/*/*/scratchpad/trunk_replays"):
        for f in os.listdir(d):
            have.setdefault(f, os.path.join(d, f))
    rows = [json.loads(l) for l in open(os.path.join(HERE, "lines.jsonl"))]
    rows = [r for r in rows if "error" not in r]
    g = collections.defaultdict(list)
    cache = {}
    for r in rows:
        X = r["side"]
        team = r["names"][X]
        won = r["ws"] == X
        if r["us"] == X:
            opp = r["names"]["B" if X == "A" else "A"]
            key = ("us-L", r["map"]) if (not won and opp in WIN) else None
        else:
            key = ("win", r["map"]) if (team in WIN and won) else None
        if key is None:
            continue
        fn = [f for f in have if f.startswith(r["mid"]) and f.endswith("_game_%d.replay26" % r["n"])]
        if not fn:
            continue
        if fn[0] not in cache:
            cache = {fn[0]: decode.decode(have[fn[0]], with_entities=True)}
        L = cache[fn[0]]["lifetimes"]
        cx, cy = r["core"]
        fp = [(cx + a, cy + b) for a in (0, 1) for b in (0, 1)]
        near = lambda l: min(max(abs(l["x"] - a), abs(l["y"] - b)) for a, b in fp) <= 4  # noqa: E731
        c = {}
        for R in (100, 200):
            for k in ("mine", "barrier", "spike"):
                c[k + str(R)] = sum(1 for l in L if l["team"] == X and l["kind"] == k and l["born"] < R and near(l))
        c["first_spike"] = min((l["born"] for l in L if l["team"] == X and l["kind"] == "spike" and near(l)), default=None)
        g[key].append(c)
        g[(key[0], "*")].append(c)
    out = ["| 묶음 | 판 | 지뢰<r100 | 방벽<r100 | 가시<r100 | 지뢰<r200 | 방벽<r200 | 가시<r200 | 첫 가시 r(중앙값) |",
           "|---" * 9 + "|"]
    for k in sorted(g, key=lambda k: (k[1], k[0])):
        cs = g[k]
        n = len(cs)
        f = lambda s: "%.1f" % (sum(c[s] for c in cs) / n)  # noqa: E731
        fs = [c["first_spike"] for c in cs if c["first_spike"] is not None]
        out.append("| %s %s | %d | %s | %s | %s | %s | %s | %s | %s |" % (
            k[0], k[1], n, f("mine100"), f("barrier100"), f("spike100"), f("mine200"), f("barrier200"), f("spike200"),
            st.median(fs) if fs else None))
    open(os.path.join(HERE, "guard.md"), "w").write("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
