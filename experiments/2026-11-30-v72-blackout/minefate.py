"""Do the attackers (Clankers / Coreflood) clear the victim's mines or step on them? Over the games of blk.py:
victim mines placed, mine events (a bot stepped on one), victim mines hit by attacks (damage events, 2 each).
  python3 -I minefate.py MAPS ours|VICTIM"""
import collections, sys, os
sys.argv = [sys.argv[0], sys.argv[1], sys.argv[2], "8", "1000"]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    import blk  # noqa: E402  (runs its aggregate; output dropped)
tot = collections.Counter()
for m, vs, at, opp, won, p in blk.games():
    d = blk.load(p)
    ids = {e[2] for e in d["events"] if e[1] == "place" and e[3] == vs and e[4] == "mine"}
    vict = {lf["id"]: lf["team"] for lf in d["lifetimes"]}
    c = collections.Counter()
    c["placed"] = len(ids)
    for e in d["events"]:
        if e[1] == "mine" and e[2] in ids:
            c["stepped_" + str(vict.get(e[3]))] += 1
        elif e[1] == "damage" and e[3] == vs and e[4] == "mine":
            c["hit"] += 1
    tot.update(c)
    print(m, vs, opp, os.path.basename(p)[:8], dict(c))
print("total", dict(tot))
