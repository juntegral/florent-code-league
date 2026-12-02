"""v125 inventory: server hallands games (any two teams) with a replay in the scratch caches. Reads ops/cache/match_info
inside (never printed); writes games125.json rows {gid, A, B, verA, verB, winner, path}. Prints counts only.
  python3 -I inv125.py"""
import glob, json, os, sys
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
MI = [os.path.join(ROOT, "ops/cache/match_info"), "/home/user/florent-code-league/ops/cache/match_info"]
CACHES = glob.glob("/tmp/claude-0/*/*/scratchpad/florent/replays") + glob.glob("/tmp/claude-0/*/*/scratchpad/florent/hops")


def main():
    have = {}
    for d in CACHES:
        for f in os.listdir(d):
            if f.endswith(".replay26") and os.path.getsize(os.path.join(d, f)) > 0:
                have.setdefault(f[:-9], os.path.join(d, f))
    seen, rows, keys = set(), [], Counter()
    for d in MI:
        for f in glob.glob(os.path.join(d, "*.json")):
            try:
                j = json.load(open(f))
                m = j["match"]
            except Exception:
                continue
            mid = m.get("id") or os.path.basename(f)[:-5]
            for g in j.get("games", []):
                keys.update(g.keys())
                if g.get("mapName") != "hallands":
                    continue
                num = g.get("gameNumber", g.get("number", g.get("index")))
                gid = "%s_game_%s" % (mid, num)
                if gid in seen:
                    continue
                seen.add(gid)
                w = g.get("winnerTeamId", g.get("winnerId"))
                win = "A" if w == m.get("teamAId") else ("B" if w == m.get("teamBId") else None)
                rows.append({"gid": gid, "A": m.get("teamAName"), "B": m.get("teamBName"), "verA": m.get("teamAVersion"),
                             "verB": m.get("teamBVersion"), "winner": win, "path": have.get(gid),
                             "at": (g.get("createdAt") or "")[:16], "turns": g.get("turnsPlayed"), "wc": g.get("winCondition")})
    json.dump(rows, open(os.path.join(HERE, "games125.json"), "w"), indent=0)
    print("game keys:", sorted(keys))
    print(len(rows), "hallands games;", sum(1 for r in rows if r["path"]), "with replay")
    c = Counter((r["B"], bool(r["path"])) for r in rows)
    for k, v in sorted(c.items(), key=lambda kv: -kv[1])[:40]:
        print("seatB", k, v)


if __name__ == "__main__":
    main()
