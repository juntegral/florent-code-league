"""Entry point of one loop iteration, called after the proposer has made a candidate (docs/loop-v0.md section 5).

  python3 -I loop/run_iteration.py --propose-done N [--axis AXIS] [--candidate PATH] [--workers W]
                                   [--backend FILE] [--counter-file F --game-cap K]
  python3 -I loop/run_iteration.py --smoke [--backend FILE] ...   dry run on the real back end: candidate bots/cand_000 (a copy of
                                   the champion), the small settings of loop/smoke.json, state restored, ledger line "연기 시험"
  python3 -I loop/run_iteration.py --init-state                   create loop/state.json (first time only)

Order: halts -> declaration (file, then its hash in the ledger) -> protection check -> stages -> ledger -> replacement ->
STATUS.md and reports/latest.md. Exit status: 0 verdict reached, 1 void iteration, 3 halted, 2 usage error."""
import argparse
import os
import sys

if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from loop import common, bank, referee, backends  # noqa: E402
from loop.referee import PASS, REJECT, UNDEC, VOID  # noqa: E402


def compute_era(paths, kit):
    d = common.read_json(paths.pool_split)["split"]
    names = sorted(d["select"] + d["confirm"] + d["score"])
    return common.sha_text(kit.version() + "|" + ",".join(names))


def init_state(paths, kit, champion="bots/v1"):
    st = {"schema": 1, "champion": champion, "era": compute_era(paths, kit), "iteration": 0, "bank_used": {}, "score_uses": 0,
          "passes": 0, "axis_fails": {}, "closed_axes": [], "consecutive_invalid": 0, "last_success": None,
          "runs_total": 0, "runs_failed": 0}
    common.write_json(paths.state, st)
    return st


def halt_reason(paths, cfg, state, kit, overrides=None, smoke=False):
    if state["consecutive_invalid"] >= cfg["max_consecutive_invalid"]:
        return "%d void iterations in a row: a person must look at loop/mistakes.md and clear it (state.consecutive_invalid)" % state["consecutive_invalid"]
    now = compute_era(paths, kit)
    if now != state["era"]:
        return "new era (CLI version or pool map list changed): the champion must be requalified under the new conditions; update state.era after that"
    if not smoke and not referee.open_axes(paths, state):
        return "the queue is empty: every axis is closed or none is listed (loop/queue.md)"
    c2 = dict(cfg)
    if overrides and "n_new" in overrides:
        c2["n_new"] = overrides["n_new"]
    low = bank.low(paths, state, c2)
    if low:
        return low
    return None


def _table(rows_path, key="d"):
    import json
    g = {}
    if not os.path.exists(rows_path):
        return {}
    with open(rows_path, encoding="utf-8") as f:
        for ln in f:
            r = json.loads(ln)
            if r.get(key) is not None:
                g.setdefault(r["cluster"], []).append(r[key])
    return {k: sum(v) / len(v) for k, v in g.items()}


