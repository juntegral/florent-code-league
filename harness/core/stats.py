"""Mean / SE, the 2 SE verdict, exact two-sided sign test, leave rules."""
import math


def mean_se(xs):
    """-> (n, mean, se); se is None for n < 2, mean is None for n == 0. Sample sd with n-1."""
    n = len(xs)
    if n == 0:
        return 0, None, None
    m = sum(xs) / n
    if n < 2:
        return n, m, None
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))
    return n, m, sd / math.sqrt(n)


def verdict(mean, se, n):
    """2 SE rule: 'A' if mean > 2 SE, 'B' if mean < -2 SE, else 'C'; 'NA' if n < 2."""
    if n < 2 or se is None:
        return "NA"
    if se == 0:
        return "A" if mean > 0 else ("B" if mean < 0 else "C")
    if mean > 2 * se:
        return "A"
    if mean < -2 * se:
        return "B"
    return "C"


def wlt(mean, se, n):
    """Verdict of the first configuration against the second: W / L / T (NA if n < 2)."""
    return {"A": "W", "B": "L", "C": "T", "NA": "NA"}[verdict(mean, se, n)]


def sign_two_sided(k, n):
    """-> (p, tail count): two-sided exact binomial sign test of k out of n against Bin(n, 1/2)."""
    lo, hi = min(k, n - k), max(k, n - k)
    tail = sum(math.comb(n, i) for i in range(hi, n + 1)) + sum(math.comb(n, i) for i in range(0, lo + 1))
    if lo == hi:
        tail -= math.comb(n, lo)
    return min(1.0, tail / 2 ** n), tail


LEAVE_RULES = ("mean>0", "mean>1se", "mean>2se")


def leave_ok(rule, mean, se):
    """Does (mean, se) pass the rule for leaving the base? Unknown se only passes 'mean>0'."""
    if rule not in LEAVE_RULES:
        raise ValueError("unknown leave_rule %r" % rule)
    if mean is None:
        return False
    if rule == "mean>0":
        return mean > 0
    if se is None:
        return False
    return mean > (1 if rule == "mean>1se" else 2) * se
