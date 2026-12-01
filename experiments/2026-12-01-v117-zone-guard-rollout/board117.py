"""Board snapshots of a local replay around one seat's core (diagnosis of the guard's line blocking, v117).
  python3 -I board117.py REPLAY SEAT R1 [R2 ...] [--box x0,y0,x1,y1] [--dl]
Per round R: the tiles (terrain '#' wall, 'o' Ti ore, 'v' Voltium ore, '_' pit; '.' empty) with standing buildings
(ours upper case, theirs lower: K core, H harvester, C conveyor (><^v by its facing), S splitter, P spike, M mine,
T sentinel, G gunner, L launcher, B barrier) and builders (ours '@', theirs '&'). --dl prints our DL guard.zone lines
and the round each of our harvesters / conveyors died."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402

KCH = {"core": "K", "harvester": "H", "conveyor": "C", "splitter": "S", "spike": "P", "mine": "M", "sentinel": "T",
       "gunner": "G", "launcher": "L", "barrier": "B", "builder_bot": "@"}
DCH = {"north": "^", "south": "v", "east": ">", "west": "<", "N": "^", "S": "v", "E": ">", "W": "<"}
TER = {"0": ".", "1": "#", "2": "o", "3": "_", "4": "v", "5": "#"}


def main():
    rep, seat = sys.argv[1], sys.argv[2]
    rs = [int(a) for a in sys.argv[3:] if a.isdigit()]
    box = None
    if "--box" in sys.argv:
        box = [int(v) for v in sys.argv[sys.argv.index("--box") + 1].split(",")]
    d = D.decode(rep, with_entities=True)
    h = d["header"]
    W, H = h["width"], h["height"]
    x0, y0, x1, y1 = box if box else (0, 0, W - 1, H - 1)
    life = d["lifetimes"]
    if "--dl" in sys.argv:
        for e in d["events"]:
            if e[1] in ("stdout", "stdout_error") and e[3] == seat:
                for ln in e[5].splitlines():
                    if ln.startswith("DL guard.zone"):
                        print("r%d %s" % (e[0], ln))
        for e in life:
            if e["team"] == seat and e["kind"] in ("harvester", "conveyor", "splitter") and e["died"] is not None:
                print("died r%d %s (%d,%d) born r%d" % (e["died"], e["kind"], e["x"], e["y"], e["born"]))
    for R in rs:
        g = [[TER.get(h["rows"][y][x], "?") for x in range(W)] for y in range(H)]
        for e in life:
            if e["born"] <= R and (e["died"] is None or e["died"] > R):
                x, y = (e["x"], e["y"]) if e["kind"] != "builder_bot" else (e["x"], e["y"])
                if e["kind"] == "builder_bot":
                    continue
                ch = KCH.get(e["kind"], "?")
                if e["kind"] == "conveyor" and e.get("dir"):
                    ch = DCH.get(e["dir"], "C")
                    ch = ch if e["team"] == seat else ch.lower() if ch.isalpha() else {"<": "{", ">": "}", "^": "'", "v": ","}[ch]
                elif e["team"] != seat:
                    ch = ch.lower()
                if e["kind"] == "core":
                    for dx in (0, 1):
                        for dy in (0, 1):
                            g[y + dy][x + dx] = ch
                else:
                    g[y][x] = ch
        print("round %d (seat %s; ours upper, theirs lower; enemy belt { } ' ,)" % (R, seat))
        print("    " + "".join(str(x % 10) for x in range(x0, x1 + 1)))
        for y in range(y0, y1 + 1):
            print("%3d " % y + "".join(g[y][x0:x1 + 1]))


if __name__ == "__main__":
    main()
