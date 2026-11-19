"""Staged race and decision (spec section 4): screen -> target race -> confirm on fresh units -> else base.
Also the separate scoring step. Deterministic: wall-clock values only go to record['timing']."""
import hashlib
import math
import time
from dataclasses import dataclass, asdict

from .ledger import Ledger, LedgerError
from .stats import mean_se, leave_ok, LEAVE_RULES, wlt

VALID_NUM, VALID_DEN = 4, 5     # a phase needs valid pairs >= 4/5 of the registered number


class RaceError(Exception):
    pass


@dataclass
class RaceConfig:
    k_screen: int = 8
    n_screen: int = 16
    k_target: int = 3
    n_target: int = 32
    n_confirm: int = 64
    leave_rule: str = "mean>0"
    budget_S: dict = None

    def to_dict(self):
        return asdict(self)


def sha_ids(ids):
    return hashlib.sha256("\n".join(ids).encode()).hexdigest()


def enough(valid, n_reg):
    return valid * VALID_DEN >= VALID_NUM * n_reg


def table_from_rows(rows, specs, n_units, n_reg):
    """Per-candidate table from pair rows (the same function is used by the record check)."""
    out = []
    for sp in specs:
        ds = [r["d"] for r in rows if r["cand"] == sp and r["d"] is not None]
        n, m, se = mean_se(ds)
        out.append({"cand": sp, "n_units": n_units, "n_run": sum(1 for r in rows if r["cand"] == sp),
                    "valid": n, "mean": m, "se": se, "enough": enough(n, n_reg)})
    return out


def survivors_from_screen(table, k_target):
    """Valid candidates with mean > 0, largest mean first, ties by list order; keep k_target."""
    idx = [(-r["mean"], i) for i, r in enumerate(table) if r["enough"] and r["mean"] is not None and r["mean"] > 0]
    idx.sort()
    return [table[i]["cand"] for _, i in idx[:k_target]]


def best_from_target(table):
    """Valid candidate with the largest mean, if that mean is > 0 (ties by list order)."""
    best = None
    for r in table:
        if r["enough"] and r["mean"] is not None and (best is None or r["mean"] > best["mean"]):
            best = r
    return best["cand"] if best is not None and best["mean"] > 0 else None


def normalize_candidates(cands):
    out = []
    for c in cands:
        if isinstance(c, str):
            c = {"spec": c}
        out.append({"spec": c["spec"], "why": c.get("why", ""), "basis": c.get("basis", ""),
                    "expected_rank": c.get("expected_rank")})
    return out


class _Runner:
    def __init__(self, backend, ledger):
        self.backend, self.ledger = backend, ledger
        self.rows, self.cache = [], {}
        self.stat = {}      # budget -> [sum per currency dict, n]
        self.all = [{}, 0]
        self.timing = {}
        self.tcur = set(backend.timing_currencies)

    def mean_cost(self, budget):
        s, n = self.stat.get(budget, (None, 0))
        if n == 0:
            s, n = self.all
        return {c: v / n for c, v in s.items()} if n else {}

    def known(self):
        return self.all[1] > 0

    def pair(self, phase, cand, base_c, unit, budget):
        """Run (or reuse) one pair; None if the ledger refuses it."""
        key = (cand["canon"], base_c, unit, budget)
        est = {c: v for c, v in self.mean_cost(budget).items() if c not in self.tcur}
        if key in self.cache:
            res, cached = self.cache[key], True
        else:
            if self.known() and not self.ledger.can_afford(est):
                self.ledger.refused.append({"phase": phase, "cost": est, "note": "estimate over limit"})
                return None
            res, cached = self.backend.play_pair(cand["canon"], base_c, unit, budget), False
            self.cache[key] = res
        cost = {} if cached else {c: v for c, v in res.cost.items() if c not in self.tcur}
        if not cached:
            for c, v in res.cost.items():
                if c in self.tcur:
                    self.timing[c] = self.timing.get(c, 0) + v
            try:
                self.ledger.charge(phase, cost)
            except LedgerError:
                return None
            s, n = self.stat.setdefault(budget, [{}, 0])
            for c, v in cost.items():
                s[c] = s.get(c, 0) + v
                self.all[0][c] = self.all[0].get(c, 0) + v
            self.stat[budget][1] = n + 1
            self.all[1] += 1
        d = res.d
        if d is not None and not (-1 <= d <= 1):
            raise RaceError("backend returned d outside [-1, 1]: %r" % (d,))
        row = {"phase": phase, "cand": cand["spec"], "unit": unit, "budget": budget, "d": d, "cost": cost,
               "flags": list(res.flags) + (["reused"] if cached else []), "detail": res.detail}
        self.rows.append(row)
        return row


