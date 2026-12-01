"""v100 switch check: per replay, did the post turn on (stdout mark `DL land.mines post`, round), our mines on the landing
tile (18,10) (round placed, round set off, victim's team), and builder 1's spawn tile.
  python3 -I postchk.py REPLAY ...      (decodes with tools/replay/decode.py; seat A = team A)"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402

LAND = (18, 10)
for p in sys.argv[1:]:
    d = decode.decode(p, True)
    post = [e[0] for e in d["events"] if e[1] == "stdout" and e[3] == "A" and "DL land.mines post" in e[-1]]
    placed = [e[0] for e in d["events"] if e[1] == "place" and e[3] == "A" and e[4] == "mine" and tuple(e[5:7]) == LAND]
    teams = {lf["id"]: lf["team"] for lf in d["lifetimes"]}
    fired = ["r%d:%s" % (e[0], teams.get(e[3], "?")) for e in d["events"] if e[1] == "mine" and tuple(e[4:6]) == LAND]
    res = d["result"]
    print("%-40s post=%s mines(18,10)=%s set_off=%s winner=%s r%s" % (
        os.path.basename(p)[:40], post[:1] or "-", placed[:6] or "-", fired[:6] or "-", res.get("winner"),
        res.get("turns")))
