#!/usr/bin/env python3
"""Diagnosis 1 of docs/selection-argument-2.md 5.5 (the senja walk), local games only.

Games: bots/v11/c_log_base.py (the v11 base with event logging; logging does not change a decision) against
bots/v4d/c_report.py on senja (seeds 1-3) and tjorn (seed 1, the D5 shape), both seats, --tle 10. Two at a time.
Per GO episode (store phase 0 -> 1) and per squad member (store squad mask at GO + 1, number -> id from the V3LOG lines):
  D        walking distance on the true terrain at GO (replay header rows: 1 wall, 5 void; both core blocks blocked;
           buildings ignored) to the rally ring (Chebyshev 6..7 from the enemy core block, squad.rally_goals)
  arrive   the round of the member's "go arrived" event (squad.py), None if never before PLACE / the end
  rounds   from GO to arrive (or to PLACE / the end) by what the member's walk did that round (the "go res=" event):
           progress = moved and the true distance fell; waste = moved and it did not; wait / blocked / nopath / nogoals;
           none = no squad event that round (the turn went elsewhere, e.g. emergency healing, or no turn)
  events   walk path recomputes by why (key / none / age / off / simple), stale (the next tile of the path was found a wall
           or void, "walk stale ... env=2|5", or a building, bk>0), yield, bump, mine waits; unk = unknown tiles on the
           first path, mir = the largest count over the paths of unknown path tiles whose mirror partner was a known wall
           or void under a settled symmetry (what walk.mirror would have known at that moment)
  detour   moves - (D - distance left at the end of the walk): the extra steps of the route taken (a wrong way costs its
           steps out and back); excess = rounds - D = detour + rounds not moved + distance left
Decision rule (written before the games were run; 5.5 item 1): the cause is "optimism about unknown terrain" when, summed
over the senja members that walked at least 10 rounds more than D, detour is the largest part of the excess (against each
kind of round not moved, and the distance left) and at least one stale-wall event (env 2 or 5) happened on those walks. walk.mirror is built only if
that holds AND mir > 0 on at least half of those members (the walls were knowable by the mirror at the time). Otherwise no
switch; the cause is reported.
Added after the first run (the rule above is unchanged): the walk split by its target. Each "go res=" event names the
enemy core the squad walks to (squad.enemy(): the seen core, else mapmem.enemy_guess under the first symmetry candidate).
wrong = rounds walked toward a core that is not the true one (header cores); detour_wrong = moves made then less the true
distance they gained; the rest of the detour is detour_right.
  python3 -I experiments/2026-11-21-v11-local/diag1.py > experiments/2026-11-21-v11-local/diag1.txt"""
import concurrent.futures as cf
import json
import os
import re
import subprocess
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
sys.path.insert(0, HERE)
import decode  # noqa: E402
import localplan  # noqa: E402

SCR = os.environ.get("V11_SCR") or "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/v11diag"
ME = os.environ.get("DIAG_BOT", "bots/v11/c_log_base.py")
OPP = "bots/v4d/c_report.py"
GAMES = [("senja", s) for s in (1, 2, 3)] + [("tjorn", 1)]
LOGRE = re.compile(r"^V3LOG r=(\d+) id=(-?\d+) num=(\S+) pos=\((\d+),(\d+)\) (.*)$")


def cheb_block(x, y, ex, ey):
    return max(max(ex - x, 0, x - (ex + 1)), max(ey - y, 0, y - (ey + 1)))


def dist_map(tiles, blocked, goals):
    H = len(tiles)
    W = len(tiles[0])
    dist = {g: 0 for g in goals}
    dq = deque(goals)
    while dq:
        u = dq.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            v = (u[0] + dx, u[1] + dy)
            if 0 <= v[0] < W and 0 <= v[1] < H and v not in dist and tiles[v[1]][v[0]] not in "15" and v not in blocked:
                dist[v] = dist[u] + 1
                dq.append(v)
    return dist


def run(spec):
    mp, seed, seat = spec
    os.makedirs(SCR, exist_ok=True)
    tag = "%s_s%d_%s_%s" % (mp, seed, seat, os.path.basename(ME).replace(".py", ""))
    rp = os.path.join(SCR, tag + ".replay26")
    a, b = (ME, OPP) if seat == "A" else (OPP, ME)
    cmd = [os.path.join(ROOT, ".venv", "bin", "fcode"), "run", a, b, "maps/%s.map26" % mp, "--seed", str(seed), "--tle", "10",
           "--json", "--mark", "0", "--replay", rp]
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    logp = os.path.join(SCR, tag + ".log")
    with open(logp, "w") as f:
        f.write(p.stderr)
    return {"cmd": ".venv/bin/fcode " + " ".join(cmd[2:-1]) + " <scratch>", "exit": p.returncode, "res": p.stdout.strip()[-400:],
            "replay": rp, "log": logp, "map": mp, "seed": seed, "seat": seat}


