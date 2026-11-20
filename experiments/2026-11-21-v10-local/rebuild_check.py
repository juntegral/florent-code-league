#!/usr/bin/env python3
"""line.rebuild falsifier "살아 있는 적 가시의 범위 안에 다시 짓는다(한 번이라도: 구현 오류)" and the (가) scene "받던 빌더 옆에서
깨진 칸에는 2라운드 안에 컨베이어가 다시 선다", from logged games: the v10 log entries (bots/v10/c_log.py = the first
candidate, c_log_all.py = all seven switches) print "ld rebuild (x,y)" with the round when linedef.rebuild places a
conveyor, and "ld reopen (x,y)" when a builder sends R_REOPEN. For each logged rebuild the replay says whether an enemy
spike stood within the 8 neighbours at that round (R-SPK-01) and how many rounds after our line building on that tile
was removed with hp 0. Two games at a time.
  python3 -I experiments/2026-11-21-v10-local/rebuild_check.py > experiments/2026-11-21-v10-local/rebuild_check.txt"""
import concurrent.futures as cf
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402

COMBAT = ["senja", "fano", "dovre", "hallands", "tjorn", "heimaey", "lofoten", "samso"]
OPP = ["bots/_probe/entrance_blocker.py", "bots/_probe/spike_raider.py", "bots/_probe/spike_mine.py"]
ME = ["bots/v10/c_log.py", "bots/v10/c_log_all.py"]
TMP = tempfile.mkdtemp(prefix="rb_")
RX = re.compile(r"^V3LOG r=(\d+) id=(\d+) .*")


def one(spec):
    a, b, mp = spec
    us = "A" if a.startswith("bots/v10/") else "B"
    rp = os.path.join(TMP, "%s_%s_%s.replay26" % (a.replace("/", "_"), b.replace("/", "_"), mp))
    cmd = [os.path.join(ROOT, ".venv", "bin", "fcode"), "run", a, b, "maps/%s.map26" % mp, "--seed", "1", "--tle", "10",
           "--json", "--mark", "0", "--replay", rp]
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    out = {"cmd": " ".join(cmd[2:-2]), "exit": p.returncode, "rebuilds": [], "reopens": 0}
    logs = []
    for ln in p.stderr.splitlines():
        m = RX.match(ln)
        if not m:
            continue
        r = int(m.group(1))
        for x, y in re.findall(r"ld rebuild \((\d+),(\d+)\)", ln):
            logs.append((r, int(x), int(y)))
        out["reopens"] += len(re.findall(r"ld reopen \(", ln))
    if p.returncode != 0 or not os.path.exists(rp):
        return out
    D = decode.decode(rp)
    them = "B" if us == "A" else "A"
    live = {}
    spikes_at = {}          # round -> set of live enemy spike tiles at the end of that round
    removed = {}            # (x, y) -> last round our line building there was removed after hp 0
    hp = {}
    ev_by_r = {}
    for ev in D["events"]:
        ev_by_r.setdefault(ev[0], []).append(ev)
    for r in range(D["result"]["turns"]):
        for ev in ev_by_r.get(r, []):
            if ev[1] == "place":
                hp[ev[2]] = ev[7]
                if ev[3] == them and ev[4] == "spike":
                    live[(ev[5], ev[6])] = ev[2]
            elif ev[1] == "damage":
                hp[ev[2]] = ev[8]
            elif ev[1] == "remove":
                if ev[3] == them and ev[4] == "spike":
                    live.pop((ev[5], ev[6]), None)
                if ev[3] == us and ev[4] in ("conveyor", "harvester", "splitter") and hp.get(ev[2], 1) <= 0:
                    removed[(ev[5], ev[6])] = r
        spikes_at[r] = set(live)
    for r, x, y in logs:
        sp = spikes_at.get(r, set()) | spikes_at.get(r - 1, set())
        near = sorted(s for s in sp if abs(s[0] - x) <= 1 and abs(s[1] - y) <= 1)
        k = removed.get((x, y))
        out["rebuilds"].append({"r": r, "x": x, "y": y, "spike_near": near, "after_kill": (r - k) if k is not None and k <= r else None})
    os.remove(rp)
    return out


def main():
    specs = []
    for mp in COMBAT:
        for o in OPP:
            for me in ME:
                specs.append((me, o, mp))
                specs.append((o, me, mp))
    n_reb = n_spike = n_fast = n_reopen = 0
    with cf.ProcessPoolExecutor(2) as ex:
        for row in ex.map(one, specs):
            print("$ .venv/bin/fcode %s --replay <tmp>" % row["cmd"])
            if row["exit"]:
                print("EXIT %d" % row["exit"])
                continue
            for rb in row["rebuilds"]:
                print("  ld rebuild r=%d (%d,%d) rounds after our building there died: %s, live enemy spike within 8 tiles: %s" % (
                    rb["r"], rb["x"], rb["y"], rb["after_kill"], rb["spike_near"] or "none"))
                n_reb += 1
                n_spike += 1 if rb["spike_near"] else 0
                n_fast += 1 if rb["after_kill"] is not None and rb["after_kill"] <= 2 else 0
            n_reopen += row["reopens"]
            print("  ld reopen reports: %d" % row["reopens"])
            sys.stdout.flush()
    print("TOTAL logged conveyor rebuilds %d, within 2 rounds of the loss %d, beside a live enemy spike %d; R_REOPEN sent %d" % (
        n_reb, n_fast, n_spike, n_reopen))


if __name__ == "__main__":
    main()
