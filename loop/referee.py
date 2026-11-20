"""The referee of the improvement loop (docs/loop-v0.md 1.3). No language model in here: a declaration file is written and its
sha256 goes into the ledger before anything runs; the verdict is computed from that file and the measured pairs alone.

Two scores per pair (harness core_spec section 10): d = win/loss (-1..1), m = margin (-0.5..0.5, from the shares of the titanium
collected; a game ended by a destroyed core or a resignation counts 1 / 0). Similar bots split the two seat-swapped games and d
piles up at 0 (docs/decisions.md, after iteration 001), so the finer m selects and d is kept as a condition.
Stages, in order (a stage that fails ends the iteration unless `continue_on_fail`, used by the dry run):
  (ga) protection check -- loop/protect.py, plus proposal present, candidate in bots/, opponents append-only, era unchanged
  (na) health           -- upload check (tools/upload_lint.py) of the candidate, then the candidate in seat A and in seat B on every
                           select map: titanium collected 0, fewer than 3 buildings, an exception or a time cut => reject
  (da) select race      -- candidate vs champion on the select maps; cluster mean of m <= 0 => reject
  (ra) confirmation     -- on N_new bank maps never used before: cluster mean of m > 2 SE AND cluster mean of d >= 0. On the pool's
                           confirm maps: cluster mean of d >= 0 (the mean of m is written next to it).
  (ma) gauntlet         -- per opponent, on the same maps: candidate's d minus champion's d, mean over maps;
                           below -2 SE => reject
The smallest difference a stage could detect (2.8 x SE) is printed on the m basis (`min_detectable`; `min_detectable_d` for d).
Health check: a game flagged only for turns over 10 ms is played once more, alone (the health stage runs one process at a time),
and rejects only if the time cut shows again (a loaded machine is not a defect); the second run is written to the ledger.
Off-switch check (docs/loop-v0.md 1.1, lesson 8): when the proposal has an `off_candidate: <path>` line, the configuration with the
switch off and the champion each play the champion (seat A, three select maps, one seed); winner and titanium collected must be
equal, else the iteration is void. The opponent is the champion because the start bot draws unseeded random numbers (the same game
gives other results, docs/design-v0.md 18) while the champion against itself repeats exactly (measured: 3 runs each on 3 maps). No line: the ledger says "끈 스위치 점검 없음".
Target-opponent mode (docs/operations-v1.md section 6, K8): a proposal line `target: <bot path>` (the bot must be in the opponent pool, else the
iteration is void) turns select / confirm into a measurement against that opponent: (candidate vs target) and (champion vs target) are
played on the same units (map, seed) and the per-map differences (delta m, delta d) are what the stages judge. Added stage
`champion_guard` (candidate vs champion on the select maps: reject if cluster mean of d < -2 SE). Health, off-switch and gauntlet are as before.
A target under bots/_probe/ is written as `local_target: true`. No line: the rules above.
Verdicts: pass / reject / undecidable (too few valid pairs or fewer than 2 map clusters); every stage prints the smallest
difference it could detect (2.8 x SE). Games go through harness/core race.score with --cluster-stats semantics, so the unit of
independence is the map. Standard library only."""
import hashlib
import json
import os
import re

from loop import common, bank, protect  # noqa: E402
from tools import upload_lint  # noqa: E402
from harness.core import race, stats

PASS, REJECT, UNDEC, VOID = "통과", "기각", "판정 불가", "무효"
MDE_FACTOR = 2.8


# ------------------------------------------------------------------ queue and axes

def queue_items(paths):
    import re
    out = []
    if os.path.exists(paths.queue):
        with open(paths.queue, encoding="utf-8") as f:
            for ln in f:
                m = re.match(r"^\s*\d+\.\s+\[([^\]]+)\]\s*(.*)$", ln.rstrip("\n"))
                if m:
                    out.append((m.group(1).strip(), m.group(2).strip()))
    return out


def open_axes(paths, state):
    closed = set(state.get("closed_axes", []))
    return [(a, t) for a, t in queue_items(paths) if a not in closed]


# ------------------------------------------------------------------ sealed score maps

def score_use_allowed(state):
    """The five sealed maps may be used for a release evaluation at most once per 10 passes (docs/loop-v0.md section 2).
    Only a release-evaluation script calls this; every use must then add 1 to state['score_uses']."""
    return (state.get("score_uses", 0) + 1) * 10 <= state.get("passes", 0)


# ------------------------------------------------------------------ declaration

def stage_seeds(cfg, stage, n, spm):
    """Seeds of a stage: consecutive blocks per iteration inside the stage's own base, so no iteration repeats a seed."""
    lo = cfg["seed_base"][stage] + max(0, n - 1) * spm
    return [lo, lo + spm - 1]


def next_decl_id(paths, n):
    """`NNN` for the first declaration of iteration n; a repeat of n after a void iteration (the number does not rise on a void)
    gets `NNN-2`, `NNN-3`, ... so no declaration file is ever overwritten. The proposal stays loop/proposals/NNN.md."""
    base = "%03d" % n
    if not os.path.exists(os.path.join(paths.declarations, base + ".json")):
        return base
    k = 2
    while os.path.exists(os.path.join(paths.declarations, "%s-%d.json" % (base, k))):
        k += 1
    return "%s-%d" % (base, k)


