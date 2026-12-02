"""race.own_rt evaluation (docs/build-own-econ-plan-2026-12-02.md 8절): play bots on maps, both seats, and record titanium
collected at r200 / r500 / r1000, harvesters, the winner and win condition, Tracebacks, TLE turns, own-rt marks.
  python3 -I rt_eval.py OUT.jsonl BOT=PATH OPP=PATH MAPS... [--seeds 1] [--par 3]
MAPS: map files or names under maps/ (maps/bank/x.map26 ...). Replays are written to a temp file and deleted."""
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402

FCODE = "/home/user/florent-code-league/.venv/bin/fcode"


def play(bot, opp, mp, seat, seed, scr):
    fd, rep = tempfile.mkstemp(suffix=".replay26", dir=scr)
    os.close(fd)
    a, b = (bot, opp) if seat == "A" else (opp, bot)
    p = subprocess.run([FCODE, "run", a, b, mp, "--seed", str(seed), "--tle", "10", "--json", "--replay", rep],
                       capture_output=True, text=True, timeout=1800)
    out = p.stderr + p.stdout
    row = {"map": os.path.basename(mp)[:-6], "seat": seat, "seed": seed, "bot": bot, "opp": opp,
           "tb": sum(1 for x in out.splitlines() if "Traceback" in x),
           "v3err": sum(1 for x in out.splitlines() if x.startswith("V3ERR"))}
    try:
        dd = decode.decode(rep, with_entities=True)
        rs = dd["rounds"]
        o = "B" if seat == "A" else "A"
        for r in (200, 500):
            if r < len(rs):
                row["c%d" % r] = rs[r][seat]["titanium_collected"]
        last = rs[-1]
        row["c_end"] = last[seat]["titanium_collected"]
        row["h_end"] = last[seat]["kinds"].get("harvester", 0)
        row["opp_end"] = last[o]["titanium_collected"]
        row["turns"] = len(rs)
        row["winner"] = dd["result"].get("winner")
        row["win"] = dd["result"].get("winner") == seat
        row["wc"] = dd["result"].get("win_condition")
        row["tle"] = dd["result"].get("tle_turns")
        marks = [ln for ov in decode.overlays(rep)["stdout"] for ln in ov[2].splitlines() if ln.startswith("own-rt")]
        row["picks"] = sum(1 for m in marks if " pick " in m)
        row["drop"] = next((m for m in marks if " drop " in m), None)
        row["pulse"] = any("pulse-route" in m for m in marks)
    except Exception as e:  # noqa: BLE001
        row["err"] = repr(e)[:200]
    os.remove(rep)
    return row


def main():
    a = sys.argv[1:]
    out = a[0]
    kv = {x.split("=", 1)[0]: x.split("=", 1)[1] for x in a[1:] if "=" in x and not x.startswith("--")}
    seeds = [int(x) for x in a[a.index("--seeds") + 1].split(",")] if "--seeds" in a else [1]
    par = int(a[a.index("--par") + 1]) if "--par" in a else 3
    skip = set()
    for flag in ("--seeds", "--par"):
        if flag in a:
            skip.add(a.index(flag) + 1)
    maps = [x for i, x in enumerate(a[1:], 1) if "=" not in x and not x.startswith("--") and i not in skip]
    maps = [m if m.endswith(".map26") else os.path.join(ROOT, "maps", m + ".map26") for m in maps]
    scr = tempfile.mkdtemp(prefix="rteval")
    jobs = [(kv["BOT"], kv["OPP"], m, s, sd) for m in maps for s in "AB" for sd in seeds]
    with ThreadPoolExecutor(par) as ex:
        rows = list(ex.map(lambda j: play(j[0], j[1], j[2], j[3], j[4], scr), jobs))
    with open(out, "a") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
            print(json.dumps({k: r.get(k) for k in ("map", "seat", "c200", "c500", "c_end", "h_end", "opp_end", "win",
                                                      "wc", "tb", "tle", "picks", "drop", "pulse", "err")}))


if __name__ == "__main__":
    main()
