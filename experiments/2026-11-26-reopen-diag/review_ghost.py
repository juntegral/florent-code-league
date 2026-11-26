"""Review (argument 10 §15, P5): recount the ghost claims from the instr stderr of the 35 holdn games, independently of classify.py,
and count what P5 as written (§15.2) would touch.
  - ghost claim = a CLAIMED segment (board lines) of ore o for worker w in which w logged b_skip_finished(o) and no b_task_new(o)
  - the reason w last finished o before the segment (DL task_drop finish_done / finish_blocked of w on o)
  - stale skips = b_skip_finished(w, o) inside a segment that w took (b_task_new) and then finished: the window between w's own
    finish and the core's close, where §15.2 item 1 (no guard) would also re-take
  - after each ghost claim: the next claim segment of o (same or other worker, took/ghost) and whether it started after a timeout
  - whether w saw o leave "CLAIMED by me" between its finish and the ghost segment (core_close / board lines)
Reads only the scratch stderr of the 35 games (c10.holdn: held-out and forbidden maps refused, asserted in diag_cases.work).
  python3 -I experiments/2026-11-26-reopen-diag/review_ghost.py > experiments/2026-11-26-reopen-diag/review_ghost_log.txt"""
import collections, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import diag_cases as dc  # noqa: E402
TD = re.compile(r"DL task_drop (\S+) r(\d+) b(\S+)@(\d+) u(\d+) (\d+),(\d+) ")


def ints(s):
    return [int(v) for v in re.findall(r"-?\d+", s)]


def one(gid, endr):
    path = os.path.join(dc.SRV, gid, "instr.err")
    diag = dc.parse_diag(path)
    seg = collections.defaultdict(list)     # ore -> [s, e, w, end_at]
    cur = {}
    bev = collections.defaultdict(list)     # ore -> [(r, at, prev, cur, kind)]
    for e in diag:
        if e["ev"] != "board":
            continue
        bev[e["ore"]].append((e["r"], e["at"], tuple(ints(e["prev"])), tuple(ints(e["cur"])), int(e["kind"])))
        c = tuple(ints(e["cur"]))
        o = e["ore"]
        if cur.get(o) is not None:
            s, w = cur[o]
            seg[o].append([s, e["r"], w, e["at"]])
            cur[o] = None
        if c[0] == 2:
            cur[o] = (e["r"], c[1])
    for o, v in cur.items():
        if v is not None:
            seg[o].append([v[0], 10 ** 9, v[1], "open"])
    skips = collections.defaultdict(list)
    tasks = collections.defaultdict(list)
    for e in diag:
        if e["ev"] == "b_skip_finished":
            skips[(int(e["num"]), e["ore"])].append(e["r"])
        elif e["ev"] == "b_task_new":
            tasks[(int(e["num"]), e["ore"])].append(e["r"])
    tmo = set((e["ore"], int(e["since"])) for e in diag if e["ev"] == "claim_timeout")
    fin = collections.defaultdict(list)     # (w, o) -> [(r, why)]
    for ln in open(path, errors="replace"):
        if ln.startswith("DL task_drop finish_"):
            m = TD.match(ln)
            if m:
                fin[(int(m.group(3)), (int(m.group(6)), int(m.group(7))))].append((int(m.group(2)), m.group(1)))
    out = []
    stale = []
    for o, lst in seg.items():
        for k, (s, e, w, at) in enumerate(lst):
            tk = [t for t in tasks.get((w, o), []) if s <= t < e]
            sk = [t for t in skips.get((w, o), []) if s <= t < e]
            if tk:
                fs = [f for f in fin.get((w, o), []) if tk[0] <= f[0] < e]
                if fs and sk:
                    st = [t for t in sk if t > fs[0][0]]
                    if st:
                        stale.append(dict(o=o, w=w, fin=fs[0][0], why=fs[0][1], skip=st[0], close=e))
                continue
            if not sk:
                continue
            prev = [f for f in fin.get((w, o), []) if f[0] < s]
            why = prev[-1][1] if prev else None
            fin_r = prev[-1][0] if prev else None
            # did w's board show o not CLAIMED-by-w between its finish and s? (any earlier segment of o ending after fin_r,
            # or a gap: the segment before s ends before s)
            left = None
            if fin_r is not None:
                before = [x for x in lst[:k] if x[1] > fin_r]
                left = (not before) or before[-1][1] < s or before[-1][2] != w
            nxt = lst[k + 1] if k + 1 < len(lst) else None
            nout = None
            if nxt is not None:
                ntk = [t for t in tasks.get((nxt[2], o), []) if nxt[0] <= t < nxt[1]]
                nsk = [t for t in skips.get((nxt[2], o), []) if nxt[0] <= t < nxt[1]]
                nout = (nxt[0], nxt[2], "same" if nxt[2] == w else "other", "took" if ntk else ("ghost" if nsk else "unanswered"))
            src = None
            kind = None
            st_ev = [b for b in bev[o] if b[0] == s and b[3][0] == 2]
            if st_ev:
                kind = st_ev[0][4]
                if st_ev[0][2][0] == 2:
                    src = "regive_in_assign(prev_claim_" + st_ev[0][1] + ")"
                else:
                    op = [b for b in bev[o] if b[0] <= s and b[3][0] == 1 and b[2][0] != 1]
                    src = ("open_by_" + op[-1][1] + ("(from_closed)" if op[-1][2][0] == 3 else "(from_claimed)")) if op else "open_at_start"
            out.append(dict(o=o, w=w, s=s, src=src, kind=kind, e=min(e, endr), held=min(e, endr) - s, timeout=(o, s) in tmo, end_at=at,
                            why=why, fin_r=fin_r, left_since_fin=left, nxt=nout))
    return out, stale


