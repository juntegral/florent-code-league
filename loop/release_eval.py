"""Release evaluation (docs/loop-v0.md section 2, "봉한 채점용 다섯"): the champion, sealed, against every opponent of the pool on the
five sealed score maps (`harness/pool_split.json`, split "score"), pairs with the seats swapped, map-level statistics. This is the
only script that may read the sealed maps (loop/protect.py leaves this file out of its name scan, and nothing else in loop/ may
name them). Table and records go to loop/releases/NNN/ with the maps shown as S1..S5, never by name.

  python3 -I loop/release_eval.py [--workers W] [--backend FILE] [--counter-file F --game-cap K] [--no-path-check]

Rules: refused when the protection check finds a problem, when the era changed, or when the sealed maps were used too often
(`referee.score_use_allowed`: one use per 10 passes). The first release evaluation is allowed whatever the number of passes (it
measures the floor of the reference champion). Before anything runs the declaration (loop/releases/NNN/declaration.json) is
written and its sha256 goes into the ledger (event `release_declared`); `state["score_uses"]` goes up by one at that moment, so a
crashed run does not give a free retry. The result goes into the ledger as `release_result`. Run by the orchestrator, not by the
loop. Exit: 0 done, 3 refused."""
import argparse
import json
import os
import sys

if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from loop import common, protect, referee, run_iteration as ri  # noqa: E402
from tools import upload_lint  # noqa: E402
from harness.core import race  # noqa: E402


def allowed(state):
    """-> (ok, reason). The first use is always allowed; later ones follow referee.score_use_allowed."""
    uses = state.get("score_uses", 0)
    if uses == 0:
        return True, "first release evaluation (allowed whatever the number of passes)"
    if referee.score_use_allowed(state):
        return True, "use %d of the sealed maps, %d passes" % (uses + 1, state.get("passes", 0))
    need = (uses + 1) * 10
    return False, "sealed maps already used %d time(s); the next use needs %d passes, there are %d" % (uses, need, state.get("passes", 0))


def score_maps(paths):
    return list(common.read_json(paths.pool_split)["split"]["score"])


def build_declaration(paths, cfg, state, opponents, rid):
    maps = score_maps(paths)
    seeds = int(cfg["release_seeds"])
    lo = int(cfg["release_seed_base"]) + (int(rid) - 1) * seeds
    return {"schema": 1, "id": rid, "kind": "release", "era": state["era"], "champion": state["champion"],
            "champion_sha256": common.sha_tree(os.path.join(paths.root, state["champion"])), "passes": state.get("passes", 0),
            "opponents": [{"name": o["name"], "path": o["path"]} for o in opponents],
            "n_maps": len(maps), "score_maps_sha256": common.sha_text(",".join(sorted(maps))), "labels": ["S%d" % (i + 1) for i in range(len(maps))],
            "seeds": [lo, lo + seeds - 1], "budget": cfg["budget"], "unit": "map:seed, pair = both seat assignments",
            "min_detectable": "%.1f x SE" % referee.MDE_FACTOR}


def _anon(rows, label_of):
    out = []
    for r in rows:
        r = dict(r)
        lab = label_of[r["cluster"]]
        r["unit"] = lab + ":" + r["unit"].rpartition(":")[2]
        r["cluster"] = lab
        out.append(r)
    return out


def table_md(decl, per, overall):
    labs = decl["labels"]
    L = ["# 출시 평가 %s" % decl["id"], "", "챔피언 `%s`, 통과 %d번, 시대 `%s`, 채점용 맵 %d개(S1..S%d), seed %d..%d, 예산 %s." % (
        decl["champion"], decl["passes"], decl["era"][:12], decl["n_maps"], decl["n_maps"], decl["seeds"][0], decl["seeds"][1], decl["budget"]),
        "d = 챔피언 쪽 쌍 점수 평균(자리 바꾼 두 판, -1..1). 통계의 단위는 맵이다. 검출 가능한 최소 차이 = %s." % decl["min_detectable"], "",
        "| 상대 | 유효/등록 쌍 | 평균 d | SE | 최소 차이 | 판정 | 평균 m(참고) | " + " | ".join(labs) + " |", "|---|---|---|---|---|---|---|" + "---|" * len(labs)]
    f = lambda v, p="%+.3f": (p % v) if v is not None else "-"      # noqa: E731
    for q in per:
        L.append("| %s | %s/%s | %s | %s | %s | %s | %s | %s |" % (
            q["opponent"], q["valid"], q["n_registered"], f(q["mean"]), f(q["se"], "%.3f"), f(q["min_detectable"], "%.3f"), q["verdict"],
            f(q.get("m_mean"), "%+.4f"),
            " | ".join(f(q["per_map"].get(l), "%+.2f") for l in labs)))
    L += ["", "상대 전체의 평균 d(상대별 평균의 단순 평균): %s, 가장 낮은 상대: %s (%s)." % (
        f(overall["mean_of_means"]), overall["worst"], f(overall["worst_mean"])), ""]
    return "\n".join(L) + "\n"


