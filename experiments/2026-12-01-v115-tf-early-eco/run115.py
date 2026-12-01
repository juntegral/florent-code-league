"""v115 runner: paired local games with the economy numbers of our side (docs/build-v115-tf-early-eco-2026-12-01.md).
  python3 -I run115.py OUT.jsonl SCRATCH PAR JOB [JOB ...]
JOB = LABEL=USDIR:OPPLABEL=OPPDIR:MAP:SEAT:SEEDS (seeds "1-6" or "7,8"). Seat A = our bot is team A.
Per game one json line (resume: a game already in OUT is skipped): us W/L, cond, turns, our / their collected Ti at the
end and at r200, our 5th / 10th harvester round (first round with >= 5 / >= 10 harvesters standing), TLE turns and
Tracebacks of our side, the race marks of our side (race / race-drop / race-adopt lines). The replay is deleted after
decoding unless KEEP=1 is set in the environment."""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402

FCODE = "/home/user/florent-code-league/.venv/bin/fcode"
MAPS = os.path.join(ROOT, "maps")


def seeds_of(s):
    out = []
    for part in s.split(","):
        if "-" in part:
            a, b = part.split("-")
            out += list(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return out


def play(job):
    lab, usd, olab, opd, m, seat, seed, scr = job
    a, b = (usd, opd) if seat == "A" else (opd, usd)
    rep = os.path.join(scr, "%s_%s_%s_%s_s%d.replay26" % (lab, olab, m, seat, seed))
    p = subprocess.run([FCODE, "run", a, b, os.path.join(MAPS, m + ".map26"), "--seed", str(seed), "--tle", "10", "--json",
                        "--replay", rep], capture_output=True, text=True, timeout=3600)
    out = {"us": lab, "opp": olab, "map": m, "seat": seat, "seed": seed}
    try:
        res = json.loads(p.stdout)
    except ValueError:
        out.update({"fail": (p.stdout + p.stderr)[-300:]})
        return out
    th = "B" if seat == "A" else "A"
    w = res.get("winner")
    out.update({"w": "W" if w == seat else "L" if w == th else "T", "cond": res.get("win_condition"),
                "turns": res.get("turns"), "ti": res.get("%s_titanium_collected" % seat.lower()),
                "op_ti": res.get("%s_titanium_collected" % th.lower())})
    d = decode.decode(rep)
    rows = d["rounds"]
    h5 = h10 = None
    for row in rows:
        n = row[seat]["kinds"].get("harvester", 0)
        if h5 is None and n >= 5:
            h5 = row["r"]
        if h10 is None and n >= 10:
            h10 = row["r"]
    out.update({"h5": h5, "h10": h10, "ti200": rows[min(200, len(rows) - 1)][seat]["titanium_collected"],
                "op_ti200": rows[min(200, len(rows) - 1)][th]["titanium_collected"],
                "ti100": rows[min(100, len(rows) - 1)][seat]["titanium_collected"]})
    tle = tb = 0
    marks = []
    for e in d["events"]:
        if e[1] == "tle" and e[3] == seat:
            tle += 1
        elif e[1] in ("stdout", "stdout_error") and e[3] == seat:
            if "Traceback" in e[5]:
                tb += 1
            for line in e[5].splitlines():
                if line.startswith(("race ", "race-drop", "race-adopt", "race-reroute")) or "bad=" in line:
                    marks.append("r%d %s" % (e[0], line[:70]))
    out.update({"tle": tle, "tb": tb, "marks": marks[:40]})
    if not os.environ.get("KEEP"):
        os.remove(rep)
    return out


def main():
    outp, scr, par = sys.argv[1], sys.argv[2], int(sys.argv[3])
    os.makedirs(scr, exist_ok=True)
    done = set()
    if os.path.exists(outp):
        for l in open(outp):
            r = json.loads(l)
            done.add((r["us"], r["opp"], r["map"], r["seat"], r["seed"]))
    jobs = []
    for j in sys.argv[4:]:
        us, opp, m, seat, seeds = j.split(":")
        lab, usd = us.split("=")
        olab, opd = opp.split("=")
        for s in seeds_of(seeds):
            if (lab, olab, m, seat, s) not in done:
                done.add((lab, olab, m, seat, s))
                jobs.append((lab, usd, olab, opd, m, seat, s, scr))
    with ThreadPoolExecutor(par) as ex, open(outp, "a") as f:
        for r in ex.map(play, jobs):
            f.write(json.dumps(r) + "\n")
            f.flush()
            print(r["us"], r["opp"], r["map"], r["seat"], r["seed"], r.get("w"), r.get("turns"), r.get("ti"), r.get("op_ti"),
                  "h5", r.get("h5"), "h10", r.get("h10"), "ti200", r.get("ti200"), "tle", r.get("tle"), "tb", r.get("tb"),
                  flush=True)


if __name__ == "__main__":
    main()
