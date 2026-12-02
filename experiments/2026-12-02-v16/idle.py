"""Idle builder-rounds of OUR seat per phase in a run_set.py folder: a builder-round is idle when the builder is alive
and has no move, build, attack or heal event that round (standing guard counts as idle: an upper bound of waste).
  python3 -I experiments/2026-12-02-v16/idle.py OUT_DIR [GLOB_SUBSTR]
Prints per game and the totals for r<100, r100-300, r300+."""
import glob
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402

PH = ((0, 100), (100, 300), (300, 1000))
tot = [[0, 0] for _ in PH]
sub = sys.argv[2] if len(sys.argv) > 2 else ""
for f in sorted(glob.glob(os.path.join(sys.argv[1], "*%s*.r26" % sub))):
    nm = os.path.basename(f)[:-4]
    us = nm.split("_")[-3]
    dd = decode.decode(f, with_entities=True)
    end = len(dd["rounds"])
    act = {}
    for x in dd["lifetimes"]:
        if x["team"] == us and x["kind"] == "builder_bot":
            for r, px, py in x.get("path", []):
                act.setdefault(x["id"], set()).add(r)
    for ev in dd["events"]:
        if ev[1] in ("attack", "heal", "build_action") and ev[3] == us:
            act.setdefault(ev[2], set()).add(ev[0])
    g = [[0, 0] for _ in PH]
    for x in dd["lifetimes"]:
        if x["team"] != us or x["kind"] != "builder_bot":
            continue
        a = act.get(x["id"], set())
        r0 = x["born"] + 1
        r1 = x["died"] if x["died"] is not None else end
        for r in range(max(0, r0), r1):
            for k, (lo, hi) in enumerate(PH):
                if lo <= r < hi:
                    g[k][1] += 1
                    if r not in a:
                        g[k][0] += 1
    for k in range(len(PH)):
        tot[k][0] += g[k][0]
        tot[k][1] += g[k][1]
    print("%-30s %s" % (nm, " ".join("%d%%" % (100 * a // b) if b else "-" for a, b in g)), flush=True)
print("IDLE r<100 %.0f%%  r100-300 %.0f%%  r300+ %.0f%%  (builder-rounds %s)" % tuple(
    [100.0 * a / b if b else 0 for a, b in tot] + [",".join(str(b) for a, b in tot)]))
