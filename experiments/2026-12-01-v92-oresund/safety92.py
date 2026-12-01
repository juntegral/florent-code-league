"""v92 paired safety games (copy of v90 safety90.py: oresund in place of inari/varanger, other maps seed 1): for each bot folder given (the baseline first), the same games: vs the V75 mirror (UPDIR/v75
of the baseline), RUSHT and CUTT on inari / varanger (both seats, seeds 1-6) and vs RUSHT on three other maps (both seats,
seeds 1-2).  One JSON line per game: bot, map, opp, seat, seed, winner, cond, the three tiebreak numbers both sides,
our tracebacks / timeouts.
  python3 -I safety90.py OUT.jsonl SCR MIRROR_DIR OPP_UPDIR BOTDIR [BOTDIR ...] [--par 3]"""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
FCODE = "/home/user/florent-code-league/.venv/bin/fcode"
MAPS = "/home/user/florent-code-league/maps"
args = [x for x in sys.argv[1:]]
par = 3
if "--par" in args:
    i = args.index("--par")
    par = int(args[i + 1])
    del args[i:i + 2]
out, scr, mirror, oppup = args[:4]
bots = args[4:]
os.makedirs(scr, exist_ok=True)
jobs = []
for bot in bots:
    for m in ("oresund",):
        for opp in ("mirror", "rusht", "cutt"):
            for seat in "AB":
                for seed in range(1, 7):
                    jobs.append((bot, m, opp, seat, seed))
    for m in ("fano", "senja", "dovre"):
        for seat in "AB":
            for seed in (1,):
                jobs.append((bot, m, "rusht", seat, seed))


def tb(d, side):
    x = d["rounds"][-1][side]
    return x["titanium_collected"], x["kinds"].get("harvester", 0), x["titanium"]


def play(j):
    bot, m, opp, seat, seed = j
    them = mirror if opp == "mirror" else os.path.join(oppup, opp)
    a, b = (bot, them) if seat == "A" else (them, bot)
    rep = os.path.join(scr, "%s_%s_%s_%s_%d.replay26" % (os.path.basename(os.path.dirname(bot)), m, opp, seat, seed))
    p = subprocess.run([FCODE, "run", a, b, os.path.join(MAPS, m + ".map26"), "--seed", str(seed), "--tle", "10", "--json",
                        "--replay", rep], capture_output=True, text=True, timeout=1200)
    row = {"bot": bot, "map": m, "opp": opp, "seat": seat, "seed": seed}
    try:
        d = decode.decode(rep, with_entities=False)
        res = d["result"]
        th = "B" if seat == "A" else "A"
        row.update({"winner": "us" if res["winner"] == seat else ("them" if res["winner"] == th else None),
                    "cond": res["win_condition"], "turns": res["turns"], "us": tb(d, seat), "them": tb(d, th),
                    "tle": res["tle_turns"][seat]})
    except Exception as e:  # noqa: BLE001
        row["err"] = repr(e)[:120]
    row["tb"] = sum(1 for x in (p.stderr + p.stdout).splitlines() if "Traceback" in x)
    try:
        row["done"] = sum(1 for e in decode.decode(rep, with_entities=False)["events"] if e[1] == "stdout" and e[3] == seat and "race-done" in str(e[-1]))
    except Exception:  # noqa: BLE001
        row["done"] = -1
    if os.path.exists(rep):
        os.remove(rep)
    return row


with ThreadPoolExecutor(par) as ex, open(out, "a") as fo:
    for row in ex.map(play, jobs):
        fo.write(json.dumps(row) + "\n")
        fo.flush()
print("games", len(jobs))
