"""Re-lay diagnosis, step 2: per cut-but-alive pair (version 15, from cut_b), read the bot's own log of the local game
that equals the server game (run.py, fidelity null) and collect the facts of both re-lay paths of dec_line:
  (a) rebuild: line alerts (b.ld) on the dead tiles: take / release(why) / rebuild / RB walk|noact;
  (b) reopen_check: per builder and round, my conveyor seen lost (lost_now), RC nodl, RC h=H d=0|1, RC h=H cut closed=0|1,
      ld reopen H; the core: reopen_recv, close, the ore's (state, asg, on board) over time;
  then the claim of H: PT skip finished H (a claim of H given to a builder that has H in b.finished), BR task t=H;
  and what our builders near the cut did after the spike went (BR branch labels).
Round convention: V3LOG r = round; a pair's k (cut) and d (spike gone) are cut_b's (snapshot after turn r).
  python3 -I experiments/2026-11-25-relay-diag/collect.py
Writes out/pairs.jsonl. Never reads held-out games (run.py ran only games common.load() let through)."""
import gzip, json, os, re, sys
from collections import Counter, defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run  # noqa: E402  (targets, games, paths; chdir to the repo root)
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg8-cf"))
import scene  # noqa: E402

WIN = 60
RX_LOG = re.compile(r"V3LOG r=(\d+) id=(\d+) num=(\S+) pos=\((\d+),(\d+)\) (.*)")
RX_CORE = re.compile(r"RD(?:CORE|ASG) r=(\d+) (\S+) ?(.*)")
RX_ORE = re.compile(r"\((\d+),(\d+)\):(\d+)/(\d+)/(\d+)")


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def parse(path):
    bl = []          # (r, id, num, (x, y), [events])
    core = []        # (r, kind, rest)
    for ln in open(path, errors="replace"):
        m = RX_LOG.match(ln)
        if m:
            num = None if m.group(3) == "None" else int(m.group(3))
            bl.append((int(m.group(1)), int(m.group(2)), num, (int(m.group(4)), int(m.group(5))), m.group(6).rstrip("\n").split("; ")))
            continue
        m = RX_CORE.match(ln)
        if m:
            core.append((int(m.group(1)), m.group(2), m.group(3).rstrip("\n")))
    return bl, core


def xy_of(s):
    m = re.search(r"\((\d+),(\d+)", s)
    return (int(m.group(1)), int(m.group(2))) if m else None


def ore_hist(core, H):
    """[(r, state, asg, onboard)] changes of ore H on the core."""
    out = []
    for r, kind, rest in core:
        if kind != "ores":
            continue
        for m in RX_ORE.finditer(rest):
            if (int(m.group(1)), int(m.group(2))) == H:
                out.append((r, int(m.group(3)), int(m.group(4)), int(m.group(5))))
    return out


def state_at(hist, r):
    s = None
    for t, st, a, onb in hist:
        if t <= r:
            s = (st, a, onb)
        else:
            break
    return s


