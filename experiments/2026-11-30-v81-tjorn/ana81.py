"""v81: per local tjorn game (our seat given), race marks, Ti collected r100/r200/end, our harvesters (top-corner ones
flagged) and the enemy spikes on our half by r70.
  python3 -I experiments/2026-11-30-v81-tjorn/ana81.py SEAT REPLAY... [--q]   (--q: one summary line per game)"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402

TOP = {(0, 0), (0, 1), (5, 0), (5, 1), (6, 0), (6, 1)}
seat = sys.argv[1]
q = "--q" in sys.argv
th = "B" if seat == "A" else "A"
for f in [a for a in sys.argv[2:] if a != "--q"]:
    d = decode.decode(f, with_entities=True)
    R, L, res = d["rounds"], d["lifetimes"], d["result"]
    marks = []
    for e in d["events"]:
        if e[1] in ("stdout", "stdout_error") and e[3] == seat:
            for ln in e[5].splitlines():
                if ln.startswith(("race", "starve")) or "Traceback" in ln:
                    marks.append("r%d %s" % (e[0], ln[:100]))
    ti = []
    for i in (100, 200, len(R) - 1):
        i = min(i, len(R) - 1)
        ti.append("%d/%d" % (R[i][seat]["titanium_collected"], R[i][th]["titanium_collected"]))
    hv = sorted((e["born"], e["x"], e["y"], e["died"]) for e in L if e["team"] == seat and e["kind"] == "harvester")
    top = [h for h in hv if (h[1], h[2]) in TOP]
    rer = [m for m in marks if "reroute" in m]
    win = "W" if res["winner"] == seat else "L"
    if q:
        print("%s %s r%d %s Ti(r100,r200,end) %s harv %d top %d first_top %s reroute %d" % (
            os.path.basename(f), win, res["turns"], res["win_condition"][:5], " ".join(ti), len(hv), len(top),
            top[0][0] if top else None, len(rer)))
        continue
    print("==", os.path.basename(f), win, res["win_condition"], res["turns"], "Ti r100/r200/end", ti)
    for m in marks[:60]:
        print("  ", m)
    print("  our harv:", hv[:14])
    sp = sorted((e["born"], e["kind"], e["x"], e["y"]) for e in L if e["team"] == th and e["born"] <= 80
                and e["kind"] in ("spike", "sentinel", "gunner", "launcher", "barrier", "landmine")
                and (e["x"] <= 10 if seat == "A" else e["x"] >= 11))
    print("  enemy defs on our half r<=80:", sp[:20])
