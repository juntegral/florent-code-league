"""TF's own play from one decoded server game, as a per-builder script for the TFP puppet (tfp_main.py).
Per TF builder (in spawn order): birth (round, tile) and steps [round, op, ...]:
  move x y | throw x y (a path jump: a launcher threw it) | build kind x y dir | heal x y | attack x y | destroy x y
plus the launcher throws [round, lx, ly, fx, fy, tx, ty] and the TF seat / enemy core. Replays from the scout cache; the
game is picked by tfdecode.py's rule (latest version, our seat B, TF); held-out games refused; match_info never read.
  python3 -I mkscript.py MAP OUT.json"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT + "/tools/replay")
import decode
from holdout import Holdout
REP = "/tmp/claude-0/-home-user-florent-code-league/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent/replays"
MAP, OUT = sys.argv[1], sys.argv[2]
H = Holdout(ROOT)
best = None
for l in open(ROOT + "/ops/scoreboard_rows.jsonl"):
    r = json.loads(l)
    if r.get("map") != MAP or r["opp"] != "TF" or r["seat"] != "B":
        continue
    if H.why(r["match_id"], r["map"], r["opp_id"]):
        continue
    p = os.path.join(REP, "%s_game_%d.replay26" % (r["match_id"], r["game"]))
    if os.path.exists(p) and (best is None or r["version"] > best[0]):
        best = (r["version"], p, r["match_id"][:8], r["rounds"])
print("game v%d %s r%d" % (best[0], best[2], best[3]))
d = decode.decode(best[1], with_entities=True)
TM = "A"
life = d["lifetimes"]
life = {L["id"]: L for L in (life.values() if isinstance(life, dict) else life)}
ev = d["events"]
bots = sorted([L for L in life.values() if L["team"] == TM and L["kind"] == "builder_bot"], key=lambda L: (L["born"], L["id"]))


def pos_at(L, r):
    p = (L["x"], L["y"])
    for q in L.get("path", []):
        if q[0] > r:
            break
        p = (q[1], q[2])
    return p


places = {}
for e in ev:
    if e[1] == "place":
        places[(e[0], e[5], e[6], e[3])] = e
damaged = {(e[0], e[2]) for e in ev if e[1] == "damage"}
steps = {L["id"]: [] for L in bots}
throws = []
for L in bots:
    prev = (L["x"], L["y"])
    for q in L.get("path", []):
        r, x, y = q
        if abs(x - prev[0]) + abs(y - prev[1]) == 1:
            steps[L["id"]].append([r, "move", x, y])
        else:
            steps[L["id"]].append([r, "throw", x, y])
            la = [M for M in life.values() if M["team"] == TM and M["kind"] == "launcher" and M["born"] <= r
                  and (M["died"] is None or M["died"] >= r) and max(abs(M["x"] - prev[0]), abs(M["y"] - prev[1])) <= 1]
            if la:
                throws.append([r, la[0]["x"], la[0]["y"], prev[0], prev[1], x, y])
        prev = (x, y)
for e in ev:
    if e[1] in ("build_action", "heal", "attack") and e[2] in steps:
        r, tx, ty = e[0], e[6], e[7]
        if e[1] == "build_action":
            pe = places.get((r, tx, ty, TM))
            if not pe:
                continue
            k = pe[4]
            steps[e[2]].append([r, "build", k, tx, ty, (life[pe[2]]["dir"] or "")])
        else:
            steps[e[2]].append([r, e[1], tx, ty])
    if e[1] == "remove" and e[3] == TM and e[4] not in ("builder_bot", "core"):
        r = e[0]
        if (r, e[2]) in damaged or (r - 1, e[2]) in damaged:
            continue
        for L in bots:
            if L["born"] <= r and (L["died"] is None or L["died"] >= r):
                bx, by = pos_at(L, r)
                if abs(bx - e[5]) + abs(by - e[6]) == 1:
                    steps[L["id"]].append([r, "destroy", e[5], e[6]])
                    break
ORD = {"destroy": 0, "build": 1, "heal": 1, "attack": 1, "move": 2, "throw": 2}
cores = {c["team"]: c["pos"] for c in d["header"]["cores"]}
out = {"map": MAP, "team": TM, "E": cores["B"], "own": cores["A"], "src": best[2], "rounds": best[3],
       "bots": [{"born": [L["born"], L["x"], L["y"]], "steps": sorted(steps[L["id"]], key=lambda s: (s[0], ORD[s[1]]))} for L in bots],
       "throws": throws}
json.dump(out, open(OUT, "w"))
for i, b in enumerate(out["bots"]):
    bs = [s for s in b["steps"] if s[1] == "build"]
    print(i, b["born"], "steps", len(b["steps"]), "builds", " ".join("r%d%s(%d,%d)%s" % (s[0], s[2][:4], s[3], s[4], s[5][:2]) for s in bs)[:400])
print("throws", throws)
