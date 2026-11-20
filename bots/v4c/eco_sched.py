"""An observed build order for a known economy map (docs/decisions.md 2026-11-19 판정 3: observed moves, not code),
played round by round. The table (eco_sched_data.py) is in the coordinates of the seat it was taken from; the other
seat gets it through the map's symmetry (oresund: mirror left-right, `sym` 1 as in eco_script.py). If an action cannot
be made the caller drops the table and goes on with the plan logic (eco_script.py)."""
from fcode import Direction

from eco_sched_data import SCHED

DIR = {"north": Direction.NORTH, "south": Direction.SOUTH, "east": Direction.EAST, "west": Direction.WEST}
FLIP = {"east": "west", "west": "east", "north": "north", "south": "south", None: None}


def match(name, W, H, core):
    """The table for this board and my seat, or None. name: the matched eco_script plan's name."""
    s = SCHED
    if name != s["name"] or W != s["W"] or H != s["H"]:
        return None
    cx, cy = s["team_core"]
    if tuple(core) == (cx, cy):
        mir = False
    elif s["sym"] == 1 and tuple(core) == (W - 2 - cx, cy):
        mir = True
    else:
        return None

    def tx(x):
        return W - 1 - x if mir else x

    spawns = [(r, tx(x), y) for r, x, y in s["spawns"]]
    acts = {}
    for k, lst in s["acts"].items():
        byr = {}
        for a in lst:
            if a[0] == "m":
                byr.setdefault(a[1], []).append(("m", tx(a[2]), a[3]))
            elif a[0] == "b":
                d = FLIP[a[5]] if mir else a[5]
                byr.setdefault(a[1], []).append(("b", a[2], tx(a[3]), a[4], DIR.get(d)))
            elif a[0] == "d":
                byr.setdefault(a[1], []).append(("d", tx(a[2]), a[3]))
            elif a[0] == "p":
                for r in range(a[1], a[2] + 1):
                    byr.setdefault(r, []).append(("p", tx(a[3]), a[4]))
        acts[k] = byr
    return {"spawns": spawns, "deaths": list(s["deaths"]), "acts": acts}
