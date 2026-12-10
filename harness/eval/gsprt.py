"""Normalized-Elo GSPRT on paired results (pentanomial), standard library only.

Source of the formulas (see DESIGN.md section 3 for the derivation and the citation details):
  Fishtest `server/fishtest/stats/LLRcalc.py` (official-stockfish/fishtest, master, fetched 2026-12-10), functions
  `LLR_normalized`, `MLE_t_value`, `secular`, `results_to_pdf`, `regularize`, `LLR_normalized_alt`; and
  `stat_util.py` (`SPRT`: bounds log(beta/(1-alpha)), log((1-beta)/alpha)). Those functions implement
  M. Van den Bergh, "Normalized Elo" (normalized_elo_practical.pdf, sections 4.1 and 4.2). This file is a
  re-implementation from those formulas (no SciPy: the secular equation is solved by bisection).

A unit's result is a class index 0..K-1 with value a_i = i / (K - 1) in [0, 1]:
  direct mode  K = 5: HEAD's points over the side-swapped pair (0, .5, 1, 1.5, 2) times 2 -> LL, LD, WL+DD, WD, WW.
  --ref mode   K = 9: HEAD's pair points minus REF's pair points on the same unit (-2 .. 2 in steps of .5).
The test is on the t-value t = (mu - 1/2) / sigma of that distribution. Normalized Elo per game is
  nElo = (800 / ln 10) * t_game, and a unit of g games has t_unit = sqrt(g) * t_game (Fishtest's pentanomial rule, g = 2).
In --ref mode the unit is a difference of two independent g-game blocks; then t_unit = sqrt(g / 2) * (t_HEAD - t_REF)
(derivation in DESIGN.md 5.4), so the reported nElo is HEAD's edge over REF, not 1/sqrt(2) of it.
"""
import math

NELO_PER_NT = 800 / math.log(10)        # 347.43...: nElo of t_game = 1 (Fishtest `nelo_divided_by_nt`)
REG_EPS = 1e-3                           # pseudo-count put into empty classes (Fishtest `regularize`), see DESIGN.md 3.4


class GSPRTError(Exception):
    pass


def bounds(alpha, beta):
    """Wald's bounds on the LLR: accept H0 at or below the first, H1 at or above the second."""
    return math.log(beta / (1 - alpha)), math.log((1 - beta) / alpha)


def regularize(counts, eps=REG_EPS):
    return [c if c > 0 else eps for c in counts]


def to_pdf(counts):
    """counts (K classes) -> (N, [(a_i, p_i)]) after regularization."""
    c = regularize(counts)
    n = float(sum(c))
    k = len(c)
    return n, [(i / (k - 1), c[i] / n) for i in range(k)]


def stats(pdf):
    mu = sum(p * a for a, p in pdf)
    var = sum(p * (a - mu) ** 2 for a, p in pdf)
    return mu, var


def secular(pdf):
    """Root x of sum_i p_i h_i / (1 + x h_i) = 0 on the interval where every 1 + x h_i > 0.
    pdf: [(h_i, p_i)] with min h < 0 < max h. The function is strictly decreasing there, so bisection is exact enough."""
    hs = [h for h, _ in pdf]
    lo_h, hi_h = min(hs), max(hs)
    if not (lo_h < 0 < hi_h):
        raise GSPRTError("secular equation: support does not straddle zero")
    lo, hi = -1.0 / hi_h, -1.0 / lo_h
    width = hi - lo
    lo, hi = lo + 1e-12 * width, hi - 1e-12 * width

    def f(x):
        return sum(p * h / (1 + x * h) for h, p in pdf)

    for _ in range(200):
        mid = (lo + hi) / 2
        if f(mid) > 0:
            lo = mid
        else:
            hi = mid
        if hi - lo <= 1e-15 * max(1.0, abs(mid)):
            break
    return (lo + hi) / 2