def run(paths, kit, workers=1, changed="auto", log=print):
    cfg = common.load_config(paths)
    state = common.read_json(paths.state)
    opponents = common.read_json(paths.opponents)["opponents"]
    probs, _ = protect.check_all(paths, changed=changed)
    if probs:
        for p in probs:
            log("REFUSED %s" % p)
        return {"refused": probs}
    if ri.compute_era(paths, kit) != state["era"]:
        log("REFUSED new era (CLI version or pool map list changed)")
        return {"refused": ["new era"]}
    lint = upload_lint.lint(os.path.join(paths.root, state["champion"]))
    if lint:                      # a champion the server's upload check would reject is not evaluated (nothing is declared or counted)
        for p in lint:
            log("REFUSED upload check of %s: %s" % (state["champion"], p))
        return {"refused": ["upload check of the champion failed: " + "; ".join(lint[:4])]}
    ok, why = allowed(state)
    if not ok:
        log("REFUSED %s" % why)
        return {"refused": [why]}
    rid = "%03d" % (state.get("score_uses", 0) + 1)
    outdir = os.path.join(paths.releases, rid)
    if os.path.exists(outdir):
        log("REFUSED release folder %s exists" % rid)
        return {"refused": ["release folder exists"]}
    decl = build_declaration(paths, cfg, state, opponents, rid)
    os.makedirs(outdir)
    dp = os.path.join(outdir, "declaration.json")
    with open(dp, "wb") as f:
        f.write(common.canon_bytes(decl))
    sha = common.sha_file(dp)
    common.ledger_append(paths, {"event": "release_declared", "id": rid, "decl_sha256": sha, "champion": decl["champion"],
                                 "champion_sha256": decl["champion_sha256"], "why_allowed": why})
    state["score_uses"] = state.get("score_uses", 0) + 1          # counted when it starts: a crash gives no free retry
    common.write_json(paths.state, state)
    maps = score_maps(paths)
    label_of = {m: "S%d" % (i + 1) for i, m in enumerate(maps)}
    lo, hi = decl["seeds"]
    per, allrows, runs, failed = [], [], 0, 0
    for op in decl["opponents"]:
        be = kit.score_backend(maps, lo, hi)
        n = len(maps) * (hi - lo + 1)
        res, rows = race.score(be, decl["champion"], op["path"], decl["budget"], n, set(), True, workers)
        rows = _anon(rows, label_of)
        allrows += [dict(r, opponent=op["name"]) for r in rows]
        if res.get("same"):
            per.append({"opponent": op["name"], "verdict": "same bot (not run)", "valid": 0, "n_registered": 0, "mean": None, "se": None,
                        "min_detectable": None, "per_map": {}, "clusters": 0, "runs": 0, "failed_pairs": 0})
            continue
        pm = referee.per_map(rows)
        nr = sum(int(r["cost"].get("runs", 0)) for r in rows)
        nf = sum(1 for r in rows if r["d"] is None)
        runs += nr
        failed += nf
        se = res.get("se")
        per.append({"opponent": op["name"], "verdict": res.get("verdict") if res.get("verdict") not in ("invalid", "NA") else "판정 불가",
                    "valid": res.get("valid"), "n_registered": res.get("n_registered"), "mean": res.get("mean"), "se": se,
                    "min_detectable": referee.MDE_FACTOR * se if se is not None else None, "per_map": pm, "clusters": res.get("clusters"),
                    "pos_clusters": res.get("pos_clusters"), "neg_clusters": res.get("neg_clusters"), "runs": nr, "failed_pairs": nf,
                    "m_mean": res.get("m_mean"), "m_se": res.get("m_se")})
        log("RELEASE %s vs %-14s mean %s SE %s (%s)" % (rid, op["name"], per[-1]["mean"], se, per[-1]["verdict"]))
    means = [q for q in per if q["mean"] is not None]
    overall = {"mean_of_means": sum(q["mean"] for q in means) / len(means) if means else None,
               "worst": min(means, key=lambda q: q["mean"])["opponent"] if means else None,
               "worst_mean": min(q["mean"] for q in means) if means else None}
    common.write_json(os.path.join(outdir, "record.json"), {"declaration": rid, "per_opponent": per, "overall": overall, "runs": runs,
                                                           "failed_pairs": failed})
    with open(os.path.join(outdir, "pairs.jsonl"), "w", encoding="utf-8") as f:
        for r in allrows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(os.path.join(outdir, "table.md"), "w", encoding="utf-8") as f:
        f.write(table_md(decl, per, overall))
    common.ledger_append(paths, {"event": "release_result", "id": rid, "decl_sha256": sha, "champion": decl["champion"], "runs": runs,
                                 "failed_pairs": failed, "overall": overall,
                                 "per_opponent": [{k: q[k] for k in ("opponent", "mean", "se", "valid", "n_registered", "clusters", "verdict")} for q in per]})
    state = common.read_json(paths.state)
    state.setdefault("releases", []).append({"id": rid, "champion": decl["champion"], "ts": common.now()})
    state["runs_total"] = state.get("runs_total", 0) + runs
    state["runs_failed"] = state.get("runs_failed", 0) + failed
    common.write_json(paths.state, state)
    log("RELEASE %s done: runs %d, failed pairs %d, table loop/releases/%s/table.md" % (rid, runs, failed, rid))
    return {"id": rid, "per_opponent": per, "overall": overall, "runs": runs, "failed_pairs": failed}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--backend")
    ap.add_argument("--counter-file")
    ap.add_argument("--game-cap", type=int)
    ap.add_argument("--no-path-check", action="store_true")
    a = ap.parse_args(argv)
    paths = common.Paths()
    os.chdir(paths.root)
    kit = ri.load_kit(paths, a.backend, a.counter_file, a.game_cap)
    r = run(paths, kit, workers=a.workers, changed=None if a.no_path_check else "auto")
    return 3 if "refused" in r else 0


if __name__ == "__main__":
    sys.exit(main())