OFF_RE = re.compile(r"^[ \t]*off_candidate:[ \t]*(\S+)[ \t]*$", re.M)


def off_candidate_line(paths, n):
    """The path in the proposal's `off_candidate:` line, or None (no proposal, or no such line)."""
    p = os.path.join(paths.proposals, "%03d.md" % n)
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as f:
        m = OFF_RE.search(f.read())
    return m.group(1) if m else None


TARGET_RE = re.compile(r"^[ \t]*target:[ \t]*(\S+)[ \t]*$", re.M)
TARGET_LOOSE_RE = re.compile(r"^[ \t>*+-]*`?target`?[ \t]*:", re.M | re.I)


def target_line(paths, n):
    """The path in the proposal's `target:` line, or None."""
    p = os.path.join(paths.proposals, "%03d.md" % n)
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as f:
        text = f.read()
    m = TARGET_RE.search(text)
    if m:
        return m.group(1)
    # a line that mentions a target but does not parse (e.g. "- target: path  (comment)") must not silently mean "no target"
    # (iteration 005, docs/decisions.md 2026-11-20): return a path that is never in the pool, so protection voids the iteration
    if TARGET_LOOSE_RE.search(text):
        return "<unparsed target line>"
    return None


def target_plan(paths, ov, opponents, n):
    """None (no target) or {requested, path, name, in_pool, local_target}. A target not in the opponent pool is flagged here and
    voids the iteration in the protection check."""
    req = ov.get("target") if "target" in ov else target_line(paths, n)
    if not req:
        return None
    norm = os.path.normpath(req)
    hit = next((o for o in opponents if os.path.normpath(o["path"]) == norm), None)
    return {"requested": req, "path": hit["path"] if hit else req, "name": hit["name"] if hit else None, "in_pool": hit is not None,
            "local_target": norm == "bots/_probe" or norm.startswith("bots/_probe/")}


def off_switch_plan(paths, cfg, ov, sel, champion, c2, n):
    path = ov.get("off_candidate") if "off_candidate" in ov else off_candidate_line(paths, n)
    if not path:
        return None
    k = int(ov.get("offswitch_maps", cfg["offswitch_maps"]))
    maps = list(ov.get("offswitch_map_list") or sorted(sel, key=lambda m: hashlib.sha256(("florent-offswitch-v1:" + m).encode()).hexdigest())[:k])
    full = os.path.join(paths.root, path)
    return {"candidate": path, "candidate_sha256": common.sha_tree(full) if os.path.exists(full) else None, "maps": maps,
            "seed": stage_seeds(c2, "offswitch", n, 1)[0], "opponent": champion,
            "rule": "void if winner or titanium collected differs between the off-switch configuration and the champion"}


def build_declaration(paths, cfg, state, opponents, n, candidate, axis, kind="iteration", overrides=None, decl_id=None):
    ov = overrides or {}
    sel = list(ov.get("select_maps") or bank.select_maps(paths, state, cfg))
    pool_c = list(ov.get("pool_maps") or bank.pool_maps(paths, "confirm"))
    gaunt = list(ov.get("gauntlet_maps") or sel)
    n_new = int(ov.get("n_new", cfg["n_new"]))
    new_maps = list(ov.get("new_maps") or bank.pick_new(paths, state, n_new))
    seed_base = dict(cfg["seed_base"])
    seed_base.update(ov.get("seed_base", {}))
    c2 = dict(cfg, seed_base=seed_base)

    def sd(stage, spm_key, nn=n):
        return stage_seeds(c2, stage, nn, int(ov.get(spm_key, cfg[spm_key])))
    off = off_switch_plan(paths, cfg, ov, sel, state["champion"], c2, n)
    decl = {
        "schema": 2, "scores": "d = win/loss, m = margin (harness core_spec 10)", "id": decl_id or "%03d" % n, "n": n, "kind": kind, "era": state["era"], "axis": axis,
        "candidate": candidate, "champion": state["champion"],
        "candidate_sha256": common.sha_tree(os.path.join(paths.root, candidate)),
        "champion_sha256": common.sha_tree(os.path.join(paths.root, state["champion"])),
        "opponents": [{"name": o["name"], "path": o["path"]} for o in opponents],
        "budget": cfg["budget"],
        "bank_fresh_unused_before": len(bank.fresh_unused(paths, state)),
        "min_detectable": "%.1f x SE per stage (m basis; d next to it)" % MDE_FACTOR,
        "off_switch": off,
        "stages": {
            "health": {"maps": sel, "seats": ["A", "B"], "seed": sd("health", "seeds_select")[0], "opponent": state["champion"],
                       "tle_over10_max": cfg["tle_over10_max"], "rule": "reject if the upload check fails, ti collected 0, buildings < 3, exception or time cut"},
            "select": {"maps": sel, "seeds": sd("select", "seeds_select"), "rule": "reject if cluster mean of m <= 0"},
            "confirm_new": {"maps": new_maps, "seeds": sd("new", "seeds_new"), "rule": "pass if cluster mean of m > 2 SE and cluster mean of d >= 0"},
            "confirm_pool": {"maps": pool_c, "seeds": sd("pool", "seeds_pool"), "rule": "reject if cluster mean of d < 0 (m written next to it)"},
            "gauntlet": {"maps": gaunt, "seeds": sd("gauntlet", "seeds_gauntlet"),
                         "rule": "per opponent: reject if mean over maps of (candidate d - champion d) < -2 SE"},
        },
    }
    tg = target_plan(paths, ov, opponents, n)
    if tg:
        spm = int(ov.get("seeds_select", cfg["seeds_select"]))
        gseed = dict(c2["seed_base"]).get("guard", 2800)
        decl["target"] = tg
        st_ = decl["stages"]
        st_["select"]["rule"] = "target mode: reject if cluster mean of delta m <= 0 (delta = m(candidate vs target) - m(champion vs target), same units)"
        st_["confirm_new"]["rule"] = "target mode: pass if cluster mean of delta m > 2 SE and cluster mean of delta d >= 0"
        st_["confirm_pool"]["rule"] = "target mode: reject if cluster mean of delta d < 0 (delta m written next to it)"
        lo = gseed + max(0, n - 1) * spm
        st_["champion_guard"] = {"maps": sel, "seeds": [lo, lo + spm - 1], "rule": "candidate vs champion: reject if cluster mean of d < -2 SE"}
    return decl


