"""Did the guard's spikes / mines sit where the base game laid its line? (v117 diagnosis)
  python3 -I onbase117.py ARM_REPLAY BASE_REPLAY SEAT
For each guard spike / mine of the arm game (DL guard.zone spike / mine at=x,y): the base game's buildings of ours on that
tile and on its 4 neighbours (kind, born, died), so a guard tile on the base's later line shows up."""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402


def main():
    arm, base, seat = sys.argv[1], sys.argv[2], sys.argv[3]
    da = D.decode(arm, with_entities=True)
    db = D.decode(base, with_entities=True)
    g = []
    for e in da["events"]:
        if e[1] in ("stdout", "stdout_error") and e[3] == seat:
            for ln in e[5].splitlines():
                m = re.match(r"DL guard.zone (spike|mine) .* at=(\d+),(\d+)", ln)
                if m:
                    g.append((e[0], m.group(1), int(m.group(2)), int(m.group(3))))
    for (r, k, x, y) in g:
        on = [(b["kind"], b["born"], b["died"]) for b in db["lifetimes"]
              if b["team"] == seat and (b["x"], b["y"]) == (x, y) and b["kind"] != "builder_bot"]
        nb = [(b["kind"], b["x"], b["y"], b["born"]) for b in db["lifetimes"]
              if b["team"] == seat and abs(b["x"] - x) + abs(b["y"] - y) == 1 and b["kind"] in ("conveyor", "splitter", "harvester")]
        print("r%d %s (%d,%d): base on tile %s | base line beside %s" % (r, k, x, y, on or "-", nb or "-"))


if __name__ == "__main__":
    main()
