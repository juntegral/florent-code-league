"""v83 safety games: BOT vs the V75 mirror, RUSHT and CUTT on the race maps (both seats, seeds 1-2) and vs RUSHT on
three other maps; one JSON line per game (winner, Ti both sides, our tracebacks / timeouts from the replay).
  python3 -I safety.py UPDIR BOT OUT.jsonl SCR [--par 3]"""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
FCODE = "/home/user/florent-code-league/.venv/bin/fcode"
MAPS = "/home/user/florent-code-league/maps"
up, bot, out, scr = sys.argv[1:5]
par = int(sys.argv[sys.argv.index("--par") + 1]) if "--par" in sys.argv else 3
os.makedirs(scr, exist_ok=True)
jobs = []
for m in ("varanger", "inari", "oresund"):
    for opp in ("v75", "rusht", "cutt"):
        for seat in "AB":
            for seed in (1, 2):
                jobs.append((m, opp, seat, seed))
for m in ("fano", "senja", "aland"):
    for seat in "AB":
        for seed in (1, 2):
            jobs.append((m, "rusht", seat, seed))


def play(j):
    m, opp, seat, seed = j
    us, them = os.path.join(up, bot), os.path.join(up, opp)
    a, b = (us, them) if seat == "A" else (them, us)
    rep = os.path.join(scr, "%s_%s_%s_%s_%d.replay26" % (bot, m, opp, seat, seed))
    p = subprocess.run([FCODE, "run", a, b, os.path.join(MAPS, m + ".map26"), "--seed", str(seed), "--tle", "10", "--json",
                        "--replay", rep], capture_output=True, text=True, timeout=3600)
    th = "B" if seat == "A" else "A"
    try:
        res = json.loads(p.stdout)
    except ValueError:
        return {"map": m, "opp": opp, "seat": seat, "seed": seed, "fail": (p.stdout + p.stderr)[-300:]}
    tb = tle = 0
    try:
        for e in decode.decode(rep)["events"]:
            if e[1] == "tle" and e[3] == seat:
                tle += 1
            if e[1] in ("stdout", "stdout_error") and e[3] == seat and "Traceback" in e[5]:
                tb += 1
    except Exception as ex:  # noqa: BLE001
        tb = -1
    os.remove(rep)
    w = res.get("winner")
    return {"map": m, "opp": opp, "seat": seat, "seed": seed, "win": "us" if w == seat else "them" if w == th else None,
            "cond": res.get("win_condition"), "turns": res.get("turns"),
            "ti_us": res.get("%s_titanium_collected" % seat.lower()), "ti_them": res.get("%s_titanium_collected" % th.lower()),
            "st_us": res.get("%s_titanium" % seat.lower()), "st_them": res.get("%s_titanium" % th.lower()), "tb": tb, "tle": tle}


with ThreadPoolExecutor(par) as ex, open(out, "a") as fo:
    for r in ex.map(play, jobs):
        r["bot"] = bot
        fo.write(json.dumps(r) + "\n")
        fo.flush()
