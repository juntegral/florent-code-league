"""The referee of the improvement loop (docs/loop-v0.md 1.3). No language model in here: a declaration file is written and its
sha256 goes into the ledger before anything runs; the verdict is computed from that file and the measured pairs alone.

Stages, in order (a stage that fails ends the iteration unless `continue_on_fail`, used by the dry run):
  (ga) protection check -- loop/protect.py, plus proposal present, candidate in bots/, opponents append-only, era unchanged
  (na) health           -- candidate in seat A and in seat B on every select map: titanium collected 0, fewer than 3 buildings,
                           an exception or a time cut => reject
  (da) select race      -- candidate vs champion on the select maps; cluster mean <= 0 => reject
  (ra) confirmation     -- on N_new bank maps never used before: cluster mean > 2 SE. On the pool's confirm maps: mean >= 0.
  (ma) gauntlet         -- per opponent, on the same maps: candidate's result minus champion's result, mean over maps;
                           below -2 SE => reject
Verdicts: pass / reject / undecidable (too few valid pairs or fewer than 2 map clusters); every stage prints the smallest
difference it could detect (2.8 x SE). Games go through harness/core race.score with --cluster-stats semantics, so the unit of
independence is the map. Standard library only."""
import json
import os

from loop import common, bank, protect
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
    decl = {
        "schema": 1, "id": decl_id or "%03d" % n, "n": n, "kind": kind, "era": state["era"], "axis": axis,
        "candidate": candidate, "champion": state["champion"],
        "candidate_sha256": common.sha_tree(os.path.join(paths.root, candidate)),
        "champion_sha256": common.sha_tree(os.path.join(paths.root, state["champion"])),
        "opponents": [{"name": o["name"], "path": o["path"]} for o in opponents],
        "budget": cfg["budget"],
        "bank_fresh_unused_before": len(bank.fresh_unused(paths, state)),
        "min_detectable": "%.1f x SE per stage" % MDE_FACTOR,
        "stages": {
            "health": {"maps": sel, "seats": ["A", "B"], "seed": sd("health", "seeds_select")[0], "opponent": state["champion"],
                       "tle_over10_max": cfg["tle_over10_max"], "rule": "reject if ti collected 0, buildings < 3, exception or time cut"},
            "select": {"maps": sel, "seeds": sd("select", "seeds_select"), "rule": "reject if cluster mean <= 0"},
            "confirm_new": {"maps": new_maps, "seeds": sd("new", "seeds_new"), "rule": "pass if cluster mean > 2 SE"},
            "confirm_pool": {"maps": pool_c, "seeds": sd("pool", "seeds_pool"), "rule": "reject if cluster mean < 0"},
            "gauntlet": {"maps": gaunt, "seeds": sd("gauntlet", "seeds_gauntlet"),
                         "rule": "per opponent: reject if mean over maps of (candidate - champion) < -2 SE"},
        },
    }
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
    if not smoke and not os.path.exists(os.path.join(paths.proposals, "%s.md" % decl["id"])):
        probs.append("loop/proposals/%s.md is missing" % decl["id"])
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


def summarize(name, res, rows, verdict, why):
    se = res.get("se")
    return {"stage": name, "verdict": verdict, "why": why, "n_registered": res.get("n_registered"), "valid": res.get("valid"),
            "clusters": res.get("clusters"), "mean": res.get("mean"), "se": se,
            "min_detectable": (MDE_FACTOR * se) if se is not None else None, "harness_verdict": res.get("verdict"),
            "pos_clusters": res.get("pos_clusters"), "neg_clusters": res.get("neg_clusters"),
            "runs": _runs(rows), "failed_pairs": _failed(rows)}


def per_map(rows):
    g = {}
    for r in rows:
        if r["d"] is not None:
            g.setdefault(r["cluster"], []).append(r["d"])
    return {k: sum(v) / len(v) for k, v in g.items()}


def stage_health(kit, decl, cfg, outdir):
    st = decl["stages"]["health"]
    rows, flagged = [], []
    for mp in st["maps"]:
        for seat in st["seats"]:
            h = kit.health(decl["candidate"], st["opponent"], mp, st["seed"], seat)
            why = []
            if not h["ran"] and h.get("detail") != "timeout":
                why.append("exc" if h["exceptions"] else "no_result")
            if h["ran"] and (h["ti"] is None or h["ti"] == 0):
                why.append("ti=0")
            if h["ran"] and (h["buildings"] is None or h["buildings"] < 3):
                why.append("bld<3")
            if h["exceptions"] and "exc" not in why:
                why.append("exc")
            if h["tle"] > st["tle_over10_max"]:
                why.append("tle")
            rows.append({"map": mp, "seat": seat, "result": h, "flags": why})
            if why:
                flagged.append("%s seat %s: %s" % (mp, seat, ",".join(why)))
    os.makedirs(os.path.join(outdir, "health"), exist_ok=True)
    with open(os.path.join(outdir, "health", "games.jsonl"), "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    s = {"stage": "health", "verdict": "reject" if flagged else "pass", "why": "; ".join(flagged[:6]) + (" ..." if len(flagged) > 6 else ""),
         "games": len(rows), "flagged": len(flagged), "runs": len(rows), "failed_pairs": 0, "mean": None, "se": None, "min_detectable": None}
    return s, rows