def main():
    ghosts = []
    stales = []
    for g in dc.c10.holdn():
        gid = g["gid"]
        rj = json.load(open(os.path.join(HERE, "runs", gid + ".json")))
        assert rj["map"] not in dc.c10.FORBID
        endr = rj["instr_result"][3]
        gs, st = one(gid, endr)
        for x in gs:
            x["gid"] = gid
            x["team"] = g["team"]
        ghosts += gs
        stales += [dict(s, gid=gid) for s in st]
    print("ghost claims: %d in %d games; worker-rounds held %d; median held %s" % (
        len(ghosts), len(set(x["gid"] for x in ghosts)), sum(x["held"] for x in ghosts),
        sorted(x["held"] for x in ghosts)[len(ghosts) // 2] if ghosts else None))
    print("by source of the claim (how the ore got to the worker): %s" % dict(collections.Counter(x["src"] for x in ghosts)))
    print("by source x kind (0 Ti, 1 Volt) x reason: %s" % sorted(collections.Counter((x["src"], x["kind"], (x["why"] or "none").split(":")[0]) for x in ghosts).items()))
    print("by the ghost worker's last finish reason of that ore: %s" % dict(collections.Counter(
        (x["why"] or "none").split(":")[0] for x in ghosts)))
    print("  full reasons: %s" % dict(collections.Counter(x["why"] for x in ghosts)))
    print("worker-rounds held by reason: %s" % dict((k, sum(x["held"] for x in ghosts if (x["why"] or "none").split(":")[0] == k))
                                                    for k in set((x["why"] or "none").split(":")[0] for x in ghosts)))
    print("ended: timeout %d, other %s" % (sum(1 for x in ghosts if x["timeout"]),
                                          dict(collections.Counter(x["end_at"] for x in ghosts if not x["timeout"]))))
    print("w's board left 'CLAIMED by w' between its finish and the ghost segment: %s" % dict(collections.Counter(
        x["left_since_fin"] for x in ghosts)))
    print("gap finish -> ghost start (rounds): %s" % sorted(x["s"] - x["fin_r"] for x in ghosts if x["fin_r"] is not None))
    print("next claim of the same ore after the ghost claim: %s" % dict(collections.Counter(
        (x["nxt"][2], x["nxt"][3]) if x["nxt"] else None for x in ghosts)))
    nb = [x for x in ghosts if (x["why"] or "").startswith("finish_blocked")]
    print("R_BLOCKED-finished ghosts: %d; next claim: %s" % (len(nb), [(x["gid"][-7:], x["o"], x["nxt"]) for x in nb]))
    rep = collections.Counter((x["gid"], x["o"], x["w"]) for x in ghosts)
    print("same (game, ore, worker) ghost repeats: %s" % sorted(v for v in rep.values() if v > 1))
    print("\nstale skips (own finish -> core close window, inside a taken claim): %d in %d games; {(skip-fin, close-fin): n} %s" % (
        len(stales), len(set(s["gid"] for s in stales)),
        sorted(collections.Counter((s["skip"] - s["fin"], (s["close"] - s["fin"]) if s["close"] < 10 ** 8 else -1) for s in stales).items())))
    print("stale skips by finish reason: %s" % dict(collections.Counter(s["why"] for s in stales)))
    teams = collections.Counter(g["team"] for g in dc.c10.holdn())
    print("\nby opponent (games in window; ghost claims by last finish reason; games with a ghost of that reason):")
    for t in sorted(teams):
        xs = [x for x in ghosts if x["team"] == t]
        print("  %-16s games=%d ghosts=%s games_with=%s" % (t, teams[t], dict(collections.Counter((x["why"] or "none").split(":")[0] for x in xs)),
              dict((k, len(set(x["gid"] for x in xs if (x["why"] or "none").split(":")[0] == k))) for k in ("finish_done", "finish_blocked"))))
    print("\nscopes (ghost claims / games / opponents):")
    for name, f in (("all (§15 as written)", lambda x: True),
                    ("take: finish_done", lambda x: (x["why"] or "").startswith("finish_done")),
                    ("return: finish_blocked", lambda x: (x["why"] or "").startswith("finish_blocked")),
                    ("Ti only (kind 0)", lambda x: x["kind"] == 0),
                    ("Ti and finish_done", lambda x: x["kind"] == 0 and (x["why"] or "").startswith("finish_done")),
                    ("Volt via volt_retry", lambda x: x["src"] == "open_by_volt_retry(from_closed)")):
        xs = [x for x in ghosts if f(x)]
        print("  %-24s %3d / %2d / %d  worker-rounds %d" % (name, len(xs), len(set(x["gid"] for x in xs)), len(set(x["team"] for x in xs)),
                                                        sum(x["held"] for x in xs)))
    print("\nper ghost: gid-tail ore w start held timeout why left_since_fin next")
    for x in sorted(ghosts, key=lambda x: (x["gid"], x["s"])):
        print("  %s %-8s w%d s=%-4d held=%-4d to=%d %-28s left=%s next=%s" % (
            x["gid"][-12:], "%d,%d" % x["o"], x["w"], x["s"], x["held"], x["timeout"], x["why"], x["left_since_fin"], x["nxt"]))


if __name__ == "__main__":
    main()