def analyze(g):
    us = g["seat"]
    them = "B" if us == "A" else "A"
    D = decode.decode(g["replay"], with_entities=True)
    rows = localplan.plan_rows(g["replay"], us, D=D)
    tiles = D["header"]["rows"]
    oc = next(c for c in D["header"]["cores"] if c["team"] == us)["pos"]
    ec = next(c for c in D["header"]["cores"] if c["team"] == them)["pos"]
    blocked = set((c[0] + a, c[1] + b) for c in (oc, ec) for a in (0, 1) for b in (0, 1))
    goals = [(x, y) for y in range(len(tiles)) for x in range(len(tiles[0]))
             if 6 <= cheb_block(x, y, ec[0], ec[1]) <= 7 and tiles[y][x] not in "15" and (x, y) not in blocked]
    dist = dist_map(tiles, blocked, goals)
    # our builders' events by (num, round); positions by (num, round)
    ev = {}
    pos = {}
    for ln in open(g["log"]):
        m = LOGRE.match(ln.rstrip("\n"))
        if not m:
            continue
        r, bid, num, x, y, rest = int(m.group(1)), int(m.group(2)), m.group(3), int(m.group(4)), int(m.group(5)), m.group(6)
        if num == "None":
            continue
        # a log line is ours only if this id is one of our team's builders
        ev.setdefault((bid, int(num)), {})[r] = rest.split("; ")
        pos[(bid, int(num), r)] = (x, y)
    ours = set(lf["id"] for lf in D["lifetimes"] if lf["team"] == us and lf["kind"] == "builder_bot")
    life = {lf["id"]: lf for lf in D["lifetimes"]}

    def pos_at(bid, r):
        lf = life[bid]
        x, y = lf["x"], lf["y"]
        for q in lf.get("path") or []:
            if q[0] > r:
                break
            x, y = q[1], q[2]
        return x, y

    out = []
    st = localplan.plan.store(g["replay"], us)
    for r0 in range(1, len(rows)):
        if not (rows[r0]["phase"] == 1 and rows[r0 - 1]["phase"] == 0):
            continue
        end = next((x["r"] for x in rows[r0:] if x["phase"] != 1), len(rows))
        mask = (st[min(r0 + 1, len(st) - 1)] or [0] * 16)[11] & 127
        for (bid, num), evs in ev.items():
            if bid not in ours or not (mask >> num) & 1:
                continue
            if life[bid]["born"] > r0 or (life[bid]["died"] is not None and life[bid]["died"] <= r0):
                continue
            x0, y0 = pos_at(bid, r0)
            d0 = dist.get((x0, y0))
            arr = None
            cnt = {"progress": 0, "waste": 0, "wait": 0, "blocked": 0, "nopath": 0, "nogoals": 0, "here": 0, "none": 0}
            why = {}
            stale_wall = stale_bld = yld = bump = mine = 0
            unk1 = None
            mir = 0
            wrong = mv_w = gain_w = 0
            for r in range(r0, end):
                es = evs.get(r, [])
                got = None
                for e in es:
                    if e.startswith("go arrived"):
                        arr = r
                    elif e.startswith("go res="):
                        got = e.split()[1][4:]
                    elif e.startswith("go nogoals"):
                        got = "nogoals"
                    elif e.startswith("walk path"):
                        w = e.split()[2][4:]
                        why[w] = why.get(w, 0) + 1
                        mm = re.search(r"unk=(\d+) mir=(\d+)", e)
                        if mm:
                            if unk1 is None:
                                unk1 = int(mm.group(1))
                            mir = max(mir, int(mm.group(2)))
                    elif e.startswith("walk simple"):
                        why["simple"] = why.get("simple", 0) + 1
                    elif e.startswith("walk stale"):
                        if "env=2" in e or "env=5" in e:
                            stale_wall += 1
                        else:
                            stale_bld += 1
                    elif e.startswith("walk yield"):
                        yld += 1
                    elif e.startswith("walk bump"):
                        bump += 1
                    elif e.startswith("walk mine"):
                        mine += 1
                if arr is not None:
                    break
                tgt = None
                for e in es:
                    mm = re.search(r"e=\((\d+),(\d+)\)", e) if e.startswith("go ") else None
                    if mm:
                        tgt = (int(mm.group(1)), int(mm.group(2)))
                bad = tgt is not None and tgt != tuple(ec)
                if bad:
                    wrong += 1
                if got == "moved":
                    a = dist.get(pos_at(bid, r))
                    b = dist.get(pos_at(bid, r + 1))
                    cnt["progress" if (a is not None and b is not None and b < a) else "waste"] += 1
                    if bad:
                        mv_w += 1
                        if a is not None and b is not None:
                            gain_w += a - b
                elif got in cnt:
                    cnt[got] += 1
                else:
                    cnt["none"] += 1
            last = arr if arr is not None else end
            dl = dist.get(pos_at(bid, last))
            moves = cnt["progress"] + cnt["waste"]
            detour = None if (d0 is None or dl is None) else moves - (d0 - dl)
            out.append({"detour": detour, "left": dl, "wrong": wrong, "detour_wrong": mv_w - gain_w, "go": r0, "end": end, "num": num, "id": bid, "D": d0, "arrive": arr, "rounds": last - r0,
                        "excess": None if d0 is None else (last - r0) - d0, "cnt": cnt, "why": why, "stale_wall": stale_wall,
                        "stale_bld": stale_bld, "yield": yld, "bump": bump, "mine": mine, "unk_first": unk1, "mir": mir})
    return out


