"""Engine probes for decision 1 of docs/selection-argument-2.md (4.3 (나); section 13 / review O11), in the pattern of
rules/run_probes.py, kept apart so the 31 probes, rules/probes/probes.json and rules/register.jsonl stay as they are.

  python3 -I -B rules/run_probes_d1.py          # the probe game(s) of rules/probes/probes_d1.json

Reuses rules/run_probes.py's Game, Checks and run_one (imported read-only). Bot rules/probes/bots/d1 (its docstring says
what each unit does), map rules/probes/maps/dev_open12.map26. Expected values are what fcode 2.6.0 printed when this file
was written (experiments/2026-11-21-v11-local/probes_d1.txt). The facts were merged into rules/register.jsonl on 2026-11-21 as
R-SPK-04, R-BAR-01 and R-SPAWN-01, and the probe into rules/probes/probes.json as D1-01 (run_probes.py runs it too; this file
is kept as the stand-alone runner)."""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("run_probes", os.path.join(HERE, "run_probes.py"))
rp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rp)


def c_d1(c):
    # enemy barrier HP as the other team reads it (doc:1376, doc:1704 say 30)
    c.has(r"^D1 r=\d+ A enemy barriers \(8,2\)=barrier B 30/30", "barrier HP: an enemy barrier reads 30/30 to the other team")
    # one spike strike hits every enemy barrier on its 8 surrounding tiles with no enemy bot on them, 12 each (R-SPK-03)
    c.has(r"^D1 r=21 A spike fired at \(8,2\)", "the spike strikes at r21 (built r20)")
    c.has(r"^D1 r=21 B own barriers hp \(8,2\)=30/30 \(8,3\)=30/30", "both barriers full before the strike")
    c.has(r"^D1 r=22 B own barriers hp \(8,2\)=18/30 \(8,3\)=18/30",
          "spike vs barrier: one strike takes 12 off the targeted barrier and off the other adjacent one (diagonal)")
    # builder attack on an enemy barrier: 2 a hit (doc:1016, R-ATK-02)
    c.has(r"^D1 r=33 B own barriers hp \(8,2\)=18/30 \(8,3\)=16/30", "builder hit 1: 18 -> 16")
    c.has(r"^D1 r=35 B own barriers hp \(8,2\)=18/30 \(8,3\)=12/30", "builder hits 2-3: 16 -> 12")
    # spawning with the ring blocked
    c.has(r"^D1 r=38 A ring can_spawn n=1 \[\(4, 2\)\] \| .*\(4,2\)=conveyor/B", "ring full: can_spawn only on the enemy conveyor tile")
    c.ok(all("barrier/B" in ln.split("|")[1] for ln in c.g.lines(r"^D1 r=38 A ring can_spawn")),
         "the other 11 ring tiles hold enemy barriers")
    c.has(r"^D1 r=38 A spawn_builder \(1,1\) holding barrier/B -> GameError Cannot spawn",
          "spawn on an enemy barrier ring tile raises GameError")
    c.has(r"^D1 r=38 A spawn_builder \(4,2\) holding conveyor/B -> spawned id \d+", "spawn on an enemy conveyor ring tile works")
    c.has(r"^D1 r=39 A ring can_spawn n=0 \[\]", "with the new bot standing on the conveyor tile no ring tile is free")


def main():
    with open(os.path.join(HERE, "probes", "probes_d1.json")) as f:
        rows = json.load(f)
    probes = [(r["id"], r["a"], r["b"], r["map"], r["seed"], r.get("env", {}), globals()[r["check"]], " ".join(r["covers"]))
              for r in rows]
    print("fcode: %s" % subprocess.run([rp.FCODE, "--version"], capture_output=True, text=True).stdout.strip())
    tmp = tempfile.mkdtemp(prefix="rules-probes-d1-")
    try:
        results = [rp.run_one(p, tmp) for p in probes]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    nfail = 0
    for pid, cmd, ids, c in results:
        if c.fails:
            nfail += 1
            print("FAIL %s [%s]  (%d of %d expectations failed)  $ %s" % (pid, ids, len(c.fails), c.n, cmd))
            for f in c.fails:
                print("     - %s" % f)
        else:
            print("PASS %s [%s]  (%d expectations)  $ %s" % (pid, ids, c.n, cmd))
    print("games: %d  pass: %d  fail: %d" % (len(results), len(results) - nfail, nfail))
    return 1 if nfail else 0


if __name__ == "__main__":
    sys.exit(main())
