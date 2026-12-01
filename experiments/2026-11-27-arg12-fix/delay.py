#!/usr/bin/env python3
"""arg12 fix 12.2 (d): how many rounds of a C1 raider's trip would the counterfactual (C1 off) have given it work? A model from
our own logs: the arg11 (ㄱ) base runs (PKG2_BASE = base26 + P5, the closest logged twin of this arm's base, against the v20 holdn
window's recorded opponents; directory <scratch>/arg11mat/g/<game>/rec_baselog.err, local logs, not server records).
  task of worker w   = from its 'V3CLOG r=X give ore=(..) w=w' to its first 'DL task_drop .. rY bw@..' at Y >= X (or game end)
  idle candidate     = a worker that has had a task and holds none at r and none in [r - 6, r] (bots.idle_rounds 6: R_IDLE)
  name (model)       = first round with a candidate, the lowest number (core_unit.py:500-503 idle[0]); oresund games skipped (eco)
  D                  = rounds in [name, min(190, last logged round)] in which that worker holds a task in this log (literal reading)
  D2                 = per ore the log gave that worker in the window, rounds until another worker holds no task (the 12.2 (d) rule)
The model cannot see explore turns (busy), pulse, squad or holders, so it names earlier and more often than the bot would (model).
Usage: python3 -I experiments/2026-11-27-arg12-fix/delay.py <scratch>/arg11mat/g > experiments/2026-11-27-arg12-fix/delay_log.txt"""
import os
import re
import sys

GIVE = re.compile(r"^V3CLOG r=(\d+) give ore=\((\d+),(\d+)\) w=(\d+)")
DROP = re.compile(r"^DL task_drop (\S+) r(\d+) b(\d+)@")
RND = re.compile(r" r=(\d+)")


def one(path):
    gives, drops, last = [], [], 0
    for ln in open(path, errors="replace"):
        m = GIVE.match(ln)
        if m:
            gives.append((int(m.group(1)), int(m.group(4))))
        m = DROP.match(ln)
        if m:
            drops.append((int(m.group(2)), int(m.group(3))))
        m = RND.search(ln)
        if m and ln.startswith("V3"):
            last = max(last, int(m.group(1)))
    if not gives:
        return None
    tasks = {}
    for (rg, w) in gives:
        ends = [rd for (rd, n) in drops if n == w and rd >= rg]
        nxt = [r2 for (r2, w2) in gives if w2 == w and r2 > rg]
        end = min(ends + nxt + [last])
        tasks.setdefault(w, []).append((rg, end))

    def holds(w, r):
        return any(a <= r < b for (a, b) in tasks.get(w, ()))
    first = {w: min(a for a, _ in iv) for w, iv in tasks.items()}
    name = None
    for r in range(1, min(190, last) + 1):
        cand = sorted(w for w in tasks if first[w] < r - 6 and not any(holds(w, q) for q in range(r - 6, r + 1)))
        if cand:
            name = (r, cand[0])
            break
    if name is None:
        return {"named": False, "last": last}
    r0, w = name
    close = min(190, last)
    D = sum(1 for r in range(r0, close + 1) if holds(w, r))
    g1 = [a for (a, b) in tasks[w] if a >= r0]
    # D2 (12.2 (d), the rule's reading): per ore the CF gave w inside the window, the rounds until another worker is free to take
    # it (holds no task at that round: assign gives every open ore to the nearest free worker, dec_claim.py:346-348, 386-)
    D2 = 0
    for (a, b) in tasks[w]:
        if not (r0 <= a <= close):
            continue
        q = a
        while q <= close and not any(not holds(v, q) for v in tasks if v != w and first[v] <= q):
            q += 1
        D2 += min(q, close + 1) - a
    return {"named": True, "name": r0, "w": w, "close": close, "D": D, "D2": D2, "win": close - r0 + 1,
            "first_give_after": (g1[0] - r0) if g1 else None}


def main():
    root = sys.argv[1]
    print("$ python3 -I experiments/2026-11-27-arg12-fix/delay.py <scratch>/arg11mat/g")
    rows = []
    for gdir in sorted(os.listdir(root)):
        p = os.path.join(root, gdir, "rec_baselog.err")
        if not os.path.exists(p):
            continue
        x = one(p)
        if x is None:
            continue            # no give at all: the scripted economy map (oresund)
        x["game"] = gdir[:8] + gdir[-7:]
        rows.append(x)
    named = [x for x in rows if x["named"]]
    for x in rows:
        print(x)
    Ds = sorted(x["D"] for x in named)
    fr = sorted(x["D"] / float(x["win"]) for x in named)
    D2s = sorted(x["D2"] for x in named)
    print("D2 (rounds an ore the CF gave the raider waits for another free worker): median %s quartiles %s %s max %s; games with D2 = 0: %d" % (
        D2s[len(D2s) // 2], D2s[len(D2s) // 4], D2s[3 * len(D2s) // 4], D2s[-1], sum(1 for d in D2s if d == 0)))
    print("games %d, named (model) %d; name round median %s; D median %s quartiles %s %s; share of the window with CF work median %.2f" % (
        len(rows), len(named), sorted(x["name"] for x in named)[len(named) // 2], Ds[len(Ds) // 2], Ds[len(Ds) // 4],
        Ds[3 * len(Ds) // 4], fr[len(fr) // 2]))


if __name__ == "__main__":
    main()
