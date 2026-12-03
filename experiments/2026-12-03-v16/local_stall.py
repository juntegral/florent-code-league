"""Mechanism check for the orphan reroute (econ.pick_ore, 2026-12-03): in local run_set.py replays
(MAP_SEAT_OPP_SEED.r26), per arm: our zero-income rounds (r >= 50, nothing delivered in the next 25 rounds while an
own harvester stands), ECON.reroute marks, titanium collected at the end; per game and paired by game name.
  python3 local_stall.py PRE_DIR POST_DIR"""
import glob
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../../tools/replay"))
from render import Game  # noqa: E402
import decode  # noqa: E402


def one(path):
    name = os.path.basename(path)[:-4]
    parts = name.split("_")
    seat = next(p for p in parts if p in ("A", "B"))
    g = Game(path)
    col = [g.d["rounds"][r][seat]["titanium_collected"] for r in range(len(g.d["rounds"]))]
    nr = len(col)
    stall = 0
    for r in range(50, nr - 25):
        if col[r + 25] == col[r] and any(g.life.get(i, {}).get("team") == seat and g.life[i]["kind"] == "harvester"
                                         for i in g._snap[r]):
            stall += 1
    ov = decode.overlays(path)
    rer = 0
    for r, uid, text in ov["stdout"]:
        if str(ov["team"].get(uid, "")).upper().endswith(seat):
            rer += sum(1 for ln in text.splitlines() if "ECON.reroute" in ln)
    won = g.d["result"]["winner"] == seat
    return dict(stall=stall, span=max(0, nr - 75), rer=rer, ti=col[-1], won=won, turns=nr - 1)


def main():
    pre = {os.path.basename(p): p for p in glob.glob(os.path.join(sys.argv[1], "*.r26"))}
    post = {os.path.basename(p): p for p in glob.glob(os.path.join(sys.argv[2], "*.r26"))}
    tot = {"pre": [0, 0, 0, 0, 0], "post": [0, 0, 0, 0, 0]}
    print("game                              stall pre/post   reroutes post   Ti pre/post   W pre/post")
    for k in sorted(set(pre) & set(post)):
        a, b = one(pre[k]), one(post[k])
        print("%-33s %5d / %-5d   %5d        %6d / %-6d  %s / %s" % (k[:-4], a["stall"], b["stall"], b["rer"], a["ti"],
                                                                     b["ti"], "W" if a["won"] else "L",
                                                                     "W" if b["won"] else "L"))
        for lab, x in (("pre", a), ("post", b)):
            t = tot[lab]
            t[0] += x["stall"]; t[1] += x["span"]; t[2] += x["rer"]; t[3] += x["ti"]; t[4] += x["won"]
    n = len(set(pre) & set(post))
    for lab, t in tot.items():
        print("%-4s games %d  zero-income %.1f%%  reroute marks %d  Ti mean %.0f  wins %d" % (
            lab, n, 100 * t[0] / max(1, t[1]), t[2], t[3] / max(1, n), t[4]))


if __name__ == "__main__":
    main()
