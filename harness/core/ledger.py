"""Selection budget ledger: per-currency limits, per-phase totals, refusal of over-limit charges, a reserve for confirm."""


class LedgerError(Exception):
    pass


class Ledger:
    def __init__(self, limits=None):
        self.limits = dict(limits or {})
        self.spent = {}
        self.by_phase = {}
        self.reserved = {}
        self.refused = []

    def reserve(self, amounts):
        self.reserved = {k: v for k, v in amounts.items() if k in self.limits}

    def release(self):
        self.reserved = {}

    def remaining(self, cur, honor_reserve=True):
        if cur not in self.limits:
            return float("inf")
        r = self.limits[cur] - self.spent.get(cur, 0)
        return r - (self.reserved.get(cur, 0) if honor_reserve else 0)

    def can_afford(self, amounts, honor_reserve=True):
        return all(v <= self.remaining(c, honor_reserve) + 1e-9 for c, v in amounts.items() if c in self.limits)

    def charge(self, phase, cost, honor_reserve=True):
        """Record cost, or raise LedgerError (nothing recorded in spent; the refusal is logged)."""
        if not self.can_afford(cost, honor_reserve):
            self.refused.append({"phase": phase, "cost": dict(cost)})
            raise LedgerError("charge over limit in phase %s: %s" % (phase, cost))
        for c, v in cost.items():
            self.spent[c] = self.spent.get(c, 0) + v
            ph = self.by_phase.setdefault(phase, {})
            ph[c] = ph.get(c, 0) + v

    def summary(self):
        return {"limits": dict(self.limits), "spent": dict(self.spent), "by_phase": {k: dict(v) for k, v in self.by_phase.items()},
                "refused": list(self.refused)}