def write_declaration(paths, decl):
    """File first, then its hash in the ledger, then (and only then) anything runs."""
    os.makedirs(paths.declarations, exist_ok=True)
    p = os.path.join(paths.declarations, "%s.json" % decl["id"])
    if os.path.exists(p):
        raise FileExistsError("declaration %s already exists" % decl["id"])
    with open(p, "wb") as f:
        f.write(common.canon_bytes(decl))
    sha = common.sha_file(p)
    common.ledger_append(paths, {"event": "declared", "id": decl["id"], "n": decl["n"], "kind": decl["kind"], "era": decl["era"],
                                 "decl_sha256": sha, "candidate": decl["candidate"], "champion": decl["champion"]})
    return p, sha


# ------------------------------------------------------------------ protection (a)

def protection(paths, decl, state, smoke=False, changed="auto"):
    """-> (problems, note). Problems void the iteration."""
    probs, note = protect.check_all(paths, changed=changed)
    cand = decl["candidate"]
    cp = os.path.join(paths.root, cand)
    if not os.path.exists(cp):
        probs.append("candidate %s does not exist" % cand)
    if not cand.startswith("bots/"):
        probs.append("candidate %s is not under bots/" % cand)
    if os.path.normpath(cand) == os.path.normpath(state["champion"]):
        probs.append("candidate is the champion itself")
    if decl["era"] != state["era"]:
        probs.append("declaration era differs from the state's era")
    if not smoke and not os.path.exists(os.path.join(paths.proposals, "%03d.md" % decl["n"])):
        probs.append("loop/proposals/%03d.md is missing" % decl["n"])
    off = decl.get("off_switch")
    if off:
        if not off["candidate"].startswith("bots/") or ".." in off["candidate"].split("/"):
            probs.append("off_candidate %s is not under bots/" % off["candidate"])
        elif off["candidate_sha256"] is None:
            probs.append("off_candidate %s does not exist" % off["candidate"])
        elif os.path.normpath(off["candidate"]) == os.path.normpath(state["champion"]):
            probs.append("off_candidate is the champion itself (it would prove nothing)")
    tg = decl.get("target")
    if tg:
        if not tg["in_pool"]:
            probs.append("target %s is not in the opponent pool (loop/opponents.json)" % tg["requested"])
        elif os.path.normpath(tg["path"]) in (os.path.normpath(state["champion"]), os.path.normpath(cand)):
            probs.append("target %s is the champion or the candidate itself" % tg["path"])
    prev = None
    for e in common.ledger_entries(paths):
        if e.get("event") == "result" and "opponents" in e:
            prev = e["opponents"]
    cur = common.read_json(paths.opponents)["opponents"]
    probs += protect.check_append_only(prev, cur)
    return probs, note


# ------------------------------------------------------------------ stages

