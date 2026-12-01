"""Server replays (the scout loop's cache, outside the repo): unit-turn CPU on the ladder's machine, our side apart from
the opponents' (our side and version from ops/results.jsonl `games[].our_side`, `our_version`, and ops/scoreboard_rows.jsonl
`gid`, `seat`, `version`; match_info is not read).
For our side: turns >= 5 / 8 / 10 ms, tled turns, games with any, per our version; the slow turns' kind and round. Same
for opponents (all teams pooled). Only replays named <match_id>_game_<n>.replay26 found in the ledger are counted.
  python3 -I server_cpu.py REPLAY_DIR [MIN_VERSION]"""
import glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run

ROOT = run.ROOT
d = sys.argv[1]
vmin = int(sys.argv[2]) if len(sys.argv) > 2 else 0
side = {}
for l in open(ROOT + "/ops/results.jsonl"):
    m = json.loads(l)
    for g in m.get("games", []):
        if g.get("our_side"):
            side[(m["match_id"], g["n"])] = (g["our_side"], m.get("our_version"), g.get("map"))
for l in open(ROOT + "/ops/scoreboard_rows.jsonl"):
    g = json.loads(l)
    mm = re.match(r"(.+)_game_(\d+)$", g.get("gid") or "")
    v = g.get("version") or g.get("ver")
    if mm and g.get("seat") in ("A", "B") and isinstance(v, int):
        side.setdefault((mm.group(1), int(mm.group(2))), (g["seat"], v, g.get("map")))
stat = {}


def bump(key, al, team):
    s = stat.setdefault(key, {"games": 0, "turns": 0, "t5": 0, "t8": 0, "t10": 0, "tled": 0, "g8": 0, "gtle": 0, "max": 0,
                              "slow": []})
    mine = [x for x in al if x[1] == team]
    s["games"] += 1
    s["turns"] += len(mine)
    s["t5"] += sum(1 for x in mine if x[4] >= 5000)
    s["t8"] += sum(1 for x in mine if x[4] >= 8000)
    s["t10"] += sum(1 for x in mine if x[4] >= 10000)
    s["tled"] += sum(1 for x in mine if x[5])
    s["g8"] += any(x[4] >= 8000 for x in mine)
    s["gtle"] += any(x[5] for x in mine)
    s["max"] = max([s["max"]] + [x[4] for x in mine])
    s["slow"] += [(x[0], x[2], x[4]) for x in mine if x[4] >= 5000]


for rep in sorted(glob.glob(os.path.join(d, "*.replay26"))):
    mm = re.match(r"(.+)_game_(\d+)\.replay26$", os.path.basename(rep))
    if not mm or (mm.group(1), int(mm.group(2))) not in side:
        continue
    ours, ver, mp = side[(mm.group(1), int(mm.group(2)))]
    if ver is None or ver < vmin:
        continue
    try:
        dd, al = run.times(rep)
    except Exception:
        continue
    bump(("us", ver), al, ours)
    bump(("opp", None), al, "B" if ours == "A" else "A")
    for x in al:
        if x[1] == ours and x[4] >= 5000:
            print("slow us v%s %s r%d %s %d tled=%s" % (ver, mp, x[0], x[2], x[4], x[5]))
for k in sorted(stat, key=str):
    s = stat[k]
    print(k, {a: b for a, b in s.items() if a != "slow"}, "slow kinds",
          {kd: sum(1 for x in s["slow"] if x[1] == kd) for kd in set(x[1] for x in s["slow"])})
