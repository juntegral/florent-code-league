"""Our server games vs Clankers (ops/scoreboard_rows.jsonl; held-out refused): why strike.finish rarely fires.
Per game: our ammo / Voltium / Ti stock at r60-300, our first building within Chebyshev 4 of the enemy core, DL marks
(strike.finish / raid) from the replay stdout, Clankers' units by r60 and their turrets.
  python3 -I ourgames.py [MINVER]"""
import json, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, ROOT + "/tools/replay")
import decode
from holdout import Holdout
H = Holdout(ROOT)
SCR = "/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad"
REP = "/tmp/claude-0/-home-user-florent-code-league/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent/replays"
OUT = SCR + "/v69/dec"
os.makedirs(OUT, exist_ok=True)
MINV = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 46


def load(p):
    cp = os.path.join(OUT, os.path.basename(p) + ".json")
    if os.path.exists(cp):
        return json.load(open(cp))
    d = decode.decode(p)
    d = {"header": d["header"], "events": d["events"], "rounds": d["rounds"]}
    json.dump(d, open(cp, "w"))
    return d


def cheb(x, y, c):
    return max(max(c[0] - x, 0, x - c[0] - 1), max(c[1] - y, 0, y - c[1] - 1))


def team(row, t):
    return row.get(t) or row.get("teams", {}).get(t) or {}


if __name__ == "__main__":
    seen = set()
    for l in open(ROOT + "/ops/scoreboard_rows.jsonl"):
        r = json.loads(l)
        if not str(r.get("opp", "")).startswith("Clank") or (r.get("version") or 0) < MINV:
            continue
        if r["gid"] in seen:
            continue
        seen.add(r["gid"])
        try:
            held = H.why(r["match_id"], r["map"], r["opp_id"])
        except Exception:
            held = None
        if held:
            print("HELD", r["map"])
            continue
        p = os.path.join(REP, "%s_game_%d.replay26" % (r["match_id"], r["game"]))
        if not os.path.exists(p):
            print("NOREPLAY", r["map"], r["version"])
            continue
        d = load(p)
        us = r["seat"]
        th = "B" if us == "A" else "A"
        cores = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
        en = cores[th]
        rd = d["rounds"]
        line = []
        for k in (60, 100, 200, 300):
            if k <= len(rd):
                s = team(rd[k - 1], us)
                line.append("r%d ti%s am%s v%s/%s" % (k, s.get("titanium"), s.get("ammo"), s.get("voltium"),
                                                      s.get("voltium_collected")))
        near = None
        for e in d["events"]:
            if e[1] == "place" and e[3] == us and cheb(e[5], e[6], en) <= 4:
                near = (e[0], e[4], e[5], e[6])
                break
        marks = {}
        for e in d["events"]:
            if e[1] == "stdout" and e[3] == us:
                s = e[5]
                for w in ("strike.finish", "raid.off", "raid.ferry", "siege"):
                    if w in s:
                        k2 = " ".join(s.split()[:4])
                        if k2 not in marks:
                            marks[k2] = e[0]
        cl = {}
        for e in d["events"]:
            if e[0] > 60:
                break
            if e[1] == "place" and e[3] == th:
                cl[e[4][:5]] = cl.get(e[4][:5], 0) + 1
        tur = [e[0] for e in d["events"] if e[1] == "place" and e[3] == th and e[4] in ("sentinel", "gunner")]
        print("== v%s %s us=%s %s r%d %s | %s | ours<=4 of theirs %s | Cl r60 %s | Cl turrets %d" % (
            r["version"], r["map"], us, "W" if r["result"] else "L", r["rounds"], r["cond"], " ".join(line), near,
            cl, len(tur)))
        if marks:
            print("   marks", sorted(marks.items(), key=lambda x: x[1])[:10])
