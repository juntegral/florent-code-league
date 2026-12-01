"""python3 -I others_rows.py SCRATCH_OTHERS_DIR -> games_others.json (rows of others_pick.py whose replay was downloaded,
with the scratch path). The replays are deleted after extract.py has read them; the rows keep the path only as a record."""
import json, os, sys
D = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
rows = json.load(open(os.path.join(D, "rows.json")))
out = []
for r in rows:
    p = os.path.join(D, "dl", r["gid"] + ".replay26")
    if os.path.exists(p) and os.path.getsize(p) > 0:
        out.append(dict(r, path=p))
json.dump(out, open(os.path.join(HERE, "games_others.json"), "w"))
print(len(out), "rows", len({r["gid"] for r in out}), "games")