def pair_facts(row, g, bl, core, G):
    H = tuple(row["hxy"])
    k, d = row["k"], row["d"]
    dead = [tuple(t) for t in row["dead_tiles"]]
    end = min(d + WIN, (row["hd"] - 1) if row["hd"] is not None else G.n - 1)
    sxy = G.born[row["sid"]][2:4]
    f = {"gid": g["gid"], "team": g["team"], "map": g["map"], "seat": g["seat"], "hxy": list(H), "spike": list(sxy),
         "b": row["b"], "k": k, "d": d, "hd": row["hd"], "rec": row["rec"], "end": end, "dead_tiles": [list(t) for t in dead],
         "rounds_alive_after": row["rounds_alive_after"], "first_conv_on_old_path": row["first_conv_on_old_path"]}
    lo = k - 1
    # (a) line alerts on the dead tiles
    ld_dead = []
    for r, i, num, pos, evs in bl:
        if r < row["b"] - 10 or r > end:
            continue
        for e in evs:
            if e.startswith(("ld take", "ld release", "ld rebuild", "RB ")) and xy_of(e) in dead:
                ld_dead.append((r, num, e))
            elif e.startswith("RB noact") or (e.startswith("BR ") and "ld=(" in e and xy_of(e.split("ld=")[1]) in dead):
                ld_dead.append((r, num, e))
    f["ld_dead"] = ld_dead[:20]
    f["ld_dead_n"] = len(ld_dead)
    # (b) reopen_check
    lost_seen = []        # (r, num, n my conveyors lost, a dead tile among them)
    rc = []               # (r, num, event) for H
    nodl = []
    for r, i, num, pos, evs in bl:
        if r < lo or r > end:
            continue
        for e in evs:
            if e.startswith("lost "):
                tl = re.findall(r"\((\d+), (\d+), (\d+), (\d+)\)", e)
                mine = [(int(x), int(y)) for kd, tm, x, y in tl if tm == "1" and kd in ("2", "3")]
                if mine:
                    lost_seen.append((r, num, len(mine), any(t in dead for t in mine)))
            elif e.startswith("RC nodl"):
                nodl.append((r, num))
            elif e.startswith("RC h=") and xy_of(e) == H:
                rc.append((r, num, e[3:]))
            elif e.startswith("ld reopen") and xy_of(e) == H:
                rc.append((r, num, "queued"))
    f["lost_seen"] = lost_seen[:30]
    f["lost_seen_n"] = len(lost_seen)
    f["lost_seen_dead"] = [x for x in lost_seen if x[3]][:10]
    f["nodl"] = nodl[:20]
    f["rc"] = rc[:40]
    # the core
    hist = ore_hist(core, H)
    f["ore_hist"] = [h for h in hist if h[0] <= end][-30:]
    f["ore_first_seen"] = hist[0][0] if hist else None
    f["ore_at_k1"] = state_at(hist, k - 1)
    f["ore_at_d"] = state_at(hist, d)
    f["ore_at_end"] = state_at(hist, end)
    f["core_ev"] = [(r, kd, rest) for r, kd, rest in core if kd in ("close", "reopen_recv") and xy_of(rest) == H and r <= end]
    # the claim of H
    skip = defaultdict(list)
    fin = []
    task = defaultdict(list)
    for r, i, num, pos, evs in bl:
        if r < lo or r > end:
            continue
        for e in evs:
            if e.startswith("PT skip finished") and xy_of(e) == H:
                skip[num].append(r)
            elif e.startswith("finish typ=") and xy_of(e.split("ore=")[1]) == H:
                fin.append((r, num, int(e.split("typ=")[1].split()[0])))
            elif e.startswith("BR ") and " t=(" in e and xy_of(e.split(" t=")[1]) == H:
                task[num].append(r)
    f["finish"] = fin
    f["skip"] = {str(n): [min(v), max(v), len(v)] for n, v in skip.items()}
    f["task"] = {str(n): [min(v), max(v), len(v)] for n, v in task.items()}
    # builders near the cut after the spike went: branch labels, per builder-round
    near = Counter()
    near_br = Counter()
    for r, i, num, pos, evs in bl:
        if r < d or r > end:
            continue
        if not any(cheb(pos, t) <= 2 for t in dead):
            continue
        near[num] += 1
        for e in evs:
            if e.startswith("BR "):
                near_br[e.split()[1]] += 1
    f["near_rounds"] = sum(near.values())
    f["near_builders"] = len(near)
    f["near_br"] = dict(near_br)
    # the opponent back at the cut: a new enemy spike (not this one) standing within Chebyshev 1 of a dead tile or of H in
    # snapshots d..end, or an enemy building on a dead tile
    opp = "B" if g["seat"] == "A" else "A"
    reocc = None
    for r in range(d, end + 1):
        S = scene.at(G, r)
        for i, s in S.items():
            if s[4] != opp or s[0] in ("builder_bot",):
                continue
            xy = (s[1], s[2])
            if (s[0] == "spike" and i != row["sid"] and any(cheb(xy, t) <= 1 for t in dead + [H])) or xy in dead:
                reocc = (r, s[0], list(xy))
                break
        if reocc:
            break
    f["reocc"] = reocc
    # was a dead tile free (no building) at d
    Sd = scene.at(G, d)
    occ = set((s[1], s[2]) for s in Sd.values() if s[0] != "builder_bot")
    f["dead_free_at_d"] = [t not in occ for t in dead]
    # the core's assignment while H is open (RDASG lines: printed by dec_claim.assign when some ore is open)
    asg = defaultdict(list)
    for r, kind, rest in core:
        if kind.startswith("free=") or kind in ("near", "rsv", "give"):
            asg[r].append((kind, rest))
    busy_br = Counter()
    why_k = Counter()
    why_d = Counter()
    for r in range(lo, end + 1):
        s = state_at(hist, r)
        if not s or s[0] != 1:
            continue
        rows = asg.get(r, [])
        hd_ = [x for x in rows if x[0].startswith("free=")]
        if not hd_:
            w = "no assign line"
        elif all(x[0] == "free=[]" for x in hd_):
            busy = set(int(v) for v in re.findall(r"\d+", hd_[0][1].split("busy=")[1].split("]")[0]))
            w = "no free worker" + (" (a busy worker skips its claim)" if any((r, n) in G.skipr or (r - 1, n) in G.skipr for n in busy) else "")
        elif any(x[0] == "near" and xy_of(x[1]) == H for x in rows):
            w = "claimed ore within Manhattan 2"
        elif any(x[0] == "rsv" and xy_of(x[1]) == H for x in rows):
            w = "salvo reserve"
        elif any(x[0] == "give" and xy_of(x[1]) == H for x in rows):
            w = "given"
        else:
            w = "free workers used up before H"
        (why_d if r >= d else why_k)[w] += 1
        if r >= d and w.startswith("no free worker"):
            busy = set(int(v) for v in re.findall(r"\d+", hd_[0][1].split("busy=")[1].split("]")[0]))
            for n in busy:
                lab = G.br.get((r, n), "?")
                if (r, n) in G.skipr:
                    lab += "+skip"
                busy_br[lab] += 1
    f["open_why_before_d"] = dict(why_k)
    f["open_why_after_d"] = dict(why_d)
    f["busy_br_after_d"] = dict(busy_br)
    post = Counter()
    for r in range(d, end + 1):
        s_ = state_at(hist, r)
        if not s_:
            post["absent"] += 1
        elif s_[0] == 3:
            post["closed" + ("" if s_[2] else " off board")] += 1
        elif s_[0] == 1:
            post["open"] += 1
        else:
            n = s_[1]
            post["claimed: claimant skips" if ((r, n) in G.skipr) else
                 "claimed: claimant on the task" if G.br.get((r, n), "").startswith("task") else
                 "claimed: claimant does %s" % G.br.get((r, n), "?").split("/")[0]] += 1
    f["post_status"] = dict(post)
    return f


