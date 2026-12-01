"""TF / O(1) core-kill wins on the close-core maps (held-out games refused): the winner's builds to RMAX relative to the cores, first core damage and its shooters. Decoded JSON cache in scratch.
  python3 -I tf_opens.py MAP[,MAP] TEAM[,TEAM] [RMAX]"""
import json, os, sys, collections
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, ROOT + "/tools/replay")
sys.path.insert(0, ROOT + "/experiments/2026-11-29-map-plans")
import decode
from holdout import Holdout
from common_mp import US
H = Holdout(ROOT)
OUT = "/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/v64/dec"
os.makedirs(OUT, exist_ok=True)
maps = sys.argv[1].split(",")
teams = sys.argv[2].split(",")
RMAX = int(sys.argv[3]) if len(sys.argv) > 3 else 60
rows = [json.loads(l) for l in open(ROOT + "/experiments/2026-11-29-map-plans/games_index.jsonl")]
for r in rows:
    if r['map'] not in maps or not r['winner_side'] or r['win_condition'] != 'core_destroyed':
        continue
    w = r['winner_side']; l = 'B' if w == 'A' else 'A'
    if r[w]['name'] not in teams:
        continue
    if not (r['replay'] and os.path.exists(r['replay'])):
        continue
    why = H.why(r.get("match_id"), r["map"], r[w]["id"]) if hasattr(H, 'why') else None
    try:
        why2 = H.why(r.get("match_id"), r["map"], r[l]["id"])
    except Exception:
        why2 = None
    if why or why2:
        print("HELD", r['map'], why, why2); continue
    cp = os.path.join(OUT, os.path.basename(r['replay']) + ".json")
    if os.path.exists(cp):
        d = json.load(open(cp))
    else:
        d = decode.decode(r['replay'])
        json.dump({"header": d["header"], "events": d["events"], "result": d["result"],
                   "rounds": [{k: v for k, v in x.items()} for x in d["rounds"]]}, open(cp, "w"))
    hd = d["header"]
    cores = {c["team"]: tuple(c["pos"]) for c in hd["cores"]}
    print("== %s %s(%s) beat %s(%s) r%d seat %s  coreW %s coreL %s  %dx%d" % (
        r['map'], r[w]['name'], w, r[l]['name'], l, r['rounds'], w, cores[w], cores[l], hd['width'], hd['height']))
    cl = cores[l]; cw = cores[w]
    first = None
    lines = []
    for e in d["events"]:
        rr = e[0]
        if e[1] == "damage" and e[4] == "core" and e[3] == l and first is None:
            first = rr
        if rr > RMAX:
            continue
        if e[1] == "place" and e[3] == w and e[4] not in ("builder_bot",):
            x, y = e[5], e[6]
            dl = max(abs(x - cl[0]), abs(y - cl[1]))
            if dl <= 8 or e[4] in ("gunner", "sentinel", "launcher", "spike", "barrier", "mine"):
                lines.append("r%d %s(%d,%d) dL%d" % (rr, e[4][:4], x, y, dl))
        if e[1] == "place" and e[3] == w and e[4] == "builder_bot":
            lines.append("r%d BOT(%d,%d)" % (rr, e[5], e[6]))
    # first-core-damage shooters
    sh = []
    for e in d["events"]:
        if e[1] == "fire" and e[2] == w and first is not None and first - 2 <= e[0] <= first + 4:
            sh.append("r%d %s@(%d,%d)->(%d,%d)" % (e[0], e[3], e[4], e[5], e[6], e[7]))
        if e[1] == "attack" and e[3] == w and first is not None and first - 2 <= e[0] <= first + 4:
            sh.append("r%d botatk@(%d,%d)->(%d,%d)" % (e[0], e[4], e[5], e[6], e[7]))
    print("  first core dmg r%s; shooters: %s" % (first, " ".join(sh[:8])))
    print("  " + " | ".join(lines[:60]))
