"""First failing link per reopened ore (the 53 cases: H alive and cut at the reopen round, v20 holdn window, 35 server games rerun by
run_diag.py with the instrumented copy). Reads cases.json (diag_cases.py) and the instr stderr of each game.
Chain: queued -> written -> received by the core -> back on the board (OPEN) -> considered by assign -> assigned (CLAIMED, first claim
within 40 rounds of the reopen) -> the builder takes it (b_task_new; else b_skip_finished = the builder refuses an ore in
Builder.finished; else unanswered) -> plan result (b_plan) -> built -> connected (truth). The first failing link is reported.
Also: for the rounds in which the core's free list is empty, what each worker was doing (distinct (game, round) pairs).
  python3 -I experiments/2026-11-26-reopen-diag/classify.py > experiments/2026-11-26-reopen-diag/classify_log.txt"""
import collections, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import diag_cases as dc  # noqa: E402
WIN = 40
TD = re.compile(r"DL task_drop (\S+) r(\d+) b(\S+)@(\d+) u(\d+) (\d+),(\d+) st=(\S+)@(-?\d+) h=(\d) conn=(\S) placed=(\d+) jobs=(\S+) left=(\S+)")


def ints(s):
    return [int(v) for v in re.findall(r"-?\d+", s)]


def game_ctx(gid):
    path = os.path.join(dc.SRV, gid, "instr.err")
    diag = dc.parse_diag(path)
    claims = collections.defaultdict(list)       # ore -> [[start, end, worker]]
    cur = {}
    for e in diag:
        if e["ev"] != "board":
            continue
        c = tuple(ints(e["cur"]))
        o = e["ore"]
        if cur.get(o) is not None:
            s, w = cur[o]
            claims[o].append([s, e["r"], w, e["at"]])
            cur[o] = None
        if c[0] == 2:
            cur[o] = (e["r"], c[1])
    for o, v in cur.items():
        if v is not None:
            claims[o].append([v[0], 10 ** 9, v[1], "open"])
    skips = collections.defaultdict(list)
    tasks = collections.defaultdict(list)
    for e in diag:
        if e["ev"] == "b_skip_finished":
            skips[(int(e["num"]), e["ore"])].append(e["r"])
        elif e["ev"] == "b_task_new":
            tasks[(int(e["num"]), e["ore"])].append(e["r"])
    drops = collections.defaultdict(list)
    for ln in open(path, errors="replace"):
        if ln.startswith("DL task_drop"):
            m = TD.match(ln.strip())
            if m:
                drops[(int(m.group(3)), (int(m.group(6)), int(m.group(7))))].append((int(m.group(2)), m.group(1), m.group(12), m.group(13), m.group(11)))
    return diag, claims, skips, tasks, drops


def claim_outcome(ctx, o, c):
    """c = [s, e, w]: took (task_new inside the claim), ghost (builder refuses: b_skip_finished, no task), or unanswered."""
    _, claims, skips, tasks, drops = ctx
    s, e, w = c[:3]
    tk = [t for t in tasks.get((w, o), []) if s <= t < e]
    if tk:
        dr = [d for d in drops.get((w, o), []) if d[0] >= tk[0]]
        return "took", tk[0], (dr[0] if dr else None)
    sk = [t for t in skips.get((w, o), []) if s <= t < e]
    return ("ghost" if sk else "unanswered"), (sk[0] if sk else None), None


def worker_status(ctx, w, r):
    _, claims, skips, tasks, drops = ctx
    for o, lst in claims.items():
        for c in lst:
            if c[2] == w and c[0] <= r < c[1]:
                out, at, dr = claim_outcome(ctx, o, c)
                if out == "took":
                    if dr is None or r < dr[0]:
                        return "working"
                    return "done_report_pending" if dr[1].startswith("finish_") else "abandoned:" + dr[1]
                return out
    return "no_claim"


