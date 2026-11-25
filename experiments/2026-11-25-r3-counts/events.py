"""R3 counts (docs/selection-argument-9.md 14.5), step 1: per cut-but-alive chain event, truth and builder-memory facts.
Reuses the r1-counts reproductions (70 v15 games, fidelity null; instrumented logs `diag.err`, replays `diag.replay26` in scratch).
Events = union of (a) r1-counts `cut_this` groups (gid, H, r_d) with damage deaths (out/scenes.jsonl) and (b) the relay-diag pairs
(out/pairs_f6f3.jsonl: gid, H, k = cut round). Key (gid, H, rc). Headline excludes the 70th game (EXCL70, as r1-counts).
Definitions (snapshot r = state after turn r; a builder acts in turn r on the state of snapshot r-1, as scenes.py):
  path = walk_path(G, rc-1, H)  (belt tiles of one shortest path H -> core, all alive at rc-1); old dir/kind from snapshot rc-1.
  M_r  = path tiles that are not an own conveyor/splitter at snapshot r-1 (missing tiles).
  truth clear r_t = first r > rc with H alive at r-1, M_r nonempty, no non-builder building on any tile of M_r, no live enemy spike
        within Chebyshev 1 of any tile of M_r (snapshot r-1). M_r empty = base re-laid everything first ("healed").
  lost log = bot's own per-builder `lost (k,team,x,y)` (k 2 conveyor / 3 splitter, team 1 = own) in rounds rc..r_ref.
  memory-based fire (14.5 condition): round r > rc, builder b alive at r-1 with a turn record at r, lost_b(rc..r) covers M_r,
        no spike in b's last ESP (<= r) within Chebyshev 1 of a tile of M_r, >= 1 tile of M_r with r^2 <= 20 of b's position at snapshot r-1,
        H alive at r-1 (truth; H in memory approximated by truth, not logged), b free in turn r (not ld, not sq/eco/pul/cull, branch not
        defend/home_clear/emergency). Truth side of a fire: live enemy spike beside M_r (wrong fire), foreign building on M_r tile.
  python3 -I experiments/2026-11-25-r3-counts/events.py [--jobs 4]  -> out/events.jsonl.gz
Never reads held-out games (only games r1-counts run.py let through are in runs/)."""
import gzip, json, multiprocessing as mp, os, sys
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
R1 = os.path.join(HERE, "..", "2026-11-25-r1-counts")
sys.path.insert(0, R1)
import scenes  # noqa: E402  (also puts relay-diag/arg8-cf/arg9-counts3 on path; chdirs to the repo root)
import scene  # noqa: E402
import meas3b  # noqa: E402

OUT = os.path.join(HERE, "out")
EXCL = scenes.EXCLUDE70
LINE = ("conveyor", "splitter")
cheb = scenes.cheb


def own_line_set(G, r, ours):
    return {(e[1], e[2]) for e in scene.at(G, r).values() if e[0] in LINE and e[4] == ours}


def spikes(G, r, opp):
    return [(e[1], e[2]) for e in scene.at(G, r).values() if e[0] == "spike" and e[4] == opp]


def free_of(rc):
    return (not rc.get("ld") and not (rc.get("sq") or rc.get("eco") or rc.get("pul") or rc.get("cull")) and rc.get("br") not in scenes.BUSY)


def lost_tiles(recs_b, lo, hi):
    out = set()
    for r, rec in recs_b.items():
        if lo <= r <= hi:
            for k, tm, x, y in rec["lost"]:
                if k in (2, 3) and tm == 1:
                    out.add((x, y))
    return out


