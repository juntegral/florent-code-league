"""v65 CPU runner: JOBS lines `map seed A B` (folders under UP), `--tle 10`, replays to SCR. One JSON line per game with
per side: tled turns [(round, kind, id, us)], max unit-turn us and where (round, kind, id), turns >= 5000 / 6000 us,
the 5 slowest turns, Traceback count, winner, rounds. The exec times are the replay's bot_output.exec_time_us
(tools/replay/decode.py, patched in memory to keep every turn's time). Bot stderr goes to SCR/<tag>.err.
  python3 -I run.py UP SCR JOBFILE [PAR]"""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
FCODE = "/home/user/florent-code-league/.venv/bin/fcode"
MAPS = "/home/user/florent-code-league/maps"
src = open(ROOT + "/tools/replay/decode.py").read()
hook = '                    us = bo.get("exec_time_us", 0)\n'
assert hook in src
src = src.replace(hook, hook + '                    ALL.append((r, e["team"], e["kind"], e["id"], us, bool(bo.get("tled"))))\n')
dec = {"__name__": "decode_v65", "ALL": None}
sys.path.insert(0, ROOT + "/tools/replay")
exec(compile(src, "decode_v65", "exec"), dec)


def times(rep):
    dec["ALL"] = []
    d = dec["decode"](rep)
    return d, dec["ALL"]


def one(j, up, scr):
    m, seed, a, b = j
    tag = "%s_s%s_%s_%s" % (m, seed, a.replace("/", "-"), b.replace("/", "-"))
    rep = os.path.join(scr, tag + ".replay26")
    p = subprocess.run([FCODE, "run", os.path.join(up, a), os.path.join(up, b), os.path.join(MAPS, m + ".map26"), "--seed",
                        seed, "--tle", "10", "--json", "--replay", rep], capture_output=True, text=True, timeout=3000)
    open(os.path.join(scr, tag + ".err"), "w").write(p.stderr)
    out = {"map": m, "seed": seed, "A": a, "B": b, "tb": p.stderr.count("Traceback")}
    try:
        d, al = times(rep)
    except Exception as e:
        out["dec"] = str(e)[:200]
        out["tail"] = (p.stdout + p.stderr)[-300:]
        return out
    out["winner"] = d["result"].get("winner")
    out["rounds"] = len(d["rounds"])
    for t in "AB":
        mine = [x for x in al if x[1] == t]
        mine.sort(key=lambda x: -x[4])
        out["s" + t] = {"tled": [(x[0], x[2], x[3], x[4]) for x in mine if x[5]],
                  "max": mine[0][4] if mine else 0, "top": [(x[0], x[2], x[3], x[4]) for x in mine[:5]],
                  "n5": sum(1 for x in mine if x[4] >= 5000), "n6": sum(1 for x in mine if x[4] >= 6000)}
    return out


if __name__ == "__main__":
    up, scr, jf = sys.argv[1:4]
    par = int(sys.argv[4]) if len(sys.argv) > 4 else 3
    os.makedirs(scr, exist_ok=True)
    jobs = [l.split() for l in open(jf) if l.strip() and not l.startswith("#")]
    with ThreadPoolExecutor(par) as ex:
        for o in ex.map(lambda j: one(j, up, scr), jobs):
            print(json.dumps(o), flush=True)