def main():
    cases = [x for x in json.load(open(os.path.join(dc.SCR, "diag", "cases.json"))) if x["hid"] is not None]
    by = collections.defaultdict(list)
    for x in cases:
        x["ore"] = tuple(x["ore"])
        x["truth"] = {int(k): v for k, v in x.get("truth", {}).items()}
        by[x["game"]].append(x)
    rows = []
    nofree_rounds = {}
    for gid, xs in by.items():
        ctx = game_ctx(gid)
        diag, claims, skips, tasks, drops = ctx
        sums = {}
        for e in diag:
            if e["ev"] == "assign_sum":
                sums.setdefault(e["r"], []).append(e)
        for x in xs:
            o, r0 = x["ore"], x["r0"]
            hi = r0 + WIN
            ev = [e for e in diag if e.get("ore") == o and r0 - 1 <= e.get("r", -9) <= hi + 20]
            rec = [e for e in ev if e["ev"] == "core_reopen" and r0 <= e["r"] <= hi]
            row = dict(game=gid, team=x["team"], map=x["map"], ore=o, r0=r0, fate=x["fate"], fate_r=x["fate_r"],
                       queued=sum(1 for e in ev if e["ev"] == "b_reopen_queue" and e["r"] >= r0),
                       written=sum(1 for e in ev if e["ev"] == "b_reopen_write" and e["r"] >= r0),
                       received=len(rec))
            dead = [r for r, v in sorted(x["truth"].items()) if v == -1]
            row["dead_r"] = dead[0] if dead else None
            row["first_rec"] = rec[0]["r"] if rec else None
            row["rec_lat"] = rec[0]["r"] - r0 if rec else None
            row["state_before"] = int(rec[0]["state"]) if rec else None
            row["h_dead_before_rec"] = bool(rec and dead and dead[0] <= rec[0]["r"])
            first = None
            if not rec:
                first = "L1_reopen_not_received_by_core"
            else:
                rr = rec[0]["r"]
                cutl = [e for e in ev if e["ev"] == "board_cut" and e["r"] >= rr and e["state"] == "1"]
                row["open_cut_by_capacity_rounds"] = len(cutl)
                aslines = [e for e in ev if e["ev"] in ("assign_skip", "assign_ore") and rr <= e["r"] <= hi]
                rc = collections.Counter(e.get("why") or "given" for e in aslines)
                row["assign_reasons"] = dict(rc)
                cl = [e for e in diag if e["ev"] == "core_close" and e.get("ore") == o and rr < e["r"] <= hi]
                ch = [c for c in claims.get(o, []) if rr <= c[0]]
                row["chain"] = []
                for c in ch:
                    if c[0] > r0 + 300:
                        break
                    out, at, dr = claim_outcome(ctx, o, c)
                    row["chain"].append((c[0], None if c[1] > 10 ** 8 else c[1], c[2], out, at, dr[:2] if dr else None))
                c1 = [c for c in ch if c[0] <= hi][:1]
                if c1:
                    c = c1[0]
                    out, at, dr = claim_outcome(ctx, o, c)
                    row["claim"] = (c[0], c[2], out)
                    gv = [e for e in ev if e["ev"] == "assign_ore" and e["r"] == c[0] and e.get("to") == str(c[2])]
                    row["given_d"] = gv[0].get("d") if gv else None
                    row["given_last_ore"] = gv[0].get("last_ore") if gv else None
                    if out == "ghost":
                        first = "L5_assigned_builder_refuses_finished"
                    elif out == "unanswered":
                        first = "L5_assigned_builder_no_task"
                    else:
                        pl = [e for e in diag if e["ev"] == "b_plan" and e.get("ore") == o and int(e["num"]) == c[2] and at <= e["r"] <= (c[1] if c[1] < 10 ** 8 else hi + 20)]
                        row["plan"] = [(e["r"], e["result"]) for e in pl][:3]
                        row["task_end"] = dr
                        if not pl:
                            first = "L6_task_without_plan_line"
                        else:
                            res = pl[0]["result"]
                            if res == "blocked_plan_far":
                                first = "L6_plan_refused_plan_far(R_BLOCKED)"
                            elif res == "claim_only_far":
                                first = "L6_plan_claim_only(harvester_only)"
                            elif res == "direct":
                                tr = x["truth"].get(pl[0]["r"])
                                first = "L6_plan_direct_builder_thinks_connected(truth_at_plan=%s)" % {1: "connected", 0: "cut", -1: "H_gone", None: "?"}[tr]
                            else:
                                first = "L7_planned_path_not_connected"
                else:
                    top = max(rc.items(), key=lambda kv: kv[1])[0] if rc else "no_assign_line"
                    if cl and not rc:
                        first = "L2_reclosed_by_stale_report"
                    else:
                        first = "L4_not_assigned:" + top
            row["first_fail"] = first
            nf = collections.Counter()
            if rec:
                ro = rec[0]["r"]
                for r in range(ro, min(hi, ro + WIN) + 1):
                    for sm in sums.get(r, [])[:1]:
                        if ints(sm["free"]):
                            continue
                        key = (gid, r)
                        if key not in nofree_rounds:
                            busy = ints(sm["busy"]); workers = ints(sm["workers"]); idle = ints(sm["idle"])
                            pul = ints(sm["pulsers"]); cull = ints(sm["cull"]); sq = ints(sm["squad"]); pen = ints(sm["penalty"])
                            c_ = collections.Counter()
                            for w in workers:
                                if w in busy:
                                    st = worker_status(ctx, w, r)
                                    c_["busy_" + st + ("+reports_idle" if w in idle else "")] += 1
                                elif w in pul:
                                    c_["pulser"] += 1
                                elif w in cull:
                                    c_["cull"] += 1
                                elif w in sq:
                                    c_["squad"] += 1
                                elif w in pen:
                                    c_["penalty"] += 1
                                else:
                                    c_["other"] += 1
                            nofree_rounds[key] = c_
                        nf["rounds"] += 1
            row["nofree_rounds_in_window"] = nf["rounds"]
            gh = wk = 0
            if rec:
                for r in range(rec[0]["r"], min(hi, rec[0]["r"] + WIN) + 1):
                    c_ = nofree_rounds.get((gid, r))
                    if c_ is None:
                        continue
                    if any(k.startswith("busy_ghost") or k.startswith("busy_unanswered") for k in c_):
                        gh += 1
                    else:
                        wk += 1
            row["nofree_rounds_with_ghost"] = gh
            row["nofree_rounds_without_ghost"] = wk
            rows.append(row)
    json.dump(rows, open(os.path.join(dc.SCR, "diag", "rows.json"), "w"), default=str)
    print("cases: %d (games %d)" % (len(rows), len(by)))
    print("\nfirst failing link:")
    for k, v in collections.Counter(r["first_fail"] for r in rows).most_common():
        print("  %3d  %s" % (v, k))
    print("\nby fate x first fail:")
    for k, v in sorted(collections.Counter((r["fate"], r["first_fail"]) for r in rows).items(), key=lambda kv: (-kv[1], kv[0])):
        print("  %3d  %s | %s" % (v, k[0], k[1]))
    print("\nreopen funnel: queued>=1 %d, written>=1 %d, received>=1 %d; state at first receipt: %s" % (
        sum(1 for r in rows if r["queued"]), sum(1 for r in rows if r["written"]), sum(1 for r in rows if r["received"]),
        dict(collections.Counter(r["state_before"] for r in rows))))
    lat = sorted(r["rec_lat"] for r in rows if r["rec_lat"] is not None)
    print("receipt latency (core receipt round - ld reopen round): %s" % lat)
    print("H gone (truth) at or before the core's first receipt: %d" % sum(1 for r in rows if r["h_dead_before_rec"]))
    print("OPEN ore cut off the board by capacity (rounds>0): %d cases" % sum(1 for r in rows if r.get("open_cut_by_capacity_rounds")))
    ev = collections.Counter()
    for r in rows:
        ev[(bool(r["h_dead_before_rec"]), r["first_fail"])] += 1
    print("\nfirst fail x (H gone before the core received the reopen):")
    for k, v in sorted(ev.items(), key=lambda kv: (-kv[1], str(kv[0]))):
        print("  %3d  H_gone_before_rec=%s | %s" % (v, k[0], k[1]))
    print("\nrounds with an empty free list inside the windows (distinct game-rounds): %d" % len(nofree_rounds))
    tot = collections.Counter()
    for c_ in nofree_rounds.values():
        tot.update(c_)
    print("worker-rounds by what the worker was doing:")
    n = sum(tot.values())
    for k, v in tot.most_common():
        print("  %5d (%4.1f%%)  %s" % (v, 100.0 * v / n, k))
    allghost = sum(1 for c_ in nofree_rounds.values() if any(k.startswith("busy_ghost") or k.startswith("busy_unanswered") for k in c_))
    print("empty-free-list rounds with at least one ghost/unanswered holder: %d / %d" % (allghost, len(nofree_rounds)))
    onlyg = sum(1 for c_ in nofree_rounds.values() if sum(v for k, v in c_.items() if not (k.startswith("busy_ghost") or k.startswith("busy_unanswered"))) == 0)
    print("empty-free-list rounds where every worker was a ghost/unanswered holder: %d" % onlyg)
    # all claims of the 35 games (every ore): outcome, duration, how each ghost claim ended
    allc = collections.Counter(); gdur = []; gend = collections.Counter(); grounds = 0; games_with = 0
    for gid in sorted(set(x["game"] for x in json.load(open(os.path.join(dc.SCR, "diag", "cases.json"))))):
        pass
    for g in dc.c10.holdn():
        gid = g["gid"]
        ctx = game_ctx(gid)
        rj = json.load(open(os.path.join(HERE, "runs", gid + ".json")))
        endr = rj["instr_result"][3]
        ng = 0
        tmo = set((e["ore"], int(e["since"])) for e in ctx[0] if e["ev"] == "claim_timeout")
        for o, lst in ctx[1].items():
            for c in lst:
                out, at, dr = claim_outcome(ctx, o, c)
                allc[out] += 1
                if out == "ghost":
                    ng += 1
                    e_ = min(c[1], endr)
                    gdur.append(e_ - c[0])
                    grounds += e_ - c[0]
                    gend["timeout(150)" if (o, c[0]) in tmo else ("worker dead (liveness)" if c[3] == "liveness" else "other:" + str(c[3]))] += 1
        games_with += 1 if ng else 0
    print("\nall claims of the 35 games (every ore, from the board lines): %s" % dict(allc))
    gd = sorted(gdur)
    print("ghost claims: %d in %d games, worker-rounds held %d, duration min/median/max = %s/%s/%s; ended by %s" % (
        len(gd), games_with, grounds, gd[0] if gd else None, gd[len(gd) // 2] if gd else None, gd[-1] if gd else None, dict(gend)))
    l4 = [r for r in rows if r["first_fail"].startswith("L4_not_assigned:no_free")]
    print("L4 no_free_workers cases: %d; with a ghost/unanswered holder in >=1 empty-list round: %d; in every empty-list round: %d; in none: %d" % (
        len(l4), sum(1 for r in l4 if r["nofree_rounds_with_ghost"]), sum(1 for r in l4 if r["nofree_rounds_without_ghost"] == 0 and r["nofree_rounds_with_ghost"]),
        sum(1 for r in l4 if not r["nofree_rounds_with_ghost"])))
    l5 = [r for r in rows if r["first_fail"].startswith("L5_assigned_builder_refuses")]
    print("L5 ghost first claims: %d; the claimed worker's last ore was this ore (d=0): %d; given d values: %s" % (
        len(l5), sum(1 for r in l5 if r.get("given_d") == "0"), sorted((r.get("given_d") for r in l5), key=lambda v: int(v) if v and v.isdigit() else 999)))
    print("\nper case (claim chain after the first receipt, outcome of each claim: took / ghost / unanswered):")
    for r in sorted(rows, key=lambda r: (r["team"], r["map"], r["r0"])):
        print("%-12s %-8s r0=%-4d ore=%-8s fate=%-11s dead=%s rec=+%s no_free_rounds=%s(ghost %s/%s) reasons=%s\n      chain=%s plan=%s task_end=%s\n      -> %s" % (
            r["team"][:12], r["map"], r["r0"], "%d,%d" % r["ore"], r["fate"], r["dead_r"], r["rec_lat"], r["nofree_rounds_in_window"], r["nofree_rounds_with_ghost"], r["nofree_rounds_with_ghost"] + r["nofree_rounds_without_ghost"],
            r.get("assign_reasons"), r.get("chain"), r.get("plan"), r.get("task_end"), r["first_fail"]))


if __name__ == "__main__":
    main()
