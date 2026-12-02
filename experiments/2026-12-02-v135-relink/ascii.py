"""ASCII board of one round of a replay. python3 -I ascii.py REPLAY ROUND SIDE [x0 y0 x1 y1]
Side's buildings upper case, the other side's lower case: C core, H harvester, ^>v< conveyor (side) / conveyor of the
other side shown as a,b,c,d (N,E,S,W), S splitter, X spike (x enemy), M mine, B barrier, T turret (sentinel/gunner),
L launcher, @ side's builder, & enemy builder. Map: # wall, ~ void, o Ti ore, v Voltium ore (lower case dot), . empty."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import graphfeat as G  # noqa: E402

ARW = {"north": "^", "east": ">", "south": "v", "west": "<"}
EARW = {"north": "a", "east": "b", "south": "c", "west": "d"}
K = {"harvester": "H", "splitter": "S", "spike": "X", "mine": "M", "barrier": "B", "sentinel": "T", "gunner": "G",
     "launcher": "L", "core": "C"}


def main():
    path, rr, side = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    box = [int(v) for v in sys.argv[4:8]] if len(sys.argv) >= 8 else None
    for st in G.iter_states(path):
        if st.r != rr:
            continue
        x0, y0, x1, y1 = box or (0, 0, st.w - 1, st.h - 1)
        print("    " + "".join(str(x % 10) for x in range(x0, x1 + 1)))
        for y in range(y0, y1 + 1):
            row = []
            for x in range(x0, x1 + 1):
                b = st.bld.get((x, y))
                bots = [e for tm in st.bots for e in st.bots[tm] if (e["x"], e["y"]) == (x, y)]
                if bots:
                    row.append("@" if bots[0]["team"] == side else "&")
                elif b:
                    mine = b["team"] == side
                    if b["kind"] == "conveyor":
                        row.append((ARW if mine else EARW).get(b["dir"], "?"))
                    else:
                        c = K.get(b["kind"], "?")
                        row.append(c if mine else c.lower())
                else:
                    e = st.env(x, y)
                    row.append({"1": "#", "5": "~", "2": "o", "4": ","}.get(e, "."))
            print("%3d %s" % (y, "".join(row)))
        break


if __name__ == "__main__":
    main()
