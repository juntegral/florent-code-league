"""TF builder production study (docs/build-v16-2026-12-02.md econ section): for TF's side of server replays, when it
spawns builders, when they leave, and what the board offered at that moment.

  python3 -I experiments/2026-12-02-v16/tf_builders.py REPLAY_LIST [--per 3] [--maps a,b] [--rows ops/scoreboard_rows.jsonl]

REPLAY_LIST: a file of replay paths (`find /tmp/claude-0 -name "*_game_*.replay26"`); games are those of
ops/scoreboard_rows.jsonl with opp == "TF", newest first, at most --per per (map, TF seat).
One line per game: map, TF seat, pit (crossable or not), Ti ores on TF's half / whole map, spawn rounds (with TF stock
at each spawn), builder ends (s = removed with no damage that round or the round before = self-destruct, k = killed),
harvesters standing r50 / r100 / r200, the last spawn of the opening (first gap > 5 rounds), alive builders at
r25 / r50 / r100 / r200, scale at r50 / r100 from the alive entities (conveyor/splitter/barrier/mine +1, harvester +5,
launcher/spike +10, builder/gunner/sentinel +20), Ti collected r100 / r1000 and the result."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402

W = {'conveyor': 1, 'splitter': 1, 'barrier': 1, 'mine': 1, 'harvester': 5, 'launcher': 10, 'spike': 10,
     'builder_bot': 20, 'gunner': 20, 'sentinel': 20}
args = sys.argv[1:]
per = int(args[args.index("--per") + 1]) if "--per" in args else 3
maps = set(args[args.index("--maps") + 1].split(",")) if "--maps" in args else None
idx = {os.path.basename(p).replace(".replay26", ""): p for p in open(args[0]).read().split()}
rp = args[args.index("--rows") + 1] if "--rows" in args else os.path.join(ROOT, "ops", "scoreboard_rows.jsonl")
rows = [json.loads(ln) for ln in open(rp)]
rows = [r for r in rows if r.get("opp") == "TF" and r["gid"] in idx and (maps is None or r["map"] in maps)]
rows.sort(key=lambda r: (r["map"], -(r.get("ver") or 0)))
seen = {}
for r in rows:
    tf = "B" if r["seat"] == "A" else "A"
    k = (r["map"], tf)
    if seen.get(k, 0) >= per:
        continue
    seen[k] = seen.get(k, 0) + 1
    d = decode.decode(idx[r["gid"]])
    h = d["header"]
    rs = d["rounds"]
    cores = {c["team"]: c["pos"] for c in h["cores"]}
    me, op = cores[tf], cores["B" if tf == "A" else "A"]
    nti = nhalf = 0
    for y, row in enumerate(h["rows"]):
        for x, c in enumerate(row):
            if c == "2":
                nti += 1
                if (x - me[0]) ** 2 + (y - me[1]) ** 2 < (x - op[0]) ** 2 + (y - op[1]) ** 2:
                    nhalf += 1
    spawns, ends = [], []
    dmg_r = {}
    for e in d["events"]:
        if e[1] == "damage":
            dmg_r[e[2]] = e[0]
        elif e[1] == "place" and e[3] == tf and e[4] == "builder_bot":
            spawns.append((e[0], rs[max(0, e[0] - 1)][tf]["titanium"] if e[0] > 0 else 500))
        elif e[1] == "remove" and e[3] == tf and e[4] == "builder_bot":
            ends.append("%d%s" % (e[0], "k" if dmg_r.get(e[2], -9) >= e[0] - 1 else "s"))
    sp = [s[0] for s in spawns]
    op_end = sp[0] if sp else None
    for a, b in zip(sp, sp[1:]):
        if b - a > 5:
            break
        op_end = b

    def at(c, f):
        return f(rs[c][tf]) if c < len(rs) else None

    def scale(t):
        return 100 + sum(W.get(k2, 0) * v for k2, v in t["kinds"].items())

    pit = h.get("pit")
    print("%-10s %s pit=%s ti_ore=%d/%d spawns=%s ends=%s open_last=r%s alive=%s harv=%s scale=%s col=%s/%s %s" % (
        r["map"], tf, ("none" if not pit else str(pit)), nhalf, nti,
        ",".join("r%d@%d" % s for s in spawns), ",".join(ends), op_end,
        "/".join(str(at(c, lambda t: t["kinds"].get("builder_bot", 0))) for c in (25, 50, 100, 200)),
        "/".join(str(at(c, lambda t: t["kinds"].get("harvester", 0))) for c in (50, 100, 200)),
        "/".join(str(at(c, scale)) for c in (50, 100)),
        at(100, lambda t: t["titanium_collected"]), rs[-1][tf]["titanium_collected"],
        "TFwin" if d["result"]["winner"] == tf else "TFloss"))