def mle_t_value(pdfhat, ref, t, max_iter=100, tol=1e-12):
    """Maximum-likelihood distribution on the support of pdfhat whose t-value (mu - ref) / sigma equals t.
    Stationarity of sum p^_i log p_i under that constraint gives p_i = p^_i / (1 + x h_i) with
    h_i = a_i - ref - t * sigma * (1 + ((mu - a_i) / sigma) ** 2) / 2 (mu, sigma of p itself), iterated to a fixed point."""
    n = len(pdfhat)
    pdf = [(a, 1.0 / n) for a, _ in pdfhat]
    for _ in range(max_iter):
        mu, var = stats(pdf)
        sigma = math.sqrt(var)
        h = [(a - ref - t * sigma * (1 + ((mu - a) / sigma) ** 2) / 2, p) for a, p in pdfhat]
        x = secular(h)
        new = [(pdfhat[i][0], pdfhat[i][1] / (1 + x * h[i][0])) for i in range(n)]
        done = max(abs(new[i][1] - pdf[i][1]) for i in range(n)) < tol
        pdf = new
        if done:
            break
    mu, var = stats(pdf)
    if abs((mu - ref) / math.sqrt(var) - t) > 1e-6 or abs(sum(p for _, p in pdf) - 1) > 1e-9:
        raise GSPRTError("MLE did not converge (t=%r)" % t)
    return pdf


def unit_scale(unit_games, diff=False):
    """t of one unit per t of one game (DESIGN.md 5.4). A block of g independent games: sqrt(g). A difference of two
    independent g-game blocks scored on [0, 1] (--ref): sqrt(g / 2), in terms of the per-game difference t_H - t_R."""
    return math.sqrt(unit_games / 2.0) if diff else math.sqrt(unit_games)


def t_unit(nelo, unit_games, diff=False):
    return nelo / NELO_PER_NT * unit_scale(unit_games, diff)


def llr(counts, nelo0, nelo1, unit_games=2, diff=False):
    """Generalized log-likelihood ratio of H1 (nElo = nelo1) against H0 (nElo = nelo0) for the unit counts."""
    if sum(counts) == 0:
        return 0.0
    n, pdf = to_pdf(counts)
    t0, t1 = t_unit(nelo0, unit_games, diff), t_unit(nelo1, unit_games, diff)
    p0, p1 = mle_t_value(pdf, 0.5, t0), mle_t_value(pdf, 0.5, t1)
    return n * sum(pdf[i][1] * math.log(p1[i][1] / p0[i][1]) for i in range(len(pdf)))


def llr_alt(counts, nelo0, nelo1, unit_games=2, diff=False):
    """Closed-form approximation (Van den Bergh section 4.2, Fishtest `LLR_normalized_alt`); used only to cross-check.
    Per-game t = t_unit / unit_scale and an effective game count unit_scale^2 * N (= g * N in direct mode, as in
    Fishtest)."""
    n, pdf = to_pdf(counts)
    mu, var = stats(pdf)
    sc = unit_scale(unit_games, diff)
    sigma_pg = sc * math.sqrt(var)
    games = sc * sc * n
    nt0, nt1 = nelo0 / NELO_PER_NT, nelo1 / NELO_PER_NT
    nt = (mu - 0.5) / sigma_pg
    return games / 2.0 * math.log((1 + (nt - nt0) ** 2) / (1 + (nt - nt1) ** 2))


def estimate(counts, unit_games=2, z=1.96, diff=False):
    """Mean score per game, normalized Elo and an approximate 95% interval (SE of t_unit about 1/sqrt(N)).
    Reporting only; the verdict is the LLR."""
    raw_n = sum(counts)
    if raw_n < 2:
        return {"units": raw_n}
    n, pdf = to_pdf(counts)
    mu, var = stats(pdf)
    if max(counts) == raw_n:        # every unit in one class: the spread is only the pseudo-count, nElo would be noise
        return {"units": raw_n, "mean": round(mu, 6), "nelo": None, "nelo_95": None}
    sc = unit_scale(unit_games, diff)
    nt = (mu - 0.5) / math.sqrt(var) / sc
    half = z / math.sqrt(raw_n) / sc
    return {"units": raw_n, "mean": round(mu, 6), "nelo": round(NELO_PER_NT * nt, 2),
            "nelo_95": [round(NELO_PER_NT * (nt - half), 2), round(NELO_PER_NT * (nt + half), 2)]}
