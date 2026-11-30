"""Our server games on fano / tjorn / lofoten, versions 46-49 (ops/scoreboard_rows.jsonl; held-out refused): Ti race margins,
first core damage and its shooters, the opponent's and our builds to RMAX. Decoded JSON cache in scratch.
  python3 -I losses.py MAP[,MAP] [RMAX] [OPP]"""
import json, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, ROOT + "/tools/replay")
import decode
from holdout import Holdout
H = Holdout(ROOT)
SCR = "/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad"
REP = "/tmp/claude-0/-home-user-florent-code-league/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent/replays"
OUT = SCR + "/v68/dec"
os.makedirs(OUT, exist_ok=True)
maps = sys.argv[1].split(",")
RMAX = int(sys.argv[2]) if len(sys.argv) > 2 else 60
OPP = sys.argv[3] if len(sys.argv) > 3 else None
seen = set()
for l in open(ROOT + "/ops/scoreboard_rows.jsonl"):
    r = json.loads(l)
    if r.get("map") not in maps or not 46 <= (r.get("version") or 0) <= 49 or (OPP and r["opp"] != OPP):
        continue
    key = (r["map"], r["opp"], r["seat"], r["rounds"], r["result"], r.get("first_core_damage_r"))
    if key in seen:
        continue
    seen.add(key)
    try:
        held = H.why(r["match_id"], r["map"], r["opp_id"])
    except Exception:
        held = None
    if held:
        print("HELD", key)
        continue
    p = os.path.join(REP, "%s_game_%d.replay26" % (r["match_id"], r["game"]))
    if not os.path.exists(p):
        print("NOREPLAY", key)
        continue
    cp = os.path.join(OUT, os.path.basename(p) + ".json")
    if os.path.exists(cp):
        d = json.load(open(cp))
    else:
        d = decode.decode(p)
        json.dump({"header": d["header"], "events": d["events"], "rounds": d["rounds"]}, open(cp, "w"))
    us = r["seat"]
    th = "B" if us == "A" else "A"
    cores = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
    rd = d["rounds"]

    def ti(t, k):
        x = rd[min(k, len(rd)) - 1]
        v = x.get(t) or x.get("teams", {}).get(t) or {}
        return v.get("titanium_collected"), v.get("titanium")
    print("== %s v%d %s us=%s %s r%d %s fcd=%s coreUs %s coreThem %s" % (
        r["map"], r["version"], r["opp"], us, "W" if r["result"] else "L", r["rounds"], r["cond"],
        r.get("first_core_damage_r"), cores[us], cores[th]))
    print("  Ti collected (us/them) " + " ".join(
        "r%d %s/%s" % (k, ti(us, k)[0], ti(th, k)[0]) for k in (60, 100, 200, 500, 1000) if k <= len(rd)))
    first = None
    for e in d["events"]:
        if e[1] == "damage" and e[4] == "core" and e[3] == us:
            first = e[0]
            break
    sh = []
    for e in d["events"]:
        if first is not None and first - 1 <= e[0] <= first + 3:
            if e[1] == "fire" and e[2] == th:
                sh.append("r%d %s@(%d,%d)->(%d,%d)" % tuple(e[i] for i in (0, 3, 4, 5, 6, 7)))
            if e[1] == "attack" and e[3] == th:
                sh.append("r%d botatk@(%d,%d)" % (e[0], e[4], e[5]))
    print("  first core dmg r%s: %s" % (first, " ".join(sh[:6])))
    for t, nm in ((th, "THEM"), (us, "US")):
        c = cores[us]
        ls = []
        for e in d["events"]:
            if e[0] > RMAX:
                break
            if e[1] == "place" and e[3] == t:
                x, y = e[5], e[6]
                ls.append("r%d %s(%d,%d)%s" % (e[0], e[4][:4], x, y,
                                               "" if e[4] == "builder_bot" else "d%d" % max(abs(x - c[0]), abs(y - c[1]))))
        print("  %s: %s" % (nm, " ".join(ls)))
