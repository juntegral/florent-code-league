"""record.json / pairs.jsonl / record.md: writing and checking (spec section 5)."""
import json
import os
import re

from .race import (table_from_rows, survivors_from_screen, best_from_target, sha_ids)
from .stats import leave_ok

FIELDS = ("backend", "game", "base", "budget", "config", "candidates", "rounds", "confirm", "decision", "ledger",
          "flags", "predictions_scored", "timing")
NUM = re.compile(r"\d+(?:\.\d+)?")
TOL = 1e-9


def _dump(o):
    return json.dumps(o, ensure_ascii=False, sort_keys=False)


def write(out_dir, record, rows):
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "record.json"), "w", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False, indent=1) + "\n")
    with open(os.path.join(out_dir, "pairs.jsonl"), "w", encoding="utf-8") as f:
        for r in rows:
            f.write(_dump(r) + "\n")
    with open(os.path.join(out_dir, "record.md"), "w", encoding="utf-8") as f:
        f.write(render_md(record))


def read(out_dir):
    with open(os.path.join(out_dir, "record.json"), encoding="utf-8") as f:
        rec = json.load(f)
    with open(os.path.join(out_dir, "pairs.jsonl"), encoding="utf-8") as f:
        rows = [json.loads(l) for l in f if l.strip()]
    return rec, rows


def _fmt(x):
    return "-" if x is None else "%+.4f" % x


def render_md(rec):
    d = rec["decision"]
    L = ["# 경주 기록", "",
         "- 뒷단: %s, 게임: %s" % (rec["backend"], rec["game"] or "-"),
         "- 기본: `%s`, 예산: `%s`, 낮춘 예산: `%s`" % (rec["base"], rec["budget"], rec["budget_screen"]),
         "- 설정: `%s`" % _dump(rec["config"]),
         "- 결정: **%s** (%s) 고른 구성 `%s`, 코드 `%s`, 규칙 줄 %s %s" % (
             "떠남" if d["action"] == "leave" else "물러섬", d["action"], d["chosen"], d["code"], d["rule_line"], d["note"]),
         ""]
    for r in rec["rounds"]:
        cl = bool(rec["config"].get("cluster_stats"))
        mt = rec["config"].get("metric", "d")
        L += ["## %s (예산 `%s`, 상태 %s, 단위 %d, 등록 %d쌍)" % (r["phase"], r["budget"], r["status"], r["units"]["n"], r["n_registered"]), "",
              "| 후보 | 유효 쌍 | 평균 %s | SE | 충분 |" % mt + (" 묶음 수 | 양인 묶음 | 음인 묶음 |" if cl else "") + " 평균 d | SE d | 평균 m | SE m |",
              "|---|---|---|---|---|" + ("---|---|---|" if cl else "") + "---|---|---|---|"]
        for t in r["table"]:
            L.append("| `%s` | %d | %s | %s | %s |" % (t["cand"], t["valid"], _fmt(t["mean"]), _fmt(t["se"]), "예" if t["enough"] else "아니오")
                     + (" %d | %d | %d |" % (t["clusters"], t["pos_clusters"], t["neg_clusters"]) if cl else "")
                     + " %s | %s | %s | %s |" % (_fmt(t.get("d_mean")), _fmt(t.get("d_se")), _fmt(t.get("m_mean")), _fmt(t.get("m_se"))))
        L.append("")
        L.append("(앞의 평균·SE는 결정에 쓰는 점수 %s의 것이고 d·m 둘은 따로 적었다. d = 승패 점수 −1..1, m = 여유 점수 −0.5..0.5)" % mt)
        if cl:
            L.append("")
            L.append("(평균·SE는 묶음 평균들의 평균과 그 SE)")
        L.append("")
    L += ["## 장부", "", "`%s`" % _dump(rec["ledger"]), "", "## 깃발", ""]
    L += ["- %s" % f for f in rec["flags"]] or ["- 없음"]
    L += ["", "## 예측 맞음", "", "`%s`" % _dump(rec["predictions_scored"]), ""]
    return "\n".join(L)


def _nums(text):
    return set(NUM.findall(text or ""))


def _config_nums(cfg):
    out = set()

    def walk(v):
        if isinstance(v, dict):
            for x in v.values():
                walk(x)
        elif isinstance(v, (list, tuple)):
            for x in v:
                walk(x)
        elif isinstance(v, (int, float)) and not isinstance(v, bool):
            out.add(str(v))
            out.add(("%g" % v))
        elif isinstance(v, str):
            out.update(_nums(v))
    walk(cfg)
    return out


