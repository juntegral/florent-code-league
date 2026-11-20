#!/usr/bin/env python3
"""Local A/B of the first strike GO: bots/v8/main.py (lean on, = submission 8) vs bots/v4d/main.py (= submission 5) against
the same opponent, map, seat and seed. Question: does strike.lean / mapmem.fill_sym change whether or when the FIRST GO
happens? (links.py counts a game as GO when any round of our store slot 0 has phase >= 1, tools/replay/losstag.py:98-122.)

Per game: `.venv/bin/fcode run A B maps/<map>.map26 --seed N --tle 10 --json --mark 0 --replay R` (at most 2 at a time),
then from the replay: our strike phases (losstag.analyze, layout v3), turns, winner, and a pre-GO fingerprint (our
titanium, voltium, ammo, units, buildings for every round up to the first GO, or the whole game without GO).
Sealed scoring maps are refused. Usage:
  python3 -I experiments/2026-11-20-v8-go-drop/ab.py OUT.jsonl OPP1,OPP2 MAP1,MAP2 SEED1,SEED2"""
import concurrent.futures as cf
import hashlib
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
import losstag  # noqa: E402

SEALED = {"sognefjord", "aland", "andoya", "gotland", "varanger"}
FCODE = os.path.join(ROOT, ".venv", "bin", "fcode")
TMP = tempfile.mkdtemp(prefix="ab_")
OURS = {"v8": "bots/v8/main.py", "v4d": "bots/v4d/main.py"}


def one(spec):
    ver, opp, mp, seat, seed = spec
    if mp in SEALED:
        raise SystemExit("refused map " + mp)
    us = OURS[ver]
    a, b = (us, opp) if seat == "A" else (opp, us)
    rp = os.path.join(TMP, "%s_%s_%s_%s_%d.replay26" % (ver, opp.replace("/", "_"), mp, seat, seed))
    cmd = [FCODE, "run", a, b, "maps/%s.map26" % mp, "--seed", str(seed), "--tle", "10", "--json", "--mark", "0",
           "--replay", rp]
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    row = {"ver": ver, "opp": opp, "map": mp, "seat": seat, "seed": seed, "exit": p.returncode,
           "cmd": " ".join(cmd[1:-2])}
    if p.returncode != 0 or not os.path.exists(rp):
        row["stderr_tail"] = p.stderr[-400:]
        return row
    m = losstag.analyze(rp, seat, "v3")["metrics"]
    st = m["strike"] or {}
    D = decode.decode(rp)
    go = st.get("go")
    end = go if go is not None else len(D["rounds"])
    fp = [[rr[seat][k] for k in ("titanium", "voltium", "ammo", "units", "buildings")] for rr in D["rounds"][:end]]
    row.update({"go": go, "place": st.get("place"), "fire": st.get("fire"), "turns": D["result"]["turns"],
                "winner": D["result"]["winner"], "tle_turns": D["result"].get("tle_turns"),
                "pre_go_rounds": len(fp), "pre_go_hash": hashlib.sha1(json.dumps(fp).encode()).hexdigest()[:12],
                "voltium_collected_at_go": D["rounds"][end - 1][seat]["voltium_collected"] if end else 0})
    os.remove(rp)
    return row


def main():
    out, opps, maps, seeds = sys.argv[1], sys.argv[2].split(","), sys.argv[3].split(","), sys.argv[4].split(",")
    specs = [(v, o, m, s, int(sd)) for o in opps for m in maps for s in ("A", "B") for sd in seeds for v in ("v8", "v4d")]
    with open(out, "w") as f, cf.ProcessPoolExecutor(2) as ex:
        for row in ex.map(one, specs):
            f.write(json.dumps(row, sort_keys=True) + "\n")
            f.flush()
            print("%-4s %-32s %-9s %s s%d exit=%s go=%s place=%s turns=%s win=%s pre_go=%s %s" % (
                row["ver"], row["opp"], row["map"], row["seat"], row["seed"], row["exit"], row.get("go"),
                row.get("place"), row.get("turns"), row.get("winner"), row.get("pre_go_rounds"), row.get("pre_go_hash")))
            sys.stdout.flush()


if __name__ == "__main__":
    main()
