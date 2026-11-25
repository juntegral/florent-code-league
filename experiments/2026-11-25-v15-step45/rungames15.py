#!/usr/bin/env python3
"""Run local games for the v15 step 1-2 identity test and keep each replay (outside the repo).

  python3 -I rungames15.py OUT.jsonl --grid BOTS_A BOTS_B MAPS SEEDS [--swap] [--tle N]

Every game is `.venv/bin/fcode run A B maps/<map>.map26 --seed N --tle T --json --mark 0 --replay R` with R under
$RG_KEEP (required, outside the repo). At most 2 games at a time (another agent runs games too). One JSON line per game:
command, exit code, the CLI's JSON result, the replay path, and from the replay (tools/replay/decode.py) the timed-out
turns, the max exec time per unit turn and the stdout tracebacks.
Refused maps, with no way round (review F17): the sealed scoring maps (sognefjord, aland, andoya, gotland, varanger),
the verdict maps (lofoten, samso, inari), and bank maps outside the "select" group (maps/bank/index.json)."""
import concurrent.futures as cf
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402

SEALED = frozenset(("sognefjord", "aland", "andoya", "gotland", "varanger"))
VERDICT = frozenset(("lofoten", "samso", "inari"))
BANK_OK = frozenset(e["name"] for e in json.load(open(os.path.join(ROOT, "maps", "bank", "index.json")))["maps"]
                    if e["group"] == "select")
FCODE = os.path.join(ROOT, ".venv", "bin", "fcode")
KEEP = os.environ.get("RG_KEEP")
TLE = "10"


def refused(mp):
    base = mp.split("/")[-1]
    return base in SEALED or base in VERDICT or ("bank/" in mp and mp not in BANK_OK) or ".." in mp


def one(spec):
    a, b, mp, seed = spec
    if refused(mp):
        raise SystemExit("refused map " + mp)
    tag = lambda p: p.replace(KEEP_BOTS, "").strip("/").replace("/", "_")  # noqa: E731
    rp = os.path.join(KEEP, "%s__%s__%s__s%d__tle%s.replay26" % (tag(a), tag(b), mp.replace("/", "_"), seed, TLE))
    cmd = [FCODE, "run", a, b, "maps/%s.map26" % mp, "--seed", str(seed), "--tle", TLE, "--json", "--mark", "0",
           "--replay", rp]
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    row = {"cmd": " ".join(cmd[1:]).replace(ROOT + "/", ""), "a": a, "b": b, "map": mp, "seed": seed, "tle": TLE,
           "exit": p.returncode, "replay_path": rp}
    try:
        row["res"] = json.loads(p.stdout.strip().splitlines()[-1])
        row["res"].pop("replay", None)
    except Exception:
        row["res"] = None
        row["stdout_tail"] = p.stdout[-500:]
    row["stderr_tb"] = [ln[:200] for ln in p.stderr.splitlines() if "Traceback" in ln][:5]
    last = {}
    for ln in p.stderr.splitlines():          # V3 report lines (entries with debug.report): caught exceptions per unit
        if ln.startswith("V3 "):
            try:
                d = json.loads(ln[3:])
                last[(d["team"], d["id"])] = d
            except Exception:
                pass
    row["caught_errors"] = {t: sum(d["errors"] for (tt, _), d in last.items() if tt == t) for t in "AB"}
    row["report_units"] = {t: sum(1 for (tt, _) in last if tt == t) for t in "AB"}
    if os.path.exists(rp):
        out = decode.decode(rp)
        res = out["result"]
        row["replay"] = {"tle_turns": res["tle_turns"], "max_exec_us": res["max_exec_us"],
                         "stdout_errors": sum(1 for ev in out["events"] if ev[1] == "stdout_error")}
    return row


KEEP_BOTS = os.environ.get("RG_BOTS", "")


def main():
    global TLE
    out = sys.argv[1]
    args = sys.argv[2:]
    if "--tle" in args:
        TLE = args[args.index("--tle") + 1]
    if not KEEP or os.path.abspath(KEEP).startswith(ROOT + "/"):
        raise SystemExit("RG_KEEP must name a folder outside the repo")
    os.makedirs(KEEP, exist_ok=True)
    A, B, M, S = (x.split(",") for x in args[1:5])
    for m in M:
        if refused(m):
            raise SystemExit("refused map " + m)
    specs = []
    for m in M:
        for s in S:
            for a in A:
                for b in B:
                    specs.append((a, b, m, int(s)))
                    if "--swap" in args:
                        specs.append((b, a, m, int(s)))
    jobs = min(2, int(os.environ.get("RG_JOBS", "2")))
    with open(out, "a") as f, cf.ProcessPoolExecutor(jobs) as ex:
        for row in ex.map(one, specs):
            f.write(json.dumps(row) + "\n")
            f.flush()
            r = row["res"] or {}
            print("%-40s %-40s %-22s s%s exit=%d win=%s %s turns=%s tle=%s maxus=%s" % (
                row["a"].replace(KEEP_BOTS, ""), row["b"].replace(KEEP_BOTS, ""), row["map"], row["seed"], row["exit"],
                r.get("winner"), r.get("win_condition"), r.get("turns"), row.get("replay", {}).get("tle_turns"),
                row.get("replay", {}).get("max_exec_us")))
            sys.stdout.flush()


if __name__ == "__main__":
    main()