def event(G, recs, esp, ours, opp, hxy, rc, flags):
    ev = dict(flags)
    ev.update({"hxy": list(hxy), "rc": rc, "n_rounds": G.n})
    hid = next((h for h, x in scenes.harvesters(G, rc - 1, ours) if x == hxy), None)
    path = meas3b.walk_path(G, rc - 1, hxy, ours) if hid is not None else None
    if hid is None or not path:
        ev["status"] = "no_path_at_cut"
        return ev
    path = list(dict.fromkeys(path))
    prev = scene.at(G, rc - 1)
    info = {(e[1], e[2]): (e[0], e[5]) for e in prev.values() if e[0] in LINE and e[4] == ours}
    path = [t for t in path if t in info]
    ev["path_len"] = len(path)
    hd = G.died.get(hid)
    ev["h_died"] = hd
    builders = {bi for bi, s in prev.items() if s[0] == "builder_bot" and s[4] == ours}
    builders |= {i for i in recs}            # ids that logged (all our builders ever)

    def M_at(r):
        L = own_line_set(G, r - 1, ours)
        return [t for t in path if t not in L]

    ev["M0"] = [list(t) for t in M_at(rc + 1)]
    ev["k0"] = len(ev["M0"])
    # --- truth walk
    r_t = None
    status = "game_end"
    last_block = None
    r_last = rc + 1
    r_heal = None
    for r in range(rc + 1, G.n):
        if hid not in scene.at(G, r - 1):
            status = "h_dead"
            break
        M = M_at(r)
        r_last = r
        if not M:
            status = "healed"
            r_heal = r
            break
        occ = [t for t in M if scenes.occupant(G, r - 1, t)]
        sp = spikes(G, r - 1, opp)
        spb = [t for t in M if any(cheb(s, t) <= 1 for s in sp)]
        last_block = ("occupied" if occ else "") + ("+" if occ and spb else "") + ("spike" if spb else "")
        if not occ and not spb:
            r_t = r
            status = "clear"
            break
    ev["status"] = status
    ev["r_t"] = r_t
    ev["r_heal"] = r_heal
    ev["last_block"] = last_block if status in ("h_dead", "game_end") else None
    r_ref = r_t if r_t is not None else r_last
    ev["r_ref"] = r_ref
    Mref = M_at(r_ref) if status != "healed" else M_at(rc + 1)
    ev["M_ref"] = [list(t) for t in Mref]
    ev["k_ref"] = len(Mref)
    ev["delay_clear"] = (r_t - rc) if r_t is not None else None
    if status == "healed":
        ev["M_ref"] = ev["M0"]
        ev["k_ref"] = ev["k0"]
    # --- observer coverage on Mref (window rc..r_ref)
    lost = {b: lost_tiles(recs[b], rc, r_ref) for b in recs}
    Mset = set(map(tuple, ev["M_ref"]))
    cov = {b: sorted(Mset & L) for b, L in lost.items() if Mset & L}
    single = [b for b, c in cov.items() if len(c) == len(Mset)]
    seen_union = set()
    for c in cov.values():
        seen_union |= set(c)
    unseen = sorted(Mset - seen_union)
    core_all = all(scenes.core_vis(G, ours, t) for t in Mset)
    core_unseen = all(scenes.core_vis(G, ours, t) for t in unseen) if unseen else True
    if single:
        cat = "single"
    elif not unseen:
        cat = "union"
    elif core_unseen:
        cat = "union_core" if seen_union else "core_only"
    else:
        cat = "unseen"
    ev["cov_cat"] = cat
    ev["n_single"] = len(single)
    ev["n_contrib"] = len(cov)
    ev["unseen_tiles"] = [list(t) for t in unseen]
    ev["core_vis_all_M"] = core_all
    ev["core_vis_any_M"] = any(scenes.core_vis(G, ours, t) for t in Mset)
    ev["core_vis_n"] = sum(1 for t in Mset if scenes.core_vis(G, ours, t))
    ev["core_vis_unseen_all"] = core_unseen if unseen else None
    # min number of builders to cover (greedy)
    if not single and not unseen and Mset:
        rem = set(Mset)
        cnt = 0
        while rem:
            b = max(cov, key=lambda x: len(rem & set(cov[x])))
            rem -= set(cov[b])
            cnt += 1
        ev["n_union_min"] = cnt
    # --- builders at r_t (item 3)
    if r_t is not None:
        goals = set()
        for (x, y) in Mset:
            for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
                goals.add((x + dx, y + dy))
        prev_t = scene.at(G, r_t - 1)
        rows = []
        for b in (single if single else list(cov)):
            alive = b in prev_t
            rec = recs[b].get(r_t)
            row = {"b": b, "single": b in single, "alive": alive, "rec": rec is not None}
            if alive:
                s = prev_t[b]
                row["dist"] = scene.bfs_len(G, r_t - 1, (s[1], s[2]), goals)
                row["cheb"] = min(cheb((s[1], s[2]), t) for t in Mset)
                row["in_vis"] = any((s[1] - t[0]) ** 2 + (s[2] - t[1]) ** 2 <= scenes.VIS_B for t in Mset)
            if rec is not None:
                row["free"] = free_of(rec)
                row["br"] = rec.get("br")
                st = scenes.esp_at(esp, b, r_t)
                row["mem_spike"] = bool(st and any(cheb(p, t) <= 1 for p in st for t in Mset))
            rows.append(row)
        ev["at_clear"] = rows
    # --- memory-based fire (item 4): first r per covering builder
    fires = []
    stop = r_t if r_t is not None else r_last
    horizon = min(G.n - 1, (hd - 1) if hd is not None else G.n - 1)
    # fire may precede truth clear (stale/missing memory) or follow it; scan to H death/game end
    tmp_lost = {b: lost_tiles(recs[b], rc, rc) for b in recs}
    for r in range(rc + 1, horizon + 1):
        if hid not in scene.at(G, r - 1):
            break
        M = M_at(r)
        if not M:
            break
        Ms = set(M)
        sp_truth = spikes(G, r - 1, opp)
        prev_r = scene.at(G, r - 1)
        for b in recs:
            if r not in recs[b] or r == rc:
                continue
            for k, tm, x, y in recs[b][r]["lost"]:
                if k in (2, 3) and tm == 1:
                    tmp_lost[b].add((x, y))
        for b in recs:
            if b not in prev_r or r not in recs[b] or not Ms <= tmp_lost.get(b, set()):
                continue
            s = prev_r[b]
            if not any((s[1] - t[0]) ** 2 + (s[2] - t[1]) ** 2 <= scenes.VIS_B for t in Ms):
                continue
            st = scenes.esp_at(esp, b, r)
            st = st or frozenset()
            if any(cheb(p, t) <= 1 for p in st for t in Ms):
                continue
            rec = recs[b][r]
            if not free_of(rec):
                continue
            tspike = [list(t) for t in Ms if any(cheb(p, t) <= 1 for p in sp_truth)]
            tocc = [list(t) for t in Ms if scenes.occupant(G, r - 1, t)]
            occk = sorted({"%s/%s" % (scenes.occupant(G, r - 1, t)[0], "own" if scenes.occupant(G, r - 1, t)[1] == ours else "enemy") for t in Ms if scenes.occupant(G, r - 1, t)})
            fires.append({"r": r, "b": b, "k": len(Ms), "truth_spike": len(tspike), "truth_occ": len(tocc), "occ_kinds": occk, "delay": r - rc,
                          "remaining": G.n - 1 - r, "br": rec.get("br"), "dist": scene.bfs_len(G, r - 1, (s[1], s[2]), {(t[0] + dx, t[1] + dy) for t in Ms for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0))})})
        if fires:
            break
    ev["fire"] = fires[0] if fires else None
    ev["n_fire_builders"] = len({f["b"] for f in fires if f["r"] == fires[0]["r"]}) if fires else 0
    # truth/mem split of the first-fire alternatives: memory-clear but truth spike, truth clear but memory blocks (r_t)
    return ev