def write_latest(paths, decl, res, outdir):
    """The loss table the next proposer reads: where the candidate did worse than the champion or an opponent."""
    L = ["# 마지막 반복의 패배 표 (%s)" % decl["id"], "", "후보 %s, 챔피언 %s, 판정 %s (단계 %s)" % (
        decl["candidate"], decl["champion"], res["verdict"], res.get("stage_of_verdict")), "",
        "점수가 둘이다. d = 승패 점수의 맵별 평균(후보 대 챔피언, 후보 쪽 시점, -1..1), m = 여유 점수의 맵별 평균(-0.5..0.5, 모은 티타늄의 몫).",
        "고르기·새 맵 확인은 m으로, 풀 확인은 d로 가른다. 음수 맵이 후보가 새는 곳이다(표는 m 순).", ""]
    if decl.get("target"):
        tg = decl["target"]
        L += ["## 표적 상대 모드: %s%s" % (tg["path"], " (local_target: true, 로컬 시험 봇이라 실제 상대의 근거가 아니다)" if tg["local_target"] else ""), "",
              "표의 값은 Δ = (후보 대 표적) - (챔피언 대 표적), 같은 맵·seed. 음수 맵이 표적에게 나아지지 않은 곳이다.", ""]
        for s_ in res["stages"]:
            pm = s_.get("per_map_delta")
            if pm:
                L += ["### %s" % s_["stage"], "", "| 맵 | Δm | Δd |", "|---|---|---|"]
                for m in sorted(pm, key=lambda k: (pm[k]["dm"] if pm[k]["dm"] is not None else 0)):
                    L.append("| %s | %s | %s |" % (m, "%+.3f" % pm[m]["dm"] if pm[m]["dm"] is not None else "-", "%+.2f" % pm[m]["dd"] if pm[m]["dd"] is not None else "-"))
                L.append("")
    for name in ("select", "confirm_new", "confirm_pool", "champion_guard"):
        pth = os.path.join(outdir, name, "score_pairs.jsonl")
        t, tm = _table(pth), _table(pth, "m")
        if not t:
            continue
        L += ["## %s" % name, "", "| 맵 | d | m |", "|---|---|---|"]
        for m in sorted(t, key=lambda k: (tm.get(k, 0), t[k])):
            L.append("| %s | %+.2f | %s |" % (m, t[m], "%+.3f" % tm[m] if m in tm else "-"))
        L.append("")
    gdir = os.path.join(outdir, "gauntlet")
    if os.path.isdir(gdir):
        L += ["## gauntlet (상대별 후보 d와 챔피언 d, 같은 맵)", "", "| 상대 | 맵 | 후보 | 챔피언 | 차이 |", "|---|---|---|---|---|"]
        for op in decl["opponents"]:
            tc = _table(os.path.join(gdir, "%s_cand" % op["name"], "score_pairs.jsonl"))
            tb = _table(os.path.join(gdir, "%s_champ" % op["name"], "score_pairs.jsonl"))
            for m in sorted(set(tc) & set(tb), key=lambda k: tc[k] - tb[k]):
                L.append("| %s | %s | %+.2f | %+.2f | %+.2f |" % (op["name"], m, tc[m], tb[m], tc[m] - tb[m]))
        L.append("")
    os.makedirs(paths.reports, exist_ok=True)
    with open(os.path.join(paths.reports, "latest.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")


def write_status(paths, cfg, state, halted=None):
    fresh_total = sum(1 for e in bank.load(paths) if e["group"] == "fresh") if os.path.exists(paths.bank_index) else 0
    fresh_left = len(bank.fresh_unused(paths, state)) if fresh_total else 0
    ax = referee.open_axes(paths, state)
    ents = common.ledger_entries(paths)
    res = [e for e in ents if e.get("event") == "result"]
    smokes = [e for e in res if e.get("smoke")]
    rt, rf = state.get("runs_total", 0), state.get("runs_failed", 0)
    L = ["# 루프 상태", "", "갱신: %s" % common.now(), "",
         "- 멈춤: %s" % (halted or "없음"),
         "- 챔피언: `%s`, 반복 번호: %d, 통과 %d번" % (state["champion"], state["iteration"], state.get("passes", 0)),
         "- 마지막으로 성공한 반복(판정이 난 것)의 시각: %s" % (state.get("last_success") or "아직 없음"),
         "- 연속 무효: %d (멈춤 %d)" % (state["consecutive_invalid"], cfg["max_consecutive_invalid"]),
         "- 실행 실패율(실패한 쌍 / 쓴 실행): %d / %d" % (rf, rt),
         "- 시대 키: `%s`" % state["era"][:16],
         "- 맵 은행: 새 맵 %d / %d 남음(멈춤 기준 %d), 쓴 맵 %d" % (fresh_left, fresh_total, cfg["bank_min_factor"] * cfg["n_new"], len(state["bank_used"])),
         "- 채점용 맵 사용 횟수: %d (통과 %d번당 한 번까지)" % (state["score_uses"], 10),
         "- 지금 축: %s" % (ax[0][0] if ax else "(없음)"),
         "- 축별 연속 실패: %s (닫는 기준 %d)" % (state["axis_fails"] or "{}", cfg["axis_close_after"]),
         "- 닫힌 축: %s" % (state["closed_axes"] or "없음"), ""]
    if smokes:
        e = smokes[-1]
        L.append("- 마지막 연기 시험: %s, 판정 %s, 쓴 실행 %d (%s)" % (e["id"], e["verdict"], e["runs"], e["ts"]))
        L.append("")
    L += ["## 최근 원장", ""]
    for e in res[-5:]:
        L.append("- %s %s `%s` 축 %s: %s%s, 실행 %d" % (e["ts"], e["id"], e["candidate"], e["axis"], e["verdict"],
                                                       (" (%s)" % e["stage_of_verdict"]) if e.get("stage_of_verdict") else "", e["runs"]))
    with open(paths.status, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")


def run(paths, kit, n=None, smoke=False, candidate=None, axis=None, workers=1, overrides=None, changed="auto", log=print):
    cfg = common.load_config(paths)
    state = common.read_json(paths.state)
    opponents = common.read_json(paths.opponents)
    if smoke:
        overrides = overrides or {}
        n = 0
    else:
        if n is None:
            n = state["iteration"] + 1
        if n != state["iteration"] + 1:
            raise SystemExit("iteration number must be %d (state.iteration + 1), got %d" % (state["iteration"] + 1, n))
    why = halt_reason(paths, cfg, state, kit, overrides, smoke)
    if why:
        common.ledger_append(paths, {"event": "halt", "n": n, "reason": why})
        write_status(paths, cfg, state, halted=why)
        log("HALT %s" % why)
        return {"halted": why}
    ax = axis or (referee.open_axes(paths, state)[0][0] if referee.open_axes(paths, state) else "smoke")
    if smoke:
        smoke_id = "s%03d" % (1 + sum(1 for e in common.ledger_entries(paths) if e.get("event") == "declared" and e.get("kind") == "연기 시험"))
    cand = candidate or ("bots/cand_%03d" % n)
    kind = "연기 시험" if smoke else "iteration"
    # the iteration number does not rise on a void iteration, so the same n comes again: the declaration gets NNN-2, NNN-3, ...
    decl = referee.build_declaration(paths, cfg, state, opponents["opponents"], n, cand, ax, kind=kind, overrides=overrides,
                                     decl_id=smoke_id if smoke else referee.next_decl_id(paths, n))
    referee.write_declaration(paths, decl)
    outdir = os.path.join(paths.runs, decl["id"])
    probs, note = referee.protection(paths, decl, state, smoke=smoke, changed=changed)
    if probs:
        res = {"verdict": VOID, "stage_of_verdict": "protection", "stages": [], "runs": 0, "failed_pairs": 0, "new_maps_ran": []}
        st, ops = referee.conclude(paths, cfg, state, opponents, decl, res, note, smoke, probs)
        if not smoke:
            common.write_json(paths.state, st)
        write_status(paths, cfg, st if not smoke else state)
        for p in probs:
            log("VOID %s" % p)
        return {"verdict": VOID, "problems": probs, "id": decl["id"]}
    res = referee.judge(paths, decl, kit, cfg, outdir, workers=workers, continue_on_fail=smoke)
    st, ops = referee.conclude(paths, cfg, state, opponents, decl, res, note, smoke)
    if not smoke:
        common.write_json(paths.state, st)
        common.write_json(paths.opponents, ops)
    write_latest(paths, decl, res, outdir)
    write_status(paths, cfg, st)
    for s in res["stages"]:
        log("STAGE %-13s %-12s %s" % (s["stage"], s["verdict"], s["why"]))
    log("VERDICT %s %s (stage %s), runs %d, failed pairs %d%s" % (decl["id"], res["verdict"], res.get("stage_of_verdict"), res["runs"],
                                                               res["failed_pairs"], ", state restored (smoke)" if smoke else ""))
    return {"verdict": res["verdict"], "id": decl["id"], "result": res, "champion": st["champion"]}


def load_kit(paths, backend_file, counter_file=None, cap=None):
    spec = common.read_json(backend_file or paths.backend)
    return backends.make_kit(spec, paths.root, counter_file, cap)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--propose-done", type=int, metavar="N")
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--init-state", action="store_true")
    ap.add_argument("--target", help="smoke only: target opponent path (a real proposal gives it as a `target:` line)")
    ap.add_argument("--axis")
    ap.add_argument("--candidate")
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--backend")
    ap.add_argument("--counter-file")
    ap.add_argument("--game-cap", type=int)
    ap.add_argument("--no-path-check", action="store_true",
                    help="skip the git allowed-path check (only for a tree whose setup is not committed yet; the ledger says so)")
    a = ap.parse_args(argv)
    paths = common.Paths()
    os.chdir(paths.root)
    kit = load_kit(paths, a.backend, a.counter_file, a.game_cap)
    if a.init_state:
        if os.path.exists(paths.state):
            print("loop/state.json exists; not overwritten")
            return 2
        init_state(paths, kit)
        print("state.json written")
        return 0
    if a.smoke:
        ov = common.read_json(os.path.join(paths.loop, "smoke.json"))
        if a.target:
            ov["target"] = a.target
        r = run(paths, kit, smoke=True, candidate=a.candidate or "bots/cand_000", axis=a.axis, workers=a.workers, overrides=ov,
                changed=None if a.no_path_check else "auto")
    elif a.propose_done is not None:
        if a.target:
            ap.error("--target is for --smoke; a real iteration reads the `target:` line of loop/proposals/NNN.md")
        r = run(paths, kit, n=a.propose_done, candidate=a.candidate, axis=a.axis, workers=a.workers,
                changed=None if a.no_path_check else "auto")
    else:
        ap.error("give --propose-done N, --smoke or --init-state")
    if "halted" in r:
        return 3
    return 1 if r["verdict"] == VOID else 0


if __name__ == "__main__":
    sys.exit(main())
