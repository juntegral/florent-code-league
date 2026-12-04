"""After each DEF.hop mark (D-hop): the same bot's next DEF / HOP lines within 20 rounds (a
defence action mark: side spike / spike / hit; landed / gave up) - did the hop end in the defence action it was for?
  python3 -I hopafter.py REPLAY...
(seat from the file name: <map>_<A|B>_<opp>_<seed>.r26)"""
import collections
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
from decode import decode, read_replay  # noqa: E402


ACT = ("DEF.side_spike", "DEF.spike", "DEF.hit", "DEF.bot_spike", "DEF.wallspike", "DEF.wallhit", "DEF.inlet_spike")


def main():
    tot = collections.Counter()
    for p in sys.argv[1:]:
        seat = os.path.basename(p).split("_")[-3]
        d = decode(p, with_entities=True)
        ids = {lf["id"] for lf in d["lifetimes"] if lf["team"] == seat}
        lines = collections.defaultdict(list)
        for r, turn in enumerate(read_replay(p).get("turns", [])):
            for u in turn.get("updates", []):
                bo = u.get("bot_output")
                if bo and bo.get("id") in ids and bo.get("stdout"):
                    lines[bo["id"]] += [(r, x) for x in bo["stdout"].splitlines() if x.startswith("DL ")]
        for i, ls in lines.items():
            for r, x in ls:
                if "DEF.hop" not in x:
                    continue
                nxt = [y.split(" ", 3)[3][:60] for rr, y in ls if r < rr <= r + 20 and ("DEF." in y or "HOP" in y)][:3]
                tot["hops"] += 1
                tags = [y.split()[3] for rr, y in ls if r < rr <= r + 20]
                tot["acted"] += any(t in ACT for t in tags)
                tot["landed"] += "HOP.land" in tags
                tot["giveup"] += "HOP.giveup" in tags
                print(os.path.basename(p), r, x.split(" ", 4)[4][:64], "| next:", nxt)
    print("TOTAL", dict(tot))


main()