def check(out_dir):
    """Return a list of problem strings (empty = pass)."""
    P = []
    rec, rows = read(out_dir)
    for k in FIELDS:
        if k not in rec:
            P.append("missing field %s" % k)
    if P:
        return P
    # units per phase from pair rows; no overlap between select (screen/target) and confirm
    units = {}
    for r in rows:
        units.setdefault(r["phase"], [])
        if r["unit"] not in units[r["phase"]]:
            units[r["phase"]].append(r["unit"])
    cl = bool(rec["config"].get("cluster_stats"))
    if rec["config"].get("metric", "d") not in ("d", "m"):
        P.append("config.metric %r is not d or m" % (rec["config"].get("metric"),))
        return P
    if cl and any("cluster" not in r for r in rows):
        P.append("cluster_stats is on but pairs.jsonl rows lack the cluster key")
        return P
    sel = set(units.get("screen", [])) | set(units.get("target", []))
    if sel & set(units.get("confirm", [])):
        P.append("units overlap between select phases and confirm: %d" % len(sel & set(units["confirm"])))
    # rounds: recompute tables and unit hashes
    by_phase = {}
    for rnd in rec["rounds"]:
        by_phase[rnd["phase"]] = rnd
        ph = rnd["phase"]
        specs = [t["cand"] for t in rnd["table"]]
        if rnd["status"] == "skipped":
            continue
        prow = [r for r in rows if r["phase"] == ph]
        if sha_ids(units.get(ph, [])) != rnd["units"]["sha256"] or len(units.get(ph, [])) != rnd["units"]["n"]:
            P.append("%s: unit list does not match its hash/count" % ph)
        metric = rec["config"].get("metric", "d")       # records written before the second score have no metric: d
        again = table_from_rows(prow, specs, rnd["units"]["n"], rnd["n_registered"], cl, metric)
        # the d_* / m_* columns are checked when the record has them; a record that names a metric must have them
        extra = tuple(k + s for k in ("d", "m") for s in ("_valid", "_mean", "_se") + (("_clusters",) if cl else ()))
        for a, b in zip(again, rnd["table"]):
            for key in ("n_run", "valid", "enough") + (("clusters", "pos_clusters", "neg_clusters") if cl else ()) + tuple(
                    k for k in extra if k.endswith(("_valid", "_clusters")) and (k in b or "metric" in rec["config"])):
                if key not in b or a[key] != b[key]:
                    P.append("%s %s: %s recomputed %r, record %r" % (ph, a["cand"], key, a[key], b.get(key)))
            for key in ("mean", "se") + tuple(k for k in extra if k.endswith(("_mean", "_se")) and (k in b or "metric" in rec["config"])):
                x, y = a[key], b.get(key, "missing")
                if y == "missing" or (x is None) != (y is None) or (x is not None and abs(x - y) > TOL):
                    P.append("%s %s: %s recomputed %r, record %r" % (ph, a["cand"], key, x, y))
    # decision recomputed from the tables
    dec, cfg = rec["decision"], rec["config"]
    ok_chain = all(r["status"] == "ok" for r in rec["rounds"])
    exp_chosen, exp_action = rec["base"], "stay"
    if ok_chain and "confirm" in by_phase and "target" in by_phase:
        tgt = by_phase["target"]
        best = best_from_target(tgt["table"])
        scr = by_phase.get("screen")
        if scr is not None:
            surv = survivors_from_screen(scr["table"], cfg["k_target"])
            if [t["cand"] for t in tgt["table"]] != surv:
                P.append("target candidates differ from the survivors recomputed from the screen")
        conf = by_phase["confirm"]["table"]
        if best is not None and conf and conf[0]["cand"] == best:
            if leave_ok(cfg["leave_rule"], conf[0]["mean"], conf[0]["se"]):
                exp_action = "leave"
                exp_chosen = next((c["canon"] for c in rec["candidates"] if c["spec"] == best), best)
        elif best is not None:
            P.append("confirm candidate is not the best of the target race")
    if dec["action"] != exp_action or dec["chosen"] != exp_chosen:
        P.append("decision (%s, %s) differs from the one recomputed from the tables (%s, %s)"
                 % (dec["action"], dec["chosen"], exp_action, exp_chosen))
    # numbers in why must appear in the candidate text, budget texts or config
    cnum = _config_nums(cfg)
    for c in rec["candidates"]:
        allowed = _nums(c["spec"]) | _nums(rec["budget"]) | _nums(rec.get("budget_screen")) | cnum
        for n in _nums(c["why"]):
            if n not in allowed:
                P.append("candidate %s: number %s in why not found in spec, budgets or config" % (c["spec"], n))
    return P