def _write_stage(outdir, name, res, rows, conf=None):
    d = os.path.join(outdir, name)
    os.makedirs(d, exist_ok=True)
    common.write_json(os.path.join(d, "score.json"), res)
    with open(os.path.join(d, "score_pairs.jsonl"), "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    if conf is not None:
        common.write_json(os.path.join(d, "backend_config.json"), conf)


def run_score(kit, st, a, b, budget, outdir, name, workers):
    maps = st["maps"]
    lo, hi = st["seeds"]
    be = kit.score_backend(maps, lo, hi)
    n = len(maps) * (hi - lo + 1)
    res, rows = race.score(be, a, b, budget, n, set(), True, workers)
    conf = {"maps": maps, "seeds": [lo, hi], "a": a, "b": b, "backend": be.name, "n_registered": n}
    _write_stage(outdir, name, res, rows, conf)
    return res, rows


def _runs(rows):
    return sum(int(r["cost"].get("runs", 0)) for r in rows)


def _failed(rows):
    return sum(1 for r in rows if r["d"] is None)


def summarize(name, res, rows, verdict, why, metric="d"):
    """Stage summary. `mean`, `se`, `valid`, `clusters`, `harness_verdict` are those of the deciding score `metric`; both scores are
    given as d_* and m_*. `min_detectable` is 2.8 x SE on the m basis, `min_detectable_d` on the d basis."""
    pre = "" if metric == "d" else "m_"
    dse, mse = res.get("se"), res.get("m_se")
    return {"stage": name, "verdict": verdict, "why": why, "metric": metric, "n_registered": res.get("n_registered"),
            "valid": res.get(pre + "valid"), "clusters": res.get(pre + "clusters"), "mean": res.get(pre + "mean"), "se": res.get(pre + "se"),
            "d_mean": res.get("mean"), "d_se": dse, "m_mean": res.get("m_mean"), "m_se": mse, "m_valid": res.get("m_valid"),
            "min_detectable": (MDE_FACTOR * mse) if mse is not None else None,
            "min_detectable_d": (MDE_FACTOR * dse) if dse is not None else None,
            "harness_verdict": res.get(pre + "verdict"), "d_verdict": res.get("verdict"), "m_verdict": res.get("m_verdict"),
            "pos_clusters": res.get(pre + "pos_clusters"), "neg_clusters": res.get(pre + "neg_clusters"),
            "runs": _runs(rows), "failed_pairs": _failed(rows)}


def per_map(rows):
    g = {}
    for r in rows:
        if r["d"] is not None:
            g.setdefault(r["cluster"], []).append(r["d"])
    return {k: sum(v) / len(v) for k, v in g.items()}


def _health_flags(h, st):
    why = []
    if not h["ran"] and h.get("detail") != "timeout":
        why.append("exc" if h["exceptions"] else "no_result")
    # the idle checks (ti=0, bld<3) do not apply to a game the candidate won outright (core destroyed / resigned)
    idle_ok = h["ran"] and h.get("won_decisive")
    if h["ran"] and not idle_ok and (h["ti"] is None or h["ti"] == 0):
        why.append("ti=0")
    if h["ran"] and not idle_ok and (h["buildings"] is None or h["buildings"] < 3):
        why.append("bld<3")
    if h["exceptions"] and "exc" not in why:
        why.append("exc")
    if h["tle"] > st["tle_over10_max"]:
        why.append("tle")
    return why


def stage_health(kit, decl, cfg, outdir, root=None):
    """`root`: the loop root, for the upload check of the candidate (judge always passes it; None skips that check)."""
    st = decl["stages"]["health"]
    rows, flagged, rechecks = [], [], []
    if root is not None:
        lint = upload_lint.lint(os.path.join(root, decl["candidate"]))
        if lint:
            os.makedirs(os.path.join(outdir, "health"), exist_ok=True)
            return {"stage": "health", "verdict": "reject", "why": "upload check failed: " + "; ".join(lint[:4]) + (" ..." if len(lint) > 4 else ""),
                    "games": 0, "flagged": 0, "runs": 0, "failed_pairs": 0, "mean": None, "se": None, "min_detectable": None,
                    "rechecks": [], "upload_lint": lint}, []
    # the loop plays a folder through its c_report.py, the platform through its main.py: they must behave the same
    # (2026-11-20: bots/v4d/c_report.py ran the folder defaults with the spike axis on, main.py turned it off)
    if root is not None:
        for bot in (decl["candidate"], decl.get("champion")):
            if bot and os.path.isdir(os.path.join(root, bot)) and os.path.exists(os.path.join(root, bot, "c_report.py")):
                mp0 = st["maps"][0]
                g1 = kit.game(bot, st["opponent"], mp0, st["seed"])
                g2 = kit.game(bot.rstrip("/") + "/c_report.py", st["opponent"], mp0, st["seed"])
                k1 = (g1.get("ran"), g1.get("winner"), g1.get("a_ti"), g1.get("b_ti"))
                k2 = (g2.get("ran"), g2.get("winner"), g2.get("a_ti"), g2.get("b_ti"))
                rechecks.append({"kind": "entry_consistency", "bot": bot, "map": mp0, "main": list(k1), "report": list(k2),
                                 "outcome": "same" if k1 == k2 else "different"})
                if k1 != k2:
                    os.makedirs(os.path.join(outdir, "health"), exist_ok=True)
                    return {"stage": "health", "verdict": "reject", "games": 0, "flagged": 1, "runs": 2, "failed_pairs": 0,
                            "why": "entry mismatch: %s main.py %s vs c_report.py %s on %s" % (bot, k1, k2, mp0),
                            "mean": None, "se": None, "min_detectable": None, "rechecks": rechecks}, []
    for mp in st["maps"]:
        for seat in st["seats"]:
            h = kit.health(decl["candidate"], st["opponent"], mp, st["seed"], seat)
            why = _health_flags(h, st)
            row = {"map": mp, "seat": seat, "result": h, "flags": why}
            if why == ["tle"] and h["ran"]:
                # only turns over 10 ms: play this game again alone; reject only if it shows again (a loaded machine is no defect)
                h2 = kit.health(decl["candidate"], st["opponent"], mp, st["seed"], seat)
                why2 = _health_flags(h2, st)
                row["recheck"] = {"result": h2, "flags": why2}
                rechecks.append({"map": mp, "seat": seat, "first_tle": h["tle"], "second_tle": h2["tle"], "second_flags": why2,
                                 "outcome": "kept" if why2 else "cleared"})
                why = why2
                row["flags"] = why
            if why and h["ran"] and set(why) <= {"ti=0", "bld<3"} and decl.get("champion"):
                # idle flags only: if the champion shows the same flags in the same game set-up, the map makes this seat lose before
                # it can build (iteration 006, b144 seat B: v3 itself 0 Ti); that is no new defect of the candidate
                hc = kit.health(decl["champion"], st["opponent"], mp, st["seed"], seat)
                whyc = _health_flags(hc, st)
                same = bool(whyc) and set(why) <= set(whyc)
                row["champion_check"] = {"result": hc, "flags": whyc, "outcome": "cleared" if same else "kept"}
                rechecks.append({"map": mp, "seat": seat, "kind": "champion_same_flags", "candidate_flags": why, "champion_flags": whyc,
                                 "outcome": "cleared" if same else "kept"})
                if same:
                    why = []
                    row["flags"] = why
            rows.append(row)
            if why:
                flagged.append("%s seat %s: %s" % (mp, seat, ",".join(why)))
    os.makedirs(os.path.join(outdir, "health"), exist_ok=True)
    with open(os.path.join(outdir, "health", "games.jsonl"), "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    nruns = len(rows) + len(rechecks)
    s = {"stage": "health", "verdict": "reject" if flagged else "pass", "why": "; ".join(flagged[:6]) + (" ..." if len(flagged) > 6 else ""),
         "games": len(rows), "flagged": len(flagged), "runs": nruns, "failed_pairs": 0, "mean": None, "se": None, "min_detectable": None,
         "rechecks": rechecks}
    return s, rows


def stage_offswitch(kit, decl, cfg, outdir):
    """Off-switch configuration vs champion on the same games. -> stage summary, or None when the proposal gave no off_candidate."""
    off = decl.get("off_switch")
    if not off:
        return None
    diffs, games = [], []
    for mp in off["maps"]:
        ga = kit.game(off["candidate"], off["opponent"], mp, off["seed"])
        gb = kit.game(decl["champion"], off["opponent"], mp, off["seed"])
        key = lambda g: (g["ran"], g["winner"], g["a_ti"], g["b_ti"])      # noqa: E731
        row = {"map": mp, "off": ga, "champion": gb, "equal": key(ga) == key(gb) and ga["ran"]}
        if not row["equal"]:
            gc = kit.game(decl["champion"], off["opponent"], mp, off["seed"])      # does the champion reproduce itself?
            row["champion_again"] = gc
            row["champion_reproducible"] = key(gc) == key(gb)
            diffs.append(mp)
        games.append(row)
    os.makedirs(os.path.join(outdir, "offswitch"), exist_ok=True)
    with open(os.path.join(outdir, "offswitch", "games.jsonl"), "w", encoding="utf-8") as f:
        for r in games:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    runs = sum(2 + (1 if "champion_again" in r else 0) for r in games)
    if diffs:
        nr = sum(1 for r in games if r.get("champion_reproducible") is False)
        why = "off-switch configuration differs from the champion on %d of %d maps (%s)%s" % (
            len(diffs), len(games), ", ".join(diffs), "; the champion itself did not reproduce on %d of them" % nr if nr else "")
        verdict = "void"
    else:
        why, verdict = "off-switch configuration equals the champion on %d of %d maps" % (len(games), len(games)), "pass"
    return {"stage": "offswitch", "verdict": verdict, "why": why, "games": len(games), "differing": len(diffs), "runs": runs,
            "failed_pairs": 0, "mean": None, "se": None, "min_detectable": None}


def _undec(res):
    return "valid pairs %s of %s, clusters %s (m: valid %s, clusters %s)" % (
        res.get("valid"), res.get("n_registered"), res.get("clusters"), res.get("m_valid"), res.get("m_clusters"))


def stage_select(kit, decl, cfg, outdir, workers):
    res, rows = run_score(kit, decl["stages"]["select"], decl["candidate"], decl["champion"], decl["budget"], outdir, "select", workers)
    if res.get("m_verdict") in ("invalid", "NA", None) or res.get("m_mean") is None:
        out, why = "undecidable", _undec(res)
    elif res["m_mean"] <= 0:
        out, why = "reject", "cluster mean of m %.4f <= 0 (d %s)" % (res["m_mean"], "%.3f" % res["mean"] if res.get("mean") is not None else "-")
    else:
        out, why = "pass", "cluster mean of m %.4f > 0 (d %s)" % (res["m_mean"], "%.3f" % res["mean"] if res.get("mean") is not None else "-")
    return summarize("select", res, rows, out, why, "m"), rows


def stage_confirm_new(kit, decl, cfg, outdir, workers):
    res, rows = run_score(kit, decl["stages"]["confirm_new"], decl["candidate"], decl["champion"], decl["budget"], outdir, "confirm_new", workers)
    if res.get("m_verdict") in ("invalid", "NA", None) or res.get("verdict") in ("invalid", "NA", "same", None) or res.get("mean") is None:
        out, why = "undecidable", _undec(res)
    elif res["m_verdict"] == "W" and res["mean"] >= 0:
        out, why = "pass", "cluster mean of m %.4f > 2 SE (SE %.4f) and cluster mean of d %.3f >= 0" % (res["m_mean"], res["m_se"], res["mean"])
    elif res["m_verdict"] != "W":
        out, why = "reject", "cluster mean of m %.4f within or below 2 SE (SE %s); d %.3f" % (
            res["m_mean"], "%.4f" % res["m_se"] if res["m_se"] is not None else "-", res["mean"])
    else:
        out, why = "reject", "cluster mean of m %.4f > 2 SE but cluster mean of d %.3f < 0" % (res["m_mean"], res["mean"])
    return summarize("confirm_new", res, rows, out, why, "m"), rows


def stage_confirm_pool(kit, decl, cfg, outdir, workers):
    res, rows = run_score(kit, decl["stages"]["confirm_pool"], decl["candidate"], decl["champion"], decl["budget"], outdir, "confirm_pool", workers)
    v = res.get("verdict")
    mtxt = "m %s" % ("%.4f" % res["m_mean"] if res.get("m_mean") is not None else "-")
    if v in ("invalid", "NA", "same") or res.get("mean") is None:
        out, why = "undecidable", _undec(res)
    elif res["mean"] < 0:
        out, why = "reject", "cluster mean of d %.3f < 0 (%s)" % (res["mean"], mtxt)
    else:
        out, why = "pass", "cluster mean of d %.3f >= 0 (%s)" % (res["mean"], mtxt)
    return summarize("confirm_pool", res, rows, out, why, "d"), rows


def target_delta(rows_c, rows_b):
    """Per-unit differences (candidate vs target) - (champion vs target), matched by unit id, then averaged per map.
    -> {"d": {...}, "m": {...}}, each {valid (paired units), maps, mean (of map means), se, per_map}."""
    out = {}
    for key in ("d", "m"):
        def idx(rows):
            return {r["unit"]: (r["cluster"], r[key]) for r in rows if r.get(key) is not None and r["d"] is not None}
        a, b = idx(rows_c), idx(rows_b)
        units = sorted(set(a) & set(b))
        g = {}
        for u in units:
            g.setdefault(a[u][0], []).append(a[u][1] - b[u][1])
        cm = {c: sum(v) / len(v) for c, v in g.items()}
        n, mean, se = stats.mean_se(list(cm.values()))
        out[key] = {"valid": len(units), "maps": n, "mean": mean, "se": se, "per_map": cm}
    return out


def _target_stage(kit, decl, outdir, workers, name, stage_key):
    st = decl["stages"][stage_key]
    tgt = decl["target"]["path"]
    rc_res, rc = run_score(kit, st, decl["candidate"], tgt, decl["budget"], outdir, name + "/cand_vs_target", workers)
    rb_res, rb = run_score(kit, st, decl["champion"], tgt, decl["budget"], outdir, name + "/champ_vs_target", workers)
    dl = target_delta(rc, rb)
    n_reg = len(st["maps"]) * (st["seeds"][1] - st["seeds"][0] + 1)
    dm, dd = dl["m"], dl["d"]
    ok = (race.enough(dm["valid"], n_reg) and dm["maps"] >= 2 and dm["mean"] is not None and dd["mean"] is not None
          and dm["se"] is not None and dd["se"] is not None)
    pm = {}
    for mp in sorted(set(dm["per_map"]) | set(dd["per_map"])):
        pm[mp] = {"dm": dm["per_map"].get(mp), "dd": dd["per_map"].get(mp)}
    summ = {"stage": stage_key, "mode": "target", "target": tgt, "metric": "delta_m" if stage_key != "confirm_pool" else "delta_d",
            "n_registered": n_reg, "valid": dm["valid"], "clusters": dm["maps"], "mean": dm["mean"], "se": dm["se"],
            "d_mean": dd["mean"], "d_se": dd["se"], "m_mean": dm["mean"], "m_se": dm["se"],
            "min_detectable": MDE_FACTOR * dm["se"] if dm["se"] is not None else None,
            "min_detectable_d": MDE_FACTOR * dd["se"] if dd["se"] is not None else None,
            "cand_vs_target": {"d_mean": rc_res.get("mean"), "m_mean": rc_res.get("m_mean")},
            "champ_vs_target": {"d_mean": rb_res.get("mean"), "m_mean": rb_res.get("m_mean")},
            "per_map_delta": pm, "runs": _runs(rc) + _runs(rb), "failed_pairs": _failed(rc) + _failed(rb)}
    common.write_json(os.path.join(outdir, name, "deltas.json"), {"per_map_delta": pm, "d": {k: v for k, v in dd.items() if k != "per_map"},
                                                                  "m": {k: v for k, v in dm.items() if k != "per_map"}})
    return summ, ok, dm, dd, rc + rb


def _fmt(x):
    return "%.4f" % x if x is not None else "-"


def stage_select_target(kit, decl, cfg, outdir, workers):
    s, ok, dm, dd, rows = _target_stage(kit, decl, outdir, workers, "select_target", "select")
    if not ok:
        s["verdict"], s["why"] = "undecidable", "paired units %s of %s, maps %s" % (dm["valid"], s["n_registered"], dm["maps"])
    elif dm["mean"] <= 0:
        s["verdict"], s["why"] = "reject", "cluster mean of delta m %.4f <= 0 vs target (delta d %.3f)" % (dm["mean"], dd["mean"])
    else:
        s["verdict"], s["why"] = "pass", "cluster mean of delta m %.4f > 0 vs target (delta d %.3f)" % (dm["mean"], dd["mean"])
    return s, rows


def stage_confirm_new_target(kit, decl, cfg, outdir, workers):
    s, ok, dm, dd, rows = _target_stage(kit, decl, outdir, workers, "confirm_new_target", "confirm_new")
    if not ok:
        s["verdict"], s["why"] = "undecidable", "paired units %s of %s, maps %s" % (dm["valid"], s["n_registered"], dm["maps"])
    elif stats.verdict(dm["mean"], dm["se"], dm["maps"]) == "A" and dd["mean"] >= 0:
        s["verdict"], s["why"] = "pass", "cluster mean of delta m %.4f > 2 SE (SE %.4f) and delta d %.3f >= 0 vs target" % (dm["mean"], dm["se"], dd["mean"])
    elif stats.verdict(dm["mean"], dm["se"], dm["maps"]) != "A":
        s["verdict"], s["why"] = "reject", "cluster mean of delta m %.4f within or below 2 SE (SE %.4f); delta d %.3f" % (dm["mean"], dm["se"], dd["mean"])
    else:
        s["verdict"], s["why"] = "reject", "cluster mean of delta m %.4f > 2 SE but delta d %.3f < 0" % (dm["mean"], dd["mean"])
    return s, rows


def stage_confirm_pool_target(kit, decl, cfg, outdir, workers):
    s, ok, dm, dd, rows = _target_stage(kit, decl, outdir, workers, "confirm_pool_target", "confirm_pool")
    if not ok:
        s["verdict"], s["why"] = "undecidable", "paired units %s of %s, maps %s" % (dm["valid"], s["n_registered"], dm["maps"])
    elif dd["mean"] < 0:
        s["verdict"], s["why"] = "reject", "cluster mean of delta d %.3f < 0 vs target (delta m %s)" % (dd["mean"], _fmt(dm["mean"]))
    else:
        s["verdict"], s["why"] = "pass", "cluster mean of delta d %.3f >= 0 vs target (delta m %s)" % (dd["mean"], _fmt(dm["mean"]))
    return s, rows


def stage_champion_guard(kit, decl, cfg, outdir, workers):
    res, rows = run_score(kit, decl["stages"]["champion_guard"], decl["candidate"], decl["champion"], decl["budget"], outdir, "champion_guard", workers)
    if res.get("verdict") in ("invalid", "NA", "same", None) or res.get("mean") is None or res.get("se") is None:
        out, why = "undecidable", _undec(res)
    elif stats.verdict(res["mean"], res["se"], res["clusters"]) == "B":
        out, why = "reject", "cluster mean of d %.3f < -2 SE (SE %.3f) against the champion" % (res["mean"], res["se"])
    else:
        out, why = "pass", "cluster mean of d %.3f not below -2 SE (SE %.3f) against the champion" % (res["mean"], res["se"])
    return summarize("champion_guard", res, rows, out, why, "d"), rows


def stage_gauntlet(kit, decl, cfg, outdir, workers):
    st = decl["stages"]["gauntlet"]
    per, allrows = [], []
    worst = "pass"
    for op in decl["opponents"]:
        rc_res, rc = run_score(kit, st, decl["candidate"], op["path"], decl["budget"], outdir, "gauntlet/%s_cand" % op["name"], workers)
        rb_res, rb = run_score(kit, st, decl["champion"], op["path"], decl["budget"], outdir, "gauntlet/%s_champ" % op["name"], workers)
        allrows += rc + rb
        n_reg = rc_res.get("n_registered", 0)
        mc, mb = per_map(rc), per_map(rb)
        common_maps = sorted(set(mc) & set(mb))
        diffs = [mc[m] - mb[m] for m in common_maps]
        n, mean, se = stats.mean_se(diffs)
        ok = race.enough(rc_res.get("valid", 0), n_reg) and race.enough(rb_res.get("valid", 0), n_reg)
        if not ok or n < 2:
            v, why = "undecidable", "valid pairs %s / %s of %s, common maps %d" % (rc_res.get("valid"), rb_res.get("valid"), n_reg, n)
        else:
            sv = stats.verdict(mean, se, n)
            v = "reject" if sv == "B" else "pass"
            why = "diff mean %.3f, SE %.3f over %d maps" % (mean, se, n)
        per.append({"opponent": op["name"], "verdict": v, "why": why, "diff_mean": mean, "se": se, "maps": n,
                    "min_detectable": MDE_FACTOR * se if se is not None else None,
                    "cand_mean": rc_res.get("mean"), "champ_mean": rb_res.get("mean")})
        if v == "reject":
            worst = "reject"
        elif v == "undecidable" and worst != "reject":
            worst = "undecidable"
    why = "; ".join("%s: %s %s" % (p["opponent"], p["verdict"], p["why"]) for p in per)
    s = {"stage": "gauntlet", "verdict": worst, "why": why, "per_opponent": per, "runs": _runs(allrows), "failed_pairs": _failed(allrows),
         "mean": None, "se": None, "min_detectable": None}
    return s, allrows


def judge(paths, decl, kit, cfg, outdir, workers=1, continue_on_fail=False):
    """Run the stages of a declaration. Pure with respect to the loop state. -> result dict."""
    os.makedirs(outdir, exist_ok=True)
    stages, runs, failed, first_bad = [], 0, 0, None
    new_ran = False
    plan = [("health", lambda: stage_health(kit, decl, cfg, outdir, paths.root)),
            ("select", lambda: stage_select(kit, decl, cfg, outdir, workers)),
            ("confirm_new", lambda: stage_confirm_new(kit, decl, cfg, outdir, workers)),
            ("confirm_pool", lambda: stage_confirm_pool(kit, decl, cfg, outdir, workers)),
            ("gauntlet", lambda: stage_gauntlet(kit, decl, cfg, outdir, workers))]
    if decl.get("target"):
        plan = [plan[0],
                ("select", lambda: stage_select_target(kit, decl, cfg, outdir, workers)),
                ("champion_guard", lambda: stage_champion_guard(kit, decl, cfg, outdir, workers)),
                ("confirm_new", lambda: stage_confirm_new_target(kit, decl, cfg, outdir, workers)),
                ("confirm_pool", lambda: stage_confirm_pool_target(kit, decl, cfg, outdir, workers)),
                plan[4]]
    off_note = {"verdict": "skipped", "why": "끈 스위치 점검 없음"}
    for name, fn in plan:
        s, rows = fn()
        if name == "confirm_new":
            new_ran = True
        stages.append(s)
        if name == "health" and s["verdict"] == "pass":
            so = stage_offswitch(kit, decl, cfg, outdir)
            if so is not None:
                off_note = {"verdict": so["verdict"], "why": so["why"]}
                stages.append(so)
                runs += so["runs"]
                if so["verdict"] != "pass":
                    first_bad = first_bad or so
                    if not continue_on_fail:
                        break
        runs += s.get("runs", 0)
        failed += s.get("failed_pairs", 0)
        if s["verdict"] != "pass" and first_bad is None:
            first_bad = s
        if s["verdict"] != "pass" and not continue_on_fail:
            break
    if first_bad is None:
        verdict = PASS
    elif any(s["verdict"] == "void" for s in stages):
        verdict = VOID
    elif any(s["verdict"] == "reject" for s in stages):
        verdict = REJECT
    else:
        verdict = UNDEC
    res = {"verdict": verdict, "stage_of_verdict": (first_bad or {}).get("stage"), "stages": stages, "runs": runs, "failed_pairs": failed,
           "new_maps_ran": decl["stages"]["confirm_new"]["maps"] if new_ran else [], "offswitch": off_note,
           "health_rechecks": [dict(r, stage="health") for st_ in stages if st_["stage"] == "health" for r in st_.get("rechecks", [])]}
    common.write_json(os.path.join(outdir, "record.json"), {"declaration_n": decl["n"], "result": res})
    return res


# ------------------------------------------------------------------ conclusion (state change, ledger)

def conclude(paths, cfg, state, opponents, decl, res, protection_note=None, smoke=False, protection_problems=None):
    """Write the ledger line; return (new_state, new_opponents). With smoke the state and the opponents come back unchanged."""
    import copy
    st, ops = copy.deepcopy(state), copy.deepcopy(opponents)
    n, verdict = decl["n"], res["verdict"]
    axis = decl["axis"]
    if verdict != VOID:
        for mp in res.get("new_maps_ran", []):
            st["bank_used"][mp] = n
        st["runs_total"] = st.get("runs_total", 0) + res.get("runs", 0)
        st["runs_failed"] = st.get("runs_failed", 0) + res.get("failed_pairs", 0)
        st["consecutive_invalid"] = 0
        st["last_success"] = common.now()
        fails = st.setdefault("axis_fails", {})
        if verdict == PASS:
            st["passes"] = st.get("passes", 0) + 1
            fails[axis] = 0
            ops["opponents"].append({"name": "prev_%s" % os.path.basename(decl["champion"].rstrip("/")).replace(".py", ""),
                                     "path": decl["champion"], "kind": "former_champion", "added_iteration": n})
            st["champion"] = decl["candidate"]
        else:
            fails[axis] = fails.get(axis, 0) + 1
            if fails[axis] >= cfg["axis_close_after"] and axis not in st["closed_axes"]:
                st["closed_axes"].append(axis)
    else:
        st["consecutive_invalid"] = st.get("consecutive_invalid", 0) + 1
    if not smoke and verdict != VOID:      # the number rises when a verdict is reached (pass, reject, undecidable), not on a void iteration
        st["iteration"] = max(st["iteration"], n)
    entry = {"event": "result", "n": n, "kind": decl["kind"], "smoke": smoke, "era": decl["era"], "id": decl["id"], "decl_sha256": common.sha_file(
        os.path.join(paths.declarations, "%s.json" % decl["id"])) if os.path.exists(os.path.join(paths.declarations, "%s.json" % decl["id"])) else None,
        "candidate": decl["candidate"], "champion": decl["champion"], "axis": axis, "verdict": verdict,
        **({"target": decl["target"]["path"], "local_target": decl["target"]["local_target"]} if decl.get("target") else {}),
        "stage_of_verdict": res.get("stage_of_verdict"), "stages": res.get("stages", []), "protection_problems": protection_problems or [],
        "protection_note": protection_note, "offswitch": res.get("offswitch"), "health_rechecks": res.get("health_rechecks", []),
        "new_maps_used": res.get("new_maps_ran", []), "runs": res.get("runs", 0),
        "failed_pairs": res.get("failed_pairs", 0), "champion_after": st["champion"] if not smoke else state["champion"],
        "opponents": opponents["opponents"] if smoke or verdict != PASS else ops["opponents"]}
    common.ledger_append(paths, entry)
    if smoke:
        return state, opponents
    return st, ops