def main():
    specs = [(mp, s, seat) for mp, s in GAMES for seat in "AB"]
    with cf.ProcessPoolExecutor(2) as ex:
        games = list(ex.map(run, specs))
    allm = []
    for g in games:
        print("$ " + g["cmd"])
        if g["exit"]:
            print("EXIT %d" % g["exit"])
            continue
        print("  " + g["res"])
        ms = analyze(g)
        for m in ms:
            m["map"] = g["map"]
            print("  GO r%d (phase end r%d) #%d D=%s arrive=%s rounds=%d excess=%s detour=%s left=%s | %s | paths %s | stale wall %d bld %d | "
                  "yield %d bump %d mine %d | unk first path %s, mir max %d | wrong target %d rounds, detour then %d" % (
                      m["go"], m["end"], m["num"], m["D"], m["arrive"], m["rounds"], m["excess"], m["detour"], m["left"],
                      " ".join("%s %d" % kv for kv in m["cnt"].items() if kv[1]), m["why"], m["stale_wall"], m["stale_bld"],
                      m["yield"], m["bump"], m["mine"], m["unk_first"], m["mir"], m["wrong"], m["detour_wrong"]))
        allm += ms
    print()
    S = [m for m in allm if m["map"] == "senja" and m["excess"] is not None and m["excess"] >= 10]
    tot = {"detour": 0, "left": 0}
    for m in S:
        for k, v in m["cnt"].items():
            if k not in ("progress", "waste"):
                tot[k] = tot.get(k, 0) + v
        tot["detour"] += m["detour"] or 0
        tot["left"] += m["left"] or 0
    ex = sum(m["excess"] for m in S)
    print("senja members with excess >= 10: %d, excess rounds %d; rounds by kind %s" % (len(S), ex, tot))
    print("  stale-wall events %d, stale-building %d, yield %d, bump %d, mine %d; members with mir > 0: %d" % (
        sum(m["stale_wall"] for m in S), sum(m["stale_bld"] for m in S), sum(m["yield"] for m in S),
        sum(m["bump"] for m in S), sum(m["mine"] for m in S), sum(1 for m in S if m["mir"] > 0)))
    print("  (added) rounds walked toward a wrong core %d; detour then %d of %d" % (
        sum(m["wrong"] for m in S), sum(m["detour_wrong"] for m in S), tot["detour"]))
    top = max(tot, key=tot.get) if S else None
    opt = bool(S) and top == "detour" and sum(m["stale_wall"] for m in S) >= 1
    mirror = opt and sum(1 for m in S if m["mir"] > 0) * 2 >= len(S)
    print("decision rule: largest part of the excess = %s; optimism = %s; walk.mirror = %s" % (top, opt, mirror))
    json.dump({"members": allm, "optimism": opt, "mirror": mirror}, open(os.path.join(HERE, "diag1.json"), "w"), indent=0)


if __name__ == "__main__":
    main()
