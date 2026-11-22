"""Decode this match's replays and check each replay's map header against the seven ladder_check map files only
(sealed maps are never opened). Usage: python3 -I verify_maps.py REPLAY_DIR OUT_DIR"""
import json
import os
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
MID = "3b57d336-c513-47ed-97f9-efbf655a8048"
ALLOWED = ["fano", "tjorn", "senja", "heimaey", "dovre", "hallands", "oresund"]
EXPECT = {1: "fano", 2: "tjorn", 3: "senja", 4: "heimaey", 5: "dovre", 6: "hallands", 7: "oresund"}
rdir, odir = sys.argv[1], sys.argv[2]
os.makedirs(odir, exist_ok=True)
files = {}
for m in ALLOWED:
    with open(os.path.join(ROOT, "maps", m + ".map26"), "rb") as f:
        b = f.read()
    mp = decode.parse(b, 0, len(b), "Map")
    files[m] = (["".join(str(t) for t in r.get("tiles", [])) for r in mp["rows"]], mp)


def same(m, h):
    rows, mp = files[m]
    if rows == h["rows"]:
        return True
    # old-format pit map: the engine widens it by the pit width when it loads it (tools/replay/test_decode.py HeaderTest).
    # Check: every file row with the void tiles (5) inserted at pit.at equals the replay row; cores at x >= at shift by width.
    pit = mp.get("pit")
    if pit and h.get("pit") == pit and h.get("game_mode") == mp.get("game_mode", 0):
        at, w = pit.get("at", 0), pit["width"]
        widened = [r[:at] + "5" * w + r[at:] for r in rows]
        cores = sorted((c["id"], decode.team_name(c.get("team", 0)),
                        (lambda q: (q[0] + w, q[1]) if q[0] >= at else q)(decode._pos(c.get("position")))) for c in mp["cores"])
        return widened == h["rows"] and cores == sorted((c["id"], c["team"], tuple(c["pos"])) for c in h["cores"])
    return False
for n in range(1, 8):
    path = os.path.join(rdir, "%s_game_%d.replay26" % (MID, n))
    if not os.path.isfile(path):
        print("game %d: no replay" % n)
        continue
    # header first, without the full decode: only the Map message
    d = decode.decode(path)
    hits = [m for m in ALLOWED if same(m, d["header"])]
    print("game %d: header %dx%d matches %s (expected %s) -> %s; winner=%s cond=%s turns=%s" % (
        n, d["header"]["width"], d["header"]["height"], hits, EXPECT[n], "OK" if hits == [EXPECT[n]] else "MISMATCH",
        d["result"].get("winner"), d["result"].get("win_condition"), d["result"].get("turns")))
    if hits == [EXPECT[n]]:
        with open(os.path.join(odir, "game_%d.json" % n), "w") as f:
            json.dump(d, f)