def _get_units(backend, phase, n, exclude):
    ids = list(backend.units(phase, n, set(exclude)))
    if len(ids) > n:
        raise RaceError("backend returned more than %d units for %s" % (n, phase))
    if len(set(ids)) != len(ids):
        raise RaceError("backend returned duplicate units for %s" % phase)
    bad = set(ids) & set(exclude)
    if bad:
        raise RaceError("backend returned %d unit(s) in exclude for %s" % (len(bad), phase))
    return [str(i) for i in ids]


def run_race(backend, base, candidates, budget, budget_screen=None, config=None):
    """-> (record dict, pair rows list). See spec sections 4 and 5."""
    t0 = time.perf_counter()
    cfg = config or RaceConfig()
    if cfg.leave_rule not in LEAVE_RULES:
        raise RaceError("unknown leave_rule %r" % cfg.leave_rule)
    cands = normalize_candidates(candidates)
    base_c = backend.canonical(base)
    flags, seen = [], {base_c}
    for c in cands:
        c["canon"] = backend.canonical(c["spec"])
        if c["canon"] in seen:
            c["status"] = "duplicate"
            flags.append("duplicate_candidate:%s" % c["spec"])
        else:
            c["status"] = "active"
            seen.add(c["canon"])
    active = [c for c in cands if c["status"] == "active"]
    screening = budget_screen is not None
    cap = (cfg.k_screen - 1) if screening else cfg.k_target
    if len(active) > cap:
        for c in active[cap:]:
            c["status"] = "truncated"
        flags.append("truncated_candidates:%d" % (len(active) - cap))
        active = active[:cap]
    led = Ledger(cfg.budget_S)
    run = _Runner(backend, led)
    rounds, wall = [], {}
    state = {"decision": None, "pred": None}

    def stay(code, line, extra=""):
        state["decision"] = {"chosen": base_c, "action": "stay", "code": code, "rule_line": line, "note": extra}

    def phase(name, items, units, btext, n_reg):
        t = time.perf_counter()
        specs = [c["spec"] for c in items]
        by = {c["spec"]: c for c in items}
        aborted = False
        for u in units:
            for sp in specs:
                if run.pair(name, by[sp], base_c, u, btext) is None:
                    aborted = True
                    break
            if aborted:
                break
            if name != "confirm" and cfg.budget_S and run.known():
                m = run.mean_cost(btext)
                led.reserve({c: cfg.n_confirm * v for c, v in m.items()})
        prows = [r for r in run.rows if r["phase"] == name]
        tbl = table_from_rows(prows, specs, len(units), n_reg)
        status = "aborted" if aborted else ("ok" if any(r["enough"] for r in tbl) else "invalid")
        rnd = {"phase": name, "budget": btext, "n_registered": n_reg,
               "units": {"n": len(units), "sha256": sha_ids(units)}, "status": status, "table": tbl}
        rounds.append(rnd)
        wall[name] = time.perf_counter() - t
        return rnd

    def skipped(name, btext, n_reg, why):
        rounds.append({"phase": name, "budget": btext, "n_registered": n_reg, "units": {"n": 0, "sha256": sha_ids([])},
                       "status": "skipped", "note": why, "table": []})

    n_sel = max(cfg.n_screen if screening else 0, cfg.n_target)
    sel_units = _get_units(backend, "select", n_sel, set()) if active else []
    if len(sel_units) < n_sel and active:
        flags.append("units_short:select:%d/%d" % (len(sel_units), n_sel))
    conf_item = None
    survivors = []
    if not active:
        stay("no_candidate", "4 나")
    else:
        if screening:
            rnd = phase("screen", active, sel_units[:cfg.n_screen], budget_screen, cfg.n_screen)
            if rnd["status"] == "aborted":
                stay("ledger_refused", "4 가", "screen")
            elif rnd["status"] == "invalid":
                stay("invalid_phase", "4 다", "screen")
            else:
                survivors = survivors_from_screen(rnd["table"], cfg.k_target)
                if not survivors:
                    stay("no_survivor", "4 나")
        else:
            survivors = [c["spec"] for c in active]
        if state["decision"] is None:
            by = {c["spec"]: c for c in active}
            items = [by[s] for s in survivors]
            tu = sel_units[:cfg.n_target]
            m = run.mean_cost(budget)
            ok = True
            if cfg.budget_S and run.known():
                need = {c: len(items) * len(tu) * v for c, v in m.items()}
                led.reserve({c: cfg.n_confirm * v for c, v in m.items()})
                ok = led.can_afford(need)
            if not ok:
                skipped("target", budget, cfg.n_target, "ledger cannot cover the phase")
                stay("ledger_start", "4 가", "target")
            else:
                rnd = phase("target", items, tu, budget, cfg.n_target)
                if rnd["status"] == "aborted":
                    stay("ledger_refused", "4 가", "target")
                elif rnd["status"] == "invalid":
                    stay("invalid_phase", "4 다", "target")
                else:
                    best = best_from_target(rnd["table"])
                    if best is None:
                        stay("target_nonpositive", "2")
                    else:
                        conf_item = by[best]
        if state["decision"] is None:
            led.release()
            cu = _get_units(backend, "confirm", cfg.n_confirm, set(sel_units))
            if len(cu) < cfg.n_confirm:
                flags.append("units_short:confirm:%d/%d" % (len(cu), cfg.n_confirm))
            m = run.mean_cost(budget)
            need = {c: len(cu) * v for c, v in m.items()}
            if len(cu) * 2 < cfg.n_confirm:
                skipped("confirm", budget, cfg.n_confirm, "fewer than half of the registered confirm units")
                stay("units_short", "4 다", "confirm")
            elif cfg.budget_S and not led.can_afford(need, honor_reserve=False):
                skipped("confirm", budget, cfg.n_confirm, "ledger cannot cover the phase")
                stay("ledger_start", "4 가", "confirm")
            else:
                rnd = phase("confirm", [conf_item], cu, budget, cfg.n_confirm)
                row = rnd["table"][0] if rnd["table"] else None
                if rnd["status"] == "aborted":
                    stay("ledger_refused", "4 가", "confirm")
                elif rnd["status"] == "invalid" or not row["enough"]:
                    stay("invalid_phase", "4 다", "confirm")
                elif leave_ok(cfg.leave_rule, row["mean"], row["se"]):
                    state["decision"] = {"chosen": conf_item["canon"], "action": "leave", "code": "confirmed",
                                         "rule_line": "3", "note": cfg.leave_rule}
                else:
                    stay("confirm_failed", "3", cfg.leave_rule)

    # predictions: expected_rank among target participants vs target-race rank
    pred = {"n": 0, "match": 0}
    tr = [r for r in rounds if r["phase"] == "target" and r["status"] == "ok"]
    if tr:
        order = sorted(range(len(tr[0]["table"])), key=lambda i: (-(tr[0]["table"][i]["mean"] if tr[0]["table"][i]["mean"] is not None else -9), i))
        actual = {tr[0]["table"][i]["cand"]: k + 1 for k, i in enumerate(order)}
        exp = [(c["expected_rank"], c["spec"]) for c in cands if c["spec"] in actual and c["expected_rank"] is not None]
        exp.sort(key=lambda x: x[0])
        for k, (_, sp) in enumerate(exp):
            pred["n"] += 1
            pred["match"] += 1 if actual[sp] == k + 1 else 0
    conf_rows = [r for r in rounds if r["phase"] == "confirm" and r["status"] == "ok"]
    confirm = None
    if conf_rows:
        t = conf_rows[0]["table"][0]
        confirm = {"cand": t["cand"], "mean": t["mean"], "se": t["se"], "valid": t["valid"], "rule": cfg.leave_rule,
                   "passed": state["decision"]["action"] == "leave"}
    for fl in sorted({f for r in run.rows for f in r["flags"] if f != "reused"}):
        flags.append("pair_flag:%s" % fl)
    tim = {"wall_s_total": time.perf_counter() - t0, "phase_wall_s": wall, "backend_wall": run.timing}
    record = {
        "backend": backend.name, "game": backend.game_name(), "base": base_c, "budget": budget,
        "budget_screen": budget_screen, "config": cfg.to_dict(),
        "candidates": [{k: c[k] for k in ("spec", "why", "basis", "expected_rank", "canon", "status")} for c in cands],
        "rounds": rounds, "confirm": confirm, "decision": state["decision"], "ledger": led.summary(),
        "flags": flags, "predictions_scored": pred, "timing": tim}
    return record, run.rows


def score(backend, a, b, budget, n, exclude):
    """Separate scoring: configuration a against b on n fresh units. -> (result dict, pair rows)."""
    ca, cb = backend.canonical(a), backend.canonical(b)
    if ca == cb:
        return {"a": ca, "b": cb, "budget": budget, "same": True, "verdict": "same"}, []
    units = _get_units(backend, "score", n, set(exclude))
    rows, tcur = [], set(backend.timing_currencies)
    for u in units:
        res = backend.play_pair(ca, cb, u, budget)
        rows.append({"phase": "score", "cand": a, "unit": u, "budget": budget, "d": res.d,
                     "cost": {c: v for c, v in res.cost.items() if c not in tcur}, "flags": list(res.flags), "detail": res.detail})
    ds = [r["d"] for r in rows if r["d"] is not None]
    nn, m, se = mean_se(ds)
    ok = enough(nn, n)
    return {"a": ca, "b": cb, "budget": budget, "same": False, "n_registered": n,
            "units": {"n": len(units), "sha256": sha_ids(units)}, "valid": nn, "mean": m, "se": se,
            "verdict": wlt(m, se, nn) if ok else "invalid", "enough": ok}, rows
