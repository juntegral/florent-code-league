#!/usr/bin/env python3
"""CPU with one game at a time (check 2 of docs/selection-argument-2.md 11: max CPU per unit-turn under 5 ms solo on the
heaviest allowed map). v12 copy of experiments/2026-11-21-v11-local/cpu_solo.py: the v12 report entries (c_log_* games of
the scene grid are rerun with the matching c_report_* entry), the largest allowed maps inari 44x24, hallands and dovre
31x31 and the bank's b076 32x24 against v4d, and siege_drain on dovre and b26 (the defend-heavy games of diagnosis 1).
v11 copy of experiments/2026-11-21-v10-local/cpu_solo.py.
Games: the six v11 games with the largest turn time in a_grid / a_eco (run two at a time), plus the first candidate
(c_report) and each add-on against v4d on the largest allowed maps by area (inari 44x24, then hallands and dovre: the
map sizes printed below), both seats. Each is rerun alone; from the replay
(tools/replay/decode.read_replay, bot_output exec_time_us) it prints per seat: the max exec time per unit turn, the round
and unit kind of that max, the max without each unit's first turn (module import and set-up run there), turns >= 5 ms and
timed-out turns.
  python3 -I experiments/2026-11-21-v11-local/cpu_solo.py > experiments/2026-11-21-v11-local/c_cpu_solo.txt"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402

SEALED = {"sognefjord", "aland", "andoya", "gotland", "varanger"}


def per_turn(path):
    rp = decode.read_replay(path)
    D = decode.decode(path)
    kind = {}
    team = {}
    for ev in D["events"]:
        if ev[1] == "place":
            kind[ev[2]] = ev[4]
            team[ev[2]] = ev[3]
    for c in D["header"]["cores"]:
        kind[c["id"]] = "core"
        team[c["id"]] = c["team"]
    out = {"A": {"max": 0, "at": None, "max_late": 0, "at_late": None, "slow5": 0, "tle": 0},
           "B": {"max": 0, "at": None, "max_late": 0, "at_late": None, "slow5": 0, "tle": 0}}
    seen = set()
    for r, turn in enumerate(rp.get("turns", [])):
        for u in turn.get("updates", []):
            bo = u.get("bot_output")
            if not bo:
                continue
            i = bo.get("id", 0)
            t = team.get(i)
            if t is None:
                continue
            us = bo.get("exec_time_us", 0)
            o = out[t]
            if us > o["max"]:
                o["max"], o["at"] = us, (r, kind.get(i))
            if i in seen and us > o["max_late"]:
                o["max_late"], o["at_late"] = us, (r, kind.get(i))
            seen.add(i)
            if us >= 5000:
                o["slow5"] += 1
            if bo.get("tled"):
                o["tle"] += 1
    return out


def main():
    rows = []
    for n in ("a_ident", "a_ident2", "a_main", "a_eco", "s_games", "s_addon", "s_addon_bank"):
        p = os.path.join(HERE, n + ".jsonl")
        if os.path.exists(p):
            rows += [json.loads(l) for l in open(p)]
    ren = {"bots/v12/c_log_s.py": "bots/v12/c_report.py", "bots/v12/c_log_sbase.py": "bots/v12/c_report_base.py",
           "bots/v12/c_log_recall.py": "bots/v12/c_report_recall.py", "bots/v12/c_log_hold2.py": "bots/v12/c_report_hold2.py",
           "bots/v12/c_log.py": "bots/v12/c_report.py"}
    cand = []
    for d in rows:
        for t, me in (("A", d["a"]), ("B", d["b"])):
            if me.startswith("bots/v12/") and d.get("replay"):
                cand.append((d["replay"]["max_exec_us"][t], ren.get(d["a"], d["a"]), ren.get(d["b"], d["b"]), d["map"],
                             d["seed"]))
    cand.sort(reverse=True)
    pick = []
    for x in cand:
        if len(pick) >= 6:
            break
        if x[1:] not in pick:
            pick.append(x[1:])
    ents = ("bots/v12/c_report.py", "bots/v12/c_report_recall.py", "bots/v12/c_report_hold2.py")
    for mp, opp in (("inari", "bots/v4d/c_report.py"), ("hallands", "bots/v4d/c_report.py"),
                    ("dovre", "bots/v4d/c_report.py"), ("bank/b076_rot_32x24", "bots/v4d/c_report.py"),
                    ("dovre", "bots/_probe/siege_drain.py"), ("bank/b26_my_22x22", "bots/_probe/siege_drain.py")):
        for a in ents:
            for spec in ((a, opp, mp, 1), (opp, a, mp, 1)):
                if spec not in pick:
                    pick.append(spec)
    # the one timed-out turn of the scene grids (s_addon_r1.jsonl, both seats slow at once: 11778 / 8941 us) rerun alone
    for spec in (("bots/v12/c_report_hold2.py", "bots/_probe/spike_raider.py", "lofoten", 1),
                 ("bots/v12/c_report.py", "bots/_probe/spike_raider.py", "lofoten", 1)):
        if spec not in pick:
            pick.insert(0, spec)
    with tempfile.TemporaryDirectory() as tmp:
        for a, b, mp, seed in pick:
            if mp.split("/")[-1] in SEALED:
                continue
            rp = os.path.join(tmp, "r.replay26")
            cmd = [os.path.join(ROOT, ".venv", "bin", "fcode"), "run", a, b, "maps/%s.map26" % mp, "--seed", str(seed),
                   "--tle", "10", "--json", "--mark", "0", "--replay", rp]
            p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
            print("$ .venv/bin/fcode " + " ".join(cmd[2:-1]) + " <tmp>  (run alone)")
            if p.returncode != 0:
                print("EXIT %d" % p.returncode)
                continue
            h = decode.decode(rp)["header"]
            res = per_turn(rp)
            print("  map %dx%d" % (h["width"], h["height"]))
            for t in "AB":
                o = res[t]
                print("  %s %-28s max_us %5d at %s | without first turns %5d at %s | turns >= 5 ms %d | tle %d" % (
                    t, a if t == "A" else b, o["max"], o["at"], o["max_late"], o["at_late"], o["slow5"], o["tle"]))
            sys.stdout.flush()


if __name__ == "__main__":
    main()
