"""v89 server table: dovre (31x31, cores (2,2)/(27,27)) games (S/games.txt + S/dec/<m>_game_<g>.json from tools/replay/decode.py --entities).
Per game: how it ends (core kill round / Ti race margin), the first hits on our core and the enemy turrets near it,
Ti collected and alive Ti harvesters us/them at r50/r100/r200/r300/r500/end, who holds each Ti ore (first builder, round,
holder at r100/r300), our first harvesters (the opening), enemy spikes / launchers on our half, and starvation (rounds
from r100 on with no Ti income, our longest no-income streak).
  python3 -I srv88.py S [--ores]"""
import collections
import json
import sys

S = sys.argv[1]
ORES = "--ores" in sys.argv
TURRET = ("sentinel", "gunner", "spike", "launcher", "bomber", "mortar")
for ln in open(S + "/games.txt"):
    m, g, us, opp, ver, res, rounds = ln.split()[:7]
    d = json.load(open("%s/dec/%s_game_%s.json" % (S, m, g)))
    th = "B" if us == "A" else "A"
    rows = d["header"]["rows"]
    ti = sorted((x, y) for y, row in enumerate(rows) for x, c in enumerate(row) if c == "2")
    R = d["rounds"]
    L = d["lifetimes"]
    nR = len(R) - 1
    core = {e["team"]: (e["x"], e["y"]) for e in L if e["kind"] == "core"}
    mine_half = (lambda x, y: x + y < 29) if us == "A" else (lambda x, y: x + y > 29)

    def alive(t, kind, r, where=None):
        return [e for e in L if e["team"] == t and e["kind"] == kind and e["born"] <= r and (e["died"] is None or e["died"] > r)
                and (where is None or where(e))]

    tiw = lambda e: (e["x"], e["y"]) in set(ti)
    pts = [50, 100, 200, 300, 500, nR]
    col = lambda t, r: R[min(r, nR)][t]["titanium_collected"]
    print("== %s v%s %s_g%s seat %s %s r%s %s" % (opp, ver, m[:8], g, us, "W" if res.startswith("1") else "L", rounds,
                                                 d["result"].get("win_condition", "")))
    print("  Ti col us/them " + " ".join("r%d %d/%d" % (r, col(us, r), col(th, r)) for r in pts) +
          " | margin(them-us) %d" % (col(th, nR) - col(us, nR)))
    print("  Ti harv alive us/them " + " ".join("r%d %d/%d" % (r, len(alive(us, "harvester", r, tiw)),
                                                                 len(alive(th, "harvester", r, tiw))) for r in pts))
    # our core hits
    hp = [R[r][us]["core_hp"] for r in range(nR + 1)]
    first_hit = next((r for r in range(1, nR + 1) if hp[r] < hp[r - 1]), None)
    print("  our core first hit r%s hp r100 %d r200 %d end %d | their core end %d" % (
        first_hit, hp[min(100, nR)], hp[min(200, nR)], hp[nR], R[nR][th]["core_hp"]))
    cx, cy = core[us]
    near = sorted((e["born"], e["kind"], e["x"], e["y"], e["died"]) for e in L if e["team"] == th and e["kind"] in TURRET
                  and max(abs(e["x"] - cx), abs(e["y"] - cy)) <= 7)
    print("  enemy turrets within 7 of our core (born kind x y died): %s" % near[:8])
    # ores
    own = []
    for (x, y) in ti:
        hs = sorted(((e["born"], e["team"], e["died"]) for e in L if e["kind"] == "harvester" and (e["x"], e["y"]) == (x, y)), key=lambda t: t[:2])
        holder = lambda r: "".join(sorted({t for b, t, dd in hs if b <= r and (dd is None or dd > r)})) or "-"
        first = ("%s@r%d" % (hs[0][1], hs[0][0])) if hs else "never"
        own.append("(%d,%d)%s %s r100:%s r300:%s" % (x, y, "u" if mine_half(x, y) else "t", first, holder(100), holder(300)))
    if ORES:
        print("  ores: " + " | ".join(own))
    else:
        print("  ores first: " + " ".join(o.split(" r100")[0] for o in own))
    ours = sorted((e["born"], e["x"], e["y"]) for e in L if e["team"] == us and e["kind"] == "harvester")
    print("  our first harvesters: %s" % ours[:7])
    theirs = sorted((e["born"], e["x"], e["y"]) for e in L if e["team"] == th and e["kind"] == "harvester")
    print("  their first harvesters: %s" % theirs[:7])
    esp = [e for e in L if e["team"] == th and e["kind"] == "spike" and mine_half(e["x"], e["y"])]
    elau = [e for e in L if e["team"] == th and e["kind"] == "launcher"]
    our_sp = [e for e in L if e["team"] == us and e["kind"] == "spike" and not mine_half(e["x"], e["y"])]
    print("  their spikes on our half %d (first r%s) launchers %d | our spikes on their half %d | builders max us/them %d/%d" % (
        len(esp), min([e["born"] for e in esp], default=None), len(elau), len(our_sp),
        max(R[r][us]["kinds"].get("builder_bot", 0) for r in range(nR + 1)),
        max(R[r][th]["kinds"].get("builder_bot", 0) for r in range(nR + 1))))
    # starvation: from r100, rounds with no Ti income, longest streak
    streak = best = zero = 0
    start = None
    for r in range(101, nR + 1):
        if col(us, r) == col(us, r - 1):
            zero += 1
            streak += 1
            if streak > best:
                best, start = streak, r - streak + 1
        else:
            streak = 0
    print("  starve: no-income rounds r100-end %d/%d, longest %d from r%s | stock r200 %d r500 %d" % (
        zero, max(nR - 100, 0), best, start, R[min(200, nR)][us]["titanium"], R[min(500, nR)][us]["titanium"]))
