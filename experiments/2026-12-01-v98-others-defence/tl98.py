"""One-game timeline for a decoded replay: python3 -I tl98.py REPLAY [MAXR] [SIDES]
Prints cores, per-side non-conveyor builds (born kind x,y died), builder births, Ti collected / alive counts at
checkpoints, event kinds. Standard library only; reads the replay with tools/replay/decode.py."""
import collections, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import decode  # noqa: E402

p = sys.argv[1]
MAXR = int(sys.argv[2]) if len(sys.argv) > 2 else 300
only = sys.argv[3] if len(sys.argv) > 3 else "AB"
d = decode.decode(p, True)
h = d["header"]; L = d["lifetimes"]
print("cores", h["cores"], "result", d["result"].get("winner"), d["result"].get("win_condition"), d["result"].get("turns"))
core = {l["team"]: (l["x"], l["y"]) for l in L if l["kind"] == "core"}
for t in only:
    print("== side", t, "core", core.get(t))
    b = [l for l in L if l["team"] == t and l["kind"] not in ("conveyor", "core", "splitter", "builder_bot") and l["born"] < MAXR]
    print(" builds:", " ".join("%d%s(%d,%d)%s" % (l["born"], l["kind"][:3], l["x"], l["y"], "x%d" % l["died"] if l["died"] is not None else "")
                              for l in sorted(b, key=lambda l: l["born"])))
    bb = [l for l in L if l["team"] == t and l["kind"] == "builder_bot"]
    print(" builders born:", [l["born"] for l in bb][:40], "n", len(bb))
    for r in (25, 50, 75, 100, 150, 200, 300, 400, 500, 700, 999):
        if r >= len(d["rounds"]):
            break
        R = d["rounds"][r][t]
        alive = lambda k: sum(1 for l in L if l["team"] == t and l["kind"] == k and l["born"] <= r and (l["died"] is None or l["died"] > r))
        print("  r%d Ticol %d Ti %d hv %d conv %d spk %d mine %d sent %d gun %d lau %d bar %d bots %d" % (
            r, R["titanium_collected"], R["titanium"], alive("harvester"), alive("conveyor"), alive("spike"), alive("mine"),
            alive("sentinel"), alive("gunner"), alive("launcher"), alive("barrier"), alive("builder_bot")))
print("event kinds", dict(collections.Counter(e[1] for e in d["events"])))
