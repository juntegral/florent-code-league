"""How often does the guard have an intruder at all in our server losses of a cell? (v117 K5 input)
  python3 -I intr117.py REPLAY:SEAT [REPLAY:SEAT ...]
Intruder = an enemy builder within r2 100 of my core tile and on my side (Manhattan to my core + 2 <= to the enemy core),
zguard._ctx's test with the true positions (the guard sees only what my units see). Per game: rounds with >= 1 intruder,
the first such round, and the rounds with >= 2."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402


def main():
    tot = [0, 0, 0, 0]
    for a in sys.argv[1:]:
        rep, seat = a.rsplit(":", 1)
        rp = D.read_replay(rep)
        cores = {D.team_name(c.get("team", 0)): D._pos(c.get("position")) for c in rp["map"].get("cores", [])}
        th = "B" if seat == "A" else "A"
        c, ec = cores[seat], cores[th]
        pos = {}
        n1 = n2 = 0
        first = None
        R = 0
        for r, turn in enumerate(rp.get("turns", [])):
            R = r
            for u in turn.get("updates", []):
                if "place_entity" in u:
                    e = u["place_entity"]["entity"]
                    if D._kind_of(e) == "builder_bot" and D.team_name(e.get("team", 0)) == th:
                        pos[e["id"]] = D._pos(e.get("position"))
                elif "move_builder_bot" in u:
                    m = u["move_builder_bot"]
                    if m.get("id") in pos:
                        pos[m["id"]] = D._pos(m.get("to"))
                elif "remove_entity" in u:
                    pos.pop(u["remove_entity"].get("id", 0), None)
            k = 0
            for (x, y) in pos.values():
                if (x - c[0]) ** 2 + (y - c[1]) ** 2 <= 100 and \
                        abs(x - c[0]) + abs(y - c[1]) + 2 <= abs(x - ec[0]) + abs(y - ec[1]):
                    k += 1
            n1 += k >= 1
            n2 += k >= 2
            if k and first is None:
                first = r
        tot[0] += 1
        tot[1] += n1
        tot[2] += n2
        tot[3] += R + 1
        print("%s %s rounds %d intruder>=1 %d (first r%s) >=2 %d" % (os.path.basename(rep)[:18], seat, R + 1, n1, first, n2))
    print("ALL games %d rounds %d intruder>=1 %d >=2 %d" % (tot[0], tot[3], tot[1], tot[2]))


if __name__ == "__main__":
    main()
