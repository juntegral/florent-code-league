"""v115: our economy numbers from puppet-game replays named <cell>_<bot>_s<seed>.replay26 (gauntlet run.py), cell =
tf69_<map>_<our seat>: h5 / h10 (first round with >= 5 / >= 10 harvesters standing), collected Ti r100 / r200 / end.
  python3 -I repmetrics.py REPDIR [REPDIR ...]"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import decode  # noqa: E402

for rd in sys.argv[1:]:
    for f in sorted(os.listdir(rd)):
        seat = f.split("_")[2]
        d = decode.decode(os.path.join(rd, f))
        rows = d["rounds"]
        h5 = h10 = None
        for row in rows:
            n = row[seat]["kinds"].get("harvester", 0)
            if h5 is None and n >= 5:
                h5 = row["r"]
            if h10 is None and n >= 10:
                h10 = row["r"]
        g = lambda r: rows[min(r, len(rows) - 1)][seat]["titanium_collected"]  # noqa: E731
        print(os.path.basename(rd), f, "h5", h5, "h10", h10, "ti100", g(100), "ti200", g(200), "end", g(1000),
              "turns", len(rows) - 1, "winner", d["result"].get("winner"))