def main():
    rows = run.targets()
    gs = {"%s_%s" % (g["match_id"], g["game"]): g for g in run.games()}
    out = open(os.path.join(HERE, "out", "pairs.jsonl"), "w")
    n = 0
    by = defaultdict(list)
    for row in rows:
        if row["gid"] in gs:
            by[row["gid"]].append(row)
    for key, rs in sorted(by.items()):
        g = gs[key]
        rj = json.load(open(os.path.join(HERE, "runs", g["gid"] + ".json")))
        if rj["fidelity_first_divergence"] is not None:
            print("skip (not reproduced)", g["gid"])
            continue
        work = os.path.join(run.WORK, g["gid"])
        bl, core = parse(os.path.join(work, "diag.err"))
        G = scene.track(os.path.join(work, "diag.replay26"), g["seat"], with_acts=False)
        G.br = {}
        for r, i, num, pos, evs in bl:
            for e in evs:
                if e.startswith("BR "):
                    G.br[(r, num)] = e.split()[1] + ("/own" if " t=(" in e else "")
        G.skipr = set((r, num) for r, i, num, pos, evs in bl if any(e.startswith("PT skip finished") for e in evs))
        for row in rs:
            f = pair_facts(row, g, bl, core, G)
            out.write(json.dumps(f) + "\n")
            n += 1
    out.close()
    print("$ python3 -I experiments/2026-11-25-relay-diag/collect.py")
    print("pairs", n, "games", len(by))


if __name__ == "__main__":
    main()