def one(args):
    gid, team, seat, mp_, evkeys = args
    ours = seat
    opp = "B" if seat == "A" else "A"
    work = os.path.join(scenes.WORK, gid)
    recs, esp = scenes.parse_log(os.path.join(work, "diag.err"))
    G = scene.track(os.path.join(work, "diag.replay26"), seat, with_acts=False)
    out = []
    for (hxy, rc), flags in sorted(evkeys.items()):
        e = event(G, recs, esp, ours, opp, hxy, rc, {**flags, "gid": gid, "team": team, "map": mp_})
        out.append(e)
    return out


def main():
    runs = {r["gid"]: r for r in (json.load(open(os.path.join(R1, "runs", f))) for f in sorted(os.listdir(os.path.join(R1, "runs"))))}
    assert all(r["fidelity_first_divergence"] is None for r in runs.values())
    keys = defaultdict(dict)
    S3rows = defaultdict(list)
    for l in open(os.path.join(R1, "out", "scenes.jsonl")):
        r = json.loads(l)
        if r["damage"] and r["cut_this"] and r["H_xy"]:
            k = (tuple(r["H_xy"]), r["r_d"])
            f = keys[r["gid"]].setdefault(k, {"cut_this": True, "pair": False, "s3": False})
            f["cut_this"] = True
            if r.get("best") and r.get("H_alive_clear"):
                f["s3"] = True
    for l in open(os.path.join(R1, "out", "pairs_f6f3.jsonl")):
        p = json.loads(l)
        k = (tuple(p["hxy"]), p["k"])
        f = keys[p["gid"]].setdefault(k, {"cut_this": False, "pair": True, "s3": False})
        f["pair"] = True
        f.setdefault("d", p["d"])
    args = [(g, runs[g]["team"], runs[g]["seat"], runs[g]["map"], keys.get(g, {})) for g in sorted(runs)]
    jobs = int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else 4
    os.makedirs(OUT, exist_ok=True)
    n = 0
    with gzip.open(os.path.join(OUT, "events.jsonl.gz"), "wt") as f, mp.Pool(jobs) as pool:
        for evs in pool.imap_unordered(one, args):
            for e in evs:
                f.write(json.dumps(e) + "\n")
                n += 1
            if evs:
                print(evs[0]["gid"][:8], evs[0]["gid"][-6:], evs[0]["team"], "events", len(evs), flush=True)
    print("events", n)
    print("$ python3 -I experiments/2026-11-25-r3-counts/events.py --jobs %d" % jobs)


if __name__ == "__main__":
    main()