def stage_select(kit, decl, cfg, outdir, workers):
    res, rows = run_score(kit, decl["stages"]["select"], decl["candidate"], decl["champion"], decl["budget"], outdir, "select", workers)
    v = res.get("verdict")
    if v in ("invalid", "NA", "same") or res.get("mean") is None:
        out, why = "undecidable", "valid pairs %s of %s, clusters %s" % (res.get("valid"), res.get("n_registered"), res.get("clusters"))
    elif res["mean"] <= 0:
        out, why = "reject", "cluster mean %.3f <= 0" % res["mean"]
    else:
        out, why = "pass", "cluster mean %.3f > 0" % res["mean"]
    return summarize("select", res, rows, out, why), rows


def stage_confirm_new(kit, decl, cfg, outdir, workers):
    res, rows = run_score(kit, decl["stages"]["confirm_new"], decl["candidate"], decl["champion"], decl["budget"], outdir, "confirm_new", workers)
    v = res.get("verdict")
    if v in ("invalid", "NA", "same"):
        out, why = "undecidable", "valid pairs %s of %s, clusters %s" % (res.get("valid"), res.get("n_registered"), res.get("clusters"))
    elif v == "W":
        out, why = "pass", "cluster mean %.3f > 2 SE (SE %.3f)" % (res["mean"], res["se"])
    else:
        out, why = "reject", "cluster mean %.3f within or below 2 SE (SE %s)" % (res["mean"], "%.3f" % res["se"] if res["se"] is not None else "-")
    return summarize("confirm_new", res, rows, out, why), rows


def stage_confirm_pool(kit, decl, cfg, outdir, workers):
    res, rows = run_score(kit, decl["stages"]["confirm_pool"], decl["candidate"], decl["champion"], decl["budget"], outdir, "confirm_pool", workers)
    v = res.get("verdict")
    if v in ("invalid", "NA", "same") or res.get("mean") is None:
        out, why = "undecidable", "valid pairs %s of %s, clusters %s" % (res.get("valid"), res.get("n_registered"), res.get("clusters"))
    elif res["mean"] < 0:
        out, why = "reject", "cluster mean %.3f < 0" % res["mean"]
    else:
        out, why = "pass", "cluster mean %.3f >= 0" % res["mean"]
    return summarize("confirm_pool", res, rows, out, why), rows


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
    plan = [("health", lambda: stage_health(kit, decl, cfg, outdir)),
            ("select", lambda: stage_select(kit, decl, cfg, outdir, workers)),
            ("confirm_new", lambda: stage_confirm_new(kit, decl, cfg, outdir, workers)),
            ("confirm_pool", lambda: stage_confirm_pool(kit, decl, cfg, outdir, workers)),
            ("gauntlet", lambda: stage_gauntlet(kit, decl, cfg, outdir, workers))]
    for name, fn in plan:
        s, rows = fn()
        if name == "confirm_new":
            new_ran = True
        stages.append(s)
        runs += s.get("runs", 0)
        failed += s.get("failed_pairs", 0)
        if s["verdict"] != "pass" and first_bad is None:
            first_bad = s
        if s["verdict"] != "pass" and not continue_on_fail:
            break
    if first_bad is None:
        verdict = PASS
    elif any(s["verdict"] == "reject" for s in stages):
        verdict = REJECT
    else:
        verdict = UNDEC
    res = {"verdict": verdict, "stage_of_verdict": (first_bad or {}).get("stage"), "stages": stages, "runs": runs, "failed_pairs": failed,
           "new_maps_ran": decl["stages"]["confirm_new"]["maps"] if new_ran else []}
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
    st["iteration"] = max(st["iteration"], n) if not smoke else st["iteration"]
    entry = {"event": "result", "n": n, "kind": decl["kind"], "smoke": smoke, "era": decl["era"], "id": decl["id"], "decl_sha256": common.sha_file(
        os.path.join(paths.declarations, "%s.json" % decl["id"])) if os.path.exists(os.path.join(paths.declarations, "%s.json" % decl["id"])) else None,
        "candidate": decl["candidate"], "champion": decl["champion"], "axis": axis, "verdict": verdict,
        "stage_of_verdict": res.get("stage_of_verdict"), "stages": res.get("stages", []), "protection_problems": protection_problems or [],
        "protection_note": protection_note, "new_maps_used": res.get("new_maps_ran", []), "runs": res.get("runs", 0),
        "failed_pairs": res.get("failed_pairs", 0), "champion_after": st["champion"] if not smoke else state["champion"],
        "opponents": opponents["opponents"] if smoke or verdict != PASS else ops["opponents"]}
    common.ledger_append(paths, entry)
    if smoke:
        return state, opponents
    return st, ops
